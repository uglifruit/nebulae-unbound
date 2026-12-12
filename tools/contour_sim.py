#!/usr/bin/env python3
"""Offline tests of instr/contour.instr through real Csound (WSL 6.18 + numpy), plus Csound 6.09.1 (m609).

  wsl -u andy -- python3 /mnt/c/Users/andyu/Documents/NebulaePD/tools/contour_sim.py [scenario ...]
  python tools/contour_sim.py m609

The automation instrument (instr 50) logs every sequencer step (time, track, contour, note, sounding, memory
index, locked) to sp_<name>.txt, every strike (time, track, f0, velocity, voice, engine, steal/legato, index) to
ev_<name>.txt, the shared state every 20 ms to st_<name>.txt and the Pulse jack's changes to gate_<name>.txt.
Every scenario uses a fixed seed.

  smoke      defaults: notes, level, no NaN
  rho        Start: step correlation follows rho; the typical interval doesn't
  delta      Size: the interval grows; Size 0 = one note
  walk       10 minutes at the extremes: bounded, never stuck at an edge
  capture    Freeze: the loop = the last L steps exactly; 5 passes identical (Overlap 0)
  requant    a locked phrase through other scales: the contour's direction kept; Pitch +1 V = every f0 x2
  steer      frozen: untouched = exact; Start / Size moved = the playhead follows them
  mutation   WRITE off: the memory never changes; on: it diverges with Overlap; File = the original exactly
  multi      7 / 5 / 16 for minutes: phrase starts keep their ratio exactly
  clock      a clock on Reset: locks; ratios; jitter; taps; when it stops, back to Speed's tempo
  manual     Speed fully CCW: stopped; each Reset press = one step
  density    note rate follows Density; locked rests repeat; ratchets at the top
  voices     each of the six voices sounds at its pitch; tails overlap; steals don't click; nothing sticks
  harmony    weighting, modal / fifths / Neo-Riemannian movement only on phrase boundaries
  ensemble   Blend brings in B then C
  input      Source: the input is the contour
  osc        the oscillator zone: f0 = Pitch (1 V/oct), Freeze holds the cycle, no DC
  pulse      10 ms high, >= 8 ms low, only track A's notes
  seed       the same seed repeats exactly, another differs
  sweep      every control at its extremes for 62 s: bounded, no NaN; CPU against the factory looper
  listen     a short listening set in listen/ (not a test)
  m609       Csound 6.09.1: compiles, plays, pitch, a locked loop repeats
Renders go to ~/contour_sim under WSL, firmware/dist/contour_sim/ from Windows (m609).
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

OUT = (os.path.join(ROOT, "firmware", "dist", "contour_sim") if os.name == "nt"
       else os.path.expanduser("~/contour_sim"))
S.OUT = OUT
INSTR = os.path.join(ROOT, "instr", "contour.instr")
SR = 48000
C4 = 261.6256
DEF = dict(gkspeed=0.5, gkpitch=0.6, gkloopstart=0.6, gkloopsize=0.35, gkdensity=0.75, gkwindow=0.08,
           gkoverlap=0.2, gkblend=0, gkfreeze=0, gkrecord=0, gksource=0, gkreset=0, gkfilestate=0)
ALTS = ("start_alt=0 size_alt=0.667 density_alt=0.5 window_alt=0.2 overlap_alt=0.28 blend_alt=0.3 "
        "pitch_alt=0")
RESULTS = []
LENA = [4, 5, 7, 8, 12, 16, 24, 32, 64]
LENB = [3, 4, 5, 5, 9, 12, 20, 24, 48]
LENC = [16, 12, 16, 12, 16, 24, 32, 48, 64]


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


def lenz(i):
    """alt Overlap value for length zone i (0..8)."""
    return (i + 0.5) / 9


def sclz(i):
    """alt Start value for scale i (0..12)."""
    return (i + 0.5) / 13


def engz(i, tw=0.5):
    """Window value for voice i (0..5) at brightness tw."""
    return (i + 0.1 + 0.8 * tw) / 6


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
    n = 70 * SR
    z = np.zeros(n)
    stereo_wav("in_silence.wav", z, z)
    S.write_wav(os.path.join(OUT, "dummy.wav"), np.zeros(SR), SR)
    t = np.arange(n) / SR
    lfo = 0.5 * np.sin(2 * np.pi * 0.25 * t)          # a slow 0.25 Hz sine (a contour to follow)
    stereo_wav("in_lfo.wav", lfo, lfo)


LOG = r'''
kk = 0
spl:
if kk >= gkSn kgoto spe
k1 = gkStr[kk]
k2 = gkSx[kk]
k3 = gkSnt[kk]
k4 = gkSsd[kk]
k5 = gkSid[kk]
k6 = gkSlk[kk]
fprintks "sp_NAME.txt", "%.5f %.0f %.6f %.4f %.0f %.0f %.0f\n", kt, k1, k2, k3, k4, k5, k6
kk = kk + 1
kgoto spl
spe:
kk = 0
evl:
if kk >= gkDn kgoto eve
k1 = gkDtr[kk]
k2 = gkDf[kk]
k3 = gkDv[kk]
k4 = gkDvo[kk]
k5 = gkDe[kk]
k6 = gkDst[kk]
k7 = gkDnt[kk]
fprintks "ev_NAME.txt", "%.5f %.0f %.4f %.4f %.0f %.0f %.0f %.0f\n", kt, k1, k2, k3, k4, k5, k6, k7
kk = kk + 1
kgoto evl
eve:
kst metro 50
if kst == 1 then
fprintks "st_NAME.txt", "%.4f %.5f %.4f %.0f %.0f %.0f %.0f %.0f %.0f %.0f %.0f %.0f %.4f %.0f %.0f\n", kt, gkPhi, gkFref, gkClk, gkFz, gkWrite, gkIn, gkOsc, gkScl, gkTon, gkMo, gkFo, gkGa, gkCr + 12 * gkCq, gkNact
endif
kgc changed gkeol
if kgc == 1 then
fprintks "gate_NAME.txt", "%.5f %.0f\n", kt, gkeol
endif
'''
MEM = r'''
kmm metro 4
if kmm == 1 then
kj = 0
mml:
kmv table kj, giMX
fprintks "mem_NAME.txt", "%.6f ", kmv
kj = kj + 1
if kj < 192 kgoto mml
fprintks "mem_NAME.txt", "%.3f\n", kt
endif
'''


def loadtxt(p, cols):
    return np.loadtxt(p, ndmin=2) if os.path.exists(p) and os.path.getsize(p) else np.zeros((0, cols))


def run(name, secs, auto, seed=7, wav="in_silence.wav", alt=ALTS, mem=False):
    """Render; returns dict(x, sp=steps, ev=strikes, st=state, gate=[(t, v)], cpu, mem)."""
    for f in ("sp_%s.txt", "ev_%s.txt", "st_%s.txt", "gate_%s.txt", "mem_%s.txt"):
        p = os.path.join(OUT, f % name)
        if os.path.exists(p):
            os.remove(p)
    seedl = "gkSeed = %d\n" % seed
    csd = S.make_csd(INSTR, name, secs, seedl + auto + LOG.replace("NAME", name) +
                     (MEM.replace("NAME", name) if mem else ""), sets=alt, wav="dummy.wav")
    x, cpu = S.render(csd, os.path.join(OUT, wav), name)
    r = dict(x=x, cpu=cpu)
    r["sp"] = loadtxt(os.path.join(OUT, "sp_%s.txt" % name), 7)
    r["ev"] = loadtxt(os.path.join(OUT, "ev_%s.txt" % name), 8)
    r["st"] = loadtxt(os.path.join(OUT, "st_%s.txt" % name), 14)
    g = loadtxt(os.path.join(OUT, "gate_%s.txt" % name), 2)
    r["gate"] = [tuple(v) for v in g]
    if mem:
        r["mem"] = loadtxt(os.path.join(OUT, "mem_%s.txt" % name), 193)
    return r


def tr(a, k):
    """rows of a step/strike log for track k."""
    return a[a[:, 1] == k] if len(a) else a


def win(a, t0, t1):
    return a[(a[:, 0] >= t0) & (a[:, 0] < t1)] if len(a) else a


def rms(x, t0, t1):
    s = x[int(t0 * SR):int(t1 * SR)]
    return float(np.sqrt(np.mean(s ** 2))) if len(s) else 0.0


def db(v):
    return 20 * math.log10(max(v, 1e-9))


def sc_smoke():
    print("smoke (defaults)")
    r = run("smoke", 12, base())
    x = r["x"]
    a = tr(r["sp"], 0)
    ev = r["ev"]
    pk = float(np.abs(x).max())
    check("defaults: A steps at ~3.3/s, notes sound, level sane, no NaN",
          len(a) > 30 and len(ev) > 15 and 0.05 < pk < 1 and not np.isnan(x).any(),
          "%d steps, %d strikes, peak %.3f, rms %.1f dB" % (len(a), len(ev), pk, db(rms(x, 2, 12))))


def rate_of(sp):
    """A steps per second at Speed sp (free)."""
    return 3.333333 * 2 ** (6 * (min(sp, 0.88) - 0.5))


def longest(mask):
    best = r = 0
    for m in mask:
        r = r + 1 if m else 0
        best = max(best, r)
    return best


def lag1(d):
    return float(np.corrcoef(d[:-1], d[1:])[0, 1]) if len(d) > 3 and d.std() > 0 else 0.0


def sc_rho():
    print("rho (Start) at Size 0.35")
    rows = []
    for st in (0.1, 0.5, 0.9):
        r = run("rho%d" % int(st * 10), 62, base(gkloopstart=st, gkspeed=0.8, gkoverlap=0, gkdensity=1))
        a = tr(win(r["sp"], 1.5, 62), 0)
        d = np.diff(a[:, 2])
        dn = np.abs(np.diff(a[:, 3]))
        rows.append((st, lag1(d), float(np.median(np.abs(d))) * 12, float(np.mean(dn)), len(a)))
    for st, ac, med, mi, n in rows:
        print("    Start %.1f: lag-1 step correlation %+.2f, median |step| %.2f st, mean |interval| %.2f st (%d steps)" % (st, ac, med, mi, n))
    check("step correlation < -0.3 at Start 0.1, |.| < 0.15 at noon, > 0.45 at 0.9",
          rows[0][1] < -0.3 and abs(rows[1][1]) < 0.15 and rows[2][1] > 0.45,
          " ".join("%+.2f" % r[1] for r in rows))
    m = [r[2] for r in rows]
    check("rho leaves the typical step alone (median |step| within +-35 % of noon's)",
          max(m) / m[1] < 1.35 and min(m) / m[1] > 0.65, " ".join("%.2f" % v for v in m))


def sc_delta():
    print("delta (Size) at Start 0.5")
    mi, uniq, iv = [], [], []
    for sz in (0, 0.2, 0.4, 0.6, 0.8, 0.97):
        r = run("delta%d" % int(sz * 100), 32, base(gkloopsize=sz, gkloopstart=0.5, gkspeed=0.8, gkoverlap=0, gkdensity=1))
        a = tr(win(r["sp"], 1.5, 32), 0)
        mi.append(float(np.mean(np.abs(np.diff(a[:, 2])))) * 12)
        uniq.append(len(set(a[:, 3])))
        iv.append(float(np.mean(np.abs(np.diff(a[:, 3])))))
    check("the mean contour step rises monotonically with Size; Size 0 = one note",
          all(b > a for a, b in zip(mi, mi[1:])) and uniq[0] == 1,
          " ".join("%.2f" % v for v in mi) + " st; notes at Size 0: %d" % uniq[0])
    check("the melody's intervals grow with it (mean |interval| between notes rises)", all(b > a for a, b in zip(iv, iv[1:])),
          " ".join("%.2f" % v for v in iv) + " st")


def sc_walk():
    print("walk (long, at the extremes)")
    worst, lng, nan, bad = 0, 0, 0, 0
    for st in (0, 1):
        for sz in (0.2, 0.5, 0.9):
            r = run("walk%d_%d" % (st, int(sz * 10)), 92, base(gkloopstart=st, gkloopsize=sz, gkspeed=0.88, gkoverlap=0.5, gkdensity=0.5))
            a = tr(r["sp"], 0)
            x = a[:, 2]
            bad += int(np.sum(np.abs(x) > 1.0000001))
            worst = max(worst, float(np.mean(np.abs(x) > 0.95)))
            lng = max(lng, longest(np.abs(x) > 0.9))
            nan += int(np.isnan(r["x"]).sum())
    check("bounded (|x| <= 1), never stuck at an edge (longest stay beyond 0.9 <= 24 steps, beyond 0.95 < 10 %), no NaN",
          bad == 0 and lng <= 24 and worst < 0.1 and nan == 0, "longest %d, worst share %.3f, NaN %d" % (lng, worst, nan))


def locked_passes(a, L):
    """split a track's locked steps into whole passes (from the first locked step)."""
    lk = a[a[:, 6] == 1]
    n = len(lk) // L
    return [lk[i * L:(i + 1) * L] for i in range(n)]


def sc_capture():
    print("capture (Freeze at 8 s, Overlap 0)")
    r = run("capture", 30, base(gkoverlap=0, gkblend=1, gkdensity=1, gkspeed=0.8) + steps("gkfreeze", (0, 0), (8, 1)))
    ok = True
    det = []
    for k, L in ((0, LENA[2]), (1, LENB[2]), (2, LENC[2])):
        a = tr(r["sp"], k)
        live = a[a[:, 6] == 0]
        ps = locked_passes(a, L)
        last = live[-L:, 2]
        same = all(np.array_equal(p[:, 2], last) for p in ps[:5])
        notes = all(np.array_equal(p[:, 3], ps[0][:, 3]) for p in ps[:5])
        ok = ok and same and notes and len(ps) >= 3
        det.append("%s: %d passes of %d" % ("ABC"[k], len(ps), L))
    check("each track loops its last L steps exactly, every pass identical (contour and notes)", ok, ", ".join(det))
    st = r["st"]
    check("no steps lost at the capture (A keeps its step rate through 8 s)",
          abs(len(win(tr(r["sp"], 0), 6, 10)) - 4 * rate_of(0.8)) <= 2, "%d steps in 6-10 s" % len(win(tr(r["sp"], 0), 6, 10)))


def sc_requant():
    print("requant (a locked phrase through other scales, and up an octave)")
    auto = (base(gkoverlap=0, gkdensity=1, gkloopsize=0.45) + steps("gkfreeze", (0, 0), (5, 1)) +
            steps("gkloopstart_alt", (0, sclz(0)), (10, sclz(1)), (15, sclz(7)), (20, sclz(9)), (25, sclz(11))) +
            steps("gkpitch", (0, 0.6), (30, 0.8)))
    r = run("requant", 36, auto, alt=alts(overlap_alt=lenz(3)))
    a = tr(r["sp"], 0)
    L = LENA[3]
    ps = locked_passes(a, L)
    ref = ps[0][:, 2]
    dirx = np.sign(np.diff(ref))
    okc = all(np.array_equal(p[:, 2], ref) for p in ps)
    agree = []
    for p in ps:
        dn = np.sign(np.diff(p[:, 3]))
        agree.append(np.mean((dn == dirx) | (dn == 0)))
    sets = {0: [0, 2, 4, 5, 7, 9, 11], 1: [0, 2, 3, 5, 7, 8, 10], 7: [0, 2, 4, 7, 9], 9: [0, 2, 4, 6, 8, 10], 11: list(range(12))}
    inscale = True
    for t0, t1, sc in ((6, 10, 0), (11, 15, 1), (16, 20, 7), (21, 25, 9), (26, 30, 11)):
        w = win(a, t0, t1)
        inscale = inscale and all(int(round(n)) % 12 in sets[sc] for n in w[:, 3])
    check("the contour never changes; through five scales its notes keep its direction (no reversals) and stay in each scale",
          okc and min(agree) >= 0.99 and inscale, "%d passes, worst agreement %.2f" % (len(ps), min(agree)))
    ev = tr(r["ev"], 0)
    e1 = win(ev, 26.5, 29.9)
    e2 = win(ev, 30.5, 34)
    rat = []
    for row in e2:
        st_idx = row[7]
        m = e1[e1[:, 7] == st_idx]
        if len(m):
            rat.append(1200 * math.log2(row[2] / m[-1, 2]))
    check("Pitch +1 V: every note exactly an octave up (within 1 cent)", len(rat) > 5 and max(abs(v - 1200) for v in rat) < 1,
          "%d pairs, worst %+.3f cents" % (len(rat), max(abs(v - 1200) for v in rat) if rat else 99))


def sc_steer():
    print("steer (touch to take over)")
    auto = (base(gkoverlap=0, gkdensity=1, gkspeed=0.7) + steps("gkfreeze", (0, 0), (4, 1)) +
            steps("gkloopstart", (0, 0.6), (20, 0.62), (30, 0.1), (45, 0.95)) +
            steps("gkloopsize", (0, 0.35), (45, 0.8)))
    r = run("steer", 60, auto, alt=alts(overlap_alt=lenz(5)))
    a = tr(r["sp"], 0)
    L = LENA[5]
    lk = a[a[:, 6] == 1]
    i1 = win(lk, 4, 29.9)[:, 5]
    exact = np.array_equal(i1, np.arange(len(i1)) % L)
    check("untouched (and moved less than 0.03): straight on, exactly", exact and len(i1) > 3 * L, "%d steps" % len(i1))
    i2 = win(lk, 31, 44.9)[:, 5]
    d2 = (np.diff(i2) + L // 2) % L - L // 2
    flips = np.mean(np.sign(d2[:-1]) != np.sign(d2[1:]))
    i3 = win(lk, 46, 60)[:, 5]
    d3 = (np.diff(i3) + L // 2) % L - L // 2
    jumps = np.mean(np.abs(d3) > 1)
    j2 = np.mean(np.abs(d2) > 1)
    check("Start touched to 0.1: the playhead zigzags (direction flips > 60 %); Start 0.9 + Size 0.8: it runs and jumps (> 25 %)",
          flips > 0.6 and jumps > 0.25 and j2 < 0.05, "flips %.2f, jumps %.2f (before Size: %.2f)" % (flips, jumps, j2))


def sc_mutation():
    print("mutation, WRITE, restore")
    auto = (base(gkoverlap=0.6, gkdensity=1, gkspeed=0.75) + steps("gkfreeze", (0, 0), (4, 1)) +
            steps("gkrecord", (0, 0), (20, 1), (40, 0)) + pulses(41.0, name="gkfilestate").replace("0.01", "0.05"))
    r = run("mutation", 48, auto, alt=alts(overlap_alt=lenz(4)), mem=True)
    mm = r["mem"]
    t = mm[:, -1]
    m = mm[:, :-1]
    i0 = np.argmax(t > 4.3)
    org = m[i0]
    off = m[(t > 4.3) & (t < 19.9)]
    unchanged = np.all(np.abs(off - org) < 1e-6)
    ch = [int(np.sum(np.abs(m[np.argmin(np.abs(t - tt))] - org) > 1e-6)) for tt in (24, 30, 36, 39.8)]
    back = m[np.argmin(np.abs(t - 43))]
    a = tr(r["sp"], 0)
    played = win(a, 4.3, 19.9)
    L = LENA[4]
    var = np.sum(np.abs(played[:, 2] - org[64 - L + played[:, 5].astype(int)]) > 1e-6)
    check("WRITE off: the loop varies as it plays (%d steps) but the memory never changes" % var, unchanged and var > 0, "")
    check("WRITE on: the memory drifts further and further from the capture (slots changed by 24 / 30 / 36 / 40 s)",
          ch[0] > 0 and ch[-1] > ch[0] and all(b >= a - 2 for a, b in zip(ch, ch[1:])), " ".join(str(c) for c in ch))
    check("File: every memory back to the capture exactly", np.all(np.abs(back - org) < 1e-6),
          "max diff %.2g" % np.abs(back - org).max())
    fr = []
    for ov in (0.4, 0.95):
        rr = run("mut%d" % int(ov * 100), 30, base(gkoverlap=ov, gkdensity=1, gkspeed=0.75) + steps("gkfreeze", (0, 0), (4, 1)) +
                 steps("gkrecord", (0, 0), (5, 1)), alt=alts(overlap_alt=lenz(4)), mem=True)
        mx = rr["mem"]
        o = mx[np.argmax(mx[:, -1] > 4.3), :-1]
        fr.append(int(np.sum(np.abs(mx[-1, :-1] - o) > 1e-6)))
    check("more Overlap, more change (slots changed in 25 s: Overlap 0.4 < 0.95)", fr[1] > fr[0], "%d < %d" % tuple(fr))


def sc_multi():
    print("multi (7 / 5 / 16, all three tracks)")
    r = run("multi", 122, base(gkblend=1, gkdensity=0.8, gkspeed=0.7) + steps("gkfreeze", (0, 0), (10, 1)))
    a, b, c = (tr(r["sp"], k) for k in range(3))
    ta = set(np.round(a[:, 0] * SR / 32).astype(int))
    okb = all(int(round(t * SR / 32)) in ta for t in b[:, 0])
    okc = all(int(round(t * SR / 32)) in ta for t in c[:, 0])
    na, nb, nc = len(win(a, 10, 120)), len(win(b, 10, 120)), len(win(c, 10, 120))
    check("B and C step exactly on A's ticks, at 1/2 and 1/4 of its rate", okb and okc and abs(na - 2 * nb) <= 2 and abs(na - 4 * nc) <= 4,
          "%d / %d / %d steps" % (na, nb, nc))
    starts = []
    for k, L, rows in ((0, 7, a), (1, 5, b), (2, 16, c)):
        lk = rows[rows[:, 6] == 1]
        s0 = lk[lk[:, 5] == 0, 0]
        starts.append(np.diff(s0))
    per = 1 / rate_of(0.7)
    ok = all(np.all(np.abs(d - d[0]) < 1.5 * 32 / SR) for d in starts)
    check("phrase starts keep their ratio for 110 s (each track's loop length constant to a k-cycle)", ok,
          "periods %.4f / %.4f / %.4f s (A step %.4f)" % (starts[0][0], starts[1][0], starts[2][0], per))


def sc_clock():
    print("clock (Reset)")
    pl = [round(2 + 0.25 * i, 4) for i in range(int(20 / 0.25))]
    r = run("clock", 34, base(gkdensity=1) + pulses(*pl))
    a = tr(r["sp"], 0)
    st = r["st"]
    late = win(a, 8, 21.9)
    dt = [min(abs(t - p) for p in pl) for t in late[:, 0]]
    check("locked to a 4 Hz clock: one step per pulse, each within 2 ms", len(late) >= 50 and max(dt) < 0.002,
          "%d steps, worst %.1f ms" % (len(late), 1000 * max(dt)))
    post = [len(win(a, t0, t0 + 1)) for t0 in np.arange(22, 33, 1)]
    f32 = float(np.interp(32, st[:, 0], st[:, 2]))
    check("clock gone: no burst, the tempo glides back to Speed's (3.33 steps/s within 5 % by 32 s)",
          max(post) <= 5 and abs(f32 / rate_of(0.5) - 1) < 0.05, "steps/s after: %s; %.3f at 32 s" % (post, f32))
    out = []
    for z, rr in ((7, 1), (10, 2), (4, 0.5), (12, 4)):
        kx = z + 0.5
        sp = 0.5 + (kx - 7.5) / (19.736842 if kx >= 7.5 else 15)
        q = run("ratio%d" % z, 9, base(gkspeed=sp) + pulses(*[round(1.5 + 0.5 * i, 3) for i in range(15)]))
        s = q["st"]
        f = float(np.median(s[(s[:, 0] > 4) & (s[:, 0] < 8), 2]))
        out.append((rr * 2, f))
    check("Speed with a clock: 1, 2, 1/2, 4 steps per pulse (of 2 Hz) within 1 %",
          all(abs(f / w - 1) < 0.01 for w, f in out), " ".join("%.3f/%.3f" % (f, w) for w, f in out))
    rng = np.random.default_rng(1)
    pj = [round(1.5 + 0.5 * i + rng.uniform(-0.002, 0.002), 4) for i in range(26)]
    q = run("jitter", 15, base() + pulses(*pj))
    s = q["st"]
    f = s[(s[:, 0] > 5) & (s[:, 0] < 14), 2]
    check("+-2 ms jitter: the step rate steady (spread < 1.5 %)", (f.max() - f.min()) / 2 < 0.015 * 2,
          "%.3f .. %.3f" % (f.min(), f.max()))
    q = run("tap", 6, base() + pulses(2.0, 2.4))
    s = q["st"]
    f = float(np.interp(2.6, s[:, 0], s[:, 2]))
    check("two taps 0.4 s apart: 2.5 steps/s", abs(f / 2.5 - 1) < 0.01, "%.3f" % f)


def sc_manual():
    print("manual (Speed fully CCW, Reset steps)")
    ts = (2, 3, 3.5, 5, 7.25)
    r = run("manual", 9, base(gkspeed=0.01, gkdensity=1) + pulses(*ts))
    a = tr(r["sp"], 0)
    ok = len(a) == len(ts) and all(abs(t - p) < 0.002 for t, p in zip(a[:, 0], ts))
    check("stopped: nothing moves; each Reset press = one step, at once", ok, "%d steps at %s" % (len(a), " ".join("%.3f" % t for t in a[:, 0])))


def sc_density():
    print("density")
    fr = []
    for dn in (0, 0.3, 0.6, 0.85):
        r = run("dens%d" % int(dn * 100), 32, base(gkdensity=dn, gkspeed=0.8, gkoverlap=0))
        a = tr(win(r["sp"], 1.5, 32), 0)
        fr.append(float(np.mean(a[:, 4])))
    want = [0, 0.3 / 0.85, 0.6 / 0.85, 1]
    check("the share of A's steps that sound follows Density (within 0.1)", all(abs(f - w) < 0.1 for f, w in zip(fr, want)),
          " ".join("%.2f/%.2f" % fw for fw in zip(fr, want)))
    r = run("densl", 22, base(gkdensity=0.5, gkoverlap=0) + steps("gkfreeze", (0, 0), (4, 1)), alt=alts(overlap_alt=lenz(5)))
    ps = locked_passes(tr(r["sp"], 0), 16)
    check("locked: the rests repeat pass after pass", len(ps) >= 3 and all(np.array_equal(p[:, 4], ps[0][:, 4]) for p in ps),
          "%d passes, %d of 16 sound" % (len(ps), int(ps[0][:, 4].sum()) if ps else 0))
    r = run("densr", 22, base(gkdensity=1, gkspeed=0.6, gkoverlap=0))
    a = tr(win(r["sp"], 2, 22), 0)
    e = tr(win(r["ev"], 2, 22), 0)
    check("Density at the top: ratchets (more strikes than steps)", len(e) > 1.15 * len(a), "%d strikes for %d steps" % (len(e), len(a)))


def sc_voices():
    print("voices (six engines)")
    names = ["Pluck", "Mallet", "Bell", "Reed", "West", "Wave"]
    res = []
    for e in range(6):
        r = run("voice%d" % e, 6, base(gkloopsize=0, gkdensity=0.85, gkwindow=engz(e), gkspeed=0.35, gkoverlap=0), alt=alts(blend_alt=0))
        x = r["x"].mean(axis=1)
        # each strike on its own (restruck notes with unrelated phases comb a long spectrum: a biased peak)
        ts = r["ev"][:, 0]
        cs = []
        for t0, t1 in zip(ts, np.append(ts[1:], ts[-1] + 0.5)):
            seg = x[int((t0 + 0.02) * SR):int((t0 + min(0.3, t1 - t0 - 0.01)) * SR)]
            if len(seg) > 2000:
                cs.append(1200 * math.log2(peakf(seg, C4, 0.03) / C4))
        res.append((names[e], float(np.median(cs)) if cs else 99, float(np.abs(x).max())))
    check("each voice sounds at its note (Size 0 = C4) within 3 cents",
          all(abs(c) < 3 and p > 0.05 for _, c, p in res), ", ".join("%s %+.2f" % (n, c) for n, c, _ in res))
    r = run("poly", 72, base(gkdensity=1, gkwindow=engz(2, 0.8), gkspeed=0.8, gkloopsize=0.5, gkblend=1) +
            steps("gkdensity", (0, 1), (10, 0)), alt=alts(density_alt=0.9))
    ev = win(r["ev"], 1, 10)
    nv = len(set(ev[:, 4].astype(int)))
    st = int(np.sum(ev[:, 6].astype(int) & 1))
    x = r["x"]
    jmp = float(np.abs(np.diff(x[int(1 * SR):int(10 * SR)], axis=0)).max())
    sa = r["st"]
    idle = sa[(sa[:, 0] > 10) & (sa[:, 14] == 0), 0]
    t_idle = float(idle[0]) - 10 if len(idle) else 99
    tail = db(rms(x, 70, 72))
    check("long bells overlap (%d voices in use, %d steals), steals don't click (largest sample jump %.3f), nothing rings on "
          "(every voice idle %.1f s after Density 0: a metal bell rings to -60 dB; %.0f dB at 60 s)" % (nv, st, jmp, t_idle, tail),
          nv >= 8 and jmp < 0.25 and t_idle < 55 and len(idle) and np.all(sa[sa[:, 0] > 10 + t_idle + 0.1, 14] == 0) and tail < -80, "")


def sc_harmony():
    print("harmony (alt Window)")
    share, runs = [], []
    for hw in (0, 0.45):
        r = run("hw%d" % int(hw * 100), 62, base(gkdensity=1, gkspeed=0.8, gkloopsize=0.3, gkoverlap=0), alt=alts(window_alt=hw))
        n = tr(r["sp"], 0)[:, 3].astype(int)
        share.append(float(np.mean(np.isin(n % 12, [0, 7]))))
        runs.append(longest(np.diff(n) == 0) + 1)
    check("weighting raises the root + fifth share (> +10 points) without much longer repeated notes",
          share[1] > share[0] + 0.10 and runs[1] <= runs[0] + 2, "%.2f -> %.2f, longest run %d -> %d" % (share[0], share[1], runs[0], runs[1]))
    sets = {0: [0, 2, 4, 5, 7, 9, 11], 1: [0, 2, 3, 5, 7, 8, 10], 2: [0, 2, 3, 5, 7, 9, 10], 3: [0, 2, 4, 5, 7, 9, 10],
            4: [0, 2, 4, 6, 7, 9, 11], 5: [0, 1, 3, 5, 7, 8, 10]}
    border = [4, 0, 3, 2, 1, 5]
    L = LENA[2]
    for nm, hw, col in (("modal", 0.5 + 0.1667 * 0.9, 10), ("fifths", 0.6667 + 0.1667 * 0.9, 11), ("NR", 0.8333 + 0.1667 * 0.9, 13)):
        r = run("h_" + nm, 62, base(gkdensity=1, gkspeed=0.8, gkoverlap=0), alt=alts(window_alt=hw))
        st = r["st"]
        a = tr(r["sp"], 0)
        vals = st[:, col]
        chg = np.nonzero(np.diff(vals) != 0)[0]
        bt = a[np.arange(len(a)) % L == L - 1, 0]          # times of A's boundary steps
        onb = all(np.min(np.abs(bt - st[i + 1, 0])) < 0.03 for i in chg) if len(chg) else False
        ok = True
        if nm == "modal":
            for row in a[2:]:
                mo = int(np.interp(row[0] + 0.001, st[:, 0], st[:, 10]))
                pass
            steps1 = np.all(np.abs(np.diff(vals[np.r_[0, chg + 1]])) == 1)
            ok = steps1
            # notes inside the current mode
            inm = []
            for row in win(a, 2, 60):
                mo = st[np.searchsorted(st[:, 0], row[0]) - 1, 10]
                md = border[int(min(max(1 + mo, 0), 5))]
                inm.append(int(round(row[3])) % 12 in sets[md])
            ok = ok and np.mean(inm) > 0.97
        elif nm == "fifths":
            ok = np.all(np.abs(np.diff(vals[np.r_[0, chg + 1]])) == 1) and np.all(np.abs(vals) <= 3)
            inm = []
            for row in win(a, 2, 60):
                fo = st[np.searchsorted(st[:, 0], row[0]) - 1, 11]
                pcs = [(p + 7 * int(fo)) % 12 for p in sets[0]]
                inm.append(int(round(row[3])) % 12 in pcs)
            ok = ok and np.mean(inm) > 0.97
        else:
            seq = vals[np.r_[0, chg + 1]].astype(int)
            ok = all(reachable(int(u), int(v)) for u, v in zip(seq, seq[1:]))
            ct = []
            for row in win(a, 2, 60):
                ch = int(st[np.searchsorted(st[:, 0], row[0]) - 1, 13])
                root, q = ch % 12, ch // 12
                ct.append(int(round(row[3])) % 12 in [root, (root + (3 if q else 4)) % 12, (root + 7) % 12])
            ok = ok and np.mean(ct) > 0.5
        check("%s: %d changes, each on a phrase boundary of A, each one step; notes fit" % (nm, len(chg)),
              ok and onb and len(chg) >= 3, "")


def nr_apply(ch, code):
    r, q = ch % 12, ch // 12
    for _ in range(3):
        o = code % 4
        code //= 4
        if o == 0:
            continue
        if o == 1:
            q = 1 - q
        elif o == 2:
            r, q = (r + 8 if q else r + 4) % 12, 1 - q
        else:
            r, q = (r + 3 if q else r + 9) % 12, 1 - q
    return r + 12 * q


def reachable(u, v):
    return any(nr_apply(u, c) == v for c in (1, 2, 3, 14, 11, 59, 9, 6, 13, 7, 27, 54, 38))


def sc_ensemble():
    print("ensemble (Blend)")
    got = []
    for b in (0, 0.3, 1):
        r = run("ens%d" % int(b * 10), 14, base(gkblend=b, gkdensity=1))
        got.append(sorted(set(win(r["ev"], 2, 14)[:, 1].astype(int))))
    check("Blend 0 = A; 0.3 = A + B; 1 = A + B + C", got == [[0], [0, 1], [0, 1, 2]], str(got))


def sc_input():
    print("input (Source: the input is the contour)")
    r = run("input", 22, base(gksource=1, gkloopsize=0.05, gkloopstart=0.5, gkspeed=0.8, gkoverlap=0), wav="in_lfo.wav")
    a = tr(win(r["sp"], 6, 22), 0)
    lfo = np.sin(2 * np.pi * 0.25 * a[:, 0])
    c = float(np.corrcoef(a[:, 2], lfo)[0, 1])
    r2 = run("input0", 22, base(gksource=0, gkloopsize=0.05, gkloopstart=0.5, gkspeed=0.8, gkoverlap=0), wav="in_lfo.wav")
    a2 = tr(win(r2["sp"], 6, 22), 0)
    c2 = float(np.corrcoef(a2[:, 2], np.sin(2 * np.pi * 0.25 * a2[:, 0]))[0, 1])
    check("Source on: the contour follows a 0.25 Hz input (corr > 0.8); off: it doesn't (< 0.5)", c > 0.8 and abs(c2) < 0.5,
          "%.2f / %.2f" % (c, c2))


def sc_osc():
    print("osc (the oscillator zone)")
    errs = []
    for p in (0.2, 0.4, 0.6, 0.8, 1.0):
        r = run("osc%d" % int(p * 10), 4, base(gkspeed=0.93, gkpitch=p, gkloopsize=0.4), alt=alts(blend_alt=0))
        x = r["x"].mean(axis=1)[int(1.5 * SR):]
        want = C4 * 2 ** ((p - 0.6) * 5)
        errs.append(1200 * math.log2(acf_f(x, want) / want))
    check("f0 = Pitch, 1 V/oct over 4 octaves (the cycle's period within 1 cent)", max(abs(e) for e in errs) < 1,
          " ".join("%+.2f" % e for e in errs))
    r = run("oscfz", 8, base(gkspeed=0.93, gkloopsize=0.5) + steps("gkfreeze", (0, 0), (3, 1)), alt=alts(blend_alt=0))
    x = r["x"].mean(axis=1)
    per = SR / C4
    seg = x[int(6 * SR):int(6 * SR) + int(per * 40)]
    k = int(round(per * 20))
    cc = float(np.corrcoef(seg[:k], seg[k:2 * k])[0, 1]) if seg.std() > 0 else 0
    live = x[int(1.5 * SR):int(1.5 * SR) + int(per * 40)]
    cl = float(np.corrcoef(live[:k], live[k:2 * k])[0, 1]) if live.std() > 0 else 0
    dc = abs(float(np.mean(x[int(4 * SR):]))) / max(rms(r["x"].mean(axis=1)[:, None], 4, 8), 1e-9)
    check("Freeze holds the cycle (20 periods apart corr %.4f, live %.3f), DC %.2f %% of rms" % (cc, cl, 100 * dc),
          cc > 0.999 and dc < 0.01, "")


def gate_stats(g, t0=0, t1=1e9):
    rises = [t for t, v in g if v == 1 and t0 <= t < t1]
    highs, lows = [], []
    for (ta, va), (tb, vb) in zip(g, g[1:]):
        if t0 <= ta < t1:
            (highs if va == 1 else lows).append(tb - ta)
    return rises, highs, lows


def sc_pulse():
    print("pulse (the gate out)")
    r = run("pulse", 22, base(gkblend=1, gkdensity=1, gkspeed=0.85))
    rises, hi, lo = gate_stats(r["gate"], 1.5)
    a = tr(win(r["ev"], 1.5, 22), 0)
    others = win(r["ev"], 1.5, 22)
    others = others[others[:, 1] != 0]
    okm = all(((t - a[:, 0] >= -0.0015) & (t - a[:, 0] < 0.021)).any() for t in rises)
    lone = [t for t in others[:, 0] if np.min(np.abs(a[:, 0] - t)) > 0.03]
    okn = all(np.min(np.abs(np.array(rises) - t)) > 0.0015 for t in lone) if lone and rises else True
    check("every high 9.3 - 11.4 ms, every low >= 8 ms; pulses only at A's notes (B and C's alone give none)",
          len(hi) > 20 and min(hi) >= 0.0093 and max(hi) <= 0.0114 and min(lo) >= 0.0079 and okm and okn,
          "%d pulses, %d A strikes, high %.1f-%.1f ms, low >= %.1f ms" % (len(rises), len(a), 1000 * min(hi), 1000 * max(hi), 1000 * min(lo)))


def sc_seed():
    print("seed")
    a = run("seedA", 10, base(gkblend=1), seed=11)["sp"]
    b = run("seedB", 10, base(gkblend=1), seed=11)["sp"]
    c = run("seedC", 10, base(gkblend=1), seed=12)["sp"]
    check("the same seed repeats exactly, another differs", a.shape == b.shape and np.allclose(a, b) and
          (a.shape != c.shape or not np.allclose(a, c)), "%d / %d / %d steps" % (len(a), len(b), len(c)))


def sc_sweep():
    print("sweep (stability, CPU)")
    auto = ("gkloopsize = frac(kt * 0.13)\ngkdensity = frac(kt * 0.17)\ngkwindow = frac(kt * 0.11)\n"
            "gkoverlap = frac(kt * 0.07)\ngkloopstart = frac(kt * 0.3)\ngkpitch = -0.3 + frac(kt * 0.05) * 1.6\n"
            "gkspeed = frac(kt * 0.09)\ngkblend = frac(kt * 0.23)\ngkrecord = (frac(kt / 15) > 0.6 ? 1 : 0)\n"
            "gksource = (frac(kt / 11) > 0.7 ? 1 : 0)\ngkfreeze = (frac(kt / 7) > 0.5 ? 1 : 0)\n"
            "gkreset = (kt > 40 && frac(kt * 3) < 0.02 ? 1 : 0)\ngkfilestate = (frac(kt * 0.2) < 0.02 ? 1 : 0)\n"
            "gkloopstart_alt = frac(kt * 0.05)\ngkloopsize_alt = frac(kt * 0.06)\ngkdensity_alt = frac(kt * 0.04)\n"
            "gkwindow_alt = frac(kt * 0.08)\ngkoverlap_alt = frac(kt * 0.03)\ngkblend_alt = frac(kt * 0.02)\n"
            "gkpitch_alt = frac(kt * 0.07)\n")
    r = run("sweep", 62, base() + auto, wav="in_lfo.wav")
    x = r["x"][SR:]
    nan = int(np.isnan(x).sum())
    pk = float(np.nanmax(np.abs(x)))
    _, hi, _ = gate_stats(r["gate"])
    check("bounded, no NaN, gate never stuck (60 s of extremes)", nan == 0 and pk < 1 and (max(hi) if hi else 0) < 0.012,
          "peak %.3f, NaN %d, longest high %.1f ms" % (pk, nan, 1000 * (max(hi) if hi else 0)))
    rw = run("worst", 62, base(gkspeed=0.88, gkdensity=1, gkwindow=engz(2, 1), gkloopsize=0.6, gkblend=1, gkoverlap=0.9),
             alt=alts(density_alt=1, blend_alt=1))
    rd = run("cpudef", 62, base())
    ro = run("cpuosc", 62, base(gkspeed=0.97, gkblend=1))
    lp = "gkspeed = 0.625\ngkdensity = 0.5\ngkloopsize = 0.6\ngkblend = 0.85\n"
    _, cpul = S.render(S.make_csd(S.LOOPER, "looper", 62, lp, sets="start_alt=0", wav="dummy.wav"),
                       os.path.join(OUT, "in_silence.wav"), "looper")
    print("  CPU for 62 s: defaults %.1f s, sweep %.1f s, worst %.1f s (%d strikes/s), oscillator %.1f s, looper %.1f s"
          % (rd["cpu"], r["cpu"], rw["cpu"], len(rw["ev"]) / 60, ro["cpu"], cpul))
    check("CPU within 2x the factory looper, worst case included", max(r["cpu"], rw["cpu"], rd["cpu"], ro["cpu"]) < 2 * cpul,
          "%.2fx default, %.2fx sweep, %.2fx worst, %.2fx oscillator" % (rd["cpu"] / cpul, r["cpu"] / cpul, rw["cpu"] / cpul, ro["cpu"] / cpul))
    wp = float(np.abs(rw["x"][SR:]).max())
    check("the worst case stays under the limiter's knee (peak < 0.98)", wp < 0.98, "peak %.3f" % wp)


def sc_listen():
    print("listen (a listening set; not a test)")
    dst = os.path.join(ROOT, "firmware", "dist", "contour_sim", "listen") if os.name == "nt" else \
        "/mnt/c/Users/andyu/Documents/NebulaePD/firmware/dist/contour_sim/listen"
    os.makedirs(dst, exist_ok=True)
    jobs = [
        ("01_rho_zigzag", 20, base(gkloopstart=0.1, gkwindow=engz(0, 0.6)), ALTS),
        ("02_rho_zero", 20, base(gkloopstart=0.5, gkwindow=engz(0, 0.6)), ALTS),
        ("03_rho_runs", 20, base(gkloopstart=0.95, gkwindow=engz(0, 0.6)), ALTS),
        ("04_delta_small", 20, base(gkloopsize=0.18, gkwindow=engz(1, 0.4)), ALTS),
        ("05_delta_large", 20, base(gkloopsize=0.75, gkwindow=engz(1, 0.4)), ALTS),
        ("06_lock_requant", 32, base(gkwindow=engz(0, 0.5), gkoverlap=0) + steps("gkfreeze", (0, 0), (6, 1)) +
         steps("gkloopstart_alt", (0, sclz(0)), (14, sclz(1)), (22, sclz(8))), alts(overlap_alt=lenz(3))),
        ("07_ensemble_7_5_16", 40, base(gkblend=1, gkwindow=engz(1, 0.5), gkspeed=0.55), alts(blend_alt=0.4)),
        ("08_harmony_nr", 40, base(gkblend=0.5, gkwindow=engz(4, 0.4)), alts(window_alt=0.93)),
        ("09_reed_legato", 24, base(gkwindow=engz(3, 0.5), gkspeed=0.35, gkloopstart=0.75), alts(density_alt=0.95)),
        ("10_oscillator", 16, base(gkspeed=0.93, gkloopsize=0.4) + steps("gkfreeze", (0, 0), (9, 1)), alts(blend_alt=0.15)),
    ]
    for name, secs, auto, al in jobs:
        r = run("l_" + name, secs, auto, alt=al)
        x = np.clip(r["x"], -1, 1)
        stereo = (x * 32767).astype("<i2")
        import wave
        with wave.open(os.path.join(dst, name + ".wav"), "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(stereo.tobytes())
        print("  %s: %d strikes, peak %.2f" % (name, len(r["ev"]), float(np.abs(x).max())))


def acf_f(x, want, win=4096, hop=2048):
    """the period by autocorrelation (median over short windows; parabolic peak): for an evolving cycle whose
    phase is broken at every change, where a long spectrum would smear."""
    per = SR / want
    lo, hi = int(per * 0.97), int(per * 1.03) + 2
    fs = []
    for i in range(0, len(x) - win - hi, hop):
        a = x[i:i + win]
        if a.std() < 1e-6:
            continue
        r = np.array([np.dot(a, x[i + k:i + k + win]) for k in range(lo, hi)])
        j = int(np.argmax(r))
        if 0 < j < len(r) - 1:
            d = 0.5 * (r[j - 1] - r[j + 1]) / (r[j - 1] - 2 * r[j] + r[j + 1])
            fs.append(SR / (lo + j + d))
    return float(np.median(fs)) if fs else 0.0


def peakf(x, want, span=0.06):
    """the strongest spectral peak within +-span (fraction) of want, parabolic interpolation."""
    n = 1 << 18
    seg = x[:n] * np.hanning(min(len(x), n))
    sp = np.abs(np.fft.rfft(seg, n))
    fr = np.fft.rfftfreq(n, 1 / SR)
    m = (fr > want * (1 - span)) & (fr < want * (1 + span))
    i = np.argmax(np.where(m, sp, 0))
    if 0 < i < len(sp) - 1:
        a, b, c = np.log(sp[i - 1:i + 2] + 1e-12)
        d = 0.5 * (a - c) / (a - 2 * b + c)
    else:
        d = 0
    return (i + d) * SR / n


def sc_m609():
    print("m609 (Csound 6.09.1)")
    res = []
    jobs = (("m609", base(gkdensity=0.85, gkwindow=engz(1)) + "gkfreeze = (kt > 5 && kt < 12 ? 1 : 0)\n",
             alts(overlap_alt=lenz(3), blend_alt=0)),
            ("m609p", base(gkdensity=0.85, gkloopsize=0, gkwindow=engz(5, 1), gkspeed=0.3),
             alts(blend_alt=0, density_alt=1)))
    for name, auto, al in jobs:
        csd = S.make_csd(INSTR, name, 12, "gkSeed = 7\n" + auto + LOG.replace("NAME", name), sets=al, wav="dummy.wav")
        out = os.path.join(OUT, name + ".wav")
        env = dict(os.environ, CS609_MEM="512", CS609_FILES=os.path.join(OUT, "dummy.wav"))
        rr = subprocess.run(["node", os.path.join(ROOT, "tools", "run_csound609.js"), csd, "12", out], env=env,
                            capture_output=True, text=True, errors="replace")
        info = [ln for ln in rr.stdout.splitlines() if ln.startswith("###")]
        print("  " + " / ".join(info))
        if not any("compileOrc returned 0" in ln for ln in info):
            print("\n".join(rr.stdout.splitlines()[-30:]))
        res.append((any("compileOrc returned 0" in ln for ln in info), S.read_wav(out) if os.path.exists(out) else np.zeros((SR, 2))))
    (ok1, x), (ok2, y) = res
    # the loop: 8 steps at 100 BPM eighths = 2.4 s; two passes alike
    L = int(2.4 * SR)
    a, b = x[int(7 * SR):int(7 * SR) + L, 0], x[int(7 * SR) + L:int(7 * SR) + 2 * L, 0]
    c = float(np.corrcoef(a, b)[0, 1]) if a.std() > 0 and b.std() > 0 else 0
    # Size 0: one note (the root) on the Wave voice, held (legato): C4
    d = y.mean(axis=1)[int(3 * SR):]
    e = 1200 * math.log2(peakf(d, C4) / C4) if np.abs(d).max() > 0 else 99
    pk = float(np.abs(x[SR:]).max())
    check("6.09: compiles, plays (peak %.3f), Size 0 = C4 on Wave (%+.2f cents), a locked loop repeats (corr %.3f), no NaN"
          % (pk, e, c), ok1 and ok2 and pk > 0.01 and abs(e) < 5 and c > 0.95 and not np.isnan(x).any()
          and not np.isnan(y).any(), "")


def main():
    make_inputs()
    want = sys.argv[1:] or ["smoke", "rho", "delta", "walk", "capture", "requant", "steer", "mutation", "multi",
                            "clock", "manual", "density", "voices", "harmony", "ensemble", "input", "osc", "pulse",
                            "seed", "sweep"]
    for w in want:
        globals()["sc_" + w]()
    print("\n%d/%d passed" % (sum(RESULTS), len(RESULTS)))
    sys.exit(0 if all(RESULTS) else 1)


if __name__ == "__main__":
    main()
