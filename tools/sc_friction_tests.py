#!/usr/bin/env python3
"""Tests of sc/27_sc_friction.scd (Friction: two bodies bowed clockwise and choked anticlockwise by the encoders;
docs/FRICTION.md) in SuperCollider 3.10.4 (the module's version).

  python tools/sc_friction_tests.py [logic bound nrt module live]

  logic   in sclang (no server): the gesture estimator (stillness, one detent, steady turning bursty and smooth,
          slow turning, reversals, chatter, alternation, a long spin, the bout log), the curves, the bodies (tuning,
          harmonic / inharmonic ratios, modes, ring times), buttons and jacks, the alt layer, the messages
  bound   the coupling: for every material at the extremes of every knob, the Lorentzian bound the patch uses,
          and the exact loop gain of the two Ringz banks (their own difference equation, a fine frequency grid)
          below 1
  nrt     scores built by the patch's own ~frHandle / ~frCommit (the messages the module gets), rendered by the
          PC's scsynth: silence at boot, one detent, a steady bow (tuning, no detent ripple), the ring-down, slow
          and fast reverses (darker, -40 dB, no click, no tail), alternation, coupling off / on / bounded, a held
          bow gate beaten by a choke, the Pitch jack, the six materials, changes during sound, strikes, the input,
          a stress sweep
  module  the steady bow and the stress scores through the module's own scsynth (armhf) under qemu
  live    the patch in the PC's sclang (server muted), driven through the firmware's OSC encoder: it boots, every
          control is handled without an error, the log follows, the CPU
Renders and logs go to firmware/dist/sc_friction/.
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

PATCH = os.path.join(ROOT, "sc", "27_sc_friction.scd").replace("\\", "/")
OUT = os.path.join(ROOT, "firmware", "dist", "sc_friction").replace("\\", "/")
SR = 48000
FAILS = []
WSL_HOME = "/home/andy"


def check(ok, msg):
    print(("  ok   " if ok else "  FAIL ") + msg)
    if not ok:
        FAILS.append(msg)


def wsl_path(p):
    p = os.path.abspath(p).replace("\\", "/")
    return "/mnt/" + p[0].lower() + p[2:]


def run_sclang(name, script, timeout=600, out_dir=None, conf=None):
    od = out_dir or OUT
    os.makedirs(od, exist_ok=True)
    path = f"{od}/{name}.scd"
    open(path, "w").write(script.replace("%(patch)s", PATCH).replace("%(outwsl)s", wsl_path(od)).replace("%(out)s", od))
    if conf:
        # sclang with a config (the Rosin class on its include path)
        env_ = dict(os.environ, PATH=sctest.SC_DIR + os.pathsep + os.environ.get("PATH", ""))
        try:
            r = subprocess.run([sctest.SCLANG, "-l", conf, path], cwd=sctest.SC_DIR, env=env_, capture_output=True,
                               text=True, timeout=timeout, errors="replace")
            out = r.stdout + r.stderr
        except subprocess.TimeoutExpired:
            out = "TIMEOUT"
    else:
        code, out = sctest.sclang(path, timeout)
    open(f"{od}/{name}.log", "w").write(out)
    for ln in out.splitlines():
        if ln.startswith("FRTEST ok") or ln.startswith("FRTEST FAIL"):
            check(ln.startswith("FRTEST ok"), ln[12:])
    errs = [ln for ln in out.splitlines() if "ERROR" in ln]
    check("FRTEST done" in out and not errs, f"{name}: the script ran to the end ({errs[:2]})")
    if errs or "FRTEST done" not in out:
        print(out[-3000:])
    return out


# The encoder, simulated in sclang (shared by logic and the scores): a rate profile in detents/s (a function of
# time, signed) turned into one message per firmware pass (5.3 ms) of raw steps (4 a detent). `bursty`: each
# detent's 4 steps arrive together (a detent snapping over) split over two passes; otherwise the steps come as the
# position crosses them.
ENC = r"""
~pass = 0.0053;
~encEvents = { |name, rate, t0, t1, bursty = true, spd = 4|
	var ev = [], pos = 0, emitted = 0, t = t0, det = 0, pend = 0;
	while({ t < t1 }, {
		var r = rate.(t), n;
		pos = pos + (r * ~pass);
		if(bursty, {
			// whole detents crossed: spd steps, half now and half next pass
			while({ (pos - det).abs >= 1 }, { var s = (pos - det).sign; det = det + s; pend = pend + (s * spd) });
			n = if(pend.abs > (spd / 2), { (pend / 2).round.asInteger }, { pend.asInteger });
			pend = pend - n;
		}, {
			var target = (pos * spd).floor.asInteger;
			n = target - emitted;
			emitted = target;
		});
		ev = ev.add([t, name, n]);
		t = t + ~pass;
	});
	// stopping: the next pass carries 0 (the firmware's sender always passes a change)
	ev.add([t, name, 0])
};
// hand-written steps: each list of [t, name, n] followed by a 0 one pass after its last message
~stop = { |ev| ev ++ [[ev.last[0] + ~pass, ev.last[1], 0]] };
"""

# ---- logic ---------------------------------------------------------------------------------------------------------
LOGIC = r"""(
~nrtTest = true;
~frQuiet = true;
"%(patch)s".load;
""" + ENC + r"""
~t = { |cond, what, val| (if(cond, "FRTEST ok   ", "FRTEST FAIL ") ++ what ++ " | " ++ val).postln };
~near = { |a, b, tol = 1e-6| (a - b).abs < tol };
~cfg = ~gestCfg;
// run one estimator over events (from ~encEvents), sampling its output every 10 ms and after each message;
// returns [times, bows, chokes] of the 10 ms samples
~runG = { |events, tEnd|
	var g = ~gestNew.value, ts = [], bs = [], cs = [], ei = 0, t = 0;
	events = events.sort { |a, b| a[0] <= b[0] };
	while({ t < tEnd }, {
		while({ ei < events.size and: { events[ei][0] <= t } }, { ~gestIn.(g, events[ei][2], events[ei][0], ~cfg);
			~gestOut.(g, events[ei][0], ~cfg, 1); ei = ei + 1 });
		~o = ~gestOut.(g, t, ~cfg, 1);
		ts = ts.add(t); bs = bs.add(~o[0]); cs = cs.add(~o[1]);
		t = t + 0.01;
	});
	~lastG = g;
	[ts, bs, cs]
};
~seg = { |r, i, t0, t1| r[i].select { |v, j| (r[0][j] >= t0) and: { r[0][j] < t1 } } };
~mean = { |a| if(a.size == 0, 0, { a.sum / a.size }) };
~cv = { |a| var m = ~mean.(a); if(m <= 0, 99, { (a.collect { |v| (v - m).squared }.sum / a.size).sqrt / m }) };
~lastOn = { |r, i| var tl = -1; r[i].do { |v, j| if(v > 0.001, { tl = r[0][j] }) }; tl };

// --- the gesture estimator ---
~r = ~runG.([], 3);
~t.((~r[1] ++ ~r[2]).every { |v| v == 0 }, "still: no bow, no choke", [~r[1].maxItem, ~r[2].maxItem]);
// one detent (4 raw steps, bursty) at 1 s
~r = ~runG.(~stop.([[1.0, \s, 2], [1.0053, \s, 2]]), 2);
~t.(~r[1].maxItem.inclusivelyBetween(0.08, 0.5) and: { ~r[2].maxItem == 0 }, "one detent from rest: a short, gentle bow (peak 0.08..0.5), no choke", ~r[1].maxItem.round(0.001));
~t.(~lastOn.(~r, 1) < (1.0053 + 0.15), "one detent: the bow ends within 150 ms of the last step", ~lastOn.(~r, 1));
// steady turning 12 detents/s for 2 s, bursty and smooth
[true, false].do { |bu|
	~r = ~runG.(~encEvents.(\s, { 12 }, 1, 3, bu), 4);
	~sb = ~seg.(~r, 1, 1.5, 3);
	~t.(~sb.minItem > 0.2 and: { ~cv.(~sb) < 0.25 }, "steady 12 detents/s (" ++ ["smooth", "bursty"][bu.binaryValue] ++ "): a continuous bow (never drops out, cv < 0.25)", [~sb.minItem.round(0.001), ~mean.(~sb).round(0.001), ~cv.(~sb).round(0.001)]);
	~t.(~lastOn.(~r, 1) < 3.15, "  and it stops within 150 ms of the last step", ~lastOn.(~r, 1));
};
~steady = ~mean.(~seg.(~runG.(~encEvents.(\s, { 12 }, 1, 3), 4), 1, 1.5, 3));
~fast = ~mean.(~seg.(~runG.(~encEvents.(\s, { 40 }, 1, 3), 4), 1, 1.5, 3));
~slow = ~runG.(~encEvents.(\s, { 3 }, 1, 3), 4);
~t.(~slow[1].maxItem < ~steady and: { ~fast > (~steady * 1.15) } and: { ~fast < 1 }, "faster = stronger, saturating (3 /s peak < 12 /s mean < 40 /s mean < 1)", [~slow[1].maxItem.round(0.01), ~steady.round(0.01), ~fast.round(0.01)]);
~t.(~seg.(~slow, 1, 1.5, 3).select { |v| v == 0 }.size > 20, "slow turning (3 detents/s): each detent its own scrape (gaps between)", ~seg.(~slow, 1, 1.5, 3).select { |v| v == 0 }.size);
~r = ~runG.(~encEvents.(\s, { 12 }, 1, 3), 4);
~t.(~seg.(~r, 1, 1.0, 1.15).maxItem < (~steady * 0.95), "the bow builds up over the first 150 ms (contact)", [~seg.(~r, 1, 1.0, 1.15).maxItem.round(0.01), ~steady.round(0.01)]);

// reversal: cw 12 /s to 2 s, then ccw 12 /s
~ev = ~encEvents.(\s, { |t| if(t < 2, 12, -12) }, 1, 3);
~g = ~gestNew.value;
~firstRev = nil; ~tChoke = nil; ~bowAtChoke = nil;
~ev.do { |e| var o;
	~gestIn.(~g, e[2], e[0], ~cfg);
	o = ~gestOut.(~g, e[0], ~cfg, 1);
	if(~firstRev.isNil and: { e[2] < 0 }, { ~firstRev = e[0] });
	if(~tChoke.isNil and: { o[1] > 0 }, { ~tChoke = e[0]; ~bowAtChoke = o[0] });
};
~t.(~tChoke.notNil and: { (~tChoke - ~firstRev) < 0.012 } and: { ~bowAtChoke == 0 }, "reverse: the choke starts within 2 passes of the first reversed steps, the bow is 0 then", [~firstRev, ~tChoke, ~bowAtChoke]);
// chatter: steady cw with one raw step back at 2 s
~ev = ~encEvents.(\s, { 12 }, 1, 3) ++ [[2.0001, \s, -1]];
~r = ~runG.(~ev, 3.2);
~t.(~r[2].maxItem == 0 and: { ~seg.(~r, 1, 1.9, 2.2).minItem > 0.2 }, "chatter: one raw step back in a steady turn = no choke, the bow goes on", [~r[2].maxItem, ~seg.(~r, 1, 1.9, 2.2).minItem.round(0.01)]);
// a single raw step back after rest: a tiny choke only
~r = ~runG.(~stop.([[1.0, \s, -1]]), 1.5);
~t.(~r[2].maxItem < 0.15, "one raw step back from rest: a tiny choke (< 0.15)", ~r[2].maxItem.round(0.001));
// one detent back
~r = ~runG.(~stop.([[1.0, \s, -2], [1.0053, \s, -2]]), 1.5);
~t.(~r[2].maxItem.inclusivelyBetween(0.15, 0.6) and: { ~r[1].maxItem == 0 }, "one detent back: a clear but partial choke (0.15..0.6)", ~r[2].maxItem.round(0.001));
~r = ~runG.(~encEvents.(\s, { -40 }, 1, 1.3), 2);
~t.(~r[2].maxItem > 0.8, "a fast reverse (40 detents/s): a hard choke (> 0.8)", ~r[2].maxItem.round(0.001));
// alternation: 3 detents each way at 20 /s, 10 times
~ev = ~encEvents.(\s, { |t| if(((t - 1) / 0.15).floor.asInteger.even, 20, -20) }, 1, 2.5);
~r = ~runG.(~ev, 3);
// label each 10 ms sample (bow / choke / none), collapse runs: bow and choke take turns, never both at once
~both = (0..(~r[0].size - 1)).select { |j| (~r[1][j] > 0) and: { ~r[2][j] > 0 } }.size;
~runs = [];
~r[0].size.do { |j| var k = case { ~r[1][j] > 0.02 } { "b" } { ~r[2][j] > 0.02 } { "c" } { nil };
	if(k.notNil and: { ~runs.last != k }, { ~runs = ~runs.add(k) }) };
~t.((~both == 0) and: { ~runs.size >= 10 } and: { ~runs[0] == "b" }, "alternating 3 detents each way at 20 /s: bow and choke take turns (10 runs), never both at once", [~runs.size, ~both, ~runs]);
~t.((~lastOn.(~r, 1) < 2.65) and: { ~lastOn.(~r, 2) < 2.65 }, "  nothing stuck after it", [~lastOn.(~r, 1), ~lastOn.(~r, 2)]);
// a long spin: 40000 passes of 6 raw steps (about 3.5 minutes at 280 detents/s), then the same output as after 1 s
~g = ~gestNew.value;
~o1 = nil;
40000.do { |i| var t = i * ~pass; ~gestSteps.(~g, 6, t, ~cfg); if(i.even, { ~o = ~gestOut.(~g, t, ~cfg, 1); if(i == 200, { ~o1 = ~o }) }) };
~o2 = ~gestOut.(~g, 39999 * ~pass, ~cfg, 1);
~t.(~near.(~o1[0], ~o2[0], 2e-3) and: { ~g[\times].size <= 24 } and: { ~g[\hist].size < 40 }, "spinning for minutes: no build-up (same bow as after 1 s, bounded history)", [~o1[0], ~o2[0], ~g[\times].size, ~g[\hist].size]);
// the firmware's sender (uf2_17 / uf2_18) drops a count equal to the last pass's: the estimator puts them back
~drop = { |ev| var last = nil, out = []; ev.do { |e| if(e[2] != last, { out = out.add(e) }); last = e[2] }; out };
[[1 / (4 * ~pass), "exactly 1 raw step every pass (47 detents/s)", false], [60, "60 detents/s smooth (1-2 raw steps every pass)", false],
	[100, "100 detents/s bursty", true], [-60, "-60 detents/s (a fast choke)", false]].do { |c|
	var ev = ~encEvents.(\s, { c[0] }, 1, 2, c[2]), full, dd, i = if(c[0] > 0, 1, 2), nf, nd, mf, md;
	full = ~runG.(ev, 2.5); nf = ~lastG[\bPos] + ~lastG[\bNeg];
	dd = ~runG.(~drop.(ev), 2.5); nd = ~lastG[\bPos] + ~lastG[\bNeg];
	mf = ~mean.(~seg.(full, i, 1.3, 2)); md = ~mean.(~seg.(dd, i, 1.3, 2));
	~t.((nd == nf) and: { ((md / mf) - 1).abs < 0.05 } and: { ~lastOn.(dd, i) < 2.15 }, "sender drops repeats, " ++ c[1] ++ ": every raw step recovered, the same " ++ ["bow", "choke"][i - 1] ++ ", stops on time",
		[nf, nd, mf.round(0.001), md.round(0.001), ~drop.(ev).size.asString ++ " of " ++ ev.size ++ " messages", ~lastOn.(dd, i)]);
};
~g = ~gestNew.value;
~gestIn.(~g, 1, 1, ~cfg); ~gestIn.(~g, 1, 1.0053, ~cfg);
~t.(~g[\dedupe].not, "two equal counts 5 ms apart: the firmware sends every pass, no filling", ~g[\dedupe]);
~g = ~gestNew.value;
~gestIn.(~g, 1, 1, ~cfg); ~gestOut.(~g, 2, ~cfg, 1); ~gestOut.(~g, 3, ~cfg, 1);
~t.((~g[\bPos] < 240) and: { ~gestOut.(~g, 3, ~cfg, 1)[0] == 0 }, "a lost 0: the filling stops after 1.2 s", ~g[\bPos]);
// the bout log
~g = ~gestNew.value;
~gestSteps.(~g, 4, 1, ~cfg); ~gestSteps.(~g, 4, 1.05, ~cfg); ~gestOut.(~g, 1.06, ~cfg, 1);
~t.(~gestBout.(~g, 1.3, "A", ~cfg).isNil, "bout log: nothing while turning", nil);
~b = ~gestBout.(~g, 1.6, "A", ~cfg);
~t.(~b.notNil and: { ~b.contains("8 raw steps cw") } and: { ~gestBout.(~g, 2, "A", ~cfg).isNil }, "bout log: one line after 0.5 s still (raw steps counted), then nothing", ~b);
// sensitivity
~g = ~gestNew.value; ~gestSteps.(~g, 2, 1, ~cfg); ~gestSteps.(~g, 2, 1.0053, ~cfg);
~a1 = ~gestOut.(~g, 1.03, ~cfg, 1)[0];
~g = ~gestNew.value; ~gestSteps.(~g, 2, 1, ~cfg); ~gestSteps.(~g, 2, 1.0053, ~cfg);
~a4 = ~gestOut.(~g, 1.03, ~cfg, 4)[0];
~t.(~a4 > ~a1, "alt Pitch sensitivity x4: the same detent bows harder", [~a1.round(0.001), ~a4.round(0.001)]);

// --- curves ---
~t.(~near.(~frMidi.(0), 24) and: { ~near.(~frMidi.(1), 84) }, "Start: C1 .. C6", [~frMidi.(0), ~frMidi.(1)]);
~t.(~near.(~frT60.(0), 0.15) and: { ~near.(~frT60.(1), 15) }, "Window: 0.15 .. 15 s", [~frT60.(0), ~frT60.(1)]);
~t.(~frKappa.(0) == 0 and: { ~frKappa.(0.03) == 0 } and: { ~near.(~frKappa.(1), 0.85) }, "Overlap: no coupling at the bottom, 0.85 at the top", [~frKappa.(0.03), ~frKappa.(1)]);
~t.(~near.(~frModes.(0), 3) and: { ~near.(~frModes.(1), 16) }, "Density: 3 .. 16 modes", [~frModes.(0), ~frModes.(1)]);
~t.(~frSnap.(6.6) == 7 and: { ~frSnap.(0.2) == 0.08 } and: { ~frSnap.(-11) == -12 }, "Record: B's interval snaps (6.6 -> 7, 0.2 -> near unison, -11 -> -12)", [~frSnap.(6.6), ~frSnap.(0.2), ~frSnap.(-11)]);
~t.(~near.(~frSens.(0.5), 1) and: { ~near.(~frSens.(0), 0.25) } and: { ~near.(~frSens.(1), 4) }, "alt Pitch: sensitivity x0.25 .. x1 .. x4", [~frSens.(0), ~frSens.(1)]);

// --- the bodies ---
~frReset.(0);
~b = ~frBody.(~frState, 0);
~t.(~near.(~b[\f0], 130.8128, 0.001) and: { ~near.(~b[\f][0], 130.8128, 0.001) }, "String at Start 0.4: C3 (130.81 Hz), the fundamental = mode 1", ~b[\f][0]);
~t.(~near.(~b[\f][3] / ~b[\f][0], 4, 0.01) and: { (~b[\f][3] / ~b[\f][0]) > 4 }, "String: nearly harmonic, slightly stiff (mode 4 just above x4)", ~b[\f][3] / ~b[\f][0]);
~frState[\pitch] = 0.8; ~b = ~frBody.(~frState, 0);
~t.(~near.(~b[\f][0], 261.6256, 0.001), "Pitch +1 V: an octave up", ~b[\f][0]);
~frState[\pitch] = 0.6;
~b = ~frBody.(~frState, 1);
~t.(~near.(~b[\f][0] / 130.8128, 2 ** (0.08 / 12), 1e-6), "B: 8 cents above A by default", ~b[\f][0]);
~frState[\snap] = 1; ~frState[\offB] = 6.8; ~b = ~frBody.(~frState, 1);
~t.(~near.(~b[\f][0] / 130.8128, 2 ** (7 / 12), 1e-6), "B snapped: a fifth", ~b[\f][0] / 130.8128);
~frState[\snap] = 0; ~frState[\offB] = 0.08;
~frState[\density] = 0; ~b = ~frBody.(~frState, 0);
~t.((~b[\w].select { |v| v > 0 }.size == 3), "Density 0: 3 modes sound", ~b[\w].select { |v| v > 0 }.size);
~frState[\density] = 1; ~b = ~frBody.(~frState, 0);
~t.((~b[\w].select { |v| v > 0 }.size == 16), "Density 1: 16", ~b[\w].select { |v| v > 0 }.size);
~frState[\density] = 0.6;
~frState[\window] = 0.5; ~b = ~frBody.(~frState, 0);
~t.(~near.(6.9078 / ~b[\sn][0], 1.5, 1e-6), "Window noon, String: the fundamental rings 1.5 s", 6.9078 / ~b[\sn][0]);
~frState[\frz] = 1; ~b = ~frBody.(~frState, 0);
~t.(~near.(6.9078 / ~b[\sn][0], 15, 1e-6), "Freeze (sustain): x10", 6.9078 / ~b[\sn][0]);
~frState[\frz] = 0;
~mats = ~frMats.collect { |m, i| ~frState[\mat] = i; ~frBody.(~frState, 0) };
~frState[\mat] = 0;
~t.(~mats.every { |b| b[\f].every { |f| f >= 20 } and: { b[\sn].every { |s| s > 0 } } }, "every material: frequencies >= 20 Hz, losses > 0", ~mats.collect { |b| b[\f][0].round(0.1) });
~t.(~near.(~mats[1][\f][1] / ~mats[1][\f][0], 1.0, 0.02) and: { ~mats[1][\f][1] != ~mats[1][\f][0] }, "Bowl: modes in close pairs (doublets that beat)", ~mats[1][\f][0..3].round(0.01));
~t.((6.9078 / ~mats[4][\sn][0]) < (6.9078 / ~mats[0][\sn][0]) and: { (6.9078 / ~mats[1][\sn][0]) > (6.9078 / ~mats[0][\sn][0]) }, "ring times: Wood < String < Bowl", ~mats.collect { |b| (6.9078 / b[\sn][0]).round(0.01) });
~t.((6.9078 / ~mats[5][\sn][15]) > (6.9078 / ~mats[5][\sn][0]), "Impossible: its top rings longer than its fundamental", [(6.9078 / ~mats[5][\sn][0]).round(0.01), (6.9078 / ~mats[5][\sn][15]).round(0.01)]);
~frState[\size] = 1; ~b1 = ~frBody.(~frState, 0); ~frState[\size] = 0; ~b0 = ~frBody.(~frState, 0); ~frState[\size] = 0.5;
~t.(~near.(~b1[\f][0], ~b0[\f][0], 1e-6) and: { (~b1[\f][7] / ~b1[\f][0]) > (~b0[\f][7] / ~b0[\f][0]) }, "Size: the spacing stretches, the fundamental stays", [~b0[\f][7] / ~b0[\f][0], ~b1[\f][7] / ~b1[\f][0]]);

// --- buttons and jacks ---
~frReset.(0);
~frHandle.(\reset, 1, 0.3); ~frHandle.(\reset, 0, 0.31);
~frSteps.(0, 4, 0.5);
~t.(~frState[\strikes] == 0 and: { ~frG[0][\dir] == 0 }, "within 1 s of load: Reset and encoder steps ignored", [~frState[\strikes], ~frG[0][\dir]]);
~frHandle.(\reset, 1, 2); ~frHandle.(\reset, 1, 2.005); ~frHandle.(\reset, 0, 2.01); ~frHandle.(\reset, 1, 3);
~t.(~frState[\strikes] == 2, "Reset: one strike per rising edge", ~frState[\strikes]);
~msgs = []; ~frSend = { |m| ~msgs = ~msgs.add(m) };
~frHandle.(\filestate, 1, 4); ~frCommit.(4.05); ~frHandle.(\filestate, 0, 4.1); ~frCommit.(4.1);
~t.(~frState[\mat] == 1, "File tap: next material (Bowl)", ~frState[\mat]);
~frHandle.(\filestate, 1, 5); ~frCommit.(5.5); ~frCommit.(6.01);
~t.(~frState[\mat] == 0, "File held 1 s: the previous material, at the second", ~frState[\mat]);
~frCommit.(7); ~frHandle.(\filestate, 0, 7.5); ~frCommit.(7.5);
~t.(~frState[\mat] == 0, "  and releasing it changes nothing more", ~frState[\mat]);
~frHandle.(\filestate, 1, 8); ~frHandle.(\filestate, 0, 8.1);
~frHandle.(\filestate, 1, 8.2); ~frHandle.(\filestate, 0, 8.3);
~frHandle.(\filestate, 1, 8.4); ~frHandle.(\filestate, 0, 8.5);
~frHandle.(\filestate, 1, 8.6); ~frHandle.(\filestate, 0, 8.7);
~frHandle.(\filestate, 1, 8.8); ~frHandle.(\filestate, 0, 8.9);
~frHandle.(\filestate, 1, 9.0); ~frHandle.(\filestate, 0, 9.1);
~t.(~frState[\mat] == 0, "six taps: round to String again", ~frState[\mat]);
~frHandle.(\freeze, 1, 10); ~frHandle.(\record, 1, 10); ~frHandle.(\source, 1, 10);
~t.(~frState[\frz] == 1 and: { ~frState[\snap] == 1 } and: { ~frState[\src] == 1 }, "Freeze = sustain, Record = snap, Source = input (latches)", [~frState[\frz], ~frState[\snap], ~frState[\src]]);
~frHandle.(\sourcegate, 1, 10);
~t.(~frState[\damp][1] == 0, "the Source jack: no level until uf2_18's other levels are seen (it is the stock trigger too)", ~frState[\damp]);
~frHandle.(\recordgate, 1, 10); ~frHandle.(\freezegate, 1, 10); ~frHandle.(\sourcegate, 1, 10); ~frHandle.(\filegate, 0, 10);
~t.(~frState[\gate] == [1, 0] and: { ~frState[\damp] == [1, 1] }, "jacks: Record = bow A, File = bow B, Freeze = damp A, Source = damp B", [~frState[\gate], ~frState[\damp]]);
(10, 10.01 .. 10.3).do { |t| ~ge = ~frGestures.(t) };
~t.(~ge[0][0] > 0.45 and: { ~ge[0][1] == 0.8 } and: { ~ge[1][0] == 0 } and: { ~ge[1][1] == 0.8 }, "jacks: a held bow settles at 0.5, a damp = choke 0.8", ~ge.collect { |e| e[0..1].round(0.001) });
~frHandle.(\recordgate, 0, 10.4); ~ge = ~frGestures.(10.41);
~t.(~ge[0][0] == 0, "bow jack low: the bow lifts at once", ~ge[0]);

// --- alt layer ---
~frReset.(0);
~frHandle.(\start_alt, 0.9, 5); ~frHandle.(\start_alt, 0.905, 5.005);
~t.(~near.(~frState[\offB], 0.08), "alt Start: a stored value does nothing (pickup)", ~frState[\offB]);
~frHandle.(\start_alt, 0.95, 5.01);
~t.(~near.(~frState[\offB], ~frOffB.(0.95)), "alt Start: turned = B's interval", ~frState[\offB]);
~frHandle.(\start_alt, 0.3, 5.015);
~t.(~near.(~frState[\offB], 0.08), "a jump over 0.2 in a stream (the alt reset): the default", ~frState[\offB]);
~t.(~frAltKeys.every { |k| ~frAltDefaults[k].notNil }, "every alt key has a default", ~frAltKeys);

// --- the messages ---
~frReset.(0);
~frCtx = (core: 1000);
~msgs = [];
~frSend = { |m| ~msgs = ~msgs.add(m) };
~frStart.value;
~frCommit.(2);
~t.(~msgs.first[0] == \s_new and: { ~msgs.select { |m| m[0] == \n_setn and: { m[2] == \fA } }.size == 1 }, "start: the synth, then its bodies", ~msgs.size);
~msgs = [];
~frCommit.(2.01);
~t.(~msgs.isEmpty, "nothing changed: nothing sent", ~msgs);
~frSteps.(0, 4, 2.02); ~frCommit.(2.02);
~t.(~msgs.select { |m| m[2] == \bowA }.size == 1 and: { ~msgs.select { |m| m[0] == \n_setn }.isEmpty }, "a step: only the bow is sent", ~msgs);
~msgs = [];
~frHandle.(\window, 0.7, 2.03); ~frCommit.(2.03);
~t.(~msgs.select { |m| m[2] == \snA }.size == 1 and: { ~msgs.select { |m| m[2] == \fA }.isEmpty }, "Window: the losses are sent, not the frequencies", ~msgs.collect { |m| m[2] });
~msgs = [];
~frHandle.(\reset, 1, 3); ~frCommit.(3); ~frCommit.(3.01);
~t.(~msgs.select { |m| m[2] == \t_strike }.size == 1, "Reset: one t_strike", ~msgs.select { |m| m[2] == \t_strike }.size);
~msgs = [];
~frHandle.(\filestate, 1, 4); ~frHandle.(\filestate, 0, 4.1); ~frCommit.(4.1);
~t.(~msgs.select { |m| m[2] == \glide and: { m[3] == 0.25 } }.size == 1, "a material change glides (0.25 s)", ~msgs.select { |m| m[2] == \glide });
~msgs = [];
~frCommit.(4.6);
~t.(~msgs.select { |m| m[2] == \glide and: { m[3] == 0.012 } }.size == 1, "  and the glide ends after 0.4 s", ~msgs.select { |m| m[2] == \glide });
// the strike: as loud as a steady bow on every material (its height divided by the material's level)
~frSent = (); ~msgs = []; ~frState[\dirty] = true; ~frCommit.(5);
~sa = ~msgs.select { |m| m[2] == \strikeAmp };
~t.(~sa.size == 1 and: { (~sa[0][3] - (~frStrike / ~frPlan.(5)[\level])).abs < 1e-3 } and: { ~frStrike <= 0.05 }, "the strike's height follows the material (x 1 / its level), 0.03 at String", ~sa);
// the Speed jack (uf2_20 speedcv): both bodies, both ways, a deadband, the encoders on top
~frReset.(0);
~frHandle.(\speedcv, 0.01, 2); ~ge = ~frGestures.(2.1);
~t.(~ge[0][0] == 0 and: { ~ge[1][0] == 0 } and: { ~ge[0][1] == 0 }, "Speed jack near 0 V: nothing (deadband)", ~ge);
~frHandle.(\speedcv, 0.3, 2.2); ~ge = ~frGestures.(2.3);
~t.(~ge[0][0] > 0.5 and: { ~ge[1][0] == ~ge[0][0] } and: { ~ge[0][1] == 0 }, "Speed jack +1.5 V: both bodies bowed alike", ~ge);
~frHandle.(\speedcv, 0.6, 2.4); ~g2 = ~frGestures.(2.5);
~t.(~g2[0][0] > ~ge[0][0], "  more voltage = a harder bow", [~ge[0][0], ~g2[0][0]]);
~frHandle.(\speedcv, -0.4, 2.6); ~ge = ~frGestures.(2.7);
~t.(~ge[0][1] > 0.5 and: { ~ge[1][1] == ~ge[0][1] } and: { ~ge[0][0] == 0 }, "Speed jack negative: both choked", ~ge);
~frHandle.(\speedcv, 0, 2.8);
(3, 3.01 .. 4.0).do { |t| ~frSteps.(1, 2, t); ~ge = ~frGestures.(t) };
~t.(~ge[1][0] > 0.3 and: { ~ge[0][0] == 0 }, "Speed jack at 0 V, Pitch turned: only B bows (the encoders work as before)", ~ge);
// alt Window fully clockwise = no choke: anticlockwise turns and the jack's negative half do nothing; bows and the
// damp jacks still work; just below it, the most abrupt choke
~t.(~frChar.(0.94) == ~frChar.(1) and: { ~frChar.(0.376)[0] == ~frChar.(0.4 * 0.94)[0] } and: { ~frNoChoke.(0.955).not } and: { ~frNoChoke.(0.96) },
	"alt Window: character over 0 .. 0.94, no choke from 0.96", [~frChar.(0.94), ~frNoChoke.(0.955), ~frNoChoke.(0.96)]);
~frReset.(0); ~frState[\window_alt] = 1.0;
~frHandle.(\speedcv, -0.6, 2); ~ge = ~frGestures.(2.1);
~t.(~ge[0][1] == 0 and: { ~ge[1][1] == 0 }, "no choke: the Speed jack's negative half does nothing", ~ge);
~frHandle.(\speedcv, 0.3, 2.2); ~ge = ~frGestures.(2.3);
~t.(~ge[0][0] > 0.5 and: { ~ge[1][0] == ~ge[0][0] }, "  its positive half still bows both", ~ge);
~frHandle.(\speedcv, 0, 2.4);
(3, 3.01 .. 4.0).do { |t| ~frSteps.(0, -3, t); ~ge = ~frGestures.(t) };
~t.(~ge[0][1] == 0 and: { ~ge[0][0] == 0 }, "  Speed turned anticlockwise: nothing", ~ge);
~frState[\damp][0] = 1; ~ge = ~frGestures.(4.1);
~t.(~ge[0][1] == 0.8, "  the damp jack still damps", ~ge);
~frState[\damp][0] = 0;
~frReset.(0); ~frState[\window_alt] = 0.95;
(3, 3.01 .. 4.0).do { |t| ~frSteps.(0, -3, t); ~ge = ~frGestures.(t) };
~t.(~ge[0][1] > 0.3, "alt Window just below fully clockwise: Speed anticlockwise chokes", ~ge);
"FRTEST done".postln;
0.exit;
)
"""


def sc_logic():
    print("[logic]")
    run_sclang("logic", LOGIC)


# ---- the coupling bound --------------------------------------------------------------------------------------------
# The patch's plans at the extremes, printed as rows: g, then per body 16 frequencies, natural losses, coupling input
# weights. The loop A -> B -> A is g^2 H_A H_B (a block's delay each way changes only the phase); each body's H is
# the sum of its Ringz modes (a0 = 0.5, (1 - z^-2) / (1 - b1 z^-1 - b2 z^-2), R = exp(-loss / sr)) times its weight.
# A choke or a bow only adds loss (wider, lower peaks under weights set by the natural loss), so natural is the
# worst case. Stable when |loop| < 1 everywhere (small gain).
BOUND = r"""(
~nrtTest = true;
~frQuiet = true;
"%(patch)s".load;
~rows = 0;
(0..5).do { |mat| [0, 1].do { |size| [0, 1].do { |win| [0, 1].do { |dens| [0, 1].do { |inh| [0, 1].do { |frz|
	[0.08, 7].do { |off|
		var pl, row;
		~frReset.(0);
		~frState[\mat] = mat; ~frState[\size] = size; ~frState[\window] = win; ~frState[\density] = dens;
		~frState[\density_alt] = inh; ~frState[\frz] = frz; ~frState[\offB] = off; ~frState[\overlap] = 1;
		pl = ~frPlan.(10);
		row = [pl[\g], pl[\a][\m], pl[\b][\m]] ++ pl[\a][\f] ++ pl[\a][\sn] ++ pl[\a][\cn] ++ pl[\b][\f] ++ pl[\b][\sn] ++ pl[\b][\cn];
		("FRBOUND " ++ [mat, size, win, dens, inh, frz, off].join(",") ++ " " ++ row.collect { |v| v.asStringPrec(12) }.join(",")).postln;
		~rows = ~rows + 1;
} } } } } } };
("FRTEST " ++ if(~rows == 384, "ok   ", "FAIL ") ++ "384 extreme plans printed | " ++ ~rows).postln;
"FRTEST done".postln;
0.exit;
)
"""


def body_h(w, f, sn, cn):
    """|H| of one body (the sum of its Ringz modes, input-weighted) at angular frequencies w (rad/sample)"""
    z1 = np.exp(-1j * w)
    z2 = z1 * z1
    h = np.zeros_like(w, dtype=complex)
    for fk, sk, ck in zip(f, sn, cn):
        if ck == 0:
            continue
        r = np.exp(-sk / SR)
        b1 = 2 * r * np.cos(2 * np.pi * fk / SR)
        b2 = -r * r
        h += ck * 0.5 * (1 - z2) / (1 - b1 * z1 - b2 * z2)
    return np.abs(h)


def sc_bound():
    print("[bound]")
    out = run_sclang("bound", BOUND)
    worst, worst_cfg, lor_worst = 0.0, None, 0.0
    n = 0
    for ln in out.splitlines():
        if not ln.startswith("FRBOUND "):
            continue
        _, cfg, vals = ln.split(" ")
        v = [float(x) for x in vals.split(",")]
        g, ma, mb = v[0], v[1], v[2]
        a = v[3:51]
        b = v[51:99]
        fa, sa, ca = a[0:16], a[16:32], a[32:48]
        fb, sb, cb = b[0:16], b[16:32], b[32:48]
        # the grid: log-spaced over the band + dense around every mode (to +-30 bandwidths)
        pts = [np.geomspace(15, 22000, 4000)]
        for fk, sk in list(zip(fa, sa)) + list(zip(fb, sb)):
            bw = sk / (2 * np.pi)
            pts.append(fk + bw * np.concatenate([np.linspace(-30, 30, 241), np.linspace(-1, 1, 81)]))
        fr = np.concatenate(pts)
        fr = fr[(fr > 1) & (fr < SR / 2 - 1)]
        w = 2 * np.pi * fr / SR
        loop = g * g * body_h(w, fa, sa, ca) * body_h(w, fb, sb, cb)
        lm = float(loop.max())
        lor_worst = max(lor_worst, g * g * ma * mb)
        if lm > worst:
            worst, worst_cfg = lm, cfg
        n += 1
    check(n == 384, f"bound: {n} plans checked")
    check(worst < 0.85, f"bound: the exact loop gain at maximum coupling < 0.85 at every extreme (worst {worst:.3f} "
          f"at material,size,window,density,inh,freeze,offB = {worst_cfg}; the patch's own bound {lor_worst:.3f})")


# ---- NRT renders ---------------------------------------------------------------------------------------------------
# One sclang run writes every score: the patch's ~frHandle / ~frCommit driven every 5 ms (as the module's 100 Hz
# tick plus a commit after each pass), encoder passes from ~encEvents; the PC's scsynth (or the module's) renders.
SCORES = r"""(
~nrtTest = true;
~frQuiet = true;
"%(patch)s".load;
""" + ENC + r"""
~defdir = "%(out)s/defs";
File.mkdir(~defdir);
~frDefs.value.do { |d| d.writeDefFile(~defdir) };
// init: [name, value] handled before the load (knobs, latches); extra: [t, msg] raw messages (test hooks)
~score = { |name, events, dur, init, extra|
	var rows = [[0.0, [\d_load, ~defdir +/+ "*.scsyndef"]]], ei = 0;
	~tNow = 0.0;
	~frSend = { |m| rows = rows.add([~tNow + 0.001, m]) };
	~frCtx = (core: 1000);
	~frReset.(-10);
	~frHandle.(\speedsteps, 0, -10); ~frHandle.(\pitchsteps, 0, -10);      // firmware uf2_18
	(init ? []).do { |e| if(e[0] == 'mat', { ~frState['mat'] = e[1] }, { ~frHandle.(e[0], e[1], -10) }) };
	~frStart.value;
	(extra ? []).do { |e| rows = rows.add([e[0] + 0.002, e[1]]) };
	events = events.sort { |a, b| a[0] <= b[0] };
	(0, 0.005 .. dur - 0.01).do { |t|
		~tNow = t;
		while({ ei < events.size and: { events[ei][0] <= (t + 1e-9) } }, { ~frHandle.(events[ei][1], events[ei][2], events[ei][0]); ei = ei + 1 });
		~frCommit.(t);
	};
	rows = rows.add([dur, [\c_set, 0, 0]]);
	Score(rows).sort.writeOSCFile("%(out)s/" ++ name ++ ".osc");
	rows[0] = [0.0, [\d_load, "%(outwsl)s/defs/*.scsyndef"]];
	Score(rows).sort.writeOSCFile("%(out)s/" ++ name ++ "_m.osc");
	("FRTEST score " ++ name).postln;
};
// a rate (detents/s) or a function of time -> encoder events (`if` would call a function branch: wrap it first)
~rf = { |rate| var f = rate; if(rate.isNumber, { f = { rate } }); f };
~a = { |rate, t0, t1, bu = true| ~encEvents.(\speedsteps, ~rf.(rate), t0, t1, bu) };
~b = { |rate, t0, t1, bu = true| ~encEvents.(\pitchsteps, ~rf.(rate), t0, t1, bu) };
~soloA = [[0, [\n_set, 1000, \mixB, 0]]];
~soloB = [[0, [\n_set, 1000, \mixA, 0]]];
~alt = { |name, v, t| [[t, name, if(v < 0.5, v + 0.05, v - 0.05)], [t + 0.005, name, v]] };
// boot: knobs streaming, stored latches, nothing turned: silence
~score.(\boot, (0, 0.0053 .. 3.9).collect { |t| [t, \start, 0.4] } ++ [[0.1, \record, 1], [0.1, \freeze, 1]], 4);
~score.(\single, ~stop.([[1.0, \speedsteps, 2], [1.0053, \speedsteps, 2]]), 4);
~score.(\sustain, ~a.(12, 1, 5), 9, nil, ~soloA);
~score.(\sustainfast, ~a.(40, 1, 3), 5, nil, ~soloA);
~score.(\slowrev, ~a.(12, 0.5, 2.5) ++ ~a.(-5, 3, 5), 6, [[\window, 0.8]], ~soloA);
~score.(\fastrev, ~a.(12, 0.5, 2.5) ++ ~a.(-40, 3, 3.25), 6, [[\window, 0.8]], ~soloA);
~score.(\natural, ~a.(12, 0.5, 2.5), 6, [[\window, 0.8]], ~soloA);
~score.(\alternate, ~a.({ |t| if(((t - 1) / 0.15).floor.asInteger.even, 20, -20) }, 1, 2.5), 4, nil, ~soloA);
~score.(\coup0, ~a.(12, 1, 4), 8, [[\overlap, 0]], ~soloB);
~score.(\coup1, ~a.(12, 1, 4), 8, [[\overlap, 1]], ~soloB);
~score.(\coup1a, ~a.(12, 1, 4), 8, [[\overlap, 1]], ~soloA);
~score.(\coupbound, ~a.(40, 1, 5) ++ ~b.(40, 1, 5) ++ [[2, \reset, 1], [2.01, \reset, 0], [3, \reset, 1], [3.01, \reset, 0]], 30,
	[[\overlap, 1], [\freeze, 1], [\window, 1], [\mat, 0], [\blend, 0.9]]);
~score.(\gate, [[1, \recordgate, 1], [5, \recordgate, 0]] ++ ~a.(-20, 2.5, 2.8), 7, nil, ~soloA);
~score.(\pitchcv, ~a.(12, 1, 2) ++ [[3, \pitch, 0.8]] ++ ~a.(12, 3.5, 4.5), 6, nil, ~soloA);
~score.(\pitchonly, (0, 0.0053 .. 3.9).collect { |t| [t, \pitch, 0.6 + (0.2 * sin(t * 3))] }, 4);
~frMats.size.do { |i|
	// (the material set before the load: through File taps it would glide)
	~score.(("mat" ++ i).asSymbol, ~a.(12, 1, 3), 9, [['mat', i]], ~soloA);
};
// changes: bowing all along, File taps every second, Density / Overlap / Size swept, B bowed half the time
~ev = ~a.(15, 0.5, 11) ++ ~b.({ |t| if(t.frac < 0.5, 15, 0) }, 0.5, 11);
(1..10).do { |i| ~ev = ~ev ++ [[i, \filestate, 1], [i + 0.1, \filestate, 0]] };
(0, 0.05 .. 11).do { |t| ~ev = ~ev ++ [[t, \density, (t * 0.37).sin.abs], [t, \overlap, (t * 0.23).sin.abs], [t, \size, (t * 0.31).cos.abs]] };
~score.(\changes, ~ev, 12);
~score.(\strike, [[0.5, \reset, 1], [0.51, \reset, 0], [1, \reset, 1], [1.01, \reset, 0], [2.5, \reset, 1], [2.51, \reset, 0]], 5);
// the Speed jack: +1.5 V for 2 s (both bodies bowed), then -2 V (both choked)
~score.(\speedcv, [[1, \speedcv, 0.3], [3, \speedcv, -0.4], [3.5, \speedcv, 0]], 6, [[\overlap, 0]]);
~score.(\input, [[0.5, \source, 1]], 8);
// stress: everything at random every 5 ms for 50 s (a fixed seed), bursts on both encoders, then both choked hard
thisThread.randSeed = 4321;
~ev = [];
(0, 0.005 .. 49.995).do { |t|
	if(0.2.coin, { ~ev = ~ev.add([t, [\start, \size, \density, \overlap, \window, \blend, \pitch].choose, 1.0.rand]) });
	if(0.01.coin, { ~ev = ~ev.add([t, [\reset, \record, \freeze, \source, \recordgate, \filegate, \freezegate, \sourcegate].choose, 2.rand]) });
	if(0.004.coin, { ~ev = ~ev.add([t, ~frAltKeys.choose, 1.0.rand]) });
	if(0.002.coin, { ~ev = ~ev.add([t, \filestate, 1]); ~ev = ~ev.add([t + 0.1, \filestate, 0]) });
};
(0, 0.5 .. 49.5).do { |t| var r = 60.rand2, q = 60.rand2;
	~ev = ~ev ++ ~a.(r, t, t + 0.4.rand) ++ ~b.(q, t + 0.1, t + 0.1 + 0.4.rand) };
~ev = ~ev ++ [[50, \freeze, 0], [50, \recordgate, 0], [50, \filegate, 0], [50, \freezegate, 0], [50, \sourcegate, 0], [50, \source, 0]];
~ev = ~ev ++ ~a.(-60, 50.5, 51.5) ++ ~b.(-60, 50.5, 51.5);
~score.(\stress, ~ev, 56, [[\recordgate, 0]]);
"FRTEST done".postln;
0.exit;
)
"""


def inputs():
    """the input files: silence, except `input` (a click every 0.5 s, then a sine at the body's C3 from 4 s)"""
    ins = {}
    t = np.arange(8 * SR) / SR
    x = np.zeros_like(t)
    for c in np.arange(1.0, 4.0, 0.5):
        i = int(c * SR)
        x[i:i + 48] = 0.5 * np.hanning(48)
    x += 0.1 * np.sin(2 * np.pi * 130.8128 * t) * (t >= 4) * (t < 6)
    ins["input"] = (x, x)
    return ins


def scsynth_render(name, inp):
    osc = f"{OUT}/{name}.osc"
    wav = f"{OUT}/{name}.wav"
    if os.path.exists(wav):
        os.remove(wav)
    exe = os.path.join(sctest.SC_DIR, "scsynth.exe")
    cmd = [exe, "-N", osc, inp or "_", wav, str(SR), "WAV", "float", "-o", "2", "-i", "2", "-m", "65536",
           "-U", os.path.join(sctest.SC_DIR, "plugins")]
    r = subprocess.run(cmd, cwd=sctest.SC_DIR, capture_output=True, text=True, errors="replace", timeout=900)
    log = r.stdout + r.stderr
    open(f"{OUT}/{name}.render.log", "w").write(log)
    bad = [ln for ln in log.splitlines() if "FAILURE" in ln or "not found" in ln or "ERROR" in ln]
    ok = r.returncode == 0 and os.path.exists(wav) and not bad
    check(ok, f"{name}: rendered ({bad[:2]})")
    if not ok:
        print(log[-1500:])
        return None
    return N.read_wav(wav)[0].astype(np.float64)


def module_render(name, inp, out_dir=None, plugins=None):
    """the module's own scsynth (armhf, from the SD image) under qemu: ~/sc_linkcheck + ~/armroot (WSL); plugins: a
    further plugin folder (our UGens)"""
    od = out_dir or OUT
    osc = f"{od}/{name}_m.osc"
    wav = f"{od}/{name}_module.wav"
    if os.path.exists(wav):
        os.remove(wav)
    bundle = WSL_HOME + "/sc_linkcheck/bundle"
    cmd = ["wsl", "-u", "andy", "--", "qemu-arm-static", "-L", WSL_HOME + "/armroot",
           "-E", "LD_LIBRARY_PATH=" + bundle, bundle + "/scsynth",
           "-N", wsl_path(osc), wsl_path(inp) if inp else "_", wsl_path(wav), str(SR), "WAV", "float", "-i", "2", "-o", "2",
           "-m", "65536", "-U", WSL_HOME + "/sc_linkcheck/plugins" + (":" + wsl_path(plugins) if plugins else "")]
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, timeout=3600)
    el = time.time() - t0
    log = (r.stdout + r.stderr).decode("utf-8", "replace").replace("\0", "")
    open(f"{od}/{name}_module.log", "w").write(log)
    bad = [ln for ln in log.splitlines() if ("FAILURE" in ln or "not found" in ln or "ERROR" in ln)
           and "open directory failed" not in ln]
    ok = r.returncode == 0 and os.path.exists(wav) and not bad
    check(ok, f"{name}: the module's scsynth (qemu) rendered it ({bad[:2]}, rc {r.returncode}, {el:.0f} s)")
    if not ok:
        print(log[-2000:])
        return None
    return N.read_wav(wav)[0].astype(np.float64)


def seg(x, t0, t1):
    return x[int(t0 * SR):int(t1 * SR)]


def mono(y):
    return y.mean(axis=1) if y.ndim > 1 else y


def rms(x):
    return float(np.sqrt(np.mean(x ** 2))) if len(x) else 0.0


def env(x, frame=0.01):
    """rms in frames (mono)"""
    n = int(frame * SR)
    m = len(x) // n
    return np.sqrt(np.mean(x[:m * n].reshape(m, n) ** 2, axis=1))


def db(a, b):
    return 20 * np.log10(max(a, 1e-12) / max(b, 1e-12))


def peak_freq(x, lo, hi):
    n = 1 << int(np.ceil(np.log2(len(x) * 4)))
    sp = np.abs(np.fft.rfft(x * np.hanning(len(x)), n))
    f = np.fft.rfftfreq(n, 1 / SR)
    band = (f >= lo) & (f <= hi)
    i = int(np.argmax(np.where(band, sp, 0)))
    a, b, c = np.log(sp[i - 1] + 1e-30), np.log(sp[i] + 1e-30), np.log(sp[i + 1] + 1e-30)
    return (i + 0.5 * (a - c) / (a - 2 * b + c)) * SR / n


def centroid(x):
    sp = np.abs(np.fft.rfft(x * np.hanning(len(x))))
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return float((sp * f).sum() / max(sp.sum(), 1e-12))


def cents(a, b):
    return 1200 * np.log2(a / b)


def clicks(x, t0, t1):
    """a click = a broadband discontinuity: the loudest 2 ms frame above 12 kHz in [t0, t1], in dB against the
    signal's rms there (the whole file filtered: no edges). A second difference alone flags a sharper slip pulse
    or a brighter material as well; these bodies have almost nothing above 12 kHz of their own"""
    sp = np.fft.rfft(x)
    sp[np.fft.rfftfreq(len(x), 1 / SR) < 12000] = 0
    h = np.fft.irfft(sp, len(x))
    n = 96
    e = np.sqrt(np.mean(h[:len(h) // n * n].reshape(-1, n) ** 2, axis=1))[int(t0 * SR) // n:int(t1 * SR) // n]
    i = int(np.argmax(e))
    # (third: the loudest frame against the median one: a spike above the material's own floor)
    return db(float(e[i]), rms(seg(x, t0, t1))), t0 + i * n / SR, db(float(e[i]), float(np.median(e)) + 1e-12)


ROSIN_MODE = [False]
ROSIN_REF = {}


def noclick(c, ref="String", margin=3):
    # Ringz: almost nothing of its own above 12 kHz, so any frame there is a click. Rosin: stick-slip has its own
    # sizzle and crackle up there (the slips through the modes' skirts, occasional double slips; Plate's scrape), so
    # a click is a frame louder than the material's own steady bowing gets (+3 dB; ROSIN_REF from the mat renders)
    if c[0] < -40:
        return True
    return ROSIN_MODE[0] and ref in ROSIN_REF and c[0] < ROSIN_REF[ref] + margin


def t_db(e, t_start, drop_db, frame=0.01):
    """seconds from t_start until the frame envelope first falls drop_db below its value at t_start"""
    i0 = int(t_start / frame)
    ref = e[i0]
    for i in range(i0, len(e)):
        if db(e[i], ref) <= -drop_db:
            return (i - i0) * frame
    return None


def sc_nrt():
    print("[nrt]")
    os.makedirs(OUT, exist_ok=True)
    ins = inputs()
    for k, (l_, r_) in ins.items():
        N.write_wav(f"{OUT}/{k}_in.wav", [l_, r_])
    run_sclang("scores", SCORES, timeout=900)
    R = {}
    names = ["boot", "single", "sustain", "sustainfast", "slowrev", "fastrev", "natural", "alternate", "coup0", "coup1",
             "coup1a", "coupbound", "gate", "pitchcv", "pitchonly"] + [f"mat{i}" for i in range(6)] + \
        ["changes", "strike", "speedcv", "input", "stress"]
    for nm in names:
        inp = f"{OUT}/{nm}_in.wav" if nm in ins else None
        y = scsynth_render(nm, inp)
        if y is not None:
            R[nm] = y
            fin = bool(np.isfinite(y).all())
            pk = float(np.max(np.abs(y))) if fin else 99
            check(fin and pk < 1.0, f"{nm}: finite, below full scale (peak {pk:.3f})")
    globals()["RENDERS"] = R
    analyse(R)


def analyse(R):
    def has(*n):
        return all(k in R for k in n)
    if ROSIN_MODE[0]:
        names_ = ["String", "Bowl", "Glass", "Plate", "Wood", "Impossible"]
        for i, n_ in enumerate(names_):
            if f"mat{i}" in R:
                ROSIN_REF[n_] = clicks(mono(R[f"mat{i}"]), 1.3, 3.0)[0]
        if ROSIN_REF:
            ROSIN_REF["any"] = max(ROSIN_REF.values())
            print("  info Rosin: each material's own loudest 2 ms above 12 kHz on a steady bow: " +
                  ", ".join(f"{k} {v:.0f} dB" for k, v in ROSIN_REF.items()))
    if has("boot"):
        check(float(np.max(np.abs(R["boot"]))) < 1e-6, f"boot: silence with the encoders still (peak {np.max(np.abs(R['boot'])):.2e})")
    if has("pitchonly"):
        check(float(np.max(np.abs(R["pitchonly"]))) < 1e-6, f"Pitch jack moving alone: silence (no false bow) (peak {np.max(np.abs(R['pitchonly'])):.2e})")
    lev = None
    if has("sustain"):
        y = mono(R["sustain"])
        e = env(y)
        lev = rms(seg(y, 2, 5))
        st = e[200:500]
        cv = float(st.std() / st.mean())
        check(lev > 0.03, f"sustain: a steady bow is clearly audible (rms {lev:.3f}, {20 * np.log10(lev):.1f} dBFS)")
        check(cv < 0.2, f"sustain: a steady level (10 ms envelope cv {cv:.3f} over 2-5 s: the bow's own stick-slip grain)")
        # envelope modulation at the detent rate (12 Hz) against the mean
        sp = np.abs(np.fft.rfft(st - st.mean()))
        fr = np.fft.rfftfreq(len(st), 0.01)
        m12 = float(sp[(fr > 10) & (fr < 14)].max() * 2 / len(st) / st.mean())
        check(m12 < 0.05, f"sustain: the detent rate (12 /s) modulates the level < 5 % ({100 * m12:.1f} %)")
        f1 = peak_freq(seg(y, 2, 5), 100, 160)
        check(abs(cents(f1, 130.8128)) < 5, f"sustain: String on C3 in tune ({f1:.2f} Hz, {cents(f1, 130.8128):+.1f} c)")
        t20 = t_db(e, 5.05, 20)
        check(t20 is not None and 0.3 < t20 < 1.2, f"sustain: stopped at 5 s, it rings on (-20 dB in {t20} s; T60 1.5 s ~ 0.5 s)")
    if has("single") and lev:
        y = mono(R["single"])
        e = env(y)
        pk = float(e[100:130].max())
        check(pk > lev * 0.03 and pk < lev * 0.8, f"one detent: a gentle sound ({db(pk, lev):+.1f} dB against the steady bow)")
        t40 = t_db(e, float(np.argmax(e)) * 0.01, 40)
        check(t40 is not None and t40 > 0.4, f"one detent: a natural ring-down (-40 dB after {t40} s)")
    if has("sustainfast") and lev:
        lf = rms(seg(mono(R["sustainfast"]), 1.5, 3))
        check(lf > lev * 1.1, f"faster turning = louder ({db(lf, lev):+.1f} dB at 40 /s against 12 /s)")
    if has("slowrev", "natural"):
        y, n_ = mono(R["slowrev"]), mono(R["natural"])
        a0, a1, a2 = rms(seg(y, 2.8, 3.0)), rms(seg(y, 3.3, 3.5)), rms(seg(y, 4.3, 4.5))
        n2 = rms(seg(n_, 4.3, 4.5))
        check(db(a1, a0) > -15 and db(a2, n2) < -10, f"slow reverse: gradual ({db(a1, a0):+.1f} dB after 0.4 s, {db(a2, n2):+.1f} dB against no reverse after 1.4 s)")
        c0, c1 = centroid(seg(y, 2.8, 3.0)), centroid(seg(y, 3.6, 3.8))
        cn0, cn1 = centroid(seg(n_, 2.8, 3.0)), centroid(seg(n_, 3.6, 3.8))
        check((c1 / c0) < 0.85 * (cn1 / cn0), f"slow reverse: darker as it dies (centroid {c0:.0f} -> {c1:.0f} Hz; untouched {cn0:.0f} -> {cn1:.0f})")
    if has("fastrev", "natural"):
        y, n_ = mono(R["fastrev"]), mono(R["natural"])
        e = env(y)
        a0 = rms(seg(y, 2.9, 3.0))
        t40 = t_db(e, 3.0, 40)
        check(t40 is not None and t40 <= 0.2, f"fast reverse: -40 dB within 200 ms ({t40} s)")
        tail = max(rms(seg(y, a, a + 0.1)) for a in np.arange(3.4, 5.9, 0.1))
        check(db(tail, a0) < -45, f"fast reverse: no tail returns afterwards (loudest 100 ms after it {db(tail, a0):+.1f} dB)")
        c = clicks(y, 2.9, 3.5)
        check(noclick(c), f"fast reverse: no click (loudest 2 ms above 12 kHz {c[0]:.0f} dB re the sound, at {c[1]:.3f} s)")
    if has("sustain"):
        c = clicks(mono(R["sustain"]), 1, 5.5)
        check(noclick(c), f"sustain: no clicks from the detents (loudest 2 ms above 12 kHz {c[0]:.0f} dB)")
    if has("alternate"):
        y = mono(R["alternate"])
        e = env(y)
        seg_e = e[100:250]
        c = clicks(y, 1, 2.6)
        # (Rosin: each bow -> choke reversal scratches a little, ~8 dB over the string's own steady sizzle, as a
        # real bow reversed that fast does; 10 dB allowed here, the strict margin everywhere else)
        check(seg_e.max() > 0.01 and e[300:].max() < seg_e.max() * 0.03 and noclick(c, "String", 10), f"alternating: articulated sound, no clicks ({c[0]:.0f} dB above 12 kHz), nothing left after ({db(e[300:].max(), seg_e.max()):+.1f} dB)")
    if has("coup0", "coup1", "coup1a"):
        b0, b1 = float(np.max(np.abs(R["coup0"]))), rms(seg(mono(R["coup1"]), 2, 4))
        a1 = rms(seg(mono(R["coup1a"]), 2, 4))
        check(b0 < 1e-6, f"coupling 0, A bowed: B silent (peak {b0:.1e})")
        check(db(b1, a1) > -20, f"coupling up, A bowed: B rings in sympathy ({db(b1, a1):+.1f} dB against A)")
        e = env(mono(R["coup1"]))
        t20 = t_db(e, 4.1, 20)
        print(f"  info coupling: B after A stops: -20 dB in {t20} s")
    if has("coupbound"):
        y = mono(R["coupbound"])
        lv = [rms(seg(y, a, a + 1)) for a in range(6, 29, 2)]
        # near-unison bodies beat while they die: bounded (never above the first second after the bows stop) and
        # falling over every 6 s
        grows = [i for i in range(len(lv) - 3) if lv[i + 3] > lv[i]]
        check(max(lv[1:]) <= lv[0] * 1.05 and not grows, "coupling at the top, sustain, both bowed hard: then it only dies away, beating (2 s steps " + ", ".join(f"{20 * np.log10(max(v, 1e-9)):.1f}" for v in lv) + " dB)")
    if has("gate"):
        y = mono(R["gate"])
        a0, a1, a2 = rms(seg(y, 2.2, 2.45)), rms(seg(y, 2.75, 2.85)), rms(seg(y, 4.2, 4.9))
        c = clicks(y, 2.3, 3.2)
        check(db(a1, a0) < -20 and noclick(c), f"held bow gate + reverse: the choke wins ({db(a1, a0):+.1f} dB), no click ({c[0]:.0f} dB above 12 kHz)")
        check(db(a2, a0) > -6, f"  the choke released, the still-held gate bows again ({db(a2, a0):+.1f} dB)")
        check(db(rms(seg(y, 6.5, 7)), a0) < -25, f"  the gate low: it rings away ({db(rms(seg(y, 6.5, 7)), a0):+.1f} dB)")
    if has("pitchcv"):
        y = mono(R["pitchcv"])
        f1, f2 = peak_freq(seg(y, 1.4, 2.0), 100, 160), peak_freq(seg(y, 3.9, 4.5), 200, 320)
        check(abs(cents(f1, 130.8128)) < 5 and abs(cents(f2, 261.6256)) < 5, f"Pitch jack +1 V: an octave up ({f1:.2f} -> {f2:.2f} Hz, {cents(f2, 261.6256):+.1f} c)")
    if all(f"mat{i}" in R for i in range(6)):
        names = ["String", "Bowl", "Glass", "Plate", "Wood", "Impossible"]
        lv = [float(np.percentile(env(mono(R[f"mat{i}"]))[100:300], 99)) for i in range(6)]
        t20 = [t_db(env(mono(R[f"mat{i}"])), 3.05, 20) for i in range(6)]
        rows = ", ".join(f"{n} {20 * np.log10(max(v, 1e-9)):.1f} dB / -20 dB in {t}" for n, v, t in zip(names, lv, t20))
        check(max(lv) / min(lv) < 2.0, f"materials: levels within 6 dB ({rows})")
    if has("changes"):
        y = mono(R["changes"])
        c = clicks(y, 0.6, 11.5)
        e = env(y)
        check(float(e[50:1100].max()) < 0.9 and noclick(c, "any"), f"changes during sound (material, density, coupling, size): no spikes (peak frame {e[50:1100].max():.3f}), no clicks (loudest 2 ms above 12 kHz {c[0]:.0f} dB, at {c[1]:.3f} s)")
    if has("strike", "sustain"):
        # the owner, first hardware try: "STRIKE is far far far too loud next to bowing" (it was +16 dB)
        es = float(env(mono(R["strike"])).max())
        eb = float(np.percentile(env(mono(R["sustain"]))[200:500], 99))
        check(db(es, eb) < 4, f"Reset: a strike about as loud as a steady bow ({db(es, eb):+.1f} dB)")
    if has("speedcv"):
        y = R["speedcv"]
        lv = rms(seg(mono(y), 2, 3))
        l_, r_ = rms(seg(y[:, 0], 2, 3)), rms(seg(y[:, 1], 2, 3))
        e = env(mono(y))
        t40 = t_db(e, 3.0, 40)
        check(lv > 0.02 and min(l_, r_) > 0.3 * max(l_, r_), f"Speed jack +1.5 V: both bodies bowed (rms {lv:.3f}, L {l_:.3f} R {r_:.3f})")
        check(t40 is not None and t40 < 0.4, f"  -2 V: both choked (-40 dB in {t40} s)")
    if has("strike"):
        e = env(mono(R["strike"]))
        check(e[2:45].max() < 1e-6 and e[100:110].max() > 0.01 and e[250:260].max() > 0.01, f"Reset: a strike rings (not in the first second) ({e[100:110].max():.3f})")
    if has("input"):
        y = mono(R["input"])
        e = env(y)
        check(e[100:110].max() > 0.003 and float(np.max(np.abs(y))) < 1.0, f"input (Source lit): clicks ring the bodies ({e[100:110].max():.4f}), a sine at the body's pitch stays bounded (peak {np.max(np.abs(y)):.3f})")
    if has("stress"):
        y = mono(R["stress"])
        lv = rms(seg(y, 1, 50))
        end = rms(seg(y, 53, 55.9))
        check(lv > 0.005, f"stress: sounding throughout (rms {lv:.3f})")
        check(end < 0.003, f"stress: choked hard at the end: quiet (rms {end:.4f})")


def sc_module():
    print("[module]")
    for name in ("sustain", "fastrev", "stress"):
        if not os.path.exists(f"{OUT}/{name}.osc"):
            check(False, f"{name}: no score (run nrt first)")
            continue
        y = module_render(name, None)
        if y is None:
            continue
        pc = N.read_wav(f"{OUT}/{name}.wav")[0].astype(np.float64)
        n = min(len(pc), len(y))
        fin = bool(np.isfinite(y).all())
        pk = float(np.max(np.abs(y))) if fin else 99
        check(fin and pk < 1.0, f"module {name}: finite, below full scale (peak {pk:.3f})")
        if name == "sustain":
            m = mono(y)
            f1 = peak_freq(seg(m, 2, 5), 100, 160)
            lv, lp = rms(seg(m, 2, 5)), rms(seg(mono(pc), 2, 5))
            check(abs(cents(f1, 130.8128)) < 5 and abs(db(lv, lp)) < 0.5, f"module sustain: in tune ({cents(f1, 130.8128):+.1f} c), the PC's level ({db(lv, lp):+.2f} dB; noise differs)")
        if name == "fastrev":
            e = env(mono(y))
            t40 = t_db(e, 3.0, 40)
            check(t40 is not None and t40 <= 0.2, f"module fastrev: -40 dB within 200 ms ({t40} s)")
        if name == "stress":
            end = rms(seg(mono(y), 53, 55.9))
            check(end < 0.003, f"module stress: quiet at the end (rms {end:.4f})")


# ---- rosin: the same scores on the Rosin engine (our UGen) through the module's scsynth under qemu ----------------
ROSIN_DIR = os.path.join(ROOT, "firmware", "dist", "specsnap").replace("\\", "/")
ROSIN_CLASSES = os.path.join(ROOT, "sc", "ugens", "specsnap", "classes").replace("\\", "/")
OUTR = OUT + "/rosin"
ROSIN_NAMES = ["boot", "single", "sustain", "sustainfast", "slowrev", "fastrev", "natural", "alternate", "coup0",
               "coup1", "coup1a", "coupbound", "gate", "pitchcv", "pitchonly"] + [f"mat{i}" for i in range(6)] + \
    ["changes", "strike", "speedcv", "input", "stress"]


def sc_rosin(names=None):
    """the patch with the Rosin class (sclang -l with sc/ugens/specsnap/classes on the include path), its scores
    rendered by the module's own scsynth with firmware/dist/specsnap/Rosin.so (tools/specsnap_build.sh)"""
    print("[rosin]")
    os.makedirs(OUTR, exist_ok=True)
    plug = OUTR + "/plugins"
    os.makedirs(plug, exist_ok=True)
    with open(ROSIN_DIR + "/Rosin.so", "rb") as a, open(plug + "/Rosin.so", "wb") as b:
        b.write(a.read())
    conf = OUTR + "/sclang_conf.yaml"
    open(conf, "w").write("includePaths:\n    -   " + ROSIN_CLASSES + "\nexcludePaths:\n    []\n"
                          "postInlineWarnings: false\nexcludeDefaultPaths: false\n")
    ins = inputs()
    for k, (l_, r_) in ins.items():
        N.write_wav(f"{OUTR}/{k}_in.wav", [l_, r_])
    script = SCORES.replace('"%(patch)s".load;', '"%(patch)s".load;\nif(~frRosin, { "FRTEST ok the Rosin engine is on".postln }, '
                            '{ "FRTEST FAIL the Rosin engine is off".postln });', 1)
    run_sclang("scores_rosin", script, timeout=900, out_dir=OUTR, conf=conf)
    R = {}
    for nm in (names or ROSIN_NAMES):
        inp = f"{OUTR}/{nm}_in.wav" if nm in ins else None
        y = module_render(nm, inp, out_dir=OUTR, plugins=plug)
        if y is not None:
            R[nm] = y
            fin = bool(np.isfinite(y).all())
            pk = float(np.max(np.abs(y))) if fin else 99
            check(fin and pk < 1.0, f"rosin {nm}: finite, below full scale (peak {pk:.3f})")
    globals()["RENDERS_ROSIN"] = R
    ROSIN_MODE[0] = True
    analyse(R)
    ROSIN_MODE[0] = False
    return R


# ---- live ----------------------------------------------------------------------------------------------------------
WRAP = r"""(
Server.local.options.numInputBusChannels = 2;
Server.local.options.numOutputBusChannels = 2;
Server.local.options.maxLogins = 4;
s = Server.default;
s.volume.mute;                                      // silent on the PC's speakers (the owner, 2026-12-27)
("NEBTEST port " ++ thisProcess.openUDPPort(3000)).postln;
OSCdef(\nebtest_cpu, { ("NEBTEST cpu " ++ s.avgCPU.round(0.1) ++ " peak " ++ s.peakCPU.round(0.1) ++ " synths "
	++ s.numSynths).postln }, '/nebtest/cpu', recvPort: 3000);
OSCdef(\nebtest_state, { var st = ~frState;
	("NEBTEST state " ++ [st[\mat], st[\frz], st[\src], st[\snap], ~frSent[\bowA], ~frSent[\bowB], ~frSent[\chokeB]]).postln }, '/nebtest/state', recvPort: 3000);
"%s".load;
)
"""


def sc_live(fw="uf2_19"):
    # fw="uf2_19": the firmware's sender passes every nonzero step count; "uf2_18": a repeated count only once
    # (scsender.COUNTS emptied), so the patch fills the dropped passes in itself
    print("[live %s]" % fw)
    import scsender
    counts = scsender.COUNTS
    if fw == "uf2_18":
        scsender.COUNTS = ()
    fd, w = tempfile.mkstemp(suffix=".scd")
    with os.fdopen(fd, "w") as f:
        f.write(WRAP % PATCH)
    env_ = dict(os.environ, PATH=sctest.SC_DIR + os.pathsep + os.environ.get("PATH", ""))
    p = subprocess.Popen([sctest.SCLANG, w], cwd=sctest.SC_DIR, env=env_, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, errors="replace")
    lines = []
    th = threading.Thread(target=lambda: [lines.append(ln.rstrip()) for ln in p.stdout], daemon=True)
    th.start()
    end = time.time() + 180
    while time.time() < end and not any("27_sc_friction running" in ln for ln in lines):
        time.sleep(0.1)
    check(any("27_sc_friction running" in ln for ln in lines), "live: boots on the PC")
    sock = scsender.ScSend()

    def bundle(pairs):
        sock.send(["%s %s" % (n, v) for n, v in pairs])

    def ctl(name):
        sock.sock.sendto(scsender.osc_message("/nebtest/" + name, 0), ("127.0.0.1", 3000))
        time.sleep(0.2)

    def passes(base, n, extra=None):
        for i in range(n):
            pairs = list(base.items()) + (extra(i) if extra else [("speedsteps", 0), ("pitchsteps", 0)])
            bundle(pairs)
            time.sleep(0.0053)
    try:
        base = dict(start=0.4, size=0.5, density=1.0, overlap=0.7, window=0.6, blend=0.5, speed=0.6, pitch=0.6,
                    record=0, filestate=0, source=0, freeze=0, reset=0, recordgate=0, filegate=0, freezegate=0,
                    sourcegate=0)
        passes(base, 250)                               # 1.3 s: past the load's settle time
        # both encoders bowing at a steady count (A 2 raw steps a pass, B 1: a hard bow), 2 s; the firmware's own
        # sender (scsender.select): uf2_19 passes every count, uf2_18 a repeated count once (the patch fills them in)
        passes(base, 380, lambda i: [("speedsteps", 2), ("pitchsteps", 1)])
        ctl("state")
        ctl("cpu")
        passes(base, 120)
        for st_ in [dict(filestate=1), dict(filestate=0), dict(freeze=1), dict(source=1), dict(record=1), dict(reset=1),
                    dict(reset=0), dict(recordgate=1), dict(freezegate=1), dict(sourcegate=1), dict(sourcegate=0),
                    dict(freezegate=0), dict(recordgate=0)]:
            base.update(st_)
            passes(base, 40)
        passes(base, 60, lambda i: [("speedsteps", 0), ("pitchsteps", -2)])   # choke B
        ctl("state")
        passes(base, 200)                              # rest: the bout logs
        ctl("cpu")
    finally:
        scsender.COUNTS = counts
        sock.close()
        p.kill()
        subprocess.run(["taskkill", "/F", "/IM", "scsynth.exe"], capture_output=True)
        th.join(2)
        os.remove(w)
        os.makedirs(OUT, exist_ok=True)
        open(OUT + "/live.log", "w").write("\n".join(lines))
    errs = [ln for ln in lines if "ERROR" in ln or "FAILURE" in ln]
    check(not errs, f"live: no sclang or server errors ({errs[:2]})")
    log = [ln[len("sc_friction "):] for ln in lines if ln.startswith("sc_friction ")]
    want = ["material 2 Bowl", "sustain on", "input on", "B's interval snapped"]
    check(all(any(w_ == l_ for l_ in log) for w_ in want) and any(l_.startswith("A (Speed):") for l_ in log)
          and any(l_.startswith("B (Pitch):") for l_ in log)
          and any(l_.replace(" ", "").startswith("jacks:bow[1,0]") for l_ in log),
          "live: the log follows (material, sustain, input, snap, jacks, a bout per encoder):\n       %s" % log)
    states = [ln for ln in lines if ln.startswith("NEBTEST state")]
    print("  info " + " | ".join(states))
    s0 = states[0].replace(" ", "") if states else ""
    check(bool(re.match(r"NEBTESTstate\[0,0,0,0,0\.[5-9]\d*,0\.[5-9]", s0)),
          f"live ({fw}): both encoders at a steady count through the firmware's sender: both bows 0.5-1 ({s0})")
    if fw == "uf2_19":
        # every count arrives, nothing is filled in: the bouts count exactly what was sent (Windows' sleep makes the
        # passes ~13 ms here, so under uf2_18's sender the patch's 5.3 ms fill over-counts on the PC, not the module)
        bouts = " | ".join(l_ for l_ in log if l_.startswith(("A (Speed)", "B (Pitch)")))
        check("760 raw steps cw + 0 ccw" in bouts and "380 raw steps cw + 0 ccw" in bouts
              and "0 raw steps cw + 120 ccw" in bouts,
              f"live (uf2_19): exact step counts, A 760 cw, B 380 cw then 120 ccw ({bouts})")
    for c in [ln for ln in lines if ln.startswith("NEBTEST cpu")]:
        print("  info " + c + " (scsynth on the PC, %; both bodies bowed, 16 modes each)")
    return lines


if __name__ == "__main__":
    want = sys.argv[1:] or ["logic", "bound", "nrt", "module", "live", "live18"]
    for w_ in want:
        if w_ == "live18":
            sc_live("uf2_18")
        elif w_.startswith("rosin:"):
            sc_rosin(w_[6:].split(","))
        else:
            globals()["sc_" + w_]()
    print(f"\n{len(FAILS)} failure(s)" + ("".join("\n  " + f for f in FAILS) if FAILS else ""))
    sys.exit(1 if FAILS else 0)
