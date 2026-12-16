#!/usr/bin/env python3
"""Offline tests of instr/tabla.instr through real Csound (WSL 6.18 + numpy), plus Csound 6.09.1 (m609, from
Windows Python) and the module's own Csound 6.11 under qemu (m611: memory safety, a long run).
  wsl -u andy -- python3 /mnt/c/Users/andyu/Documents/NebulaePD/tools/tabla_sim.py [scenario ...]
  python tools/tabla_sim.py m609
The instrument prints a line per beat in the tests (giLog = 1): TBL <abs+1> <abs> <beat> <taal> <fill> <tihai>.
  theka    free-running at Speed's tempo: teental's 16 beats, a stroke on each, sam every 16; khali (beats 9-12)
           has no open bayan
  tuning   a Na stroke's partials on C#3's harmonics (the syahi); Pitch + 0.2 = an octave up
  clock    Reset pulses: a beat on each, the tempo follows; a pause, then pulses = sam
  taals    File: the next taal from the next sam (16 -> 10 -> 7 -> 12 -> 8 -> 6 beats a cycle)
  fills    Start up: fills (more strokes a beat); Density: 2 -> 4 strokes a beat; Freeze: the plan repeats
  tihai    Record: a tihai whose last stroke is the sam; the theka resumes after
  tosam    Source: back to sam
  sound    Size bends the bayan (Ge swoops up); Overlap dries the ring; closed strokes choke the dayan
  sweep    every knob moving: bounded, no NaN; CPU against the factory granular looper
Renders go to firmware/dist/tabla_sim/.
"""
import os
import re
import subprocess
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import stretch_sim as S   # noqa: E402

OUT = os.path.join(ROOT, "firmware", "dist", "tabla_sim")
S.OUT = OUT
INSTR = os.path.join(ROOT, "instr", "tabla.instr")
SR = 48000
BASE = ("gkspeed = 0.5\ngkloopstart = 0\ngkloopsize = 0.4\ngkdensity = 0.3\ngkwindow = 0.5\ngkoverlap = 0.4\n"
        "gkblend = 0\ngkpitch = 0.6\ngkfreeze = 0\ngkrecord = 0\ngksource = 0\ngkreset = 0\ngkfilestate = 0\n")
ALTS = "start_alt=0 size_alt=0 density_alt=0 window_alt=0 overlap_alt=0 blend_alt=0 pitch_alt=0"
RESULTS = []
BEAT = 60 / (40 * 6 ** 0.5)          # Speed 0.5: 97.98 BPM


def check(name, ok, detail):
    RESULTS.append(ok)
    print("  %s %s: %s" % ("PASS" if ok else "FAIL", name, detail))


def pulses(ts, name="gkreset"):
    return name + " = (" + " || ".join("(kt > %g && kt < %g)" % (t, t + 0.01) for t in ts) + " ? 1 : 0)\n"


def make_inputs():
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, "silence.wav")
    if not os.path.exists(p):
        S.write_wav(p, np.zeros(SR * 130, dtype=np.float32), SR)
    d = os.path.join(OUT, "dummy.wav")
    if not os.path.exists(d):
        S.write_wav(d, np.zeros(SR, dtype=np.float32), SR)


def run(name, secs, auto, alts=ALTS, log=True):
    csd = S.make_csd(INSTR, name, secs, BASE + auto, sets=alts, wav="dummy.wav")
    s = open(csd).read()
    if log:
        s = s.replace("giLog init 0", "giLog init 1")
    # end at secs: the strokes are scheduled events, which keep Csound running past the score's end (a first
    # run went on for two hours); instr 99 sends the end, and a timeout guards anyway
    s = s.replace("</CsInstruments>", 'instr 99\nevent_i "e", 0, 0\nendin\n</CsInstruments>')
    s = s.replace("</CsScore>", "i 99 %g 0.01\n</CsScore>" % secs)
    open(csd, "w").write(s)
    tmp = "/tmp/tabla_sim" if os.path.isdir("/tmp") else OUT      # renders on the Linux side: /mnt/c is slow
    os.makedirs(tmp, exist_ok=True)
    sil = os.path.join(tmp, "silence.wav")
    if not os.path.exists(sil):
        S.write_wav(sil, np.zeros(SR * 130, dtype=np.float32), SR)
    out = os.path.join(tmp, name + ".wav")
    r = subprocess.run(["timeout", str(int(secs * 3 + 60)), "csound", "-d", "-W", "-f", "-i", sil, "-o", out, csd],
                       capture_output=True, text=True, cwd=OUT)
    txt = r.stdout + r.stderr
    errs = [ln for ln in txt.splitlines() if ("error" in ln.lower() and "0 errors" not in ln) or "INIT ERROR" in ln
            or "PERF ERROR" in ln]
    if r.returncode != 0 or errs:
        print("\n".join(txt.splitlines()[-30:]))
        raise SystemExit("%s: csound exit %d %s" % (name, r.returncode, errs[:5]))
    beats = [tuple(int(v) for v in m.groups()) for m in re.finditer(r"TBL (\d+) (\d+) (\d+) (\d+) (\d+)", txt)]
    x = S.read_wav(out)
    return x, beats, txt


def seg(x, t0, t1):
    s = x[int(t0 * SR):int(t1 * SR)]
    return s.mean(axis=1)


def rms(x, t0, t1):
    s = seg(x, t0, t1)
    return float(np.sqrt(np.mean(s ** 2))) if len(s) else 0.0


def onsets(x, t0, t1, thr=6.0):
    """Strokes: jumps in the 1.5-8 kHz band (the fingers' click)."""
    s = seg(x, t0, t1)
    S_ = np.fft.rfft(s)
    f = np.fft.rfftfreq(len(s), 1 / SR)
    S_[(f < 1500) | (f > 8000)] = 0
    s = np.fft.irfft(S_, len(s))
    w = int(0.004 * SR)
    e = np.sqrt(np.convolve(s ** 2, np.ones(w) / w, "valid")[::w])
    out = []
    for i in range(3, len(e)):
        if e[i] > thr * min(e[i - 3:i]) + 1e-6 and e[i] > 0.02 * e.max():
            t = t0 + i * 0.004
            if not out or t - out[-1] > 0.035:
                out.append(t)
    return out


def band(x, t0, t1, lo, hi):
    s = seg(x, t0, t1)
    sp = np.abs(np.fft.rfft(s * np.hanning(len(s)))) ** 2
    f = np.fft.rfftfreq(len(s), 1 / SR)
    return float(sp[(f >= lo) & (f < hi)].sum())


def peaks(x, t0, t1, lo, hi, n=5):
    s = seg(x, t0, t1)
    N = 1 << 18
    sp = np.abs(np.fft.rfft(s * np.hanning(len(s)), N))
    f = np.fft.rfftfreq(N, 1 / SR)
    m = (f > lo) & (f < hi)
    idx = np.flatnonzero(m)
    loc = [i for i in idx[1:-1] if sp[i] > sp[i - 1] and sp[i] >= sp[i + 1]]
    loc = sorted(loc, key=lambda i: -sp[i])[:n]
    return sorted(float(f[i]) for i in loc)


def beat_time(beats, k):
    """The time of beat k (abs index), from the free-running start (1 s) and the beat period."""
    return 1.0 + k * BEAT


def sc_theka():
    print("theka")
    x, b, _ = run("theka", 1 + 16 * BEAT * 2 + 0.5, "")
    idx = [v[1] for v in b]
    check("free-running: a beat at Speed's tempo, teental's 16 counted round (sam every 16)",
          idx[:32] == list(range(16)) * 2 and all(v[2] == 0 for v in b), "%s" % idx[:20])
    on = onsets(x, 0.9, 0.95 + 16 * BEAT)
    dev = [min(abs(o - beat_time(b, k)) for o in on) for k in range(16)] if on else [9]
    check("one stroke on each beat (variation 0), on time", len(on) == 16 and max(dev) < 0.012,
          "%d strokes, worst %.1f ms" % (len(on), 1000 * max(dev)))
    tali = band(x, 1.0, 1.0 + 8 * BEAT, 60, 160) / 8
    khali = band(x, 1.0 + 8 * BEAT, 1.0 + 12 * BEAT, 60, 160) / 4
    check("khali (beats 9-12): no open bayan (its 60-160 Hz energy far below the tali's)", khali < 0.1 * tali,
          "%.1f dB" % (10 * np.log10(khali / tali + 1e-20)))
    pk = float(np.abs(x).max())
    check("level: peak under 0.95, strokes audible", pk <= 0.951 and rms(x, 1, 1 + 16 * BEAT) > 0.02,
          "peak %.3f, rms %.3f" % (pk, rms(x, 1, 1 + 16 * BEAT)))


def sc_tuning():
    print("tuning")
    # teental beat 12 is Ta (Na alone, khali): its partials
    t12 = beat_time(None, 11)
    x, b, _ = run("tuning", t12 + 0.6, "gkoverlap = 0\n")
    p = peaks(x, t12 + 0.02, t12 + 0.5, 100, 800, 4)
    c3 = 138.59
    ok = all(min(abs(f / (c3 * k) - 1) for k in range(1, 6)) < 0.01 for f in p)
    check("Na: its partials on C#3's harmonics (the syahi)", ok and len(p) >= 3, " ".join("%.1f" % f for f in p))
    x, b, _ = run("tuning_up", t12 + 0.6, "gkoverlap = 0\ngkpitch = 0.8\n")
    p2 = peaks(x, t12 + 0.02, t12 + 0.5, 200, 1600, 4)
    ok = all(min(abs(f / (2 * c3 * k) - 1) for k in range(1, 6)) < 0.01 for f in p2)
    check("Pitch + 0.2 (1V): an octave up", ok and len(p2) >= 3, " ".join("%.1f" % f for f in p2))


def sc_clock():
    print("clock")
    ts = [1.5 + 0.4 * k for k in range(20)] + [14.0 + 0.5 * k for k in range(6)]
    x, b, _ = run("clock", 17.5, pulses(ts))
    on = onsets(x, 1.45, 9.5)
    dev = [min(abs(o - t) for o in on) for t in ts[:20]]
    check("a stroke on each pulse (0.4 s apart)", max(dev) < 0.015, "worst %.1f ms over 20" % (1000 * max(dev)))
    # after the 4.5 s pause the first pulse is sam
    after = [v for v in b]
    check("a pause, then pulses: the first is sam", any(v[1] == 0 for v in after[-6:-5]) or after[-6][1] == 0,
          "beats after the pause: %s" % [v[1] for v in after[-6:]])


def sc_taals():
    print("taals")
    # File pressed early in each cycle: the next taal starts at the next sam
    lens, t, presses = [16, 10, 7, 12, 8, 6], 1.0, []
    for L in lens[:-1]:
        presses.append(t + 2.5 * BEAT)               # (past the instrument's 1 s guard at the start)
        t += L * BEAT
    secs = t + 6 * BEAT + 0.3
    x, b, _ = run("taals", secs, pulses(presses, "gkfilestate"))
    cyc, cur = [], None
    for v in b:
        if v[1] == 0:
            cyc.append([v[2], 0])
        if cyc:
            cyc[-1][1] += 1
    got = [(c[0], c[1]) for c in cyc[:6]]
    check("File: teental 16 -> jhaptaal 10 -> rupak 7 -> ektaal 12 -> keherwa 8 -> dadra 6, each from its sam",
          got == [(0, 16), (1, 10), (2, 7), (3, 12), (4, 8), (5, 6)], "%s" % got)


def sc_fills():
    print("fills")
    n = 3
    secs = 1 + 16 * BEAT * n + 0.3
    x0, b0, _ = run("fills0", secs, "gkloopstart = 0\n")
    x1, b1, _ = run("fills1", secs, "gkloopstart = 1\ngkdensity = 0.5\n")
    f0 = sum(1 for v in b0 if v[3] > 0)
    f1 = sum(1 for v in b1 if v[3] > 0)
    on0, on1 = len(onsets(x0, 1, secs - 0.2)), len(onsets(x1, 1, secs - 0.2))
    check("Start 0: the plain theka; Start 1: fills on most beats, more strokes", f0 == 0 and f1 > 25 and on1 > 1.5 * on0,
          "fills %d -> %d beats of %d, strokes %d -> %d" % (f0, f1, len(b1), on0, on1))
    check("sam and the beat before it are never filled", all(v[3] == 0 for v in b1 if v[1] in (0, 15)), "")
    x2, b2, _ = run("fills_d0", secs, "gkloopstart = 1\ngkdensity = 0\n")
    x4, b4, _ = run("fills_d1", secs, "gkloopstart = 1\ngkdensity = 1\n")
    l2 = [v[3] for v in b2 if v[3] > 0]
    l4 = [v[3] for v in b4 if v[3] > 0]
    check("Density 0: 2 strokes a beat; 1: mostly 4", l2 and all(v == 2 for v in l2) and l4 and
          sum(1 for v in l4 if v == 4) > 0.8 * len(l4), "%s / %s" % (sorted(set(l2)), np.bincount(l4).tolist()))
    xf, bf, _ = run("freeze", secs, "gkloopstart = 0.8\ngkdensity = 0.5\ngkfreeze = (kt > 2 ? 1 : 0)\n")
    cyc = [[v[3] for v in bf if v[0] // 16 == c] for c in range(n)]
    check("Freeze: the same fills cycle after cycle", cyc[1] == cyc[2] and cyc[0] == cyc[1] and any(cyc[1]),
          "%s" % cyc[1])
    xu, bu, _ = run("unfrozen", secs, "gkloopstart = 0.8\ngkdensity = 0.5\n")
    cu = [[v[3] for v in bu if v[0] // 16 == c] for c in range(n)]
    check("unlit: the fills change each cycle", cu[0] != cu[1] or cu[1] != cu[2], "")


def sc_tihai():
    print("tihai")
    press = 1 + 2.3 * BEAT                       # in beat 3 of the first cycle: 13 beats to the next sam
    secs = 1 + 16 * BEAT * 2 + 0.5
    x, b, _ = run("tihai", secs, pulses([press], "gkrecord"))
    flags = [(v[0], v[1], v[4]) for v in b]
    tb = [f for f in flags if f[2] == 1]
    land = [f for f in flags if f[2] == 2]
    check("Record: tihai beats, then it lands on a sam", tb and land and land[0][1] == 0 and land[0][0] > tb[-1][0],
          "tihai beats %s, lands on beat %s" % ([f[0] for f in tb], land[:1]))
    t_s = 1 + land[0][0] * BEAT
    on = onsets(x, t_s - 0.5, t_s + 0.1)
    check("... with its strokes close before the sam and the sam stroke on time", len(on) >= 3 and
          min(abs(o - t_s) for o in on) < 0.012, "%s" % [round(o - t_s, 3) for o in on])
    after = [f for f in flags if f[0] > land[0][0]]
    check("the theka goes on after", after and all(f[2] == 0 for f in after), "")


def sc_tosam():
    print("tosam")
    x, b, _ = run("tosam", 1 + 12 * BEAT, "gksource = (kt > %g ? 1 : 0)\n" % (1 + 5.5 * BEAT))
    idx = [v[1] for v in b]
    check("Source: the cycle starts again now (free-running)", idx[:6] == [0, 1, 2, 3, 4, 5] and idx[6] == 0,
          "%s" % idx[:10])


def sc_sound():
    print("sound")
    # teental beat 1 = Dha (Na + Ge): the bayan's low peak, early vs late in the stroke, with and without bend
    t1 = 1.0
    x0, _, _ = run("bend0", 2.2, "gkloopsize = 0\ngkoverlap = 0\n")
    x1, _, _ = run("bend1", 2.2, "gkloopsize = 1\ngkoverlap = 0\n")

    def low(x, a, c):
        p = peaks(x, t1 + a, t1 + c, 60, 200, 1)
        return p[0] if p else 0
    f0e, f1e = low(x0, 0.0, 0.08), low(x1, 0.12, 0.24)
    check("Size: the bayan's pitch swoops up (Ge's peak)", f1e > 1.2 * f0e, "%.0f -> %.0f Hz" % (f0e, f1e))
    xr0, _, _ = run("ring0", 2.2, "gkoverlap = 0\n")
    xr1, _, _ = run("ring1", 2.2, "gkoverlap = 1\n")
    a0 = rms(xr0, t1 + 0.35, t1 + 0.55) / rms(xr0, t1, t1 + 0.1)
    a1 = rms(xr1, t1 + 0.35, t1 + 0.55) / rms(xr1, t1, t1 + 0.1)
    check("Overlap: dry, choked strokes (the ring 0.4 s on)", a1 < 0.25 * a0, "%.3f -> %.3f" % (a0, a1))


def sc_sweep():
    print("sweep")
    auto = ("gkloopstart = 0.5 + 0.5 * sin(kt * 0.7)\ngkdensity = 0.5 + 0.5 * sin(kt * 0.31)\n"
            "gkloopsize = 0.5 + 0.5 * sin(kt * 0.53)\ngkoverlap = 0.5 + 0.5 * sin(kt * 0.23)\n"
            "gkwindow = 0.5 + 0.5 * sin(kt * 0.41)\ngkblend = 0.5 + 0.5 * sin(kt * 0.17)\n"
            "gkspeed = 0.5 + 0.5 * sin(kt * 0.13)\ngkpitch = 0.6 + 0.6 * sin(kt * 0.11)\n"
            "gkloopstart_alt = 0.5 + 0.5 * sin(kt * 0.29)\ngkloopsize_alt = 0.5 + 0.5 * sin(kt * 0.19)\n"
            "gkdensity_alt = 0.5 + 0.5 * sin(kt * 0.37)\ngkoverlap_alt = 0.5 + 0.5 * sin(kt * 0.43)\n"
            "gkwindow_alt = 0.5 + 0.5 * sin(kt * 0.47)\n"
            + pulses([5 + 7 * k for k in range(8)], "gkrecord") + pulses([9 + 11 * k for k in range(5)], "gkfilestate")
            + "gkfreeze = (kt > 30 && kt < 40 ? 1 : 0)\n")
    x, b, txt = run("sweep", 61, auto, log=False)
    pk = float(np.abs(x).max())
    check("everything moving for 60 s: bounded, no NaN, not silent", not np.isnan(x).any() and pk <= 0.951 and
          rms(x, 2, 60) > 0.01, "peak %.3f, rms %.3f" % (pk, rms(x, 2, 60)))


def sc_m609():
    print("m609")
    make_inputs()
    csd = S.make_csd(INSTR, "m609", 10, BASE, sets=ALTS, wav="dummy.wav")
    out = os.path.join(OUT, "m609.wav")
    env = dict(os.environ, CS609_MEM="256", CS609_FILES=os.path.join(OUT, "dummy.wav"))
    r = subprocess.run(["node", os.path.join(ROOT, "tools", "run_csound609.js"), csd, "10", out], env=env,
                       capture_output=True, text=True, cwd=OUT)
    lines = [ln for ln in (r.stdout + r.stderr).splitlines() if ln.startswith("###")]
    ok = any("compileOrc returned 0" in ln for ln in lines) and any("nan_samples=0" in ln for ln in lines)
    pk = re.search(r"peak=([\d.]+)", " ".join(lines))
    check("6.09: compiles and plays (no NaN, sound)", ok and pk is not None and 0.02 < float(pk.group(1)) <= 0.951,
          " ".join(lines)[:300])


def main():
    make_inputs()
    want = sys.argv[1:] or ["theka", "tuning", "clock", "taals", "fills", "tihai", "tosam", "sound", "sweep"]
    for w in want:
        globals()["sc_" + w]()
    print("\n%d of %d passed" % (sum(RESULTS), len(RESULTS)))
    sys.exit(0 if all(RESULTS) else 1)


if __name__ == "__main__":
    main()
