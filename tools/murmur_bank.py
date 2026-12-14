#!/usr/bin/env python3
"""murmur's word bank: renders (or reads) every word, analyses it, and writes the two files murmur loads.

Run in WSL with the murmur venv (kokoro-onnx, librosa, soundfile, scipy, cmudict):
  ~/murmur_venv/bin/python tools/murmur_bank.py --bank 1 --voice bf_emma --lang en-gb --out firmware/dist/stage_murmur/words
  ... --from-dir DIR      read DIR/<word>.wav instead of rendering (your own recordings: any rate, mono or stereo)
  ... --refilter          only apply the anti-image low-pass to an existing bank's voice file

Output (the stick's words/ folder, mirrored to /home/alarm/words by firmware uf2_10):
  murmur_<bank>_voice.wav  24 kHz mono 16-bit: every word back to back (a 64-sample gap between)
  murmur_<bank>_data.wav   float32 mono: the analysis (layout below), every value an exact small number
  murmur_<bank>_words.txt  the words, their topics and rhyme families (for people)
  murmur_<bank>_bank.json  the same analysis for tools/murmur_sim.py

Data layout (table indices; every number fits a float32 exactly):
  0 magic 7177, 1 version 1, 2 nW, 3 nTopics (40), 4 her own note (MIDI x 100), 5 nRhymes, 6 words' offset,
  7 topicAt's offset (41 entries), 8 rhymeAt's offset (nR + 1), 9 rhymeWords' offset (nW), 10 marks' offset,
  11 floats a word (16), 12 the voice's rate, 13 marks in all
  a word (16): start hi, start lo (start = hi x 16384 + lo, in the voice table), length, first mark, K marks,
     on, v1 (the main vowel's first and last strong mark), s0, e (its sound's first and last sample), centre (MIDI x 100),
     topic, rhyme family, last voiced mark, h0, h1 (the vowel's steady middle: Density's hold), 0
  a mark (2): its sample in the word, its pitch (MIDI x 100; 0 unvoiced)
"""
import argparse, json, os, sys
import numpy as np

SR = 24000
GAP = 64                 # samples between words in the voice table
UNV = 96                 # unvoiced marks every 4 ms
TAKE_MAX = 30000         # 1.25 s at most a word
HOP = 120                # pyin's hop (5 ms)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from murmur_words import TOPICS  # noqa: E402


def vocabulary(cmu):
    seen, words, dropped = set(), [], []
    for t, (name, text) in enumerate(TOPICS):
        for w in text.split():
            if w in seen:
                continue
            seen.add(w)
            if w not in cmu:
                dropped.append(w)
                continue
            words.append((w, t))
    return words, dropped


def rhyme_part(phones):
    idx = [i for i, p in enumerate(phones) if p[-1] == "1"]
    if not idx:
        idx = [i for i, p in enumerate(phones) if p[-1] in "02"]
    i = idx[-1] if idx else 0
    return " ".join(p.rstrip("012") for p in phones[i:])


def render_all(words, voice, lang, cache):
    from kokoro_onnx import Kokoro
    import soundfile as sf
    os.makedirs(cache, exist_ok=True)
    k = None
    out = {}
    for w, _ in words:
        p = os.path.join(cache, w + ".wav")
        if not os.path.exists(p):
            if k is None:
                m = os.path.expanduser("~/murmur_models")
                k = Kokoro(os.path.join(m, "kokoro-v1.0.onnx"), os.path.join(m, "voices-v1.0.bin"))
            s, sr = k.create(w, voice=voice, speed=1.0, lang=lang)
            assert sr == SR
            sf.write(p, np.asarray(s, np.float32), SR, subtype="FLOAT")
        y, sr = sf.read(p, dtype="float32")
        out[w] = y
    return out


def read_dir(words, d):
    import soundfile as sf, librosa
    out = {}
    for w, _ in words:
        p = os.path.join(d, w + ".wav")
        if not os.path.exists(p):
            print("missing recording:", w)
            continue
        y, sr = sf.read(p, dtype="float32", always_2d=True)
        y = y.mean(axis=1)
        if sr != SR:
            y = librosa.resample(y, orig_sr=sr, target_sr=SR)
        out[w] = y.astype(np.float32)
    return out


def antiimage(y):
    """Zero-phase low-pass at 10.5 kHz (255-tap FIR, both ways): murmur reads the bank at 48 kHz with cubic
    interpolation, and a 24 kHz bank's content near 12 kHz mirrors to just above it (sibilants whistled at 12.5-14
    kHz). Zero phase: the pitch marks stay where they are."""
    from scipy.signal import firwin, filtfilt
    h = firwin(255, 10500, fs=SR, window=("kaiser", 8.0))
    pad = np.concatenate([np.zeros(300, y.dtype), y, np.zeros(300, y.dtype)])
    return filtfilt(h, [1.0], pad)[300:-300]


def refilter(stem):
    """Apply antiimage() to an existing bank's voice file, word by word (the analysis is unchanged)."""
    import soundfile as sf
    B = json.load(open(stem + "_bank.json"))
    V, sr = sf.read(stem + "_voice.wav", dtype="float32")
    for w in B["words"]:
        a, n = w["start"], w["n"]
        V[a:a + n] = antiimage(V[a:a + n].astype(np.float64)).astype(np.float32)
    sf.write(stem + "_voice.wav", np.clip(V, -1, 1), SR, subtype="PCM_16")
    print("refiltered", stem + "_voice.wav", len(B["words"]), "words")


def trim(y):
    a = np.abs(y)
    env = np.convolve(a, np.ones(48) / 48, mode="same")
    idx = np.where(env > 0.03 * env.max())[0]
    s0 = max(idx[0] - 240, 0)
    s1 = min(idx[-1] + 480, len(y))
    z = y[s0:s1].copy()
    f = min(72, len(z) // 4)
    z[:f] *= np.linspace(0, 1, f)
    z[-f:] *= np.linspace(1, 0, f)
    return z


def midi(f):
    return 69 + 12 * np.log2(f / 440.0)


def marks_of(y):
    """Pitch marks: one per period in voiced runs (on the stronger polarity's peaks of a low-passed copy), every UNV
    samples elsewhere. Returns (positions, MIDI pitch or 0)."""
    import librosa
    from scipy.signal import butter, filtfilt
    f0, vflag, vprob = librosa.pyin(y, fmin=75, fmax=500, sr=SR, frame_length=1024, hop_length=HOP, center=True)
    n = len(y)
    fr = np.where(vflag & np.isfinite(f0), f0, 0.0)
    # voiced runs (in frames) of at least 3 frames
    runs, t = [], 0
    while t < len(fr):
        if fr[t] > 0:
            u = t
            while u < len(fr) and fr[u] > 0:
                u += 1
            if u - t >= 3:
                runs.append((t, u))
            t = u
        else:
            t += 1
    b, a = butter(4, 900 / (SR / 2))
    lp = filtfilt(b, a, y)
    times = np.arange(len(fr)) * HOP

    def f0_at(s):
        return float(np.interp(s, times, np.where(fr > 0, fr, np.nan), left=np.nan, right=np.nan))

    vm = []                       # voiced marks (pos, f0)
    for (t0, t1) in runs:
        A, B = int(times[t0]), min(int(times[t1 - 1]) + HOP, n - 1)
        seg_f = fr[t0:t1]
        fi = np.interp(np.arange(A, B), times[t0:t1], seg_f)
        z = lp if lp[A:B].max() >= -lp[A:B].min() else -lp
        T0 = SR / fi[0]
        m = A + int(np.argmax(z[A:A + int(T0)]))
        while m < B:
            f = fi[min(m - A, len(fi) - 1)]
            vm.append((m, f))
            T = SR / f
            lo, hi = m + int(0.75 * T), m + int(1.25 * T) + 1
            if hi >= B:
                break
            m = lo + int(np.argmax(z[lo:hi]))
    # merge with unvoiced marks
    pos, pit = [], []
    last = -UNV
    vi = 0
    vm_pos = [p for p, _ in vm]

    def add_unv(upto):
        nonlocal last
        p = last + UNV
        while p < upto - UNV // 2:
            if p >= 0:
                pos.append(p); pit.append(0.0)
                last = p
            p += UNV
    s = 0
    for (p, f) in vm:
        add_unv(p)
        pos.append(p); pit.append(float(midi(f)))
        last = p
    add_unv(n)
    if not pos or pos[0] != 0:
        pos.insert(0, 0); pit.insert(0, 0.0)
    if pos[-1] != n - 1:
        pos.append(n - 1); pit.append(0.0)
    # gaps of at least 24 samples (a too-close pair: drop the later unless voiced)
    P, Q = [pos[0]], [pit[0]]
    for p, q in zip(pos[1:], pit[1:]):
        if p - P[-1] < 24:
            if q and not Q[-1]:
                P[-1], Q[-1] = p, q
            continue
        P.append(p); Q.append(q)
    return np.array(P), np.array(Q)


def analyse(y):
    pos, pit = marks_of(y)
    K = len(pos)
    rms = np.zeros(K)
    for i in range(K):
        a = pos[i - 1] if i > 0 else pos[i]
        b = pos[i + 1] if i < K - 1 else pos[i] + 1
        rms[i] = np.sqrt(np.mean(y[a:b] ** 2) + 1e-12)
    # the main vowel: the voiced run with the most energy
    best, runs, i = None, [], 0
    while i < K:
        if pit[i] > 0:
            j = i
            while j < K and pit[j] > 0:
                j += 1
            runs.append((i, j))
            i = j
        else:
            i += 1
    on = v1 = h0 = h1 = None
    if runs:
        def energy(r):
            a, b = r
            return float(np.sum(rms[a:b] ** 2 * np.diff(np.append(pos[a:b], pos[min(b, K - 1)]))))
        a, b = max(runs, key=energy)
        mx = rms[a:b].max()
        strong = [k for k in range(a, b) if rms[k] >= 0.3 * mx]
        on, v1 = strong[0], strong[-1]
        steady = [k for k in range(a, b) if rms[k] >= 0.6 * mx]
        h0, h1 = steady[0], steady[-1]
        if h1 - h0 < 2:
            h0, h1 = on, v1
        c = float(np.median(pit[on:v1 + 1][pit[on:v1 + 1] > 0]))
        lv = max(k for k in range(K) if pit[k] > 0)
    else:
        on = int(np.argmax(rms)); v1 = K - 1; h0, h1 = on, v1; c = None; lv = on
    env = np.convolve(np.abs(y), np.ones(48) / 48, mode="same")
    idx = np.where(env > 0.05 * env.max())[0]
    s0, e = int(idx[0]), int(idx[-1])
    return dict(pos=pos.tolist(), pit=pit.tolist(), on=on, v1=v1, h0=h0, h1=h1, lv=lv, c=c, s0=s0, e=e,
                vrms=float(np.sqrt(np.mean(rms[on:v1 + 1] ** 2))))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bank", type=int, default=1)
    ap.add_argument("--voice", default="bf_emma")
    ap.add_argument("--lang", default="en-gb")
    ap.add_argument("--from-dir")
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=0, help="only the first n words of each topic (a quick test bank)")
    ap.add_argument("--refilter", action="store_true", help="only re-filter the bank in --out (antiimage)")
    a = ap.parse_args()
    if a.refilter:
        refilter(os.path.join(a.out, f"murmur_{a.bank}"))
        return
    import cmudict, soundfile as sf
    cmu = cmudict.dict()
    words, dropped = vocabulary(cmu)
    if dropped:
        print("not in CMU (dropped):", " ".join(dropped))
    if a.limit:
        cnt = {}
        keep = []
        for w, t in words:
            cnt[t] = cnt.get(t, 0) + 1
            if cnt[t] <= a.limit:
                keep.append((w, t))
        words = keep
    if a.from_dir:
        audio = read_dir(words, a.from_dir)
    else:
        audio = render_all(words, a.voice, a.lang, os.path.expanduser(f"~/murmur_cache/{a.voice}"))
    words = [(w, t) for w, t in words if w in audio]

    recs = []
    for w, t in words:
        y = trim(audio[w])
        if len(y) > TAKE_MAX:
            print("too long, cut:", w, len(y))
            y = y[:TAKE_MAX]
            y[-72:] *= np.linspace(1, 0, 72)
        an = analyse(y)
        g = 0.12 / max(an["vrms"], 1e-4)
        if np.abs(y).max() * g > 0.95:
            g = 0.95 / np.abs(y).max()
        an["y"] = antiimage(y * g).astype(np.float32)
        an["word"], an["topic"] = w, t
        an["rhyme"] = rhyme_part(cmu[w][0])
        recs.append(an)
    cs = [r["c"] for r in recs if r["c"] is not None]
    own = float(np.median(cs))
    for r in recs:
        if r["c"] is None:
            r["c"] = own
    # rhyme families: equal rhyme parts; ids by first appearance
    fam = {}
    for r in recs:
        r["r"] = fam.setdefault(r["rhyme"], len(fam))
    nR = len(fam)
    nW = len(recs)
    # the voice table
    voice, start = [], []
    at = 0
    for r in recs:
        start.append(at)
        voice.append(r["y"])
        voice.append(np.zeros(GAP, np.float32))
        at += len(r["y"]) + GAP
    voice = np.concatenate(voice)
    # data
    HDR, WF = 16, 16
    topicAt = [0] * 41
    for r in recs:
        topicAt[r["topic"] + 1] += 1
    for t in range(40):
        topicAt[t + 1] += topicAt[t]
    order = sorted(range(nW), key=lambda j: (recs[j]["r"], j))
    rhymeAt = [0] * (nR + 1)
    for r in recs:
        rhymeAt[r["r"] + 1] += 1
    for q in range(nR):
        rhymeAt[q + 1] += rhymeAt[q]
    off_w = HDR
    off_t = off_w + nW * WF
    off_ra = off_t + 41
    off_rw = off_ra + nR + 1
    off_m = off_rw + nW
    nM = sum(len(r["pos"]) for r in recs)
    D = np.zeros(off_m + 2 * nM, np.float64)
    D[0:14] = [7177, 1, nW, 40, round(own * 100), nR, off_w, off_t, off_ra, off_rw, off_m, WF, SR, nM]
    m0 = 0
    for j, r in enumerate(recs):
        K = len(r["pos"])
        s = start[j]
        D[off_w + j * WF: off_w + (j + 1) * WF] = [s // 16384, s % 16384, len(r["y"]), m0, K, r["on"], r["v1"],
                                                    r["s0"], r["e"], round(r["c"] * 100), r["topic"], r["r"],
                                                    r["lv"], r["h0"], r["h1"], 0]
        D[off_m + 2 * m0: off_m + 2 * (m0 + K): 2] = r["pos"]
        D[off_m + 2 * m0 + 1: off_m + 2 * (m0 + K): 2] = np.round(np.array(r["pit"]) * 100)
        m0 += K
    D[off_t:off_t + 41] = topicAt
    D[off_ra:off_ra + nR + 1] = rhymeAt
    D[off_rw:off_rw + nW] = order
    assert np.all(D == D.astype(np.float32)), "a value doesn't fit a float32 exactly"
    os.makedirs(a.out, exist_ok=True)
    stem = os.path.join(a.out, f"murmur_{a.bank}")
    sf.write(stem + "_voice.wav", voice, SR, subtype="PCM_16")
    sf.write(stem + "_data.wav", D.astype(np.float32), SR, subtype="FLOAT")
    with open(stem + "_words.txt", "w") as f:
        f.write(f"murmur bank {a.bank}: {nW} words, voice {a.from_dir or a.voice}, her note {own:.2f} (MIDI)\n")
        for j, r in enumerate(recs):
            f.write(f"{j}\t{r['word']}\t{TOPICS[r['topic']][0]}\trhyme {r['r']}\n")
    js = dict(own=own, words=[dict(word=r["word"], topic=r["topic"], r=r["r"], start=start[j], n=len(r["y"]),
                                   pos=r["pos"], pit=r["pit"], on=r["on"], v1=r["v1"], h0=r["h0"], h1=r["h1"],
                                   lv=r["lv"], c=r["c"], s0=r["s0"], e=r["e"]) for j, r in enumerate(recs)])
    with open(stem + "_bank.json", "w") as f:
        json.dump(js, f)
    fams = sum(1 for q in range(nR) if rhymeAt[q + 1] - rhymeAt[q] > 1)
    rhymed = sum(rhymeAt[q + 1] - rhymeAt[q] for q in range(nR) if rhymeAt[q + 1] - rhymeAt[q] > 1)
    per = [topicAt[t + 1] - topicAt[t] for t in range(40)]
    print(f"bank {a.bank}: {nW} words ({min(per)}..{max(per)} a topic), {nM} marks, {len(voice) / SR / 60:.1f} min, "
          f"voice {os.path.getsize(stem + '_voice.wav') / 1e6:.1f} MB, data {os.path.getsize(stem + '_data.wav') / 1e6:.2f} MB; "
          f"her note {own:.2f}; {nR} rhyme sounds, {fams} with partners ({rhymed} words)")


if __name__ == "__main__":
    main()
