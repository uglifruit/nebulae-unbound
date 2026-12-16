#!/usr/bin/env python3
"""Tests of sc/17_sc_tapedeck.scd in SuperCollider 3.10.4 + sc3-plugins (the module's versions) on the PC.

  python tools/sc_tapedeck_tests.py [syntax nrt buttons]

  nrt      the deck synth with an input of 440 Hz for 2 s, then 660 Hz: stopped at load, the tape running, the stop
           (snappy and slow motor), the restart catching back up, drive, wow, flutter, age, the loop (it keeps the
           440 while the input has moved on), wear (on: the loop fades; off: it doesn't), the loop's tape speed,
           overdub, a dropout glitch, hiss that stops with the tape, mono tape types, everything moving bounded
  buttons  live, driven by the firmware's OSC sender: Freeze = start/stop, Record = a loop and its length, File =
           tape types in turn, Reset = a glitch, the first-second guard, the CPU
Renders and logs go to firmware/dist/sc_tapedeck/.
"""
import os
import re
import subprocess
import sys
import tempfile
import threading
import time

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.dont_write_bytecode = True              # no .pyc in firmware/src (it would be packaged)
sys.path.insert(0, os.path.join(ROOT, "firmware", "src", "QB_Nebulae_V2", "Code", "nebulae"))
import sctest               # noqa: E402
import sc_nrt_tests as N    # noqa: E402
import scsender             # noqa: E402
from sc_turntable_tests import freq, rms, seg  # noqa: E402

PATCH = os.path.join(ROOT, "sc", "17_sc_tapedeck.scd").replace("\\", "/")
OUT = os.path.join(ROOT, "firmware", "dist", "sc_tapedeck").replace("\\", "/")
SR = 48000
FAILS = []


def check(ok, msg):
    print(("  ok   " if ok else "  FAIL ") + msg)
    if not ok:
        FAILS.append(msg)


NRT = r"""
~nrtTest = true;
thisProcess.interpreter.executeFile("%(patch)s");
~rows = ~neb.defs.collect { |d| [0.0, ['/d_recv', d.asBytes]] };
~rows = ~rows ++ [[0.0, [\b_alloc, 0, 480000, 2]],
	[0.01, [\s_new, \td_deck, 1000, 0, 0, \lbuf, 0, \maxf, 480000] ++ ~tapeArgs.(~tapes[%(tape)d]) ++ %(init)s]];
%(events)s
~rows = ~rows.add([%(dur)s, [\c_set, 0, 0]]);
~score = Score(~rows);
~opts = ServerOptions.new.numOutputBusChannels_(2).numInputBusChannels_(2).memSize_(262144);
~score.recordNRT(outputFilePath: "%(wav)s", inputFilePath: "%(inp)s", sampleRate: 48000, headerFormat: "WAV",
	sampleFormat: "float", options: ~opts, duration: %(dur)s, action: { "SCNRT done".postln; 0.exit });
SystemClock.sched(150, { "SCNRT timeout".postln; 1.exit; nil });
"""


def inputs():
    os.makedirs(OUT, exist_ok=True)
    t = np.arange(14 * SR) / SR
    f = np.where(t < 2.0, 440.0, 660.0)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = (0.3 * np.sin(ph)).astype(np.float32)
    N.write_wav(OUT + "/in_440_660.wav", [x, x * 0.98])


def sets(**kw):
    return "[" + ", ".join("\\%s, %r" % (k, float(v)) for k, v in kw.items()) + "]"


def render(name, init, events, dur, tape=1):
    lines = ["~rows = ~rows.add([%r, [\\n_set, 1000] ++ %s]);" % (float(t), sets(**e)) for t, e in events]
    wav = f"{OUT}/{name}.wav"
    if os.path.exists(wav):
        os.remove(wav)
    scd = (NRT.replace("%(patch)s", PATCH).replace("%(tape)d", str(tape)).replace("%(init)s", sets(**init))
           .replace("%(events)s", "\n".join(lines)).replace("%(dur)s", repr(float(dur))).replace("%(wav)s", wav)
           .replace("%(inp)s", OUT + "/in_440_660.wav"))
    path = f"{OUT}/{name}.scd"
    open(path, "w").write(scd)
    code, out = sctest.sclang(path, 160)
    open(f"{OUT}/{name}.log", "w").write(out)
    if not os.path.exists(wav):
        print(out[-1500:])
        raise SystemExit("no render for " + name)
    errs = [ln for ln in out.splitlines() if "ERROR" in ln or "FAILURE" in ln]
    if errs:
        check(False, f"{name}: errors {errs[:2]}")
    return N.read_wav(wav)[0]


def spec(x, t0, t1):
    s = seg(x, t0, t1)
    sp = np.abs(np.fft.rfft(s * np.hanning(len(s)))) ** 2
    return np.fft.rfftfreq(len(s), 1 / SR), sp


def band(f, sp, f0, w=6):
    return float(sp[(f > f0 - w) & (f < f0 + w)].sum())


def db(a, b):
    return 10 * np.log10((a + 1e-20) / (b + 1e-20))


# quiet tape: no hiss, wow or flutter from the knobs; drive low; the type's own still there
BASE = dict(start=0.0, size=0.0, density=0.0, overlap=0.0, window=0.0, blend=0.0, speed=0.0, pitch=0.6)


def sc_nrt():
    print("[nrt]")
    inputs()
    x = render("load", BASE, [], 1.0)
    check(rms(x[:, 0], 0.1, 0.9) < 0.002, f"loads stopped (Freeze unlit): silent (rms {rms(x[:, 0], 0.1, 0.9):.4f})")
    x = render("run", BASE, [(0.1, dict(motor=1))], 2.0)
    f = freq(x[:, 0], 0.6, 1.9)
    check(abs(f - 440) < 3 and rms(x[:, 0], 0.6, 1.9) > 0.1, f"Freeze lit: the tape runs, the input through it "
                                                            f"({f:.1f} Hz, rms {rms(x[:, 0], 0.6, 1.9):.3f})")
    x = render("stop", BASE, [(0.1, dict(motor=1)), (2.5, dict(motor=0))], 3.2)
    check(rms(x[:, 0], 2.75, 3.15) < 0.005, f"Freeze off, snappy motor: the tape stops within 0.15 s (rms "
                                            f"{rms(x[:, 0], 2.75, 3.15):.4f})")
    x = render("stop_slow", dict(BASE, speed=1.0), [(0.1, dict(motor=1)), (3.0, dict(motor=0))], 5.0)
    fs = freq(x[:, 0], 3.85, 4.15)
    check(380 < fs < 480 and freq(x[:, 0], 2.2, 2.9) > 600, f"slow motor: winds down over 3 s (1 s in: {fs:.0f} Hz, "
                                                            f"the 660 at {freq(x[:, 0], 2.2, 2.9):.0f} before)")
    x = render("restart", BASE, [(0.1, dict(motor=1)), (3.0, dict(motor=0)), (4.0, dict(motor=1))], 6.0)
    # back at speed it reels back in to the live input: the output follows the input's 660 Hz again with ~ no delay
    f2 = freq(x[:, 0], 4.6, 5.9)
    check(abs(f2 - 660) < 4 and rms(x[:, 0], 4.6, 5.9) > 0.1, f"Freeze on again: it winds up and catches up with "
                                                              f"the input ({f2:.0f} Hz)")
    # character
    clean = render("clean", BASE, [(0.1, dict(motor=1))], 1.5)
    hot = render("drive", dict(BASE, start=1.0), [(0.1, dict(motor=1))], 1.5)
    fc, sc_ = spec(clean[:, 0], 0.5, 1.4)
    fh, sh = spec(hot[:, 0], 0.5, 1.4)
    h0, h1 = db(band(fc, sc_, 1320), band(fc, sc_, 440)), db(band(fh, sh, 1320), band(fh, sh, 440))
    check(h1 > h0 + 15, f"Start (drive): saturation (3rd harmonic {h0:.0f} -> {h1:.0f} dB)")
    wow = render("wow", dict(BASE, size=1.0), [(0.1, dict(motor=1))], 6.0)
    fw = [freq(wow[:, 0], 2.2 + 0.25 * k, 2.45 + 0.25 * k) for k in range(14)]
    fcl = [freq(clean[:, 0], 0.4 + 0.1 * k, 0.65 + 0.1 * k) for k in range(5)]
    check(np.std(fw) > 2.0 and np.std(fcl) < 0.5, f"Size (wow): the pitch drifts (spread {np.std(fw):.1f} Hz, clean "
                                                  f"{np.std(fcl):.2f})")
    fl = render("flutter", dict(BASE, density=1.0), [(0.1, dict(motor=1))], 3.0)
    ff, sf = spec(fl[:, 0], 2.2, 2.95)
    side = db(band(ff, sf, 660 + 7.3, 2) + band(ff, sf, 660 - 7.3, 2), band(ff, sf, 660, 2))
    fc2, sc2 = spec(render("clean2", BASE, [(0.1, dict(motor=1))], 3.0)[:, 0], 2.2, 2.95)
    side0 = db(band(fc2, sc2, 660 + 7.3, 2) + band(fc2, sc2, 660 - 7.3, 2), band(fc2, sc2, 660, 2))
    check(side > side0 + 6 and side < -6, f"Density (flutter): sidebands at the flutter rate, under the note ({side0:.0f} -> {side:.0f} dB)")
    old = render("age", dict(BASE, start=1.0, window=1.0), [(0.1, dict(motor=1))], 1.5)
    fo, so = spec(old[:, 0], 0.5, 1.4)
    hiA = db(float(sh[fh > 2500].sum()), float(sh.sum()))
    hiB = db(float(so[fo > 2500].sum()), float(so.sum()))
    check(hiB < hiA - 10, f"Window (age): the highs go ({hiA:.0f} -> {hiB:.0f} dB above 2.5 kHz)")
    # the loop: recorded 0.5-1.5 s (440), played from 2 s with Blend up while the input is 660
    ev = [(0.1, dict(motor=1)), (0.5, dict(rec=1, t_newloop=1)), (1.5, dict(rec=0)),
          (1.6, dict(looplen=48000, loopon=1, blend=1.0))]
    x = render("loop", BASE, ev, 4.0)
    fl1 = freq(x[:, 0], 2.2, 3.9)
    check(abs(fl1 - 440) < 4, f"the loop: the recorded 440 Hz plays round while the input has moved on ({fl1:.0f} Hz)")
    x = render("loop_pitch", BASE, ev + [(2.0, dict(pitch=0.8))], 4.0)
    fp = freq(x[:, 0], 2.6, 3.9)
    check(abs(fp - 880) < 8, f"Pitch: the loop's tape speed, an octave up ({fp:.0f} Hz)")
    ev2 = [(0.1, dict(motor=1)), (0.5, dict(rec=1, t_newloop=1)), (1.0, dict(rec=0)),
           (1.1, dict(looplen=24000, loopon=1, blend=1.0))]
    worn = render("wear", dict(BASE, overlap=1.0), ev2, 12.0)
    keep = render("nowear", BASE, ev2, 12.0)
    a1, a2 = rms(worn[:, 0], 2.0, 3.0), rms(worn[:, 0], 10.5, 11.5)
    b1, b2 = rms(keep[:, 0], 2.0, 3.0), rms(keep[:, 0], 10.5, 11.5)
    check(a2 < 0.6 * a1, f"Overlap (wear) up: the loop decays pass by pass (rms {a1:.3f} -> {a2:.3f} after ~17 passes)")
    check(abs(b2 - b1) < 0.1 * b1, f"Overlap 0: the loop doesn't wear ({b1:.3f} -> {b2:.3f})")
    od = render("overdub", BASE, ev + [(2.5, dict(odub=1)), (3.5, dict(odub=0))], 5.0)
    fo2, so2 = spec(od[:, 0], 3.7, 4.9)
    check(band(fo2, so2, 660) > 0.1 * band(fo2, so2, 440), "Source (overdub): the input's 660 Hz is on the loop too")
    # a dropout glitch, hiss
    g = render("glitch", BASE, [(0.1, dict(motor=1)), (1.0, dict(gtype=0, t_glitch=1))], 1.6)
    check(rms(g[:, 0], 1.03, 1.1) < 0.2 * rms(g[:, 0], 0.6, 0.95), f"Reset: a dropout ({rms(g[:, 0], 1.03, 1.1):.3f} vs "
                                                                   f"{rms(g[:, 0], 0.6, 0.95):.3f})")
    h = render("hiss", dict(BASE, start_alt=1.0), [(0.1, dict(motor=1)), (1.5, dict(motor=0))], 2.5)
    fq, sq = spec(h[:, 0], 0.6, 1.4)
    f0_, s0_ = spec(clean[:, 0], 0.6, 1.4)
    hh = db(float(sq[fq > 3000].sum()), float(s0_[f0_ > 3000].sum()))
    check(hh > 15, f"alt Start: hiss (energy above 3 kHz +{hh:.0f} dB)")
    check(rms(h[:, 0], 2.0, 2.45) < 0.003, "... which stops with the tape")
    d = render("dictaphone", BASE, [(0.1, dict(motor=1))], 1.5, tape=3)
    check(np.abs(d[:, 0] - d[:, 1]).max() < 1e-4, "the dictaphone: mono (one head)")
    # everything moving
    ev = [(0.1, dict(motor=1)), (0.5, dict(rec=1, t_newloop=1)), (1.2, dict(rec=0)),
          (1.3, dict(looplen=33600, loopon=1))]
    for k in range(30):
        ev.append((1.4 + 0.2 * k, dict(start=(k * 0.29) % 1, size=(k * 0.17) % 1, density=(k * 0.23) % 1,
                                       overlap=(k * 0.31) % 1, window=(k * 0.19) % 1, blend=(k * 0.37) % 1,
                                       pitch=0.4 + (k * 0.07) % 0.4, speed=(k * 0.13) % 1, start_alt=(k * 0.41) % 1,
                                       size_alt=(k * 0.11) % 1, density_alt=(k * 0.43) % 1,
                                       window_alt=(k * 0.21) % 1, blend_alt=(k * 0.33) % 1, odub=k % 3 == 1,
                                       motor=k % 9 != 4, gtype=k % 3, t_glitch=k % 4 == 0)))
    x = render("level", BASE, ev, 7.5, tape=4)
    pk = float(np.abs(x).max())
    check(not np.isnan(x).any() and pk <= 0.96 and rms(x[:, 0], 1.5, 7.3) > 0.01,
          f"everything moving (wire recorder): bounded, no NaN, not silent (peak {pk:.3f})")


WRAP = """(
Server.local.options.numInputBusChannels = 2;
Server.local.options.numOutputBusChannels = 2;
s = Server.default;
("NEBTEST port " ++ thisProcess.openUDPPort(3000)).postln;
~tdLog = true;
OSCdef(\\nebtest_cpu, { ("NEBTEST cpu " ++ s.avgCPU.round(0.1) ++ " peak " ++ s.peakCPU.round(0.1)).postln },
    '/nebtest/cpu', recvPort: 3000);
"%s".load;
)
"""


def sc_buttons():
    print("[buttons]")
    os.makedirs(OUT, exist_ok=True)
    fd, w = tempfile.mkstemp(suffix=".scd")
    with os.fdopen(fd, "w") as f:
        f.write(WRAP % PATCH)
    env = dict(os.environ, PATH=sctest.SC_DIR + os.pathsep + os.environ.get("PATH", ""))
    p = subprocess.Popen([sctest.SCLANG, w], cwd=sctest.SC_DIR, env=env, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, errors="replace")
    lines = []
    th = threading.Thread(target=lambda: [lines.append(ln.rstrip()) for ln in p.stdout], daemon=True)
    th.start()
    end = time.time() + 60
    while time.time() < end and not any("17_sc_tapedeck running" in ln for ln in lines):
        time.sleep(0.1)
    sock = scsender.ScSend()

    def send(name, v):
        sock.sock.sendto(scsender.osc_message("/neb/" + name, v), (sock.host, sock.sport))

    def tap(name):
        send(name, 1)
        time.sleep(0.15)
        send(name, 0)
        time.sleep(0.35)
    try:
        for n, v in [("record", 0), ("freeze", 0), ("filestate", 0), ("source", 0)]:
            send(n, v)
        tap("filestate")                    # in the first second: ignored
        time.sleep(1.0)
        send("freeze", 1)                   # start
        time.sleep(0.3)
        send("record", 1)                   # a 1.2 s loop
        time.sleep(1.2)
        send("record", 0)
        time.sleep(0.4)
        for _ in range(5):                  # all five types, round to cassette
            tap("filestate")
        tap("reset")
        send("freeze", 0)                   # stop
        time.sleep(0.3)
        sock.sock.sendto(scsender.osc_message("/nebtest/cpu", 0), ("127.0.0.1", 3000))
        time.sleep(0.3)
    finally:
        sock.close()
        p.kill()
        subprocess.run(["taskkill", "/F", "/IM", "scsynth.exe"], capture_output=True)
        th.join(2)
        os.remove(w)
    open(OUT + "/buttons.log", "w").write("\n".join(lines))
    ev = [ln for ln in lines if ln.startswith("sc_tapedeck ") or ln.startswith("TDLOG")]
    ev = [re.sub(r"TDLOG glitch \w+", "TDLOG glitch", e) for e in ev]
    ev = [re.sub(r"loop \((1\.[0-9])", lambda m: "loop (1.2" if 1.1 <= float(m.group(1)) <= 1.3 else m.group(0), e)
          for e in ev]
    errs = [ln for ln in lines if "ERROR" in ln]
    check(not errs, f"no sclang errors ({errs[:2]})")
    want = ["sc_tapedeck tape stop", "sc_tapedeck tape start", "sc_tapedeck recording a loop",
            "sc_tapedeck loop (1.2 s)", "sc_tapedeck tape type 3 VHS", "sc_tapedeck tape type 4 dictaphone",
            "sc_tapedeck tape type 5 wire recorder", "sc_tapedeck tape type 1 reel-to-reel",
            "sc_tapedeck tape type 2 cassette", "TDLOG glitch", "sc_tapedeck tape stop"]
    check(ev == want, "load stopped; first-second edge ignored; Freeze = start; Record twice = a 1.2 s loop; File = "
                      "the five tape types in turn; Reset = a glitch; Freeze = stop:\n       %s" % ev)
    cpu = [ln for ln in lines if ln.startswith("NEBTEST cpu")]
    print("  info " + (cpu[0] if cpu else "no CPU reading") + " (scsynth on the PC, %)")


def sc_syntax():
    print("[syntax]")
    check(sctest.check([PATCH]) == 0, "sclang compiles 17_sc_tapedeck.scd")


if __name__ == "__main__":
    want = sys.argv[1:] or ["syntax", "nrt", "buttons"]
    for w in want:
        globals()["sc_" + w]()
    print(f"\n{len(FAILS)} failure(s)" + ("".join("\n  " + f for f in FAILS) if FAILS else ""))
    sys.exit(1 if FAILS else 0)
