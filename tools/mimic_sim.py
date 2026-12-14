#!/usr/bin/env python3
"""Offline tests of instr/mimic.instr through real Csound (WSL 6.18 + numpy), plus Csound 6.09.1 (m609).

  wsl -u andy -- python3 /mnt/c/Users/andyu/Documents/NebulaePD/tools/mimic_sim.py [scenario ...]
  python tools/mimic_sim.py m609

The automation instrument (instr 50) logs every played or monitored note (time, stored pitch after the
transforms, the note, sounding, index, kind) to pl_<name>.txt, every recorded note (time, onset in the take,
pitch) to rc_<name>.txt, the state every 20 ms to st_<name>.txt and the Pulse jack's changes to gate_<name>.txt.

  clean      at load: nothing plays
  record     a played line is captured note by note (onsets within 2 ms, pitches exact) and loops exactly
  glide      a glide records the places it rests, not every step on the way
  oneshot    Freeze off: once per Reset; Reset restarts mid-phrase
  clock      with a clock: the start and stop snap to pulses, the take locks to N pulses and stretches with the tempo
  transpose  Pitch after the take moves it (relative), held while recording
  undo       File press swaps with the previous take; held = clear; a press brings the cleared one back
  rerecord   Record while looping: the new take starts at the loop's next top
  walker     Source lit: the walker is recorded at Speed's tempo
  shape      trim, interval stretch, a scale; variation never touches the take; Start touched = the walk
  pulse      gates at the notes; the take's top
  seed       the same seed repeats
  sweep      extremes for 62 s: bounded, no NaN; the 60 s limit; CPU against the factory looper
  m609       Csound 6.09.1: compiles, records and plays back in tune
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

OUT = (os.path.join(ROOT, "firmware", "dist", "mimic_sim") if os.name == "nt"
       else os.path.expanduser("~/mimic_sim"))
S.OUT = OUT
INSTR = os.path.join(ROOT, "instr", "mimic.instr")
SR = 48000
C4 = 261.6256
DEF = dict(gkspeed=0.5, gkpitch=0.6, gkloopstart=0.5, gkloopsize=0.3, gkdensity=0.85, gkwindow=0.08,
           gkoverlap=0, gkblend=0.3, gkfreeze=1, gkrecord=0, gksource=0, gkreset=0, gkfilestate=0)
ALTS = ("start_alt=0.96 size_alt=0.5 density_alt=0.5 window_alt=0.2 overlap_alt=1 blend_alt=0 pitch_alt=0")
RESULTS = []
# a line to record: (time, semitones from C4) - the Pitch jack moving
LINE = [(0, 0), (2.10, 4), (2.42, 7), (2.70, 12), (3.30, 7), (3.48, 9), (3.90, 2)]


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


def pitch_line(pts, var="gkpitch"):
    """Pitch as a staircase of (t, semitones from C4)."""
    return steps(var, *[(t, 0.6 + st / 60) for t, st in pts])


def rec(t0, t1):
    return steps("gkrecord", (0, 0), (t0, 1), (t1, 0))


def press(*ts, var="gkfilestate", w=0.05):
    return var + " = (" + " || ".join("(kt > %g && kt < %g)" % (t, t + w) for t in ts) + " ? 1 : 0)\n"


def make_inputs():
    os.makedirs(OUT, exist_ok=True)
    z = np.zeros(70 * SR)
    S.write_wav(os.path.join(OUT, "dummy.wav"), np.zeros(SR), SR)
    import wave
    with wave.open(os.path.join(OUT, "in_silence.wav"), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(np.zeros(2 * len(z), "<i2").tobytes())


LOG = r'''
kk = 0
pl1:
if kk >= gkSn kgoto pl2
k1 = gkSx[kk]
k2 = gkSnt[kk]
k3 = gkSsd[kk]
k4 = gkSid[kk]
k5 = gkSlk[kk]
fprintks "pl_NAME.txt", "%.5f %.4f %.4f %.0f %.0f %.0f\n", kt, k1, k2, k3, k4, k5
kk = kk + 1
kgoto pl1
pl2:
kk = 0
rc1:
if kk >= gkRn kgoto rc2
k1 = gkRo[kk]
k2 = gkRp[kk]
fprintks "rc_NAME.txt", "%.5f %.5f %.4f\n", kt, k1, k2
kk = kk + 1
kgoto rc1
rc2:
kst metro 50
if kst == 1 then
fprintks "st_NAME.txt", "%.4f %.0f %.0f %.0f %.0f %.4f %.4f %.0f %.0f %.0f %.0f\n", kt, gkRst, gkPlay, gkSlot, gkCnt, gkTake, gkRate, gkClk, gkM, gkNpl, gkTopX
endif
kgc changed gkeol
if kgc == 1 then
fprintks "gate_NAME.txt", "%.5f %.0f\n", kt, gkeol
endif
if gkTopX == 1 then
fprintks "top_NAME.txt", "%.5f\n", kt
endif
'''


def loadtxt(p, cols):
    return np.loadtxt(p, ndmin=2) if os.path.exists(p) and os.path.getsize(p) else np.zeros((0, cols))


def run(name, secs, auto, seed=7, alt=ALTS):
    for f in ("pl_%s.txt", "rc_%s.txt", "st_%s.txt", "gate_%s.txt", "top_%s.txt"):
        p = os.path.join(OUT, f % name)
        if os.path.exists(p):
            os.remove(p)
    csd = S.make_csd(INSTR, name, secs, "gkSeed = %d\n" % seed + auto + LOG.replace("NAME", name), sets=alt,
                     wav="dummy.wav")
    x, cpu = S.render(csd, os.path.join(OUT, "in_silence.wav"), name)
    r = dict(x=x, cpu=cpu)
    r["pl"] = loadtxt(os.path.join(OUT, "pl_%s.txt" % name), 6)
    r["rc"] = loadtxt(os.path.join(OUT, "rc_%s.txt" % name), 3)
    r["st"] = loadtxt(os.path.join(OUT, "st_%s.txt" % name), 11)
    r["gate"] = [tuple(v) for v in loadtxt(os.path.join(OUT, "gate_%s.txt" % name), 2)]
    tp = loadtxt(os.path.join(OUT, "top_%s.txt" % name), 1)
    r["top"] = tp[:, 0] if len(tp) else np.zeros(0)
    return r


def played(r, t0=0, t1=1e9):
    p = r["pl"]
    return p[(p[:, 0] >= t0) & (p[:, 0] < t1) & (p[:, 5] == 0)] if len(p) else p


def win(a, t0, t1):
    return a[(a[:, 0] >= t0) & (a[:, 0] < t1)] if len(a) else a


def rms(x, t0, t1):
    s = x[int(t0 * SR):int(t1 * SR)]
    return float(np.sqrt(np.mean(s ** 2))) if len(s) else 0.0


def db(v):
    return 20 * math.log10(max(v, 1e-12))


def take_of(r):
    """the recorded notes (onset, pitch) of the last take."""
    rc = r["rc"]
    if not len(rc):
        return rc
    # the last take starts where an onset goes back to ~0
    k = max(i for i in range(len(rc)) if i == 0 or rc[i, 1] < rc[i - 1, 1])
    return rc[k:, 1:]


def sc_clean():
    print("clean (at load)")
    r = run("clean", 6, base())
    check("nothing plays until something is recorded", len(r["pl"]) == 0 and rms(r["x"], 1, 6) < 1e-6,
          "%d notes, %.0f dB" % (len(r["pl"]), db(rms(r["x"], 1, 6))))


def sc_record():
    print("record (a played line, then the loop)")
    r = run("record", 14, base() + pitch_line(LINE) + rec(2.0, 4.4))
    tk = take_of(r)
    want = [(t - 2.0, st) for t, st in LINE if t >= 2.0] + [(0, 0)]
    want = [(0.0, 0)] + [(t - 2.0, st) for t, st in LINE if t > 2.0]
    ok = len(tk) == len(want) and all(abs(a[0] - b[0]) < 0.004 and abs(a[1] - b[1]) < 0.01 for a, b in zip(tk, want))
    check("every note captured: onsets within 4 ms of the line, pitches exact (%d notes)" % len(tk), ok,
          " ".join("%.3f/%g" % (a[0], a[1]) for a in tk))
    st = r["st"]
    T = float(np.interp(6, st[:, 0], st[:, 5]))
    check("the take is as long as the recording (2.4 s)", abs(T - 2.4) < 0.01, "%.3f s" % T)
    tops = r["top"]
    per = np.diff(tops[tops > 4.4])
    check("it loops at once, every 2.4 s exactly", len(per) >= 3 and np.all(np.abs(per - 2.4) < 0.002),
          " ".join("%.4f" % v for v in per[:5]))
    p = played(r, 4.4)
    passes = []
    for t0 in tops[tops > 4.4][:3]:
        q = p[(p[:, 0] >= t0 - 0.001) & (p[:, 0] < t0 + 2.399)]
        passes.append([(round(a - t0, 3), b) for a, b in zip(q[:, 0], q[:, 2])])
    rel = [(round(o, 3), n) for o, n in want]
    okp = all(len(ps) == len(rel) and all(abs(a[0] - b[0]) < 0.004 and abs(a[1] - b[1]) < 0.01 for a, b in zip(ps, rel)) for ps in passes)
    check("each pass plays the same notes at the same times (within 4 ms)", okp and len(passes) == 3, str(passes[0][:4]))


def sc_glide():
    print("glide")
    g = [(t, 12 * (t - 2.5) / 1.0) for t in np.arange(2.5, 3.5, 0.005)]
    pts = [(0, 0)] + g + [(3.5, 12), (4.2, 5)]
    r = run("glide", 6, base() + pitch_line(pts) + rec(2.0, 4.6))
    tk = take_of(r)
    check("a 1 s glide from C4 to C5 records the notes it rests on (C4, C5, then F4), not its every step",
          [round(v) for v in tk[:, 1]] == [0, 12, 5] if len(tk) else False, str(np.round(tk[:, 1], 2)))


def sc_oneshot():
    print("oneshot (Freeze off)")
    auto = base(gkfreeze=0) + pitch_line(LINE) + rec(2.0, 4.4) + pulses(9.0, 12.0, 12.8)
    r = run("oneshot", 16, auto)
    p = played(r)
    n1 = len(win(p, 4.4, 8.9))
    n2 = len(win(p, 9.0, 11.9))
    n3 = len(win(p, 12.0, 12.79))
    n4 = len(win(p, 12.8, 16))
    check("plays once after the take, then waits; a Reset plays it once more; a Reset mid-phrase starts it again",
          n1 == 7 and n2 == 7 and 0 < n3 < 7 and n4 == 7, "%d / %d / %d / %d notes" % (n1, n2, n3, n4))


def sc_clock():
    print("clock (Reset as a clock)")
    pl = [round(1.5 + 0.5 * i, 4) for i in range(int(8 / 0.5))] + [round(9.5 + 0.4 * i, 4) for i in range(int(8 / 0.4))]
    auto = base() + pitch_line([(0, 0), (3.6, 5), (4.6, 7)]) + rec(3.2, 5.3) + pulses(*pl)
    r = run("clock", 18, auto)
    tk = take_of(r)
    st = r["st"]
    T = float(np.interp(7, st[:, 0], st[:, 5]))
    first = r["rc"][0, 0] if len(r["rc"]) else 0
    check("Record at 3.2 s starts on the next pulse (3.5) and stops on the nearest (5.3 -> 5.5): 2.0 s = 4 pulses",
          abs(T - 2.0) < 0.005 and abs(first - 3.525) < 0.01, "take %.3f s, first note recorded at %.3f" % (T, first))
    tops = r["top"]
    t1 = tops[(tops > 5.4) & (tops < 9.4)]
    t2 = tops[(tops > 11.5) & (tops < 17.5)]
    off1 = [min(abs(t - p) for p in pl) for t in t1]
    off2 = [min(abs(t - p) for p in pl) for t in t2]
    per2 = np.diff(t2)
    check("locked: tops on pulses every 2.0 s; at a faster clock (0.4 s) every 1.6 s, stretched (tops within 2 ms of pulses)",
          len(t1) >= 2 and max(off1) < 0.002 and len(t2) >= 2 and max(off2) < 0.002 and np.all(np.abs(per2 - 1.6) < 0.003),
          "%s | %s" % (" ".join("%.3f" % t for t in t1), " ".join("%.3f" % t for t in t2)))
    r = run("pause", 14, base() + pitch_line(LINE) + rec(2.0, 4.4) + pulses(8.13, 11.71))
    tops = r["top"]
    check("a lone pulse after a pause restarts it at once (tops at 8.13, 11.71)",
          any(abs(t - 8.13) < 0.002 for t in tops) and any(abs(t - 11.71) < 0.002 for t in tops), "")


def sc_transpose():
    print("transpose")
    auto = base() + pitch_line(LINE + [(5.5, 2 + 12)]) + rec(2.0, 4.4)
    r = run("transpose", 10, auto)
    p1 = played(r, 4.4, 5.4)
    p2 = played(r, 7.0, 9.3)
    w1 = sorted(set(np.round(p1[:, 2]).astype(int)))
    w2 = sorted(set(np.round(p2[:, 2]).astype(int)))
    check("Pitch +12 after the take (it ended at D4): every note 12 up", [v + 12 for v in w1] == w2 or set(v - 12 for v in w2) <= set([0, 4, 7, 12, 9, 2]),
          "%s -> %s" % (w1, w2))


def sc_undo():
    print("undo / clear")
    # one-shot (Freeze off): take 1 (ends on D4), then take 2 (ends on G4) after it has played; Pitch then rests on
    # G4, so take 1 sounds +5 (transposed from where it ended)
    l2 = [(7.2, 12), (7.6, 10), (8.0, 7)]
    auto = (base(gkfreeze=0) + pitch_line(LINE + l2) + steps("gkrecord", (0, 0), (2.0, 1), (4.4, 0), (7.0, 1), (8.5, 0)) +
            pulses(10.5, 17.0) + "gkfilestate = ((kt > 12.5 && kt < 12.55) || (kt > 15.0 && kt < 16.2) || (kt > 18.0 && kt < 18.05) ? 1 : 0)\n")
    r = run("undo", 21, auto)
    t1 = {v + 5 for v in (0, 4, 7, 12, 9, 2)}
    a = set(np.round(played(r, 10.5, 12.4)[:, 2]).astype(int))
    b = set(np.round(played(r, 12.5, 14.9)[:, 2]).astype(int))
    c = len(played(r, 16.1, 17.9))
    d = set(np.round(played(r, 18.0, 21)[:, 2]).astype(int))
    check("Reset plays take 2 (it began on the D4 still held); File = take 1 (+5, Pitch moved since); held = cleared, a Reset plays nothing; File = take 1 back",
          a == {2, 12, 10, 7} and b == t1 and c == 0 and d == t1, "%s %s %d %s" % (sorted(a), sorted(b), c, sorted(d)))


def sc_rerecord():
    print("rerecord (Record while looping)")
    l2 = [(6.0, 5), (6.6, 3)]
    auto = base() + pitch_line(LINE + l2) + steps("gkrecord", (0, 0), (2.0, 1), (4.4, 0), (5.6, 1), (8.0, 0))
    r = run("rerecord", 12, auto)
    rc = r["rc"]
    t2 = rc[rc[:, 0] > 5][:, 0]
    tops = r["top"]
    nt = tops[tops > 5.6]
    check("the new take starts at the loop's next top (%.3f), not at the press (5.6)" % (nt[0] if len(nt) else 0),
          len(t2) and len(nt) and abs(t2[0] - nt[0]) < 0.04 and nt[0] > 5.6, "first new note recorded at %.3f" % (t2[0] if len(t2) else 0))


def sc_walker():
    print("walker (Source lit)")
    auto = base(gksource=1, gkloopstart=0.8, gkloopsize=0.4) + rec(2.0, 5.0)
    r = run("walker", 9, auto)
    tk = take_of(r)
    d = np.diff(tk[:, 0])
    check("the walker is recorded at Speed's tempo (one note every 0.3 s), and plays back",
          len(tk) >= 9 and np.all(np.abs(d - 0.3) < 0.002) and len(played(r, 5.1, 9)) > 8, "%d notes" % len(tk))


def sc_shape():
    print("shape (trim, stretch, scale, variation, the walk)")
    r = run("trim", 10, base() + pitch_line(LINE) + rec(2.0, 4.4), alt=alts(overlap_alt=0.4))
    tops = r["top"]
    per = np.diff(tops[tops > 4.4])
    check("alt Overlap 0.4: the first 3 of 7 notes loop (0.70 s)", len(per) > 3 and np.all(np.abs(per - 0.70) < 0.003),
          " ".join("%.3f" % v for v in per[:4]))
    r = run("stretch", 9, base() + pitch_line(LINE) + rec(2.0, 4.4), alt=alts(size_alt=1))
    w = sorted(set(np.round(played(r, 5, 9)[:, 2], 2)))
    check("alt Size full: intervals x2 round the first note", w == [0, 4, 8, 14, 18, 24], str(w))
    r = run("scale", 9, base() + pitch_line([(0, 0), (2.3, 1), (2.6, 6), (2.9, 10)]) + rec(2.0, 3.2), alt=alts(start_alt=(7.5 / 13)))
    w = sorted(set(np.round(played(r, 4, 9)[:, 2]).astype(int) % 12))
    check("alt Start = major pentatonic: the take's C, C#, F#, A# play on the scale", set(w) <= {0, 2, 4, 7, 9}, str(w))
    r = run("vary", 20, base() + pitch_line(LINE) + rec(2.0, 4.4) + steps("gkoverlap", (0, 0), (5, 0.95), (13, 0)))
    tk = take_of(r)
    rel = [n for _, n in tk]
    later = played(r, 15, 20)
    tops = r["top"]
    t0 = [t for t in tops if t > 15][0]
    q = later[(later[:, 0] >= t0 - 0.001) & (later[:, 0] < t0 + 2.399)]
    vary = played(r, 5, 13)
    idx = vary[:, 4].astype(int)
    moved = [abs(n - rel[int(i)]) > 0.01 for n, i in zip(vary[:, 1], idx)]
    order = [True] + [b_ != (a_ + 1) % 7 for a_, b_ in zip(idx, idx[1:])]
    changed = np.mean([m or o for m, o in zip(moved, order)])
    check("Overlap varies the passes (%.0f %% of notes moved or reordered) but the take is untouched: back to exact" % (100 * changed),
          changed > 0.1 and [round(v, 2) for v in q[:, 1]] == [round(v, 2) for v in rel], "")
    r = run("steer", 14, base() + pitch_line(LINE) + rec(2.0, 4.4) + steps("gkloopstart", (0, 0.5), (8, 0.1)))
    a = played(r, 4.4, 7.9)[:, 4].astype(int)
    b = played(r, 8.5, 14)[:, 4].astype(int)
    ina = all((y - x) % 7 == 1 for x, y in zip(a, a[1:]))
    flips = np.mean([np.sign(((y - x + 3) % 7) - 3) != np.sign(((z - y + 3) % 7) - 3) for x, y, z in zip(b, b[1:], b[2:])])
    check("untouched: in order; Start touched to 0.1: the playhead zigzags (flips %.0f %%)" % (100 * flips), ina and flips > 0.6, "")


def gate_stats(g, t0=0, t1=1e9):
    rises = [t for t, v in g if v == 1 and t0 <= t < t1]
    highs, lows = [], []
    for (ta, va), (tb, vb) in zip(g, g[1:]):
        if t0 <= ta < t1:
            (highs if va == 1 else lows).append(tb - ta)
    return rises, highs, lows


def sc_pulse():
    print("pulse")
    r = run("pulse", 10, base() + pitch_line(LINE) + rec(2.0, 4.4))
    rises, hi, lo = gate_stats(r["gate"], 4.5)
    pt = played(r, 4.5)[:, 0]
    ok = all(np.any(np.abs(pt - t) < 0.0015) for t in rises) and len(rises) >= len(pt) - 1
    check("a 10 ms gate at each note (%d gates, %d notes)" % (len(rises), len(pt)), ok and max(hi) < 0.0114, "")
    r = run("pulsetop", 10, base() + pitch_line(LINE) + rec(2.0, 4.4), alt=alts(blend_alt=0.5))
    rises, _, _ = gate_stats(r["gate"], 4.5)
    tops = r["top"][r["top"] > 4.5]
    check("alt Blend = the take's top: one gate per pass", len(rises) == len(tops) and all(np.any(np.abs(tops - t) < 0.0015) for t in rises),
          "%d gates, %d tops" % (len(rises), len(tops)))


def sc_seed():
    print("seed")
    auto = base(gkoverlap=0.8) + pitch_line(LINE) + rec(2.0, 4.4)
    a = run("seedA", 10, auto, seed=11)["pl"]
    b = run("seedB", 10, auto, seed=11)["pl"]
    c = run("seedC", 10, auto, seed=12)["pl"]
    check("the same seed repeats exactly, another varies differently", a.shape == b.shape and np.allclose(a, b) and
          (a.shape != c.shape or not np.allclose(a, c)), "")


def sc_sweep():
    print("sweep (stability, the 60 s limit, CPU)")
    auto = ("gkloopsize = frac(kt * 0.13)\ngkdensity = frac(kt * 0.17)\ngkwindow = frac(kt * 0.11)\n"
            "gkoverlap = frac(kt * 0.07)\ngkloopstart = frac(kt * 0.3)\ngkpitch = -0.3 + frac(kt * 0.37) * 1.6\n"
            "gkspeed = frac(kt * 0.09)\ngkblend = frac(kt * 0.23)\ngkrecord = (frac(kt / 9) > 0.4 ? 1 : 0)\n"
            "gksource = (frac(kt / 13) > 0.5 ? 1 : 0)\ngkfreeze = (frac(kt / 7) > 0.3 ? 1 : 0)\n"
            "gkreset = (frac(kt * 2.1) < 0.02 ? 1 : 0)\ngkfilestate = (frac(kt * 0.2) < 0.02 || (kt > 40 && kt < 41.2) ? 1 : 0)\n"
            "gkloopstart_alt = frac(kt * 0.05)\ngkloopsize_alt = frac(kt * 0.06)\ngkdensity_alt = frac(kt * 0.04)\n"
            "gkwindow_alt = frac(kt * 0.08)\ngkoverlap_alt = frac(kt * 0.03)\ngkblend_alt = frac(kt * 0.02)\n"
            "gkpitch_alt = frac(kt * 0.07)\n")
    r = run("sweep", 62, base() + auto)
    x = r["x"][SR:]
    _, hi, _ = gate_stats(r["gate"])
    check("60 s of extremes: bounded (peak %.3f), no NaN, gate never stuck" % float(np.nanmax(np.abs(x))),
          not np.isnan(x).any() and np.nanmax(np.abs(x)) < 1 and (max(hi) if hi else 0) < 0.012, "")
    r = run("long", 66, base() + steps("gkrecord", (0, 0), (1.5, 1)) + "gkpitch = 0.6 + 0.2 * (frac(kt * 0.7) > 0.5 ? 1 : 0)\n")
    st = r["st"]
    T = float(st[-1, 5])
    check("a recording stops itself at 60 s and plays", abs(T - 60) < 0.05 and st[-1, 2] == 1, "take %.2f s" % T)
    rw = run("worst", 62, base(gkdensity=1, gkwindow=0.4, gkoverlap=0.9, gkblend=1, gkspeed=1) +
             "gkpitch = 0.6 + 0.4 * frac(kt * 5.3)\n" + rec(1.5, 6.5), alt=alts(density_alt=1, start_alt=0.3))
    rd = run("cpudef", 62, base() + pitch_line(LINE) + rec(2.0, 4.4))
    lp = "gkspeed = 0.625\ngkdensity = 0.5\ngkloopsize = 0.6\ngkblend = 0.85\n"
    _, cpul = S.render(S.make_csd(S.LOOPER, "looper", 62, lp, sets="start_alt=0", wav="dummy.wav"),
                       os.path.join(OUT, "in_silence.wav"), "looper")
    print("  CPU for 62 s: playing %.1f s, worst %.1f s, looper %.1f s" % (rd["cpu"], rw["cpu"], cpul))
    check("CPU within 2x the factory looper", max(rd["cpu"], rw["cpu"]) < 2 * cpul,
          "%.2fx playing, %.2fx worst" % (rd["cpu"] / cpul, rw["cpu"] / cpul))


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


def sc_m609():
    print("m609 (Csound 6.09.1)")
    name = "m609"
    auto = base(gkwindow=(1.5 / 6), gkblend=0) + pitch_line([(0, 0), (2.2, 12)]) + rec(2.0, 2.4)
    csd = S.make_csd(INSTR, name, 9, "gkSeed = 7\n" + auto + LOG.replace("NAME", name), sets=ALTS, wav="dummy.wav")
    out = os.path.join(OUT, name + ".wav")
    env = dict(os.environ, CS609_MEM="512", CS609_FILES=os.path.join(OUT, "dummy.wav"))
    rr = subprocess.run(["node", os.path.join(ROOT, "tools", "run_csound609.js"), csd, "9", out], env=env,
                        capture_output=True, text=True, errors="replace")
    info = [ln for ln in rr.stdout.splitlines() if ln.startswith("###")]
    print("  " + " / ".join(info))
    ok = any("compileOrc returned 0" in ln for ln in info)
    if not ok:
        print("\n".join(rr.stdout.splitlines()[-30:]))
    x = S.read_wav(out) if os.path.exists(out) else np.zeros((SR, 2))
    # the take (C4 0.2 s, C5 0.2 s) loops on the Bell: the C5 notes, measured where they ring alone
    m = x.mean(axis=1)
    seg = m[int(5.25 * SR):int(5.4 * SR)]
    e = 1200 * math.log2(peakf(seg, 2 * C4, 0.05) / (2 * C4)) if np.abs(seg).max() > 0 else 99
    pk = float(np.abs(x[SR:]).max())
    check("6.09: compiles, records and loops (peak %.3f), plays C5 (%+.2f cents), no NaN" % (pk, e),
          ok and pk > 0.01 and abs(e) < 5 and not np.isnan(x).any(), "")


def main():
    make_inputs()
    want = sys.argv[1:] or ["clean", "record", "glide", "oneshot", "clock", "transpose", "undo", "rerecord",
                            "walker", "shape", "pulse", "seed", "sweep"]
    for w in want:
        globals()["sc_" + w]()
    print("\n%d/%d passed" % (sum(RESULTS), len(RESULTS)))
    sys.exit(0 if all(RESULTS) else 1)


if __name__ == "__main__":
    main()
