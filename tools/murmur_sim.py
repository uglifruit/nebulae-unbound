#!/usr/bin/env python3
"""Offline tests of instr/murmur.instr through real Csound (WSL 6.18, the murmur venv for pyin), plus 6.09.1 (m609).

  wsl -u andy -- ~/murmur_venv/bin/python /mnt/c/Users/andyu/Documents/NebulaePD/tools/murmur_sim.py [scenario ...]
  python tools/murmur_sim.py m609

The bank: ~/murmur_bank/words (the full bank 1, tools/murmur_bank.py), or MURMUR_BANK=<dir>. The instrument's
gSwords is pointed there and giSeedFix set, so every render is deterministic. The automation instrument (50) logs
word starts (w_*.txt: time, word, voice, pre-roll rise or 0, j, N, on her line), rises (r_), claims (c_), fails (f_),
vowel landings (v_: time, voice, the vowel's sample time in s) and the Pulse jack's changes (gate_).

  smoke    her own pace: words keep coming, level sane, no NaN, sentences
  say      gates only (Speed at the centre): a word a rise; after four rises the words are pre-rolled and claimed,
           their vowels on the rises
  pitch    TUNE right: each word's vowel on the note (pyin), across notes, the fold into her range
  own      TUNE left: her own pitch, untouched
  hold     HOLD: the vowel stretched; durations
  throat   THROAT: the formants move, the pitch doesn't
  line     CHARM: the 64-word line from the top, the same twice; off: back; CURSE: a new line
  space    SPACE: centre mono at 0; places; a room
  pulse    TALKING: a rise a word; modes
  ears     Source: input onsets say words
  sweep    every control at its extremes: bounded, no NaN
  determ   two renders identical
  cpu      CPU against the factory looper
  listen   a listening set (not a test)
  m609     Csound 6.09.1: compiles, talks, pitch
"""
import json
import math
import os
import subprocess
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import stretch_sim as S   # noqa: E402

OUT = (os.path.join(ROOT, "firmware", "dist", "murmur_sim") if os.name == "nt"
       else os.path.expanduser("~/murmur_sim"))
S.OUT = OUT
INSTR = os.path.join(ROOT, "instr", "murmur.instr")
BANK = os.environ.get("MURMUR_BANK", os.path.expanduser("~/murmur_bank/words"))
SR = 48000
DEF = dict(gkspeed=0.625, gkpitch=0.6, gkloopstart=0.15, gkloopsize=0.45, gkdensity=0, gkwindow=0.5,
           gkoverlap=0.5, gkblend=0.25, gkfreeze=0, gkrecord=0, gksource=0, gkreset=0, gkfilestate=0)
ALTS = "start_alt=0 size_alt=0.5 density_alt=0.5 window_alt=0 overlap_alt=0 blend_alt=0.7 pitch_alt=0"
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print("  %s %s: %s" % ("PASS" if ok else "FAIL", name, detail))


def base(**kw):
    d = dict(DEF)
    d.update(kw)
    return "".join("%s = %s\n" % (k, v) for k, v in d.items())


def alts(**kw):
    d = dict(x.split("=") for x in ALTS.split())
    d.update({k: str(v) for k, v in kw.items()})
    return " ".join("%s=%s" % kv for kv in d.items())


def beats(t0, t1, period, width=0.002):
    """gkreset high for `width` at each beat from t0 to t1."""
    return "gkreset = (kt >= %g && kt < %g && ((kt - %g) %% %g) < %g ? 1 : 0)\n" % (t0, t1, t0, period, width)


def gate_at(times, width=0.002, var="gkreset"):
    if not times:
        return ""
    return "%s = (%s ? 1 : 0)\n" % (var, " || ".join("(kt >= %.5f && kt < %.5f)" % (t, t + width) for t in times))


LOG = r'''
if gkLgW >= 0 then
fprintks "w_NAME.txt", "%.5f %d %d %.5f %d %d %d %d\n", kt, gkLgW, gkLgV, gkLgPre, gkLgJ, gkLgN, gkLgOn, gkB
endif
if gkLgRise == 1 then
fprintks "r_NAME.txt", "%.5f\n", kt
endif
if gkLgClaim >= 0 then
fprintks "c_NAME.txt", "%.5f %d\n", kt, gkLgClaim
endif
if gkLgFail >= 0 then
fprintks "f_NAME.txt", "%.5f %d\n", kt, gkLgFail
endif
if gkLgVow >= 0 then
fprintks "v_NAME.txt", "%.5f %d %.6f\n", kt, gkLgVow, gkLgVowT / sr
endif
kgc changed gkeol
if kgc == 1 then
fprintks "gate_NAME.txt", "%.5f %.0f\n", kt, gkeol
endif
'''


def loadtxt(p, cols):
    return np.loadtxt(p, ndmin=2) if os.path.exists(p) and os.path.getsize(p) else np.zeros((0, cols))


def bank_json():
    return json.load(open(os.path.join(BANK, "murmur_1_bank.json")))


def make(name, secs, auto, alt=ALTS, bank=BANK, extra=None):
    for f in ("w", "r", "c", "f", "v", "gate"):
        p = os.path.join(OUT, "%s_%s.txt" % (f, name))
        if os.path.exists(p):
            os.remove(p)
    csd = S.make_csd(INSTR, name, secs, auto + LOG.replace("NAME", name), sets=alt, wav="dummy.wav")
    s = open(csd).read()
    s = s.replace('gSwords = "/home/alarm/words/"', 'gSwords = "%s/"' % bank.rstrip("/"))
    s = s.replace("giSeedFix = 0 ", "giSeedFix = 1 ")
    if extra:
        s = extra(s)
    open(csd, "w").write(s)
    return csd


def run(name, secs, auto, wav="in_silence.wav", alt=ALTS, bank=BANK, extra=None):
    csd = make(name, secs, auto, alt, bank, extra)
    x, cpu = S.render(csd, os.path.join(OUT, wav), name)
    r = dict(x=x, cpu=cpu)
    r["w"] = loadtxt(os.path.join(OUT, "w_%s.txt" % name), 8)
    r["r"] = loadtxt(os.path.join(OUT, "r_%s.txt" % name), 1)[:, 0] if os.path.exists(os.path.join(OUT, "r_%s.txt" % name)) else np.zeros(0)
    r["c"] = loadtxt(os.path.join(OUT, "c_%s.txt" % name), 2)
    r["f"] = loadtxt(os.path.join(OUT, "f_%s.txt" % name), 2)
    r["v"] = loadtxt(os.path.join(OUT, "v_%s.txt" % name), 3)
    r["gate"] = [tuple(v) for v in loadtxt(os.path.join(OUT, "gate_%s.txt" % name), 2)]
    return r


def stereo_wav(name, left, right):
    import wave
    data = (np.clip(np.stack([left, right], axis=1), -1, 1) * 32767).astype("<i2")
    with wave.open(os.path.join(OUT, name), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


def make_inputs():
    os.makedirs(OUT, exist_ok=True)
    n = 40 * SR
    z = np.zeros(n)
    stereo_wav("in_silence.wav", z, z)
    S.write_wav(os.path.join(OUT, "dummy.wav"), np.zeros(SR), SR)
    l = np.zeros(n)
    for tt in np.arange(2, 38, 0.4):
        i = int(tt * SR)
        l[i:i + 480] = 0.5 * np.exp(-np.arange(480) / 60) * np.sin(np.arange(480) * 0.3)
    stereo_wav("in_hits.wav", l, l)


def seg(x, t0, t1):
    return x[int(t0 * SR):int(t1 * SR)]


def rms(x):
    return float(np.sqrt(np.mean(x ** 2))) if len(x) else 0.0


def db(v):
    return 20 * math.log10(max(v, 1e-12))


def f0_track(x, t0, t1):
    """pyin over [t0, t1) of the mono sum: times, MIDI (nan unvoiced)."""
    import librosa
    y = seg(x.mean(axis=1) if x.ndim == 2 else x, t0, t1).astype(np.float32)
    y24 = librosa.resample(y, orig_sr=SR, target_sr=24000)
    f0, vf, _ = librosa.pyin(y24, fmin=60, fmax=700, sr=24000, frame_length=1024, hop_length=120)
    t = t0 + np.arange(len(f0)) * 120 / 24000
    m = np.where(vf & np.isfinite(f0), 69 + 12 * np.log2(np.where(np.isfinite(f0), f0, 1) / 440), np.nan)
    return t, m


# ---------------------------------------------------------------- scenarios
def sc_smoke():
    print("smoke (her own pace)")
    r = run("smoke", 14, base())
    x, w = r["x"], r["w"]
    pk = float(np.abs(x).max())
    n = len(w)
    check("plays by herself: words keep coming", n >= 12, "%d words in 13 s" % n)
    check("no NaN, level sane", np.all(np.isfinite(x)) and 0.05 < pk <= 1.0, "peak %.2f, rms %.1f dB" % (pk, db(rms(x))))
    gaps = np.diff(w[:, 0]) if n > 2 else np.array([0])
    check("never two words at once at her own pace", gaps.min() > 0.1, "gaps %.2f..%.2f s" % (gaps.min(), gaps.max()))
    js = w[:, 4] if n else []
    check("sentences: positions run 0..N-1", n and all(int(js[k + 1]) in (int(js[k]) + 1, 0) for k in range(n - 1)),
          " ".join("%d/%d" % (j, N) for j, N in zip(w[:12, 4], w[:12, 5])))
    words = [int(v) for v in w[:, 1]]
    check("no word again within 64", len(words) == len(set(words)), "%d words, %d distinct" % (len(words), len(set(words))))


def sc_say():
    print("say (gates only; a beat of 0.5 s from 2 s, a rest at 8 s, again from 9 s)")
    t = list(np.arange(2, 8, 0.5)) + list(np.arange(9, 13, 0.5))
    r = run("say", 14, base(gkspeed=0.5) + gate_at(t))
    w, rr, v, c, f = r["w"], r["r"], r["v"], r["c"], r["f"]
    w = w[(w[:, 3] == 0) | (w[:, 3] < 13.9)]          # (a word aimed past the render's end is still waiting)
    check("a rise for each gate", len(rr) == len(t), "%d rises, %d gates" % (len(rr), len(t)))
    check("a word for each rise, none of her own (words less failed pre-rolls)",
          len(w) - len(f) == len(t) and (len(w) == 0 or w[0, 0] >= 1.99),
          "%d words, %d failed, %d rises" % (len(w), len(f), len(t)))
    pre = w[w[:, 3] > 0] if len(w) else w
    check("after four rises, words are pre-rolled and claimed", len(pre) >= 10 and len(c) == len(pre) - len(f),
          "%d pre-rolled, %d claimed, %d failed (the rest and the end)" % (len(pre), len(c), len(f)))
    check("the failed ones were aimed into the rest or past the end", all((7.6 < tt < 9.0) or tt > 12.6 for tt in f[:, 0]),
          " ".join("%.2f" % tt for tt in f[:, 0]))
    # each claimed word's vowel against its rise
    errs = []
    for tc, vc in c:
        sel = v[(v[:, 1] == vc) & (np.abs(v[:, 2] - tc) < 0.1)] if len(v) else v
        if len(sel):
            errs.append(sel[0, 2] - tc)
    errs = np.array(errs)
    check("claimed vowels land on their rises (median within 3 ms, all within 7 ms)",
          len(errs) >= 8 and np.median(np.abs(errs)) < 0.003 and np.max(np.abs(errs)) < 0.007,
          "median %+.1f ms, worst %.1f ms (n %d)" % (np.median(errs) * 1e3 if len(errs) else -1,
                                                     np.max(np.abs(errs)) * 1e3 if len(errs) else -1, len(errs)))
    un = [tt for tt in rr if not len(c) or np.min(np.abs(c[:, 0] - tt)) > 0.001]
    lat = []
    for tt in un:
        sel = w[(w[:, 0] >= tt - 0.0001) & (w[:, 0] < tt + 0.01)]
        if len(sel):
            lat.append(sel[0, 0] - tt)
    check("an unclaimed rise starts its word at once", len(lat) == len(un) and (not lat or max(lat) < 0.002),
          "%d rises, worst %.1f ms" % (len(un), max(lat) * 1e3 if lat else 0))
    pk = float(np.abs(r["x"]).max())
    check("level sane", np.all(np.isfinite(r["x"])) and 0.05 < pk <= 1, "peak %.2f" % pk)


def sc_pitch():
    print("pitch (TUNE right: on the note)")
    B = bank_json()
    own = B["own"]
    res = []
    for p in (0.55, 0.6, 0.65, 0.7):
        note = 48 + (p - 0.6) * 60
        fold = note + 12 * round((own - note) / 12) if abs(note - own) > 7.5 else note
        r = run("pitch%d" % int(p * 100), 10, base(gkblend=1, gkpitch=p, gkloopsize=0.6))
        x, w = r["x"], r["w"]
        t, m = f0_track(x, 1.0, 10)
        errs = []
        for k in range(len(w) - 1):
            wd = B["words"][int(w[k, 1])]
            t0 = w[k, 0] + wd["pos"][wd["on"]] / 24000
            t1 = w[k, 0] + wd["pos"][wd["v1"]] / 24000
            sel = (t >= t0) & (t < t1) & np.isfinite(m)
            if sel.sum() >= 4:
                errs.append(np.median(m[sel]) - fold)
        errs = np.array(errs)
        res.append((note, fold, errs))
        ok = len(errs) >= 5 and np.median(np.abs(errs)) < 0.3
        check("note %.0f (folded %.0f): vowels on it" % (note, fold), ok,
              "median |err| %.0f c, %d words, worst %.0f c" % (np.median(np.abs(errs)) * 100 if len(errs) else -1, len(errs),
                                                              np.max(np.abs(errs)) * 100 if len(errs) else -1))


def sc_own():
    print("own (TUNE left: her own pitch)")
    B = bank_json()
    r = run("own", 10, base(gkblend=0))
    x, w = r["x"], r["w"]
    t, m = f0_track(x, 1.0, 10)
    errs = []
    for k in range(len(w) - 1):
        wd = B["words"][int(w[k, 1])]
        t0 = w[k, 0] + wd["pos"][wd["on"]] / 24000
        t1 = w[k, 0] + wd["pos"][wd["v1"]] / 24000
        sel = (t >= t0) & (t < t1) & np.isfinite(m)
        if sel.sum() >= 4:
            errs.append(np.median(m[sel]) - wd["c"])
    errs = np.array(errs)
    check("each vowel at her own pitch", len(errs) >= 5 and np.median(np.abs(errs)) < 0.4,
          "median |err| %.0f c over %d words" % (np.median(np.abs(errs)) * 100 if len(errs) else -1, len(errs)))


def gate_highs(g, t0=0, t1=1e9):
    rises, highs = [], []
    for (ta, va), (tb, vb) in zip(g, g[1:]):
        if t0 <= ta < t1 and va == 1:
            rises.append(ta)
            highs.append(tb - ta)
    return rises, highs


def centroid(x, lo=100, hi=8000):
    y = x.mean(axis=1) if x.ndim == 2 else x
    sp = np.abs(np.fft.rfft(y * np.hanning(len(y)))) ** 2
    fr = np.fft.rfftfreq(len(y), 1 / SR)
    m = (fr > lo) & (fr < hi)
    return float((sp[m] * fr[m]).sum() / max(sp[m].sum(), 1e-30))


def sc_hold():
    print("hold (Density: the main vowel stretched)")
    a = run("hold0", 14, base(gkdensity=0))
    b = run("hold8", 14, base(gkdensity=0.8))
    _, ha = gate_highs(a["gate"], 1, 14)
    _, hb = gate_highs(b["gate"], 1, 14)
    exp = 0.8 * 0.8 * 1.6
    da = np.median(ha) if ha else 0
    dbb = np.median(hb) if hb else 0
    check("TALKING (vowel to its end) longer by about the hold", ha and hb and abs((dbb - da) - exp) < 0.12,
          "median %.2f s -> %.2f s (hold %.2f s)" % (da, dbb, exp))
    check("the same words, fewer of them", len(b["w"]) < len(a["w"]) and
          list(b["w"][:5, 1]) == list(a["w"][:5, 1]), "%d -> %d words" % (len(a["w"]), len(b["w"])))
    # a held vowel keeps its pitch (TUNE right)
    c = run("hold8t", 10, base(gkdensity=0.8, gkblend=1))
    B = bank_json()
    t, m = f0_track(c["x"], 1, 10)
    own = B["own"]
    note = 48
    errs = []
    for k in range(len(c["w"]) - 1):
        wd = B["words"][int(c["w"][k, 1])]
        t0 = c["w"][k, 0] + wd["pos"][wd["on"]] / 24000 + 0.1
        sel = (t >= t0) & (t < t0 + 0.8) & np.isfinite(m)
        if sel.sum() > 10:
            errs.append(np.median(m[sel]) - note)
    check("a held vowel stays on the note", errs and np.median(np.abs(errs)) < 0.3,
          "median |err| %.0f c over %d words" % (np.median(np.abs(errs)) * 100 if errs else -1, len(errs)))
    check("no NaN, level sane", np.all(np.isfinite(b["x"])) and np.abs(b["x"]).max() <= 1, "peak %.2f" % np.abs(b["x"]).max())


def sc_throat():
    print("throat (Window: the formants move, the pitch doesn't)")
    B = bank_json()
    cs, es = [], []
    for wv in (0.0, 0.5, 1.0):
        r = run("throat%d" % int(wv * 10), 10, base(gkwindow=wv, gkblend=1, gkoverlap=0))
        x, w = r["x"], r["w"]
        cs.append(centroid(seg(x, 1, 10)))
        t, m = f0_track(x, 1, 10)
        errs = []
        for k in range(len(w) - 1):
            wd = B["words"][int(w[k, 1])]
            t0 = w[k, 0] + wd["pos"][wd["on"]] / 24000
            t1 = w[k, 0] + wd["pos"][wd["v1"]] / 24000
            sel = (t >= t0) & (t < t1) & np.isfinite(m)
            if sel.sum() >= 4:
                errs.append(np.median(m[sel]) - 48)
        es.append(np.median(np.abs(errs)) if errs else 9)
    check("left brighter, right darker (spectral centroid)", cs[0] > 1.1 * cs[1] and cs[2] < 0.9 * cs[1],
          "%.0f / %.0f / %.0f Hz" % tuple(cs))
    check("the pitch stays on the note at every throat", max(es) < 0.3, " ".join("%.0f c" % (e * 100) for e in es))


def seq(r, on=None):
    w = r["w"]
    if on is not None:
        w = w[w[:, 6] == on]
    return [int(v) for v in w[:, 1]]


def sc_line():
    print("line (Freeze = CHARM, Record = CURSE)")
    a = run("line_none", 16, base())
    b = run("line_a", 16, base() + "gkfreeze = (kt >= 3 && kt < 8 ? 1 : 0)\n")
    c = run("line_b", 16, base() + "gkfreeze = (kt >= 5 && kt < 10 ? 1 : 0)\n")
    la, lb = seq(b, 1), seq(c, 1)
    n = min(len(la), len(lb))
    check("CHARM says her line from the top, the same each time", n >= 5 and la[:n] == lb[:n],
          "%s | %s" % (la[:6], lb[:6]))
    oa, on_ = seq(a, 0), seq(b, 0)
    check("let go, she's back on her own talk where she left it", len(on_) >= 8 and on_ == oa[:len(on_)],
          "own words %s... = %s..." % (on_[:8], oa[:8]))
    d = run("line_again", 16, base() + "gkfreeze = ((kt >= 3 && kt < 6) || (kt >= 8 && kt < 12) ? 1 : 0)\n")
    w = d["w"]
    ons = w[w[:, 6] == 1]
    starts = [int(ons[k, 1]) for k in range(len(ons)) if k == 0 or ons[k, 0] - ons[k - 1, 0] > 1.5]
    check("on again: from the top again", len(starts) == 2 and starts[0] == starts[1] == la[0], str(starts))
    e = run("line_curse", 16, base() + "gkfreeze = (kt >= 3 && kt < 14 ? 1 : 0)\ngkrecord = (kt >= 7 ? 1 : 0)\n")
    w = e["w"]
    l1 = [int(v) for v in w[(w[:, 6] == 1) & (w[:, 0] < 7)][:, 1]]
    l2 = [int(v) for v in w[(w[:, 6] == 1) & (w[:, 0] > 7.05)][:, 1]]
    check("CURSE on her line: a new line, from its top", len(l2) >= 4 and l2[:4] != la[len(l1):len(l1) + 4]
          and l2[0] != la[0], "before %s, after %s" % (l1[:4], l2[:4]))
    f = run("line_curse2", 16, base() + "gkfreeze = (kt >= 3 && kt < 14 ? 1 : 0)\ngkrecord = (kt >= 7 ? 1 : 0)\n")
    check("the cursed line is the same in a second render", seq(f) == seq(e), "")


def corr(x):
    l, r = x[:, 0], x[:, 1]
    return float(np.sum(l * r) / math.sqrt(np.sum(l * l) * np.sum(r * r) + 1e-30))


def sc_space():
    print("space (Overlap: centre / places / room)")
    a = run("space0", 12, base(gkoverlap=0, gkloopstart=0.95))
    check("0: dry, in the centre (L = R)", corr(seg(a["x"], 1, 12)) > 0.999, "corr %.4f" % corr(seg(a["x"], 1, 12)))
    s = run("space5s", 12, base(gkoverlap=0.5, gkloopstart=0.0, gkloopsize=0.1))
    x = seg(s["x"], 1, 12)
    bal = db(rms(x[:, 0])) - db(rms(x[:, 1]))
    check("noon, sweet words: all round (balanced, decorrelated)", abs(bal) < 1.5 and corr(x) < 0.9,
          "L-R %.1f dB, corr %.2f" % (bal, corr(x)))
    d = run("space5d", 14, base(gkoverlap=0.5, gkloopstart=0.99, gkloopsize=0.1))
    w = d["w"]
    sides = []
    for k in range(len(w) - 1):
        y = seg(d["x"], w[k, 0], w[k + 1, 0])
        sides.append(db(rms(y[:, 0])) - db(rms(y[:, 1])))
    sides = np.array(sides)
    check("noon, dark words: each from one place (some left, some right, some in front)",
          np.sum(sides > 3) >= 2 and np.sum(sides < -3) >= 2, " ".join("%+.0f" % v for v in sides[:14]))
    # each placed word's far ear is its near ear delayed and shadowed: coherent with it (grit was 0.2-0.4)
    from scipy.signal import coherence
    coh = []
    for k in range(len(w) - 1):
        y = seg(d["x"], w[k, 0] + 0.03, min(w[k + 1, 0], w[k, 0] + 0.5))
        if len(y) < 4096 or abs(db(rms(y[:, 0])) - db(rms(y[:, 1]))) < 3:
            continue
        f, c = coherence(y[:, 0], y[:, 1], fs=SR, nperseg=1024)
        coh.append(float(np.mean(c[(f > 200) & (f < 4000)])))
    check("a placed word's far ear is a clean copy (coherence 200 Hz-4 kHz, most words over 0.9)",
          len(coh) >= 5 and np.median(coh) > 0.9, "median %.2f over %d words" % (np.median(coh) if coh else 0, len(coh)))
    r1 = run("space10", 12, base(gkoverlap=1.0, gkloopstart=0.5, gkspeed=0.55))
    r0 = run("space5", 12, base(gkoverlap=0.5, gkloopstart=0.5, gkspeed=0.55))

    def tail(r):
        w = r["w"]
        e = []
        for k in range(len(w) - 1):
            if w[k + 1, 0] - w[k, 0] > 1.2:
                e.append(rms(seg(r["x"], w[k + 1, 0] - 0.25, w[k + 1, 0] - 0.05)))
        return np.median(e) if e else 0
    check("right: a room (the gaps between words ring)", tail(r1) > 4 * max(tail(r0), 1e-6),
          "%.1f dB vs %.1f dB in the gaps" % (db(tail(r1)), db(tail(r0))))


def sc_pulse():
    print("pulse (TALKING)")
    a = run("pulse0", 12, base())
    ri, hi = gate_highs(a["gate"], 1, 12)
    nv = len([1 for v in a["v"] if v[0] < 11.5])
    check("a rise a word (talking)", abs(len(ri) - nv) <= 1 and len(ri) >= 10, "%d rises, %d vowels" % (len(ri), nv))
    b = run("pulse1s", 12, base(gkloopstart=0, gkloopsize=0.1), alt=alts(overlap_alt=0.5))
    c = run("pulse1d", 12, base(gkloopstart=0.99, gkloopsize=0.1), alt=alts(overlap_alt=0.5))
    check("dark words only: none for sweet words, some for dark", len(gate_highs(b["gate"])[0]) == 0 and
          len(gate_highs(c["gate"])[0]) >= 5, "%d / %d" % (len(gate_highs(b["gate"])[0]), len(gate_highs(c["gate"])[0])))
    d = run("pulse2", 14, base(), alt=alts(overlap_alt=0.9))
    ri, hi = gate_highs(d["gate"], 1, 14)
    ends = int(np.sum(d["w"][:, 4] == d["w"][:, 5] - 1))
    check("sentence ends: one 10 ms pulse a sentence", abs(len(ri) - ends) <= 1 and len(ri) >= 2 and
          all(abs(h - 0.01) < 0.002 for h in hi), "%d pulses, %d sentence ends" % (len(ri), ends))


def sc_ears():
    print("ears (Source: the input's onsets say words)")
    a = run("ears_on", 12, base(gkspeed=0.5, gksource=1), wav="in_hits.wav")
    b = run("ears_off", 12, base(gkspeed=0.5, gksource=0), wav="in_hits.wav")
    hits = [t for t in np.arange(2, 12, 0.4)]
    check("Source on: a rise a hit", abs(len(a["r"]) - len(hits)) <= 1, "%d rises, %d hits" % (len(a["r"]), len(hits)))
    lat = [min(abs(np.array(a["r"]) - h)) for h in hits[:-1]] if len(a["r"]) else [1]
    check("on the hit (within 5 ms)", max(lat) < 0.005, "worst %.1f ms" % (max(lat) * 1e3))
    check("Source off: silent", len(b["w"]) == 0 and rms(b["x"]) < 1e-5, "%d words" % len(b["w"]))


def sc_sweep():
    print("sweep (extremes)")
    bad = []
    combos = [dict(gkpitch=-0.3, gkblend=1, gkwindow=0, gkdensity=1, gkoverlap=1, gkloopsize=1, gkspeed=1),
              dict(gkpitch=1.3, gkblend=1, gkwindow=1, gkdensity=1, gkoverlap=1, gkloopsize=0, gkspeed=0),
              dict(gkpitch=1.3, gkblend=0.5, gkwindow=0, gkdensity=0, gkoverlap=0, gkloopstart=1, gkspeed=1),
              dict(gkpitch=-0.3, gkblend=0, gkwindow=1, gkdensity=0.5, gkoverlap=0.7, gkloopstart=0, gkspeed=0.97)]
    for k, cb in enumerate(combos):
        r = run("sweep%d" % k, 10, base(**cb) + beats(2, 10, 0.13), alt=alts(window_alt=0.5, blend_alt=1))
        x = r["x"]
        pk = float(np.abs(x).max())
        if not np.all(np.isfinite(x)) or pk > 1 or pk < 0.01:
            bad.append((k, pk))
        print("    %d: peak %.2f, %d words" % (k, pk, len(r["w"])))
    check("every extreme: plays, bounded, no NaN", not bad, str(bad))


def sc_determ():
    print("determ")
    a = run("det_a", 8, base() + beats(4, 8, 0.3))
    b = run("det_b", 8, base() + beats(4, 8, 0.3))
    check("two renders identical", np.array_equal(a["x"], b["x"]), "")


def sc_cpu():
    print("cpu (against the factory looper; median of 3 rounds)")
    lp = "gkspeed = 0.625\ngkdensity = 0.5\ngkloopsize = 0.6\ngkblend = 0.85\n"
    jobs = (("default", base()), ("busy", base(gkdensity=0.6, gkoverlap=0.8, gkblend=1, gkwindow=0.2) +
                                  beats(1.5, 20, 0.11)))
    rats = {k: [] for k, _ in jobs}
    looper = lambda: S.render(S.make_csd(S.LOOPER, "looper", 20, lp, sets="start_alt=0", wav="dummy.wav"),
                              os.path.join(OUT, "in_silence.wav"), "looper")[1]
    for _ in range(3):
        for name, auto in jobs:
            a = looper()
            c = run("cpu_" + name, 20, auto)["cpu"]
            b = looper()
            rats[name].append(2 * c / (a + b))
    rat = {k: float(np.median(v)) for k, v in rats.items()}
    print("  ratios: " + "; ".join("%s %s" % (k, " ".join("%.2f" % x for x in v)) for k, v in rats.items()))
    check("CPU within 1.5x the factory looper (%s)" % ", ".join("%s %.2fx" % kv for kv in rat.items()),
          max(rat.values()) < 1.5, "")


def render609(name, secs, auto, al=ALTS):
    bank = os.environ.get("MURMUR_BANK609", os.path.join(OUT, "bank609"))
    files = [os.path.join(bank, "murmur_1_voice.wav"), os.path.join(bank, "murmur_1_data.wav")]
    csd = make(name, secs, auto, al, bank, extra=lambda s: s.replace('gSwords = "%s/"' % bank.rstrip("/"), 'gSwords = ""'))
    out = os.path.join(OUT, name + ".wav")
    env = dict(os.environ, CS609_MEM="512", CS609_FILES=",".join(files + [os.path.join(OUT, "dummy.wav")]))
    subprocess.run(["node", os.path.join(ROOT, "tools", "run_csound609.js"), csd, str(secs), out], env=env,
                   capture_output=True, text=True, errors="replace")
    return out


def sc_m609():
    print("m609 (Csound 6.09.1)")
    bank = os.environ.get("MURMUR_BANK609", os.path.join(OUT, "bank609"))
    files = [os.path.join(bank, "murmur_1_voice.wav"), os.path.join(bank, "murmur_1_data.wav")]
    outs = []
    for name, auto, al in (("m609", base() + beats(5, 8, 0.4), ALTS),
                           ("m609p", base(gkblend=1, gkpitch=0.6, gkwindow=0.3, gkdensity=0.5), alts(window_alt=0.4))):
        csd = make(name, 8, auto, al, bank, extra=lambda s: s.replace('gSwords = "%s/"' % bank.rstrip("/"), 'gSwords = ""'))
        out = os.path.join(OUT, name + ".wav")
        env = dict(os.environ, CS609_MEM="512", CS609_FILES=",".join(files + [os.path.join(OUT, "dummy.wav")]))
        rr = subprocess.run(["node", os.path.join(ROOT, "tools", "run_csound609.js"), csd, "8", out], env=env,
                            capture_output=True, text=True, errors="replace")
        info = [ln for ln in rr.stdout.splitlines() if ln.startswith("###") or "murmur:" in ln]
        print("  " + " / ".join(info))
        ok = any("compileOrc returned 0" in ln for ln in info)
        if not ok:
            print("\n".join(rr.stdout.splitlines()[-30:]))
        outs.append((ok, S.read_wav(out) if os.path.exists(out) else np.zeros((SR, 2))))
    (ok1, x), (ok2, y) = outs
    pk1, pk2 = float(np.abs(x).max()), float(np.abs(y).max())
    act = [rms(seg(x, t, t + 1)) for t in range(1, 8)]
    check("6.09: compiles, talks every second, no NaN", ok1 and ok2 and min(act) > 1e-3 and np.all(np.isfinite(x))
          and np.all(np.isfinite(y)) and pk1 <= 1 and pk2 <= 1,
          "peaks %.2f %.2f, rms per s %s" % (pk1, pk2, " ".join("%.0f" % db(a) for a in act)))
    # the pitch on the note (C3) in 6.09: autocorrelation over loud stretches
    v = y.mean(axis=1)
    fs = []
    for t in np.arange(1.5, 7.5, 0.05):
        z = seg(v, t, t + 0.04)
        if rms(z) < 0.02:
            continue
        ac = np.correlate(z, z, "full")[len(z) - 1:]
        lo, hi = int(SR / 400), int(SR / 70)
        k = lo + int(np.argmax(ac[lo:hi]))
        if ac[k] > 0.5 * ac[0]:
            fs.append(SR / k)
    f = np.median(fs) if fs else 0
    want = 440 * 2 ** ((48 - 69) / 12)
    check("6.09: on the note C3 (or an octave of it)", fs and min(abs(1200 * math.log2(f * m / want)) for m in (0.5, 1, 2)) < 40,
          "%.1f Hz (C3 %.1f), %d frames" % (f, want, len(fs)))


def sc_couplet():
    print("couplet (every second sentence ends on a rhyme for the one before)")
    B = bank_json()
    r = run("couplet", 40, base(gkloopsize=0.5))
    w = r["w"]
    said = [int(v) for v in w[:, 1]]
    ends = [k for k in range(len(w)) if w[k, 4] == w[k, 5] - 1]
    fam = {}
    for i, wd in enumerate(B["words"]):
        fam.setdefault(wd["r"], []).append(i)
    pairs = [(said[ends[k]], said[ends[k + 1]], ends[k + 1]) for k in range(0, len(ends) - 1, 2)]
    # a rhyme was possible: a family member other than the first line's word, not among the 16 words before
    can = [(a, b) for a, b, kb in pairs
           if any(x != a and x not in said[max(0, kb - 16):kb] for x in fam[B["words"][a]["r"]])]
    hit = [(a, b) for a, b in can if B["words"][a]["r"] == B["words"][b]["r"]]
    check("second lines rhyme where a rhyme exists", len(can) >= 3 and len(hit) >= 0.8 * len(can),
          "%d of %d (%s)" % (len(hit), len(can), ", ".join("%s/%s" % (B["words"][a]["word"], B["words"][b]["word"]) for a, b in hit[:6])))


def image_db(x, flo=12500):
    """worst and median 20 ms frame ratio of flo-20 kHz to 2-11 kHz (the 24 kHz bank's mirror images)."""
    y = x.mean(axis=1) if x.ndim == 2 else x
    fr = 960
    f = np.fft.rfftfreq(fr, 1 / SR)
    hi, lo, r = (f > flo) & (f < 20000), (f > 2000) & (f < 11000), []
    for k in range(0, len(y) - fr, fr // 2):
        z = y[k:k + fr]
        if rms(z) < 0.01:
            continue
        s = np.abs(np.fft.rfft(z * np.hanning(fr))) ** 2
        r.append(10 * math.log10(max(s[hi].sum() / max(s[lo].sum(), 1e-20), 1e-20)))
    return (max(r), float(np.median(r))) if r else (-99, -99)


def third_oct(y):
    sp = np.abs(np.fft.rfft(y * np.hanning(len(y)))) ** 2
    f = np.fft.rfftfreq(len(y), 1 / SR)
    out = []
    c = 125.0
    while c < 8000:
        m = (f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6))
        out.append(10 * math.log10(max(sp[m].sum(), 1e-30)))
        c *= 2 ** (1 / 3)
    return np.array(out)


def sc_clean():
    print("clean (no whistle above 12 kHz; the wrap doesn't colour an ear)")
    worst = []
    # (Throat left reads the bank 1.37x faster: her sibilants really move up to ~14 kHz, and the mirror to ~18 kHz)
    for name, kw, flo in (("clean_def", {}, 12500), ("clean_throat", dict(gkwindow=0, gkblend=0.8), 16500),
                          ("clean_sib", dict(gkloopstart=0.45), 12500)):
        r = run(name, 12, base(**kw))
        w, m = image_db(seg(r["x"], 1, 12), flo)
        worst.append(w)
        print("    %s: images worst %.1f dB, median %.1f dB" % (name, w, m))
    check("the 24 kHz bank's mirror images stay 38 dB under the voice", max(worst) < -38, " ".join("%.1f" % v for v in worst))
    d = run("clean_dry", 12, base(gkoverlap=0, gkloopstart=0, gkloopsize=0.1))
    s = run("clean_wrap", 12, base(gkoverlap=0.5, gkloopstart=0, gkloopsize=0.1))
    ref = third_oct(seg(d["x"], 1, 12)[:, 0])
    dev = [third_oct(seg(s["x"], 1, 12)[:, ch]) - ref for ch in (0, 1)]
    rip = [float(np.max(v - np.median(v)) - np.min(v - np.median(v))) for v in dev]
    check("sweet words all round: each ear within 6 dB of the dry voice per third octave (125 Hz-8 kHz)",
          max(rip) < 6, "left %.1f dB, right %.1f dB" % tuple(rip))


def sc_banks():
    print("banks (File: the next bank; held 1 s: the first)")
    two = os.path.join(OUT, "two_banks")
    os.makedirs(two, exist_ok=True)
    import shutil
    for f in ("voice", "data"):
        shutil.copy(os.path.join(BANK, "murmur_1_%s.wav" % f), os.path.join(two, "murmur_1_%s.wav" % f))
        shutil.copy(os.path.join(BANK, "murmur_1_%s.wav" % f), os.path.join(two, "murmur_3_%s.wav" % f))
    fs = "gkfilestate = ((kt >= 4 && kt < 4.1) || (kt >= 8 && kt < 9.3) ? 1 : 0)\n"
    r = run("banks", 12, base() + fs, bank=two)
    w = r["w"]
    b = [(round(t, 1), int(k)) for t, k in zip(w[:, 0], w[:, 7])]
    ok = all(k == 0 for t, k in b if t < 4.1) and any(k == 1 for t, k in b if 4.1 < t < 8.95) and         all(k == 1 for t, k in b if 4.4 < t < 8.95) and all(k == 0 for t, k in b if t > 9.05)
    check("two banks found (1 and 3); File: next; held 1 s: the first", ok, " ".join("%.1f:%d" % v for v in b))
    check("plays on through the switches, no NaN", np.all(np.isfinite(r["x"])) and rms(seg(r["x"], 4, 12)) > 1e-3, "")


def sc_alt():
    print("alt (scale, sentence length, level)")
    B = bank_json()
    # C#3 with major: C3 or D3
    r = run("alt_scale", 10, base(gkblend=1, gkpitch=0.6 + 1 / 60), alt=alts(window_alt=0.25))
    t, m = f0_track(r["x"], 1, 10)
    errs = []
    for k in range(len(r["w"]) - 1):
        wd = B["words"][int(r["w"][k, 1])]
        t0 = r["w"][k, 0] + wd["pos"][wd["on"]] / 24000
        t1 = r["w"][k, 0] + wd["pos"][wd["v1"]] / 24000
        sel = (t >= t0) & (t < t1) & np.isfinite(m)
        if sel.sum() >= 4:
            errs.append(np.median(m[sel]))
    med = np.median(errs) if errs else 0
    check("a scale (major): C#3 sings on C3 or D3", errs and min(abs(med - 48), abs(med - 50)) < 0.3,
          "median %.2f (C#3 = 49)" % med)
    r = run("alt_sent", 10, base(), alt=alts(start_alt=2.5 / 9))
    Ns = set(int(v) for v in r["w"][:, 5])
    check("sentence length fixed at 2 (alt Start)", Ns == {2}, str(sorted(Ns)))
    lo = run("alt_lvl0", 8, base(), alt=alts(blend_alt=0))
    hi = run("alt_lvl1", 8, base(), alt=alts(blend_alt=1))
    d = db(rms(seg(hi["x"], 1, 8))) - db(rms(seg(lo["x"], 1, 8)))
    check("level (alt Blend): quiet to loud", d > 10 and np.abs(hi["x"]).max() <= 1, "%.1f dB apart" % d)


def sc_listen():
    print("listen (a listening set; not a test)")
    dst = os.path.join(OUT, "listen")
    os.makedirs(dst, exist_ok=True)
    jobs = [
        ("01_her_own_pace", 24, base()),
        ("02_on_a_beat", 24, base(gkspeed=0.5, gkblend=0.6) + beats(2, 24, 0.5)),
        ("03_sweet_chant", 20, base(gkloopstart=0.05, gkloopsize=0.1, gkspeed=0.66)),
        ("04_dark_wander", 24, base(gkloopstart=0.92, gkloopsize=0.7)),
        ("05_sung_hold", 24, base(gkblend=1, gkdensity=0.7, gkoverlap=0.8) +
         "kst = int((kt - 1) / 2) % 3\ngkpitch = 0.6 + (kst == 1 ? 4 / 60 : (kst == 2 ? 7 / 60 : 0))\n"),
        ("06_throat_sweep", 24, base(gkblend=0.8) + "gkwindow = (kt - 1) / 23\n"),
        ("07_fast_beat", 20, base(gkspeed=0.5, gkblend=0.9) + beats(2, 20, 0.25)),
        ("08_line", 24, base() + "gkfreeze = (kt >= 2 ? 1 : 0)\n"),
    ]
    only = os.environ.get("LISTEN_FROM", "")
    for name, secs, auto in jobs:
        if name < only:
            continue
        r = run(name, secs, auto)
        import shutil
        shutil.copy(os.path.join(OUT, name + ".wav"), os.path.join(dst, name + ".wav"))
        print("  %s: %d words" % (name, len(r["w"])))


def main():
    os.makedirs(OUT, exist_ok=True)
    make_inputs()
    want = sys.argv[1:] or ["smoke", "say", "pitch", "own", "hold", "throat", "line", "space", "pulse", "ears",
                            "couplet", "clean", "banks", "alt", "sweep", "determ"]
    for w in want:
        globals()["sc_" + w]()
    print("\n%d/%d passed" % (sum(RESULTS), len(RESULTS)))
    sys.exit(0 if all(RESULTS) else 1)


if __name__ == "__main__":
    main()
