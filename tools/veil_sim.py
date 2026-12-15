#!/usr/bin/env python3
"""Offline tests of instr/veil.instr through real Csound (WSL 6.18 + numpy), plus Csound 6.09.1 (m609).

  wsl -u andy -- python3 /mnt/c/Users/andyu/Documents/NebulaePD/tools/veil_sim.py [scenario ...]
  python tools/veil_sim.py m609

  pitch      the overtone stack on its fundamental: C2 at the click, C3 an octave up
  algos      File steps through six algorithms: each sounds, and each sounds different
  overtones  Start: the overtone stack climbs from the fundamental to high harmonics
  formant    Size: the formant moves up (swarm)
  spread     Density: one sharp line -> spread voices (overtone stack)
  crossmod   Window: FM index up (FM pair)
  vowel      Start on the choir: "a" (F1 high) -> "i" (F1 low, F2 high)
  motion     Speed: still between the clicks, drifting past them; Freeze holds it
  reset      Reset: a new setting, glided to (not a jump)
  source     Source: the input through the chain; the oscillators gone
  space      Overlap: a reverb tail after the input stops
  shimmer    Record: octave-up energy in the tail
  spacelevel Space full at its longest on all 14 algorithms: the output limiter barely works
  sweep      every control at its extremes for 60 s across both banks: bounded, no NaN; CPU vs the looper
  m609       Csound 6.09.1: compiles, sounds at C2
 bank 2 (added 2026-12-15):
  banks      File: a tap steps within the bank, a 1 s hold switches bank, each bank remembers its place
  algos2     the eight bank-2 algorithms each sound, and differ from each other and from bank 1
  knobs2     on every bank-2 algorithm, each of Start / Size / Density / Window changes the sound
  chord      chord: Start's first zone = C E G B, the fourth = F A C E (on C2)
  partials   partials: harmonic at noon, odd only fully clockwise, inharmonic fully counter-clockwise
  phase      phase scan: a near-sine at Window 0, rich at Window 1; Density holds 3/2 on its plateau
  comb       comb swarm: Window turns noise into ringing harmonics
  grains     grains: Window brings in the shifted copies (a fifth and an octave up)
  metal      metal: Density shifts the repeats off the harmonic grid
  m609b      Csound 6.09.1: bank 2's eight algorithms compile and sound
  levels     (a survey, no checks) each algorithm's level at the default knobs and with them wandering
Renders go to firmware/dist/veil_sim/.
"""
import os
import subprocess
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import stretch_sim as S   # noqa: E402
from radiate_sim import psd, band, steps, pulses, db, seg, rms   # noqa: E402

OUT = os.path.join(ROOT, "firmware", "dist", "veil_sim")
S.OUT = OUT
INSTR = os.path.join(ROOT, "instr", "veil.instr")
SR = 48000
C2 = 65.406
BASE = ("gkspeed = 0.5\ngkpitch = 0.6\ngkloopstart = 0.35\ngkloopsize = 0.45\ngkdensity = 0.35\ngkwindow = 0.15\n"
        "gkoverlap = 0\ngkblend = 1\ngkfreeze = 0\ngkrecord = 0\ngksource = 0\n")
ALTS = "start_alt=0.5 size_alt=0.5 density_alt=0.5 window_alt=0.6 overlap_alt=0.4 blend_alt=0.5 pitch_alt=0"
RESULTS = []


def check(name, ok, detail):
    RESULTS.append(ok)
    print("  %s %s: %s" % ("PASS" if ok else "FAIL", name, detail))


def make_inputs():
    os.makedirs(OUT, exist_ok=True)
    import wave
    t = np.arange(70 * SR) / SR
    burst = 0.3 * np.sin(2 * np.pi * 440 * t) * ((t > 1.2) & (t < 3.0))
    for name, sig in (("in_silence.wav", np.zeros_like(t)), ("in_sine.wav", 0.3 * np.sin(2 * np.pi * 440 * t)),
                      ("in_burst.wav", burst)):
        with wave.open(os.path.join(OUT, name), "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes((np.stack([sig, sig], 1) * 32767).astype("<i2").tobytes())
    S.write_wav(os.path.join(OUT, "dummy.wav"), np.zeros(SR), SR)


def presses(n, t0=1.2, gap=0.12):
    """n presses of File from t0 (algorithm n + 1)."""
    if n == 0:
        return ""
    return "gkfilestate = (" + " || ".join("(kt > %g && kt < %g)" % (t0 + gap * k, t0 + gap * k + 0.04)
                                           for k in range(n)) + " ? 1 : 0)\n"


def select(alg, t0=1.0):
    """File presses that reach algorithm alg (0 .. 5 bank 1, 6 .. 13 bank 2: held 1.2 s, then taps), and the time
    the last press ends. Taps act on release; a hold switches bank at 1 s."""
    if alg < 6:
        iv = [(t0 + 0.12 * k, t0 + 0.12 * k + 0.04) for k in range(alg)]
    else:
        iv = [(t0, t0 + 1.2)] + [(t0 + 1.4 + 0.12 * k, t0 + 1.44 + 0.12 * k) for k in range(alg - 6)]
    if not iv:
        return "", t0
    return ("gkfilestate = (" + " || ".join("(kt > %g && kt < %g)" % iv_ for iv_ in iv) + " ? 1 : 0)\n",
            iv[-1][1])


def run(name, secs, auto, alts=ALTS, wav="in_silence.wav"):
    csd = S.make_csd(INSTR, name, secs, BASE + auto, sets=alts, wav="dummy.wav")
    return S.render(csd, os.path.join(OUT, wav), name)


def near_peak(x, t0, t1, f0, tol=0.03):
    s = seg(x, t0, t1)
    n = 1 << 19
    sp = np.abs(np.fft.rfft(s * np.hanning(len(s)), n))
    f = np.fft.rfftfreq(n, 1 / SR)
    m = np.flatnonzero((f > f0 * (1 - tol)) & (f < f0 * (1 + tol)))
    i = m[np.argmax(sp[m])]
    a, b, c = np.log(sp[i - 1:i + 2] + 1e-20)
    return float(f[i] + 0.5 * (a - c) / (a - 2 * b + c) * (f[1] - f[0])), float(db(sp[i]))


def centroid(x, t0, t1, n=8192):
    f, p = psd(x, t0, t1, n=n)
    m = (f > 30) & (f < 14000)
    return float(np.sum(f[m] * p[m]) / np.sum(p[m]))


def sc_pitch():
    print("pitch")
    auto = presses(2) + "gkloopstart = 0\ngkdensity = 0\ngkwindow = 0\n" + steps("gkpitch", (0, 0.6), (4.5, 0.8))
    (x, _) = run("pitch", 7.5, auto)
    a = near_peak(x, 2.5, 4.4, C2)[0]
    b = near_peak(x, 5.5, 7.4, C2 * 2)[0]
    check("the overtone stack's fundamental: C2 at the click, C3 at +0.2 (within 0.3 %)",
          abs(a / C2 - 1) < 0.003 and abs(b / (2 * C2) - 1) < 0.003, "%.2f, %.2f Hz" % (a, b))


def sc_algos():
    print("algos")
    t0s = [1.5 + 2.5 * k for k in range(6)]
    auto = "gkfilestate = (" + " || ".join("(kt > %g && kt < %g)" % (t + 2.5, t + 2.54) for t in t0s[:-1]) + " ? 1 : 0)\n"
    (x, _) = run("algos", 17, auto)
    lv, sp = [], []
    for t in t0s:
        a = t + 0.9
        lv.append(rms(x, a, a + 1.5))
        f, p = psd(x, a, a + 1.5)
        m = (f > 30) & (f < 8000)
        q = np.log10(p[m] + 1e-12)
        sp.append(q - q.mean())
    d = min(np.sqrt(np.mean((sp[i] - sp[j]) ** 2)) for i in range(6) for j in range(i + 1, 6))
    check("all six sound (rms > 0.03)", min(lv) > 0.03, " ".join("%.3f" % v for v in lv))
    check("and differ (the closest pair's spectra > 0.3 decades apart, rms)", d > 0.3, "%.2f" % d)


def sc_overtones():
    print("overtones")
    auto = presses(2) + "gkdensity = 0\ngkwindow = 0\n" + steps("gkloopstart", (0, 0), (4.5, 1))
    (x, _) = run("overtones", 7.5, auto)
    a, b = centroid(x, 2.5, 4.4), centroid(x, 5.5, 7.4)
    check("Start: the stack climbs (centroid x3)", b > 3 * a, "%.0f -> %.0f Hz" % (a, b))


def sc_formant():
    print("formant")
    (x, _) = run("formant", 7.5, "gkdensity = 0\n" + steps("gkloopsize", (0, 0), (4, 1)))
    a, b = centroid(x, 2, 3.9), centroid(x, 5, 7.4)
    check("Size: the formant up (swarm centroid x1.5)", b > 1.5 * a, "%.0f -> %.0f Hz" % (a, b))


def sharpness(x, t0, t1, f0):
    f, p = psd(x, t0, t1, n=1 << 16)
    near = band(f, p, f0 - 0.6, f0 + 0.6)
    wide = band(f, p, f0 * 0.97, f0 * 1.03)
    return float(10 * np.log10(near / wide))


def sc_spread():
    print("spread")
    auto = presses(2) + "gkloopstart = 0\ngkwindow = 0\n" + steps("gkdensity", (0, 0), (4.5, 1))
    (x, _) = run("spread", 8, auto)
    a, b = sharpness(x, 2.5, 4.4, C2), sharpness(x, 5.6, 7.9, C2)
    check("Density: one sharp line -> spread voices (energy at the exact note falls > 3 dB against nearby)",
          a - b > 3, "%+.1f -> %+.1f dB" % (a, b))


def hi(x, t0, t1, lo=1000):
    f, p = psd(x, t0, t1)
    m = (f > 30) & (f < 14000)
    return float(10 * np.log10(np.sum(p[m & (f > lo)]) / np.sum(p[m])))


def sc_crossmod():
    print("crossmod")
    auto = presses(3) + "gkloopstart = 0.3\ngkloopsize = 1\n" + steps("gkwindow", (0, 0), (4.5, 1))
    (x, _) = run("crossmod", 7.5, auto)
    a, b = hi(x, 2.5, 4.4), hi(x, 5.5, 7.4)
    check("Window: the FM index up (energy over 1 kHz > 8 dB more)", b - a > 8, "%+.1f -> %+.1f dB" % (a, b))


def sc_vowel():
    print("vowel")
    auto = presses(1) + "gkloopsize = 0.5\ngkdensity = 0\ngkwindow = 0\n" + steps("gkloopstart", (0, 0), (4.5, 0.5))
    (x, _) = run("vowel", 7.5, auto)
    f, p = psd(x, 2.5, 4.4)
    a1, a2 = band(f, p, 700, 900), band(f, p, 2100, 2500)
    f, p = psd(x, 5.5, 7.4)
    i1, i2 = band(f, p, 700, 900), band(f, p, 2100, 2500)
    d = 10 * np.log10(a1 / a2) - 10 * np.log10(i1 / i2)
    check('Start on the choir: "a" -> "i" (800 Hz against 2.3 kHz swings > 15 dB)', d > 15, "%+.1f dB" % d)


def sc_motion():
    print("motion")
    # (Density 0: with the voices spread, the swarm beats by itself, which is movement too)
    # Freeze is checked where it acts: the four values the knobs see (logged at 14 s and 17.5 s, both frozen;
    # the sound itself may still beat, because the drift can leave the voices spread)
    log = os.path.join(OUT, "motion_log.txt")
    if os.path.exists(log):
        os.remove(log)
    auto = ("gkdensity = 0\n" + steps("gkspeed", (0, 0.5), (5, 0.95)) + "gkfreeze = (kt > 13 ? 1 : 0)\n" +
            "if (kt > 14 && kt < 14.001) || (kt > 17.5 && kt < 17.501) then\n"
            '    fprintks "motion_log.txt", "%f %f %f %f\\n", gkT, gkF, gkS, gkX\nendif\n')
    (x, _) = run("motion", 18, auto)
    st = [np.std(np.log2([centroid(x, a, a + 0.25, n=4096) for a in np.arange(t0, t0 + 3.5, 0.25)]))
          for t0 in (1.3, 9)]
    check("between the clicks: still (centroid sd < 0.04 octave)", st[0] < 0.04, "%.3f" % st[0])
    check("past the click: drifting (> 0.1 octave)", st[1] > 0.1, "%.3f" % st[1])
    rows = [list(map(float, ln.split())) for ln in open(log) if ln.strip()]
    moved = max(abs(a - b) for a, b in zip(rows[0], rows[-1]))
    check("Freeze: overtones, formant, spread and cross-mod held (change < 0.001 over 3.5 s)",
          len(rows) >= 2 and moved < 0.001, "%d log rows, largest change %.5f" % (len(rows), moved))


def sc_reset():
    print("reset")
    auto = "gkreset = (kt > 4 && kt < 4.02 ? 1 : 0)\n"
    (x, _) = run("reset", 9, auto, alts=ALTS.replace("density_alt=0.5", "density_alt=1"))
    a = centroid(x, 2, 3.9)
    m = centroid(x, 4.05, 4.3, n=4096)
    b = centroid(x, 7, 8.9)
    ch = abs(np.log2(b / a))
    part = abs(np.log2(m / a)) / max(ch, 1e-9)
    check("Reset: a new setting (centroid moves > 0.15 octave), glided (the first 0.25 s < 60 % of the way)",
          ch > 0.15 and part < 0.6, "%.0f -> %.0f Hz (%.2f octave), %.0f %% after 0.25 s" % (a, b, ch, 100 * part))


def sc_source():
    print("source")
    auto = "gksource = (kt > 4.5 ? 1 : 0)\ngkloopsize = 0.5\ngkwindow = 0\ngkloopstart = 0.1\n"
    (x, _) = run("source", 8, auto, wav="in_sine.wav")
    a440, ac2 = near_peak(x, 2.5, 4.4, 440)[1], near_peak(x, 2.5, 4.4, C2, tol=0.02)[1]
    b440, bc2 = near_peak(x, 6, 7.9, 440)[1], near_peak(x, 6, 7.9, C2, tol=0.02)[1]
    check("Source: the input through the chain (440 Hz up > 30 dB), the oscillators gone (C2 down > 30 dB)",
          b440 - a440 > 30 and ac2 - bc2 > 30, "440 %+.1f dB, C2 %+.1f dB" % (b440 - a440, bc2 - ac2))


def sc_spacelevel():
    """The owner (2026-11-16): Space cranked sounded distorted. It drove the output limiter (18 % of samples squashed
    on the louder algorithms). Space full and its longest size, on every algorithm: under 2 % squashed by > 1 dB."""
    print("spacelevel")
    alts = ALTS.replace("window_alt=0.6", "window_alt=1")
    worst = []
    for alg in range(14):
        au, te = select(alg)
        (x, _) = run("splev%d" % alg, te + 8, "gkoverlap = 1\n" + au, alts=alts)
        pre = np.arctanh(np.clip(seg(x, te + 4, te + 8), -0.999999, 0.999999))    # (the output limiter is tanh)
        worst.append(100 * float(np.mean(np.abs(pre) > 0.5)))
    check("Space full at its longest, all 14 algorithms: the output limiter barely works (< 2 % squashed > 1 dB)",
          max(worst) < 2, " ".join("%.1f" % w for w in worst) + " %")


def sc_space():
    print("space")
    auto = "gksource = 1\ngkwindow = 0\n"
    (x, _) = run("space0", 6, auto, wav="in_burst.wav")
    (y, _) = run("space1", 6, auto + "gkoverlap = 1\n", wav="in_burst.wav")
    a, b = db(rms(x, 3.5, 4.0)), db(rms(y, 3.5, 4.0))
    check("Overlap: a tail after the input stops (> 30 dB over none, 0.5-1 s later)", b - a > 30,
          "%.1f -> %.1f dB" % (a, b))


def sc_shimmer():
    print("shimmer")
    auto = "gksource = 1\ngkwindow = 0\ngkloopstart = 0\ngkoverlap = 0.8\n"
    (x, _) = run("shim0", 7, auto, wav="in_burst.wav")
    (y, _) = run("shim1", 7, auto + "gkrecord = 1\n", wav="in_burst.wav")

    def up(z):
        f, p = psd(z, 3.5, 5.5)
        return 10 * np.log10((band(f, p, 860, 900) + band(f, p, 1740, 1780)) / band(f, p, 420, 460))
    a, b = up(x), up(y)
    check("Record: octave-up energy in the tail (880 + 1760 Hz against 440: > 10 dB more)", b - a > 10,
          "%+.1f -> %+.1f dB" % (a, b))
    # the owner's report (2026-11-16): shimmer on with the drone playing crackled, then went silent (the loop ran
    # away to a full-scale DC). Everything at its most: it must stay alive and below the ceiling
    auto = "gkoverlap = 1\ngkrecord = (kt > 2 ? 1 : 0)\n"
    (z, _) = run("shim_max", 30, auto, alts=ALTS.replace("window_alt=0.6", "window_alt=1").replace(
        "overlap_alt=0.4", "overlap_alt=1"))
    s = seg(z, 20, 30)
    pk, mv = float(np.max(np.abs(s))), float(np.std(np.diff(s)))
    check("Record at its most, with the drone, for 30 s: no runaway (peak < 0.98, still moving, no NaN)",
          pk < 0.98 and mv > 1e-3 and not np.isnan(z).any(), "peak %.3f, movement %.4f" % (pk, mv))


def sc_sweep():
    print("sweep (stability, CPU)")
    auto = ("gkloopsize = frac(kt * 0.13)\ngkdensity = frac(kt * 0.17)\ngkwindow = frac(kt * 0.11)\n"
            "gkoverlap = frac(kt * 0.07)\ngkloopstart = frac(kt * 0.3)\ngkpitch = -0.3 + frac(kt * 0.05) * 1.6\n"
            "gkspeed = frac(kt * 0.09)\ngkrecord = (frac(kt / 15) > 0.5 ? 1 : 0)\ngksource = (frac(kt / 13) > 0.8 ? 1 : 0)\n"
            "gkfreeze = (frac(kt / 7) > 0.7 ? 1 : 0)\ngkreset = (frac(kt * 0.5) < 0.02 ? 1 : 0)\n"
            "gkfilestate = (frac(kt * 0.25) < 0.02 || (frac(kt / 20) > 0.4 && frac(kt / 20) < 0.47) ? 1 : 0)\n"
            "gkloopstart_alt = frac(kt * 0.05)\ngkloopsize_alt = frac(kt * 0.06)\ngkdensity_alt = frac(kt * 0.04)\n"
            "gkwindow_alt = frac(kt * 0.08)\ngkoverlap_alt = frac(kt * 0.03)\ngkblend_alt = frac(kt * 0.02)\n")
    (x, cpu) = run("sweep", 62, auto, wav="in_sine.wav")
    s = x[SR:]
    nan = int(np.isnan(s).sum())
    check("bounded, no NaN (60 s of extremes, every algorithm)", nan == 0 and float(np.nanmax(np.abs(s))) <= 1.0,
          "peak %.3f, NaN %d" % (float(np.nanmax(np.abs(s))), nan))
    lp = "gkspeed = 0.625\ngkdensity = 0.5\ngkloopsize = 0.6\ngkblend = 0.85\n"
    _, cpul = S.render(S.make_csd(S.LOOPER, "looper", 62, lp, sets="start_alt=0", wav="dummy.wav"),
                       os.path.join(OUT, "in_sine.wav"), "looper")
    print("  CPU for 62 s: veil %.1f s, factory looper %.1f s (%.2fx)" % (cpu, cpul, cpu / cpul))
    check("CPU within 1.2x the factory looper", cpu < 1.2 * cpul, "%.2fx" % (cpu / cpul))


def sc_m609():
    print("m609 (Csound 6.09.1)")
    csd = S.make_csd(INSTR, "m609", 6, BASE + presses(2) + "gkloopstart = 0\ngkdensity = 0\ngkwindow = 0\n",
                     sets=ALTS, wav="dummy.wav")
    out = os.path.join(OUT, "m609.wav")
    env = dict(os.environ, CS609_MEM="512", CS609_FILES=os.path.join(OUT, "dummy.wav"))
    r = subprocess.run(["node", os.path.join(ROOT, "tools", "run_csound609.js"), csd, "6", out], env=env,
                       capture_output=True, text=True, errors="replace")
    info = [ln for ln in r.stdout.splitlines() if ln.startswith("###")]
    print("  " + " / ".join(info))
    x = S.read_wav(out)
    ok = any("compileOrc returned 0" in ln for ln in info)
    f = near_peak(x, 3, 5.9, C2)[0]
    check("6.09: compiles, the overtone stack at C2 (within 0.3 %)",
          ok and abs(f / C2 - 1) < 0.003 and not np.isnan(x).any(), "%.2f Hz, rms %.3f" % (f, rms(x, 3, 5.9)))


def sc_banks():
    """File: taps act on release within the bank; a 1 s hold switches bank; each bank keeps its place."""
    print("banks")
    log = os.path.join(OUT, "banks_log.txt")
    if os.path.exists(log):
        os.remove(log)
    # (press start, press end): tap, tap, hold, tap, hold, hold, then seven taps (bank 2 wraps round to its first)
    pr = [(1.0, 1.05), (1.3, 1.35), (2.0, 3.3), (4.0, 4.05), (5.0, 6.2), (7.0, 8.2)]
    pr += [(9.0 + 0.2 * k, 9.05 + 0.2 * k) for k in range(7)]
    marks = [0.9, 1.2, 1.5, 2.9, 3.6, 4.5, 5.9, 6.6, 7.9, 8.6, 11.0]
    want = [0, 1, 2, 2, 6, 7, 7, 2, 2, 7, 6]
    auto = ("gkfilestate = (" + " || ".join("(kt > %g && kt < %g)" % p for p in pr) + " ? 1 : 0)\n" +
            "kpt init 0\n"
            "if " + " || ".join("(kt >= %g && kpt < %g)" % (m, m) for m in marks) + " then\n"
            '    fprintks "banks_log.txt", "%d\\n", gkAlg\nendif\nkpt = kt\n')
    run("banks", 11.5, auto)
    got = [int(float(ln)) for ln in open(log) if ln.strip()]
    check("taps step within a bank (on release), a 1 s hold switches bank (not before), each bank remembers its "
          "place, bank 2 wraps after 8", got == want, "got %s, want %s" % (got, want))


def spectra(x, ts, dur=1.5, lo=30, hi=8000):
    out = []
    for a in ts:
        f, p = psd(x, a, a + dur)
        m = (f > lo) & (f < hi)
        q = np.log10(p[m] + 1e-12)
        out.append(q - q.mean())
    return out


def dist(a, b):
    return float(np.sqrt(np.mean((a - b) ** 2)))


def sc_algos2():
    print("algos2")
    # bank 1 at its defaults (for the comparison), then bank 2: a hold, then a tap every 2.5 s
    au1 = "gkfilestate = (" + " || ".join("(kt > %g && kt < %g)" % (1.5 + 2.5 * k, 1.54 + 2.5 * k)
                                          for k in range(5)) + " ? 1 : 0)\n"
    (x1, _) = run("algos2a", 15, au1)
    s1 = spectra(x1, [0.9 + 2.5 * k + 0.3 for k in range(6)])
    pr = [(1.0, 2.2)] + [(4.0 + 2.5 * k, 4.04 + 2.5 * k) for k in range(7)]
    au = "gkfilestate = (" + " || ".join("(kt > %g && kt < %g)" % p for p in pr) + " ? 1 : 0)\n"
    (x, _) = run("algos2", 22.5, au)
    ts = [2.6] + [4.04 + 2.5 * k + 0.6 for k in range(7)]
    lv = [rms(x, a, a + 1.5) for a in ts]
    s2 = spectra(x, ts)
    d2 = min(dist(s2[i], s2[j]) for i in range(8) for j in range(i + 1, 8))
    d12 = min(dist(a, b) for a in s2 for b in s1)
    check("bank 2: all eight sound (rms > 0.03)", min(lv) > 0.03, " ".join("%.3f" % v for v in lv))
    check("and differ from each other (the closest pair > 0.3 decades rms)", d2 > 0.3, "%.2f" % d2)
    check("and from bank 1's six (> 0.3)", d12 > 0.3, "%.2f" % d12)


KNOBS = (("Start", "gkloopstart"), ("Size", "gkloopsize"), ("Density", "gkdensity"), ("Window", "gkwindow"))
NAMES2 = ("chord", "partials", "phase scan", "drive", "comb swarm", "grains", "dispersor", "metal")


def sc_knobs2():
    print("knobs2")
    worst = []
    for k in range(8):
        au, te = select(6 + k)
        t = te + 1.0
        seq = []
        for _, var in KNOBS:
            seq.append((var, t, t + 2.5))
            t += 5
        lines = []
        for var, a, b in seq:
            lines.append("%s = (kt < %g ? 0.35 : (kt < %g ? 0.08 : (kt < %g ? 0.92 : 0.35)))\n" % (var, a, b, b + 2.5))
        (x, _) = run("knobs2_%d" % k, t + 0.5, au + "".join(lines))
        ds = []
        for var, a, b in seq:
            lo, hi = spectra(x, [a + 1.0, b + 1.0], dur=1.4)
            ds.append(dist(lo, hi))
        worst.append(min(ds))
        print("    %-10s " % NAMES2[k] + "  ".join("%s %.2f" % (n, d) for (n, _), d in zip(KNOBS, ds)))
    check("every knob changes every bank-2 algorithm (spectra low vs high > 0.12 decades rms)", min(worst) > 0.12,
          "smallest %.2f" % min(worst))


def peaks_at(x, t0, t1, fs, tol=0.006):
    """each frequency in fs: (found peak, its level in dB over the median level between 30 Hz and 2 kHz)"""
    s = seg(x, t0, t1)
    n = 1 << 19
    sp = np.abs(np.fft.rfft(s * np.hanning(len(s)), n))
    f = np.fft.rfftfreq(n, 1 / SR)
    floor = np.median(sp[(f > 30) & (f < 2000)])
    out = []
    for f0 in fs:
        m = np.flatnonzero((f > f0 * (1 - tol)) & (f < f0 * (1 + tol)))
        i = m[np.argmax(sp[m])]
        out.append((float(f[i]), float(20 * np.log10(sp[i] / floor))))
    return out


def sc_chord():
    print("chord")
    au, te = select(6)
    auto = au + "gkwindow = 0\ngkdensity = 0\ngkloopsize = 0.5\n" + steps("gkloopstart", (0, 0.5 / 7), (te + 3, 3.5 / 7))
    (x, _) = run("chord", te + 6, auto)
    semis = lambda ns: [C2 * 2 ** (n / 12) for n in ns]   # noqa: E731
    for name, a, ns in (("I = C E G B", te + 0.8, (0, 4, 7, 11)), ("IV = F A C E", te + 3.8, (5, 9, 12, 16))):
        pk = peaks_at(x, a, a + 2.0, semis(ns))
        ok = all(abs(p / q - 1) < 0.003 and lvl > 30 for (p, lvl), q in zip(pk, semis(ns)))
        check("Start: chord " + name + " (each within 0.3 %, > 30 dB over the floor)", ok,
              ", ".join("%.1f Hz %+.0f dB" % p for p in pk))


def harm_levels(x, t0, t1, f0, n):
    f, p = psd(x, t0, t1, n=1 << 16)
    return [10 * np.log10(band(f, p, f0 * k * 0.99, f0 * k * 1.01) + 1e-20) for k in range(1, n + 1)]


def sc_partials():
    print("partials")
    au, te = select(7)
    auto = (au + "gkwindow = 0\ngkloopstart = 0.25\ngkloopsize = 0.6\n" +
            steps("gkdensity", (0, 0.5), (te + 3, 1), (te + 6, 0)))
    (x, _) = run("partials", te + 9, auto)
    h = harm_levels(x, te + 1, te + 2.9, C2, 8)
    o = harm_levels(x, te + 4, te + 5.9, C2, 8)
    ev = lambda v: 10 * np.log10(sum(10 ** (v[k] / 10) for k in (1, 3, 5, 7)))   # noqa: E731
    od = lambda v: 10 * np.log10(sum(10 ** (v[k] / 10) for k in (2, 4, 6)))       # noqa: E731
    d = (od(o) - ev(o)) - (od(h) - ev(h))
    check("Density fully clockwise: the even partials fade (odd against even > 20 dB more than at noon)", d > 20,
          "%+.1f dB" % d)
    a, b = peakiness(x, te + 1, te + 2.9, C2, n=8), peakiness(x, te + 7, te + 8.9, C2, n=8)
    check("Density fully counter-clockwise: inharmonic (on the harmonics against between them: > 15 dB less than "
          "at noon)", a - b > 15, "%+.1f -> %+.1f dB" % (a, b))


def sc_phase():
    print("phase")
    au, te = select(8)
    auto = (au + "gkloopstart = 0\ngkloopsize = 1\ngkdensity = 0\n" +
            steps("gkwindow", (0, 0), (te + 3, 1)) + steps("gkdensity", (0, 0), (te + 6, 600 / 1024.0)))
    (x, _) = run("phase", te + 9, auto)
    a = harm_levels(x, te + 1, te + 2.9, C2, 6)
    b = harm_levels(x, te + 4, te + 5.9, C2, 6)
    lo = a[0] - 10 * np.log10(sum(10 ** (v / 10) for v in a[1:]))
    hi = b[0] - 10 * np.log10(sum(10 ** (v / 10) for v in b[1:]))
    check("Window 0: a near-sine (harmonics 2-6 > 20 dB under the fundamental); Window 1: rich (within 10 dB)",
          lo > 20 and hi < 10, "%.1f dB, %.1f dB" % (lo, hi))
    a = peaks_at(x, te + 4, te + 5.9, [C2 * 1.5], tol=0.01)[0]
    b = peaks_at(x, te + 7, te + 8.9, [C2 * 1.5], tol=0.01)[0]
    check("Density on its 3/2 plateau: a line at exactly 1.5x the note (within 0.1 %, > 20 dB over the unison "
          "setting's level there)", abs(b[0] / (1.5 * C2) - 1) < 0.001 and b[1] - a[1] > 20,
          "%.2f Hz, %+.0f dB" % (b[0], b[1] - a[1]))


def peakiness(x, t0, t1, f0, n=6):
    f, p = psd(x, t0, t1, n=1 << 16)
    on = sum(band(f, p, f0 * k * 0.99, f0 * k * 1.01) for k in range(1, n + 1))
    off = sum(band(f, p, f0 * (k + 0.3), f0 * (k + 0.7)) for k in range(1, n))
    return 10 * np.log10(on / off)


def sc_comb():
    print("comb")
    au, te = select(10)
    auto = au + "gkdensity = 0\ngkloopstart = 0.1\n" + steps("gkwindow", (0, 0), (te + 3, 1))
    (x, _) = run("comb", te + 6, auto)
    a, b = peakiness(x, te + 1, te + 2.9, C2), peakiness(x, te + 4, te + 5.9, C2)
    check("Window: noise -> ringing harmonics (on the harmonics against between them: > 10 dB more)", b - a > 10,
          "%+.1f -> %+.1f dB" % (a, b))


def sc_grains():
    print("grains")
    au, te = select(11)
    auto = au + "gkloopstart = 0\ngkdensity = 0\ngkloopsize = 0.5\n" + steps("gkwindow", (0, 0), (te + 3, 0.8))
    (x, _) = run("grains", te + 7, auto)

    def shifted(t0):
        f, p = psd(x, t0, t0 + 1.9, n=1 << 16)
        new = band(f, p, C2 * 0.74, C2 * 0.76) + band(f, p, C2 * 1.49, C2 * 1.51)
        return 10 * np.log10(new / band(f, p, C2 * 0.99, C2 * 1.01))
    a, b = shifted(te + 1), shifted(te + 4.5)
    check("Window: the grains' fifth-up copies (0.75x and 1.5x the note, against the note) > 20 dB more", b - a > 20,
          "%+.1f -> %+.1f dB" % (a, b))


def sc_metal():
    print("metal")
    au, te = select(13)
    auto = au + "gkloopstart = 0\ngkwindow = 0.7\n" + steps("gkdensity", (0, 0), (te + 3, 1))
    (x, _) = run("metal", te + 6, auto)
    a, b = peakiness(x, te + 1, te + 2.9, C2), peakiness(x, te + 4, te + 5.9, C2)
    check("Density: the repeats shift off the harmonic grid (on against off the harmonics: > 10 dB less)",
          a - b > 10, "%+.1f -> %+.1f dB" % (a, b))


def sc_m609b():
    print("m609b (Csound 6.09.1, bank 2)")
    pr = [(0.5, 1.7)] + [(3.5 + 2 * k, 3.54 + 2 * k) for k in range(7)]
    auto = BASE + "gkfilestate = (" + " || ".join("(kt > %g && kt < %g)" % p for p in pr) + " ? 1 : 0)\n"
    secs = 18
    csd = S.make_csd(INSTR, "m609b", secs, auto, sets=ALTS, wav="dummy.wav")
    out = os.path.join(OUT, "m609b.wav")
    env = dict(os.environ, CS609_MEM="512", CS609_FILES=os.path.join(OUT, "dummy.wav"))
    r = subprocess.run(["node", os.path.join(ROOT, "tools", "run_csound609.js"), csd, str(secs), out], env=env,
                       capture_output=True, text=True, errors="replace")
    info = [ln for ln in r.stdout.splitlines() if ln.startswith("###")]
    print("  " + " / ".join(info))
    x = S.read_wav(out)
    ok = any("compileOrc returned 0" in ln for ln in info)
    ts = [2.2] + [3.54 + 2 * k + 0.6 for k in range(7)]
    lv = [rms(x, a, a + 1.2) for a in ts]
    check("6.09: compiles, all eight bank-2 algorithms sound (rms > 0.02), no NaN",
          ok and min(lv) > 0.02 and not np.isnan(x).any(), " ".join("%.3f" % v for v in lv))


def sc_levels():
    """(a survey, no checks) each algorithm's rms and peak at the default knobs"""
    print("levels")
    for alg in range(14):
        au, te = select(alg)
        (x, _) = run("lev%d" % alg, te + 3.5, au)
        print("  alg %2d: rms %.3f peak %.3f, centroid %.0f Hz" % (alg, rms(x, te + 1.5, te + 3.4),
              float(np.max(np.abs(seg(x, te + 1.5, te + 3.4)))), centroid(x, te + 1.5, te + 3.4)))
    # the knobs wandering (slowly, all four, 40 s): the level's median and spread per algorithm
    wand = ("gkloopstart = 0.5 + 0.5 * sin(kt * 0.37)\ngkloopsize = 0.5 + 0.5 * sin(kt * 0.23 + 1)\n"
            "gkdensity = 0.5 + 0.5 * sin(kt * 0.29 + 2)\ngkwindow = 0.5 + 0.5 * sin(kt * 0.19 + 3)\n")
    for alg in range(14):
        au, te = select(alg)
        (x, _) = run("levw%d" % alg, te + 41, au + wand)
        r = [rms(x, a, a + 1) for a in np.arange(te + 1.5, te + 40, 1.0)]
        print("  alg %2d wandering: rms median %.3f (10-90 %%: %.3f .. %.3f), peak %.3f" % (
            alg, np.median(r), np.percentile(r, 10), np.percentile(r, 90), float(np.max(np.abs(seg(x, te + 1.5, te + 40))))))


def main():
    make_inputs()
    want = sys.argv[1:] or ["pitch", "algos", "overtones", "formant", "spread", "crossmod", "vowel", "motion",
                            "reset", "source", "space", "spacelevel", "shimmer", "sweep",
                            "banks", "algos2", "knobs2", "chord", "partials", "phase", "comb", "grains", "metal"]
    for w in want:
        globals()["sc_" + w]()
    print("\n%d/%d passed" % (sum(RESULTS), len(RESULTS)))
    sys.exit(0 if all(RESULTS) else 1)


if __name__ == "__main__":
    main()
