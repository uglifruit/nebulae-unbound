#!/usr/bin/env python3
"""Offline tests of instr/observatory.instr (Feedback Observatory) through real Csound (WSL 6.18 + numpy), plus
6.09.1 (m609).

  wsl -u andy -- python3 /mnt/c/Users/andyu/Documents/NebulaePD/tools/observatory_sim.py [scenario ...]
  python tools/observatory_sim.py m609

The network:
  smoke     compiles, and a loop past unity starts by itself from the whisper
  tune      Energy just past unity, Tension at its minimum: it whistles at Colour, 1 V/oct (C3 .. C7, 10 cents)
  zones     Energy: a strike dies fast -> rings long -> sustains by itself -> grows richer, bounded
  tension   Tension bends the whistle down, then hops between comb modes (sudden changes, not glides)
  resonance noise through the loops: Resonance low = broad, high = a narrow band at Colour
  drive     Drive brings the self-oscillation in earlier and harder (more harmonics); shapes: asymmetric = even
  coupling  Speed: off = steady; clockwise, anticlockwise, part way = the loops chase, swell and trade, bounded
  spread    alt Size: loop B rings at its interval (fifth, octave, unison), alt Pitch detunes it (+50 cents)
  dc        a DC input never builds up in the loop or the output; the asymmetric shape's DC is blocked
The dynamics:
  duck      Dynamics anticlockwise: a loud input kills a self-oscillation; it returns when the input stops
  feed      Dynamics clockwise: a ringing (below unity) loop sustains while you play and dies when you stop
  colour    Response at noon: the input pushes the pitch up (clockwise) or down (anticlockwise)
  jolt      Response clockwise: each drum hit knocks the whistle to a new state (the pitch moves at the hit)
  pump      alt Window: the in-loop compressors make bursts (a level that rises and collapses, repeatedly)
  lock      Record: with Lock on, the input no longer ducks the loop
Excitation and the buttons:
  excite    Reset: a click gives a short plink at low Energy and a long ring near unity
  breath    Freeze: continuous noise at alt Density's level; Breath + Energy past unity = it plays alone
  clear     File tap: a screaming network is silent within 10 ms; a strike right after rings again
  damp      File held: the rings fall while it's held; let go (no clear) and they carry on
  insert    Source: with nothing patched loop B no longer rings (its return replaces its feedback) while Out L
            keeps loop A; a return at B's pitch goes round loop B and out of the send (Out R)
  mix       Blend: dry <-> wet
  pulse     the Pulse gate: high while it rings, low when it's quiet
  level     Energy swept 0 -> 1 with Breath, Drive, Pump, Coupling: no rise over 6 dB in 50 ms, peak <= 1
  rough     every knob jumping at hand speed for 30 s: bounded, no NaN, no holes in the output
  sweep     every control at its extremes for 60 s: bounded, no NaN; CPU against the factory granular looper
  m609      Csound 6.09.1: compiles and sounds (Windows Python)
  m611prep  stage 20 s of the sweep for the module's own 6.11 under qemu (Windows Python), then in WSL:
            sh firmware/dist/cs611_observatory.sh; m611check checks the render
Renders go to ~/observatory_sim in WSL (firmware/dist/observatory_sim/ from Windows: m609).
"""
import math
import os
import subprocess
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import stretch_sim as S   # noqa: E402
from radiate_sim import psd, pulses, steps, db, seg, rms, strongest   # noqa: E402

OUT = (os.path.join(ROOT, "firmware", "dist", "observatory_sim") if os.name == "nt"
       else os.path.expanduser("~/observatory_sim"))
S.OUT = OUT
INSTR = os.path.join(ROOT, "instr", "observatory.instr")
SR = 48000
# a plain start: Colour at the click (C5), Tension minimum, Resonance 0.75, Energy 0, Drive 0, Dynamics off,
# coupling off, wet only; the instrument starts at 1 s (score time), so kt here = the instrument's time + 1
BASE = ("gkspeed = 0.5\ngkpitch = 0.6\ngkloopstart = 0\ngkloopsize = 0.75\ngkdensity = 0\ngkwindow = 0\n"
        "gkoverlap = 0.5\ngkblend = 1\ngkfreeze = 0\ngkrecord = 0\ngksource = 0\ngkreset = 0\ngkfilestate = 0\n")
# alt: click strike, B a fifth up, breath -59 dB, no pump, response gain + colour, soft shape, no detune
ALTS = "start_alt=0 size_alt=0.225 density_alt=0.35 window_alt=0 overlap_alt=0.5 blend_alt=0 pitch_alt=0"
RESULTS = []
C5 = 523.2511


def check(name, ok, detail):
    RESULTS.append(ok)
    print("  %s %s: %s" % ("PASS" if ok else "FAIL", name, detail))


def energy(g):
    """The Density value for a loop gain g (inverse of the instrument's map)."""
    if g < 0.9:
        return 0.55 * g / 0.9
    if g < 0.999:
        return 0.55 + 0.17 * math.log((1 - g) / 0.1) / math.log(0.01)
    if g < 1.7:
        return 0.72 + 0.16 * (g - 0.999) / 0.701
    return 0.88 + 0.12 * (g - 1.7) / 1.3


def stereo(name, left, right):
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
    t = np.arange(n) / SR
    z = np.zeros(n)
    rng = np.random.default_rng(11)
    stereo("in_silence.wav", z, z)
    stereo("in_dc.wav", z + 0.3, z + 0.3)
    noise = 0.1 * rng.standard_normal(n)
    stereo("in_noise.wav", noise, 0.1 * rng.standard_normal(n))
    # a loud tone on the left from 4 to 6 s (score time), else silence
    tone = np.where((t >= 4) & (t < 6), 0.5 * np.sin(2 * np.pi * 220 * t), 0)
    stereo("in_burstL.wav", tone, z)
    stereo("in_burst.wav", tone, tone)
    # drum hits: a decaying noise + thump every 0.5 s from 3 s, on both sides
    drums = z.copy()
    for k in range(40):
        i0 = int((3 + 0.5 * k) * SR)
        m = np.arange(int(0.08 * SR))
        drums[i0:i0 + len(m)] += 0.7 * np.exp(-m / (0.012 * SR)) * (rng.standard_normal(len(m)) * 0.5 +
                                                                    np.sin(2 * np.pi * 90 * m / SR))
    stereo("in_drums.wav", drums, drums)
    stereo("in_toneR.wav", z, 0.3 * np.sin(2 * np.pi * C5 * 2 ** (7 / 12) * t))
    S.write_wav(os.path.join(OUT, "dummy.wav"), np.zeros(SR), SR)


def run(name, secs, auto, alts=ALTS, wav="in_silence.wav"):
    csd = S.make_csd(INSTR, name, secs, BASE + auto, sets=alts, wav="dummy.wav")
    return S.render(csd, os.path.join(OUT, wav), name)


def alts(**kw):
    d = dict(a.split("=") for a in ALTS.split())
    d.update({k: str(v) for k, v in kw.items()})
    return " ".join("%s=%s" % kv for kv in d.items())


def cents(f, f0):
    return 1200 * math.log2(f / f0)


def env50(x):
    n = int(0.05 * SR)
    m = len(x) // n
    return db(np.sqrt(np.mean(x[:m * n].reshape(m, n, -1) ** 2, axis=(1, 2))))


# ---------------------------------------------------------------- the network
def sc_smoke():
    print("smoke")
    (x, _) = run("smoke", 6, "gkdensity = %g\n" % energy(1.2))
    lv = db(rms(x, 4, 6, 0))
    f = strongest(x, 4, 6, 100, 4000, ch=0)
    check("Energy past unity: starts by itself from the whisper (> -30 dB by 3 s)", lv > -30,
          "%.1f dB, strongest %.1f Hz" % (lv, f))


def sc_tune():
    print("tune")
    got = []
    for p in (0.2, 0.4, 0.6, 0.8, 1.0):
        f0 = C5 * 2 ** ((p - 0.6) * 5)
        (x, _) = run("tune%g" % p, 6, "gkdensity = %g\ngkpitch = %g\n" % (energy(1.05), p))
        got.append((f0, strongest(x, 4, 6, f0 * 0.7, f0 * 1.4, ch=0), db(rms(x, 4, 6, 0))))
    check("Energy just past unity: whistles at Colour, C3 .. C7 (within 10 cents)",
          all(abs(cents(g, f0)) < 10 for f0, g, _ in got),
          ", ".join("%.1f (%.1f c, %.0f dB)" % (g, cents(g, f0), l) for f0, g, l in got))


def band(x, t0, t1, f0, ch=0, w=0.03):
    """Energy (dB) within f0 +- w (relative) in a stretch of one channel."""
    f, p = psd(x, t0, t1, ch, n=16384)
    m = (f > f0 * (1 - w)) & (f < f0 * (1 + w))
    return float(10 * np.log10(p[m].sum() + 1e-30))


def effbins(x, t0, t1, ch=0, lo=50, hi=12000):
    """The spectrum's effective number of bins (exp of its entropy): 1-5 = one tone, hundreds = broad."""
    f, p = psd(x, t0, t1, ch, n=8192)
    m = (f > lo) & (f < hi)
    q = p[m] / p[m].sum()
    return float(np.exp(-np.sum(q * np.log(q + 1e-30))))


def track(x, t0, t1, ch=0, hop=0.05, lo=60, hi=6000):
    out = []
    t = t0
    while t + 0.1 <= t1 + 1e-9:
        out.append(strongest(x, t, t + 0.1, lo, hi, ch=ch))
        t += hop
    return np.array(out)


def harm(x, t0, t1, ch=0):
    """(f0, H2 dB, H3 dB) relative to the fundamental."""
    f0 = strongest(x, t0, t1, 60, 4000, ch=ch)
    b1 = band(x, t0, t1, f0, ch)
    return f0, band(x, t0, t1, 2 * f0, ch) - b1, band(x, t0, t1, 3 * f0, ch) - b1


def sc_zones():
    print("zones")
    (x, _) = run("z_plink", 3, "gkdensity = %g\n" % energy(0.5) + pulses(2))
    (y, _) = run("z_ring", 3.2, "gkdensity = %g\n" % energy(0.995) + pulses(2))
    (z, _) = run("z_sustain", 7, "gkdensity = %g\n" % energy(1.3))
    (w, _) = run("z_wild", 7, "gkdensity = 1\ngkwindow = 0.3\n")
    a, b = db(rms(x, 2.0, 2.03, 0)), db(rms(x, 2.3, 2.4, 0))
    check("Energy low: a strike is a short plink (> 40 dB down after 0.3 s)", b < a - 40, "%.1f -> %.1f dB" % (a, b))
    a, b, c = db(rms(y, 2.0, 2.05, 0)), db(rms(y, 2.5, 2.6, 0)), db(rms(y, 3.0, 3.1, 0))
    check("Energy near unity: it rings on (within 25 dB after 0.5 s) and still dies away", b > a - 25 and c < b,
          "%.1f, %.1f, %.1f dB" % (a, b, c))
    lv = [db(rms(z, t, t + 1, 0)) for t in (4, 5, 6)]
    check("Energy past unity: sustains by itself, steady (> -20 dB, within 1 dB)",
          min(lv) > -20 and max(lv) - min(lv) < 1, ", ".join("%.1f" % v for v in lv))
    ez, ew = effbins(z, 4, 7), effbins(w, 4, 7)
    pk = float(np.max(np.abs(w)))
    check("Energy at the top: richer (more spectrum), bounded (peak <= 1)", ew > 1.5 * ez and pk <= 1,
          "effective bins %.1f -> %.1f, peak %.3f" % (ez, ew, pk))


def sc_tension():
    print("tension")
    (x, _) = run("tension", 13, "gkdensity = %g\ngkloopstart = (kt < 2 ? 0 : (kt - 2) / 10)\n" % energy(1.3))
    tr = track(x, 2, 12, hop=0.1)
    f5 = strongest(x, 5, 5.3, 300, 800, ch=0)
    hops = int(np.sum(np.abs(np.log(tr[1:] / tr[:-1])) > np.log(1.3)))
    check("Tension bends the whistle down first (at a third: > 10 cents below Colour)", cents(f5, C5) < -10,
          "%.1f Hz (%.0f c)" % (f5, cents(f5, C5)))
    check("then it hops between modes (jumps of over a fourth between 0.1 s frames, at least 5)", hops >= 5,
          "%d hops: %s" % (hops, " ".join("%.0f" % v for v in tr[::5])))


def sc_resonance():
    print("resonance")
    (x, _) = run("res_lo", 5, "gkdensity = %g\ngkloopsize = 0\n" % energy(0.95), wav="in_noise.wav")
    (y, _) = run("res_hi", 5, "gkdensity = %g\ngkloopsize = 1\n" % energy(0.95), wav="in_noise.wav")
    a, b = effbins(x, 3, 5), effbins(y, 3, 5)
    fy = strongest(y, 3, 5, 100, 5000, ch=0)
    check("noise through the loops: Resonance low = broad, high = a narrow band at Colour (5x fewer bins)",
          a > 5 * b and abs(cents(fy, C5)) < 30, "effective bins %.0f vs %.0f, peak %.1f Hz" % (a, b, fy))


def sc_drive():
    print("drive")
    out = {}
    for dr in (0, 0.25, 0.5, 1.0):
        (x, _) = run("drive%g" % dr, 6, "gkdensity = %g\ngkwindow = %g\n" % (energy(0.8), dr))
        out[dr] = (db(rms(x, 4, 6, 0)), harm(x, 4, 6))
    check("Energy below unity: Drive 0 stays quiet, Drive 0.5 (+12 dB) makes it sustain by itself",
          out[0][0] < -60 and out[0.5][0] > -20, "%.1f / %.1f dB" % (out[0][0], out[0.5][0]))
    check("more Drive = harder (3rd harmonic up by 3 dB from 0.25 to 1)", out[1.0][1][2] > out[0.25][1][2] + 3,
          "H3 %.1f -> %.1f dB" % (out[0.25][1][2], out[1.0][1][2]))
    (s, _) = run("shape_soft", 6, "gkdensity = %g\ngkwindow = 0.5\n" % energy(0.8))
    (a, _) = run("shape_asym", 6, "gkdensity = %g\ngkwindow = 0.5\n" % energy(0.8), alts=alts(blend_alt=1))
    hs, ha = harm(s, 4, 6), harm(a, 4, 6)
    check("DRIVE SHAPE asymmetric = even harmonics (H2 above -30 dB; soft below -50)", ha[1] > -30 and hs[1] < -50,
          "H2 soft %.1f, asymmetric %.1f dB" % (hs[1], ha[1]))


def sc_coupling():
    print("coupling")
    res = {}
    for sp in (0.5, 1.0, 0.0, 0.8):
        (x, _) = run("cp%g" % sp, 12, "gkdensity = %g\ngkspeed = %g\n" % (energy(1.3), sp))
        res[sp] = (env50(x[3 * SR:, :1]).std(), env50(x[3 * SR:, 1:]).std(), float(np.max(np.abs(x))),
                   track(x, 3, 12, hop=0.5))
    check("Coupling off: steady (level std < 0.5 dB both sides)", res[0.5][0] < 0.5 and res[0.5][1] < 0.5,
          "%.1f / %.1f dB" % res[0.5][:2])
    check("Coupling on (clockwise, anticlockwise, part way): the loops chase, swell and trade (std > 4 dB), bounded",
          all(res[s][0] > 4 and res[s][1] > 4 and res[s][2] <= 1 for s in (1.0, 0.0, 0.8)),
          "; ".join("%g: %.1f / %.1f dB, f %s" % (s, res[s][0], res[s][1], " ".join("%.0f" % v for v in res[s][3][::4]))
                    for s in (1.0, 0.0, 0.8)))


def sc_spread():
    print("spread")
    got = []
    for sa, pa, semis in ((0.225, 0, 7), (0.45, 0, 12), (0.225, 0.5, 7.5), (0.0, 0, 0)):
        (x, _) = run("spread%g_%g" % (sa, pa), 6, "gkdensity = %g\n" % energy(1.05), alts=alts(size_alt=sa, pitch_alt=pa))
        f0 = C5 * 2 ** (semis / 12)
        got.append((f0, strongest(x, 4, 6, f0 * 0.85, f0 * 1.15, ch=1)))
    check("loop B (right) at Spread's interval: fifth, octave, fifth + 50 cents Detune, unison (within 10 cents)",
          all(abs(cents(g, f0)) < 10 for f0, g in got),
          ", ".join("%.1f (%.1f c)" % (g, cents(g, f0)) for f0, g in got))


def sc_dc():
    print("dc")
    (x, _) = run("dc", 6, "gkdensity = %g\ngkwindow = 0.5\n" % energy(0.9), alts=alts(blend_alt=1), wav="in_dc.wav")
    m = [float(np.mean(seg(x, 3, 6, c))) for c in (0, 1)]
    check("a DC input (0.3) with the asymmetric shape: no DC out (|mean| < 0.005)", max(abs(v) for v in m) < 0.005,
          "means %.5f / %.5f" % tuple(m))


# ---------------------------------------------------------------- the dynamics
def sc_duck():
    print("duck")
    (x, _) = run("duck", 10, "gkdensity = %g\ngkoverlap = 0\n" % energy(1.3), wav="in_burstL.wav")
    a, b, c = band(x, 3, 4, C5), band(x, 5, 6, C5), band(x, 8.5, 9.5, C5)
    check("Dynamics anticlockwise: a loud input kills the whistle (> 20 dB), it comes back after (within 3 dB)",
          b < a - 20 and abs(c - a) < 3, "%.1f -> %.1f -> %.1f dB" % (a, b, c))


def sc_feed():
    print("feed")
    (x, _) = run("feed", 10, "gkdensity = %g\ngkoverlap = 1\n" % energy(0.9), wav="in_burstL.wav")
    a, b, c = band(x, 3, 4, C5), band(x, 5, 6, C5), band(x, 8, 9, C5)
    check("Dynamics clockwise: below unity it whistles while you play (+30 dB) and dies when you stop (-30 dB)",
          b > a + 30 and c < b - 30, "%.1f -> %.1f -> %.1f dB" % (a, b, c))


def sc_colour():
    print("colour")
    (x, _) = run("colour_up", 8, "gkdensity = %g\ngkoverlap = 1\n" % energy(2.0), wav="in_burstL.wav")
    (y, _) = run("colour_dn", 8, "gkdensity = %g\ngkoverlap = 0.3\n" % energy(2.0), wav="in_burstL.wav")
    fx0, fx = strongest(x, 3, 4, 200, 3000, ch=0), strongest(x, 5, 6, 300, 3000, ch=0)
    fy = strongest(y, 5, 6, 300, 3000, ch=0)
    check("Response at noon: playing pushes the colour up (clockwise) and down (anticlockwise)",
          abs(cents(fx0, C5)) < 15 and fx > 1.3 * C5 and fy < 0.92 * C5,
          "before %.0f, up %.0f, down %.0f Hz" % (fx0, fx, fy))


def sc_jolt():
    print("jolt")
    near = {}
    for r in (0, 1):
        (x, _) = run("jolt%g" % r, 8, "gkdensity = %g\ngkoverlap = 0.9\n" % energy(1.3), alts=alts(overlap_alt=r),
                     wav="in_drums.wav")
        tr = track(x, 3, 7, lo=150, hi=4000)
        near[r] = (float(np.mean(np.abs(np.log(tr / C5)) < np.log(1.03))), tr)
    check("Response clockwise: drum hits knock the whistle into other states (gain only: > 90 % at Colour; "
          "with jolts < 70 %)", near[0][0] > 0.9 and near[1][0] < 0.7,
          "%.0f %% vs %.0f %%; %s" % (100 * near[0][0], 100 * near[1][0], " ".join("%.0f" % v for v in near[1][1][::3])))


def bursts(e, lo=-40):
    up = (e[1:] > lo) & (e[:-1] <= lo)
    return int(np.sum(up))


def sc_pump():
    print("pump")
    (x, _) = run("pump", 12, "gkdensity = %g\n" % energy(1.3), alts=alts(window_alt=0.6))
    e = env50(x[3 * SR:])
    n = bursts(e)
    check("Pump: the loops burst by themselves (range > 40 dB, at least 5 bursts in 9 s)",
          e.max() - e.min() > 40 and n >= 5, "%.0f .. %.0f dB, %d bursts" % (e.min(), e.max(), n))
    (y, _) = run("pump_off", 7, "gkdensity = %g\n" % energy(2.0))
    (z, _) = run("pump_soft", 7, "gkdensity = %g\n" % energy(2.0), alts=alts(window_alt=0.25))
    a, b = env50(y[4 * SR:]), env50(z[4 * SR:])
    check("Pump low on a strong loop: breathing (sits > 3 dB lower, no bursts)", b.mean() < a.mean() - 3 and b.std() < 2,
          "%.1f -> %.1f dB (std %.1f)" % (a.mean(), b.mean(), b.std()))


def sc_lock():
    print("lock")
    (x, _) = run("lock", 10, "gkdensity = %g\ngkoverlap = 0\ngkrecord = 1\n" % energy(1.3), wav="in_burstL.wav")
    a, b = band(x, 3, 4, C5), band(x, 5, 6, C5)
    check("Lock: the same loud input no longer ducks the whistle (within 6 dB)", abs(b - a) < 6,
          "%.1f -> %.1f dB" % (a, b))


# ---------------------------------------------------------------- excitation and the buttons
def above(x, t0, t1, rel=-40, ch=0):
    """How long (s) the 5 ms rms stays within rel dB of its peak, from t0."""
    n = int(0.005 * SR)
    s = seg(x, t0, t1, ch)
    m = len(s) // n
    e = db(np.sqrt(np.mean(s[:m * n].reshape(m, n) ** 2, axis=1)))
    idx = np.where(e > e.max() + rel)[0]
    return (idx[-1] + 1) * 0.005 if len(idx) else 0


def sc_excite():
    print("excite")
    (x, _) = run("ex_click", 3, "gkloopsize = 0.2\n" + pulses(2))
    (y, _) = run("ex_burst", 3, "gkloopsize = 0.2\n" + pulses(2), alts=alts(start_alt=1))
    a, b = above(x, 2, 2.9), above(y, 2, 2.9)
    fx, fy = strongest(x, 2, 2.05, 100, 12000, ch=0), 0
    check("Reset: a click is short (< 25 ms); STRIKE up = a long burst (> 0.25 s)", a < 0.025 and b > 0.25,
          "%.3f s vs %.3f s" % (a, b))
    (z, _) = run("ex_ring", 4, "gkdensity = %g\n" % energy(0.995) + pulses(2))
    c = above(z, 2, 3.9)
    check("near unity a click rings on (> 1 s within 40 dB)", c > 1, "%.2f s" % c)


def sc_breath():
    print("breath")
    (x, _) = run("br_off", 5, "gkdensity = %g\n" % energy(0.3))
    (y, _) = run("br_on", 5, "gkdensity = %g\ngkfreeze = 1\n" % energy(0.3))
    (z, _) = run("br_loud", 5, "gkdensity = %g\ngkfreeze = 1\n" % energy(0.3), alts=alts(density_alt=1))
    (w, _) = run("br_play", 6, "gkdensity = %g\ngkfreeze = 1\n" % energy(1.2))
    a, b, c, d = db(rms(x, 3, 5)), db(rms(y, 3, 5)), db(rms(z, 3, 5)), db(rms(w, 4, 6))
    check("Breath off: nearly silent (< -80 dB); on: noise in the loops; alt Density up: about 39 dB louder",
          a < -80 and b > a + 15 and 30 < c - b < 48, "%.1f, %.1f, %.1f dB" % (a, b, c))
    check("Breath with Energy past unity: it plays alone (> -20 dB)", d > -20, "%.1f dB" % d)


def sc_clear():
    print("clear")
    (x, _) = run("clear", 7, "gkdensity = %g\ngkfilestate = (kt > 4 && kt < 4.1 ? 1 : 0)\n" % energy(2.0))
    a = db(rms(x, 3.5, 4))
    b = db(rms(x, 4.108, 4.118))
    c = db(rms(x, 6, 7))
    check("File tap: a screaming network is silent within 10 ms of the release (< -60 dB), then starts afresh",
          a > -20 and b < -60 and c > -20, "%.1f -> %.1f -> %.1f dB" % (a, b, c))


def sc_damp():
    print("damp")
    (x, _) = run("damp", 10, "gkdensity = %g\ngkfilestate = (kt > 4 && kt < 5.5 ? 1 : 0)\n" % energy(1.3))
    a, b, c = db(rms(x, 3, 4)), db(rms(x, 5, 5.4)), db(rms(x, 8.5, 9.5))
    check("File held: the whistle dies while held (> 20 dB down); let go and it returns (within 3 dB)",
          b < a - 20 and abs(c - a) < 3, "%.1f -> %.1f -> %.1f dB" % (a, b, c))


def sc_insert():
    print("insert")
    (x, _) = run("ins_off", 6, "gkdensity = %g\n" % energy(1.3))
    (y, _) = run("ins_on", 6, "gkdensity = %g\ngksource = 1\n" % energy(1.3))
    (z, _) = run("ins_ret", 6, "gkdensity = %g\ngksource = 1\n" % energy(1.3), wav="in_toneR.wav")
    b784 = C5 * 2 ** (7 / 12)
    a, b, c = band(x, 4, 6, b784, 1), band(y, 4, 6, b784, 1), band(z, 4, 6, b784, 1)
    l = band(y, 4, 6, C5, 0)
    check("Insert with nothing patched: loop B (Out R = its send) no longer rings by itself (> 40 dB down); "
          "Out L still has loop A", b < a - 40 and l > a - 20, "B %.1f -> %.1f dB, L at C5 %.1f dB" % (a, b, l))
    check("a return at B's pitch (In R) goes round loop B and out of the send (> 40 dB above nothing patched)",
          c > b + 40, "%.1f vs %.1f dB" % (c, b))


def sc_mix():
    print("mix")

    def corr(x, ch):
        s = seg(x, 3, 5, ch)
        i = S.read_wav(os.path.join(OUT, "in_noise.wav"))[3 * SR:5 * SR, ch]
        n = min(len(s), len(i))
        return float(np.corrcoef(s[:n], i[:n])[0, 1])
    (x, _) = run("mix_dry", 6, "gkblend = 0\n", wav="in_noise.wav")
    (y, _) = run("mix_wet", 6, "gkblend = 1\n", wav="in_noise.wav")
    check("Blend 0 = the input as it is (correlation > 0.95); 1 = only the loops (< 0.5)",
          corr(x, 0) > 0.95 and abs(corr(y, 0)) < 0.5, "%.2f / %.2f" % (corr(x, 0), corr(y, 0)))


def pulse_log(name):
    return ('kmt metro 100\nif kmt == 1 then\nfprintks "%s.txt", "%%f %%d\\n", kt, gkeol\nendif\n' % name)


def read_pulse(name):
    rows = [ln.split() for ln in open(os.path.join(OUT, name + ".txt")) if ln.strip()]
    return np.array([[float(a), float(b)] for a, b in rows])


def sc_pulse():
    print("pulse")
    for nm in ("pulse_on", "pulse_off"):
        p = os.path.join(OUT, nm + ".txt")
        if os.path.exists(p):
            os.remove(p)
    run("pulse_on", 6, "gkdensity = %g\n" % energy(1.3) + pulse_log("pulse_on"))
    run("pulse_off", 6, "gkdensity = %g\n" % energy(0.3) + pulse_log("pulse_off"))
    a, b = read_pulse("pulse_on"), read_pulse("pulse_off")
    on = a[(a[:, 0] > 4) & (a[:, 0] < 6), 1].mean()
    off = b[(b[:, 0] > 2) & (b[:, 0] < 6), 1].mean()
    check("Pulse: high while it rings (100 %), low when it's quiet (0 %)", on == 1 and off == 0,
          "%.0f %% / %.0f %%" % (100 * on, 100 * off))


def sc_level():
    print("level")
    au = "gkdensity = (kt - 1) / 30\ngkfreeze = 1\ngkwindow = 0.3\n"
    (x, _) = run("level", 31, au, alts=alts(density_alt=0.5))
    e = env50(x[int(3 * SR):])
    jumps = np.diff(e)
    pk = float(np.max(np.abs(x[SR:])))
    check("Energy swept to the top (Breath, Drive): no rise over 6 dB in 50 ms, peak <= 1",
          float(np.max(jumps)) < 6 and pk <= 1, "largest rise %.1f dB, peak %.3f" % (float(np.max(jumps)), pk))


def sc_rough():
    print("rough")
    names = ["gkloopstart", "gkloopsize", "gkdensity", "gkwindow", "gkoverlap", "gkblend", "gkspeed", "gkpitch"]
    rng = np.random.default_rng(5)
    au = ""
    for i, nm in enumerate(names):
        pairs = [(0, 0.5)] + [(1 + 0.15 * k + 0.02 * i, float(rng.uniform(0, 1))) for k in range(200)]
        au += steps(nm, *pairs)
    au += "gkrecord = (frac(kt * 0.21) > 0.5 ? 1 : 0)\ngksource = (frac(kt * 0.13) > 0.4 ? 1 : 0)\n"
    au += "gkfreeze = (frac(kt * 0.17) > 0.5 ? 1 : 0)\n" + pulses(*[2 + 0.7 * k for k in range(40)])
    (x, _) = run("rough", 31, au, wav="in_drums.wav")
    s = x[2 * SR:]
    nan = int(np.isnan(s).sum())
    check("knobs jumping at hand speed for 30 s (drums in): bounded, no NaN",
          nan == 0 and float(np.nanmax(np.abs(s))) <= 1, "peak %.3f, NaN %d" % (float(np.nanmax(np.abs(s))), nan))


SWEEP = ("gkloopstart = frac(kt * 0.13)\ngkloopsize = frac(kt * 0.071)\ngkdensity = frac(kt * 0.05)\n"
            "gkwindow = frac(kt * 0.11)\ngkoverlap = frac(kt * 0.07)\ngkblend = frac(kt * 0.04)\n"
            "gkpitch = -0.3 + frac(kt * 0.03) * 1.6\ngkspeed = frac(kt * 0.09)\n"
            "gkrecord = (frac(kt * 0.07) > 0.5 ? 1 : 0)\ngksource = (frac(kt * 0.045) > 0.6 ? 1 : 0)\n"
            "gkfreeze = (frac(kt / 11) > 0.5 ? 1 : 0)\ngkreset = (frac(kt * 1.3) < 0.02 ? 1 : 0)\n"
            "gkfilestate = (frac(kt * 0.1) < 0.02 ? 1 : 0)\n"
            "gkloopstart_alt = frac(kt * 0.08)\ngkloopsize_alt = frac(kt * 0.06)\ngkdensity_alt = frac(kt * 0.1)\n"
            "gkwindow_alt = frac(kt * 0.12)\ngkoverlap_alt = frac(kt * 0.02)\ngkblend_alt = frac(kt * 0.033)\n"
            "gkpitch_alt = frac(kt * 0.05)\n")


def sc_sweep():
    print("sweep (stability, CPU)")
    (x, cpu) = run("sweep", 62, SWEEP, wav="in_drums.wav")
    s = x[SR:]
    nan = int(np.isnan(s).sum())
    check("bounded, no NaN, ran to the end (60 s of extremes)",
          nan == 0 and float(np.nanmax(np.abs(s))) <= 1.0 and len(x) > 61 * SR,
          "peak %.3f, NaN %d, %.1f s" % (float(np.nanmax(np.abs(s))), nan, len(x) / SR))
    lp = "gkspeed = 0.625\ngkdensity = 0.5\ngkloopsize = 0.6\ngkblend = 0.85\n"
    _, cpul = S.render(S.make_csd(S.LOOPER, "looper", 62, lp, sets="start_alt=0", wav="dummy.wav"),
                       os.path.join(OUT, "in_noise.wav"), "looper")
    print("  CPU for 62 s: observatory %.1f s, factory looper %.1f s (%.2fx)" % (cpu, cpul, cpu / cpul))
    check("CPU within 2x the factory looper", cpu < 2 * cpul, "%.2fx" % (cpu / cpul))


def sc_m609():
    print("m609 (Csound 6.09.1)")
    au = BASE + "gkdensity = %g\ngkspeed = 0.9\ngkoverlap = 0.8\n" % energy(1.3)
    csd = S.make_csd(INSTR, "m609", 4, au + pulses(1.5), sets=alts(window_alt=0.3), wav="dummy.wav")
    out = os.path.join(OUT, "m609.wav")
    env = dict(os.environ, CS609_MEM="512", CS609_FILES=os.path.join(OUT, "dummy.wav"))
    r = subprocess.run(["node", os.path.join(ROOT, "tools", "run_csound609.js"), csd, "4", out], env=env,
                       capture_output=True, text=True, errors="replace")
    info = [ln for ln in r.stdout.splitlines() if ln.startswith("###")]
    print("  " + " / ".join(info))
    x = S.read_wav(out)
    ok = any("compileOrc returned 0" in ln for ln in info)
    check("6.09: compiles, sounds (rms > 0.02), no NaN", ok and rms(x, 2, 3.9) > 0.02 and not np.isnan(x).any(),
          "rms %.3f" % rms(x, 2, 3.9))


def sc_m611prep():
    """Stage 20 s of the sweep for the module's own Csound 6.11 under qemu (Windows Python; then run
    firmware/dist/cs611_observatory.sh in WSL: about 20x slower than real time)."""
    import shutil
    print("m611prep")
    d = os.path.join(ROOT, "firmware", "dist", "observatory611")
    os.makedirs(d, exist_ok=True)
    csd = S.make_csd(INSTR, "sweep611", 20, BASE + SWEEP, sets=ALTS, wav="dummy.wav")
    shutil.copy(csd, os.path.join(d, "sweep611.csd"))
    shutil.copy(os.path.join(OUT, "in_drums.wav"), os.path.join(d, "in.wav"))
    shutil.copy(os.path.join(OUT, "dummy.wav"), os.path.join(d, "dummy.wav"))
    sh = os.path.join(ROOT, "firmware", "dist", "cs611_observatory.sh")
    with open(sh, "w", newline="\n") as f:
        f.write("#!/bin/sh\n# observatory on the module's own Csound 6.11 under qemu: 20 s of every control at its "
                "extremes\nR=$HOME/cs611root\ncd /mnt/c/Users/andyu/Documents/NebulaePD/firmware/dist/observatory611\n"
                "timeout 9000 qemu-arm-static -L $R -E OPCODE6DIR64=$HOME/emptyplug $R/usr/bin/csound -d -W -f "
                "-i in.wav -o sweep611.wav sweep611.csd > sweep611.out 2>&1\necho \"exit $?\"\ntail -5 sweep611.out\n")
    print("  staged %s and %s" % (d, sh))


def sc_m611check():
    """Check the 6.11 render (Windows or WSL Python)."""
    print("m611check")
    d = os.path.join(ROOT, "firmware", "dist", "observatory611")
    x = S.read_wav(os.path.join(d, "sweep611.wav"))
    s = x[SR:]
    log = open(os.path.join(d, "sweep611.out"), errors="replace").read()
    nan = int(np.isnan(s).sum())
    check("6.11 (the module's own build, qemu): 20 s of extremes ran to the end, bounded, no NaN, 0 errors",
          len(x) >= 19.9 * SR and nan == 0 and float(np.nanmax(np.abs(s))) <= 1 and "0 errors in performance" in log,
          "%.1f s, peak %.3f, NaN %d" % (len(x) / SR, float(np.nanmax(np.abs(s))), nan))


ALL = ["smoke", "tune", "zones", "tension", "resonance", "drive", "coupling", "spread", "dc", "duck", "feed", "colour",
       "jolt", "pump", "lock", "excite", "breath", "clear", "damp", "insert", "mix", "pulse", "level", "rough",
       "sweep"]


def main():
    make_inputs()
    want = sys.argv[1:] or ALL
    for w in want:
        globals()["sc_" + w]()
    print("\n%d/%d passed" % (sum(RESULTS), len(RESULTS)))
    sys.exit(0 if all(RESULTS) else 1)


if __name__ == "__main__":
    main()
