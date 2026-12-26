#!/usr/bin/env python3
"""Offline tests of instr/mutual.instr (Mutual Resonance) through real Csound (WSL 6.18 + numpy), plus 6.09.1 (m609).

  wsl -u andy -- python3 /mnt/c/Users/andyu/Documents/NebulaePD/tools/mutual_sim.py [scenario ...]
  python tools/mutual_sim.py m609

The network on its own:
  echo      Time A = 100 ms: echoes exactly 100 ms apart, each Feedback's gain quieter (energy ratio G^2)
  ks        a short line struck rings at 1/T (in tune: the loop filters' delay is taken out), V/oct on Pitch
  zones     Density: echoes die fast -> long resonance -> self-oscillation from nothing -> louder, richer, bounded
  growth    past unity the self-oscillation level rises smoothly with Density (no jump at the threshold)
  coupling  Speed: off = each line its own pitch; clockwise = one loop through both (1/(Ta+Tb)); anticlockwise =
            that loop inverted (an octave down: odd harmonics only)
  dc        a DC input never builds up in the loop or the output
  texture   Window: anticlockwise darker (less top), clockwise digital grit (rate reduction: images above it)
Modulation, excitation, the buttons:
  modes     Instability with the input in A only: Self and Mutual bend A (sidebands), Cross doesn't (B is silent),
            Wander drifts slowly
  modtone   alt Overlap: a low mod tone keeps the bend smooth (narrow), a high one spreads it
  excite    Reset: an impulse is one sample; a burst (alt Start up) lasts longer and is darker
  breath    Freeze: continuous noise at alt Density's level; off = silence
  clear     File tap: a self-oscillating network is silent within 10 ms; a strike right after rings again
  damp      File held: the rings fall while it's held; let go (no clear) and they carry on
  drive     Blend: harmonics up, loudness kept (+-3 dB); asymmetric shape (alt Window) = even harmonics
  stereo    alt Size: A left / B right apart (input on the left stays left) -> blended (left = right)
  mix       alt Blend: dry <-> wet
  level     Density swept 0 -> 1 with Breath, instability, coupling: no level jump over 6 dB in 50 ms, peak <= 1
  rough     every knob jumping at hand speed for 30 s: bounded, no NaN, no holes in the output
  sweep     every control at its extremes for 60 s: bounded, no NaN; CPU against the factory granular looper
  m609      Csound 6.09.1: compiles and sounds
Renders go to firmware/dist/mutual_sim/.
"""
import math
import os
import subprocess
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import stretch_sim as S   # noqa: E402
from radiate_sim import psd, band, pulses, steps, db, seg, rms, strongest   # noqa: E402

OUT = os.path.join(ROOT, "firmware", "dist", "mutual_sim")
S.OUT = OUT
INSTR = os.path.join(ROOT, "instr", "mutual.instr")
SR = 48000
# a plain start: Pitch at the click, clean texture, no feedback, coupling off, no instability, no drive
BASE = ("gkspeed = 0.5\ngkpitch = 0.6\ngkloopstart = 0.5\ngkloopsize = 0.5\ngkdensity = 0\ngkwindow = 0.5\n"
        "gkoverlap = 0\ngkblend = 0\ngkfreeze = 0\ngkrecord = 0\ngksource = 0\ngkreset = 0\ngkfilestate = 0\n")
# alt: impulse strike, A|B apart, breath -59 dB, soft drive, mod tone ~400 Hz, wet only
ALTS = "start_alt=0 size_alt=0 density_alt=0.35 window_alt=0 overlap_alt=0.5 blend_alt=1"
RESULTS = []


def check(name, ok, detail):
    RESULTS.append(ok)
    print("  %s %s: %s" % ("PASS" if ok else "FAIL", name, detail))


def knob(t):
    """The Start / Size value for a time of t seconds (Pitch at the click)."""
    return math.log(t / 0.001) / math.log(2000)


def gain(d):
    """Density -> the loop's feedback gain (the instrument's map)."""
    if d < 0.55:
        return 0.9 * d / 0.55
    if d < 0.75:
        return 1 - 0.1 * 0.01 ** ((d - 0.55) / 0.2)
    if d < 0.85:
        return 0.999 + 0.051 * (d - 0.75) / 0.1
    return 1.05 + 0.55 * (d - 0.85) / 0.15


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
    click = z.copy()
    click[int(1.5 * SR)] = 0.2
    stereo("in_click.wav", click, click)
    sine = 0.3 * np.sin(2 * np.pi * 440 * t)
    stereo("in_sineL.wav", sine, z)
    s220 = 0.3 * np.sin(2 * np.pi * 220 * t)
    stereo("in_sine220.wav", s220, s220)
    stereo("in_dc.wav", z + 0.3, z + 0.3)
    noise = 0.1 * rng.standard_normal(n)
    stereo("in_noiseL.wav", noise, z)
    stereo("in_noise.wav", noise, 0.1 * rng.standard_normal(n))
    S.write_wav(os.path.join(OUT, "dummy.wav"), np.zeros(SR), SR)


def run(name, secs, auto, alts=ALTS, wav="in_silence.wav"):
    csd = S.make_csd(INSTR, name, secs, BASE + auto, sets=alts, wav="dummy.wav")
    return S.render(csd, os.path.join(OUT, wav), name)


def alts(**kw):
    d = dict(a.split("=") for a in ALTS.split())
    d.update({k: str(v) for k, v in kw.items()})
    return " ".join("%s=%s" % kv for kv in d.items())


def spread(x, t0, t1, f0, ch=0, half=10):
    """Energy outside f0 +- half Hz against inside, dB (how far a tone has been bent into sidebands)."""
    f, p = psd(x, t0, t1, ch, n=16384)
    inside = p[(f > f0 - half) & (f < f0 + half)].sum()
    outside = p[(f > 50) & (f < 8000)].sum() - inside
    return float(10 * np.log10(outside / inside + 1e-20))


def harmonic_lines(x, t0, t1, ch, lo, hi, count=4):
    """The strongest `count` spectral peaks between lo and hi Hz (ascending)."""
    from radiate_sim import peaks
    f, p = psd(x, t0, t1, ch, n=65536)
    return peaks(f, p, count, lo=lo, hi=hi, sep=0.03)


# ---------------------------------------------------------------- the network on its own
def sc_echo():
    print("echo")
    au = "gkloopstart = %g\ngkdensity = 0.3\n" % knob(0.1)
    (x, _) = run("echo", 2.6, au, wav="in_click.wav")
    s = np.abs(seg(x, 1.5, 2.6, 0))
    pk = [int(np.argmax(s[int((k * 0.1 - 0.02) * SR):int((k * 0.1 + 0.02) * SR)])) + int((k * 0.1 - 0.02) * SR)
          for k in range(1, 6)]
    gaps = np.diff(pk) / SR * 1000
    en = [float(np.sum(seg(x, 1.5 + k * 0.1 - 0.02, 1.5 + k * 0.1 + 0.02, 0) ** 2)) for k in range(1, 6)]
    ratios = [math.sqrt(en[k + 1] / en[k]) for k in range(3)]
    g = gain(0.3)
    first = pk[0] / SR * 1000
    check("Time A = 100 ms: the first echo at 100 ms, then every 100 ms (+-0.05 ms)",
          abs(first - 100) < 0.05 and all(abs(gp - 100) < 0.05 for gp in gaps),
          "first %.3f ms, gaps %s" % (first, ", ".join("%.3f" % gp for gp in gaps)))
    # (a click loses its top to the loop's low-pass each pass, so the ratio climbs towards G but never past it)
    check("each echo quieter by the feedback gain (%.3f: never above it, within 10 %%)" % g,
          all(0.9 * g < r <= g for r in ratios), ", ".join("%.3f" % r for r in ratios))


def sc_ks():
    print("ks")
    got = []
    for p, f0 in ((0.6, 220.0), (0.8, 440.0), (0.4, 110.0)):
        au = "gkloopstart = %g\ngkdensity = 0.7\ngkwindow = 0.3\ngkpitch = %g\n" % (knob(1 / 220.0), p) + \
             pulses(1.5)
        (x, _) = run("ks%g" % p, 3, au, alts=alts(start_alt=0.15))
        got.append((f0, strongest(x, 1.7, 2.9, f0 * 0.8, f0 * 1.25, ch=0)))
    check("a struck 4.5 ms line rings at 220 Hz; Pitch +-1 octave = 440 / 110 Hz (within 3 cents)",
          all(abs(1200 * math.log2(g / f0)) < 3 for f0, g in got),
          ", ".join("%.2f (%.1f c)" % (g, 1200 * math.log2(g / f0)) for f0, g in got))
    # in tune with the grit on (its hold is taken out too)
    au = "gkloopstart = %g\ngkdensity = 0.7\ngkwindow = 0.75\n" % knob(1 / 220.0) + pulses(1.5)
    (x, _) = run("ks_grit", 3, au, alts=alts(start_alt=0.15))
    g = strongest(x, 1.7, 2.9, 180, 270, ch=0)
    check("in tune with digital grit on as well (within 15 cents)", abs(1200 * math.log2(g / 220)) < 15,
          "%.2f Hz (%.1f c)" % (g, 1200 * math.log2(g / 220)))


def decay_db_s(x, t0, t1, ch=0):
    a, b = db(rms(x, t0, t0 + 0.1, ch)), db(rms(x, t1 - 0.1, t1, ch))
    return (b - a) / (t1 - t0 - 0.1)


def sc_zones():
    print("zones")
    base = "gkloopstart = %g\n" % knob(0.005)
    (x, _) = run("z_echo", 3, base + "gkdensity = 0.3\n" + pulses(1.5), alts=alts(start_alt=0.15))
    (y, _) = run("z_res", 4, base + "gkdensity = 0.7\n" + pulses(1.5), alts=alts(start_alt=0.15))
    (z, _) = run("z_osc", 12, base + "gkdensity = 0.8\n")
    (w, _) = run("z_wild", 12, base + "gkdensity = 0.98\n")
    a, b = db(rms(x, 1.5, 1.55)), db(rms(x, 2.0, 2.1))
    check("Density 0.3: echoes die within half a second (> 60 dB down)", b < a - 60, "%.1f -> %.1f dB" % (a, b))
    r = decay_db_s(y, 1.7, 3.7)
    check("Density 0.7: a long resonance (decays slower than 30 dB/s, still decaying)", -30 < r < -1,
          "%.1f dB/s" % r)
    lv = [db(rms(z, t, t + 1)) for t in (9, 10, 11)]
    check("Density 0.8: it starts by itself from nothing and holds steady (> -30 dB, within 1 dB)",
          min(lv) > -30 and max(lv) - min(lv) < 1, ", ".join("%.1f" % v for v in lv))
    lw = db(rms(w, 10, 12))
    f, p = psd(z, 9, 12, 0)
    fw, pw = psd(w, 9, 12, 0)

    def centroid(f, p):
        m = (f > 50) & (f < 16000)
        return float(np.sum(f[m] * p[m]) / np.sum(p[m]))
    pk = float(np.max(np.abs(w[SR:])))
    check("Density 0.98: louder, richer (centroid up), bounded (peak <= 1)",
          lw > lv[-1] and centroid(fw, pw) > 1.2 * centroid(f, p) and pk <= 1,
          "%.1f dB, centroid %.0f -> %.0f Hz, peak %.3f" % (lw, centroid(f, p), centroid(fw, pw), pk))


def sc_growth():
    print("growth")
    ds = [0.76, 0.78, 0.80, 0.83, 0.86, 0.90, 0.95, 1.0]
    lv = []
    for d in ds:
        (x, _) = run("gr%g" % d, 7, "gkloopstart = %g\ngkdensity = %g\n" % (knob(0.005), d) + pulses(1.5),
                     alts=alts(start_alt=0.3))
        lv.append(db(rms(x, 6, 7)))
    steps_ = np.diff(lv)
    ok = all(s > -0.5 for s in steps_) and max(steps_) < 7 and lv[0] < -20
    check("past unity the sustained level rises step by step with Density (no fall, no step over 7 dB; just past "
          "unity it's quiet, < -20 dB)", ok, ", ".join("%g: %.1f" % (d, v) for d, v in zip(ds, lv)))


def sc_coupling():
    print("coupling")
    au = "gkloopstart = %g\ngkloopsize = %g\ngkdensity = 0.7\n" % (knob(0.003), knob(0.005)) + pulses(1.5)
    al = alts(start_alt=0.15)
    (x, _) = run("cp_off", 3.5, au, alts=al)
    (y, _) = run("cp_cw", 3.5, au + "gkspeed = 1\n", alts=al)
    (z, _) = run("cp_ccw", 3.5, au + "gkspeed = 0\n", alts=al)
    fa, fb = strongest(x, 1.7, 3.4, 250, 420, ch=0), strongest(x, 1.7, 3.4, 150, 250, ch=1)
    check("off: A rings at 1/3 ms, B at 1/5 ms", abs(fa / 333.33 - 1) < 0.005 and abs(fb / 200 - 1) < 0.005,
          "%.2f / %.2f Hz" % (fa, fb))
    lc = harmonic_lines(y, 1.7, 3.4, 0, 40, 700)
    lz = harmonic_lines(z, 1.7, 3.4, 0, 40, 700)
    cw_ok = all(abs(v / 125 - round(v / 125)) < 0.02 and round(v / 125) >= 1 for v in lc)

    def odd(v):                                     # within 1.5 % of an odd harmonic of 62.5 Hz
        m = 2 * round((v / 62.5 - 1) / 2) + 1
        return abs(v / (62.5 * m) - 1) < 0.015
    ccw_ok = all(odd(v) for v in lz)
    check("clockwise: one loop through both: every line a harmonic of 1/(3+5 ms) = 125 Hz", cw_ok,
          ", ".join("%.1f" % v for v in lc))
    check("anticlockwise: that loop inverted: odd harmonics of 62.5 Hz only (an octave down, hollow)", ccw_ok,
          ", ".join("%.1f" % v for v in lz))


def sc_dc():
    print("dc")
    (x, _) = run("dc", 6, "gkloopstart = %g\ngkdensity = 0.8\n" % knob(0.005), wav="in_dc.wav")
    m = float(np.mean(seg(x, 4, 6, 0)))
    check("a DC input: no offset at the output (|mean| < 0.005), the loop still rings", abs(m) < 0.005 and
          rms(x, 4, 6, 0) > 0.03, "mean %.5f, rms %.3f" % (m, rms(x, 4, 6, 0)))


def sc_texture():
    print("texture")
    au = "gkloopstart = %g\ngkdensity = 0.5\n" % knob(0.05)
    res = {}
    for w in (0.5, 0.1, 0.95):
        (x, _) = run("tx%g" % w, 4, au + "gkwindow = %g\n" % w, wav="in_noise.wav")
        f, p = psd(x, 2, 4, 0)
        res[w] = 10 * np.log10(band(f, p, 6000, 12000) / band(f, p, 200, 1000))
    check("Window anticlockwise: darker (6-12 kHz against 0.2-1 kHz down > 15 dB)", res[0.1] < res[0.5] - 15,
          "%.1f vs %.1f dB" % (res[0.1], res[0.5]))
    (x, _) = run("tx_grit", 3, au + "gkdensity = 0\ngkwindow = 0.95\n", wav="in_sineL.wav")
    f, p = psd(x, 1.5, 3, 0, n=16384)
    fd = SR * (1500 / SR) ** (0.4 / 0.45)
    img = band(f, p, fd - 440 - 15, fd - 440 + 15)
    sig_ = band(f, p, 425, 455)
    check("Window clockwise: grit: a 440 Hz tone gets its rate-reduction image at fd - 440 Hz (> -30 dB)",
          10 * np.log10(img / sig_) > -30, "fd %.0f Hz, image %.1f dB" % (fd, 10 * np.log10(img / sig_)))


# ---------------------------------------------------------------- modulation, excitation, buttons
def sc_modes():
    print("modes")
    au = "gkloopstart = %g\ngkdensity = 0.5\ngkoverlap = 0.5\n" % knob(0.01)
    al = alts(overlap_alt=0.9)
    res = {}
    for name, a in (("none", "gkoverlap = 0\n"), ("wander", ""), ("self", "gkrecord = 1\n"),
                    ("cross", "gksource = 1\n"), ("mutual", "gkrecord = 1\ngksource = 1\n")):
        (x, _) = run("md_" + name, 4, au + a, alts=al, wav="in_sineL.wav")
        res[name] = spread(x, 2, 4, 440)
    check("Self bends A (sidebands > 10 dB over none)", res["self"] > res["none"] + 10,
          "none %.1f, self %.1f dB" % (res["none"], res["self"]))
    check("Mutual bends A too (> 10 dB over none)", res["mutual"] > res["none"] + 10, "%.1f dB" % res["mutual"])
    check("Cross leaves A clean while B is silent (within 3 dB of none)", abs(res["cross"] - res["none"]) < 3,
          "%.1f dB" % res["cross"])
    # wander: a slow drift of the echoes' pitch (none = steady)
    au = "gkloopstart = %g\ngkdensity = 0\n" % knob(0.02)

    def drift(x):
        fs = [strongest(x, t, t + 0.1, 380, 500, ch=0) for t in np.arange(1.5, 5.4, 0.1)]
        return float(np.std(fs))
    (x, _) = run("wd0", 5.5, au + "gkoverlap = 0\n", wav="in_sineL.wav")
    (y, _) = run("wd1", 5.5, au + "gkoverlap = 0.5\n", wav="in_sineL.wav")
    a, b = drift(x), drift(y)
    check("Wander (neither lit): the echoes' pitch drifts slowly (spread > 0.5 Hz; none < 0.1 Hz)",
          b > 0.5 and a < 0.1, "none %.2f Hz, wander %.2f Hz" % (a, b))


def sc_modtone():
    print("modtone")
    au = "gkloopstart = %g\ngkdensity = 0.5\ngkoverlap = 0.5\ngkrecord = 1\n" % knob(0.01)
    (x, _) = run("mt_lo", 4, au, alts=alts(overlap_alt=0.1), wav="in_sineL.wav")
    (y, _) = run("mt_hi", 4, au, alts=alts(overlap_alt=0.9), wav="in_sineL.wav")
    a, b = spread(x, 2, 4, 440, half=40), spread(y, 2, 4, 440, half=40)
    check("alt Overlap: a high mod tone spreads the bend far wider than a low one (> 10 dB)", b > a + 10,
          "low %.1f, high %.1f dB" % (a, b))


def sc_excite():
    print("excite")
    au = "gkloopstart = %g\ngkdensity = 0\n" % knob(0.5) + pulses(1.5)
    (x, _) = run("ex_imp", 2.4, au, alts=alts(start_alt=0))
    (y, _) = run("ex_burst", 2.4, au, alts=alts(start_alt=0.6))
    s = seg(x, 1.49, 1.6, 0)
    e = np.cumsum(s ** 2)
    n90 = int(np.searchsorted(e, 0.9 * e[-1]) - np.searchsorted(e, 0.01 * e[-1]))
    check("an impulse: one sample (90 % of the energy within 2 samples)", n90 <= 2 and np.max(np.abs(s)) > 0.2,
          "%d samples, peak %.3f" % (n90, np.max(np.abs(s))))
    s = seg(y, 1.49, 1.99, 0)
    e = np.cumsum(s ** 2)
    dur = (np.searchsorted(e, 0.9 * e[-1]) - np.searchsorted(e, 0.01 * e[-1])) / SR * 1000
    f, p = psd(y, 1.49, 1.99, 0, n=4096)
    c = float(np.sum(f * p) / np.sum(p))
    check("a burst (alt Start 0.6): 5 .. 100 ms long, darker than white (centroid < 3 kHz), at a sound level",
          5 < dur < 100 and c < 3000 and np.max(np.abs(s)) > 0.05, "%.1f ms, centroid %.0f Hz, peak %.3f"
          % (dur, c, np.max(np.abs(s))))


def sc_breath():
    print("breath")
    au = "gkloopstart = %g\ngkdensity = 0.3\n" % knob(0.05)
    (x, _) = run("br_off", 3, au)
    (y, _) = run("br_lo", 3, au + "gkfreeze = 1\n", alts=alts(density_alt=0.35))
    (z, _) = run("br_hi", 3, au + "gkfreeze = 1\n", alts=alts(density_alt=0.65))
    a, b, c = db(rms(x, 2, 3)), db(rms(y, 2, 3)), db(rms(z, 2, 3))
    check("Freeze: Breath is a low noise (-70 .. -40 dB); off it's silent (< -80 dB); alt Density +0.3 = +18 dB "
          "(+-2)", a < -80 and -70 < b < -40 and abs((c - b) - 18) < 2, "off %.1f, on %.1f, higher %.1f dB"
          % (a, b, c))


def sc_clear():
    print("clear")
    au = "gkloopstart = %g\ngkdensity = 0.85\n" % knob(0.005) + pulses(1.5)
    al = alts(start_alt=0.3)
    (x, _) = run("cl", 6, au + steps("gkfilestate", (0, 0), (4.0, 1), (4.1, 0)), alts=al)
    (y, _) = run("cl_strike", 6, au + steps("gkfilestate", (0, 0), (4.0, 1), (4.1, 0)) +
                 "gkreset = (kt > 4.3 && kt < 4.31 ? 1 : (kt > 1.5 && kt < 1.51 ? 1 : 0))\n", alts=al)
    a = db(rms(x, 3.5, 4.0))
    b = db(rms(x, 4.11, 4.3))
    s = np.abs(seg(x, 4.1, 4.2, 0))
    gone = int(np.argmax(s < 1e-4)) / SR * 1000
    c = db(rms(y, 4.35, 4.6))
    check("File tap: self-oscillating (> -25 dB) -> silent at once (< -80 dB, gone within 10 ms of the release)",
          a > -25 and b < -80 and gone < 10, "%.1f -> %.1f dB, %.1f ms" % (a, b, gone))
    check("a strike just after the clear rings again (> -30 dB)", c > -30, "%.1f dB" % c)


def sc_damp():
    print("damp")
    au = "gkloopstart = %g\ngkdensity = 0.85\n" % knob(0.005) + pulses(1.5)
    (x, _) = run("dp", 7, au + steps("gkfilestate", (0, 0), (4.0, 1), (4.4, 0)), alts=alts(start_alt=0.3))
    a, b, c = db(rms(x, 3.5, 4.0)), db(rms(x, 4.1, 4.2)), db(rms(x, 4.3, 4.4))
    d, e = db(rms(x, 4.42, 4.5)), db(rms(x, 6.5, 7))
    # a ring time of 0.4 s: about 15 dB per 0.1 s; released after 0.4 s it isn't cleared: what's left rings up
    check("File held: the rings fall like a hand on strings (> 10 dB in the first 0.1-0.2 s, > 40 dB by 0.4 s); "
          "let go: not cleared (> -95 dB), it rings up again", a - b > 10 and a - c > 40 and d > -95 and e > a - 3,
          "%.1f -> %.1f -> %.1f -> %.1f -> %.1f dB" % (a, b, c, d, e))


def thd(x, t0, t1, f0, ch=0):
    f, p = psd(x, t0, t1, ch, n=16384)

    def pk(fr):
        return float(np.max(p[(f > fr * 0.98) & (f < fr * 1.02)]))
    return (float(10 * np.log10(sum(pk(f0 * k) for k in range(2, 11)) / pk(f0))),
            float(10 * np.log10(pk(2 * f0) / pk(f0))))


def sc_drive():
    print("drive")
    au = "gkloopstart = %g\n" % knob(0.01)
    r = {}
    for name, dv, sh in (("clean", 0, 0), ("mid", 0.5, 0), ("full", 1, 0), ("asym", 0.5, 1)):
        (x, _) = run("dr_" + name, 3, au + "gkblend = %g\n" % dv, alts=alts(window_alt=sh), wav="in_sine220.wav")
        r[name] = (thd(x, 1.5, 3, 220), db(rms(x, 1.5, 3, 0)))
    t = [r[k][0][0] for k in ("clean", "mid", "full")]
    lv = [r[k][1] for k in ("clean", "mid", "full", "asym")]
    check("Blend: harmonics rise (THD up > 10 dB each)", t[1] > t[0] + 10 and t[2] > t[1] + 5,
          "%.1f -> %.1f -> %.1f dB" % tuple(t))
    check("loudness kept (every setting within 3 dB of clean)", max(abs(v - lv[0]) for v in lv) < 3,
          ", ".join("%.1f" % v for v in lv))
    check("alt Window to asymmetric: even harmonics (2nd > 15 dB over the soft shape's)",
          r["asym"][0][1] > r["mid"][0][1] + 15, "2nd %.1f vs %.1f dB" % (r["asym"][0][1], r["mid"][0][1]))


def sc_stereo():
    print("stereo")
    au = "gkloopstart = %g\ngkloopsize = %g\ngkdensity = 0.4\n" % (knob(0.02), knob(0.03))
    (x, _) = run("st0", 3, au, alts=alts(size_alt=0), wav="in_noiseL.wav")
    (y, _) = run("st1", 3, au, alts=alts(size_alt=1), wav="in_noiseL.wav")
    sep = db(rms(x, 1.5, 3, 1)) - db(rms(x, 1.5, 3, 0))
    cor = float(np.corrcoef(seg(y, 1.5, 3, 0), seg(y, 1.5, 3, 1))[0, 1])
    check("alt Size: apart, the left input stays on the left (right > 60 dB down); blended, left = right",
          sep < -60 and cor > 0.99, "right %.1f dB, blended correlation %.3f" % (sep, cor))


def sc_mix():
    print("mix")
    au = "gkloopstart = %g\n" % knob(0.1)
    (x, _) = run("mx0", 2, au, alts=alts(blend_alt=0), wav="in_noise.wav")
    (y, _) = run("mx1", 2, au, alts=alts(blend_alt=1), wav="in_noise.wav")
    src = S.read_wav(os.path.join(OUT, "in_noise.wav"))

    def lagcorr(out, lag):
        a = out[int(1.4 * SR):int(1.9 * SR), 0]
        b = src[int(1.4 * SR) - lag:int(1.9 * SR) - lag, 0]
        return float(np.corrcoef(a, b)[0, 1])
    check("alt Blend 0 = dry (the input as it is); 1 = wet (the input 100 ms later)",
          lagcorr(x, 0) > 0.95 and lagcorr(y, 4800) > 0.9 and abs(lagcorr(y, 0)) < 0.1,
          "dry %.2f, wet %.2f at 100 ms, %.2f now" % (lagcorr(x, 0), lagcorr(y, 4800), lagcorr(y, 0)))


def env50(x):
    n = int(0.05 * SR)
    m = len(x) // n
    return db(np.sqrt(np.mean(x[:m * n].reshape(m, n, -1) ** 2, axis=(1, 2))))


def sc_level():
    print("level")
    au = ("gkloopstart = %g\ngkloopsize = %g\ngkdensity = (kt - 1) / 30\ngkoverlap = 0.3\ngkrecord = 1\n"
          "gkspeed = 0.75\ngkfreeze = 1\n" % (knob(0.004), knob(0.0067)))
    (x, _) = run("level", 31, au, alts=alts(density_alt=0.5))
    e = env50(x[int(3 * SR):])
    jumps = np.diff(e)
    pk = float(np.max(np.abs(x[SR:])))
    check("Density swept to the top (Breath, Self, coupling): no rise over 6 dB in 50 ms, peak <= 1",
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
    (x, _) = run("rough", 31, au, wav="in_noise.wav")
    s = x[2 * SR:]
    nan = int(np.isnan(s).sum())
    e = env50(np.nan_to_num(x[int(3 * SR):]))
    holes = int(np.sum((e[1:-1] < e[:-2] - 20) & (e[1:-1] < e[2:] - 20)))
    check("knobs jumping at hand speed for 30 s: bounded, no NaN, no holes (a 50 ms dip of 20 dB that comes back)",
          nan == 0 and float(np.nanmax(np.abs(s))) <= 1 and holes == 0,
          "peak %.3f, NaN %d, holes %d" % (float(np.nanmax(np.abs(s))), nan, holes))


def sc_sweep():
    print("sweep (stability, CPU)")
    auto = ("gkloopstart = frac(kt * 0.13)\ngkloopsize = frac(kt * 0.071)\ngkdensity = frac(kt * 0.05)\n"
            "gkwindow = frac(kt * 0.11)\ngkoverlap = frac(kt * 0.07)\ngkblend = frac(kt * 0.04)\n"
            "gkpitch = -0.3 + frac(kt * 0.03) * 1.6\ngkspeed = frac(kt * 0.09)\n"
            "gkrecord = (frac(kt * 0.07) > 0.5 ? 1 : 0)\ngksource = (frac(kt * 0.045) > 0.6 ? 1 : 0)\n"
            "gkfreeze = (frac(kt / 11) > 0.5 ? 1 : 0)\ngkreset = (frac(kt * 1.3) < 0.02 ? 1 : 0)\n"
            "gkfilestate = (frac(kt * 0.1) < 0.02 ? 1 : 0)\n"
            "gkloopstart_alt = frac(kt * 0.08)\ngkloopsize_alt = frac(kt * 0.06)\ngkdensity_alt = frac(kt * 0.1)\n"
            "gkwindow_alt = frac(kt * 0.12)\ngkoverlap_alt = frac(kt * 0.02)\ngkblend_alt = frac(kt * 0.033)\n")
    (x, cpu) = run("sweep", 62, auto, wav="in_noise.wav")
    s = x[SR:]
    nan = int(np.isnan(s).sum())
    check("bounded, no NaN, ran to the end (60 s of extremes)",
          nan == 0 and float(np.nanmax(np.abs(s))) <= 1.0 and len(x) > 61 * SR,
          "peak %.3f, NaN %d, %.1f s" % (float(np.nanmax(np.abs(s))), nan, len(x) / SR))
    lp = "gkspeed = 0.625\ngkdensity = 0.5\ngkloopsize = 0.6\ngkblend = 0.85\n"
    _, cpul = S.render(S.make_csd(S.LOOPER, "looper", 62, lp, sets="start_alt=0", wav="dummy.wav"),
                       os.path.join(OUT, "in_noise.wav"), "looper")
    print("  CPU for 62 s: mutual %.1f s, factory looper %.1f s (%.2fx)" % (cpu, cpul, cpu / cpul))
    check("CPU within 1.5x the factory looper", cpu < 1.5 * cpul, "%.2fx" % (cpu / cpul))


def sc_m609():
    print("m609 (Csound 6.09.1)")
    au = BASE + "gkloopstart = %g\ngkdensity = 0.8\ngkoverlap = 0.3\ngkrecord = 1\n" % knob(0.005)
    csd = S.make_csd(INSTR, "m609", 4, au + pulses(1.5), sets=alts(start_alt=0.3), wav="dummy.wav")
    out = os.path.join(OUT, "m609.wav")
    env = dict(os.environ, CS609_MEM="512", CS609_FILES=os.path.join(OUT, "dummy.wav"))
    r = subprocess.run(["node", os.path.join(ROOT, "tools", "run_csound609.js"), csd, "4", out], env=env,
                       capture_output=True, text=True, errors="replace")
    info = [ln for ln in r.stdout.splitlines() if ln.startswith("###")]
    print("  " + " / ".join(info))
    x = S.read_wav(out)
    ok = any("compileOrc returned 0" in ln for ln in info)
    check("6.09: compiles, rings (rms > 0.02), no NaN", ok and rms(x, 2, 3.9) > 0.02 and not np.isnan(x).any(),
          "rms %.3f" % rms(x, 2, 3.9))


ALL = ["echo", "ks", "zones", "growth", "coupling", "dc", "texture", "modes", "modtone", "excite", "breath", "clear",
       "damp", "drive", "stereo", "mix", "level", "rough", "sweep"]


def main():
    make_inputs()
    want = sys.argv[1:] or ALL
    for w in want:
        globals()["sc_" + w]()
    print("\n%d/%d passed" % (sum(RESULTS), len(RESULTS)))
    sys.exit(0 if all(RESULTS) else 1)


if __name__ == "__main__":
    main()
