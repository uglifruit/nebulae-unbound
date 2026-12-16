#!/usr/bin/env python3
"""Tests of sc/16_sc_turntable.scd in SuperCollider 3.10.4 + sc3-plugins (the module's versions) on the PC.

  python tools/sc_turntable_tests.py [syntax logic nrt buttons]

  syntax   sclang compiles the file
  logic    in sclang (no server): every scratch pattern's hand path starts and ends at 0, stays within 0.35 s, fits
           the envelope size and lasts the pattern; the fader only opens and closes, and cuts where each pattern
           should; Speed's zones and random; pattern length (alt Density); the records folder's audio files, sorted
  nrt      the deck synth with a test record (a 440 Hz tone; a rising sweep, so direction shows): the motor spins up
           to speed, Pitch, the stop (short and long torque), the hand forward and backwards, letting go, patterns
           (sound only while they run with the motor off; forward's fader cuts the returns), the locked groove,
           needle drop, a new record, the filter, wear moves with the platter, everything moving bounded
  buttons  live, driven by the firmware's OSC sender, with a records folder of two files: File tap / hold, a dubplate,
           Freeze = motor, Source = needle drop, Reset = a pattern, the hand grabbing and letting go, the first-second
           guard, the CPU
Renders and logs go to firmware/dist/sc_turntable/.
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

PATCH = os.path.join(ROOT, "sc", "16_sc_turntable.scd").replace("\\", "/")
OUT = os.path.join(ROOT, "firmware", "dist", "sc_turntable").replace("\\", "/")
SR = 48000
FAILS = []


def check(ok, msg):
    print(("  ok   " if ok else "  FAIL ") + msg)
    if not ok:
        FAILS.append(msg)


LOGIC = r"""
~nrtTest = true;
thisProcess.interpreter.executeFile("%(patch)s");
~say = { |ok, msg| ((if(ok, { "TTTEST ok   " }, { "TTTEST FAIL " })) ++ msg).postln };
~ok = true; ~msgs = [];
8.do { |i|
	var d = ~patDefs.(i, 0.5), he = ~ttEnv.(d[0], 0.5), fe = ~ttEnv.(d[1], 0.5, true);
	var hl = he.levels, fl = fe.levels;
	var good = (hl.first == 0) and: { hl.last == 0 } and: { hl.every { |v| (v >= -0.001) and: { v <= 0.35 } } }
		and: { he.times.size == 48 } and: { fe.times.size == 48 } and: { (he.times.sum - 0.5).abs < 1e-6 }
		and: { fe.times.sum <= 0.504 } and: { fl.every { |v| (v == 0) or: { v == 1 } } };
	if(good.not, { ~ok = false; ~msgs = ~msgs.add(~patNames[i]) });
};
~say.(~ok, "8 patterns: the hand path from 0 back to 0 within 0.35 s, 48 segments, lasting the pattern; the fader 0/1 " ++ ~msgs);
// the fader where it should cut: value of the fader points at t
~fat = { |pts, t| var v = pts[0][1]; pts.do { |p| if(p[0] <= t, { v = p[1] }) }; v };
~say.([0, 3, 4].every { |i| ~patDefs.(i, 0.5)[1].every { |p| p[1] == 1 } }, "baby, tear, scribble: the fader stays open");
~fw = ~patDefs.(1, 0.5)[1];
~say.([0.1, 0.6].every { |t| ~fat.(~fw, t) == 1 } and: { [0.3, 0.45, 0.8, 0.95].every { |t| ~fat.(~fw, t) == 0 } },
	"forward: open on the pushes, cut on the returns");
~tf = ~patDefs.(5, 0.5)[1];
~say.((1..15).every { |k| ~fat.(~tf, (k / 16) + 0.01) == (if(k.odd, 0, 1)) }, "transformer: 16 on/off steps");
~cr = ~patDefs.(7, 0.5)[1];
~say.((~cr.count { |p| p[1] == 0 } == 16) and: { ~fat.(~cr, 0.09) == 0 } and: { ~fat.(~cr, 0.13) == 1 },
	"crab: 8 clicks of 25 ms");
~fl = ~patDefs.(6, 0.5)[1];
~say.(~cr.size > ~fl.size and: { ~fat.(~fl, 0.23) == 0 } and: { ~fat.(~fl, 0.4) == 1 }, "flare: 2 clicks");
// Speed's zones, random, pattern length
~ctl[\speed] = 0; ~a = ~patIndex.(); ~ctl[\speed] = 0.5; ~b = ~patIndex.(); ~ctl[\speed] = 0.88; ~c = ~patIndex.();
~say.([~a, ~b, ~c] == [0, 4, 7], "Speed: baby at the bottom, scribble at the centre, crab below the top (" ++ [~a, ~b, ~c] ++ ")");
~ctl[\speed] = 1; ~r = Array.fill(80, { ~patIndex.() }).asSet;
~say.((~r.size >= 6) and: { ~r.every { |v| v < 8 } }, "Speed at the top: random, any of the 8 (" ++ ~r.size ++ " seen)");
~ctl[\density_alt] = 0; ~p1 = ~patBeats.(); ~ctl[\density_alt] = 1; ~p4 = ~patBeats.(); ~ctl[\density_alt] = 0.4; ~p2 = ~patBeats.();
~say.([~p1, ~p4, ~p2] == [1, 4, 2], "alt Density: pattern length 1 / 4 / 2 beats");
// the records folder
~f = ~ttFindFiles.("%(dir)s").collect(_.basename);
~say.(~f == ["a.wav", "b.FLAC", "d.aif"], "records: the audio files, sorted (" ++ ~f ++ ")");
"TTTEST done".postln;
0.exit;
"""


def sc_syntax():
    print("[syntax]")
    check(sctest.check([PATCH]) == 0, "sclang compiles 16_sc_turntable.scd")


def sc_logic():
    print("[logic]")
    d = OUT + "/records_logic"
    os.makedirs(d, exist_ok=True)
    for f in os.listdir(d):
        os.remove(os.path.join(d, f))
    for n in ("d.aif", "a.wav", "c.txt", "b.FLAC"):
        open(os.path.join(d, n), "w").write("x")
    path = OUT + "/logic.scd"
    open(path, "w").write(LOGIC.replace("%(patch)s", PATCH).replace("%(dir)s", d))
    code, out = sctest.sclang(path, 120)
    open(OUT + "/logic.log", "w").write(out)
    for ln in out.splitlines():
        if ln.startswith("TTTEST ok") or ln.startswith("TTTEST FAIL"):
            check(ln.startswith("TTTEST ok"), ln[12:])
    errs = [ln for ln in out.splitlines() if "ERROR" in ln]
    check("TTTEST done" in out and not errs, f"logic script ran to the end ({errs[:2]})")


# ---- NRT: the deck synth on its own. `events` = [(t, sclang list of n_set pairs, or a pattern)] ----------------------
NRT = r"""
~nrtTest = true;
thisProcess.interpreter.executeFile("%(patch)s");
~rows = ~neb.defs.collect { |d| [0.0, ['/d_recv', d.asBytes]] };
~rows = ~rows ++ [[0.0, [\b_allocRead, 0, "%(rec)s"]], [0.0, [\b_allocRead, 1, "%(rec2)s"]],
	[0.01, [\s_new, \tt_deck, 1000, 0, 0, \buf, 0, \frames, %(frames)d] ++ %(init)s]];
~pat = { |t, i, dur|
	var d = ~patDefs.(i, dur), pa = ~ttEnv.(d[0], dur).asArray, fa = ~ttEnv.(d[1], dur, true).asArray;
	~rows = ~rows ++ [[t, [\n_setn, 1000, \penv, pa.size] ++ pa], [t, [\n_setn, 1000, \fenv, fa.size] ++ fa],
		[t, [\n_set, 1000, \pdur, dur, \t_pat, 1]]];
};
%(events)s
~rows = ~rows.add([%(dur)s, [\c_set, 0, 0]]);
~score = Score(~rows);
~opts = ServerOptions.new.numOutputBusChannels_(2).numInputBusChannels_(2).memSize_(65536);
~score.recordNRT(outputFilePath: "%(wav)s", inputFilePath: "%(inp)s", sampleRate: 48000, headerFormat: "WAV",
	sampleFormat: "float", options: ~opts, duration: %(dur)s, action: { "SCNRT done".postln; 0.exit });
SystemClock.sched(120, { "SCNRT timeout".postln; 1.exit; nil });
"""


def inputs():
    os.makedirs(OUT, exist_ok=True)
    t = np.arange(8 * SR) / SR
    tone = (0.4 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)
    N.write_wav(OUT + "/rec_tone.wav", [tone, tone])
    # a rising exponential sweep, 200 -> 1600 Hz over 8 s: forward = rising, backwards = falling
    ph = 2 * np.pi * 200 * 8 / np.log(8) * (8 ** (t / 8) - 1)
    sw = (0.4 * np.sin(ph)).astype(np.float32)
    N.write_wav(OUT + "/rec_sweep.wav", [sw, sw])
    sil = np.zeros(8 * SR, dtype=np.float32)
    N.write_wav(OUT + "/in_silent.wav", [sil, sil])


def sets(**kw):
    return "[" + ", ".join("\\%s, %r" % (k, float(v)) for k, v in kw.items()) + "]"


def render(name, init, events, dur, rec="tone", rec2="sweep"):
    """events: list of (t, dict) n_sets or (t, ('pat', i, dur)) patterns, or raw sclang lines (str)."""
    lines = []
    for e in events:
        if isinstance(e, str):
            lines.append(e)
        elif isinstance(e[1], tuple):
            lines.append("~pat.(%r, %d, %r);" % (float(e[0]), e[1][1], float(e[1][2])))
        else:
            lines.append("~rows = ~rows.add([%r, [\\n_set, 1000] ++ %s]);" % (float(e[0]), sets(**e[1])))
    wav = f"{OUT}/{name}.wav"
    if os.path.exists(wav):
        os.remove(wav)
    scd = (NRT.replace("%(patch)s", PATCH).replace("%(rec)s", f"{OUT}/rec_{rec}.wav")
           .replace("%(rec2)s", f"{OUT}/rec_{rec2}.wav").replace("%(frames)d", str(8 * SR))
           .replace("%(init)s", sets(**init)).replace("%(events)s", "\n".join(lines)).replace("%(dur)s", repr(float(dur)))
           .replace("%(wav)s", wav).replace("%(inp)s", OUT + "/in_silent.wav"))
    path = f"{OUT}/{name}.scd"
    open(path, "w").write(scd)
    code, out = sctest.sclang(path, 150)
    open(f"{OUT}/{name}.log", "w").write(out)
    if not os.path.exists(wav):
        print(out[-1500:])
        raise SystemExit("no render for " + name)
    errs = [ln for ln in out.splitlines() if "ERROR" in ln or "FAILURE" in ln]
    if errs:
        check(False, f"{name}: errors {errs[:2]}")
    return N.read_wav(wav)[0][:, 0]


def seg(x, t0, t1):
    return x[int(t0 * SR):int(t1 * SR)]


def rms(x, t0, t1):
    s = seg(x, t0, t1)
    return float(np.sqrt(np.mean(s ** 2))) if len(s) else 0.0


def freq(x, t0, t1):
    """The dominant frequency (FFT peak, parabolic) of x between t0 and t1."""
    s = seg(x, t0, t1)
    s = s * np.hanning(len(s))
    n = 1 << int(np.ceil(np.log2(len(s) * 8)))
    sp = np.abs(np.fft.rfft(s, n))
    sp[:int(40 * n / SR)] = 0
    k = int(np.argmax(sp))
    if 0 < k < len(sp) - 1:
        a, b, c = sp[k - 1], sp[k], sp[k + 1]
        k = k + 0.5 * (a - c) / (a - 2 * b + c)
    return k * SR / n


def centroid(x, t0, t1):
    s = seg(x, t0, t1)
    sp = np.abs(np.fft.rfft(s * np.hanning(len(s)))) ** 2
    f = np.fft.rfftfreq(len(s), 1 / SR)
    return float((sp * f).sum() / (sp.sum() + 1e-20))


BASE = dict(pitch=0.6, size=0.0, density=0, overlap=0, window=0.5, blend=1)


def hand_ramp(t0, t1, v0, v1, step=0.01):
    ev, n = [], int(round((t1 - t0) / step))
    for k in range(n + 1):
        ev.append((t0 + k * step, dict(hand=v0 + (v1 - v0) * k / n)))
    return ev


def sc_nrt():
    print("[nrt]")
    inputs()
    # the motor
    x = render("motor", BASE, [(0.2, dict(motor=1))], 2.0)
    f = freq(x, 1.0, 1.9)
    check(abs(f - 440) < 3, f"Freeze lit: the motor spins up to speed (440 Hz record: {f:.1f} Hz)")
    check(rms(x, 0.02, 0.18) < 1e-4, "motor off at load: silent")
    x = render("pitch", dict(BASE, pitch=0.8), [(0.2, dict(motor=1))], 2.0)
    f = freq(x, 1.0, 1.9)
    check(abs(f - 880) < 6, f"Pitch +0.2 (1 octave): {f:.1f} Hz (880)")
    # spin-up and stop times
    slow = render("spinup_slow", dict(BASE, size=1.0), [(0.2, dict(motor=1))], 3.0)
    fq = freq(slow, 1.3, 1.5)
    check(150 < fq < 300, f"Size fully clockwise: a slow belt spin-up (at 1.2 s: {fq:.0f} Hz, of 440)")
    x = render("stop_fast", BASE, [(0.2, dict(motor=1)), (2.0, dict(motor=0))], 3.0)
    check(rms(x, 2.45, 2.9) < 0.002 and rms(x, 1.5, 1.9) > 0.1,
          f"Freeze off, Size 0: stops within 0.3 s (rms {rms(x, 1.5, 1.9):.3f} -> {rms(x, 2.45, 2.9):.5f})")
    x = render("stop_slow", dict(BASE, size=1.0), [(0.2, dict(motor=1)), (3.5, dict(motor=0))], 5.0)
    fs = freq(x, 4.35, 4.65)
    check(320 < fs < 400, f"Size fully clockwise: a slow slowdown (1 s after the stop: {fs:.0f} Hz, ~330-385)")
    # the hand (sweep record: forward = rising, backwards = falling); motor off
    ev = [(0.2, dict(grab=1))] + hand_ramp(0.3, 1.3, 0.0, 1.0) + hand_ramp(1.5, 2.5, 1.0, 0.0) + [(2.6, dict(grab=0))]
    x = render("hand", dict(BASE, frames=8 * SR), ev, 3.2, rec="sweep")
    a, b = freq(x, 0.5, 0.75), freq(x, 0.95, 1.2)
    c, d = freq(x, 1.7, 1.95), freq(x, 2.1, 2.35)
    check(b > a * 1.08 and 200 < a < 300, f"the hand forward (a turn in 1 s = normal speed): the sweep rises "
                                          f"({a:.0f} -> {b:.0f} Hz)")
    check(d < c / 1.08, f"the hand backwards: the sweep falls ({c:.0f} -> {d:.0f} Hz)")
    check(rms(x, 2.75, 3.15) < 1e-3, "let go with the motor off: the record stops")
    ev = [(0.2, dict(motor=1)), (1.0, dict(grab=1, hand=0.0))] + hand_ramp(1.0, 1.5, 0.0, 0.25) + [(1.5, dict(grab=0))]
    x = render("letgo", BASE, ev, 2.6)
    f1, f2 = freq(x, 1.1, 1.4), freq(x, 2.0, 2.5)
    check(abs(f1 - 220) < 8 and abs(f2 - 440) < 3, f"motor on: the hand at half speed ({f1:.0f} Hz), let go = back "
                                                   f"to motor speed ({f2:.0f} Hz)")
    # the hand in the module's 5.3 ms steps at half speed: no buzz at the step rate (189 Hz sidebands)
    ev = [(0.2, dict(grab=1, hand=0.0))] + hand_ramp(0.3, 1.8, 0.0, 0.75, step=0.0053)
    x = render("handsteps", BASE, ev, 2.0)
    s_ = seg(x, 0.8, 1.7) * np.hanning(int(0.9 * SR))
    sp = np.abs(np.fft.rfft(s_)) ** 2
    f_ = np.fft.rfftfreq(len(s_), 1 / SR)
    pk = float(sp[(f_ > 210) & (f_ < 230)].sum())
    side = max(float(sp[(f_ > c - 8) & (f_ < c + 8)].sum()) for c in (220 - 189, 220 + 189))
    check(10 * np.log10(side / pk) < -30, f"the hand in 5.3 ms steps: no buzz (sidebands at the step rate "
                                          f"{10 * np.log10(side / pk):.0f} dB)")
    # patterns with the motor off: sound while they run
    x = render("baby", BASE, [(1.0, ("pat", 0, 0.5))], 2.2)
    check(rms(x, 1.0, 1.5) > 0.08 and rms(x, 1.65, 2.1) < 1e-3 and rms(x, 0.2, 0.9) < 1e-4,
          f"Reset, baby, motor off: sound during the pattern only (rms {rms(x, 1.0, 1.5):.3f}, after "
          f"{rms(x, 1.65, 2.1):.5f})")
    x = render("forward", BASE, [(1.0, ("pat", 1, 1.0))], 2.2)
    push = rms(x, 1.02, 1.18) + rms(x, 1.52, 1.68)
    back = rms(x, 1.25, 1.45) + rms(x, 1.75, 1.95)
    check(back < 0.05 * push, f"forward: the fader cuts the returns ({back:.4f} vs {push:.3f} on the pushes)")
    x = render("transformer", BASE, [(1.0, ("pat", 5, 1.0))], 2.2)
    env = np.array([rms(x, 1.0 + k / 64, 1.0 + (k + 1) / 64) for k in range(64)])
    on = env > 0.3 * env.max()
    opens = int(np.count_nonzero(np.diff(on.astype(int)) == 1))
    check(7 <= opens <= 8, f"transformer: the fader stutters ({opens} openings in the beat; 8 on/off pairs)")
    # the locked groove (sweep: it stops rising), needle drop (back to 200 Hz), a new record
    x = render("loop", BASE, [(0.2, dict(motor=1)), (2.0, dict(density=1.0))], 4.0, rec="sweep")
    s = seg(x, 2.5, 3.5)
    lag = int(0.08 * SR)
    ac = float(np.dot(s[:-lag], s[lag:]) / np.dot(s, s))
    check(ac > 0.7, f"Density fully clockwise: an 0.08 s locked groove (repeats: {ac:.2f})")
    f0, f1 = freq(x, 1.5, 1.95), freq(x, 3.5, 3.95)
    check(abs(f1 - f0) / f0 < 0.15, f"... and the sweep stops rising there ({f0:.0f} vs {f1:.0f} Hz later)")
    x = render("drop", BASE, [(0.2, dict(motor=1)), (3.0, dict(t_drop=1))], 3.6, rec="sweep")
    fa, fb = freq(x, 2.6, 2.95), freq(x, 3.05, 3.3)
    check(fb < 240 and fa > 300, f"Source: needle drop, back to the top ({fa:.0f} -> {fb:.0f} Hz; the sweep starts at 200)")
    x = render("newrec", BASE, [(0.2, dict(motor=1)), (1.5, dict(buf=1, frames=8 * SR, t_new=1))], 2.5)
    fa, fb = freq(x, 1.0, 1.45), freq(x, 1.6, 1.85)
    check(abs(fa - 440) < 3 and fb < 230, f"a new record: the sweep from its top ({fa:.0f} -> {fb:.0f} Hz)")
    # the filter, wear
    lo = render("lp", dict(BASE, window=0.0), [(0.2, dict(motor=1))], 1.5, rec="sweep")
    mid = render("flat", BASE, [(0.2, dict(motor=1))], 1.5, rec="sweep")
    check(rms(lo, 0.8, 1.4) < 0.3 * rms(mid, 0.8, 1.4), f"Window left: low-pass (rms {rms(lo, 0.8, 1.4):.3f} vs "
                                                         f"{rms(mid, 0.8, 1.4):.3f})")
    hi = render("hp", dict(BASE, window=1.0), [(0.2, dict(motor=1))], 1.5, rec="sweep")
    check(rms(hi, 0.8, 1.4) < 0.3 * rms(mid, 0.8, 1.4), f"Window right: high-pass (rms {rms(hi, 0.8, 1.4):.3f})")
    x = render("wear", dict(BASE, overlap=1.0), [(0.2, dict(motor=1)), (2.0, dict(motor=0))], 3.5)
    clean = render("motor", BASE, [(0.2, dict(motor=1))], 2.0)

    def highs(y, t0, t1):
        s_ = seg(y, t0, t1)
        sp = np.abs(np.fft.rfft(s_ * np.hanning(len(s_)))) ** 2
        f_ = np.fft.rfftfreq(len(s_), 1 / SR)
        return 10 * np.log10(float(sp[f_ > 3000].sum()) / float(sp.sum()) + 1e-20)
    check(highs(x, 1.0, 1.9) > highs(clean, 1.0, 1.9) + 20, f"Overlap: crackle and hiss (energy above 3 kHz "
                                                          f"{highs(clean, 1.0, 1.9):.0f} -> {highs(x, 1.0, 1.9):.0f} dB)")
    check(rms(x, 2.8, 3.4) < 2e-3, f"... and they stop with the record (rms {rms(x, 2.8, 3.4):.5f})")
    # everything moving
    ev = [(0.2, dict(motor=1))]
    for k in range(30):
        ev.append((0.3 + 0.2 * k, dict(pitch=0.4 + (k * 0.07) % 0.4, size=(k * 0.29) % 1, density=(k * 0.17) % 1,
                                       overlap=(k * 0.23) % 1, window=(k * 0.31) % 1, blend=(k * 0.19) % 1,
                                       size_alt=(k * 0.37) % 1, overlap_alt=(k * 0.13) % 1,
                                       window_alt=(k * 0.43) % 1, grab=k % 4 == 1, hand=(k * 0.11) % 1,
                                       motor=k % 7 != 3)))
        if k % 5 == 2:
            ev.append((0.35 + 0.2 * k, ("pat", k % 8, 0.4)))
    x = render("level", BASE, ev, 6.5, rec="sweep")
    pk = float(np.abs(x).max())
    check(not np.isnan(x).any() and pk <= 0.96 and rms(x, 0.5, 6.3) > 0.01,
          f"everything moving: bounded, no NaN, not silent (peak {pk:.3f})")


# ---- live buttons --------------------------------------------------------------------------------------------------
WRAP = """(
Server.local.options.numInputBusChannels = 2;
Server.local.options.numOutputBusChannels = 2;
s = Server.default;
("NEBTEST port " ++ thisProcess.openUDPPort(3000)).postln;
~ttDir = "%s";
~ttLog = true;
OSCdef(\\nebtest_cpu, { ("NEBTEST cpu " ++ s.avgCPU.round(0.1) ++ " peak " ++ s.peakCPU.round(0.1)).postln },
    '/nebtest/cpu', recvPort: 3000);
"%s".load;
)
"""


def sc_buttons():
    print("[buttons]")
    inputs()
    d = OUT + "/records_live"
    os.makedirs(d, exist_ok=True)
    for f in os.listdir(d):
        os.remove(os.path.join(d, f))
    t = np.arange(3 * SR) / SR
    N.write_wav(d + "/a_tone.wav", [(0.3 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)] * 2)
    mono = (0.3 * np.sin(2 * np.pi * 330 * t)).astype(np.float32)
    N.write_wav(d + "/b_mono.wav", [mono])
    fd, w = tempfile.mkstemp(suffix=".scd")
    with os.fdopen(fd, "w") as f:
        f.write(WRAP % (d, PATCH))
    env = dict(os.environ, PATH=sctest.SC_DIR + os.pathsep + os.environ.get("PATH", ""))
    p = subprocess.Popen([sctest.SCLANG, w], cwd=sctest.SC_DIR, env=env, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, errors="replace")
    lines = []
    th = threading.Thread(target=lambda: [lines.append(ln.rstrip()) for ln in p.stdout], daemon=True)
    th.start()
    end = time.time() + 60
    while time.time() < end and not any("16_sc_turntable running" in ln for ln in lines):
        time.sleep(0.1)
    sock = scsender.ScSend()

    def send(name, v):
        sock.sock.sendto(scsender.osc_message("/neb/" + name, v), (sock.host, sock.sport))

    def tap(name, hold=0.15):
        send(name, 1)
        time.sleep(hold)
        send(name, 0)
        time.sleep(0.4)
    try:
        for n, v in [("record", 0), ("source", 0), ("filestate", 0), ("speed", 0), ("start", 0.5)]:
            send(n, v)
        tap("filestate")                    # in the first second: ignored
        time.sleep(1.0)
        tap("filestate")                    # record 2 (mono)
        tap("filestate", 1.4)               # held: no dubplate yet
        send("record", 1)                   # a dubplate of 0.8 s
        time.sleep(0.8)
        send("record", 0)
        time.sleep(0.5)
        tap("filestate")                    # record 1 again (wraps)
        tap("filestate", 1.4)               # held: the dubplate
        send("source", 1)                   # needle drop
        time.sleep(0.3)
        send("freeze", 1)                   # motor on
        time.sleep(0.3)
        tap("reset")                        # a pattern (Speed 0 = baby)
        for k in range(20):                 # the hand: Start turned for 0.4 s, then left
            send("start", 0.5 + k * 0.01)
            time.sleep(0.02)
        time.sleep(0.5)
        sock.sock.sendto(scsender.osc_message("/nebtest/cpu", 0), ("127.0.0.1", 3000))
        time.sleep(0.3)
    finally:
        sock.close()
        p.kill()
        subprocess.run(["taskkill", "/F", "/IM", "scsynth.exe"], capture_output=True)
        th.join(2)
        os.remove(w)
    open(OUT + "/buttons.log", "w").write("\n".join(lines))
    ev = [ln for ln in lines if ln.startswith("sc_turntable ") or ln.startswith("TTLOG")]
    errs = [ln for ln in lines if "ERROR" in ln]
    check(not errs, f"no sclang errors ({errs[:2]})")
    want = ["sc_turntable record 1 a_tone.wav (3.0 s)", "sc_turntable record 2 b_mono.wav (3.0 s)",
            "sc_turntable no dubplate yet", "sc_turntable cutting a dubplate", "sc_turntable dubplate (0.8 s)",
            "sc_turntable record 1 a_tone.wav (3.0 s)", "sc_turntable dubplate (0.8 s)",
            "sc_turntable needle drop", "sc_turntable motor on", "sc_turntable pattern baby",
            "TTLOG grab", "TTLOG let go"]
    got = [re.sub(r"\((0\.[0-9]) s\)", lambda m: "(0.8 s)" if 0.7 <= float(m.group(1)) <= 0.9 else m.group(0), e)
           for e in ev]
    check(got == want, "load = record 1; first-second edge ignored; tap = record 2 (mono); held, no dubplate; a "
                       "0.8 s dubplate goes on; tap wraps to record 1; held = the dubplate; Source = needle drop; "
                       "Freeze = motor on; Reset = baby; Start turned = grab, then let go:\n       %s" % got)
    cpu = [ln for ln in lines if ln.startswith("NEBTEST cpu")]
    print("  info " + (cpu[0] if cpu else "no CPU reading") + " (scsynth on the PC, %)")


if __name__ == "__main__":
    want = sys.argv[1:] or ["syntax", "logic", "nrt", "buttons"]
    for w in want:
        globals()["sc_" + w]()
    print(f"\n{len(FAILS)} failure(s)" + ("".join("\n  " + f for f in FAILS) if FAILS else ""))
    sys.exit(1 if FAILS else 0)
