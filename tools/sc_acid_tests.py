#!/usr/bin/env python3
"""Tests of sc/15_sc_acid.scd in SuperCollider 3.10.4 + sc3-plugins (the module's versions) on the PC.

  python tools/sc_acid_tests.py [syntax logic nrt live liveq buttons]

  syntax   sclang compiles the file
  logic    the line in sclang (no server): 16 steps from the root; every note in its scale for all 17 scales
           (chromatic leaves natural minor); a File tap keeps the line's shape; Pitch transposes; alt Window =
           length; the alt dice at 0 = as generated, up = more rests / slides / accents / octave jumps, and turning
           back restores the line; Freeze locks, unlit it mutates about once per 16 steps (never step 1); slides
           hold the gate and the next step glides; a slide into a rest is an ordinary note; new line and swap
  nrt      renders through the real voice: bounded at the loudest settings, cutoff brightens, square has no even
           harmonics, accents hit harder, a slide holds the note where a plain step falls silent, drive thickens,
           Source puts the input (a 220 Hz tone) through the filter
  live     the clock, as sc_pattern's test (the same PLL): every step on its pulse, none doubled or skipped, it
           carries on when the clock stops, a restart is the line's start (liveq: pulses on the 5.3 ms poll grid)
  buttons  live, driven by the firmware's OSC sender: a File tap = the next scale, File held 1 s = a new line and
           no scale change, each Record change = a swap, edges in the first second ignored
Renders and logs go to firmware/dist/sc_acid/.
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
import sc_pattern_tests as T   # noqa: E402
import scsender             # noqa: E402

PATCH = os.path.join(ROOT, "sc", "15_sc_acid.scd").replace("\\", "/")
OUT = os.path.join(ROOT, "firmware", "dist", "sc_acid").replace("\\", "/")
SR = 48000
FAILS = T.FAILS
check = T.check

LOGIC = r"""
~nrtTest = true;
thisProcess.interpreter.executeFile("%(patch)s");
~say = { |ok, msg| ((if(ok, { "ACIDTEST ok   " }, { "ACIDTEST FAIL " })) ++ msg).postln };
thisThread.randSeed = 11;
~line = ~newLine.();
~ctl[\freeze] = 1;
~cycle = { |n = 16| ~k = 0; Array.fill(n, { ~acidTick.(0.125) }) };
~notesOf = { |c| c.select { |e| e[0] != \rest }.collect { |e| e[1] } };
~say.((~line.size == 16) and: { ~line[0][\deg] == 0 } and: { ~line[0][\rest] == 1.0 },
	"a new line: 16 steps, the first the root and never a rest");
~c = ~cycle.();
~say.((~c[0][0] == \note) and: { ~c[0][1] == 36 }, "step 1 = the root, C2 at the Pitch click (" ++ ~c[0] ++ ")");
// every scale: every note in it (40 lines each)
~sets = ~scales.collect { |sc| sc.flat.asSet };
~bad = 0; ~outside = 0;
~scales.size.do { |si|
	~scaleIdx = si;
	40.do { ~line = ~newLine.(); ~notesOf.(~cycle.()).do { |m|
		var pc = ((m - ~root.()).round.asInteger) % 12;
		if(~sets[si].includes(pc).not, { ~bad = ~bad + 1 });
		if((si == 16) and: { [0, 2, 3, 5, 7, 8, 10].includes(pc).not }, { ~outside = ~outside + 1 });
	} };
};
~say.(~bad == 0, "all 17 scales: every note in its scale (" ++ ~bad ++ " outside)");
~say.(~outside > 20, "chromatic: passing notes outside natural minor (" ++ ~outside ++ ")");
// a File tap keeps the line: the same degrees, other notes
~scaleIdx = 0; thisThread.randSeed = 5; ~line = ~newLine.();
~d0 = ~line.collect { |st| st[\deg] }; ~n0 = ~notesOf.(~cycle.());
~nextScale.(); ~nextScale.();                    // phrygian
~d1 = ~line.collect { |st| st[\deg] }; ~n1 = ~notesOf.(~cycle.());
~say.((~d0 == ~d1) and: { ~n0.size == ~n1.size } and: { ~n0 != ~n1 } and: { ~scaleIdx == 2 },
	"File held x2: phrygian, the same line (same degrees and rhythm), other notes");
16.do { ~nextScale.() };
~say.(~scaleIdx == 1, "the scales wrap round (17)");
~scaleIdx = 0;
// Pitch
~a = ~notesOf.(~cycle.()); ~ctl[\pitch] = 0.7; ~b = ~notesOf.(~cycle.()); ~ctl[\pitch] = 0.6;
~say.(~a.every { |m, i| ((~b[i] - m) - 6).abs < 0.001 }, "Pitch 0.7 = every note +6 semitones");
// length
~ctl[\window_alt] = 0; ~l16 = ~len.(); ~ctl[\window_alt] = 1; ~l1 = ~len.(); ~ctl[\window_alt] = 8 / 15; ~l8 = ~len.();
~say.([~l16, ~l1, ~l8] == [16, 1, 8], "alt Window: length 16 / 1 / 8 (" ++ [~l16, ~l1, ~l8] ++ ")");
~ctl[\window_alt] = 1; ~c1 = ~cycle.(5);
~say.(~c1.every { |e| e == ~c1[0] }, "length 1: the same step every tick");
~ctl[\window_alt] = 0;
// the alt dice: rates at 0 and at 1 over 300 lines
~rates = { |key|
	var n = 0, tot = 0, two = 0;
	thisThread.randSeed = 3;
	300.do { ~line = ~newLine.(); (1..15).do { |i|
		var st = ~line[i];
		tot = tot + 1;
		switch(key,
			\slide, { if(~isSlide.(st), { n = n + 1 }) },
			\acc, { if(~isAcc.(st), { n = n + 1 }) },
			\oct, { var o = ~octOf.(st); if(o != 0, { n = n + 1 }); if(o.abs == 2, { two = two + 1 }) });
	} };
	[n / tot, two / tot]
};
[[\slide, \size_alt, 0.18, 0.75], [\acc, \density_alt, 0.28, 0.85],
	[\oct, \overlap_alt, 0.2, 0.8]].do { |p|
	var r0, r1;
	~ctl[p[1]] = 0; r0 = ~rates.(p[0]);
	~ctl[p[1]] = 1; r1 = ~rates.(p[0]);
	~ctl[p[1]] = 0;
	~say.(((r0[0] - p[2]).abs < 0.04) and: { (r1[0] - p[3]).abs < 0.04 },
		"alt " ++ p[1] ++ ": " ++ p[0] ++ " " ++ r0[0].round(0.01) ++ " at 0 (" ++ p[2] ++ "), "
		++ r1[0].round(0.01) ++ " at 1 (" ++ p[3] ++ ")");
	if(p[0] == \oct, {
		~say.((r0[1] == 0) and: { r1[1] > 0.1 }, "octave jumps: only +-1 at 0, +-2 too at 1 (" ++ r1[1].round(0.01) ++ ")");
	});
};
// GROOVE (alt Start): 0 = straight 16ths; up = rests, on the beats first, then the 8ths; the off-16ths stay notes
~gr = { |g|
	var r = [0, 0, 0], c = [0, 0, 0];
	~ctl[\start_alt] = g;
	thisThread.randSeed = 3;
	300.do { ~line = ~newLine.(); (1..15).do { |i|
		var cls = if(i % 4 == 0, 0, { if(i % 4 == 2, 1, 2) });
		c[cls] = c[cls] + 1;
		if(~isRest.(~line[i], i), { r[cls] = r[cls] + 1 });
	} };
	~ctl[\start_alt] = 0;
	r / c
};
~g0 = ~gr.(0); ~g3 = ~gr.(1/3); ~g1 = ~gr.(1);
~say.(~g0 == [0, 0, 0], "GROOVE 0: straight 16ths, no rests (" ++ ~g0.round(0.01) ++ ")");
~say.((~g3[0] > 0.3) and: { ~g3[0] > ~g3[1] } and: { ~g3[1] > ~g3[2] } and: { ~g3[2] < 0.1 },
	"GROOVE 1/3: rests on the beats > 8ths > off-16ths (" ++ ~g3.round(0.01) ++ ")");
~say.((~g1[0] > 0.85) and: { ~g1[1] > 0.6 } and: { ~g1[2] < 0.25 },
	"GROOVE 1: the beats rest, the off-16ths play: syncopated (" ++ ~g1.round(0.01) ++ ")");
~ctl[\start_alt] = 1; thisThread.randSeed = 9; ~line = ~newLine.(); ~k = 0;
~say.(~cycle.()[0][0] == \note, "GROOVE 1: the first step still plays (the root)");
~ctl[\start_alt] = 0;
thisThread.randSeed = 9; ~line = ~newLine.();
~e0 = ~cycle.();
~ctl[\start_alt] = 1; ~ctl[\size_alt] = 1; ~ctl[\density_alt] = 1; ~ctl[\overlap_alt] = 1; ~e1 = ~cycle.();
~ctl[\start_alt] = 0; ~ctl[\size_alt] = 0; ~ctl[\density_alt] = 0; ~ctl[\overlap_alt] = 0; ~e2 = ~cycle.();
~say.((~e0 == ~e2) and: { ~e0 != ~e1 }, "the alt knobs turned up and back: the same line again");
// Freeze
~ctl[\freeze] = 1; ~f1 = ~cycle.(); ~f2 = ~cycle.(); ~f3 = ~cycle.();
~say.((~f1 == ~f2) and: { ~f2 == ~f3 }, "Freeze lit: three cycles identical");
~ctl[\freeze] = 0; ~nmut = 0;
~mutate0 = ~mutate; ~mutate = { ~nmut = ~nmut + 1; ~mutate0.() };
~first = ~line[0].copy;
thisThread.randSeed = 21;
~k = 0; 640.do { ~acidTick.(0.125) };
~mutate = ~mutate0; ~ctl[\freeze] = 1;
~say.((~nmut >= 25) and: { ~nmut <= 60 }, "unlit: " ++ ~nmut ++ " small changes in 640 steps (about 40: one per 16)");
~say.(~line[0] == ~first, "mutation never touches step 1 (the root)");
// slides
~mk = { |deg, rest = 1.0, slide = 1.0| (deg: deg, rest: rest, slide: slide, acc: 1.0, oct: 1.0, odir: 1.0, col: 0.5) };
~line = Array.fill(16, { |i| ~mk.(0) });
~line[3] = ~mk.(4, 1.0, 0.0);                    // step 4 slides into step 5
~line[5] = ~mk.(2, 1.0, 0.0); ~line[6] = ~mk.(0, 0.0);   // step 6 slides into a rest (step 7)
~ctl[\start_alt] = 1; ~c = ~cycle.(); ~ctl[\start_alt] = 0;    // (rests need GROOVE above 0)
~say.((~c[3][0] == \note) and: { ~c[3][3] > 0.125 } and: { ~c[4][0] == \glide } and: { ~c[4][1] == 36 },
	"a slide: step 4 holds its gate past the step (" ++ ~c[3][3] ++ " s), step 5 glides (" ++ ~c[4] ++ ")");
~say.((~c[5][3] == 0.0625) and: { ~c[6][0] == \rest } and: { ~c[7][0] == \note },
	"a slide into a rest: an ordinary note (gate " ++ ~c[5][3] ++ "), then the rest, then a fresh attack");
~say.((~evArgs.(~c[4]).includes(\t_ext)) and: { ~evArgs.(~c[4]).includes(\t_trig).not }
	and: { ~evArgs.(~c[3]).includes(\t_trig) }, "a glide sends no new attack (t_ext, not t_trig)");
// new line, swap
thisThread.randSeed = 4; ~line = ~newLine.(); ~prevLine = ~newLine.();
~l0 = ~line; ~freshLine.(); ~l1 = ~line;
~say.((~l1 !== ~l0) and: { ~prevLine === ~l0 }, "File tap: a new line, the old one kept");
~swapLine.(); ~say.(~line === ~l0, "Record: back to the previous line");
~swapLine.(); ~say.(~line === ~l1, "Record again: the newer line");
"ACIDTEST done".postln;
0.exit;
"""


def sc_syntax():
    print("[syntax]")
    check(sctest.check([PATCH]) == 0, "sclang compiles 15_sc_acid.scd")


def sc_logic():
    print("[logic]")
    os.makedirs(OUT, exist_ok=True)
    path = OUT + "/logic.scd"
    open(path, "w").write(LOGIC.replace("%(patch)s", PATCH))
    code, out = sctest.sclang(path, 120)
    open(OUT + "/logic.log", "w").write(out)
    for ln in out.splitlines():
        if ln.startswith("ACIDTEST ok") or ln.startswith("ACIDTEST FAIL"):
            check(ln.startswith("ACIDTEST ok"), ln[14:])
    errs = [ln for ln in out.splitlines() if "ERROR" in ln]
    check("ACIDTEST done" in out and not errs, f"logic script ran to the end ({errs[:2]})")


# an NRT render: `setup` is sclang run after the patch loads (set ~ctl, build ~line); the voice gets the panel
# controls from ~ctl; 64 ticks at 0.125 s
NRT = r"""
~nrtTest = true;
thisProcess.interpreter.executeFile("%(patch)s");
thisThread.randSeed = 17;
~line = ~newLine.();
~ctl[\freeze] = 1;
%(setup)s
~rows = ~neb.defs.collect { |d| [0.0, ['/d_recv', d.asBytes]] };
~rows = ~rows.add([0.0, [\s_new, \acid_voice, 1000, 0, 0] ++ ~neb.controls.collect { |n| [n, ~ctl[n]] }.flatten]);
~k = 0;
64.do { |i|
	var a = ~evArgs.(~acidTick.(0.125));
	if(a.notNil, { ~rows = ~rows.add([0.2 + (i * 0.125), [\n_set, 1000] ++ a]) });
};
~rows = ~rows.add([8.5, [\c_set, 0, 0]]);
~score = Score(~rows);
~opts = ServerOptions.new.numOutputBusChannels_(2).numInputBusChannels_(2).memSize_(65536);
~score.recordNRT(outputFilePath: "%(wav)s", inputFilePath: "%(inp)s", sampleRate: 48000, headerFormat: "WAV",
	sampleFormat: "float", options: ~opts, duration: 8.5, action: { "SCNRT done".postln; 0.exit });
SystemClock.sched(120, { "SCNRT timeout".postln; 1.exit; nil });
"""
STEADY = r"""~line = Array.fill(16, { |i| (deg: 0, rest: 1.0, slide: 1.0, acc: 1.0, oct: 1.0, odir: 1.0, col: 0.5) });"""


def render(name, setup=""):
    os.makedirs(OUT, exist_ok=True)
    inp = OUT + "/in220.wav"
    if not os.path.exists(inp):
        t = np.arange(10 * SR) / SR
        x = (0.3 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)
        N.write_wav(inp, [x, x])
    path, wav = f"{OUT}/{name}.scd", f"{OUT}/{name}.wav"
    if os.path.exists(wav):
        os.remove(wav)
    open(path, "w").write(NRT.replace("%(patch)s", PATCH).replace("%(setup)s", setup).replace("%(wav)s", wav)
                          .replace("%(inp)s", inp))
    code, out = sctest.sclang(path, 150)
    open(f"{OUT}/{name}.log", "w").write(out)
    if not os.path.exists(wav):
        print(out[-1500:])
        raise SystemExit("no render for " + name)
    errs = [ln for ln in out.splitlines() if "ERROR" in ln or "FAILURE" in ln]
    if errs:
        check(False, f"{name}: server errors {errs[:2]}")
    return N.read_wav(wav)[0][:, 0]


def spec(x, t0=0.2, t1=8.2):
    m = x[int(t0 * SR):int(t1 * SR)]
    sp = np.abs(np.fft.rfft(m * np.hanning(len(m)))) ** 2
    return np.fft.rfftfreq(len(m), 1 / SR), sp


def centroid(x):
    f, sp = spec(x)
    return float((sp * f).sum() / sp.sum())


def band(f, sp, f0, w=3):
    return float(sp[(f > f0 - w) & (f < f0 + w)].sum())


def rms(x, t0=0.2, t1=8.2):
    m = x[int(t0 * SR):int(t1 * SR)]
    return float(np.sqrt(np.mean(m ** 2)))


def step_rms(x, k, a, b):
    """rms of tick k's part from a to b (fractions of the step)."""
    t = 0.2 + k * 0.125
    return rms(x, t + a * 0.125, t + b * 0.125)


def sc_nrt():
    print("[nrt]")
    base = render("base")
    pk = float(np.abs(base).max())
    check(not np.isnan(base).any() and pk <= 0.96 and rms(base) > 0.02,
          f"a line at the start-up settings: bounded, not silent (peak {pk:.3f}, rms {rms(base):.3f})")
    loud = render("loud", r"~ctl[\size] = 1; ~ctl[\density] = 1; ~ctl[\window] = 1; ~ctl[\blend] = 1; "
                          r"~ctl[\density_alt] = 1; ~ctl[\start] = 0.7;")
    check(not np.isnan(loud).any() and float(np.abs(loud).max()) <= 0.96,
          f"everything up (resonance, env mod, accent, drive, all accents): bounded (peak {np.abs(loud).max():.3f})")
    lo = render("cut_lo", r"~ctl[\start] = 0.1; ~ctl[\density] = 0.2;")
    hi = render("cut_hi", r"~ctl[\start] = 0.8; ~ctl[\density] = 0.2;")
    check(centroid(hi) > 2.5 * centroid(lo), f"Start (cutoff): brighter up ({centroid(lo):.0f} -> {centroid(hi):.0f} Hz)")
    saw = render("saw", STEADY + r" ~ctl[\start] = 1; ~ctl[\density] = 0; ~ctl[\size] = 0;")
    sq = render("square", STEADY + r" ~ctl[\start] = 1; ~ctl[\density] = 0; ~ctl[\size] = 0; ~ctl[\blend_alt] = 1;")
    f0 = 65.406
    fs, ss = spec(saw)
    fq, sq_ = spec(sq)
    e_saw = 10 * np.log10(band(fs, ss, 2 * f0) / band(fs, ss, f0))
    e_sq = 10 * np.log10(band(fq, sq_, 2 * f0) / band(fq, sq_, f0))
    check(e_saw > -10 and e_sq < e_saw - 15, f"alt Blend: square has no 2nd harmonic ({e_saw:.0f} dB saw, "
                                             f"{e_sq:.0f} dB square)")
    acc = render("accent", STEADY + r" (0..15).do { |i| if(i.even, { ~line[i][\acc] = 0.0 }) }; ~ctl[\window] = 1;")
    a_on = np.mean([step_rms(acc, k, 0, 0.45) for k in range(16, 64, 2)])
    a_off = np.mean([step_rms(acc, k, 0, 0.45) for k in range(17, 64, 2)])
    check(a_on > 1.4 * a_off, f"accented steps hit harder ({a_on / a_off:.2f}x)")
    plain = render("plain", STEADY)
    slid = render("slide", STEADY + r" (0..15).do { |i| if(i.even, { ~line[i][\slide] = 0.0; ~line[i][\deg] = 4 }) };")
    s_tail = np.mean([step_rms(slid, k, 0.75, 1.0) for k in range(16, 64, 2)])
    p_tail = np.mean([step_rms(plain, k, 0.75, 1.0) for k in range(16, 64, 2)])
    check(s_tail > 5 * p_tail, f"a slide holds the note through the step's end ({s_tail:.3f} vs {p_tail:.4f} plain)")
    fsl, ssl = spec(slid)
    check(band(fsl, ssl, 98.0) > 0.05 * band(fsl, ssl, f0), "the slide's own note (G1, the 5th) sounds too")
    dry = render("dry", STEADY + r" ~ctl[\start] = 0.3;")
    wet = render("drive", STEADY + r" ~ctl[\start] = 0.3; ~ctl[\blend] = 1;")
    def highs(x):
        f, sp = spec(x)
        return 10 * np.log10(float(sp[f > 800].sum()) / float(sp.sum()))
    check(highs(wet) > highs(dry) + 3, f"Blend (drive): more harmonics (energy above 800 Hz {highs(dry):.0f} -> "
                                       f"{highs(wet):.0f} dB)")
    check(1.0 < rms(wet) / rms(dry) < 3.0, f"Blend (drive): denser, without a jump in level on a dark line "
                                           f"(rms {rms(dry):.3f} -> {rms(wet):.3f})")
    bright = render("bright", r"~ctl[\start] = 0.7; ~ctl[\size] = 0.8;")
    bwet = render("bright_drive", r"~ctl[\start] = 0.7; ~ctl[\size] = 0.8; ~ctl[\blend] = 1;")
    check(0.6 < rms(bwet) / rms(bright) < 2.0, f"... nor on a bright, resonant line (rms {rms(bright):.3f} -> "
                                               f"{rms(bwet):.3f})")
    src = render("source", STEADY + r" ~ctl[\source] = 1; ~ctl[\start] = 0.8;")
    fz, sz = spec(src)
    on = band(fz, sz, 220)
    check(on > 0.3 * float(sz[(fz > 40) & (fz < 3000)].sum()), "Source: the input's 220 Hz through the filter")
    check(step_rms(src, 20, 0.75, 1.0) < 0.2 * step_rms(src, 20, 0.05, 0.4),
          "Source: the line's gate chops the input (quiet between the notes)")


def use_patch():
    T.PATCH, T.OUT, T.RUNNING = PATCH, OUT, "15_sc_acid running"
    os.makedirs(OUT, exist_ok=True)


def sc_live():
    use_patch()
    T.sc_live()


def sc_liveq():
    use_patch()
    T.sc_live(quant=True)


WRAP = """(
Server.local.options.numInputBusChannels = 2;
Server.local.options.numOutputBusChannels = 2;
s = Server.default;
("NEBTEST port " ++ thisProcess.openUDPPort(3000)).postln;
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
    while time.time() < end and not any("15_sc_acid running" in ln for ln in lines):
        time.sleep(0.1)
    sock = scsender.ScSend()

    def send(name, v):
        sock.sock.sendto(scsender.osc_message("/neb/" + name, v), (sock.host, sock.sport))
    try:
        send("record", 0)
        send("filestate", 1)                # in the first second: ignored
        time.sleep(0.1)
        send("filestate", 0)
        time.sleep(1.2)
        send("filestate", 1)                # a tap
        time.sleep(0.2)
        send("filestate", 0)
        time.sleep(0.3)
        send("filestate", 1)                # held 1.4 s
        time.sleep(1.4)
        send("filestate", 0)
        time.sleep(0.3)
        send("record", 1)
        time.sleep(0.3)
        send("record", 0)
        time.sleep(0.3)
        send("filestate", 1)                # another tap
        time.sleep(0.15)
        send("filestate", 0)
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
    ev = [ln for ln in lines if ln.startswith("sc_acid ")]
    errs = [ln for ln in lines if "ERROR" in ln]
    check(not errs, f"no sclang errors ({errs[:2]})")
    want = ["sc_acid new line", "sc_acid scale 2 natural minor", "sc_acid swap", "sc_acid swap",
            "sc_acid new line"]
    check(ev == want, "edge in the first second ignored; tap = a new line; held = the next scale (no new line); "
                      "Record on, off = two swaps; tap = a new line: %s" % ev)
    cpu = [ln for ln in lines if ln.startswith("NEBTEST cpu")]
    print("  info " + (cpu[0] if cpu else "no CPU reading") + " (scsynth on the PC, %)")


if __name__ == "__main__":
    want = sys.argv[1:] or ["syntax", "logic", "nrt", "live", "liveq", "buttons"]
    for w in want:
        globals()["sc_" + w]()
    print(f"\n{len(FAILS)} failure(s)" + ("".join("\n  " + f for f in FAILS) if FAILS else ""))
    sys.exit(1 if FAILS else 0)
