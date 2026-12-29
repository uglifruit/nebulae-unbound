#!/usr/bin/env python3
"""Tests of sc/26_sc_interferometer.scd (a spectral interferometer: quadrature ring modulation, frequency shifting,
a resonant band-pass and a recursive loop; docs/INTERFEROMETER.md) in SuperCollider 3.10.4 (the module's version).

  python tools/sc_interferometer_tests.py [logic nrt module live]

  logic   in sclang (no server): Speed's signed curve (0 Hz centre, 5 Hz at the click, the flip, 4 kHz ends),
          Pitch's 1V/oct, the loop time, the filter / ring / bandwidth curves, the mode zones and their hysteresis,
          feedback waiting for Blend, primed pings / syncs, File tap = clear / hold = hush, Freeze (latch + jack),
          the read-head switching, the alt layer (pickup, reset), the messages ~siCommit sends
  nrt     scores built by the patch's own ~siHandle / ~siCommit (the messages the module gets), rendered by the
          PC's scsynth with generated input files: frequency translation and its sideband rejection across the
          range (both directions, zero shift), Interference's sidebands and bandwidth, Detection (lock-in in noise,
          off-frequency rejection, phase, Freeze hold), Resonance (pitch, ring time, bounded at 4 s, burst pings),
          Recursion (a ping climbing pass by pass, sustain, clear, Freeze), feedback held at load, mode changes and
          syncs without clicks, levels, a 30 s stress sweep of every control
  module  the translation and stress scores through the module's own scsynth (armhf) under qemu
  live    the patch in the PC's sclang (server muted), driven through the firmware's OSC encoder: it boots, every
          control is handled without an error, the log follows, the CPU
Renders and logs go to firmware/dist/sc_interferometer/.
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
sys.dont_write_bytecode = True              # no .pyc in firmware/src (it would be packaged)
sys.path.insert(0, os.path.join(ROOT, "firmware", "src", "QB_Nebulae_V2", "Code", "nebulae"))
import sctest               # noqa: E402
import sc_nrt_tests as N    # noqa: E402

PATCH = os.path.join(ROOT, "sc", "26_sc_interferometer.scd").replace("\\", "/")
OUT = os.path.join(ROOT, "firmware", "dist", "sc_interferometer").replace("\\", "/")
SR = 48000
FAILS = []
WSL_HOME = "/home/andy"


def check(ok, msg):
    print(("  ok   " if ok else "  FAIL ") + msg)
    if not ok:
        FAILS.append(msg)


def run_sclang(name, script, timeout=300):
    os.makedirs(OUT, exist_ok=True)
    path = f"{OUT}/{name}.scd"
    open(path, "w").write(script.replace("%(patch)s", PATCH).replace("%(outwsl)s", wsl_path(OUT)).replace("%(out)s", OUT))
    code, out = sctest.sclang(path, timeout)
    open(f"{OUT}/{name}.log", "w").write(out)
    for ln in out.splitlines():
        if ln.startswith("SITEST ok") or ln.startswith("SITEST FAIL"):
            check(ln.startswith("SITEST ok"), ln[12:])
    errs = [ln for ln in out.splitlines() if "ERROR" in ln]
    check("SITEST done" in out and not errs, f"{name}: the script ran to the end ({errs[:2]})")
    if errs or "SITEST done" not in out:
        print(out[-3000:])
    return out


# ---- logic ---------------------------------------------------------------------------------------------------------
LOGIC = r"""(
~nrtTest = true;
~siQuiet = true;
"%(patch)s".load;
~t = { |cond, what, val| (if(cond, "SITEST ok   ", "SITEST FAIL ") ++ what ++ " | " ++ val).postln };
~near = { |a, b, tol = 1e-6| (a - b).abs < tol };
~msgs = [];
~siSend = { |m| ~msgs = ~msgs.add(m) };
~sets = { |k| ~msgs.select { |m| m[0] == \n_set and: { m[2] == k } } };

// --- Speed / Pitch: the reference ---
~t.(~siRef.(0.5, 0.6) == 0, "Speed centre = exactly 0 Hz", ~siRef.(0.5, 0.6));
~t.(~near.(~siRef.(0.625, 0.6), 5, 1e-6) and: { ~near.(~siRef.(0.375, 0.6), -5, 1e-6) }, "the clicks: +5 Hz / -5 Hz (the click flips)", [~siRef.(0.625, 0.6), ~siRef.(0.375, 0.6)]);
~t.(~near.(~siRef.(1, 0.6), 4000, 1e-6) and: { ~near.(~siRef.(0, 0.6), -4000, 1e-6) }, "the ends: +-4 kHz", [~siRef.(1, 0.6), ~siRef.(0, 0.6)]);
~t.(~near.(~siRef.(0.75, 0.6), 141.42, 0.01) and: { ~near.(~siRef.(0.875, 0.6), 1000, 1.5) }, "halfway out 141 Hz, three quarters 1 kHz", [~siRef.(0.75, 0.6), ~siRef.(0.875, 0.6)]);
~t.(~near.(~siRef.(0.75, 0.6 + 0.2), 2 * ~siRef.(0.75, 0.6), 1e-6) and: { ~near.(~siRef.(0.25, 0.4), 0.5 * ~siRef.(0.25, 0.6), 1e-6) }, "Pitch: +1 V doubles, -1 V halves (either sign)", [~siRef.(0.75, 0.8), ~siRef.(0.25, 0.4)]);
~r = (0..20).collect { |i| ~siRef.(0.5 + (i * 0.025), 0.6) };
~t.(~r.differentiate.drop(1).every { |d| d > 0 }, "the curve rises steadily from the centre", ~r.round(0.01));
~t.(~siRef.(0.5 + 0.001, 0.6) < 1e-9, "one slow Speed step from the centre is still ~0 Hz (a power curve through 0)", ~siRef.(0.501, 0.6));

// --- curves ---
~t.(~near.(~siLoop.(0), 0.002) and: { ~near.(~siLoop.(1), 1.0) }, "Start: loop 2 ms .. 1 s", [~siLoop.(0), ~siLoop.(1)]);
~t.(~near.(~siFc.(0), 20) and: { ~near.(~siFc.(1), 12000, 1e-6) }, "Size: 20 Hz .. 12 kHz", [~siFc.(0), ~siFc.(1)]);
~t.(~siFilt.(0) == [1, 0.5] and: { ~siFilt.(0.08)[0] == 0 } and: { ~near.(~siFilt.(1)[1], 25) }, "Density: no filter at 0, Q 0.5 at 8 %, 25 at the top", [~siFilt.(0), ~siFilt.(0.08), ~siFilt.(1)]);
~t.(~near.(~siRingT.(0), 0.005) and: { ~near.(~siRingT.(1), 4) }, "Resonance: ring 5 ms .. 4 s", [~siRingT.(0), ~siRingT.(1)]);
~t.(~near.(~siBw.(0)[0], 20) and: { ~siBw.(0)[1] == 0 } and: { ~near.(~siBw.(1)[0], 20000, 1e-6) } and: { ~near.(~siBw.(1)[1], 1) } and: { ~siBw.(0.9)[1] == 0 }, "Overlap: 20 Hz .. open over the last 8 %", [~siBw.(0), ~siBw.(0.9), ~siBw.(1)]);
~t.(~siSplit.(0) == [0, 1, 0] and: { ~near.(~siSplit.(0.5)[1], 0.5.sqrt) } and: { ~siSplit.(0.5)[2] == 0 } and: { ~near.(~siSplit.(0.8)[2], 1) } and: { ~near.(~siSplit.(0.8)[1], 0.5 * 0.5.sqrt) } and: { ~near.(~siSplit.(1)[1], 0.3 * 0.5.sqrt) }, "Recursion split -> anchor: up alone, + down by noon, the anchor by 0.8 (shifted pair to half), 0.3 at the end", [~siSplit.(0), ~siSplit.(0.5), ~siSplit.(0.8), ~siSplit.(1)]);
~t.(~near.(~siDetBw.(0), 0.1) and: { ~near.(~siDetBw.(1), 50) }, "Detection: 0.1 .. 50 Hz", [~siDetBw.(0), ~siDetBw.(1)]);
~t.(~siFb.(0) == 0 and: { ~near.(~siFb.(0.5), 0.8) } and: { ~near.(~siFb.(0.9), 1.0) } and: { ~near.(~siFb.(1), 1.5) }, "Blend: 0, 0.8 at noon, unity at 0.9, 1.5 at the top", [~siFb.(0.25), ~siFb.(0.5), ~siFb.(0.9), ~siFb.(1)]);
~t.(~near.(~siDrive.(0.5), 1) and: { ~near.(~siDrive.(0), 0.25) } and: { ~near.(~siDrive.(1), 4) }, "alt Start: drive x0.25 .. x1 at noon .. x4", [~siDrive.(0), ~siDrive.(1)]);
~t.(~near.(~siTrack.(0.5, 0, 300), ~siFc.(0.5), 1e-6) and: { ~near.(~siTrack.(0.5, 1, 300), 300, 1e-6) } and: { ~near.(~siTrack.(0.75, 1, -300), 600, 1e-6) },
	"tracking: off = Size; on = the reference (Size = offset, +1 octave at 3/4; the sign ignored)", [~siTrack.(0.5, 0, 300), ~siTrack.(0.5, 1, 300), ~siTrack.(0.75, 1, -300)]);
~g = ~siGains.(1000, 10, 1);
~t.(~near.(~g[\normR], 2 * (1 - (0.001 ** (1 / 48000))), 1e-9) and: { ~g[\kImp] > 1 } and: { ~g[\nzBP] > 1 }, "filter gains: positive, Ringz normalised", ~g);

// --- modes ---
~r = (0..4).collect { |i| ~siZone.((i + 0.5) / 5, 5, nil) };
~t.(~r == [0, 1, 2, 3, 4], "Window: five zones", ~r);
~t.(~siZone.(0.41, 5, 1) == 1 and: { ~siZone.(0.43, 5, 1) == 2 }, "Window: hysteresis past the edge", [~siZone.(0.41, 5, 1), ~siZone.(0.43, 5, 1)]);

// --- feedback waits for Blend ---
~siReset.(0);
~siHandle.(\blend, 0.95, 0.1);
~t.(~siPlan.(2)[\fb] == 0, "Blend at load (0.95): feedback 0", ~siPlan.(2)[\fb]);
~siHandle.(\blend, 0.96, 2);
~t.(~siPlan.(2)[\fb] == 0, "a wobble of 0.01: still 0", ~siPlan.(2)[\fb]);
~siHandle.(\blend, 0.975, 2.1);
~t.(~near.(~siPlan.(2.1)[\fb], ~siFb.(0.975)), "moved 0.025: feedback follows Blend", ~siPlan.(2.1)[\fb]);

// --- buttons ---
~siReset.(0);
~siHandle.(\record, 1, 0.2); ~siHandle.(\reset, 1, 0.3); ~siHandle.(\reset, 0, 0.31);
~t.(~siState[\syncs] == 0 and: { ~siState[\pings] == 0 }, "within 1 s of load: the stored Record latch and Reset ignored", [~siState[\syncs], ~siState[\pings]]);
~siHandle.(\record, 0, 2); ~siHandle.(\record, 1, 3);
~t.(~siState[\syncs] == 2, "Record: every change of the latch = sync", ~siState[\syncs]);
~siHandle.(\reset, 1, 4); ~siHandle.(\reset, 1, 4.005); ~siHandle.(\reset, 0, 4.01); ~siHandle.(\reset, 1, 5);
~t.(~siState[\pings] == 2, "Reset: one ping per rising edge", ~siState[\pings]);
~siHandle.(\start, 0.5, 5);
~siHandle.(\filestate, 1, 6); ~siHandle.(\filestate, 0, 6.05);
~t.(~siPlan.(6.06)[\hush] == 1 and: { ~siPlan.(6.0 + ~siLoop.(0.5) + 0.04)[\hush] == 0 }, "File tap: the loop muted for its loop time + 30 ms",
	[~siPlan.(6.06)[\hush], ~siLoop.(0.5)]);
~siHandle.(\filestate, 1, 7); ~siHandle.(\filestate, 1, 9);
~t.(~siPlan.(9)[\hush] == 1, "File held: hush while held", ~siPlan.(9)[\hush]);
~siHandle.(\filestate, 0, 9.5);
~t.(~siPlan.(9.5)[\hush] == 0, "released after a long hold: the hush ends (the loop is already empty)", ~siPlan.(9.5)[\hush]);
~siHandle.(\freeze, 1, 10);
~t.(~siPlan.(10)[\frz] == 1, "Freeze latch", ~siPlan.(10)[\frz]);
~siHandle.(\freeze, 0, 10); ~siHandle.(\freezegate, 1, 10);
~t.(~siPlan.(10)[\frz] == 1, "Freeze jack high (uf2_18): frozen while high", ~siPlan.(10)[\frz]);
~siHandle.(\freezegate, 0, 10);
~t.(~siPlan.(10)[\frz] == 0, "Freeze jack low: off", ~siPlan.(10)[\frz]);
~siHandle.(\source, 1, 10);
~t.(~siPlan.(10)[\src] == 1, "Source lit = noise", ~siPlan.(10)[\src]);

// --- alt layer ---
~siReset.(0);
~siHandle.(\start_alt, 0.9, 5); ~siHandle.(\start_alt, 0.905, 5.005);
~t.(~near.(~siState[\drive], 1), "alt Start: a stored value does nothing (pickup)", ~siState[\drive]);
~siHandle.(\start_alt, 0.95, 5.01);
~t.(~near.(~siState[\drive], ~siDrive.(0.95)), "alt Start: turned = drive", ~siState[\drive]);
~siHandle.(\start_alt, 0.3, 5.015);
~t.(~near.(~siState[\drive], 1), "a jump over 0.2 in a stream (the alt reset): the default", ~siState[\drive]);
~t.(~siAltDefaults.keys.every { |k| ~siAltMap[k].notNil }, "every alt default has a mapping", ~siAltDefaults.keys);

// --- the messages ---
~siReset.(0);
~siCtx = (core: 1000);
~msgs = [];
~siStart.value;
~siCommit.(2);
~t.(~msgs.first[0] == \s_new and: { ~sets.(\fb).size == 1 } and: { ~sets.(\fb)[0][3] == 0 }, "start: the synth, then its settings (fb 0)", ~msgs.size);
~msgs = [];
~siCommit.(2.02);
~t.(~msgs.isEmpty, "nothing changed: nothing sent", ~msgs);
~siHandle.(\start, 0.8, 2.1); ~siCommit.(2.1);
~t.(~sets.(\xf).size == 1 and: { ~sets.(\tA).size == 1 } and: { ~near.(~sets.(\tA)[0][3], ~siLoop.(0.8)) }, "a new loop time: the idle head takes it, the crossfade turns", ~msgs);
~msgs = [];
~siHandle.(\start, 0.9, 2.12); ~siCommit.(2.12);
~t.(~sets.(\xf).isEmpty, "another within 50 ms: waits", ~msgs);
~siCommit.(2.16);
~t.(~sets.(\xf).size == 1 and: { ~near.(~sets.(\tB)[0][3], ~siLoop.(0.9)) }, "then the other head takes it", ~msgs);
~msgs = [];
~siHandle.(\reset, 1, 3); ~siCommit.(3);
~t.(~sets.(\t_ping).size == 1, "Reset: one t_ping", ~msgs);
~msgs = [];
~siCommit.(3.02);
~t.(~sets.(\t_ping).isEmpty, "and only one", ~msgs);
~siHandle.(\window, 0.5, 3.1); ~siCommit.(3.1);
~t.(~sets.(\mode).size == 1 and: { ~sets.(\mode)[0][3] == 2 }, "Window halfway: mode 3 Recursion", ~msgs);
"SITEST done".postln;
0.exit;
)
"""


def sc_logic():
    print("[logic]")
    run_sclang("logic", LOGIC)


# ---- NRT renders ---------------------------------------------------------------------------------------------------
# Each score has an input file (written here) and a duration; one sclang run writes every score (the patch's
# ~siHandle / ~siCommit driven every 5 ms); the PC's scsynth (or the module's, under qemu) renders.
def tone(f, t, a, ph=0.0):
    return a * np.cos(2 * np.pi * f * t + ph)


def inputs():
    rng = np.random.default_rng(7)
    ins = {}
    # shift: 440, 1000, 3000, 6000, 200 Hz (2 s each), 440 again (shift -250), 440 (no shift), 100 Hz, 8 kHz
    t = np.arange(18 * SR) / SR
    x = np.zeros_like(t)
    for i, f in enumerate([440, 1000, 3000, 6000, 200, 440, 440, 100, 8000]):
        m = (t >= 2 * i) & (t < 2 * i + 2)
        x[m] = tone(f, t[m], 0.1)
    ins["shift"] = (x, x, 18)
    # ring: 440 Hz throughout
    t = np.arange(6 * SR) / SR
    x = tone(440, t, 0.1)
    ins["ring"] = (x, x, 6)
    # detect: 440 Hz + white noise (each 0.1 rms-ish), the tone stops at 9 s (the noise goes on)
    t = np.arange(12 * SR) / SR
    s = tone(440, t, 0.1) * (t < 9)
    n = rng.normal(0, 0.1, len(t))
    ins["detect"] = (s + n, s + n, 12)
    ins["detect_clean"] = (s, s, 12)          # the same tone alone, for the phase check
    # res / recur: silence
    ins["res"] = (np.zeros(12 * SR), np.zeros(12 * SR), 12)
    t = np.arange(19 * SR) / SR
    m = (t >= 1.0) & (t < 1.06)
    x = np.zeros_like(t)
    x[m] = tone(440, t[m], 0.2) * np.hanning(m.sum())
    ins["recur"] = (x, x, 19)
    # load: 440 Hz 0-2 s and 4-5 s
    t = np.arange(9 * SR) / SR
    x = tone(440, t, 0.1) * (((t >= 0) & (t < 2)) | ((t >= 4) & (t < 5)))
    ins["load"] = (x, x, 9)
    # modes: 440 + 660 Hz, mode changes and syncs
    t = np.arange(8 * SR) / SR
    x = tone(440, t, 0.07) + tone(660, t, 0.05)
    ins["modes"] = (x, x, 8)
    # stress: loud noise and a sweep, 30 s, then silence
    t = np.arange(36 * SR) / SR
    x = (rng.normal(0, 0.3, len(t)) + 0.5 * np.sin(2 * np.pi * (100 * t + 40 * t * t))) * (t < 30)
    ins["stress"] = (x, np.roll(x, 333), 36)
    return ins


SCORES = r"""(
~nrtTest = true;
~siQuiet = true;
"%(patch)s".load;
~defdir = "%(out)s/defs";
File.mkdir(~defdir);
~siDefs.value.do { |d| d.writeDefFile(~defdir) };
~score = { |name, events, dur, init|
	var rows = [[0.0, [\d_load, ~defdir +/+ "*.scsyndef"]]], ei = 0;
	~tNow = 0.0;
	~siSend = { |m| rows = rows.add([~tNow + 0.001, m]) };
	~siCtx = (core: 1000);
	~siReset.(-10);
	(init ? []).do { |e| ~siHandle.(e[0], e[1], -10) };
	~siStart.value;
	events = events.sort { |a, b| a[0] <= b[0] };
	(0, 0.005 .. dur - 0.01).do { |t|
		~tNow = t;
		while({ ei < events.size and: { events[ei][0] <= (t + 1e-9) } }, { ~siHandle.(events[ei][1], events[ei][2], t); ei = ei + 1 });
		~siCommit.(t);
	};
	rows = rows.add([dur, [\c_set, 0, 0]]);
	Score(rows).sort.writeOSCFile("%(out)s/" ++ name ++ ".osc");
	// the same score for the module's scsynth under WSL / qemu: the SynthDef folder by its /mnt path
	rows[0] = [0.0, [\d_load, "%(outwsl)s/defs/*.scsyndef"]];
	Score(rows).sort.writeOSCFile("%(out)s/" ++ name ++ "_m.osc");
	("SITEST score " ++ name).postln;
};
// Speed for a reference in Hz (Pitch at its click)
~spd = { |f| 0.5 + (f.sign * 0.5 * ((f.abs / ~siRefMax) ** (1 / ~siK))) };
// an alt knob turned to v (a first value 0.05 away starts the stream, then v: picked up)
~alt = { |name, v, t| [[t, name, if(v < 0.5, v + 0.05, v - 0.05)], [t + 0.005, name, v]] };
// Blend moved to v at t (feedback waits for a move after the load)
~fb = { |v, t| [[t, \blend, if(v < 0.5, v + 0.05, v - 0.05)], [t + 0.005, \blend, v]] };
~win = { |m| (m + 0.5) / 5 };                 // Window for mode m (0..4)
~flat = [[\density, 0], [\overlap, 1], [\blend, 0]];
// shift: Translation, no filter, open; +100 Hz for the first five tones, -250 Hz, 0 Hz, +100 Hz for 100 Hz / 8 kHz
~score.(\shift, [[10, \speed, ~spd.(-250)], [12, \speed, 0.5], [14, \speed, ~spd.(100)]], 18,
	~flat ++ [[\window, ~win.(1)], [\speed, ~spd.(100)]]);
// ring: Interference, +100 Hz, open (0-3 s); bandwidth 200 Hz with the reference at 400 Hz (3-6 s)
~score.(\ring, [[3, \overlap, log(10) / log(1000)], [3, \speed, ~spd.(400)]], 6,
	~flat ++ [[\window, ~win.(0)], [\speed, ~spd.(100)]]);
// detect: Detection, no filter, the lock-in at 2 Hz on 440 (0-4 s), 470 (4-6 s), 440 again (6-12): Freeze at 8 s
// (the tone stops at 9 s)
~detect = { |name| ~score.(name, [[4, \speed, ~spd.(470)], [6, \speed, ~spd.(440)], [8, \freeze, 1]], 12,
	[[\density, 0], [\overlap, log(20) / log(500)], [\blend, 0], [\window, ~win.(3)], [\speed, ~spd.(440)]]) };
~detect.(\detect);
~detect.(\detect_clean);
// res: Resonance, 1 kHz, no shift; impulse pings: T60 0.5 s at 1 s, 4 s at 3 s; a burst ping at 9 s (T60 0.5 s)
~score.(\res, [[1, \reset, 1], [1.01, \reset, 0], [2.9, \density, 1], [3, \reset, 1], [3.01, \reset, 0],
	[8.9, \density, log(100) / log(800)], [9, \reset, 1], [9.01, \reset, 0]] ++ ~alt.(\overlap_alt, 1, 8.8), 12,
	[[\window, ~win.(4)], [\size, log(50) / log(600)], [\density, log(100) / log(800)], [\overlap, 1], [\speed, 0.5],
	[\overlap_alt, 0.1], [\overlap_alt, 0.0]]);
// recur: Recursion, +30 Hz, loop 100 ms. A 60 ms 440 Hz burst at 1 s climbs pass by pass (no filter, split 0,
// feedback 0.9: 0-3 s); 800 Hz Q 3, anchored (Overlap 0.9), feedback 1.25: a ping sustains (3-8 s); File tap at 8 s (clear); ping at 9.5 s rebuilds; Freeze at 13 s, Blend
// to 0 at 13.5 s (held); Freeze off at 16 s: dies away
~score.(\recur, [[3, \density, 0.5], [3, \overlap, 0.9], [3.5, \reset, 1], [3.51, \reset, 0],
	[8, \filestate, 1], [8.05, \filestate, 0], [9.5, \reset, 1], [9.51, \reset, 0], [13, \freeze, 1], [16, \freeze, 0]]
	++ ~fb.(0.7, 0.2) ++ ~fb.(0.95, 3) ++ ~fb.(0, 13.5), 19,
	[[\window, ~win.(2)], [\size, log(40) / log(600)], [\density, 0], [\overlap, 0], [\speed, ~spd.(30)],
	[\start, log(50) / log(500)], [\blend, 0.3]]);
// load: Recursion with Blend fully up at load: no feedback (the input stops at 2 s); Blend moved at 3 s, input
// 4-5 s: then it sustains
~score.(\load, [[3, \blend, 0.95], [3.005, \blend, 0.96]], 9,
	[[\window, ~win.(2)], [\size, log(22) / log(600)], [\density, 0.3], [\overlap, 0.6], [\speed, ~spd.(10)],
	[\start, log(25) / log(500)], [\blend, 1.0]]);
// modes: every mode in turn each second, syncs on Record at 0.5 s steps, a Freeze
~ev = (0..7).collect { |i| [i + 0.75, \window, ~win.(i % 5)] } ++ (0..14).collect { |i| [0.6 + (i * 0.5), \record, (i + 1) % 2] };
~score.(\modes, ~ev, 8, [[\window, ~win.(0)], [\size, log(33) / log(600)], [\density, 0.2], [\overlap, 0.8], [\speed, ~spd.(440)],
	[\blend, 0], [\record, 0]]);
// stress: every control swept at random every 5 ms for 30 s (a fixed seed), then feedback 0, Freeze off, the
// input silent, File tap at 31 s
thisThread.randSeed = 1234;
~ev = [];
(0, 0.005 .. 29.995).do { |t|
	if(0.3.coin, { ~ev = ~ev.add([t, [\start, \size, \density, \overlap, \window, \speed, \pitch].choose, 1.0.rand]) });
	if(0.05.coin, { ~ev = ~ev.add([t, \blend, 0.85 + 0.15.rand]) });
	if(0.01.coin, { ~ev = ~ev.add([t, [\reset, \record, \freeze, \source].choose, 2.rand]) });
	if(0.004.coin, { ~ev = ~ev.add([t, [\start_alt, \size_alt, \density_alt, \overlap_alt, \window_alt, \blend_alt].choose, 1.0.rand]) });
	if(0.002.coin, { ~ev = ~ev.add([t, \filestate, 1]); ~ev = ~ev.add([t + 0.1, \filestate, 0]) });
};
~ev = ~ev ++ [[30, \blend, 0], [30, \freeze, 0], [30, \source, 0], [31, \filestate, 1], [31.1, \filestate, 0]];
~score.(\stress, ~ev, 36, [[\blend, 0.5], [\blend, 0.9]] ++ ~alt.(\start_alt, 1, -1) ++ ~alt.(\density_alt, 0, -1));
"SITEST done".postln;
0.exit;
)
"""


def scsynth_render(name, inp):
    osc = f"{OUT}/{name}.osc"
    wav = f"{OUT}/{name}.wav"
    if os.path.exists(wav):
        os.remove(wav)
    exe = os.path.join(sctest.SC_DIR, "scsynth.exe")
    cmd = [exe, "-N", osc, inp, wav, str(SR), "WAV", "float", "-o", "2", "-i", "2", "-m", "65536",
           "-U", os.path.join(sctest.SC_DIR, "plugins")]
    r = subprocess.run(cmd, cwd=sctest.SC_DIR, capture_output=True, text=True, errors="replace", timeout=600)
    log = r.stdout + r.stderr
    open(f"{OUT}/{name}.render.log", "w").write(log)
    bad = [ln for ln in log.splitlines() if "FAILURE" in ln or "not found" in ln or "ERROR" in ln]
    ok = r.returncode == 0 and os.path.exists(wav) and not bad
    check(ok, f"{name}: rendered ({bad[:2]})")
    if not ok:
        print(log[-1500:])
        return None
    return N.read_wav(wav)[0].astype(np.float64)


def wsl_path(p):
    p = os.path.abspath(p).replace("\\", "/")
    return "/mnt/" + p[0].lower() + p[2:]


def module_render(name, inp):
    """the module's own scsynth (armhf, from the SD image) under qemu: ~/sc_linkcheck + ~/armroot (WSL)"""
    osc = f"{OUT}/{name}_m.osc"
    wav = f"{OUT}/{name}_module.wav"
    if os.path.exists(wav):
        os.remove(wav)
    bundle = WSL_HOME + "/sc_linkcheck/bundle"
    cmd = ["wsl", "-u", "andy", "--", "qemu-arm-static", "-L", WSL_HOME + "/armroot",
           "-E", "LD_LIBRARY_PATH=" + bundle, bundle + "/scsynth",
           "-N", wsl_path(osc), wsl_path(inp), wsl_path(wav), str(SR), "WAV", "float", "-i", "2", "-o", "2",
           "-m", "65536", "-U", WSL_HOME + "/sc_linkcheck/plugins"]
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, timeout=1800)
    el = time.time() - t0
    log = (r.stdout + r.stderr).decode("utf-8", "replace").replace("\0", "")
    open(f"{OUT}/{name}_module.log", "w").write(log)
    bad = [ln for ln in log.splitlines() if ("FAILURE" in ln or "not found" in ln or "ERROR" in ln)
           and "open directory failed" not in ln]          # no default synthdefs folder in WSL: harmless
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


def amp_at(x, f):
    """the amplitude of the component at f (a windowed DFT bin; x mono)"""
    n = len(x)
    k = np.arange(n)
    w = np.hanning(n)
    return abs(np.dot(x * w, np.exp(-2j * np.pi * f * k / SR))) / w.sum() * 2


def peak_freq(x, lo, hi):
    n = 1 << int(np.ceil(np.log2(len(x) * 4)))
    sp = np.abs(np.fft.rfft(x * np.hanning(len(x)), n))
    f = np.fft.rfftfreq(n, 1 / SR)
    band = (f >= lo) & (f <= hi)
    i = int(np.argmax(np.where(band, sp, 0)))
    a, b, c = np.log(sp[i - 1] + 1e-30), np.log(sp[i] + 1e-30), np.log(sp[i + 1] + 1e-30)
    return (i + 0.5 * (a - c) / (a - 2 * b + c)) * SR / n


def db(a, b):
    return 20 * np.log10(max(a, 1e-12) / max(b, 1e-12))


def centroid(x):
    sp = np.abs(np.fft.rfft(x * np.hanning(len(x))))
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return float((sp * f).sum() / max(sp.sum(), 1e-12))


def check_shift(y, tag=""):
    """Translation: L = up, R = down; sideband rejection per tone"""
    worst = 99.0
    rows = []
    for i, (f, sh) in enumerate([(440, 100), (1000, 100), (3000, 100), (6000, 100), (200, 100), (440, -250)]):
        L, R = seg(y, 2 * i + 0.5, 2 * i + 1.9)[:, 0], seg(y, 2 * i + 0.5, 2 * i + 1.9)[:, 1]
        want_l, want_r = f + sh, abs(f - sh)
        rl = db(amp_at(L, want_l), amp_at(L, want_r))
        rr = db(amp_at(R, want_r), amp_at(R, want_l))
        lev = amp_at(L, want_l) / (0.1 * 1.4142)
        rows.append(f"{f}{sh:+d}: L {want_l} Hz {rl:.0f} dB, R {want_r} Hz {rr:.0f} dB, level {20 * np.log10(lev):+.1f} dB")
        worst = min(worst, rl, rr)
        check(abs(20 * np.log10(lev)) < 1.0, f"{tag}shift: {f} Hz {sh:+d} Hz = {want_l} Hz on the left at the input's level ({20 * np.log10(lev):+.2f} dB)")
    check(worst >= 30, f"{tag}shift: unwanted sideband >= 30 dB down 200 Hz .. 6 kHz (worst {worst:.0f} dB)\n       " + "\n       ".join(rows))
    # zero shift: both sides = the tone at its level (the Hilbert's real part: same magnitude, phase only)
    z = seg(y, 12.5, 13.9)
    lz, rz = amp_at(z[:, 0], 440), amp_at(z[:, 1], 440)
    check(abs(db(lz, 0.1414)) < 0.5 and abs(db(rz, 0.1414)) < 0.5, f"{tag}shift: Speed centre = the tone unshifted on both sides ({db(lz, 0.1414):+.2f} / {db(rz, 0.1414):+.2f} dB)")
    for (a, f, sh) in ((14.5, 100, 100), (16.5, 8000, 100)):
        s = seg(y, a, a + 1.4)
        r_ = db(amp_at(s[:, 0], f + sh), amp_at(s[:, 0], f - sh))
        print(f"  info {tag}shift: {f} Hz +{sh}: rejection {r_:.0f} dB (edge of the range)")


def sc_nrt():
    print("[nrt]")
    os.makedirs(OUT, exist_ok=True)
    ins = inputs()
    for k, (l, r, dur) in ins.items():
        n = int(dur * SR)
        N.write_wav(f"{OUT}/{k}_in.wav", [np.resize(l, n).astype(np.float32) * (np.arange(n) < len(l)),
                                          np.resize(r, n).astype(np.float32) * (np.arange(n) < len(r))])
    out = run_sclang("scores", SCORES)
    if "SITEST done" not in out:
        return

    def R(name):
        return scsynth_render(name, f"{OUT}/{name}_in.wav")

    y = R("shift")
    if y is not None:
        check_shift(y)

    y = R("ring")
    if y is not None:
        s = seg(y, 0.5, 2.9)
        L, Rr = s[:, 0], s[:, 1]
        a340, a540, a440 = amp_at(L, 340), amp_at(L, 540), amp_at(L, 440)
        check(abs(db(a340, a540)) < 1 and db(a340, a440) > 40, f"ring: 440 x 100 Hz = 340 + 540 equal ({db(a340, a540):+.1f} dB), the carrier gone ({db(a340, a440):.0f} dB down)")
        c = float(np.dot(L, Rr) / np.sqrt(np.dot(L, L) * np.dot(Rr, Rr)))
        check(abs(c) < 0.1, f"ring: left (cos) and right (sin) in quadrature (correlation {c:+.3f})")
        check(abs(db(amp_at(Rr, 540), a540)) < 1, f"ring: both sides equally loud ({db(amp_at(Rr, 540), a540):+.2f} dB)")
        s = seg(y, 4.0, 5.9)[:, 0]
        d40, s840 = amp_at(s, 40), amp_at(s, 840)
        check(db(d40, s840) > 30, f"ring: bandwidth 200 Hz, reference 400 Hz: the 40 Hz difference stays, the 840 Hz sum goes ({db(d40, s840):.0f} dB)")

    for name in ("detect", "detect_clean"):
        y = R(name)
        if y is None:
            continue
        L, Rr = y[:, 0], y[:, 1]
        if name == "detect":
            a = amp_at(seg(L, 2.0, 3.9), 440)
            check(abs(db(a, 0.1414)) < 1.5, f"detect: the 440 Hz tone found in noise at its level ({db(a, 0.1414):+.2f} dB)")
            noise_in = 0.1 * 1.4142
            resid = rms(seg(L, 2.0, 3.9) - 0)
            snr_in = db(0.1414 / np.sqrt(2), noise_in)
            snr_out = db(a / np.sqrt(2), np.sqrt(max(resid ** 2 - (a / np.sqrt(2)) ** 2, 1e-12)))
            check(snr_out - snr_in > 25, f"detect: signal-to-noise better by {snr_out - snr_in:.0f} dB (in {snr_in:.0f} dB, out {snr_out:.0f} dB)")
            off = rms(seg(L, 4.8, 5.9))
            check(db(off, a / np.sqrt(2)) < -20, f"detect: the reference 30 Hz off: the output falls {db(off, a / np.sqrt(2)):.0f} dB")
            back = amp_at(seg(L, 7.0, 7.9), 440)
            hold = amp_at(seg(L, 10.0, 11.9), 440)
            check(abs(db(hold, back)) < 1.5, f"detect: Freeze holds the tone after it stops ({db(hold, back):+.2f} dB)")
        else:
            inp = N.read_wav(f"{OUT}/detect_clean_in.wav")[0].astype(np.float64)
            m = (inp[:, 0] + inp[:, 1]) * 0.7071
            a_, b_, mm = seg(L, 2.0, 3.9), seg(Rr, 2.0, 3.9), seg(m, 2.0, 3.9)
            ca = float(np.dot(a_, mm) / np.sqrt(np.dot(a_, a_) * np.dot(mm, mm)))
            cb = float(np.dot(b_, mm) / np.sqrt(np.dot(b_, b_) * np.dot(mm, mm)))
            check(ca > 0.99 and abs(cb) < 0.05, f"detect: A follows the input's phase (corr {ca:+.3f}), B is its quadrature ({cb:+.3f})")

    y = R("res")
    if y is not None:
        L = y[:, 0]
        f = peak_freq(seg(L, 1.05, 1.4), 900, 1100)
        check(abs(f - 1000) < 2, f"res: the ping rings at 1 kHz ({f:.1f} Hz)")
        e = [rms(seg(L, 1.0 + k * 0.01, 1.01 + k * 0.01)) for k in range(80)]
        e = np.array(e)
        i0 = int(np.argmax(e))
        tdb = 20 * np.log10(e[i0 + 5: i0 + 45] / e[i0 + 5])
        slope = np.polyfit(np.arange(len(tdb)) * 0.01, tdb, 1)[0]
        t60 = -60 / slope
        check(abs(t60 - 0.5) < 0.08, f"res: ring time T60 {t60:.3f} s (set 0.5 s)")
        pk = float(np.max(np.abs(seg(L, 1.0, 1.1))))
        check(0.25 < pk < 0.8, f"res: an impulse ping rings near 0.5 ({pk:.2f})")
        e4 = np.array([rms(seg(L, 3.2 + k * 0.05, 3.25 + k * 0.05)) for k in range(50)])
        sl4 = np.polyfit(np.arange(50) * 0.05, 20 * np.log10(e4 / e4[0]), 1)[0]
        pk4 = float(np.max(np.abs(seg(y, 3.0, 8.5))))
        check(abs(-60 / sl4 - 4) < 0.4 and pk4 < 0.98, f"res: T60 4 s ({-60 / sl4:.2f} s measured), bounded (peak {pk4:.2f})")
        bp = float(np.max(np.abs(seg(L, 9.0, 9.2))))
        check(abs(db(bp, pk)) < 10, f"res: a burst ping rings within 10 dB of an impulse ({db(bp, pk):+.1f} dB)")
        f2 = peak_freq(seg(L, 9.05, 9.4), 900, 1100)
        check(abs(f2 - 1000) < 3, f"res: the burst rings at 1 kHz too ({f2:.1f} Hz)")

    y = R("recur")
    if y is not None:
        L = y[:, 0]
        fr = [peak_freq(seg(L, 1.0 + 0.1 * k + 0.01, 1.0 + 0.1 * k + 0.05), 380, 800) for k in range(1, 6)]
        # the output is the up branch: already shifted once, so pass k sounds 440 + 30 (k + 1)
        check(all(abs(f - (440 + 30 * (k + 1))) < 4 for k, f in zip(range(1, 6), fr)),
              "recur: a burst climbs pass by pass (+30 Hz per 100 ms: %s Hz)" % " ".join("%.0f" % f for f in fr))
        early, late = rms(seg(L, 1.1, 1.5)), rms(seg(L, 2.5, 2.9))
        check(late < 0.3 * early, f"recur: feedback 0.9 with no anchor: the climb fades (rms {early:.4f} -> {late:.4f} over 14 passes)")
        sus = rms(seg(L, 6.5, 7.9))
        pk = float(np.max(np.abs(seg(y, 3.0, 8.0))))
        check(sus > 0.05 and pk < 0.98, f"recur: anchored (Overlap 0.9) + feedback 1.25: a ping sustains (rms {sus:.3f}), bounded (peak {pk:.2f})")
        clr = rms(seg(y, 8.3, 9.4))
        check(clr < 0.002, f"recur: File tap clears it (rms {clr:.4f})")
        back = rms(seg(L, 12.0, 12.9))
        check(back > 0.02, f"recur: a ping rebuilds it (rms {back:.3f})")
        held = rms(seg(L, 15.0, 15.9))
        check(held > 0.01, f"recur: Freeze holds the loop with Blend at 0 (rms {held:.3f})")
        gone = rms(seg(y, 18.0, 18.9))
        check(gone < 0.002, f"recur: Freeze off, Blend 0: it dies away (rms {gone:.4f})")

    y = R("load")
    if y is not None:
        q = rms(seg(y, 2.5, 2.95))
        check(q < 0.002, f"load: Blend fully up at load = no feedback until it moves (rms {q:.4f} after the input stops)")
        sus = rms(seg(y, 6.0, 8.9))
        check(sus > 0.01, f"load: Blend moved: the loop sustains after the input stops (rms {sus:.3f})")

    y = R("modes")
    if y is not None:
        d2 = np.abs(np.diff(y, 2, axis=0))
        pk = float(np.max(d2))
        base = float(np.percentile(d2, 99.9))
        check(pk < 0.06, f"modes: mode changes and syncs without clicks (largest second difference {pk:.4f}, 99.9th pct {base:.4f})")
        lv = [rms(seg(y, i + 0.85, i + 1.7)) for i in range(5)]
        check(all(0.01 < v < 0.35 for v in lv), "modes: every mode at a sensible level (rms %s)" % " ".join("%.3f" % v for v in lv))

    y = R("stress")
    if y is not None:
        fin = bool(np.isfinite(y).all())
        pk = float(np.max(np.abs(y)))
        check(fin and pk < 1.0, f"stress: 30 s of every control at random: finite, below full scale (peak {pk:.3f})")
        lv = rms(seg(y, 2, 29))
        check(lv > 0.01, f"stress: sounding throughout (rms {lv:.3f})")
        end = rms(seg(y, 33, 35.9))
        check(end < 0.003, f"stress: feedback 0 + clear + silence: quiet again (rms {end:.4f})")


def sc_module():
    print("[module]")
    for name in ("shift", "stress"):
        osc = f"{OUT}/{name}.osc"
        if not os.path.exists(osc):
            check(False, f"{name}: no score (run nrt first)")
            continue
        y = module_render(name, f"{OUT}/{name}_in.wav")
        if y is None:
            continue
        pc = N.read_wav(f"{OUT}/{name}.wav")[0].astype(np.float64)
        n = min(len(pc), len(y))
        if name == "shift":
            check_shift(y, "module ")
            diff = float(np.max(np.abs(pc[:n] - y[:n])))
            check(diff < 1e-3, f"module shift: the same as the PC's render (largest difference {diff:.2e})")
        else:
            fin = bool(np.isfinite(y).all())
            pk = float(np.max(np.abs(y)))
            check(fin and pk < 1.0, f"module stress: finite, below full scale (peak {pk:.3f})")
            end = rms(seg(y, 33, 35.9))
            check(end < 0.003, f"module stress: quiet again at the end (rms {end:.4f})")
            dev = rms(seg(pc[:n] - y[:n], 0, 30)) / max(rms(seg(pc, 0, 30)), 1e-9)
            print(f"  info module stress: differs from the PC by {20 * np.log10(max(dev, 1e-12)):.0f} dB rms "
                  "(noise + feedback amplify rounding differences)")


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
OSCdef(\nebtest_state, { var p = ~siPlan.(Main.elapsedTime);
	("NEBTEST state " ++ [p[\mode], p[\src], p[\frz], p[\fb].round(0.001), p[\ref].round(0.01)]).postln }, '/nebtest/state', recvPort: 3000);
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
    while time.time() < end and not any("26_sc_interferometer running" in ln for ln in lines):
        time.sleep(0.1)
    check(any("26_sc_interferometer running" in ln for ln in lines), "live: boots on the PC")
    sock = scsender.ScSend()

    def bundle(pairs):
        sock.send(["%s %s" % (n, v) for n, v in pairs])

    def ctl(name):
        sock.sock.sendto(scsender.osc_message("/nebtest/" + name, 0), ("127.0.0.1", 3000))
        time.sleep(0.2)
    try:
        base = dict(start=0.5, size=0.6, density=0.4, overlap=0.6, window=0.1, blend=0.6, speed=0.75, pitch=0.6,
                    record=0, filestate=0, source=0, freeze=0, freezegate=0, reset=0)
        for _ in range(10):
            bundle(base.items())
            time.sleep(0.005)
        time.sleep(1.2)
        steps = [dict(window=0.3), dict(window=0.5), dict(blend=0.95), dict(reset=1), dict(reset=0),
                 dict(source=1), dict(freeze=1), dict(freeze=0), dict(filestate=1), dict(filestate=0),
                 dict(window=0.7), dict(window=0.9), dict(record=1), dict(speed=0.3), dict(start=0.9)]
        for st_ in steps:
            base.update(st_)
            for _ in range(20):
                bundle(base.items())
                time.sleep(0.0053)
            time.sleep(0.2)
        for v in (0.1, 0.15, 0.6):                      # alt Size (tracking), picked up once it moves
            bundle([("size_alt", v)])
            time.sleep(0.01)
        time.sleep(1.5)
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
    log = [ln[len("sc_interferometer "):] for ln in lines if ln.startswith("sc_interferometer ")]
    want = ["mode 1 Interference", "feedback waits for Blend to move", "mode 2 Translation", "mode 3 Recursion",
            "feedback on Blend", "source noise", "freeze on", "freeze off", "clear", "mode 4 Detection",
            "mode 5 Resonance"]
    pos, ok = 0, True
    for w_ in want:
        while pos < len(log) and log[pos] != w_:
            pos += 1
        if pos >= len(log):
            ok = False
            break
    check(ok, "live: the log follows the controls in order:\n       %s" % log)
    state = next((ln for ln in lines if ln.startswith("NEBTEST state")), "")
    check(state.replace(" ", "").startswith("NEBTESTstate[4,1,0,1.25,"), f"live: the state (Resonance, noise, not frozen, feedback 1.25, a negative reference) {state}")
    cpu = next((ln for ln in lines if ln.startswith("NEBTEST cpu")), "")
    print("  info " + (cpu or "no CPU reading") + " (scsynth on the PC, %)")
    return lines


if __name__ == "__main__":
    want = sys.argv[1:] or ["logic", "nrt", "module", "live"]
    for w_ in want:
        globals()["sc_" + w_]()
    print(f"\n{len(FAILS)} failure(s)" + ("".join("\n  " + f for f in FAILS) if FAILS else ""))
    sys.exit(1 if FAILS else 0)
