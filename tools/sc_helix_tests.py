#!/usr/bin/env python3
"""Tests of sc/30_sc_helix.scd (Helix: endless Shepard pitch on two wheels; docs/HELIX.md) in SuperCollider 3.10.4.

  python tools/sc_helix_tests.py [logic nrt module live]

  logic   in sclang (no server): the chroma wheel (10 cents a slow detent, accelerating, reversible, the counts
          uf2_17/18's sender drops filled in), the flywheel, cruise, the Speed jack, the brake, the key wheel (fifths,
          diatonic, whole tone ...), voice leading (least movement, tritone ties), chords, the Pitch jack, the alt
          layer, precision after a very long climb, the messages
  nrt     scores built by the patch's own ~hxHandle / ~hxTick, rendered by the PC's scsynth (generated inputs): the
          endless rise is seamless (no clicks, a steady level, the same spectrum one octave on), tuning (C4, +300
          cents, the jack), chords and the key wheel, strike, the input helix, flick / cruise / brake, levels, stress
  module  the seam and stress scores through the module's own scsynth (armhf) under qemu
  live    the patch in the PC's sclang (server muted): boots, every control handled, the log, the CPU
Renders and logs go to firmware/dist/sc_helix/.
"""
import os
import subprocess
import sys
import tempfile
import threading
import time

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(ROOT, "firmware", "src", "QB_Nebulae_V2", "Code", "nebulae"))
import sctest               # noqa: E402
import sc_nrt_tests as N    # noqa: E402

PATCH = os.path.join(ROOT, "sc", "30_sc_helix.scd").replace("\\", "/")
OUT = os.path.join(ROOT, "firmware", "dist", "sc_helix").replace("\\", "/")
SR = 48000
FAILS = []
WSL_HOME = "/home/andy"
C0 = 16.3516


def check(ok, msg):
    print(("  ok   " if ok else "  FAIL ") + msg)
    if not ok:
        FAILS.append(msg)


def wsl_path(p):
    p = os.path.abspath(p).replace("\\", "/")
    return "/mnt/" + p[0].lower() + p[2:]


def run_sclang(name, script, timeout=300):
    os.makedirs(OUT, exist_ok=True)
    path = f"{OUT}/{name}.scd"
    open(path, "w").write(script.replace("%(patch)s", PATCH).replace("%(outwsl)s", wsl_path(OUT)).replace("%(out)s", OUT))
    code, out = sctest.sclang(path, timeout)
    open(f"{OUT}/{name}.log", "w").write(out)
    for ln in out.splitlines():
        if ln.startswith("HXTEST ok") or ln.startswith("HXTEST FAIL"):
            check(ln.startswith("HXTEST ok"), ln[12:])
    errs = [ln for ln in out.splitlines() if "ERROR" in ln]
    check("HXTEST done" in out and not errs, f"{name}: the script ran to the end ({errs[:2]})")
    if errs or "HXTEST done" not in out:
        print(out[-3000:])
    return out


# shared sclang helpers: a turn of the encoder as the firmware passes it (raw steps a pass, 4 a detent)
HELPERS = r"""
// [[t, name, n] ...]: `det` detents (signed) at `rate` detents/s from t0, one message per 5.3 ms pass; every = false
// = uf2_17/18's sender (a count only when it differs from the last pass's)
~turn = { |t0, det, rate, name = \speedsteps, every = true|
	var ev = [], acc = 0, done = 0, total = det.abs * 4, t = t0, per = 4 * rate * 0.0053, last = nil;
	while({ done < total }, {
		var n;
		acc = acc + per;
		n = (acc.floor - done).min(total - done);
		done = done + n;
		if(every or: { n != last }, { ev = ev.add([t, name, n * det.sign]) });
		last = n;
		t = t + 0.0053;
	});
	ev.add([t, name, 0])
};
~run = { |events, t0, t1, dt = 0.005|
	var ei = 0;
	events = events.sort { |a, b| a[0] <= b[0] };
	(t0, t0 + dt .. t1).do { |t|
		while({ ei < events.size and: { events[ei][0] <= (t + 1e-9) } }, { ~hxHandle.(events[ei][1], events[ei][2], events[ei][0]); ei = ei + 1 });
		~hxMotion.(t);
	};
};
"""

LOGIC = r"""(
~nrtTest = true;
~hxQuiet = true;
"%(patch)s".load;
""" + HELPERS + r"""
~t = { |cond, what, val| (if(cond, "HXTEST ok   ", "HXTEST FAIL ") ++ what ++ " | " ++ val).postln };
~near = { |a, b, tol = 1e-6| (a - b).abs < tol };
~fresh = { ~hxReset.(-10); ~hxHandle.(\overlap, 0, 0); ~hxMotion.(0) };

// --- the chroma wheel ---
~fresh.value; ~run.(~turn.(1, 10, 2), 0, 8);
~t.(~near.(~hxState[\h], 100, 3), "10 detents turned slowly = 100 cents (10 a detent)", ~hxState[\h]);
~fresh.value; ~run.(~turn.(1, 40, 30), 0, 5);
~t.(~near.(~hxState[\h], 2400, 300), "40 detents spun fast (30/s) = about 2 octaves (60 cents a detent)", ~hxState[\h]);
~fresh.value; ~run.(~turn.(1, 10, 2) ++ ~turn.(8, -10, 2), 0, 15);
~t.(~near.(~hxState[\h], 0, 3), "10 up then 10 down slowly: back where it started", ~hxState[\h]);
~fresh.value; ~run.(~turn.(1, -25, 3), 0, 12);
~t.(~near.(~hxState[\h], -250, 6), "anticlockwise: down (25 detents = -250 cents)", ~hxState[\h]);
~fresh.value; ~run.(~turn.(1, 30, 12), 0, 6); ~a = ~hxState[\h];
~fresh.value; ~run.(~turn.(1, 30, 12, \speedsteps, false), 0, 6);
~t.(~near.(~hxState[\h], ~a, ~a.abs * 0.05), "uf2_18's sender (repeats dropped) gives the same climb as uf2_19's", [~a, ~hxState[\h]]);

// --- flywheel and cruise ---
~fresh.value; ~run.(~turn.(1, 20, 20), 0, 6); ~a = ~hxState[\h];
~t.(~hxState[\vCoast] == 0, "flywheel off (Overlap 0): it stops dead", ~hxState[\vCoast]);
~fresh.value; ~hxHandle.(\overlap, 0.6, 0); ~run.(~turn.(1, 20, 20), 0, 2.05); ~b = ~hxState[\h];
~run.([], 2.05, 12);
~t.((~hxState[\h] - ~b) > 300, "flywheel up: a flick coasts on after the hand stops", [~b, ~hxState[\h]]);
~run.([], 12, 16); ~c = ~hxState[\h]; ~run.([], 16, 22);
~t.((~hxState[\h] - ~c).abs < 1, "and comes to rest", ~hxState[\h] - ~c);
~fresh.value; ~hxHandle.(\record, 0, 0); ~ev = ~turn.(1, 20, 10); ~run.(~ev, 0, 2.5);
~hxHandle.(\record, 1, 2.5);
~v = ~hxState[\vCruise];
~t.(~v > 150, "Record during a turn: cruise at that speed", ~v);
~fresh.value; ~hxHandle.(\record, 0, 0); ~hxHandle.(\record, 1, 1); ~run.([], 1, 3);
~t.(~hxState[\vCruise] == 0 and: { ~hxState[\h] == 0 }, "Record with nothing moving: cruise at 0", ~hxState[\h]);
~run.(~turn.(3, 12, 3), 3, 9); ~v = ~hxState[\vCruise]; ~h0 = ~hxState[\h];
~t.(~near.(~v, 120, 10), "while cruising, Speed sets the cruise speed (12 slow detents = 120 cents/s)", ~v);
~run.([], 9, 19);
~t.(~near.(~hxState[\h] - ~h0, 1200, 15), "cruise: an octave in 10 s with hands off", ~hxState[\h] - ~h0);
~hxHandle.(\record, 0, 19); ~h0 = ~hxState[\h]; ~run.([], 19, 21);
~t.(~hxState[\h] == ~h0, "Record off: it stops", ~hxState[\h] - ~h0);
~fresh.value; ~run.([[1, \speedcv, 0.5], [2, \speedcv, 0]], 0, 2.5);
~t.(~near.(~hxState[\h], ~hxJackRate.(0.5), 15), "Speed jack (uf2_20) +2.5 V: about 1160 cents in 1 s", ~hxState[\h]);
~t.(~hxJackRate.(0.02) == 0 and: { ~near.(~hxJackRate.(-1), -2400) }, "Speed jack: a deadband, -2 octaves/s at -5 V", ~hxJackRate.(-1));

// --- the brake ---
~fresh.value; ~hxHandle.(\freeze, 1, 0.5); ~run.(~turn.(1, 20, 5) ++ [[1, \pitchsteps, 8]], 0.5, 8);
~t.(~hxState[\h] == 0 and: { ~hxState[\key] == 0 }, "Freeze: turning does nothing, the chord holds", [~hxState[\h], ~hxState[\key]]);
~fresh.value; ~hxHandle.(\record, 0, 0); ~hxHandle.(\record, 1, 0.1); ~hxHandle.(\speedcv, 0, 0); ~hxState[\vCruise] = 100;
~run.([[1, \freezegate, 1], [3, \freezegate, 0]], 0, 4);
~t.(~near.(~hxState[\h], 200, 3), "the Freeze jack (uf2_18) pauses a cruise while high, then it goes on", ~hxState[\h]);

// --- the key wheel ---
~fresh.value; ~run.([[1, \pitchsteps, 4], [1.005, \pitchsteps, 0]], 0, 2);
~t.(~hxState[\key] == 1 and: { ~hxChord.(0, 1, 2) == [7, 11, 2] }, "one Pitch detent (4 raw steps) = up a fifth: G major", [~hxState[\key], ~hxChord.(0, 1, 2)]);
~t.(~hxT.keep(3) == [-100.0, 200.0, 700.0], "voice leading C E G -> B D G (C down 1, E down 2, G stays)", ~hxT);
~run.([[3, \pitchsteps, 2], [3.005, \pitchsteps, 0]], 2, 4);
~t.(~hxState[\key] == 1, "half a detent: no change", ~hxState[\key]);
~fresh.value; ~run.((0..11).collect { |i| [[1 + (i * 0.3), \pitchsteps, 4], [1.005 + (i * 0.3), \pitchsteps, 0]] }.flatten(1), 0, 6);
~t.(~hxState[\key] == 12 and: { ~hxChord.(0, 12, 2) == [0, 4, 7] }, "twelve fifths: home again", ~hxState[\key]);
~t.((~hxT.keep(3) - [0, 400, 700]).every { |d| (d % 1200) == 0 }, "the voices back on C E G (whole octaves away on the helix)", ~hxT);
~t.(~hxChord.(1, 1, 2) == [2, 5, 9] and: { ~hxChord.(1, 4, 4) == [7, 11, 2, 5] } and: { ~hxChord.(1, 6, 2) == [11, 2, 5] }, "diatonic: ii = D minor, V7 = G B D F, vii = B diminished", [~hxChord.(1, 1, 2), ~hxChord.(1, 4, 4)]);
~t.(~hxChord.(2, 1, 0) == [2] and: { ~hxChord.(3, 1, 0) == [3] } and: { ~hxChord.(4, 1, 0) == [1] }, "whole tone / minor thirds / chromatic: +2 / +3 / +1 a detent", [~hxChord.(2, 1, 0), ~hxChord.(3, 1, 0), ~hxChord.(4, 1, 0)]);
~fresh.value; ~hxHandle.(\filestate, 1, 2); ~hxHandle.(\filestate, 0, 2.1); ~run.([], 2, 2.2);
~t.(~hxState[\wheel] == 1, "File: the next wheel (diatonic)", ~hxState[\wheel]);
~hxReset.(0); ~hxHandle.(\filestate, 1, 0.5);
~t.(~hxState[\wheel] == 0, "File within 1 s of load: ignored", ~hxState[\wheel]);
~t.(~hxMove.(0, 6, 1) == 600 and: { ~hxMove.(0, 6, -1) == -600 } and: { ~hxMove.(100, 11, 1) == -200 }, "a tritone goes the way the wheel turned", [~hxMove.(0, 6, 1), ~hxMove.(0, 6, -1)]);
~fresh.value; ~hxHandle.(\density, 4.5 / 6, 1); ~run.([], 1, 1.1);
~t.(~hxOn == [1, 1, 1, 1] and: { ~hxShapes[~hxState[\shape]][\name] == "seventh" }, "Density: seventh = four voices", ~hxOn);
~hxHandle.(\density, 0.01, 2); ~run.([], 2, 2.1);
~t.(~hxOn == [1, 0, 0, 0], "Density fully anticlockwise: unison, one voice", ~hxOn);
~fresh.value; ~hxHandle.(\freeze, 1, 1); ~hxHandle.(\density, 0.01, 1); ~run.([], 1, 1.5);
~t.(~hxOn == [1, 1, 1, 0], "a chord change while frozen waits", ~hxOn);
~hxHandle.(\freeze, 0, 2); ~run.([], 2, 2.1);
~t.(~hxOn == [1, 0, 0, 0], "and comes on the release", ~hxOn);

// --- the Pitch jack, alt, precision ---
~fresh.value; ~hxHandle.(\pitch, 0.6 + 0.2, 1);
~t.(~near.(~hxState[\jackCents], 1200, 1e-6), "Pitch jack +1 V = +1200 cents", ~hxState[\jackCents]);
~fresh.value; ~hxHandle.(\pitch_alt, 0.0, 5); ~hxHandle.(\pitch_alt, 0.1, 5.005); ~hxHandle.(\pitch_alt, 0.25, 5.01);
~t.(~near.(~hxState[\tune], 25), "alt Pitch: tune up (25 cents at a quarter)", ~hxState[\tune]);
~hxHandle.(\density_alt, 0.45, 6); ~hxHandle.(\density_alt, 0.46, 6.005);
~t.(~near.(~hxState[\glide], ~hxGlide.(0.5)), "alt Density: a stored value does nothing (pickup)", ~hxState[\glide]);
~t.(~hxAltDefaults.keys.every { |k| ~hxAltMap[k].notNil }, "every alt default has a mapping", ~hxAltDefaults.keys);
~fresh.value; ~hxState[\h] = (1200 * 1.0e6) + 300;
~p = ~hxPlan.(0)[\u];
~t.(~p.every { |u| (u >= 0) and: { u < 10 } } and: { ~near.(~p[0] % 1, 0.25, 1e-6) }, "after 1.2 billion cents (a million octaves) of climbing: positions still exact (Eb = a quarter octave)", ~p);

// --- the messages ---
~fresh.value;
~msgs = []; ~hxSend = { |m| ~msgs = ~msgs.add(m) };
~hxStart.value; ~hxTick.(0.1);
~t.(~msgs[0][0] == \s_new and: { ~msgs.select { |m| m[2] == \u1 }.size == 1 }, "start: the synth, then the voices' positions", ~msgs.size);
~msgs = []; ~hxTick.(0.11);
~t.(~msgs.isEmpty, "nothing changed: nothing sent", ~msgs);
~hxHandle.(\reset, 1, 2); ~hxTick.(2);
~t.(~msgs.select { |m| m[2] == \t_strike }.size == 1, "Reset: a strike", ~msgs);
"HXTEST done".postln;
0.exit;
)
"""


def sc_logic():
    print("[logic]")
    run_sclang("logic", LOGIC)


# ---- NRT -----------------------------------------------------------------------------------------------------------
def tone(f, t, a):
    return a * np.sin(2 * np.pi * f * t)


def inputs():
    rng = np.random.default_rng(3)
    ins = {}
    for name, dur in (("seam", 10), ("pitch", 14), ("chord", 6), ("strike", 4), ("motion", 16), ("levels", 13)):
        ins[name] = (np.zeros(dur * SR), np.zeros(dur * SR), dur)
    t = np.arange(8 * SR) / SR
    x = tone(440, t, 0.2)
    ins["input"] = (x, x, 8)
    t = np.arange(36 * SR) / SR
    x = (rng.normal(0, 0.2, len(t)) + tone(300, t, 0.2)) * (t < 30)
    ins["stress"] = (x, x, 36)
    return ins


SCORES = r"""(
~nrtTest = true;
~hxQuiet = true;
"%(patch)s".load;
""" + HELPERS + r"""
~defdir = "%(out)s/defs";
File.mkdir(~defdir);
~hxDefs.value.do { |d| d.writeDefFile(~defdir) };
~score = { |name, events, dur, init|
	var rows = [[0.0, [\d_load, ~defdir +/+ "*.scsyndef"]]], ei = 0;
	~tNow = 0.0;
	~hxSend = { |m| rows = rows.add([~tNow + 0.001, m]) };
	~hxCtx = (core: 1000, inr: 1001, harm: 1002, out: 1003, pos: 100, chord: 4, inp: 6);
	~hxReset.(-10);
	(init ? []).do { |e| ~hxHandle.(e[0], e[1], -10) };
	~hxStart.value;
	events = events.sort { |a, b| a[0] <= b[0] };
	(0, 0.005 .. dur - 0.01).do { |t|
		~tNow = t;
		while({ ei < events.size and: { events[ei][0] <= (t + 1e-9) } }, {
			if(events[ei][1] == \setH, { ~hxState[\h] = events[ei][2] }, { ~hxHandle.(events[ei][1], events[ei][2], events[ei][0]) });
			ei = ei + 1 });
		~hxTick.(t);
	};
	rows = rows.add([dur, [\c_set, 0, 0]]);
	Score(rows).sort.writeOSCFile("%(out)s/" ++ name ++ ".osc");
	rows[0] = [0.0, [\d_load, "%(outwsl)s/defs/*.scsyndef"]];
	Score(rows).sort.writeOSCFile("%(out)s/" ++ name ++ "_m.osc");
	("HXTEST score " ++ name).postln;
};
~alt = { |name, v, t| [[t, name, if(v < 0.5, v + 0.05, v - 0.05)], [t + 0.005, name, v]] };
~dry = [[\window_alt, 0.3], [\window_alt, 0.15], [\window_alt, 0.0]];      // no room for the measurements
~startC4 = (log2(261.63) - log2(80)) / log2(2500 / 80);
// seam: unison, wide bell, the Speed jack at +2.5 V for 8 s (1163 cents/s: over 9 octaves)
~score.(\seam, [[1, \speedcv, 0.5], [9, \speedcv, 0]], 10, ~dry ++ [[\density, 0.01], [\size, 1], [\start, 0.5]]);
// pitch: unison, a narrow bell on C4: C4 (0-2 s), 30 slow detents (3.5 a second) = Eb4 (from 2 s), the Pitch jack +7
// (12-14 s)
~score.(\pitch, ~turn.(2, 30, 3.5) ++ [[12, \pitch, 0.6 + (7 / 60)]], 14, ~dry ++ [[\density, 0.01], [\size, 0], [\start, ~startC4]]);
// chord: major, a medium bell: C major (0-3 s), one Pitch detent = G major (3-6 s)
~score.(\chord, [[3, \pitchsteps, 4], [3.005, \pitchsteps, 0]], 6, ~dry ++ [[\density, 2.5 / 6], [\size, 0.45], [\start, ~startC4]]);
// strike: Reset at 1 s and 2.5 s
~score.(\strike, [[1, \reset, 1], [1.01, \reset, 0], [2.5, \reset, 1], [2.51, \reset, 0]], 4, ~dry ++ [[\density, 2.5 / 6], [\size, 0.6]]);
// input: Blend fully clockwise (the input helix only), 440 Hz in: as it is (0-3 s); the helix placed +600 cents on (3-8 s)
~score.(\input, [[3, \setH, 600]], 8, ~dry ++ [[\blend, 1], [\density, 0.01]]);
// motion: a flick with the flywheel up (1 s), then cruise from a turn (5 s: Record while turning), brake 10-12 s,
// cruise off at 14 s
~score.(\motion, ~turn.(1, 25, 25) ++ ~turn.(4.6, 20, 10) ++ [[5.5, \record, 1], [10, \freeze, 1], [12, \freeze, 0], [14, \record, 0]],
	16, ~dry ++ [[\density, 2.5 / 6], [\size, 0.6], [\overlap, 0.6], [\record, 0]]);
// levels: each chord shape, then sine / reed / bell, harmonised input off, wide bell
~ev = (0..5).collect { |i| [i + 0.5, \density, (i + 0.5) / 6] } ++ [[7, \window, 0.5], [9, \window, 1], [11, \size, 0.0]];
~score.(\levels, ~ev, 13, ~dry ++ [[\density, 0.01], [\size, 0.8], [\window, 0]]);
// stress: everything at random every 5 ms for 30 s (a fixed seed), spins both ways, the jack, the wheel, buttons
thisThread.randSeed = 4321;
~ev = [];
(0, 0.005 .. 29.995).do { |t|
	if(0.2.coin, { ~ev = ~ev.add([t, [\start, \size, \density, \overlap, \window, \blend, \pitch].choose, 1.0.rand]) });
	if(0.3.coin, { ~ev = ~ev.add([t, \speedsteps, 12.rand2]) });
	if(0.05.coin, { ~ev = ~ev.add([t, \pitchsteps, 6.rand2]) });
	if(0.02.coin, { ~ev = ~ev.add([t, \speedcv, 1.0.rand2]) });
	if(0.01.coin, { ~ev = ~ev.add([t, [\reset, \record, \freeze, \source, \filestate].choose, 2.rand]) });
	if(0.004.coin, { ~ev = ~ev.add([t, [\start_alt, \size_alt, \density_alt, \overlap_alt, \window_alt, \blend_alt, \pitch_alt].choose, 1.0.rand]) });
};
~ev = ~ev ++ [[30, \speedcv, 0], [30, \record, 0], [30, \freeze, 0], [30, \blend, 0]];
~score.(\stress, ~ev, 36, []);
"HXTEST done".postln;
0.exit;
)
"""


def scsynth_render(name):
    osc, inp, wav = f"{OUT}/{name}.osc", f"{OUT}/{name}_in.wav", f"{OUT}/{name}.wav"
    if os.path.exists(wav):
        os.remove(wav)
    exe = os.path.join(sctest.SC_DIR, "scsynth.exe")
    cmd = [exe, "-N", osc, inp, wav, str(SR), "WAV", "float", "-o", "2", "-i", "2", "-m", "65536",
           "-U", os.path.join(sctest.SC_DIR, "plugins")]
    t0 = time.time()
    r = subprocess.run(cmd, cwd=sctest.SC_DIR, capture_output=True, text=True, errors="replace", timeout=900)
    el = time.time() - t0
    log = r.stdout + r.stderr
    open(f"{OUT}/{name}.render.log", "w").write(log)
    bad = [ln for ln in log.splitlines() if "FAILURE" in ln or "not found" in ln or "ERROR" in ln]
    ok = r.returncode == 0 and os.path.exists(wav) and not bad
    check(ok, f"{name}: rendered ({bad[:2]}, {el:.1f} s)")
    if not ok:
        print(log[-1500:])
        return None
    return N.read_wav(wav)[0].astype(np.float64)


def module_render(name):
    osc, inp, wav = f"{OUT}/{name}_m.osc", f"{OUT}/{name}_in.wav", f"{OUT}/{name}_module.wav"
    if os.path.exists(wav):
        os.remove(wav)
    bundle = WSL_HOME + "/sc_linkcheck/bundle"
    cmd = ["wsl", "-u", "andy", "--", "qemu-arm-static", "-L", WSL_HOME + "/armroot",
           "-E", "LD_LIBRARY_PATH=" + bundle, bundle + "/scsynth",
           "-N", wsl_path(osc), wsl_path(inp), wsl_path(wav), str(SR), "WAV", "float", "-i", "2", "-o", "2",
           "-m", "65536", "-U", WSL_HOME + "/sc_linkcheck/plugins"]
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, timeout=3600)
    el = time.time() - t0
    log = (r.stdout + r.stderr).decode("utf-8", "replace").replace("\0", "")
    open(f"{OUT}/{name}_module.log", "w").write(log)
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


def rms(x):
    return float(np.sqrt(np.mean(x ** 2))) if len(x) else 0.0


def mono(x):
    return x.mean(axis=1) if x.ndim > 1 else x


def spec(x):
    x = mono(x)
    n = 1 << int(np.ceil(np.log2(len(x) * 2)))
    sp = np.abs(np.fft.rfft(x * np.hanning(len(x)), n))
    return np.fft.rfftfreq(n, 1 / SR), sp


def peak_freq(x, lo, hi):
    f, sp = spec(x)
    band = (f >= lo) & (f <= hi)
    i = int(np.argmax(np.where(band, sp, 0)))
    a, b, c = np.log(sp[i - 1] + 1e-30), np.log(sp[i] + 1e-30), np.log(sp[i + 1] + 1e-30)
    return (i + 0.5 * (a - c) / (a - 2 * b + c)) * (f[1] - f[0])


def amp_at(x, f0):
    x = mono(x)
    k = np.arange(len(x))
    w = np.hanning(len(x))
    return abs(np.dot(x * w, np.exp(-2j * np.pi * f0 * k / SR))) / w.sum() * 2


def band(x, f0, w=40):
    f, sp = spec(x)
    return float(np.sqrt((sp[(f > f0 - w) & (f < f0 + w)] ** 2).sum()))


def chroma(x):
    """energy per pitch class (C = 0), 40 Hz .. 8 kHz"""
    f, sp = spec(x)
    sel = (f > 40) & (f < 8000)
    pc = np.round(12 * np.log2(f[sel] / C0)).astype(int) % 12
    e = np.zeros(12)
    np.add.at(e, pc, sp[sel] ** 2)
    return e / e.sum()


def logspec(x, lo=60, hi=8000, bins=240):
    """magnitude on a log-frequency grid (for comparing spectra an octave apart)"""
    f, sp = spec(x)
    edges = np.geomspace(lo, hi, bins + 1)
    idx = np.digitize(f, edges) - 1
    out = np.zeros(bins)
    for b in range(bins):
        m = idx == b
        if m.any():
            out[b] = sp[m].max()
    return np.log(out + 1e-9)


def env_db(x, hop=0.1):
    m = mono(x)
    h = int(hop * SR)
    return np.array([20 * np.log10(rms(m[i:i + h]) + 1e-12) for i in range(0, len(m) - h, h)])


def max_d2(x):
    return float(np.max(np.abs(np.diff(x, 2, axis=0))))


def check_seam(y, tag=""):
    e = env_db(seg(y, 1.5, 8.9))
    sw = float(e.max() - e.min())
    check(sw < 2.0, f"{tag}seam: the level stays steady through 8 octaves of climbing (swing {sw:.2f} dB)")
    d2 = max_d2(seg(y, 0.5, 9.5))
    ref = max_d2(seg(y, 0.1, 0.9))
    check(d2 < 3 * ref + 0.01, f"{tag}seam: no clicks as partials wrap (largest second difference {d2:.4f}, standing {ref:.4f})")
    rate = 2400 * (0.47 / 0.97)
    oct_t = 1200 / rate
    a = logspec(seg(y, 3.0, 3.1))
    b = logspec(seg(y, 3.0 + oct_t, 3.1 + oct_t))
    h = logspec(seg(y, 3.0 + oct_t / 2, 3.1 + oct_t / 2))
    cab, cah = np.corrcoef(a, b)[0, 1], np.corrcoef(a, h)[0, 1]
    check(cab > 0.9 and cab > cah + 0.1, f"{tag}seam: one octave on, the same spectrum (correlation {cab:.3f}; half an octave on {cah:.3f})")
    # rising: the strongest partial near 500 Hz moves up by the expected ratio over 50 ms
    f1 = peak_freq(seg(y, 4.0, 4.05), 300, 900)
    f2 = peak_freq(seg(y, 4.05, 4.1), f1 * 0.98, f1 * 1.2)
    want = 2 ** (rate * 0.05 / 1200)
    check(abs(f2 / f1 - want) < 0.02, f"{tag}seam: it rises at the jack's rate ({f2 / f1:.4f}, want {want:.4f})")


def sc_nrt():
    print("[nrt]")
    os.makedirs(OUT, exist_ok=True)
    for k, (l, r, dur) in inputs().items():
        N.write_wav(f"{OUT}/{k}_in.wav", [l.astype(np.float32), r.astype(np.float32)])
    out = run_sclang("scores", SCORES)
    if "HXTEST done" not in out:
        return

    y = scsynth_render("seam")
    if y is not None:
        check_seam(y)

    y = scsynth_render("pitch")
    if y is not None:
        for (a, b, f0, what) in ((0.5, 1.9, 261.63, "C4"), (11.0, 11.9, 311.13, "+30 slow detents = Eb4"),
                                 (12.5, 13.9, 466.16, "the Pitch jack +7 semitones = Bb4")):
            f = peak_freq(seg(y, a, b), f0 * 0.9, f0 * 1.1)
            c = 1200 * np.log2(f / f0)
            check(abs(c) < 3, f"pitch: {what} ({c:+.1f} cents)")
        s = seg(y, 0.5, 1.9)
        dom = db = 20 * np.log10(amp_at(s, 261.63) / max(amp_at(s, 523.25), amp_at(s, 130.81)))
        check(dom > 6, f"pitch: a narrow bell = one octave dominant ({db:.1f} dB over its neighbours)")

    y = scsynth_render("chord")
    if y is not None:
        c1, c2 = chroma(seg(y, 1.5, 2.9)), chroma(seg(y, 4.5, 5.9))
        top1 = set(np.argsort(c1)[-3:])
        top2 = set(np.argsort(c2)[-3:])
        check(top1 == {0, 4, 7}, f"chord: C major sounds C E G (strongest classes {sorted(top1)})")
        check(top2 == {7, 11, 2}, f"chord: one Pitch detent = G major, G B D (strongest classes {sorted(top2)})")
        check(c1[[0, 4, 7]].sum() > 0.9 and c2[[7, 11, 2]].sum() > 0.9, f"chord: little else ({c1[[0, 4, 7]].sum():.2f}, {c2[[7, 11, 2]].sum():.2f})")
        d2 = max_d2(seg(y, 2.9, 3.6))
        check(d2 < 0.02, f"chord: the voice leading glides, no clicks ({d2:.4f})")

    y = scsynth_render("strike")
    if y is not None:
        l0, l1, l2 = rms(seg(y, 0.5, 0.95)), rms(seg(y, 1.05, 1.2)), rms(seg(y, 2.2, 2.45))
        check(20 * np.log10(l1 / l0) > 3 and abs(20 * np.log10(l2 / l0)) < 1,
              f"strike: Reset swells it ({20 * np.log10(l1 / l0):+.1f} dB) and it fades back ({20 * np.log10(l2 / l0):+.1f} dB)")

    y = scsynth_render("input")
    if y is not None:
        s = seg(y, 1.0, 2.9)
        check(amp_at(s, 440) > 10 * max(amp_at(s, 311.13), amp_at(s, 622.25), 1e-6), "input: at the helix's start the input comes through as it is (440 Hz)")
        s = seg(y, 6.5, 7.9)
        # band energy (+-40 Hz): PitchShift spreads a pure tone into grain sidebands by an amount that depends on the
        # ratio (its peak varies 8 dB across 0.5x..2x, its level about +-1.2 dB)
        a311, a622, a440 = band(s, 311.13), band(s, 622.25), band(s, 440)
        check(abs(20 * np.log10(a311 / a622)) < 4 and 20 * np.log10(min(a311, a622) / max(a440, 1e-9)) > 15,
              f"input: half an octave on, two copies (311 and 622 Hz, {20 * np.log10(a311 / a622):+.1f} dB apart), the original gone ({20 * np.log10(min(a311, a622) / max(a440, 1e-9)):.0f} dB)")

    y = scsynth_render("motion")
    if y is not None:
        def moving(t):
            return 1 - np.corrcoef(logspec(seg(y, t, t + 0.1)), logspec(seg(y, t + 0.3, t + 0.4)))[0, 1]
        mf, mc, mb, ms = moving(2.6), moving(8.0), moving(10.8), moving(15.0)
        check(mf > 0.05, f"motion: after the flick, it coasts on (spectral change {mf:.3f})")
        check(mc > 0.05, f"motion: cruising with hands off, it keeps moving ({mc:.3f})")
        check(mb < 0.01 and ms < 0.01, f"motion: brake on, and cruise off: it stands still ({mb:.4f}, {ms:.4f})")
        d2 = max_d2(y)
        check(d2 < 0.03, f"motion: no clicks anywhere ({d2:.4f})")

    y = scsynth_render("levels")
    if y is not None:
        lv = [rms(seg(y, i + 0.7, i + 1.4)) for i in range(6)] + [rms(seg(y, 7.5, 8.5)), rms(seg(y, 9.5, 10.5)), rms(seg(y, 11.5, 12.5))]
        check(all(0.05 < v < 0.35 for v in lv) and max(lv) / min(lv) < 2.5,
              "levels: every chord and timbre at a similar level (rms %s)" % " ".join("%.3f" % v for v in lv))
        check(float(np.max(np.abs(y))) < 0.98, f"levels: below full scale ({float(np.max(np.abs(y))):.2f})")

    y = scsynth_render("stress")
    if y is not None:
        pk = float(np.max(np.abs(y)))
        check(bool(np.isfinite(y).all()) and pk < 1.0, f"stress: 30 s of everything at random: finite, below full scale (peak {pk:.3f})")
        check(rms(seg(y, 2, 29)) > 0.02, f"stress: sounding throughout (rms {rms(seg(y, 2, 29)):.3f})")


def sc_module():
    print("[module]")
    for name in ("seam", "stress"):
        if not os.path.exists(f"{OUT}/{name}_m.osc"):
            check(False, f"{name}: no score (run nrt first)")
            continue
        y = module_render(name)
        if y is None:
            continue
        if name == "seam":
            check_seam(y, "module ")
            pc = N.read_wav(f"{OUT}/{name}.wav")[0].astype(np.float64)
            n = min(len(pc), len(y))
            diff = float(np.max(np.abs(pc[:n] - y[:n])))
            check(diff < 1e-3, f"module seam: the same as the PC's render (largest difference {diff:.2e})")
        else:
            pk = float(np.max(np.abs(y)))
            check(bool(np.isfinite(y).all()) and pk < 1.0, f"module stress: finite, below full scale (peak {pk:.3f})")


# ---- live ----------------------------------------------------------------------------------------------------------
WRAP = r"""(
Server.local.options.numInputBusChannels = 2;
Server.local.options.numOutputBusChannels = 2;
Server.local.options.maxLogins = 4;
s = Server.default;
s.volume.mute;                                      // silent on the PC's speakers (the owner, 2026-12-27)
("NEBTEST port " ++ thisProcess.openUDPPort(3000)).postln;
OSCdef(\nebtest_cpu, { ("NEBTEST cpu " ++ s.avgCPU.round(0.1) ++ " peak " ++ s.peakCPU.round(0.1)).postln }, '/nebtest/cpu', recvPort: 3000);
OSCdef(\nebtest_state, { ("NEBTEST state " ++ [~hxState[\wheel], ~hxState[\key], ~hxState[\shape], ~hxState[\cruise], ~hxState[\h] > 0]).postln }, '/nebtest/state', recvPort: 3000);
"%s".load;
)
"""


def sc_live():
    print("[live]")
    import scsender
    fd, w = tempfile.mkstemp(suffix=".scd")
    with os.fdopen(fd, "w") as f:
        f.write(WRAP % PATCH)
    env = dict(os.environ, PATH=sctest.SC_DIR + os.pathsep + os.environ.get("PATH", ""))
    p = subprocess.Popen([sctest.SCLANG, w], cwd=sctest.SC_DIR, env=env, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, errors="replace")
    lines = []
    th = threading.Thread(target=lambda: [lines.append(ln.rstrip()) for ln in p.stdout], daemon=True)
    th.start()
    end = time.time() + 180
    while time.time() < end and not any("30_sc_helix running" in ln for ln in lines):
        time.sleep(0.1)
    check(any("30_sc_helix running" in ln for ln in lines), "live: boots on the PC")
    sock = scsender.ScSend()

    def bundle(pairs):
        sock.send(["%s %s" % (n, v) for n, v in pairs])

    def ctl(name):
        sock.sock.sendto(scsender.osc_message("/nebtest/" + name, 0), ("127.0.0.1", 3000))
        time.sleep(0.2)
    try:
        base = dict(start=0.5, size=0.7, density=0.75, overlap=0.5, window=0.6, blend=0.3, speed=0.5, pitch=0.6,
                    record=0, filestate=0, source=1, freeze=0, freezegate=0, reset=0, speedcv=0)
        for _ in range(10):
            bundle(base.items())
            time.sleep(0.005)
        time.sleep(1.2)
        for _ in range(60):                             # a fast spin clockwise
            bundle(list(base.items()) + [("speedsteps", 3)])
            time.sleep(0.0053)
        bundle(list(base.items()) + [("speedsteps", 0)])
        bundle(list(base.items()) + [("pitchsteps", 4), ("pitchsteps", 0)])   # one detent, then the 0 on stopping
        time.sleep(0.2)
        for st_ in [dict(filestate=1), dict(filestate=0), dict(record=1),
                    dict(freeze=1), dict(freeze=0), dict(reset=1), dict(reset=0), dict(density=0.5)]:
            base.update(st_)
            for _ in range(20):
                bundle(base.items())
                time.sleep(0.0053)
            time.sleep(0.2)
        time.sleep(3)
        ctl("state")
        ctl("cpu")
        time.sleep(0.2)
    finally:
        sock.close()
        p.kill()
        subprocess.run(["taskkill", "/F", "/IM", "scsynth.exe"], capture_output=True)
        th.join(2)
        os.remove(w)
        os.makedirs(OUT, exist_ok=True)
        open(OUT + "/live.log", "w").write("\n".join(lines))
    errs = [ln for ln in lines if "ERROR" in ln or "FAILURE" in ln]
    check(not errs, f"live: no sclang or server errors ({errs[:2]})")
    log = [ln[len("sc_helix "):] for ln in lines if ln.startswith("sc_helix ")]
    want = ["wheel fifths", "chord seventh on C", "input harmonised", "chord seventh on G", "wheel diatonic",
            "chord seventh on D", "cruise on", "brake on", "brake off", "chord minor on D"]
    pos, ok = 0, True
    for w_ in want:
        while pos < len(log) and log[pos] != w_:
            pos += 1
        if pos >= len(log):
            ok = False
            break
    check(ok, "live: the log follows the controls in order:\n       %s" % log)
    state = next((ln for ln in lines if ln.startswith("NEBTEST state")), "")
    check(state.replace(" ", "").startswith("NEBTESTstate[1,1,3,true,true]"), f"live: the state (diatonic, key 1 = ii, minor, cruising, climbed) {state}")
    cpu = next((ln for ln in lines if ln.startswith("NEBTEST cpu")), "")
    print("  info " + (cpu or "no CPU reading") + " (scsynth on the PC, %; seventh chord, harmonised input)")


if __name__ == "__main__":
    want = sys.argv[1:] or ["logic", "nrt", "module", "live"]
    for w_ in want:
        globals()["sc_" + w_]()
    print(f"\n{len(FAILS)} failure(s)" + ("".join("\n  " + f for f in FAILS) if FAILS else ""))
    sys.exit(1 if FAILS else 0)
