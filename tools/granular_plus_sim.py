#!/usr/bin/env python3
"""Offline tests of instr/granular_plus.instr (037_granular_plus) through real Csound.

  wsl -u andy -- python3 /mnt/c/Users/andyu/Documents/NebulaePD/tools/granular_plus_sim.py [scenario ...]
  python tools/granular_plus_sim.py m609                     (Windows: Csound 6.09.1, needs node)
  python tools/granular_plus_sim.py m611prep ; wsl -u andy -- sh firmware/dist/cs611_granular_plus.sh ;
  python tools/granular_plus_sim.py m611check                (the module's own Csound 6.11 under qemu)

Builds the CSD the module builds (tools/instr2csd.py), adds stick files the way conductor.py loads them
(tables 400 + n and the file arrays), drives the controls from an automation instrument (instr 50, which also
logs the time of every EOL pulse to eol_<name>.txt), renders, and checks the output numerically:
  scan     Size = 1 s: the pulse stays at 1.000 s while Start scans; Start 0 / 1 plays the first / last second
  speed    Speed 1x, 2x, 0.5x, -1x, Freeze: the pulse never moves; Freeze holds the sound
  files    Window picks file 0 / 1 / 2 (one stereo); CV noise on a slot edge doesn't flicker; no clicks
  clock    Reset pulses with jitter lock it; Size = 2 beats -> EOL every 2nd pulse, on the pulse; a tempo change
           relocks; the clock stops -> last tempo kept; a lone tap restarts; File + Reset -> free again
  sync     File lit: grains on 4 per beat of the clock, aligned with it; with no clock, 4 per loop
  live     Source on: Record catches the input, which then plays back after the input stops
  full     everything moving: level, NaN, clicks, CPU and memory against the factory looper
  m609     a 44.1 kHz file through Csound 6.09.1 (= the module's 6.11 mincer): in tune, Start reaches the end
Renders go to firmware/dist/granular_plus_sim/.
"""
import os
import subprocess
import sys
import wave

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "firmware", "dist", "granular_plus_sim")
INSTR = os.path.join(ROOT, "instr", "granular_plus.instr")
LOOPER = os.path.join(ROOT, "firmware", "base", "QB_Nebulae_V2", "Code", "instr", "a_granularlooper.instr")
SR = 48000
TONES = [300 + 60 * k for k in range(10)]          # tone k plays from k to k + 1 s in tones.wav
SIZE_1S = 2 / 3                                    # 0.01 * 1000 ** (2/3) = 1 s
SPEED = {1: 0.625, 2: 0.75, 0.5: 0.5625, -1: 0.375}


def size_for_ratio(idx):
    return (idx + 0.5) / 12


def write_wav(path, x, sr):
    x = np.atleast_2d(x.T).T if x.ndim == 2 else x[:, None]
    data = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(data.shape[1])
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(data.tobytes())


def read_wav(path):
    import struct
    b = open(path, "rb").read()
    i, fmt, ch, bits, data = 12, None, 2, 16, b""
    while i + 8 <= len(b):
        cid, size = b[i:i + 4], struct.unpack("<I", b[i + 4:i + 8])[0]
        if cid == b"fmt ":
            fmt, ch = struct.unpack("<HH", b[i + 8:i + 12])
            bits = struct.unpack("<H", b[i + 22:i + 24])[0]
        elif cid == b"data":
            data = b[i + 8:i + 8 + size]
        i += 8 + size + (size & 1)
    if fmt == 3 or bits == 32:
        x = np.frombuffer(data[:len(data) // 4 * 4], "<f4").astype(float)
    else:
        x = np.frombuffer(data[:len(data) // 2 * 2], "<i2").astype(float) / 32768
    return x[:len(x) // ch * ch].reshape(-1, ch)


def tones(fsr):
    t = np.arange(10 * fsr) / fsr
    x = np.zeros_like(t)
    for k, f in enumerate(TONES):
        m = (t >= k) & (t < k + 1)
        x[m] = 0.4 * np.sin(2 * np.pi * f * t[m])
    return x


def make_inputs():
    write_wav(os.path.join(OUT, "tones.wav"), tones(SR), SR)
    write_wav(os.path.join(OUT, "tones44.wav"), tones(44100), 44100)
    t = np.arange(3 * SR) / SR
    write_wav(os.path.join(OUT, "f440.wav"), 0.4 * np.sin(2 * np.pi * 440 * t), SR)
    st = np.stack([0.4 * np.sin(2 * np.pi * 660 * t), 0.4 * np.sin(2 * np.pi * 660 * t + 0.3)], axis=1)
    write_wav(os.path.join(OUT, "f660st.wav"), st, SR)
    write_wav(os.path.join(OUT, "f880.wav"), 0.4 * np.sin(2 * np.pi * 880 * t), SR)
    # live input: 660 Hz from 1 to 4.5 s, then silence (instr 1 starts at 1 s)
    t = np.arange(40 * SR) / SR
    live = np.where((t >= 1) & (t < 4.5), 0.4 * np.sin(2 * np.pi * 660 * t), 0)
    write_wav(os.path.join(OUT, "livein.wav"), np.stack([live, live], axis=1), SR)   # inputs: stereo (inch 1, 2)
    rng = np.random.default_rng(3)
    busy = np.tile(tones(SR), 7)[:70 * SR] + 0.05 * rng.standard_normal(70 * SR)
    write_wav(os.path.join(OUT, "busy.wav"), np.stack([busy, busy], axis=1), SR)
    write_wav(os.path.join(OUT, "silence.wav"), np.zeros((40 * SR, 2)), SR)


def pulses_code(times, width=0.01):
    """Automation lines: gkreset high for `width` s at each time (a table and a pointer)."""
    n = len(times) + 1
    vals = ", ".join("%.6f" % t for t in list(times) + [1e9])
    return ("giP%d ftgen 0, 0, -%d, -2, %s\n" % (n, n, vals),
            "kpi init 0\nknext table kpi, giP%d\ngkreset = 0\n"
            "if kt >= knext && kt < knext + %f then\n gkreset = 1\nendif\n"
            "if kt >= knext + %f then\n kpi += 1\nendif\n" % (n, width, width))


def make_csd(instr, name, secs, automation, files=("tones.wav",), globals_code="", sets=""):
    csd = os.path.join(OUT, name + ".csd")
    subprocess.check_call([sys.executable, os.path.join(ROOT, "tools", "instr2csd.py"), instr, csd, "--secs",
                           str(secs), "--set"] + sets.split(), stdout=subprocess.DEVNULL)
    s = open(csd).read()
    arr = ""
    for i, f in enumerate(files):
        arr += ('gSname[%d] = "%s"\ngilen[%d] filelen "%s"\ngichn[%d] filenchnls "%s"\n'
                'gisr[%d] filesr "%s"\ngipeak[%d] filepeak "%s"\n') % ((i, f) * 5)
    arr += "ginumfiles init %d\n" % len(files)
    s = s.replace("ginumfiles init 0\n", arr + globals_code)
    ftab = "".join('f %d 0 0 1 "%s" 0 0 1\n' % (400 + i, f) for i, f in enumerate(files))
    s = s.replace("</CsScore>", ftab + "i 50 0 %d\n</CsScore>" % secs)
    log = ('if gkeol == 20 then\n fprintks "eol_%s.txt", "%%.5f\\n", kt\nendif\n' % name)
    s = s.replace("</CsInstruments>", "instr 50\nkt times\n" + automation + "\n" + log + "endin\n</CsInstruments>")
    open(csd, "w").write(s)
    eol = os.path.join(OUT, "eol_%s.txt" % name)
    if os.path.exists(eol):
        os.remove(eol)
    return csd


def render(csd, wav_in, name, measure=False):
    out = os.path.join(OUT, name + ".wav")
    cmd = ["csound", "-d", "-W", "-f", "-i", wav_in, "-o", out, csd]
    if measure:
        cmd = ["/usr/bin/time", "-f", "TIME %U %S %M"] + cmd
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=OUT)
    text = r.stdout + r.stderr
    errs = [l for l in text.splitlines()
            if ("error" in l.lower() and "0 errors" not in l) or "INIT ERROR" in l or "PERF ERROR" in l]
    if r.returncode != 0 or errs:
        print("\n".join(text.splitlines()[-30:]))
        raise SystemExit("%s: csound exit %d %s" % (name, r.returncode, errs[:5]))
    stats = None
    if measure:
        line = [l for l in text.splitlines() if l.startswith("TIME ")][-1].split()
        stats = (float(line[1]) + float(line[2]), int(line[3]) / 1024.0)       # CPU s, max RSS MB
    return read_wav(out), stats


def eols(name):
    p = os.path.join(OUT, "eol_%s.txt" % name)
    return np.array([float(l) for l in open(p)]) if os.path.exists(p) else np.array([])


def peak_freq(x, t0, t1, lo=150, hi=2500):
    seg = x[int(t0 * SR):int(t1 * SR), 0]
    seg = seg * np.hanning(len(seg))
    sp = np.abs(np.fft.rfft(seg, 1 << 17))
    f = np.fft.rfftfreq(1 << 17, 1 / SR)
    m = (f > lo) & (f < hi)
    return f[m][np.argmax(sp[m])], float(np.sqrt(np.mean(seg ** 2)) * 1.63)


def clicks(x, t0, t1):
    seg = x[int(t0 * SR):int(t1 * SR), 0]
    d2 = np.abs(np.diff(seg, 2))
    rms = np.sqrt(np.convolve(seg ** 2, np.ones(2400) / 2400, "same"))[1:-1] + 1e-4
    return int(np.sum(d2 > 0.25 + 1.5 * rms))


def onsets(x, t0, t1, refractory=0.03):
    """Grain onsets: a 1 ms envelope rising through half its local peak."""
    seg = np.abs(x[int(t0 * SR):int(t1 * SR), 0])
    env = np.convolve(seg, np.ones(48) / 48, "same")
    thr = 0.5 * np.percentile(env, 99)
    up = np.where((env[1:] >= thr) & (env[:-1] < thr))[0]
    out, last = [], -1e9
    for u in up:
        if u - last > refractory * SR:
            out.append(t0 + u / SR)
            last = u
    return np.array(out)


RESULTS = []


def check(name, ok, detail):
    RESULTS.append(bool(ok))
    print("  %s %s: %s" % ("PASS" if ok else "FAIL", name, detail))


def near(f, target, tol=0.03):
    return abs(f - target) <= tol * target


BASE = "gkblend = 0\ngkpitch = 0.6\ngkdensity = 0.5\ngkoverlap = 0.5\n"


def sc_scan():
    print("scan (Size absolute, Start scans)")
    auto = BASE + ("gkspeed = %f\ngkloopsize = %f\ngkwindow = 0\n"
                   "gkloopstart = (kt < 5 ? 0 : (kt < 9 ? 0.5 : 1))\n" % (SPEED[1], SIZE_1S))
    x, _ = render(make_csd(INSTR, "scan", 13, auto), os.path.join(OUT, "silence.wav"), "scan")
    e = eols("scan")
    d = np.diff(e[e > 1.5])
    check("pulse every 1.000 s while Start moves", len(d) >= 9 and np.max(np.abs(d - 1)) < 0.003,
          "%d intervals, %.4f..%.4f s" % (len(d), d.min() if len(d) else 0, d.max() if len(d) else 0))
    f0, _ = peak_freq(x, 2.3, 4.8)
    f1, _ = peak_freq(x, 10.3, 12.8)
    check("Start 0 plays the first second (tone 0)", near(f0, TONES[0]), "%.0f Hz" % f0)
    check("Start 1 plays the last second (tone 9)", near(f1, TONES[9]), "%.0f Hz" % f1)
    # Start 0.5: window 4.5-5.5 s: tone 4 then tone 5 in each loop (the loop starts on the pulse)
    p = e[(e > 6) & (e < 8.5)][0]
    fa, _ = peak_freq(x, p + 0.08, p + 0.42)
    fb, _ = peak_freq(x, p + 0.58, p + 0.92)
    check("Start 0.5: tone 4 then tone 5 inside each loop", near(fa, TONES[4]) and near(fb, TONES[5]),
          "%.0f / %.0f Hz" % (fa, fb))


def sc_speed():
    print("speed (the pulse never moves)")
    sp = "(kt < 4 ? %f : (kt < 7 ? %f : (kt < 10 ? %f : %f)))" % (SPEED[1], SPEED[2], SPEED[0.5], SPEED[-1])
    auto = BASE + ("gkspeed = %s\ngkloopsize = %f\ngkwindow = 0\ngkloopstart = 0.3\n"
                   "gkfreeze = (kt > 13.4 && kt < 16 ? 1 : 0)\n" % (sp, SIZE_1S))
    x, _ = render(make_csd(INSTR, "speed", 17, auto), os.path.join(OUT, "silence.wav"), "speed")
    e = eols("speed")
    d = np.diff(e[e > 1.5])
    check("pulse every 1.000 s through 1x, 2x, 0.5x, -1x and Freeze",
          len(d) >= 13 and np.max(np.abs(d - 1)) < 0.003, "%d intervals, %.4f..%.4f s" % (len(d), d.min(), d.max()))
    # 2x from Start 0.3: window 2 s at 0.3 * (10 - 2) = 2.4 s -> tone 2, 3, 4 in one loop (0.5 s each)
    p = e[(e > 5) & (e < 6.5)][0]
    fa, _ = peak_freq(x, p + 0.05, p + 0.25)
    fb, _ = peak_freq(x, p + 0.35, p + 0.75)
    check("2x reads a 2 s window in each 1 s loop (tone 2 -> 3)", near(fa, TONES[2]) and near(fb, TONES[3]),
          "%.0f / %.0f Hz" % (fa, fb))
    # -1x: window 1 s at 0.3 * 9 = 2.7 s, played backwards: 3.7 -> 2.7 s: tone 3 first, then tone 2
    p = e[(e > 11) & (e < 12.5)][0]
    fa, _ = peak_freq(x, p + 0.1, p + 0.6)
    fb, _ = peak_freq(x, p + 0.78, p + 0.95)
    check("-1x plays the window backwards (tone 3 -> tone 2)", near(fa, TONES[3]) and near(fb, TONES[2]),
          "%.0f / %.0f Hz" % (fa, fb))
    fz = [peak_freq(x, a, a + 0.4)[0] for a in (14.0, 14.7, 15.4)]
    lv = peak_freq(x, 14.0, 15.8)[1]
    check("Freeze holds one moment (same tone all through, still sounding)",
          len(set(int(round(f / 60)) for f in fz)) == 1 and lv > 0.05, " ".join("%.0f" % f for f in fz))


def sc_files():
    print("files (Window = File)")
    noise = "0.3333 + 0.006 * (frac(kt * 37.1) - 0.5) * 2"       # CV noise of +-0.006 around the 0/1 edge
    auto = BASE + ("gkspeed = %f\ngkloopsize = 0.5\ngkloopstart = 0\n"
                   "gkwindow = (kt < 4 ? 0.1 : (kt < 7 ? 0.5 : (kt < 10 ? 0.9 : %s)))\n" % (SPEED[1], noise))
    x, _ = render(make_csd(INSTR, "files", 14, auto, files=("f440.wav", "f660st.wav", "f880.wav")),
                  os.path.join(OUT, "silence.wav"), "files")
    got = [peak_freq(x, a, a + 2.2)[0] for a in (1.6, 4.6, 7.6)]
    check("Window picks file 0, 1 (stereo), 2", all(near(g, f) for g, f in zip(got, (440, 660, 880))),
          " ".join("%.0f" % g for g in got))
    r = x[int(5 * SR):int(6.5 * SR)]
    check("the stereo file plays its own right channel", np.max(np.abs(r[:, 0] - r[:, 1])) > 0.01,
          "L-R difference %.3f" % np.max(np.abs(r[:, 0] - r[:, 1])))
    segs = [peak_freq(x, a, a + 0.5)[0] for a in np.arange(10.5, 13.5, 0.5)]
    check("CV noise across the slot edge doesn't flicker (one file all along)",
          len(set(int(round(f))//20 for f in segs)) == 1, " ".join("%.0f" % f for f in segs))
    n = clicks(x, 1.5, 14)
    check("file changes are clean (8 ms dip)", n == 0, "%d clicks" % n)


def sc_clock():
    print("clock (Reset)")
    rng = np.random.default_rng(7)
    p1 = [2 + 0.5 * k + rng.uniform(-0.003, 0.003) for k in range(20)]           # 2 .. 11.5 s, 0.5 s
    p2 = [12 + 0.6 * k + rng.uniform(-0.003, 0.003) for k in range(14)]          # 12 .. 19.8 s, 0.6 s
    taps = [26.07]                    # half a beat after the last kept beat (10.46 beats after 19.8 s)
    gl, code = pulses_code(p1 + p2 + taps + [30.0])
    auto = BASE + code + ("gkspeed = %f\ngkloopsize = %f\ngkwindow = 0\ngkloopstart = 0.2\n"
                          "gkfilestate = (kt > 29.9 && kt < 30.1 ? 1 : 0)\n" % (SPEED[1], size_for_ratio(5)))
    x, _ = render(make_csd(INSTR, "clock", 33, auto, globals_code=gl), os.path.join(OUT, "silence.wav"), "clock")
    e = eols("clock")
    free = 0.01 * 1000 ** size_for_ratio(5)
    d0 = np.diff(e[(e > 1.05) & (e < 1.999)])
    check("before the clock: free loop (%.3f s)" % free, len(d0) >= 2 and np.max(np.abs(d0 - free)) < 0.003,
          "%s" % np.round(d0, 4))
    a = e[(e > 3.5) & (e < 11.9)]
    d = np.diff(a)
    check("locked, Size = 2 beats: a pulse every 1.0 s", len(d) >= 6 and np.max(np.abs(d - 1.0)) < 0.012,
          "%d, %.4f..%.4f s" % (len(d), d.min(), d.max()))
    grid = [2 + 0.5 * k for k in range(20)]                 # the clock without its jitter
    near_p = [min(abs(t - g) for g in grid) for t in a]
    check("each pulse out lands on the clock's beat (+-3 ms jitter in)", np.max(near_p) < 0.005,
          "median %.1f ms, max %.1f ms" % (1000 * np.median(near_p), 1000 * np.max(near_p)))
    b = e[(e > 16) & (e < 20.5)]
    db = np.diff(b)
    check("tempo change 0.5 -> 0.6 s relocks: every 1.2 s", len(db) >= 2 and np.max(np.abs(db - 1.2)) < 0.015,
          "%s" % np.round(db, 4))
    c = e[(e > 20.5) & (e < 26.0)]
    dc = np.diff(np.concatenate([b[-1:], c]))
    check("the clock stops: it keeps 1.2 s", len(dc) >= 4 and np.max(np.abs(dc - 1.2)) < 0.015, "%s" % np.round(dc, 4))
    t = e[(e > 26.0) & (e < 26.2)]
    after = e[(e > 26.05) & (e < 29.8)]
    check("a lone tap restarts the loop there, then 1.2 s again",
          len(t) == 1 and abs(t[0] - 26.07) < 0.01 and np.max(np.abs(np.diff(after) - 1.2)) < 0.015,
          "tap -> %s, then %s" % (np.round(t, 3), np.round(np.diff(after), 4)))
    f = e[e > 30.5]
    df = np.diff(f)
    check("File + Reset forgets the clock: free loop again", len(df) >= 5 and np.max(np.abs(df - free)) < 0.003,
          "%s" % np.round(df[:6], 4))
    n = clicks(x, 1.5, 33)
    check("no clicks through lock, phase trims, relock, restart", n == 0, "%d" % n)


def sc_sync():
    print("sync (File lit: grains on the beat)")
    rng = np.random.default_rng(11)
    p = [2 + 0.5 * k + rng.uniform(-0.003, 0.003) for k in range(30)]
    gl, code = pulses_code(p)
    common = ("gkblend = 1\ngkpitch = 0.6\ngkoverlap = 0.3\ngkdensity = %f\ngkfilesel = 1\n"
              "gkspeed = %f\ngkloopstart = 0\ngkwindow = 0\n" % (size_for_ratio(5), SPEED[1]))
    auto = common + code + "gkloopsize = %f\n" % size_for_ratio(5)
    x, _ = render(make_csd(INSTR, "sync", 17, auto, files=("f440.wav",), globals_code=gl),
                  os.path.join(OUT, "silence.wav"), "sync")
    o = onsets(x, 5, 16)
    d = np.diff(o)
    check("4 grains per beat: one every 125 ms", len(d) > 60 and np.max(np.abs(d - 0.125)) < 0.004,
          "%d onsets, %.4f..%.4f s" % (len(o), d.min(), d.max()))
    # the onset detector fires ~30 ms into a Gaussian grain: the offset must be constant, not zero
    ph = np.array([(t - 2 + 0.0625) % 0.125 - 0.0625 for t in o])
    check("the grains sit on the clock's grid (a constant offset)", np.std(ph) < 0.0015,
          "offset %.1f ms +- %.1f ms" % (1000 * np.mean(ph), 1000 * np.std(ph)))
    auto = common + "gkloopsize = %f\n" % SIZE_1S
    x, _ = render(make_csd(INSTR, "syncfree", 8, auto, files=("f440.wav",)), os.path.join(OUT, "silence.wav"),
                  "syncfree")
    o = onsets(x, 2, 7.5, refractory=0.1)
    d = np.diff(o)
    e = eols("syncfree")
    ph = np.array([(t - e[0] + 0.125) % 0.25 - 0.125 for t in o])
    check("no clock: 4 grains per loop (1 s), locked to the loop pulse",
          len(d) > 15 and np.max(np.abs(d - 0.25)) < 0.002 and np.std(ph) < 0.001,
          "%d onsets, %.4f..%.4f s, offset from the pulse %.1f +- %.1f ms"
          % (len(o), d.min(), d.max(), 1000 * np.mean(ph), 1000 * np.std(ph)))


def sc_live():
    print("live (Source + Record)")
    # the factory recorder takes the input x Blend's dry share: record at noon (dry), play back at 0 (clean loop)
    auto = ("gksource = 1\ngkblend = (kt < 4.5 ? 0.5 : 0)\ngkpitch = 0.6\ngkdensity = 0.5\ngkoverlap = 0.5\n"
            "gkspeed = %f\ngkloopsize = %f\ngkloopstart = 0\ngkwindow = 0\n"
            "gkrecord = (kt > 2 && kt < 4 ? 1 : 0)\n" % (SPEED[1], SIZE_1S))
    x, _ = render(make_csd(INSTR, "live", 10, auto), os.path.join(OUT, "livein.wav"), "live")
    f, a = peak_freq(x, 6, 9.5)
    check("the take plays back after the input stops", near(f, 660) and a > 0.05, "%.0f Hz, level %.2f" % (f, a))
    e = eols("live")
    d = np.diff(e[e > 4.5])
    check("the loop pulses every 1 s over the take", len(d) >= 3 and np.max(np.abs(d - 1)) < 0.003,
          "%s" % np.round(d, 4))


def sc_full():
    print("full (CPU, memory, level, clicks)")
    rng = np.random.default_rng(5)
    p = [3 + 0.4 * k + rng.uniform(-0.003, 0.003) for k in range(150)]
    gl, code = pulses_code(p)
    auto = code + ("gkspeed = 0.6 + 0.1 * sin(kt * 0.2)\ngkloopstart = 0.5 + 0.4 * sin(kt * 0.3)\n"
                   "gkloopsize = 0.45 + 0.3 * sin(kt * 0.11)\ngkblend = 0.85\ngkdensity = 0.8\n"
                   "gkwindow = frac(kt / 9)\ngkwindow_alt = 0.6\ngkoverlap = 0.6\ngkloopsize_alt = 0.5\n"
                   "gkpitch = 0.6 + (kt > 30 ? 0.1 : 0)\ngkfilesel = (kt > 35 ? 1 : 0)\ngkblend_alt = 0.2\n")
    files = ("tones.wav", "f440.wav", "f660st.wav", "f880.wav")
    x, st = render(make_csd(INSTR, "full", 70, auto, files=files, globals_code=gl), os.path.join(OUT, "busy.wav"),
                   "full", measure=True)
    seg = x[2 * SR:]
    pk, nan = float(np.max(np.abs(seg))), int(np.isnan(seg).sum())
    rms = float(np.sqrt(np.mean(seg ** 2)))
    check("level", 0.02 < rms and pk <= 1.0 and nan == 0, "rms %.3f, peak %.3f, NaN %d" % (rms, pk, nan))
    lp_auto = ("gkspeed = 0.6 + 0.1 * sin(kt * 0.2)\ngkloopstart = 0.5 + 0.4 * sin(kt * 0.3)\ngkloopsize = 0.6\n"
               "gkblend = 0.85\ngkdensity = 0.8\ngkwindow = 0.6\ngkoverlap = 0.6\ngkloopsize_alt = 0.5\n")
    _, sl = render(make_csd(LOOPER, "looper", 70, lp_auto, files=files), os.path.join(OUT, "busy.wav"), "looper",
                   measure=True)
    print("  70 s: granular_plus CPU %.1f s, %.0f MB; factory looper CPU %.1f s, %.0f MB"
          % (st[0], st[1], sl[0], sl[1]))
    check("CPU within 1.1x the factory looper (it runs on a Pi 3)", st[0] < 1.1 * sl[0], "%.2fx" % (st[0] / sl[0]))
    check("memory no more than the factory looper's", st[1] <= sl[1] + 5, "%.0f MB vs %.0f MB" % (st[1], sl[1]))


def sc_m609():
    print("m609 (44.1 kHz file, Csound 6.09.1 = the module's mincer behaviour)")
    auto = BASE + ("gkspeed = %f\ngkloopsize = %f\ngkwindow = 0\ngkloopstart = (kt < 5 ? 0 : 1)\n"
                   "gkpitch = (kt < 8 ? 0.6 : 0.8)\n" % (SPEED[1], SIZE_1S))
    csd = make_csd(INSTR, "m609", 10, auto, files=("tones44.wav",))
    s = open(csd).read().replace("giMaxRecordBuffer = 300", "giMaxRecordBuffer = 10")   # the wasm heap is small
    open(csd, "w").write(s)
    out = os.path.join(OUT, "m609.wav")
    env = dict(os.environ, CS609_MEM="512", CS609_FILES=os.path.join(OUT, "tones44.wav"))
    r = subprocess.run(["node", os.path.join(ROOT, "tools", "run_csound609.js"), csd, "10", out], env=env,
                       capture_output=True, text=True, errors="replace")
    info = [l for l in r.stdout.splitlines() if l.startswith("###")]
    print("  " + " / ".join(info))
    x = read_wav(out)
    f0, _ = peak_freq(x, 2.2, 4.8)
    f1, _ = peak_freq(x, 6.0, 7.8)
    f2, _ = peak_freq(x, 8.5, 9.8)
    ok = any("compile" in l.lower() and " 0" in l for l in info) or not any("error" in l.lower() for l in info)
    check("6.09 compiles and runs (NaN-free)", ok and not np.isnan(x).any(), "")
    check("6.09: Start 0 plays tone 0 in tune", near(f0, TONES[0]), "%.0f Hz" % f0)
    check("6.09: Start 1 reaches the last second (tone 9)", near(f1, TONES[9]), "%.0f Hz" % f1)
    check("6.09: Pitch +12", near(f2, 2 * TONES[9]), "%.0f Hz (expect %d)" % (f2, 2 * TONES[9]))


M611 = os.path.join(ROOT, "firmware", "dist", "granular_plus611")


def sc_m611prep():
    """A 20 s run of everything for the module's own 6.11 (qemu, about 20x slower than real time)."""
    os.makedirs(M611, exist_ok=True)
    global OUT
    keep, OUT = OUT, M611
    make_inputs()
    rng = np.random.default_rng(2)
    p = [2 + 0.4 * k + rng.uniform(-0.003, 0.003) for k in range(40)]
    gl, code = pulses_code(p)
    auto = code + ("gkspeed = 0.5 + 0.4 * sin(kt * 0.7)\ngkloopstart = frac(kt / 7)\ngkloopsize = frac(kt / 5)\n"
                   "gkblend = frac(kt / 3)\ngkdensity = frac(kt / 4)\ngkwindow = frac(kt / 6)\n"
                   "gkwindow_alt = frac(kt / 8)\ngkoverlap = 0.7\ngkfilesel = (kt > 10 ? 1 : 0)\n"
                   "gkfreeze = (kt > 15 && kt < 16 ? 1 : 0)\ngkpitch = 0.3 + frac(kt / 9)\ngkblend_alt = 0.3\n"
                   "gkloopstart_alt = 0.3\n")
    make_csd(INSTR, "sweep611", 20, auto, files=("tones.wav", "f660st.wav", "f880.wav"), globals_code=gl)
    OUT = keep
    sh = os.path.join(ROOT, "firmware", "dist", "cs611_granular_plus.sh")
    with open(sh, "w", newline="\n") as f:
        f.write("#!/bin/sh\n# granular_plus on the module's own Csound 6.11 under qemu: 20 s, everything moving\n"
                "R=$HOME/cs611root\ncd /mnt/c/Users/andyu/Documents/NebulaePD/firmware/dist/granular_plus611\n"
                "timeout 9000 qemu-arm-static -L $R -E OPCODE6DIR64=$HOME/emptyplug $R/usr/bin/csound -d -W -f "
                "-i busy.wav -o sweep611.wav sweep611.csd > sweep611.out 2>&1\necho \"exit $?\"\ntail -5 sweep611.out\n")
    print("wrote", sh)


def sc_m611check():
    print("m611 (the module's own Csound 6.11, qemu)")
    text = open(os.path.join(M611, "sweep611.out"), errors="replace").read()
    x = read_wav(os.path.join(M611, "sweep611.wav"))
    errs = [l for l in text.splitlines() if "INIT ERROR" in l or "PERF ERROR" in l or "error:" in l.lower()]
    e = np.array([float(l) for l in open(os.path.join(M611, "eol_sweep611.txt"))]) \
        if os.path.exists(os.path.join(M611, "eol_sweep611.txt")) else np.array([])
    check("6.11: ran 20 s, bounded, no NaN, no errors",
          # bounded = no blow-up: mincer overshoots a little where the loop jumps inside one steady tone, as in the
          # factory looper (1.74 on the same test tones there)
          len(x) >= 19.9 * SR and not np.isnan(x).any() and np.max(np.abs(x)) < 2 and not errs,
          "%.1f s, peak %.3f, %d errors" % (len(x) / SR, np.max(np.abs(x)), len(errs)))
    check("6.11: pulses out", len(e) > 10, "%d EOL pulses" % len(e))


def main():
    os.makedirs(OUT, exist_ok=True)
    want = sys.argv[1:] or ["scan", "speed", "files", "clock", "sync", "live", "full"]
    if not any(w.startswith("m611") for w in want):
        make_inputs()
    for w in want:
        globals()["sc_" + w]()
    print("\n%d/%d passed" % (sum(RESULTS), len(RESULTS)))
    sys.exit(0 if all(RESULTS) else 1)


if __name__ == "__main__":
    main()
