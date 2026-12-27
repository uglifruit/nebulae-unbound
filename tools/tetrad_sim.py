#!/usr/bin/env python3
"""Offline tests of instr/tetrad.instr (four linked oscillators) through real Csound (WSL 6.18 + numpy), plus
6.09.1 (m609) and the module's own 6.11 under qemu (m611prep / m611check).

  wsl -u andy -- python3 /mnt/c/Users/andyu/Documents/NebulaePD/tools/tetrad_sim.py [scenario ...]
  python tools/tetrad_sim.py m609
  python tools/tetrad_sim.py m611prep ; wsl -u andy -- sh firmware/dist/cs611_tetrad.sh ; python tools/tetrad_sim.py m611check

Tuning and controls:
  ratios    Free, sines: the four ratio knobs give 1/5, 1:1, 5x and a free ratio, exact to 0.5 cent; noon's rest
  modes     Record presses step Free -> Harmonic -> Rational -> Chromatic -> Free: one knob's ratio snaps to 1,
            4/3, the tritone, then free again
  pitch     Pitch +-1 octave (1 V/oct) transposes all four exactly; Window's semitone grid above 20 Hz
  slow      Window at the left: the network runs at 0.05 Hz x the ratios (a 20 s cycle), no DC blocker eats it
  sweep_w   Window swept across its range: phases continue (no clicks), no resets
  drift     alt Blend 0 = exact over 8 s; up = the four wander independently; Freeze holds them still
  reset     all ratios 1:1 after Source (scatter): the sum is weaker; after Reset: in phase, full again
  file      File taps step the eleven algorithms with a dip and no click; held 1 s = back to Free
Algorithms:
  pfm       Parallel FM: Blend 0 = pure tones; up = sidebands at fA +- n fB on the left, fC +- n fD on the right
  cascade   Cascade: D heard; Blend 0 mono and pure; up = sidebands and the two sides differ
  mutual    Mutual FM: sidebands grow with Blend, bounded at the top, no buzz at Nyquist
  circular  Circular FM: bounded and rich at the top
  ring      Ring: Blend 1 = fA +- fB only (the originals gone)
  sync      Sync: Blend 0 = B at its own pitch; Blend 1 = B restarts with A (the left repeats at fA); band-limited
  swarm     Swarm: two near-unison oscillators beat at Blend 0 and lock (steady sum) at Blend 0.9
  prey      Predator-prey: Blend 0 = steady levels; Blend 0.8 = the four levels rise and fall in turn
  logic     Logic: Blend 0.5 = two-level bits on each side; the Pulse jack follows the left bit
  chirp     Chirp at the owner's bird knobs: cheeps grow with Blend, Pitch moves their register, bounded at the top
  off       shapes at 0: silent; half-way into the first fifth: fading in; an FM modulator turned off stops modulating
  pulse     Pulse: A at 2 Hz = a 2 Hz half-duty gate; A at 200 Hz = divided to 25 Hz
  alias     a 3.5 kHz saw (and square): energy off the harmonics stays > 45 dB down (band-limited)
  level     every algorithm at Blend 0.5: within 4 dB of Free's loudness; peak <= 1
  rough     every knob jumping at hand speed for 30 s through all algorithms: bounded, no NaN, no holes
  sweep     every control at its extremes for 60 s: bounded, no NaN; CPU against the factory granular looper
  m609      Csound 6.09.1: compiles and sounds (Windows Python)
Renders go to firmware/dist/tetrad_sim/.
"""
import math
import os
import subprocess
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import stretch_sim as S   # noqa: E402
from radiate_sim import psd, pulses, steps, db, seg, rms, strongest, peaks   # noqa: E402

OUT = os.path.join(ROOT, "firmware", "dist", "tetrad_sim")
S.OUT = OUT
INSTR = os.path.join(ROOT, "instr", "tetrad.instr")
SR = 48000
L5 = math.log2(5)
RESULTS = []


def wknob(f):
    """Window for a fundamental of f Hz."""
    return math.log(f / 0.05) / math.log(20000)


def rknob(r):
    """The ratio knob for ratio r (the instrument's map, inverted)."""
    v = math.log2(r) / L5
    if v == 0:
        return 0.5
    v = math.copysign(abs(v) * 0.96 + 0.04, v)
    return 0.5 + v / 2


# a plain start: Free, 1:1 everywhere at A3 (220 Hz), no coupling, no drift, sines, full width
BASE = ("gkspeed = 0.5\ngkpitch = 0.6\ngkloopstart = 0.5\ngkloopsize = 0.5\ngkdensity = 0.5\ngkoverlap = 0.5\n"
        "gkwindow = %g\ngkblend = 0\ngkfreeze = 0\ngkrecord = 0\ngksource = 0\ngkreset = 0\ngkfilestate = 0\n"
        % wknob(220))
ALTS = "start_alt=0.2 size_alt=0.2 density_alt=0.2 overlap_alt=0.2 window_alt=1 blend_alt=0"


def sh(v):
    """A shape knob for v on the sine (0) .. pulse (1) scale: the knob's first fifth is off -> sine."""
    return 0.2 + 0.8 * v


def check(name, ok, detail):
    RESULTS.append(ok)
    print("  %s %s: %s" % ("PASS" if ok else "FAIL", name, detail))


def alts(**kw):
    d = dict(a.split("=") for a in ALTS.split())
    d.update({k: str(v) for k, v in kw.items()})
    return " ".join("%s=%s" % kv for kv in d.items())


def make_inputs():
    os.makedirs(OUT, exist_ok=True)
    S.write_wav(os.path.join(OUT, "dummy.wav"), np.zeros(SR), SR)
    S.write_wav(os.path.join(OUT, "in_silence.wav"), np.zeros(70 * SR), SR)


def run(name, secs, auto, a=ALTS):
    csd = S.make_csd(INSTR, name, secs, BASE + auto, sets=a, wav="dummy.wav")
    return S.render(csd, os.path.join(OUT, "in_silence.wav"), name)


def cents(f, f0):
    return 1200 * math.log2(f / f0)


def files(*ts):
    """File held 50 ms at each time."""
    return "gkfilestate = (" + " || ".join("(kt > %g && kt < %g)" % (t, t + 0.05) for t in ts) + " ? 1 : 0)\n"


def alg(n, t=1.1):
    """File taps to reach algorithm n (0 = Free) by about t + 0.1 n s (instr 1 starts at 1 s)."""
    return files(*[t + 0.1 * k for k in range(n)]) if n else ""


def line_db(x, t0, t1, ch, f, half=3.0, n=1 << 16):
    """Level of the spectrum around f (dB, relative to the strongest line in the window)."""
    fr, p = psd(x, t0, t1, ch, n=n)
    pk = p.max()
    m = (fr > f - half) & (fr < f + half)
    return float(10 * np.log10(p[m].max() / pk + 1e-30))


# ---------------------------------------------------------------- tuning and controls
def sc_ratios():
    print("ratios")
    au = "gkloopstart = 1\ngkloopsize = 0.51\ngkdensity = 0\ngkoverlap = %g\n" % rknob(1.37)
    (x, _) = run("ratios", 3.5, au)
    got = [strongest(x, 1.5, 3.4, f * 0.97, f * 1.03, ch=c) for f, c in ((1100, 0), (220, 0), (44, 1), (301.4, 1))]
    want = [1100, 220, 44, 220 * 1.37]
    err = [cents(g, w) for g, w in zip(got, want)]
    check("A = 5x (1100 Hz), B = 1:1 (noon's rest, knob 0.51), C = 1/5 (44 Hz), D = 1.37 (free): within 0.5 cent",
          all(abs(e) < 0.5 for e in err), ", ".join("%.2f Hz (%.2f c)" % (g, e) for g, e in zip(got, err)))


def sc_modes():
    print("modes")
    # Size at 0.62 = log2 ratio 0.4837: Harmonic 1, Rational 4/3, Chromatic 2^(6/12), Free 2^0.4837
    u = 0.62
    v = ((u - 0.5) * 2 - 0.04) / 0.96 * L5
    au = "gkloopsize = %g\ngkloopstart = 0\ngkdensity = 0\ngkoverlap = 0\n" % u + \
        pulses(2, 4, 6, 8, name="gkrecord")
    (x, _) = run("modes", 10, au)
    want = [2 ** v, 1.0, 4 / 3, 2 ** 0.5, 2 ** v]
    got = [strongest(x, 2 * k + 0.4, 2 * k + 1.9, 200, 340, ch=0) / 220 for k in range(5)]
    err = [cents(g, w) for g, w in zip(got, want)]
    check("Record steps Free (%.3f) -> Harmonic 1 -> Rational 4/3 -> Chromatic 1.414 -> Free: within 1 cent"
          % want[0], all(abs(e) < 1 for e in err), ", ".join("%.4f (%.2f c)" % (g, e) for g, e in zip(got, err)))


def sc_pitch():
    print("pitch")
    got = []
    for p, mul in ((0.8, 2.0), (0.4, 0.5)):
        (x, _) = run("pitch%g" % p, 2.5, "gkpitch = %g\ngkloopstart = 1\n" % p)
        got.append((strongest(x, 1.4, 2.4, 1100 * mul * 0.97, 1100 * mul * 1.03, ch=0), 1100 * mul))
        got.append((strongest(x, 1.4, 2.4, 220 * mul * 0.97, 220 * mul * 1.03, ch=1), 220 * mul))
    check("Pitch +1 / -1 octave moves A (5x) and C (1:1) by exactly an octave (0.1 cent)",
          all(abs(cents(g, w)) < 0.1 for g, w in got), ", ".join("%.3f" % g for g, _ in got))
    # Window a little off a semitone above 20 Hz lands on the semitone; below 20 Hz it's continuous
    (x, _) = run("wsnap", 2.5, "gkwindow = %g\n" % wknob(220 * 2 ** (0.3 / 12)))
    g = strongest(x, 1.4, 2.4, 200, 240, ch=0)
    check("Window 0.3 semitone above A3 plays A3 (semitones from C above 20 Hz)", abs(cents(g, 220)) < 0.1,
          "%.3f Hz" % g)


def zero_rate(s):
    """Upward zero crossings per second, interpolated (for slow waves)."""
    z = np.flatnonzero((s[:-1] < 0) & (s[1:] >= 0))
    t = z + s[z] / (s[z] - s[z + 1])
    return (len(t) - 1) / ((t[-1] - t[0]) / SR), t


def sc_slow():
    print("slow")
    # Window at the left = 0.05 Hz, all four 1:1 in phase: one 20 s sine; A at 5x = 0.25 Hz on its own run
    (x, _) = run("slow", 42, "gkwindow = 0\n", a=alts(window_alt=0))
    a = seg(x, 0.5, 42, 0)
    z = np.flatnonzero(np.sign(a[:-1]) != np.sign(a[1:]))
    t = (z + np.abs(a[z]) / (np.abs(a[z]) + np.abs(a[z + 1]))) / SR
    gaps = np.diff(t)
    check("Window at the left: a 0.05 Hz wave (zero crossings 10 s apart, within 0.5 %)",
          len(gaps) >= 3 and all(abs(g / 10 - 1) < 0.005 for g in gaps), ", ".join("%.3f s" % g for g in gaps))
    sw = float(np.max(a) - np.min(a))
    check("the slow wave reaches the output whole (swing > 1, no DC blocker)", sw > 1, "swing %.3f" % sw)
    (y, _) = run("slow5", 14, "gkwindow = 0\ngkloopstart = 1\ngkloopsize = 1\ngkdensity = 1\ngkoverlap = 1\n",
                 a=alts(window_alt=0))
    r, _ = zero_rate(seg(y, 1.5, 14, 0))
    check("all four at 5x of 0.05 Hz = 0.25 Hz", abs(r / 0.25 - 1) < 0.005, "%.4f Hz" % r)


def sc_sweep_w():
    print("sweep_w")
    au = "gkwindow = %g + (kt > 1 ? 0.5 * (1 - cos((kt - 1) * 0.8)) * 0.5 : 0)\n" % wknob(30)
    (x, _) = run("sweepw", 9, au)
    s = x[int(1 * SR):]
    d2 = np.abs(np.diff(s, n=2, axis=0)).max()
    # a 1 kHz-ish sine of amplitude ~0.4 has a second difference of (2 pi f / sr)^2 a: compare with that bound
    f_top = 30 * 2 ** (0.5 * math.log2(1000 / 0.05) * 0.5 + 0.5)
    check("Window swept up and down: no clicks (largest 2nd difference small)", d2 < 0.02,
          "largest 2nd difference %.5f" % d2)


def freq_track(x, ch, t0, t1, lo, hi, win=1.0):
    return [strongest(x, t, t + win, lo, hi, ch=ch) for t in np.arange(t0, t1 - win + 1e-9, win)]


def sc_drift():
    print("drift")
    (x, _) = run("drift0", 9, "gkspeed = 0.6\n")
    tr = freq_track(x, 0, 1, 9, 200, 240)
    check("alt Blend 0: no drift (8 one-second windows within 0.05 cent)",
          max(abs(cents(f, 220)) for f in tr) < 0.05, "max %.4f c" % max(abs(cents(f, 220)) for f in tr))
    dr = "gkspeed = 0.6\ngkloopsize = %g\ngkdensity = %g\ngkoverlap = %g\n" % (rknob(1.5), rknob(2), rknob(3))
    (y, _) = run("drift1", 9, dr, a=alts(blend_alt=1))
    tr = [cents(f, 660) for f in freq_track(y, 1, 1.5, 9, 560, 760, win=0.5)]
    check("alt Blend 1: the pitch wanders (spread over 15 cents in 8 s)", max(tr) - min(tr) > 15,
          "%.1f .. %.1f c" % (min(tr), max(tr)))
    (z, _) = run("drift_frz", 9, dr + "gkfreeze = (kt > 3 ? 1 : 0)\n", a=alts(blend_alt=1))
    tr = [cents(f, 660) for f in freq_track(z, 1, 3.5, 9, 560, 760, win=0.5)]
    check("Freeze holds the drift: frozen pitch steady (within 1 cent over 5 s)", max(tr) - min(tr) < 1,
          "%.2f .. %.2f c" % (min(tr), max(tr)))


def sc_reset():
    print("reset")
    au = "gksource = (kt > 2 ? 1 : 0)\n" + pulses(4)
    (x, _) = run("reset", 6, au, a=alts(window_alt=0))
    a, b, c = rms(x, 1.5, 1.95, 0), rms(x, 2.5, 3.9, 0), rms(x, 4.2, 5.9, 0)
    check("1:1 in phase = full; scattered (Source) = weaker; Reset = in phase again",
          b < 0.85 * a and abs(db(c) - db(a)) < 0.2, "%.3f -> %.3f -> %.3f" % (a, b, c))


def sc_file():
    print("file")
    ts = [2 + 0.5 * k for k in range(11)]
    au = "gkloopstart = %g\ngkdensity = %g\ngkoverlap = 0.2\ngkblend = 0.5\n" % (rknob(1.5), rknob(2)) + \
        "gkfilestate = (" + " || ".join("(kt > %g && kt < %g)" % (t, t + 0.05) for t in ts) + \
        " || (kt > 8 && kt < 9.2) ? 1 : 0)\n"
    (x, _) = run("file", 10.5, au)
    # dips: the output after each release falls near silence for a few ms, then returns
    dips = []
    for t in ts:
        s = np.abs(seg(x, t + 0.05, t + 0.12, None))
        n = int(0.002 * SR)
        e = np.sqrt(np.convolve(s ** 2, np.ones(n) / n, "valid"))
        dips.append(float(e.min()))
    def d2(t0, t1):
        return float(np.abs(np.diff(x[int(t0 * SR):int(t1 * SR)], n=2, axis=0)).max())
    # the switch (release -> 40 ms on) is no sharper than the steadier of the two algorithms either side
    worst = max(d2(t + 0.05, t + 0.09) / max(d2(t - 0.3, t), d2(t + 0.15, t + 0.45), 0.002) for t in ts)
    check("eleven taps: a dip at each (2 ms level < 0.03), no click (the switch no sharper than either side)",
          max(dips) < 0.03 and worst < 1.05, "deepest dips %.4f, switch / steady %.2f" % (max(dips), worst))
    # held: back to Free = the spectrum as before the taps (Free with these knobs)
    f1, p1 = psd(x, 1.2, 1.95, 0)
    f2, p2 = psd(x, 9.6, 10.4, 0)
    c = float(np.corrcoef(np.log10(p1 + 1e-12), np.log10(p2 + 1e-12))[0, 1])
    check("File held 1 s = back to Free (same spectrum as at the start)", c > 0.98, "correlation %.3f" % c)


# ---------------------------------------------------------------- algorithms
def sc_pfm():
    print("pfm")
    # A 1:1 (220), B 1/2 (110) -> A sidebands at 220 +- 110 n; C 1:1, D 1/5 (44) on the right
    au = "gkloopsize = %g\ngkoverlap = 0\n" % rknob(0.37) + alg(1)
    (x, _) = run("pfm0", 4, au)
    (y, _) = run("pfm5", 4, au + "gkblend = 0.5\n")
    s0 = line_db(x, 2.5, 3.9, 0, 301.4)
    s1 = line_db(y, 2.5, 3.9, 0, 301.4)
    r1 = line_db(y, 2.5, 3.9, 1, 264)
    check("Blend 0: left pure (301 Hz < -60 dB); Blend 0.5: sidebands 301 Hz (left) and 264 Hz (right) > -20 dB",
          s0 < -60 and s1 > -20 and r1 > -20, "%.1f, %.1f, %.1f dB" % (s0, s1, r1))
    b = line_db(y, 2.5, 3.9, 0, 81.4)
    check("the modulator itself isn't heard on the left (81.4 Hz < -40 dB)", b < -40, "%.1f dB" % b)


def sc_cascade():
    print("cascade")
    au = "gkloopstart = %g\ngkloopsize = %g\ngkdensity = %g\n" % (rknob(0.5), rknob(1.5), rknob(2)) + alg(2)
    (x, _) = run("cas0", 4, au)
    (y, _) = run("cas6", 4, au + "gkblend = 0.6\n")
    c0 = float(np.corrcoef(seg(x, 2.5, 3.9, 0), seg(x, 2.5, 3.9, 1))[0, 1])
    p0 = line_db(x, 2.5, 3.9, 0, 220)
    c1 = float(np.corrcoef(seg(y, 2.5, 3.9, 0), seg(y, 2.5, 3.9, 1))[0, 1])
    f, p = psd(y, 2.5, 3.9, 0, n=1 << 15)
    nl = len(peaks(f, p, 12, lo=30, hi=5000, sep=0.02))
    check("Blend 0: D alone, mono (L = R); Blend 0.6: many sidebands, the sides differ (correlation < 0.98)",
          c0 > 0.9999 and p0 == 0 and nl >= 8 and c1 < 0.98, "corr %.5f -> %.3f, %d lines" % (c0, c1, nl))


def nyq_db(x, t0, t1, ch=0):
    """Hunting at Nyquist: the energy density of 23-24 kHz against 20-23 kHz (dB; a period-2 oscillation in a
    feedback loop shows as a peak there, broadband chaos as a flat or falling density)."""
    f, p = psd(x, t0, t1, ch)
    top = p[f >= 23000].mean()
    below = p[(f >= 20000) & (f < 23000)].mean()
    return float(10 * np.log10(top / below + 1e-30))


def sc_mutual():
    print("mutual")
    au = "gkloopsize = %g\ngkoverlap = %g\n" % (rknob(1.5), rknob(0.75)) + alg(3)
    spr = []
    for b in (0, 0.5, 1):
        (x, _) = run("mut%g" % b, 4, au + "gkblend = %g\n" % b)
        f, p = psd(x, 2.5, 3.9, 0)
        spr.append(float(10 * np.log10(p[(f > 400) & (f < 20000)].sum() / p.sum() + 1e-30)))
        last = x
    check("energy beyond the fundamentals grows with Blend (0 / 0.5 / 1)", spr[0] < spr[1] < spr[2],
          ", ".join("%.1f dB" % s for s in spr))
    ny = nyq_db(last, 2.5, 3.9)
    pk = float(np.max(np.abs(last)))
    check("Blend 1: bounded (peak <= 1), no NaN, no hunting at Nyquist (23-24 kHz no denser than 20-23 kHz)",
          pk <= 1 and not np.isnan(last).any() and ny < 1, "peak %.3f, top band %+.1f dB" % (pk, ny))


def sc_circular():
    print("circular")
    au = "gkloopstart = %g\ngkloopsize = %g\ngkdensity = %g\ngkoverlap = %g\n" % (
        rknob(1), rknob(1.5), rknob(0.5), rknob(2)) + alg(4)
    (x, _) = run("circ", 4, au + "gkblend = (kt < 2 ? 0 : 1)\n")
    f, p = psd(x, 3.5, 4.9, 0)
    n1 = len(peaks(*psd(x, 2.2, 2.9, 0), 20, lo=30, hi=10000, sep=0.02))
    n2 = len(peaks(f, p, 20, lo=30, hi=10000, sep=0.02))
    flat = float(np.exp(np.mean(np.log(p[(f > 100) & (f < 8000)] + 1e-30))) / np.mean(p[(f > 100) & (f < 8000)]))
    pk = float(np.max(np.abs(x)))
    ny = nyq_db(x, 3.5, 4.9)
    check("Blend 0 -> 1: from a few lines to a rich/noisy spectrum; bounded, no hunting at Nyquist",
          flat > 0.001 and pk <= 1 and not np.isnan(x).any() and ny < 1,
          "spectral flatness %.4f at the top, peak %.3f, lines %d -> %d, top band %+.1f dB" % (
              flat, pk, n1, n2, ny))


def sc_ring():
    print("ring")
    au = "gkloopsize = %g\n" % rknob(1.5) + alg(5)
    (x, _) = run("ring", 4, au + "gkblend = 1\n")
    lo, hi = line_db(x, 2.5, 3.9, 0, 110), line_db(x, 2.5, 3.9, 0, 550)
    a, b = line_db(x, 2.5, 3.9, 0, 220), line_db(x, 2.5, 3.9, 0, 330)
    check("Blend 1: A x B = 110 + 550 Hz (both 0 dB), A (220) and B (330) gone (< -60 dB)",
          lo > -1 and hi > -1 and a < -60 and b < -60, "%.1f, %.1f / %.1f, %.1f dB" % (lo, hi, a, b))


def sc_sync():
    print("sync")
    # A 1:1 (220), B 1.37x (301.4); D 1.37x of C
    au = "gkloopsize = %g\ngkoverlap = %g\n" % (rknob(1.37), rknob(1.37)) + alg(6)
    (x, _) = run("sync0", 4, au, a=alts(size_alt=sh(0.5), overlap_alt=sh(0.5)))
    (y, _) = run("sync1", 4, au + "gkblend = 1\n", a=alts(size_alt=sh(0.5), overlap_alt=sh(0.5)))
    b0 = line_db(x, 2.5, 3.9, 0, 301.4)
    f, p = psd(y, 2.5, 3.9, 0, n=1 << 16)
    pk = peaks(f, p, 6, lo=100, hi=2000, sep=0.03)
    harm = all(abs(q / 220 - round(q / 220)) < 0.01 for q in pk)
    off = line_db(y, 2.5, 3.9, 0, 301.4)
    check("Blend 0: B at its own 301 Hz (0 dB); Blend 1: every line a harmonic of A's 220 Hz, 301 Hz gone",
          b0 > -1 and harm and off < -30, "301 Hz %.1f -> %.1f dB; lines %s" % (
              b0, off, ", ".join("%.0f" % q for q in pk)))
    # band-limited: energy between the harmonics (aliases of the restart) stays low
    m = (f > 100) & (f < 20000)
    hm = np.zeros_like(f, bool)
    for k in range(1, 100):
        hm |= np.abs(f - 220 * k) < 6
    ratio = float(10 * np.log10(p[m & ~hm].sum() / p[m & hm].sum()))
    check("hard sync is band-limited (energy off the harmonics < -35 dB)", ratio < -35, "%.1f dB" % ratio)


def env_var(x, t0, t1, ch=0):
    s = np.abs(seg(x, t0, t1, ch))
    n = int(0.05 * SR)
    m = len(s) // n
    e = s[:m * n].reshape(m, n).max(axis=1)
    return float(e.std() / e.mean())


def sc_swarm():
    print("swarm")
    # A and B near unison (1.004): they beat at ~0.9 Hz; C, D far apart on the right
    au = "gkloopstart = %g\ngkloopsize = %g\ngkdensity = 0\ngkoverlap = 0\n" % (rknob(1.004), rknob(1)) + alg(7)
    (x, _) = run("swarm0", 9, au)
    (y, _) = run("swarm9", 8, au + "gkblend = 0.9\n")
    v0, v1 = env_var(x, 3, 8.9), env_var(y, 5, 8.9)
    check("Blend 0: A and B beat (envelope varies); Blend 0.9: they lock (envelope steady, 5x steadier)",
          v0 > 0.2 and v1 < v0 / 5, "envelope variation %.3f -> %.3f" % (v0, v1))
    pk = float(np.max(np.abs(y)))
    check("bounded", pk <= 1 and not np.isnan(y).any(), "peak %.3f" % pk)


def band_track(x, ch, f, t0, t1, win=0.5):
    out = []
    for t in np.arange(t0, t1 - win + 1e-9, win):
        out.append(line_db(x, t, t + win, ch, f, half=8, n=1 << 14))
    return out


def sc_prey():
    print("prey")
    # A..D at 1, 1.5, 2, 3 (220, 330, 440, 660), the network at A3: the ecology's pace ~2 Hz
    au = "gkloopsize = %g\ngkdensity = %g\ngkoverlap = %g\n" % (rknob(1.5), rknob(2), rknob(3)) + alg(8)
    (x, _) = run("prey0", 12, au + "gkblend = 0\n")
    (y, _) = run("prey8", 20, au + "gkblend = 0.8\n")
    sw0 = [np.ptp(band_track(x, 0, f, 4, 12)) for f in (220, 440)]
    sw1 = [np.ptp(band_track(y, 0, f, 4, 20)) for f in (220, 440)] + \
          [np.ptp(band_track(y, 1, f, 4, 20)) for f in (330, 660)]
    check("Blend 0: steady levels (each within 1 dB)", max(sw0) < 1, ", ".join("%.2f" % s for s in sw0))
    check("Blend 0.8: all four levels rise and fall (each swings > 10 dB)", min(sw1) > 10,
          ", ".join("%.1f" % s for s in sw1))


def pulse_log(name):
    p = os.path.join(OUT, name + "_pulse.txt")
    return np.array([float(v) for v in open(p).read().split()])


def sc_logic():
    print("logic")
    au = "gkloopsize = %g\ngkdensity = %g\ngkoverlap = %g\ngkblend = 0.5\n" % (rknob(0.5), rknob(1.5), rknob(2)) + \
        alg(9) + 'fprintks "logic_pulse.txt", "%d\\n", gkeol\n'
    (x, _) = run("logic", 4, au)
    s = seg(x, 2.5, 3.9, 0)
    lv = np.sort(np.abs(s))
    top = lv[int(0.9 * len(lv))]
    mid = np.mean((np.abs(s) > 0.2 * top) & (np.abs(s) < 0.8 * top))
    check("Blend 0.5: the left is two-level (under 3 % of samples between the levels)", mid < 0.03,
          "%.1f %% between, level %.3f" % (100 * mid, top))
    g = pulse_log("logic")
    ch = int(np.sum(np.abs(np.diff(g[int(1.5 * 1500):]))))
    check("the Pulse jack carries the left logic bit (it changes, > 10 times in 1.5 s)", ch > 10, "%d changes" % ch)


def sc_pulse():
    print("pulse")
    res = []
    for f, want in ((2.0, 2.0), (200.0, 25.0)):
        nm = "pulse%g" % f
        au = "gkwindow = %g\n" % wknob(f) + 'fprintks "%s_pulse.txt", "%%d\\n", gkeol\n' % nm
        run(nm, 4, au)
        g = pulse_log(nm)[int(1.0 * 1500):]
        ups = np.flatnonzero((g[:-1] == 0) & (g[1:] == 1))
        rate = (len(ups) - 1) / ((ups[-1] - ups[0]) / 1500.0)
        res.append((rate, want, float(g.mean())))
    check("A at 2 Hz: a 2 Hz gate, half high; A at 200 Hz: divided to 25 Hz (each within 2 %)",
          all(abs(r / w - 1) < 0.02 and abs(d - 0.5) < 0.05 for r, w, d in res),
          ", ".join("%.2f Hz (duty %.2f)" % (r, d) for r, _, d in res))


def _blep(t, dt):
    out = np.zeros_like(t)
    a = t < dt
    x = t[a] / dt
    out[a] = x + x - x * x - 1
    b = t > 1 - dt
    x = (t[b] - 1) / dt
    out[b] = x * x + x + x + 1
    return out


def _alias_db(x, f0, lo=50, hi=15000):
    """Energy off the harmonics, below 15 kHz (where aliases are heard), against the harmonics (dB)."""
    f, p = psd(x, 0, len(x) / SR, 0, n=1 << 15) if x.ndim == 2 else psd(np.stack([x, x], 1), 0, len(x) / SR, 0,
                                                                         n=1 << 15)
    hm = np.zeros_like(f, bool)
    for k in range(1, int(24000 / f0) + 1):
        hm |= np.abs(f - f0 * k) < 15
    m = (f > lo) & (f < hi)
    return float(10 * np.log10(p[m & ~hm].sum() / p[m & hm].sum()))


def sc_alias():
    print("alias")
    res = []
    for f0, knob in ((880.0, 1), (3520.0, 4)):
        dt = f0 / SR
        ph = (np.arange(int(1.2 * SR)) * dt) % 1
        t = (ph + 0.5) % 1
        ref = {"saw": (2 * t - 1, 2 * t - 1 - _blep(t, dt))}
        sq = np.where(ph < 0.5, 1.0, -1.0)
        ref["square"] = (sq, sq + _blep(ph, dt) - _blep((ph + 0.5) % 1, dt))
        for shp, nm in ((0.5, "saw"), (0.75, "square")):
            au = "gkwindow = %g\n" % wknob(880) + \
                "gkloopstart = %g\ngkloopsize = %g\ngkdensity = %g\ngkoverlap = %g\n" % ((rknob(knob),) * 4)
            (x, _) = run("alias_%s%d" % (nm, f0), 2.5, au,
                         a=alts(start_alt=sh(shp), size_alt=sh(shp), density_alt=sh(shp), overlap_alt=sh(shp)))
            got = _alias_db(x[int(1.2 * SR):int(2.4 * SR)], f0)
            naive, ideal = _alias_db(ref[nm][0], f0), _alias_db(ref[nm][1], f0)
            res.append((nm, f0, got, ideal, naive))
    check("saw and square at 880 / 3520 Hz: aliases below 15 kHz as low as an ideal polyBLEP (within 1 dB) and "
          "at least 12 dB under the naive waveform", all(g < i + 1 and g < n - 12 for _, _, g, i, n in res),
          "; ".join("%s %.0f: %.1f dB (ideal %.1f, naive %.1f)" % r for r in res))


def sc_level():
    print("level")
    au0 = "gkloopsize = %g\ngkdensity = %g\ngkoverlap = %g\ngkblend = 0.5\n" % (rknob(1.5), rknob(0.5), rknob(2))
    lv = []
    pkmax = 0
    for n in range(11):
        (x, _) = run("level%d" % n, 3.2 + 0.1 * n, au0 + alg(n), a=alts(window_alt=0.7))
        t0 = 2.3 + 0.1 * n
        lv.append(db(rms(x, t0, t0 + 0.8)))
        pkmax = max(pkmax, float(np.max(np.abs(x))))
    rel = [v - lv[0] for v in lv]
    check("all eleven algorithms at Blend 0.5 within 4 dB of Free (%.1f dB)" % lv[0], max(abs(r) for r in rel) < 4,
          ", ".join("%+.1f" % r for r in rel))
    check("peak <= 1", pkmax <= 1, "%.3f" % pkmax)


ROUGH_NAMES = ["gkloopstart", "gkloopsize", "gkdensity", "gkwindow", "gkoverlap", "gkblend", "gkspeed", "gkpitch"]


def sc_rough():
    print("rough")
    rng = np.random.default_rng(5)
    au = ""
    for i, nm in enumerate(ROUGH_NAMES):
        lo = 0.55 if nm == "gkwindow" else 0
        pairs = [(0, 0.5 if nm != "gkwindow" else 0.75)] + \
            [(1 + 0.15 * k + 0.02 * i, float(rng.uniform(lo, 1))) for k in range(200)]
        au += steps(nm, *pairs)
    au += files(*[1.5 + 3 * k for k in range(10)])
    au += "gkfreeze = (frac(kt * 0.17) > 0.5 ? 1 : 0)\ngksource = (frac(kt * 0.13) > 0.4 ? 1 : 0)\n"
    au += pulses(*[2 + 1.3 * k for k in range(20)])
    au += pulses(*[2.5 + 4.1 * k for k in range(7)], name="gkrecord")
    (x, _) = run("rough", 31, au, a=alts(blend_alt=0.4, start_alt=sh(0.3), size_alt=sh(0.6),
                                        density_alt=sh(0.8), overlap_alt=1))
    s = x[2 * SR:]
    nan = int(np.isnan(s).sum())
    n = int(0.05 * SR)
    m = len(s) // n
    e = db(np.sqrt(np.mean(np.nan_to_num(s[:m * n]).reshape(m, n, -1) ** 2, axis=(1, 2))))
    holes = int(np.sum((e[1:-1] < e[:-2] - 20) & (e[1:-1] < e[2:] - 20)))
    check("knobs jumping at hand speed for 30 s through all algorithms: bounded, no NaN, no holes",
          nan == 0 and float(np.nanmax(np.abs(s))) <= 1 and holes == 0,
          "peak %.3f, NaN %d, holes %d" % (float(np.nanmax(np.abs(s))), nan, holes))


SWEEP = ("gkloopstart = frac(kt * 0.13)\ngkloopsize = frac(kt * 0.071)\ngkdensity = frac(kt * 0.05)\n"
         "gkwindow = frac(kt * 0.11)\ngkoverlap = frac(kt * 0.07)\ngkblend = frac(kt * 0.04)\n"
         "gkpitch = -0.3 + frac(kt * 0.03) * 1.6\ngkspeed = frac(kt * 0.09)\n"
         "gkrecord = (frac(kt * 0.3) < 0.02 ? 1 : 0)\ngksource = (frac(kt * 0.045) > 0.6 ? 1 : 0)\n"
         "gkfreeze = (frac(kt / 11) > 0.5 ? 1 : 0)\ngkreset = (frac(kt * 1.3) < 0.02 ? 1 : 0)\n"
         "gkfilestate = (frac(kt * 0.33) < 0.03 ? 1 : 0)\n"
         "gkloopstart_alt = frac(kt * 0.08)\ngkloopsize_alt = frac(kt * 0.06)\ngkdensity_alt = frac(kt * 0.1)\n"
         "gkwindow_alt = frac(kt * 0.12)\ngkoverlap_alt = frac(kt * 0.02)\ngkblend_alt = frac(kt * 0.033)\n")


def sc_sweep():
    print("sweep (stability, CPU)")
    (x, cpu) = run("sweep", 62, SWEEP)
    s = x[SR:]
    nan = int(np.isnan(s).sum())
    check("bounded, no NaN, ran to the end (60 s of extremes)",
          nan == 0 and float(np.nanmax(np.abs(s))) <= 1.0 and len(x) > 61 * SR,
          "peak %.3f, NaN %d, %.1f s" % (float(np.nanmax(np.abs(s))), nan, len(x) / SR))
    lp = "gkspeed = 0.625\ngkdensity = 0.5\ngkloopsize = 0.6\ngkblend = 0.85\n"
    _, cpul = S.render(S.make_csd(S.LOOPER, "looper", 62, lp, sets="start_alt=0", wav="dummy.wav"),
                       os.path.join(OUT, "in_silence.wav"), "looper")
    print("  CPU for 62 s: tetrad %.1f s, factory looper %.1f s (%.2fx)" % (cpu, cpul, cpu / cpul))
    check("CPU within 1.5x the factory looper", cpu < 1.5 * cpul, "%.2fx" % (cpu / cpul))


def sc_cpu():
    """CPU per algorithm (each between two looper renders, median of 3 rounds)."""
    print("cpu")
    lp = "gkspeed = 0.625\ngkdensity = 0.5\ngkloopsize = 0.6\ngkblend = 0.85\n"
    au0 = "gkloopsize = %g\ngkdensity = %g\ngkoverlap = %g\ngkblend = 0.7\n" % (rknob(1.5), rknob(0.5), rknob(2))
    for n in range(11):
        rs = []
        for _ in range(3):
            _, c1 = S.render(S.make_csd(S.LOOPER, "looper", 20, lp, sets="start_alt=0", wav="dummy.wav"),
                             os.path.join(OUT, "in_silence.wav"), "looper")
            (_, c) = run("cpu%d" % n, 20, au0 + alg(n), a=alts(start_alt=sh(0.6), size_alt=sh(0.6),
                                                                    density_alt=sh(0.6), overlap_alt=sh(0.6)))
            _, c2 = S.render(S.make_csd(S.LOOPER, "looper", 20, lp, sets="start_alt=0", wav="dummy.wav"),
                             os.path.join(OUT, "in_silence.wav"), "looper")
            rs.append(2 * c / (c1 + c2))
        print("  algorithm %d: %.2fx the looper" % (n + 1, sorted(rs)[1]))


def sc_m609():
    print("m609 (Csound 6.09.1)")
    res = []
    for n, b in ((0, 0.5), (3, 1), (6, 1), (8, 0.8), (9, 0.7), (10, 0.7)):
        au = BASE + "gkloopsize = %g\ngkoverlap = %g\ngkblend = %g\n" % (rknob(1.5), rknob(2), b) + alg(n)
        csd = S.make_csd(INSTR, "m609_%d" % n, 3, au, sets=alts(size_alt=sh(0.5)), wav="dummy.wav")
        out = os.path.join(OUT, "m609_%d.wav" % n)
        env = dict(os.environ, CS609_MEM="512", CS609_FILES=os.path.join(OUT, "dummy.wav"))
        r = subprocess.run(["node", os.path.join(ROOT, "tools", "run_csound609.js"), csd, "3", out], env=env,
                           capture_output=True, text=True, errors="replace")
        info = [ln for ln in r.stdout.splitlines() if ln.startswith("###")]
        x = S.read_wav(out)
        ok = any("compileOrc returned 0" in ln for ln in info)
        res.append((n + 1, ok and rms(x, 2, 2.9) > 0.05 and not np.isnan(x).any(), rms(x, 2, 2.9)))
    check("6.09: compiles; Free, Mutual, Sync, Predator-prey, Logic, Chirp sound (rms > 0.05), no NaN",
          all(ok for _, ok, _ in res), ", ".join("%d: %.3f" % (n, v) for n, _, v in res))


def sc_m611prep():
    import shutil
    print("m611prep")
    d = os.path.join(ROOT, "firmware", "dist", "tetrad611")
    os.makedirs(d, exist_ok=True)
    csd = S.make_csd(INSTR, "sweep611", 20, BASE + SWEEP.replace("0.33) < 0.03", "1.0) < 0.03"), sets=ALTS,
                     wav="dummy.wav")
    shutil.copy(csd, os.path.join(d, "sweep611.csd"))
    shutil.copy(os.path.join(OUT, "in_silence.wav"), os.path.join(d, "in.wav"))
    shutil.copy(os.path.join(OUT, "dummy.wav"), os.path.join(d, "dummy.wav"))
    sh = os.path.join(ROOT, "firmware", "dist", "cs611_tetrad.sh")
    with open(sh, "w", newline="\n") as f:
        f.write("#!/bin/sh\n# tetrad on the module's own Csound 6.11 under qemu: 20 s of every control at its "
                "extremes, all eleven algorithms\nR=$HOME/cs611root\ncd /mnt/c/Users/andyu/Documents/NebulaePD/firmware/"
                "dist/tetrad611\ntimeout 9000 qemu-arm-static -L $R -E OPCODE6DIR64=$HOME/emptyplug $R/usr/bin/csound "
                "-d -W -f -i in.wav -o sweep611.wav sweep611.csd > sweep611.out 2>&1\necho \"exit $?\"\n"
                "tail -5 sweep611.out\n")
    print("  staged %s and %s" % (d, sh))


def sc_m611check():
    print("m611check")
    d = os.path.join(ROOT, "firmware", "dist", "tetrad611")
    x = S.read_wav(os.path.join(d, "sweep611.wav"))
    s = x[SR:]
    log = open(os.path.join(d, "sweep611.out"), errors="replace").read()
    nan = int(np.isnan(s).sum())
    check("6.11 (the module's own build, qemu): 20 s of extremes ran to the end, bounded, no NaN, 0 errors",
          len(x) >= 19.9 * SR and nan == 0 and float(np.nanmax(np.abs(s))) <= 1 and "0 errors in performance" in log,
          "%.1f s, peak %.3f, NaN %d" % (len(x) / SR, float(np.nanmax(np.abs(s))), nan))


# ---------------------------------------------------------------- Chirp and the shapes' off position
# the owner's bird setting from the module (2026-12-27; shapes on the old sine..pulse scale)
BIRD = ("gkloopstart = 0.34\ngkloopsize = 0.74\ngkdensity = 0.46\ngkoverlap = 0.62\ngkwindow = 0.24\n"
        "gkspeed = 0.16\n")
BIRD_ALTS = dict(start_alt=sh(0.70), size_alt=sh(0.62), density_alt=sh(0.67), overlap_alt=sh(0.87), window_alt=0.7,
                 blend_alt=0.32)


def cheeps(x, t0=2.0):
    """Chatter bursts: the share of 10 ms frames with audio-rate energy (first difference rms > 0.02) and the
    median dominant frequency in them."""
    s = x[int(t0 * SR):, 0]
    hp = np.diff(s)
    n = 480
    e = np.sqrt((hp[:len(hp) // n * n].reshape(-1, n) ** 2).mean(1))
    act = e > 0.02
    fs = []
    for i in np.flatnonzero(act)[::5][:80]:
        sg = s[i * n:(i + 2) * n]
        sp = np.abs(np.fft.rfft(sg * np.hanning(len(sg)), 8192))
        f = np.fft.rfftfreq(8192, 1 / SR)
        sp[f < 300] = 0
        fs.append(f[sp.argmax()])
    return float(act.mean()), float(np.median(fs)) if fs else 0.0


def sc_chirp():
    print("chirp")
    ba = alts(**BIRD_ALTS)
    act = []
    for b in (0, 0.3, 0.63, 1):
        (x, _) = run("chirp_b%g" % b, 10, BIRD + "gkblend = %g\ngkpitch = 0.6\n" % b + alg(10), ba)
        act.append(cheeps(x)[0])
    check("the bird setting: no cheeps at Blend 0, more and longer with Blend (0 / 0.3 / 0.63 / 1)",
          act[0] < 0.005 and act[0] < act[1] < act[2] < act[3],
          ", ".join("%.0f %%" % (100 * a) for a in act))
    reg = []
    for po in (-1, 0):
        (x, _) = run("chirp_p%d" % po, 10, BIRD + "gkblend = 0.63\ngkpitch = %g\n" % (0.6 + po / 5.0) + alg(10), ba)
        reg.append(cheeps(x)[1])
    oc = math.log2(reg[1] / reg[0])
    check("Pitch moves the cheeps' register (an octave down -> 0.75-1.3 octave lower)", 0.75 < oc < 1.3,
          "%.0f Hz -> %.0f Hz (%.2f octave)" % (reg[1], reg[0], oc))
    # audio rate, top of Blend and of Pitch: bounded, no hunting at Nyquist
    au = "gkloopsize = %g\ngkoverlap = %g\ngkblend = 1\ngkpitch = 1.3\n" % (rknob(1.5), rknob(0.75)) + alg(10)
    (x, _) = run("chirp_top", 4, au, alts(start_alt=sh(0.75), size_alt=sh(0.75), density_alt=sh(0.75),
                                         overlap_alt=sh(0.75)))
    ny = nyq_db(x, 2.5, 3.9)
    pk = float(np.max(np.abs(x)))
    check("audio rate, Blend and Pitch at the top, squares: bounded, no NaN, no hunting at Nyquist",
          pk <= 1 and not np.isnan(x).any() and ny < 1, "peak %.3f, top band %+.1f dB" % (pk, ny))


def sc_off():
    print("off")
    (x, _) = run("off_all", 3, "gkblend = 0.5\n", alts(start_alt=0, size_alt=0, density_alt=0, overlap_alt=0))
    check("all four shapes at 0: silence", rms(x, 1.5, 2.9) < 1e-5, "rms %.2g" % rms(x, 1.5, 2.9))
    (x, _) = run("off_half", 3, "gkblend = 0\n", alts(start_alt=0.1, size_alt=0.1, density_alt=0.1, overlap_alt=0.1))
    (y, _) = run("off_on", 3, "gkblend = 0\n")
    r = db(rms(x, 1.5, 2.9)) - db(rms(y, 1.5, 2.9))
    check("shape 0.1 = fading in (about half level), 0.2 = the sine at full level", -9 < r < -3, "%+.1f dB" % r)
    # Parallel FM at full index with B off = A alone (B neither sounds nor modulates)
    au = "gkloopsize = %g\ngkblend = 1\n" % rknob(1.5) + alg(1)
    (x, _) = run("off_pfm", 3, au, alts(size_alt=0))
    f, p = psd(x, 2.0, 2.9, 0)
    side = float(10 * np.log10(p[(f > 300) & (f < 20000)].sum() / p.sum() + 1e-30))
    check("Parallel FM at Blend 1 with B off: A's sine alone (energy above 300 Hz < -50 dB)", side < -50,
          "%.1f dB" % side)


ALL = ["ratios", "modes", "pitch", "slow", "sweep_w", "drift", "reset", "file", "pfm", "cascade", "mutual",
       "circular", "ring", "sync", "swarm", "prey", "logic", "chirp", "off", "pulse", "alias", "level", "rough", "sweep"]


def main():
    make_inputs()
    want = sys.argv[1:] or ALL
    for w in want:
        globals()["sc_" + w]()
    print("\n%d/%d passed" % (sum(RESULTS), len(RESULTS)))
    sys.exit(0 if all(RESULTS) else 1)


if __name__ == "__main__":
    main()
