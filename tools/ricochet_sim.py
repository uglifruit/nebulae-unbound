#!/usr/bin/env python3
"""Offline tests of instr/ricochet.instr through real Csound (WSL 6.18 + numpy), plus Csound 6.09.1 (m609).

  wsl -u andy -- python3 /mnt/c/Users/andyu/Documents/NebulaePD/tools/ricochet_sim.py [scenario ...]
  python tools/ricochet_sim.py m609

The automation instrument (instr 50) logs every k-cycle with events (time, counted top turns of H1..H4,
coincidences, paradox entries, kicks) to ev_<name>.txt, the state every 5 ms to st_<name>.txt (time, range set,
Pulse source, positions X1..X4, Intersexon samples S1..S4, H2's bounds U2 L2, horses in paradox), the Pulse jack's
changes to gate_<name>.txt, and the engine's eight signals (the four averaged positions, then the four direction
signals) to raw_<name>.raw. There are no random numbers: every render is deterministic.

Phase 1 (one horse) and 2 (the network):
  smoke      defaults: plays by itself, bounded, events
  single     coupling 0: a triangle between the rails at the set rate, 1 V/oct over 4 octaves
  symmetry   Window: rise / fall times follow the map; the period follows D / rise + D / fall
  bounds     narrower bounds (the ears with a steady input): higher and quieter, by the room's ratio
  independent  coupling 0: four horses at four rates, each exact
  coupled    coupling 1: the horses keep their order, an inner horse turns where a neighbour meets it
  mixed      ORGANIC: the slow horses sweep the audio horses' pitch and level together
  paradox    Speed's top: bounded hyperoscillation; back down: a clean triangle again (recovery)
  rate       48 kHz against 96 kHz: the same tone, the same kind of network and paradox
  sense      small rate changes give different patterns; a survey of behaviours
  determ     two renders identical
Phase 3 (the instrument):
  reset      each kind of kick changes what follows
  freeze     the bounds stand still while the horses run; let go smoothly
  ears       Source: the inputs move the bounds; off: nothing
  intersexon Record: stepped samples bend the rates
  pulse      10 ms gates, >= 10 ms apart, from the slowest horse or coincidences
  sets       File steps the six range sets; held 1 s = the start state
  routing    alt Blend's six routings; Blend's three observations
  sweep      every control at its extremes: bounded, no NaN, never locked; levels
  cpu        CPU against the factory looper (each render between two looper renders; median of 5)
  listen     a listening set in firmware/dist/ricochet_sim/listen/ (not a test)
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

OUT = (os.path.join(ROOT, "firmware", "dist", "ricochet_sim") if os.name == "nt"
       else os.path.expanduser("~/ricochet_sim"))
S.OUT = OUT
INSTR = os.path.join(ROOT, "instr", "ricochet.instr")
SR = 48000
C3 = 130.8128
DEF = dict(gkspeed=0.5, gkpitch=0.6, gkloopstart=0.5, gkloopsize=0.56, gkdensity=0.5, gkwindow=0.5,
           gkoverlap=0.6, gkblend=0.15, gkfreeze=0, gkrecord=0, gksource=0, gkreset=0, gkfilestate=0)
ALTS = ("start_alt=0.5 size_alt=0.5 density_alt=0.5 window_alt=0.5 overlap_alt=0.5 blend_alt=0.0833 "
        "pitch_alt=0")
RESULTS = []
SETS = ["CLUSTER", "GRAIN", "ORGANIC", "SWARM", "RHYTHM", "EXTREME"]
ROUTES = ["PAIRS", "ALTERNATE", "EXTREMES", "INTERIOR", "DIFFERENCE", "LOGIC"]
K = math.log(100)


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


def rset(m, t0=1.1):
    """File presses from the load set (ORGANIC) to set m (0 CLUSTER .. 5 EXTREME), 60 ms apart from t0."""
    n = (m - 2) % 6
    if not n:
        return ""
    return "gkfilestate = (" + " || ".join("(kt > %g && kt < %g)" % (t0 + 0.06 * k, t0 + 0.06 * k + 0.03)
                                           for k in range(n)) + " ? 1 : 0)\n"


def knob(octs, span=3):
    """The rate knob value that gives an offset of octs octaves (inverse of span * u (0.35 + 0.65 u^2), v = (u+1)/2)."""
    lo, hi = -1.0, 1.0
    for _ in range(60):
        u = 0.5 * (lo + hi)
        if span * u * (0.35 + 0.65 * u * u) < octs:
            lo = u
        else:
            hi = u
    return 0.5 * (0.5 * (lo + hi) + 1)


def symk(s):
    """the knob for a symmetry s (inverse of RcSym)."""
    if s == 0:
        return 0.5
    v = abs(s) * 0.96 + 0.04
    return 0.5 + math.copysign(v, s) / 2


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
    # steady levels: left -0.4, right +0.4 (the ears pull the bounds in to +-0.4 at depth 1.5)
    stereo_wav("in_dc.wav", np.full(n, -0.4), np.full(n, 0.4))
    t = np.arange(n) / SR
    stereo_wav("in_sine.wav", 0.4 * np.sin(2 * np.pi * 220 * t), 0.4 * np.sin(2 * np.pi * 330 * t))
    # clicks: a short burst on both sides every 0.5 s from 2 s
    l = np.zeros(n)
    for tt in np.arange(2, 38, 0.5):
        i = int(tt * SR)
        l[i:i + 48] = 0.6 * np.exp(-np.arange(48) / 8)
    stereo_wav("in_clicks.wav", l, -l)


LOG = r'''
if gkN1 + gkN2 + gkN3 + gkN4 + gkNco + gkNpx + gkNkick > 0 then
fprintks "ev_NAME.txt", "%.5f %.0f %.0f %.0f %.0f %.0f %.0f %.0f\n", kt, gkN1, gkN2, gkN3, gkN4, gkNco, gkNpx, gkNkick
endif
kst metro 200
if kst == 1 then
fprintks "st_NAME.txt", "%.5f %.0f %.0f %.5f %.5f %.5f %.5f %.4f %.4f %.4f %.4f %.5f %.5f %.0f\n", kt, gkCfg, gkPsrc, gkX1, gkX2, gkX3, gkX4, gkS1, gkS2, gkS3, gkS4, gkU2, gkL2, gkPx
endif
kgc changed gkeol
if kgc == 1 then
fprintks "gate_NAME.txt", "%.5f %.0f\n", kt, gkeol
endif
fout "raw_NAME.raw", 0, gaP1, gaP2, gaP3, gaP4, gaD1, gaD2, gaD3, gaD4
'''


def loadtxt(p, cols):
    return np.loadtxt(p, ndmin=2) if os.path.exists(p) and os.path.getsize(p) else np.zeros((0, cols))


def run(name, secs, auto, wav="in_silence.wav", alt=ALTS, sr=None):
    """Render; returns dict(x=output, raw=(P1..P4, D1..D4), ev, st, gate, cpu). sr: render at another rate."""
    for f in ("ev_%s.txt", "st_%s.txt", "gate_%s.txt", "raw_%s.raw"):
        p = os.path.join(OUT, f % name)
        if os.path.exists(p):
            os.remove(p)
    csd = S.make_csd(INSTR, name, secs, auto + LOG.replace("NAME", name), sets=alt, wav="dummy.wav")
    if sr:
        s = open(csd).read().replace("sr = 48000", "sr = %d" % sr)
        open(csd, "w").write(s)
    x, cpu = S.render(csd, os.path.join(OUT, wav), name)
    r = dict(x=x, cpu=cpu)
    d = np.fromfile(os.path.join(OUT, "raw_%s.raw" % name), "<f4").astype(float)
    r["raw"] = d[:len(d) // 8 * 8].reshape(-1, 8)
    r["ev"] = loadtxt(os.path.join(OUT, "ev_%s.txt" % name), 8)
    r["st"] = loadtxt(os.path.join(OUT, "st_%s.txt" % name), 14)
    r["gate"] = [tuple(v) for v in loadtxt(os.path.join(OUT, "gate_%s.txt" % name), 2)]
    return r


def win(a, t0, t1):
    return a[(a[:, 0] >= t0) & (a[:, 0] < t1)] if len(a) else a


def seg(x, t0, t1, sr=SR):
    return x[int(t0 * sr):int(t1 * sr)]


def rms(x, t0=None, t1=None):
    s = x if t0 is None else seg(x, t0, t1)
    return float(np.sqrt(np.mean(s ** 2))) if len(s) else 0.0


def db(v):
    return 20 * math.log10(max(v, 1e-12))


def turns(dsig, sr=SR):
    """top-turn times (s) from a direction signal (+ rising, - falling): where it goes from >0 to <=0."""
    i = np.nonzero((dsig[:-1] > 0) & (dsig[1:] <= 0))[0] + 1
    return i / sr


def period_f(dsig, t0, t1, sr=SR):
    """mean frequency from top turns between t0 and t1."""
    t = turns(dsig, sr)
    t = t[(t >= t0) & (t < t1)]
    return (len(t) - 1) / (t[-1] - t[0]) if len(t) > 2 else 0.0


def cents(a, b):
    return 1200 * math.log2(a / b) if a > 0 and b > 0 else 9999


def centroid(x, sr=SR, lo=20, hi=None):
    sp = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
    fr = np.fft.rfftfreq(len(x), 1 / sr)
    m = (fr > lo) & (fr < (hi or sr / 2))
    return float((sp[m] * fr[m]).sum() / max(sp[m].sum(), 1e-30))


def fires(ev, col, t0=0, t1=1e9):
    e = win(ev, t0, t1)
    out = []
    for row in e:
        out += [row[0]] * int(row[col])
    return np.array(out)


def gate_stats(g, t0=0, t1=1e9):
    rises = [t for t, v in g if v == 1 and t0 <= t < t1]
    highs, lows = [], []
    for (ta, va), (tb, vb) in zip(g, g[1:]):
        if t0 <= ta < t1:
            (highs if va == 1 else lows).append(tb - ta)
    return rises, highs, lows


def classify(p, t0, t1, sr=SR):
    """a horse's behaviour from its position: still / periodic (turn intervals repeat) / complex."""
    d = np.diff(seg(p, t0, t1, sr))
    sg = np.sign(d)
    tt = np.nonzero((sg[:-1] > 0) & (sg[1:] < 0))[0]
    if len(tt) < 3:
        return "still"
    ioi = np.diff(tt)
    for per in range(1, min(40, len(ioi) // 3)):
        a, b = ioi[:-per], ioi[per:]
        if np.mean(np.abs(a - b) <= 2) > 0.9:
            return "periodic"
    return "complex"


# ---------------------------------------------------------------- Phase 1: one horse
def sc_smoke():
    print("smoke (defaults)")
    r = run("smoke", 12, base())
    x, raw = r["x"], r["raw"]
    pk = float(np.abs(x).max())
    nt = sum(len(fires(r["ev"], c, 2, 12)) for c in (1, 2, 3, 4))
    check("defaults: plays by itself, events keep coming, level sane, no NaN",
          nt > 20 and 0.05 < pk < 1 and not np.isnan(x).any() and not np.isnan(raw).any(),
          "%d counted top turns, out peak %.3f rms %.1f dB, positions %.2f..%.2f" % (nt, pk, db(rms(x[:, 0], 2, 12)),
                                                                              raw[:, :4].min(), raw[:, :4].max()))


def sc_single():
    print("single (coupling 0: a triangle at the set rate; 1 V/oct)")
    errs, shape = [], []
    for p in (0.2, 0.4, 0.6, 0.8, 1.0):
        r = run("single", 3, base(gkspeed=0, gkpitch=p, gkwindow=0.5) + rset(0))
        P, D = r["raw"][:, 0], r["raw"][:, 4]
        want = C3 * 2 ** ((p - 0.6) * 5)
        errs.append(cents(period_f(D, 1.5, 3), want))
        s = seg(P, 1.5, 3)
        shape.append((s.max(), s.min()))
    check("H1 sounds at the set rate C1 .. C5 within 0.5 cents", max(abs(e) for e in errs) < 0.5,
          " ".join("%+.3f" % e for e in errs))
    check("between the rails: peaks at +1 / -1 (within one sample's travel)",
          all(a > 0.97 and a <= 1.0 + 1e-6 and b < -0.97 and b >= -1 - 1e-6 for a, b in shape),
          " ".join("%.3f/%.3f" % ab for ab in shape))
    # a pure triangle: odd harmonics at 1/n^2 (the 3rd at -19.1 dB)
    r = run("single3", 3, base(gkspeed=0, gkwindow=0.5) + rset(0))
    P = seg(r["raw"][:, 0], 1.5, 2.5)
    sp = np.abs(np.fft.rfft(P * np.hanning(len(P)))) ** 2
    fr = np.fft.rfftfreq(len(P), 1 / SR)
    h = [math.sqrt(sp[np.abs(fr - n * C3) < 4].sum()) for n in (1, 2, 3, 5)]
    check("a triangle: no even harmonics, the 3rd at -19 dB, the 5th at -28 dB",
          db(h[1] / h[0]) < -50 and abs(db(h[2] / h[0]) + 19.1) < 0.6 and abs(db(h[3] / h[0]) + 27.96) < 0.8,
          "2nd %.1f, 3rd %.1f, 5th %.1f dB" % (db(h[1] / h[0]), db(h[2] / h[0]), db(h[3] / h[0])))


def sc_symmetry():
    print("symmetry (Window)")
    out = []
    for s in (-1, -0.5, -0.2, 0, 0.2, 0.5, 1):
        r = run("sym", 4, base(gkspeed=0, gkwindow=symk(s)) + rset(0))
        P, D = r["raw"][:, 0], r["raw"][:, 4]
        d = seg(D, 1.5, 4)
        up = float(np.mean(d > 0))
        ra, fa = math.exp(-K * max(0, -s)), math.exp(-K * max(0, s))
        # rise time / period = (1/ra) / (1/ra + 1/fa); the period = 2 / (4 f ra) + 2 / (4 f fa)
        want_up = (1 / ra) / (1 / ra + 1 / fa)
        want_f = 1 / (2 / (4 * C3 * ra) + 2 / (4 * C3 * fa))
        f = period_f(D, 1.5, 4)
        out.append((s, up, want_up, f, want_f))
    ok = all(abs(u - wu) < 0.01 and abs(cents(f, wf)) < 3 for _, u, wu, f, wf in out)
    check("rising share and the period follow D / rise + D / fall across the knob (to 1:100)", ok,
          "; ".join("%+.1f: up %.3f/%.3f f %.2f/%.2f" % v for v in out))
    r = run("symsweep", 8, base(gkspeed=0) + rset(0) + "gkwindow = 0.5 + 0.5 * (kt - 1.5) / 6.5\n")
    d = r["raw"][:, 4]
    ups = [float(np.mean(seg(d, t, t + 0.5) > 0)) for t in np.arange(2, 7.5, 0.5)]
    check("a slow Window sweep: the rising share falls smoothly (triangle -> saw), no jumps",
          all(b <= a + 0.01 for a, b in zip(ups, ups[1:])) and ups[0] > 0.35 and ups[-1] < 0.12,
          " ".join("%.2f" % u for u in ups))


def sc_bounds():
    print("bounds (narrower room: higher, quieter)")
    r0 = run("bnd0", 4, base(gkspeed=0, gksource=1) + rset(0), wav="in_dc.wav", alt=alts(window_alt=0))
    r1 = run("bnd1", 4, base(gkspeed=0, gksource=1) + rset(0), wav="in_dc.wav", alt=alts(window_alt=1))
    f0, f1 = period_f(r0["raw"][:, 4], 1.5, 4), period_f(r1["raw"][:, 4], 1.5, 4)
    a0 = np.ptp(seg(r0["raw"][:, 0], 1.5, 4))
    a1 = np.ptp(seg(r1["raw"][:, 0], 1.5, 4))
    # ears 1.5 x (-0.4 / +0.4) -> bounds +0.4 / -0.4: room 0.8 instead of 2
    check("room 2 -> 0.8: frequency x 2.5 (%.2f -> %.2f Hz), excursion x 0.4 (%.3f -> %.3f)" % (f0, f1, a0, a1),
          abs(cents(f1 / f0, 2.5)) < 1 and abs(a1 / a0 - 0.4) < 0.01, "")


def sc_independent():
    print("independent (coupling 0: four horses, four rates)")
    o = (-1.0, -0.3, 0.45, 1.6)
    r = run("indep", 4, base(gkspeed=0, gkloopstart=knob(o[0]), gkdensity=knob(o[1]), gkloopsize=knob(o[2]),
                             gkoverlap=knob(o[3])) + rset(0))
    errs = [cents(period_f(r["raw"][:, 4 + k], 1.5, 4), C3 * 2 ** o[k]) for k in range(4)]
    check("each at its own rate within 0.5 cents (offsets %s octaves)" % (o,), max(abs(e) for e in errs) < 0.5,
          " ".join("%+.3f" % e for e in errs))


# ---------------------------------------------------------------- Phase 2: the network
def stats(r, t0, t1, sr=SR):
    """per-horse: rate of top turns, excursion, behaviour; network: order kept, paradox share, output centroid."""
    raw = r["raw"]
    out = []
    for k in range(4):
        t = turns(raw[:, 4 + k], sr)
        t = t[(t >= t0) & (t < t1)]
        p = seg(raw[:, k], t0, t1, sr)
        out.append((len(t) / (t1 - t0), float(np.ptp(p)), classify(raw[:, k], t0, t1, sr), float(p.min()), float(p.max())))
    p = seg(raw[:, :4], t0, t1, sr)
    order = float(np.mean((p[:, 0] >= p[:, 1] - 1e-3) & (p[:, 1] >= p[:, 2] - 1e-3) & (p[:, 2] >= p[:, 3] - 1e-3)))
    st = win(r["st"], t0, t1)
    px = float(np.mean(st[:, 13] > 0)) if len(st) else 0
    c = centroid(seg(r["x"][:, 0], t0, t1, sr), sr) if r["x"] is not None else 0
    return out, order, px, c


def show(name, s):
    out, order, px, c = s
    print("  %-22s %s | order %.2f paradox %.2f centroid %5.0f Hz" % (
        name, " ".join("%7.1f/s %.2f %-8s" % h[:3] for h in out), order, px, c))
    if os.environ.get("RANGES"):
        print("  %22s %s" % ("", " ".join("   [%+.2f %+.2f]      " % h[3:] for h in out)))


def sc_survey():
    print("survey (not a test): every set at Speed 0.35 / 0.6 / 0.7 / 0.85 / 1, Window noon")
    sps = [float(v) for v in os.environ.get("SPEEDS", "0.35 0.6 0.7 0.85 1.0").split()]
    for m in range(6):
        for sp in sps:
            r = run("survey", 8, base(gkspeed=sp) + rset(m))
            show("%s sp %.2f" % (SETS[m], sp), stats(r, 3, 8))


def sc_coupled():
    print("coupled (Speed 70 %: the neighbours are the bounds)")
    r = run("coupled", 8, base(gkspeed=0.7) + rset(0))
    raw = r["raw"]
    out, order, px, c = stats(r, 2, 8)
    show("CLUSTER coupled", (out, order, px, c))
    # an inner horse turns at the top where its upper neighbour is (or has just been): contact turns
    t = turns(raw[:, 5])
    t = t[(t > 2) & (t < 8)]
    gap = np.array([abs(raw[int(v * SR), 1] - raw[int(v * SR) - 1, 0]) for v in t])
    check("the order H1 >= H2 >= H3 >= H4 is kept (%.0f %% of samples) without any sorting" % (100 * order),
          order > 0.97, "")
    check("H2 turns at the top where H1 meets it (%.0f %% of %d turns within 0.02)" % (100 * np.mean(gap < 0.02), len(t)),
          len(t) > 50 and np.mean(gap < 0.02) > 0.9, "")
    r0 = run("coupled0", 8, base(gkspeed=0) + rset(0))
    r5 = run("coupled5", 8, base(gkspeed=0.35) + rset(0))

    def offharm(rr):
        p = seg(rr["raw"][:, 0], 2, 8)
        sp = np.abs(np.fft.rfft(p * np.hanning(len(p)))) ** 2
        fr = np.fft.rfftfreq(len(p), 1 / SR)
        f0 = period_f(rr["raw"][:, 4], 2, 8)
        hn = fr / max(f0, 1)
        on = np.abs(hn - np.round(hn)) < 0.02 * np.maximum(np.round(hn), 1)
        return float(sp[~on & (fr > 20)].sum() / sp[fr > 20].sum())
    o = [offharm(x) for x in (r0, r5, r)]
    check("coupling moves H1's energy off its own harmonics (beating, interference): %s" % " ".join("%.3f" % v for v in o),
          o[0] < 0.01 and o[1] > o[0] and o[2] > 0.05, "")


def sc_mixed():
    print("mixed (ORGANIC: slow horses sweep the audio horses)")
    r = run("mixed", 14, base(gkspeed=0.7))
    raw = r["raw"]
    # H1's local period (between top turns) and its local excursion (max - min over that period)
    t = turns(raw[:, 4])
    t = t[(t > 3) & (t < 14)]
    per, exc = [], []
    for a, b in zip(t, t[1:]):
        s = raw[int(a * SR):int(b * SR), 0]
        per.append(b - a)
        exc.append(np.ptp(s))
    per, exc = np.array(per), np.array(exc)
    cc = float(np.corrcoef(per, exc)[0, 1])
    rng = math.log2(np.percentile(per, 95) / np.percentile(per, 5))
    check("H1's pitch moves %.1f octaves (5-95 %%) with H2 still on its knob" % rng, rng > 1, "")
    check("and its level moves with it: wide room = long period = big swing (correlation %.2f)" % cc, cc > 0.8, "")


def sc_paradox():
    print("paradox (Speed's top) and recovery")
    r = run("paradox", 10, base(gkspeed=1.0) + rset(0))
    raw = r["raw"]
    st = win(r["st"], 2, 10)
    share = float(np.mean(st[:, 13] > 0))
    pk = float(np.abs(raw[:, :4]).max())
    hi = centroid(seg(raw[:, 0], 3, 10), lo=2000)
    sp = np.abs(np.fft.rfft(seg(raw[:, 0], 3, 10) * np.hanning(7 * SR))) ** 2
    fr = np.fft.rfftfreq(7 * SR, 1 / SR)
    band = float(sp[(fr > 3000) & (fr < 12000)].sum() / sp[fr > 20].sum())
    check("full push: horses in paradox %.0f %% of the time, bounded (peak %.2f), no NaN" % (100 * share, pk),
          share > 0.2 and pk < 1.6 and not np.isnan(raw).any(), "")
    check("the hyperoscillation sits in the kHz (energy 3-12 kHz %.1f %%, centroid above 2 kHz %.0f Hz)" % (100 * band, hi),
          band > 0.01 and 4000 < hi < 12000, "")
    r = run("recover", 10, base() + rset(0) + steps("gkspeed", (0, 1.0), (5, 0.0)))
    st = r["st"]
    px_after = win(st, 5.1, 10)[:, 13]
    f = period_f(r["raw"][:, 4], 6, 10)
    check("Speed back to 0: out of paradox at once (%d samples in it after 5.1 s) and a clean triangle again (%.2f Hz)"
          % (int((px_after > 0).sum()), f), (px_after > 0).sum() == 0 and abs(cents(f, C3)) < 1, "")


def sc_rate():
    """A chaotic network can't match sample for sample at two rates; its statistics should. Each comparison is the
    mean over three neighbouring Start settings (an ensemble), centroids in the audible band only."""
    print("rate (48 kHz against 96 kHz, ensembles of three nearby settings)")
    res = {}
    for sr in (48000, 96000):
        a = run("rate_t%d" % sr, 3, base(gkspeed=0, gkdensity=knob(0.5)) + rset(0), sr=sr)
        org, par = [], []
        for st in (0.495, 0.5, 0.505):
            b = run("rate_c%d" % sr, 20, base(gkspeed=0.7, gkloopstart=st), sr=sr)
            s = stats(b, 3, 20, sr)
            org.append([h[0] for h in s[0]] + [centroid(seg(b["x"][:, 0], 3, 20, sr), sr, hi=16000)])
            c = run("rate_p%d" % sr, 10, base(gkspeed=1.0, gkloopstart=st) + rset(0), sr=sr)
            s = stats(c, 3, 10, sr)
            par.append([s[2], float(np.mean([h[0] for h in s[0]])), centroid(seg(c["x"][:, 0], 3, 10, sr), sr, hi=16000)])
        res[sr] = (period_f(a["raw"][:, 5], 1.5, 3, sr), np.mean(org, axis=0), np.mean(par, axis=0))
    a, b = res[48000], res[96000]
    check("one horse: the same pitch (%.3f / %.3f Hz)" % (a[0], b[0]), abs(cents(a[0], b[0])) < 0.5, "")
    check("ORGANIC coupled: each horse's turn rate and the output centroid within 25 %",
          all(abs(x / y - 1) < 0.25 for x, y in zip(a[1], b[1])),
          "48k %s / 96k %s" % (" ".join("%.1f" % v for v in a[1]), " ".join("%.1f" % v for v in b[1])))
    check("CLUSTER paradox: share within 0.15 (%.2f / %.2f), turn rate within 10 %% (%.0f / %.0f /s), centroid within "
          "25 %% (%.0f / %.0f Hz)" % (a[2][0], b[2][0], a[2][1], b[2][1], a[2][2], b[2][2]),
          abs(a[2][0] - b[2][0]) < 0.15 and abs(a[2][1] / b[2][1] - 1) < 0.1 and abs(a[2][2] / b[2][2] - 1) < 0.25, "")


def sc_sense():
    print("sense (small changes, distinct patterns)")
    ra = run("sense1", 16, base(gkspeed=0.7))
    rb = run("sense2", 16, base(gkspeed=0.7, gkloopstart=0.52))
    ta = set(np.round(turns(ra["raw"][:, 5]) / 0.002).astype(int))
    tb = set(np.round(turns(rb["raw"][:, 5]) / 0.002).astype(int))
    ta = {v for v in ta if v > 3000}
    tb = {v for v in tb if v > 3000}
    jac = len(ta & tb) / max(1, len(ta | tb))
    check("Start 0.50 -> 0.52 (ORGANIC, coupled) changes H2's turn pattern (overlap %.2f)" % jac, jac < 0.3, "")
    kinds = {}
    for m in range(6):
        for sp in (0.4, 0.7, 0.9):
            r = run("sv", 8, base(gkspeed=sp) + rset(m))
            for h in stats(r, 3, 8)[0]:
                kinds[h[2]] = kinds.get(h[2], 0) + 1
    check("a survey (6 sets x 3 Speeds x 4 horses): mostly complex, with periodic locks among them",
          kinds.get("complex", 0) > 30 and kinds.get("periodic", 0) >= 3, str(kinds))


def sc_determ():
    print("determinism")
    a = run("detA", 6, base(gkspeed=0.85, gkrecord=1) + pulses(2, 3, 4))["raw"]
    b = run("detB", 6, base(gkspeed=0.85, gkrecord=1) + pulses(2, 3, 4))["raw"]
    check("two renders are identical (no random numbers anywhere)", a.shape == b.shape and np.array_equal(a, b), "")


# ---------------------------------------------------------------- Phase 3: the instrument
KICKS = (3.0, 5.0, 7.0, 9.0)
KINDS = ["displace H1", "reverse H2 + H3", "part the closest pair", "rate impulse on H4"]


def sc_reset():
    print("reset (kicks: each kind changes what follows)")
    rs = [run("kick%d" % n, 11, base(gkspeed=0.7) + (pulses(*KICKS[:n]) if n else "")) for n in range(5)]
    for n in range(1, 5):
        a, b = rs[n - 1]["raw"], rs[n]["raw"]
        t = KICKS[n - 1]
        same = np.abs(seg(a[:, :4], 1, t) - seg(b[:, :4], 1, t)).max()
        diff = np.abs(seg(a[:, :4], t + 0.05, t + 2) - seg(b[:, :4], t + 0.05, t + 2)).max()
        ta = set(np.round(turns(a[:, 5])[turns(a[:, 5]) > t + 0.3] / 0.002).astype(int))
        tb = set(np.round(turns(b[:, 5])[turns(b[:, 5]) > t + 0.3] / 0.002).astype(int))
        ov = len(ta & tb) / max(1, len(ta | tb))
        nk = int(win(rs[n]["ev"], 0, 11)[:, 7].sum())
        check("kick %d (%s): identical before (%.1g), different after (%.2f), H2's pattern changed (overlap %.2f); %d kicks counted"
              % (n, KINDS[n - 1], same, diff, ov, nk), same < 1e-9 and diff > 0.1 and ov < 0.5 and nk == n, "")


def sc_freeze():
    print("freeze (bounds still, horses running)")
    r = run("freeze", 12, base(gkspeed=0.7) + steps("gkfreeze", (0, 0), (4, 1), (8, 0)))
    st = r["st"]
    f = win(st, 4.05, 7.95)
    a = win(st, 8.3, 12)
    check("held: H2's bounds stand still (sd %.1g / %.1g) while H2 keeps moving (sd %.2f)" % (f[:, 11].std(), f[:, 12].std(), f[:, 4].std()),
          f[:, 11].std() < 1e-6 and f[:, 12].std() < 1e-6 and f[:, 4].std() > 0.05, "")
    check("released: the bounds move again (sd %.2f)" % a[:, 11].std(), a[:, 11].std() > 0.05, "")
    kinds = [classify(r["raw"][:, k], 5, 7.9) for k in range(4)]
    check("held: every horse in a fixed room plays a steady cycle (%s)" % " ".join(kinds), all(k == "periodic" for k in kinds), "")
    # the release glides: the first 20 ms after release stay near the held bound, not a jump to the live value
    g = win(st, 7.99, 8.03)
    check("let go over ~80 ms: H2's upper bound moves at most %.3f in the first 40 ms" % np.ptp(g[:, 11]), np.ptp(g[:, 11]) < 0.5, "")


def sc_ears():
    print("ears (Source: the inputs move the bounds)")
    r0 = run("ears0", 4, base(gkspeed=0, gksource=0) + rset(0), wav="in_dc.wav", alt=alts(window_alt=1))
    f0 = period_f(r0["raw"][:, 4], 1.5, 4)
    check("Source off: a steady input changes nothing (%.2f Hz)" % f0, abs(cents(f0, C3)) < 0.5, "")
    a = run("earsA", 8, base(gkspeed=0.7, gksource=0), wav="in_sine.wav")
    b = run("earsB", 8, base(gkspeed=0.7, gksource=1), wav="in_sine.wav")
    d = np.abs(seg(a["raw"][:, :4], 2, 8) - seg(b["raw"][:, :4], 2, 8)).max()
    sp = np.abs(np.fft.rfft(seg(b["x"][:, 0], 2, 8))) ** 2
    fr = np.fft.rfftfreq(6 * SR, 1 / SR)
    share = float(sp[np.abs(fr - 220) < 3].sum() / sp[fr > 20].sum())
    check("Source on (alt Window noon): a 220 / 330 Hz input bends the network (difference %.2f) without simply passing "
          "through (220 Hz carries %.1f %% of the output)" % (d, 100 * share), d > 0.3 and share < 0.3, "")
    n = len(gate_stats(b["gate"], 2)[0])
    check("and the Pulse keeps counting the shaken horses' real swings (%d gates in 6 s)" % n, 5 < n < 300, "")


def sc_intersexon():
    print("intersexon (Record: stepped samples bend the rates)")
    a = run("isx0", 14, base(gkspeed=0.7))
    b = run("isx1", 14, base(gkspeed=0.7, gkrecord=1))
    st = win(b["st"], 3, 14)
    s1 = st[:, 7]
    vals = len(set(np.round(s1, 3)))
    ch = st[1:, 0][np.abs(np.diff(s1)) > 1e-6]
    ev = fires(b["ev"], 1, 3, 14)
    ok_t = all(np.any(np.abs(ev - t) < 0.006) for t in ch)
    check("S1 takes %d stepped values, changing only at H1's counted top turns (%d changes, all at one: %s)" % (vals, len(ch), ok_t),
          vals > 10 and ok_t, "")
    ra = [len(turns(a["raw"][:, 4 + k][int(3 * SR):])) for k in range(4)]
    rb = [len(turns(b["raw"][:, 4 + k][int(3 * SR):])) for k in range(4)]
    check("Record on changes the network's turn counts (off %s, on %s)" % (ra, rb),
          sum(abs(x - y) for x, y in zip(ra, rb)) > 0.1 * sum(ra), "")


def sc_pulse():
    print("pulse (the gate out)")
    r = run("pulse", 14, base(gkspeed=0.7))
    st = r["st"]
    rises, hi, lo = gate_stats(r["gate"], 3)
    srcs = st[:, 2].astype(int)
    used = sorted(set(srcs[st[:, 0] > 3]))

    def src_at(t):
        return int(srcs[max(0, np.searchsorted(st[:, 0], t) - 1)])
    ok, nev = True, 0
    for t in rises:
        s = src_at(t - 0.001)
        ev = fires(r["ev"], 1 + s, 2) if s < 4 else fires(r["ev"], 5, 2)
        ok = ok and bool(np.any((t - ev >= -0.0015) & (t - ev < 0.021)))
    for k in used:
        nev += len(fires(r["ev"], 1 + k, 3))
    check("ORGANIC: the source is a slow horse (%s); every gate at a counted top turn of the source of the moment (%d "
          "gates), 10 ms high, >= 10 ms low" % ("/".join("H%d" % (k + 1) for k in used), len(rises)),
          set(used) <= {1, 3} and ok and len(rises) > 5 and min(hi) >= 0.0093 and max(hi) <= 0.0114
          and min(lo) >= 0.0093, "")
    r = run("pulsec", 12, base(gkspeed=0.6) + rset(0))
    src = int(np.median(win(r["st"], 3, 12)[:, 2]))
    rises, hi, lo = gate_stats(r["gate"], 3)
    rate = len(rises) / 9
    ioi = np.diff(rises)
    cv = float(ioi.std() / ioi.mean()) if len(ioi) > 2 else 0
    check("CLUSTER (all fast), partly coupled: the source is H1 and H4 meeting; %.1f gates/s, irregular (spread %.2f), clean"
          % (rate, cv), src == 4 and 0.5 < rate < 30 and cv > 0.3 and (max(hi) if hi else 0) <= 0.0114
          and (min(lo) if lo else 1) >= 0.0093, "")
    # two free horses a little apart: they meet once per beat (a locked meeting is not news; a new one is)
    o4 = 0.05
    r = run("pulsel", 10, base(gkspeed=0, gkoverlap=knob(o4)) + rset(0))
    rises = gate_stats(r["gate"], 3)[0]
    beat = C3 * (2 ** o4 - 1)
    rate = (len(rises) - 1) / (rises[-1] - rises[0]) if len(rises) > 2 else 0
    check("CLUSTER, free, H4 %.0f cents above H1: they meet once per beat (%.2f gates/s, beat %.2f Hz)" % (1200 * o4, rate, beat),
          abs(rate / beat - 1) < 0.1, "")
    r = run("pulsef", 10, base(gkspeed=0.95) + rset(5))
    rises, hi, lo = gate_stats(r["gate"], 2)
    check("EXTREME near the top: clean gates however busy (%d, high %.1f-%.1f ms, low >= %.1f ms), never stuck"
          % (len(rises), 1000 * min(hi or [0]), 1000 * max(hi or [0]), 1000 * min(lo or [0])),
          len(rises) > 3 and max(hi) <= 0.0114 and min(lo) >= 0.0093, "")


def sc_sets():
    print("sets (File)")
    auto = "gkfilestate = (" + " || ".join("(kt > %g && kt < %g)" % (2 + 0.5 * k, 2.05 + 0.5 * k) for k in range(6)) + \
        " || (kt > 6 && kt < 7.3) ? 1 : 0)\n"
    r = run("sets", 8, base(gkspeed=0.7) + auto)
    st = r["st"]
    seq = [int(np.interp(t, st[:, 0], st[:, 1])) for t in (1.9, 2.3, 2.8, 3.3, 3.8, 4.3, 4.8)]
    check("File steps ORGANIC -> SWARM -> RHYTHM -> EXTREME -> CLUSTER -> GRAIN -> ORGANIC", seq == [2, 3, 4, 5, 0, 1, 2],
          " ".join(SETS[v] for v in seq))
    # held 1 s from 6 s: just after 7 s the start state (ORGANIC; the slow horses H2 / H4 back at 0.21 / -0.59 - the
    # audio-rate ones move too fast to catch at a 5 ms log)
    j = np.searchsorted(st[:, 0], 7.0) + 2
    i = np.searchsorted(st[:, 0], 6.9)
    x, x0 = st[j, [4, 6]], st[i, [4, 6]]
    check("held 1 s: ORGANIC, the horses placed again (H2 / H4 %.3f / %.3f, before %.3f / %.3f)" % (x[0], x[1], x0[0], x0[1]),
          int(st[j, 1]) == 2 and abs(x[0] - 0.21) < 0.06 and abs(x[1] + 0.59) < 0.06
          and (abs(x0[0] - 0.21) > 0.05 or abs(x0[1] + 0.59) > 0.05), "")


def sc_routing():
    print("routing (alt Blend) and observation (Blend)")
    o = (-1.0, -0.3, 0.45, 1.1)
    kn = dict(gkspeed=0, gkloopstart=knob(o[0]), gkdensity=knob(o[1]), gkloopsize=knob(o[2]), gkoverlap=knob(o[3]))
    want = {0: ([1, 1, 0, 0], [0, 0, 1, 1]), 1: ([1, 0, 1, 0], [0, 1, 0, 1]), 2: ([1, 0, 0, 0], [0, 0, 0, 1]),
            3: ([0, 1, 0, 0], [0, 0, 1, 0]), 4: ([1, -1, 0, 0], [0, 0, 1, -1])}
    for z in range(6):
        r = run("route", 4, base(gkblend=0, **kn) + rset(0), alt=alts(blend_alt=(z + 0.5) / 6))
        P = seg(r["raw"][:, :4], 1.5, 4)
        P = P - P.mean(axis=0)
        x = seg(r["x"], 1.5, 4)
        if z < 5:
            cl = np.linalg.lstsq(P, x[:, 0], rcond=None)[0]
            cr = np.linalg.lstsq(P, x[:, 1], rcond=None)[0]
            wl, wr = want[z]
            nl = cl / np.abs(cl).max()
            nr = cr / np.abs(cr).max()
            ok = np.abs(nl - wl).max() < 0.15 and np.abs(nr - wr).max() < 0.15
            check("%s: L = %s, R = %s (normalised weights of H1..H4)" % (ROUTES[z], " ".join("%+.2f" % v for v in nl),
                                                                         " ".join("%+.2f" % v for v in nr)), ok, "")
        else:
            D = seg(r["raw"][:, 4:], 1.5, 4)
            par = np.prod(D, axis=1)
            cl = abs(np.corrcoef(par, x[:, 0])[0, 1])
            cr = np.linalg.lstsq(P, x[:, 1], rcond=None)[0]
            nr = cr / np.abs(cr).max()
            check("LOGIC: left follows the four comparators' parity (correlation %.2f), right = all four (%s)"
                  % (cl, " ".join("%+.2f" % v for v in nr)), cl > 0.8 and np.abs(nr - 1).max() < 0.15, "")
    cors = []
    for bl in (0, 0.5, 1):
        r = run("obs", 4, base(gkblend=bl, **kn) + rset(0), alt=alts(blend_alt=2.5 / 6))
        x = seg(r["x"][:, 0], 1.5, 4)
        raw = seg(r["raw"], 1.5, 4)
        p = raw[:, 0] - raw[:, 0].mean()
        d = raw[:, 4]
        q = raw[:, 0] * raw[:, 1]
        q = q - q.mean()
        cors.append([abs(np.corrcoef(v, x)[0, 1]) for v in (p, d, q)])
    check("Blend left = positions, noon = direction signals, right = neighbour products (correlations %s)" %
          "; ".join(" ".join("%.2f" % v for v in c) for c in cors),
          cors[0][0] > 0.95 and cors[1][1] > 0.95 and cors[2][2] > 0.95, "")


def sc_sweep():
    print("sweep (stability, CPU)")
    auto = ("gkloopstart = frac(kt * 0.13)\ngkloopsize = frac(kt * 0.11)\ngkdensity = frac(kt * 0.17)\n"
            "gkoverlap = frac(kt * 0.07)\ngkwindow = frac(kt * 0.09)\ngkblend = frac(kt * 0.23)\n"
            "gkpitch = -0.3 + frac(kt * 0.05) * 1.6\ngkspeed = frac(kt * 0.19)\n"
            "gkrecord = (frac(kt / 9) > 0.6 ? 1 : 0)\ngksource = (frac(kt / 11) > 0.5 ? 1 : 0)\n"
            "gkreset = (frac(kt * 1.7) < 0.02 ? 1 : 0)\ngkfreeze = (frac(kt / 7) > 0.7 ? 1 : 0)\n"
            "gkfilestate = (frac(kt / 6) < 0.01 || (kt > 40 && kt < 41.3) ? 1 : 0)\n"
            "gkloopstart_alt = frac(kt * 0.05)\ngkloopsize_alt = frac(kt * 0.06)\ngkdensity_alt = frac(kt * 0.04)\n"
            "gkwindow_alt = frac(kt * 0.08)\ngkoverlap_alt = frac(kt * 0.03)\ngkblend_alt = frac(kt * 0.02)\n"
            "gkpitch_alt = frac(kt * 0.07)\n")
    r = run("sweep", 62, base() + auto, wav="in_clicks.wav")
    x = r["x"][SR:]
    raw = r["raw"]
    nan = int(np.isnan(x).sum() + np.isnan(raw).sum())
    _, hi, _ = gate_stats(r["gate"])
    still = [float(np.ptp(seg(raw[:, k], t, t + 2))) for k in range(4) for t in range(4, 60, 2)]
    check("60 s of extremes: bounded (out peak %.3f, positions %.2f), no NaN, gate never stuck, never locked (smallest 2 s "
          "excursion %.3f)" % (np.nanmax(np.abs(x)), np.nanmax(np.abs(raw[:, :4])), min(still)),
          nan == 0 and np.nanmax(np.abs(raw[:, :4])) <= 1.2001 and (max(hi) if hi else 0) < 0.012 and min(still) > 1e-3, "")
    rw = run("worst", 62, base(gkspeed=0.97, gkwindow=0.8, gkblend=1, gkrecord=1, gksource=1) + rset(5)
             + "gkreset = (frac(kt * 4) < 0.02 ? 1 : 0)\n", wav="in_clicks.wav")
    rd = run("cpudef", 62, base())
    pk = float(np.abs(rw["x"][SR:]).max())
    check("the worst case: level held (peak %.3f, rms %.1f dB)" % (pk, db(rms(rw["x"][:, 0], 2, 62))), pk < 0.98, "")
    ld = db(rms(rd["x"][:, 0], 2, 62))
    check("the defaults: a healthy level (rms %.1f dB)" % ld, -24 < ld < -8, "")


def sc_cpu():
    """CPU against the factory looper, measured fairly: three alternating rounds of 30 s each, the fastest of each."""
    print("cpu (three alternating rounds)")
    lp = "gkspeed = 0.625\ngkdensity = 0.5\ngkloopsize = 0.6\ngkblend = 0.85\n"
    jobs = (("default", base()), ("coupled", base(gkspeed=0.7)),
            ("worst", base(gkspeed=0.97, gkwindow=0.8, gkblend=1, gkrecord=1, gksource=1) + rset(5)
             + "gkreset = (frac(kt * 4) < 0.02 ? 1 : 0)\n"))
    # each render is divided by a looper render made right next to it (the PC's load drifts); the median of 5 rounds
    rats = {k: [] for k, _ in jobs}
    looper = lambda: S.render(S.make_csd(S.LOOPER, "looper", 20, lp, sets="start_alt=0", wav="dummy.wav"),
                              os.path.join(OUT, "in_silence.wav"), "looper")[1]
    for _ in range(5):
        for name, auto in jobs:
            a = looper()
            c = run("cpu_" + name, 20, auto, wav="in_clicks.wav")["cpu"]
            b = looper()
            rats[name].append(2 * c / (a + b))
    rat = {k: float(np.median(v)) for k, v in rats.items()}
    print("  ratios per round: " + "; ".join("%s %s" % (k, " ".join("%.2f" % x for x in v)) for k, v in rats.items()))
    check("CPU within 2x the factory looper (median of 5: %s)" % ", ".join("%s %.2fx" % kv for kv in rat.items()),
          max(rat.values()) < 2, "")
    return rat


def sc_listen():
    print("listen (a listening set; not a test)")
    dst = os.path.join(ROOT, "firmware", "dist", "ricochet_sim", "listen") if os.name == "nt" else \
        "/mnt/c/Users/andyu/Documents/NebulaePD/firmware/dist/ricochet_sim/listen"
    os.makedirs(dst, exist_ok=True)
    jobs = [
        ("01_independent", 10, base(gkspeed=0, gkloopstart=knob(-1), gkdensity=knob(-0.3), gkloopsize=knob(0.45),
                                    gkoverlap=knob(0.75), gkblend=0) + rset(0), ALTS),
        ("02_coupling_sweep", 24, base(gkblend=0.1) + rset(0) + "gkspeed = 0.75 * (kt - 1) / 23\n", ALTS),
        ("03_organic_default", 20, base(), ALTS),
        ("04_organic_coupled", 20, base(gkspeed=0.7), ALTS),
        ("05_grain", 20, base(gkspeed=0.7) + rset(1), ALTS),
        ("06_swarm", 20, base(gkspeed=0.7) + rset(3), ALTS),
        ("07_rhythm_pulse", 24, base(gkspeed=0.7, gkblend=0.5) + rset(4), ALTS),
        ("08_extreme", 20, base(gkspeed=0.7) + rset(5), ALTS),
        ("09_asymmetry_sweep", 24, base(gkspeed=0.7) + "gkwindow = 0.5 + 0.5 * (kt - 1) / 23\n", ALTS),
        ("10_paradox_sweep", 24, base(gkblend=0.1) + "gkspeed = 0.65 + 0.35 * (kt - 1) / 23\n", ALTS),
        ("11_paradox_grain", 16, base(gkspeed=0.93) + rset(1), ALTS),
        ("12_kicks", 20, base(gkspeed=0.7) + pulses(*[3 + 1.5 * k for k in range(11)]), ALTS),
        ("13_freeze", 20, base(gkspeed=0.7) + steps("gkfreeze", (0, 0), (6, 1), (12, 0)), ALTS),
        ("14_intersexon", 20, base(gkspeed=0.7, gkrecord=1), ALTS),
        ("15_observation_sweep", 20, base(gkspeed=0.7) + "gkblend = (kt - 1) / 19\n", ALTS),
        ("16_logic", 16, base(gkspeed=0.7), alts(blend_alt=5.5 / 6)),
        ("17_ears_sine", 16, base(gkspeed=0.7, gksource=1), ALTS),
    ]
    import wave
    for name, secs, auto, al in jobs:
        r = run("l_" + name, secs, auto, alt=al, wav="in_sine.wav" if "ears" in name else "in_silence.wav")
        x = np.clip(r["x"], -1, 1)
        with wave.open(os.path.join(dst, name + ".wav"), "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes((x * 32767).astype("<i2").tobytes())
        s = stats(r, 3, secs)
        print("  %-22s peak %.2f rms %5.1f dB | %s | paradox %.2f centroid %.0f Hz, gates %d" % (
            name, float(np.abs(x).max()), db(rms(x[:, 0], 3, secs)), " ".join("%.0f/s %s" % (h[0], h[2][:4]) for h in s[0]),
            s[2], s[3], len(gate_stats(r["gate"], 3)[0])))


def peakf(x, want, span=0.06):
    n = 1 << 17
    sg = x[:n] * np.hanning(min(len(x), n))
    sp = np.abs(np.fft.rfft(sg, n))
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
    res = []
    jobs = (("m609", base(gkspeed=0.7, gkrecord=1) + pulses(3, 5), ALTS),
            ("m609p", base(gkspeed=0, gkpitch=0.8, gkblend=0) + rset(0), alts(blend_alt=2.5 / 6)))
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
    # EXTREMES routing, coupling 0, Pitch +1 V: H1 (left) at C4
    want = C3 * 2
    e = cents(peakf(y[int(2 * SR):int(7 * SR), 0], want, 0.05), want) if np.abs(y).max() > 0 else 99
    pk = float(np.abs(x[SR:]).max())
    act = rms(x[:, 0], 5, 8)
    check("6.09: compiles, plays (peak %.3f, rms at 5-8 s %.1f dB), H1 at C4 (%+.2f cents), no NaN"
          % (pk, db(act), e), ok1 and ok2 and pk > 0.01 and act > 1e-3 and abs(e) < 2 and not np.isnan(x).any()
          and not np.isnan(y).any(), "")


def main():
    make_inputs()
    want = sys.argv[1:] or ["smoke", "single", "symmetry", "bounds", "independent", "coupled", "mixed", "paradox",
                            "rate", "sense", "determ", "reset", "freeze", "ears", "intersexon", "pulse", "sets",
                            "routing", "sweep", "cpu"]
    for w in want:
        globals()["sc_" + w]()
    print("\n%d/%d passed" % (sum(RESULTS), len(RESULTS)))
    sys.exit(0 if all(RESULTS) else 1)


if __name__ == "__main__":
    main()
