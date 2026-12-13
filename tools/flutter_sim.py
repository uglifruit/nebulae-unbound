#!/usr/bin/env python3
"""Offline tests of instr/flutter.instr through real Csound (WSL 6.18 + numpy), plus Csound 6.09.1 (m609).

  wsl -u andy -- python3 /mnt/c/Users/andyu/Documents/NebulaePD/tools/flutter_sim.py [scenario ...]
  python tools/flutter_sim.py m609

The automation instrument (instr 50) logs every k-cycle with events (time, A fired, B fired, coincidences,
register 1s, register A, register B, step A, step B) to ev_<name>.txt, the state every 20 ms to st_<name>.txt,
the Pulse jack's changes to gate_<name>.txt, and the two filters' raw outputs to raw_<name>.raw. The instrument
has no random numbers: every render is deterministic.

  smoke      defaults: it starts by itself, plays, bounded
  ping       PING mode: each filter rings after a ping and decays
  pitch      1 V/oct: the ring at the root over 5 octaves, short and long rings
  ring       Start: ring time rises smoothly to self-oscillation (steady, bounded)
  comp       ring time the same across the keyboard
  cross      DUET: one ping makes the other filter answer, and so on
  autonomy   PATTERN: sustained activity; short rings: it dies away
  divider    Speed: the event rate follows f / D
  fm         Window: from clean to sidebands and chaos
  step       Blend: pitch patterns on the scale; Record locks them into a loop
  sense      small changes of resonance change the rhythm; a survey of behaviours
  stereo     A left, B right
  input      Source: the input pings the filters and drives the system
  hush       File held 1 s: silence; a ping restarts
  modes      File steps PING, DUET, PATTERN, SWARM
  pulse      10 ms gates, >= 10 ms apart, from each source
  determ     two renders identical
  stepclick  a register step (pitch step in a ring) is not a click: the filters glide ~2 ms
  sweep      every control at its extremes: bounded, no NaN; CPU against the factory looper
  listen     a listening set in firmware/dist/flutter_sim/listen/ (not a test)
  m609       Csound 6.09.1: compiles, plays, pitch, no NaN
"""
import math
import os
import subprocess
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import stretch_sim as S   # noqa: E402
from radiate_sim import steps, pulses   # noqa: E402

OUT = (os.path.join(ROOT, "firmware", "dist", "flutter_sim") if os.name == "nt"
       else os.path.expanduser("~/flutter_sim"))
S.OUT = OUT
INSTR = os.path.join(ROOT, "instr", "flutter.instr")
SR = 48000
C4 = 261.6256
DEF = dict(gkspeed=0.5, gkpitch=0.6, gkloopstart=0.5, gkloopsize=0.5, gkdensity=0.5, gkwindow=0.15,
           gkoverlap=0.597, gkblend=0.3, gkfreeze=0, gkrecord=0, gksource=0, gkreset=0, gkfilestate=0)
ALTS = ("start_alt=0.3 size_alt=0.3 density_alt=0.6 window_alt=0.5 overlap_alt=0.08 blend_alt=0.4167 "
        "pitch_alt=0")
RESULTS = []
MODES = ["PING", "DUET", "PATTERN", "SWARM"]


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


def mode(m, t0=1.1, hold=None):
    """File presses from the load mode (PATTERN) to mode m (0 PING .. 3 SWARM), 60 ms apart from t0; hold = (t1, t2)
    adds a File hold (a hush after 1 s) to the same expression (two assignments would overwrite each other)."""
    n = (m - 2) % 4
    terms = ["(kt > %g && kt < %g)" % (t0 + 0.06 * k, t0 + 0.06 * k + 0.03) for k in range(n)]
    if hold:
        terms.append("(kt > %g && kt < %g)" % hold)
    if not terms:
        return ""
    return "gkfilestate = (" + " || ".join(terms) + " ? 1 : 0)\n"


def sclz(i):
    return (i + 0.5) / 6


def pitch_off(st):
    """Density / Overlap value for an offset of st semitones."""
    return 0.5 + st / 72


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
    # clicks: a short burst on the left every 0.5 s from 2 s, on the right every 0.75 s from 2.2 s
    l, r = np.zeros(n), np.zeros(n)
    for t in np.arange(2, 38, 0.5):
        i = int(t * SR)
        l[i:i + 48] = 0.6 * np.exp(-np.arange(48) / 8)
    for t in np.arange(2.2, 38, 0.75):
        i = int(t * SR)
        r[i:i + 48] = 0.6 * np.exp(-np.arange(48) / 8)
    stereo_wav("in_clicks.wav", l, r)


LOG = r'''
if gkNa + gkNb + gkNco + gkNreg > 0 then
fprintks "ev_NAME.txt", "%.5f %.0f %.0f %.0f %.0f %.0f %.0f %.2f %.2f\n", kt, gkNa, gkNb, gkNco, gkNreg, gkRegA, gkRegB, gkStA, gkStB
endif
kst metro 50
if kst == 1 then
fprintks "st_NAME.txt", "%.4f %.0f %.3f %.3f %.0f %.0f %.2f %.2f %.4f %.4f\n", kt, gkMode, gkLvA, gkLvB, gkRegA, gkRegB, gkStA, gkStB, gkKA, gkKB
endif
kgc changed gkeol
if kgc == 1 then
fprintks "gate_NAME.txt", "%.5f %.0f\n", kt, gkeol
endif
fout "raw_NAME.raw", 0, gaA, gaB
'''


def loadtxt(p, cols):
    return np.loadtxt(p, ndmin=2) if os.path.exists(p) and os.path.getsize(p) else np.zeros((0, cols))


def run(name, secs, auto, wav="in_silence.wav", alt=ALTS):
    """Render; returns dict(x=output, raw=(A, B), ev, st, gate, cpu)."""
    for f in ("ev_%s.txt", "st_%s.txt", "gate_%s.txt", "raw_%s.raw"):
        p = os.path.join(OUT, f % name)
        if os.path.exists(p):
            os.remove(p)
    csd = S.make_csd(INSTR, name, secs, auto + LOG.replace("NAME", name), sets=alt, wav="dummy.wav")
    x, cpu = S.render(csd, os.path.join(OUT, wav), name)
    r = dict(x=x, cpu=cpu)
    d = np.fromfile(os.path.join(OUT, "raw_%s.raw" % name), "<f4").astype(float)
    r["raw"] = d[:len(d) // 2 * 2].reshape(-1, 2)
    r["ev"] = loadtxt(os.path.join(OUT, "ev_%s.txt" % name), 9)
    r["st"] = loadtxt(os.path.join(OUT, "st_%s.txt" % name), 10)
    r["gate"] = [tuple(v) for v in loadtxt(os.path.join(OUT, "gate_%s.txt" % name), 2)]
    return r


def win(a, t0, t1):
    return a[(a[:, 0] >= t0) & (a[:, 0] < t1)] if len(a) else a


def rms(x, t0, t1):
    s = x[int(t0 * SR):int(t1 * SR)]
    return float(np.sqrt(np.mean(s ** 2))) if len(s) else 0.0


def db(v):
    return 20 * math.log10(max(v, 1e-12))


def peakf(x, want, span=0.06):
    n = 1 << 18
    seg = x[:n] * np.hanning(min(len(x), n))
    sp = np.abs(np.fft.rfft(seg, n))
    fr = np.fft.rfftfreq(n, 1 / SR)
    m = (fr > want * (1 - span)) & (fr < want * (1 + span))
    i = np.argmax(np.where(m, sp, 0))
    d = 0
    if 0 < i < len(sp) - 1:
        a, b, c = np.log(sp[i - 1:i + 2] + 1e-12)
        d = 0.5 * (a - c) / (a - 2 * b + c)
    return (i + d) * SR / n


def t60(y, t0, t1=None, floor_db=-50):
    """the ring's T60 from a straight-line fit of its 5 ms rms envelope (dB) between -3 and -35 dB of its peak."""
    seg = y[int(t0 * SR):int(t1 * SR) if t1 else None]
    h = int(0.005 * SR)
    env = np.array([np.sqrt(np.mean(seg[i:i + h] ** 2)) for i in range(0, len(seg) - h, h)])
    e = 20 * np.log10(env + 1e-12)
    pk = int(np.argmax(e))
    e = e[pk:]
    tt = np.arange(len(e)) * 0.005
    m = (e < e[0] - 3) & (e > e[0] - 35) & (e > floor_db)
    if m.sum() < 4:
        return 0.0
    a = np.polyfit(tt[m], e[m], 1)[0]
    return -60 / a if a < 0 else 99.0


def sc_smoke():
    print("smoke (defaults)")
    r = run("smoke", 12, base())
    x = r["x"]
    ev = r["ev"]
    pk = float(np.abs(x).max())
    check("defaults: starts by itself (a ping at load), events keep coming, level sane, no NaN",
          len(win(ev, 6, 12)) > 5 and 0.05 < pk < 1 and not np.isnan(x).any(),
          "%d event blocks, peak %.3f, rms %.1f dB, raw peak A %.2f B %.2f" % (len(ev), pk, db(rms(x, 2, 12)),
                                                                             np.abs(r["raw"][:, 0]).max(), np.abs(r["raw"][:, 1]).max()))


def target_t60(x):
    return 0.04 * math.exp(6.2146081 * min(x, 0.85) / 0.85)


def fires(ev, col, t0=0, t1=1e9):
    """times of fires of filter A (col 1) or B (col 2), one entry per fire."""
    e = win(ev, t0, t1)
    out = []
    for row in e:
        out += [row[0]] * int(row[col])
    return np.array(out)


def classify(ev, t0, t1):
    seq = sorted([("A", t) for t in fires(ev, 1, t0, t1)] + [("B", t) for t in fires(ev, 2, t0, t1)], key=lambda v: v[1])
    n = len(seq)
    rate = n / (t1 - t0)
    if n == 0:
        return "silent", rate, 0
    if rate > 60:
        return "drone", rate, 0
    sym = [s for s, _ in seq[1:]]
    ioi = [b - a for (_, a), (_, b) in zip(seq, seq[1:])]
    for p in range(1, min(65, len(ioi) // 3)):
        m = sum(1 for i in range(len(ioi) - p) if sym[i] == sym[i + p] and abs(ioi[i] - ioi[i + p]) < 0.003)
        if m >= 0.9 * (len(ioi) - p):
            return "periodic", rate, p
    return "complex", rate, 0


HOLD = "gkfilestate = (kt > %g && kt < %g ? 1 : 0)\n"     # a File hold (hush after 1 s)


def sc_ping():
    print("ping (PING mode: two percussion voices)")
    r = run("ping", 8, base(gkwindow=0, gkblend=0) + mode(0))
    a, b = r["raw"][:, 0], r["raw"][:, 1]
    ta, tb = t60(a, 1.3), t60(b, 1.3)
    want = target_t60(0.5)
    late = max(np.abs(a[int(7 * SR):]).max(), np.abs(b[int(7 * SR):]).max()) / max(np.abs(a).max(), 1e-9)
    n = len(r["ev"])
    check("each filter rings after its ping and decays (T60 A %.2f s, B %.2f s, set %.2f s); no automatic pings (fires %d, only "
          "from the rings themselves); quiet after (%.0f dB at 7 s)" % (ta, tb, want, n, db(late)),
          abs(ta / want - 1) < 0.2 and abs(tb / want - 1) < 0.2 and db(late) < -40, "")


def sc_pitch():
    print("pitch (1 V/oct, short and long rings)")
    errs = []
    for res in (0.3, 0.75):
        for p in (0.2, 0.4, 0.6, 0.8, 1.0):
            r = run("pitch", 3, base(gkloopstart=res, gkwindow=0, gkblend=0, gkpitch=p) + mode(0))
            a = r["raw"][int(1.32 * SR):int((1.32 + min(0.6, target_t60(res))) * SR), 0]
            want = C4 * 2 ** ((p - 0.6) * 5)
            errs.append(1200 * math.log2(peakf(a, want, 0.05) / want))
    check("the ring sounds at the root, C2 .. C6, short (0.3) and long (0.75) rings, within 3 cents", max(abs(e) for e in errs) < 3,
          " ".join("%+.2f" % e for e in errs))
    r = run("pitchoff", 3, base(gkloopstart=0.6, gkwindow=0, gkblend=0, gkdensity=pitch_off(-5), gkoverlap=pitch_off(4)) + mode(0))
    fa = peakf(r["raw"][int(1.32 * SR):int(2.3 * SR), 0], C4 * 2 ** (-5 / 12), 0.05)
    fb = peakf(r["raw"][int(1.32 * SR):int(2.3 * SR), 1], C4 * 2 ** (4 / 12), 0.05)
    check("Density / Overlap offsets (pentatonic: -5 -> the nearest degree G3, +4 -> E4)", abs(1200 * math.log2(fa / (C4 * 2 ** (-5 / 12)))) < 3
          and abs(1200 * math.log2(fb / (C4 * 2 ** (4 / 12)))) < 3, "A %.2f Hz, B %.2f Hz" % (fa, fb))


def sc_ring():
    print("ring (Start: ring time, then self-oscillation)")
    ts = []
    for s in (0.1, 0.25, 0.4, 0.55, 0.7):
        r = run("ring", 7, base(gkloopstart=s, gkwindow=0, gkblend=0) + mode(0))
        ts.append(t60(r["raw"][:, 0], 1.3))
    want = [target_t60(s) for s in (0.1, 0.25, 0.4, 0.55, 0.7)]
    check("ring time rises smoothly with Start and lands on the set time (within 20 %)",
          all(b > a for a, b in zip(ts, ts[1:])) and all(abs(t / w - 1) < 0.2 for t, w in zip(ts, want)),
          " ".join("%.2f/%.2f" % tw for tw in zip(ts, want)))
    r = run("ringosc", 8, base(gkloopstart=0.95, gkwindow=0, gkblend=0) + mode(0))
    a = r["raw"][:, 0]
    l1, l2 = rms(a, 3, 4), rms(a, 7, 8)
    check("past the top: self-oscillation, steady (within 0.5 dB) and bounded (peak %.2f)" % np.abs(a).max(),
          abs(db(l2) - db(l1)) < 0.5 and np.abs(a).max() < 2.5 and l1 > 0.1, "%.1f / %.1f dB" % (db(l1), db(l2)))


def sc_comp():
    print("comp (the same ring time across the keyboard)")
    ts = []
    for p in (0.2, 0.4, 0.6, 0.8, 1.0):
        r = run("comp", 6, base(gkloopstart=0.5, gkwindow=0, gkblend=0, gkpitch=p) + mode(0))
        ts.append(t60(r["raw"][:, 0], 1.3))
    want = target_t60(0.5)
    check("Start 0.5: T60 within 20 %% of %.2f s from C2 to C6" % want, all(abs(t / want - 1) < 0.2 for t in ts),
          " ".join("%.2f" % t for t in ts))


def sc_cross():
    print("cross (DUET: the filters answer each other)")
    auto = base(gkloopstart=0.5, gkloopsize=0.5, gkblend=0, gkwindow=0) + mode(1, hold=(1.5, 2.7)) + pulses(4.0)
    r = run("cross", 16, auto)
    ev = r["ev"]
    quiet = len(win(ev, 2.6, 4.0))
    fa, fb = fires(ev, 1, 4.0), fires(ev, 2, 4.0)
    # every fire after the first is an answer: the other filter fired within D cycles (+ the ring's start) before
    da = 32 / C4 + 0.01
    db_ = 32 / (C4 * 2 ** (7 / 12)) + 0.01
    ans_a = np.mean([np.any((t - fb > 0) & (t - fb < da + 0.03)) for t in fa[1:]]) if len(fa) > 1 else 0
    # B's fires: each inside a ring an A fire started (a long ring answers several times: within its audible time)
    ring = target_t60(0.5) * 25 / 60 + db_
    ans_b = np.mean([np.any((t - fa > 0) & (t - fa < ring)) for t in fb]) if len(fb) else 0
    first = len(fb) and len(fa) and fb[0] > fa[0]
    check("hushed, one Reset ping starts a conversation: A first, then B answers inside the rings A starts, and A answers B "
          "(%d / %d fires; answers %.0f %% / %.0f %%)" % (len(fa), len(fb), 100 * ans_a, 100 * ans_b),
          quiet == 0 and first and len(fb) > 3 and len(fa) > 3 and ans_a > 0.9 and ans_b > 0.9, "")


def sc_autonomy():
    print("autonomy (PATTERN keeps going; short rings die away)")
    r = run("auto", 32, base())
    n = [len(fires(r["ev"], 1, t, t + 5)) + len(fires(r["ev"], 2, t, t + 5)) for t in (5, 15, 26)]
    check("defaults: activity all the way (fires per 5 s at 5 / 15 / 26 s)", min(n) > 5, " ".join(str(v) for v in n))
    r = run("extinct", 12, base(gkloopstart=0.2, gkloopsize=0.2))
    late = len(win(r["ev"], 4, 12))
    check("short rings: it dies away by itself (no fires after 4 s, %.0f dB at 10 s)" % db(rms(r["x"][:, 0], 10, 12)),
          late == 0 and rms(r["x"][:, 0], 10, 12) < 1e-4, "")


def sc_divider():
    print("divider (Speed)")
    out = []
    for sp in (0.3, 0.5, 0.7):
        r = run("div", 14, base(gkspeed=sp, gkloopstart=0.75, gkloopsize=0.75, gkblend=0, gkwindow=0))
        d = 2 ** (10 * (1 - sp))
        f = len(fires(r["ev"], 1, 4, 14)) / 10
        out.append((f, C4 / d))
    check("the event rate follows f / D (A's fires within 10 %% at D = 128, 32, 8)", all(abs(f / w - 1) < 0.1 for f, w in out),
          " ".join("%.2f/%.2f" % fw for fw in out))


def sc_fm():
    print("fm (Window: cross-FM)")
    dev, flat = [], []
    for w in (0, 0.3, 0.6, 1.0):
        r = run("fm", 8, base(gkwindow=w, gkblend=0, gkloopstart=0.95, gkloopsize=0.95) + mode(3))
        st = win(r["st"], 3, 8)
        dev.append(float(np.std(1200 * np.log2(st[:, 2] / C4))))
        sp = np.abs(np.fft.rfft(r["raw"][3 * SR:8 * SR, 0])) ** 2
        fr = np.fft.rfftfreq(5 * SR, 1 / SR)
        h = fr / C4
        on = np.abs(h - np.round(h)) < 0.03 * np.maximum(np.round(h), 1)
        flat.append(float(sp[~on & (fr > 30)].sum() / sp[fr > 30].sum()))
    check("Window: A's pitch moves more and more (sd of its frequency in cents) and its energy spreads off its own "
          "harmonics (sidebands)", dev[0] < 1 and all(b > a for a, b in zip(dev, dev[1:])) and flat[0] < 0.1 and flat[-1] > 0.5
          and flat[1] > flat[0], "sd %s; energy off the harmonics %s" % (" ".join("%.1f" % v for v in dev), " ".join("%.2f" % v for v in flat)))


def sc_step():
    print("step (Blend; the scale; Record locks the pattern)")
    r = run("step", 20, base(gkblend=0.6, gkwindow=0))
    st = win(r["st"], 3, 20)
    vals = sorted(set(np.round(st[:, 6], 1)))
    pent = all(any(abs((v % 1200) - d) < 0.5 or abs((v % 1200) - d - 1200) < 0.5 for d in (0, 200, 400, 700, 900)) for v in vals)
    check("pentatonic steps: A's pitch moves through %d degrees, all pentatonic" % len(vals), len(vals) >= 3 and pent, str(vals[:8]))
    r = run("stepraw", 20, base(gkblend=0.6, gkwindow=0), alt=alts(blend_alt=sclz(0)))
    vr = sorted(set(np.round(win(r["st"], 3, 20)[:, 6], 1)))
    check("raw: the steps are free (not on a 100-cent grid)", any(abs(v / 100 - round(v / 100)) > 0.05 for v in vr), str(vr[:6]))
    r = run("lock", 30, base(gkblend=0.6, gkwindow=0) + steps("gkrecord", (0, 0), (6, 1)))
    ev = r["ev"]
    regs = [int(row[5]) for row in win(ev, 7, 30) if row[1] > 0]
    per = all(regs[i] == regs[i + 8] for i in range(len(regs) - 8))
    pre = [int(row[5]) for row in win(ev, 1, 6) if row[1] > 0]
    check("Record: register A turns as an 8-step loop (%d fires, every 8th the same)" % len(regs), per and len(regs) > 24, "")
    sts = [row[7] for row in win(ev, 7, 30) if row[1] > 0]
    check("and the pitch pattern repeats with it", all(abs(sts[i] - sts[i + 8]) < 0.01 for i in range(len(sts) - 8)), "")


def sc_sense():
    print("sense (small changes, many behaviours)")
    ra = run("sense1", 22, base(gkloopstart=0.5))
    rb = run("sense2", 22, base(gkloopstart=0.52))
    ta = set(np.round(fires(ra["ev"], 1, 10, 22) / 0.01).astype(int))
    tb = set(np.round(fires(rb["ev"], 1, 10, 22) / 0.01).astype(int))
    jac = len(ta & tb) / max(1, len(ta | tb))
    check("Start 0.5 -> 0.52 changes the rhythm (overlap of A's fire times %.2f), both still playing" % jac,
          jac < 0.5 and len(ta) > 5 and len(tb) > 5, "")
    kinds = {}
    for m in (1, 2, 3):
        for res, bl, w in ((0.35, 0, 0), (0.6, 0.3, 0.15)):
            for sp in (0.3, 0.5, 0.7):
                r = run("survey", 20, base(gkloopstart=res, gkloopsize=res, gkspeed=sp, gkblend=bl, gkwindow=w) + mode(m))
                c, rate, p = classify(r["ev"], 8, 20)
                kinds[c] = kinds.get(c, 0) + 1
    # the interplay zone: short rings, light pings: the modes part ways (DUET ping-pong, PATTERN one survivor, ...)
    got = []
    for m in (1, 2, 3):
        r = run("interplay", 24, base(gkloopstart=0.35, gkloopsize=0.35) + mode(m))
        got.append((len(fires(r["ev"], 1, 8, 24)), len(fires(r["ev"], 2, 8, 24))))
    check("in the interplay zone (rings 0.35) the modes behave differently (A / B fires: DUET %s, PATTERN %s, SWARM %s)" % tuple(got),
          len(set(got)) == 3 and got[0][0] > 0 and got[0][1] > 0 and abs(got[0][0] - got[0][1]) <= 2, "")
    check("a survey (3 modes x 2 rings x 3 Speeds) finds silence, periodic patterns, complex patterns and drones",
          all(kinds.get(k, 0) > 0 for k in ("silent", "periodic", "complex", "drone")), str(kinds))


def sc_stereo():
    print("stereo")
    r = run("stereo", 4, base(gkwindow=0, gkblend=0) + mode(0))
    a, b = r["raw"][SR:, 0], r["raw"][SR:, 1]
    x = r["x"][SR:]
    m = np.stack([a, b], axis=1)
    cl = np.linalg.lstsq(m, x[:, 0], rcond=None)[0]
    cr = np.linalg.lstsq(m, x[:, 1], rcond=None)[0]
    check("A mostly left, B mostly right (L = %.2f A + %.2f B, R = %.2f A + %.2f B)" % (cl[0], cl[1], cr[0], cr[1]),
          cl[0] > 2.5 * cl[1] and cr[1] > 2.5 * cr[0], "")


def sc_input():
    print("input (Source)")
    r = run("input", 16, base(gksource=1) + mode(0), wav="in_clicks.wav")
    r0 = run("input0", 16, base(gksource=0) + mode(0), wav="in_clicks.wav")
    na, nb = len(fires(r["ev"], 1, 6, 16)), len(fires(r["ev"], 2, 6, 16))
    n0 = len(win(r0["ev"], 6, 16))
    check("Source on: the input's clicks ping A (left) and B (right) and trip their comparators (%d / %d fires); off: none (%d)"
          % (na, nb, n0), na > 5 and nb > 5 and n0 == 0, "")
    r = run("inputd", 16, base(gksource=1, gkloopstart=0.4, gkloopsize=0.4) + mode(1, hold=(1.5, 2.7)), wav="in_clicks.wav")
    n = len(fires(r["ev"], 1, 6, 16)) + len(fires(r["ev"], 2, 6, 16))
    check("DUET + Input: the input drives a system that would otherwise be silent (%d fires)" % n, n > 10, "")


def sc_hush():
    print("hush (File held 1 s)")
    r = run("hush", 12, base() + HOLD % (5.0, 6.3) + pulses(9.0))
    st = r["st"]
    mode_after = int(np.interp(7, st[:, 0], st[:, 1]))
    q = max(np.abs(r["raw"][int(6.2 * SR):int(8.9 * SR)]).max(), 0)
    ev = win(r["ev"], 6.1, 8.9)
    back = len(win(r["ev"], 9, 12))
    check("held: silent within 50 ms and stays so (peak %.2g, %d fires); the mode doesn't change (%s); a ping restarts it (%d)"
          % (q, len(ev), MODES[mode_after], back), q < 1e-4 and len(ev) == 0 and mode_after == 2 and back > 3, "")


def sc_modes():
    print("modes (File)")
    auto = "gkfilestate = (" + " || ".join("(kt > %g && kt < %g)" % (2 + k, 2.05 + k) for k in range(4)) + " ? 1 : 0)\n"
    r = run("modes", 7, base() + auto)
    st = r["st"]
    seq = [int(np.interp(t, st[:, 0], st[:, 1])) for t in (1.9, 2.5, 3.5, 4.5, 5.5)]
    check("File steps PATTERN -> SWARM -> PING -> DUET -> PATTERN", seq == [2, 3, 0, 1, 2], " ".join(MODES[v] for v in seq))


def gate_stats(g, t0=0, t1=1e9):
    rises = [t for t, v in g if v == 1 and t0 <= t < t1]
    highs, lows = [], []
    for (ta, va), (tb, vb) in zip(g, g[1:]):
        if t0 <= ta < t1:
            (highs if va == 1 else lows).append(tb - ta)
    return rises, highs, lows


def sc_pulse():
    print("pulse (the gate out)")
    r = run("pulse", 12, base(gkloopstart=0.6, gkloopsize=0.6, gkspeed=0.4))
    rises, hi, lo = gate_stats(r["gate"], 2)
    fa = fires(r["ev"], 1, 2)
    ok = all(np.any((t - fa >= -0.0015) & (t - fa < 0.021)) for t in rises)
    check("source A: a gate at A's fires (%d gates, %d fires), 10 ms high, >= 10 ms low" % (len(rises), len(fa)),
          ok and len(rises) > 5 and min(hi) >= 0.0093 and max(hi) <= 0.0114 and min(lo) >= 0.0093, "")
    r = run("pulsefast", 10, base(gkspeed=0.95, gkloopstart=0.7, gkloopsize=0.7) + mode(3),
            alt=alts(overlap_alt=2.5 / 6, start_alt=0.5, size_alt=0.5))
    rises, hi, lo = gate_stats(r["gate"], 2)
    nf = (len(fires(r["ev"], 1, 2)) + len(fires(r["ev"], 2, 2))) / 8
    check("audio-rate fires (%d/s, both filters): still clean 10 ms gates, >= 10 ms apart, never stuck" % nf,
          nf > 100 and len(hi) > 20 and len(lo) > 20 and max(hi) <= 0.0114 and min(lo) >= 0.0093,
          "%d gates, high %.1f-%.1f ms" % (len(rises), 1000 * min(hi or [0]), 1000 * max(hi or [0])))
    got = []
    for k in range(6):
        r = run("pulsesrc", 10, base(gkloopstart=0.6, gkloopsize=0.6, gkspeed=0.45) + mode(3), alt=alts(overlap_alt=(k + 0.5) / 6))
        got.append(len(gate_stats(r["gate"], 2)[0]))
    check("every Pulse source gives gates (A, B, both, coincidences, register, A / 4)", all(g > 0 for g in got) and got[5] < got[0],
          " ".join(str(g) for g in got))


def sc_determ():
    print("determinism")
    a = run("detA", 8, base())["raw"]
    b = run("detB", 8, base())["raw"]
    check("two renders are identical (no random numbers anywhere)", a.shape == b.shape and np.array_equal(a, b), "")


def sc_sweep():
    print("sweep (stability, CPU)")
    auto = ("gkloopstart = frac(kt * 0.13)\ngkloopsize = frac(kt * 0.11)\ngkdensity = frac(kt * 0.17)\n"
            "gkoverlap = frac(kt * 0.07)\ngkwindow = frac(kt * 0.09)\ngkblend = frac(kt * 0.23)\n"
            "gkpitch = -0.3 + frac(kt * 0.05) * 1.6\ngkspeed = frac(kt * 0.19)\n"
            "gkrecord = (frac(kt / 9) > 0.6 ? 1 : 0)\ngksource = (frac(kt / 11) > 0.5 ? 1 : 0)\n"
            "gkreset = (frac(kt * 1.7) < 0.02 ? 1 : 0)\ngkfreeze = (frac(kt * 1.3) < 0.02 ? 1 : 0)\n"
            "gkfilestate = (frac(kt / 6) < 0.01 || (kt > 40 && kt < 41.3) ? 1 : 0)\n"
            "gkloopstart_alt = frac(kt * 0.05)\ngkloopsize_alt = frac(kt * 0.06)\ngkdensity_alt = frac(kt * 0.04)\n"
            "gkwindow_alt = frac(kt * 0.08)\ngkoverlap_alt = frac(kt * 0.03)\ngkblend_alt = frac(kt * 0.02)\n"
            "gkpitch_alt = frac(kt * 0.07)\n")
    r = run("sweep", 62, base() + auto, wav="in_clicks.wav")
    x = r["x"][SR:]
    raw = r["raw"]
    nan = int(np.isnan(x).sum() + np.isnan(raw).sum())
    _, hi, _ = gate_stats(r["gate"])
    check("60 s of extremes: bounded (out peak %.3f, filters %.2f), no NaN, gate never stuck" % (np.nanmax(np.abs(x)), np.nanmax(np.abs(raw))),
          nan == 0 and np.nanmax(np.abs(raw)) < 4 and (max(hi) if hi else 0) < 0.012, "")
    rw = run("worst", 62, base(gkspeed=0.95, gkwindow=1, gkloopstart=0.95, gkloopsize=0.95, gkblend=1) + mode(3),
             alt=alts(start_alt=1, size_alt=1))
    rd = run("cpudef", 62, base())
    lp = "gkspeed = 0.625\ngkdensity = 0.5\ngkloopsize = 0.6\ngkblend = 0.85\n"
    _, cpul = S.render(S.make_csd(S.LOOPER, "looper", 62, lp, sets="start_alt=0", wav="dummy.wav"),
                       os.path.join(OUT, "in_silence.wav"), "looper")
    print("  CPU for 62 s: defaults %.1f s, sweep %.1f s, worst %.1f s, looper %.1f s" % (rd["cpu"], r["cpu"], rw["cpu"], cpul))
    check("CPU within 2x the factory looper", max(rd["cpu"], r["cpu"], rw["cpu"]) < 2 * cpul,
          "%.2fx default, %.2fx sweep, %.2fx worst" % (rd["cpu"] / cpul, r["cpu"] / cpul, rw["cpu"] / cpul))
    pk = float(np.abs(rw["x"][SR:]).max())
    check("the worst case: level held (peak %.3f) without crushing (rms %.1f dB, between -16 and -6)" % (pk, db(rms(rw["x"][:, 0], 2, 62))),
          pk < 0.98 and -16 < db(rms(rw["x"][:, 0], 2, 62)) < -6, "")
    ld = db(rms(rd["x"][:, 0], 2, 62))
    check("the defaults untouched by the level control (rms %.1f dB, under its 0.3 rms knee)" % ld, ld < -12, "")


def sc_listen():
    print("listen (a listening set; not a test)")
    dst = os.path.join(ROOT, "firmware", "dist", "flutter_sim", "listen") if os.name == "nt" else \
        "/mnt/c/Users/andyu/Documents/NebulaePD/firmware/dist/flutter_sim/listen"
    os.makedirs(dst, exist_ok=True)
    jobs = [
        ("01_ping_mode", 10, base(gkwindow=0, gkblend=0) + mode(0) + pulses(3, 4, 5.5) + pulses(3.5, 4.75, 6.25, name="gkfreeze"), ALTS),
        ("02_duet_pingpong", 20, base(gkloopstart=0.35, gkloopsize=0.35) + mode(1), ALTS),
        ("03_pattern_default", 20, base(), ALTS),
        ("04_pattern_locked", 24, base(gkblend=0.55, gkspeed=0.42) + steps("gkrecord", (0, 0), (8, 1)), ALTS),
        ("05_swarm", 20, base(gkwindow=0.55, gkspeed=0.55) + mode(3), ALTS),
        ("06_resonance_sweep", 24, base() + "gkloopstart = 0.3 + 0.4 * kt / 24\ngkloopsize = 0.3 + 0.4 * kt / 24\n", ALTS),
        ("07_fm_sweep", 24, base(gkloopstart=0.7, gkloopsize=0.7) + mode(3) + "gkwindow = kt / 24\n", ALTS),
        ("08_drone", 16, base(gkspeed=0.97, gkloopstart=0.8, gkloopsize=0.8, gkwindow=0.3), ALTS),
        ("09_slow_garden", 30, base(gkspeed=0.25, gkloopstart=0.7, gkloopsize=0.68, gkpitch=0.72, gkblend=0.5), ALTS),
    ]
    import wave
    for name, secs, auto, al in jobs:
        r = run("l_" + name, secs, auto, alt=al)
        x = np.clip(r["x"], -1, 1)
        with wave.open(os.path.join(dst, name + ".wav"), "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes((x * 32767).astype("<i2").tobytes())
        c, rate, p = classify(r["ev"], 3, secs)
        print("  %s: %s %.1f/s, peak %.2f" % (name, c, rate, float(np.abs(x).max())))


def sc_m609():
    print("m609 (Csound 6.09.1)")
    res = []
    jobs = (("m609", base(gkloopstart=0.6, gkloopsize=0.6) + mode(3), ALTS),
            ("m609p", base(gkloopstart=0.7, gkwindow=0, gkblend=0, gkpitch=0.8) + mode(0), ALTS))
    for name, auto, al in jobs:
        csd = S.make_csd(INSTR, name, 8, auto + LOG.replace("NAME", name).split("fout")[0], sets=al, wav="dummy.wav")
        out = os.path.join(OUT, name + ".wav")
        env = dict(os.environ, CS609_MEM="512", CS609_FILES=os.path.join(OUT, "dummy.wav"))
        rr = subprocess.run(["node", os.path.join(ROOT, "tools", "run_csound609.js"), csd, "8", out], env=env,
                            capture_output=True, text=True, errors="replace")
        info = [ln for ln in rr.stdout.splitlines() if ln.startswith("###")]
        print("  " + " / ".join(info))
        if not any("compileOrc returned 0" in ln for ln in info):
            print("\n".join(rr.stdout.splitlines()[-30:]))
        res.append((any("compileOrc returned 0" in ln for ln in info), S.read_wav(out) if os.path.exists(out) else np.zeros((SR, 2))))
    (ok1, x), (ok2, y) = res
    # PING mode, A pinged at load, Pitch +1 V: A rings at C5 (mostly in the left channel)
    want = C4 * 2
    a = y[int(1.32 * SR):int(2.3 * SR), 0]
    e = 1200 * math.log2(peakf(a, want, 0.05) / want) if np.abs(a).max() > 0 else 99
    pk = float(np.abs(x[SR:]).max())
    act = rms(x[:, 0], 5, 8)
    check("6.09: compiles, plays by itself (peak %.3f, rms at 5-8 s %.1f dB), A rings at C5 (%+.2f cents), no NaN"
          % (pk, db(act), e), ok1 and ok2 and pk > 0.01 and act > 1e-4 and abs(e) < 5 and not np.isnan(x).any()
          and not np.isnan(y).any(), "")


def sc_stepclick():
    print("stepclick (a register step is not a click: the filters glide ~2 ms)")
    # PING mode, one ping of A, Blend up: the register steps A's pitch at every counter fire through the ring. Before
    # the glide (2026-12-13, heard on hardware "when the pings finish") each step was a broadband tick 50 dB over the
    # ring's own highs, -52..-83 dBFS. Measure > 3 kHz in +-2 ms round each fire against the ring's HF 10-50 ms before.
    from radiate_sim import pulses as _p
    worst_abs, worst_rel, n = -999.0, -999.0, 0
    for blend in (0.3, 0.6):
        r = run("stepclick", 4, base(gkblend=blend, gkloopstart=0.5, gkwindow=0) + mode(0) + _p(1.5))
        y = r["x"][:, 0]
        X = np.fft.rfft(y)
        X[np.fft.rfftfreq(len(y), 1 / SR) < 3000] = 0
        h = np.fft.irfft(X, len(y))
        ev = r["ev"]
        for t in ev[(ev[:, 0] > 1.4) & (ev[:, 1] > 0), 0][:10]:
            i = int(t * SR)
            burst = np.abs(h[i - 48:i + 96]).max()
            floor = np.median(np.abs(h[i - 2400:i - 480]))
            worst_abs = max(worst_abs, db(burst))
            worst_rel = max(worst_rel, db(burst / max(floor, 1e-12)))
            n += 1
    check("%d pitch steps in rings: the worst tick %.0f dBFS (%.0f dB over the ring's highs); before the glide -52 dBFS"
          % (n, worst_abs, worst_rel), n >= 8 and worst_abs < -105, "")


def main():
    make_inputs()
    want = sys.argv[1:] or ["smoke", "ping", "pitch", "ring", "comp", "cross", "autonomy", "divider", "fm", "step",
                            "sense", "stereo", "input", "hush", "modes", "pulse", "determ", "stepclick", "sweep"]
    for w in want:
        globals()["sc_" + w]()
    print("\n%d/%d passed" % (sum(RESULTS), len(RESULTS)))
    sys.exit(0 if all(RESULTS) else 1)


if __name__ == "__main__":
    main()
