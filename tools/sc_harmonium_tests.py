#!/usr/bin/env python3
"""Tests of sc/25_sc_harmonium.scd (a reed organ with drones, a solo melody and bellows; docs/HARMONIUM.md) in
SuperCollider 3.10.4 (the module's version) on the PC.

  python tools/sc_harmonium_tests.py [logic nrt live]

  logic  in sclang (no server): the stepped knobs and their hysteresis, Speed's pumping curve, the drones (lit =
         sounding, the jacks while high, File's latch), the drone sets' notes and scales, the melody (Pitch, Start
         in the scale, the key, hysteresis), Blend's balance, the stops' levels, the bellows modes (steady, pumped,
         Reset strokes: the pulse, resetgate, gates take over for 4 s then Speed again, primed after load), the
         alt layer (pickup, the key, the alt reset), and the messages ~hmCommit sends (a key change, a drone on /
         off, nothing when nothing changed)
  nrt    scores built by the patch's own ~hmHandle / ~hmCommit (the same messages the module gets), rendered by the
         PC's scsynth (identical to the module's): the melody's tuning (Pitch, Start, the key), the drones' notes,
         the stops (16' an octave down, 4' up, the celeste beating), the wind (steady, hand pumping, gate strokes,
         depth 0 = never pumped), pressure brightening the reeds, the swell, no aliasing at the top, levels, the
         noises, silence with nothing playing
  live   the patch in the PC's sclang (server muted), driven through the firmware's OSC encoder: it boots, every
         control is handled without an error, the log follows (drone set, stops, key, drones, wind), the CPU
Renders and logs go to firmware/dist/sc_harmonium/.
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

PATCH = os.path.join(ROOT, "sc", "25_sc_harmonium.scd").replace("\\", "/")
OUT = os.path.join(ROOT, "firmware", "dist", "sc_harmonium").replace("\\", "/")
SR = 48000
FAILS = []


def check(ok, msg):
    print(("  ok   " if ok else "  FAIL ") + msg)
    if not ok:
        FAILS.append(msg)


def run_sclang(name, script, timeout=300):
    os.makedirs(OUT, exist_ok=True)
    path = f"{OUT}/{name}.scd"
    open(path, "w").write(script.replace("%(patch)s", PATCH).replace("%(out)s", OUT))
    code, out = sctest.sclang(path, timeout)
    open(f"{OUT}/{name}.log", "w").write(out)
    for ln in out.splitlines():
        if ln.startswith("HMTEST ok") or ln.startswith("HMTEST FAIL"):
            check(ln.startswith("HMTEST ok"), ln[12:])
    errs = [ln for ln in out.splitlines() if "ERROR" in ln]
    check("HMTEST done" in out and not errs, f"{name}: the script ran to the end ({errs[:2]})")
    if errs or "HMTEST done" not in out:
        print(out[-3000:])
    return out


# ---- logic ---------------------------------------------------------------------------------------------------------
LOGIC = r"""(
~nrtTest = true;
~hmQuiet = true;
"%(patch)s".load;
~t = { |cond, what, val| (if(cond, "HMTEST ok   ", "HMTEST FAIL ") ++ what ++ " | " ++ val).postln };
~near = { |a, b, tol = 1e-6| (a - b).abs < tol };
~msgs = [];
~hmSend = { |m| ~msgs = ~msgs.add(m) };
~cmds = { |name| ~msgs.select { |m| m[0] == name } };
~isReed = { |m| [\hm_reed, \hm_reedb].includes(m[1]) };

// --- stepped knobs ---
~t.((0..7).collect { |i| ~hmZone.((i + 0.5) / 8, 8, nil) } == (0..7), "Size: eight zones", (0..7).collect { |i| ~hmZone.((i + 0.5) / 8, 8, nil) });
~t.(~hmZone.(0.255, 8, 1) == 1 and: { ~hmZone.(0.265, 8, 1) == 2 } and: { ~hmZone.(0.245, 8, 2) == 2 } and: { ~hmZone.(0.2, 8, 2) == 1 },
	"Size: hysteresis (0.08 of a zone past the edge)", [~hmZone.(0.255, 8, 1), ~hmZone.(0.265, 8, 1), ~hmZone.(0.245, 8, 2), ~hmZone.(0.2, 8, 2)]);
~t.(~hmZone.(1.0, 6, nil) == 5 and: { ~hmZone.(0, 6, nil) == 0 }, "Density: six stops, the ends", [~hmZone.(0, 6, nil), ~hmZone.(1.0, 6, nil)]);

// --- Speed: pumping ---
~t.([0.5, 0.52, 0.375, 0.625, 0.4].every { |v| ~hmPump.(v)[0] == 0 }, "Speed: steady wind between the clicks (inclusive)", ~hmPump.(0.625));
~t.(~near.(~hmPump.(0.244)[0], 0.8, 0.02) and: { ~near.(~hmPump.(0.756)[0], 0.8, 0.02) }, "Speed: 0.8 Hz a third of the way out (0.244 / 0.756)", [~hmPump.(0.244), ~hmPump.(0.756)]);
~t.(~near.(~hmPump.(1)[0], 7) and: { ~near.(~hmPump.(0)[0], 7) } and: { ~near.(~hmPump.(0.626)[0], 0.25, 0.01) }, "Speed: 0.25 Hz just past a click, 7 Hz at the ends", [~hmPump.(0.626), ~hmPump.(1)]);
~t.(~hmPump.(0.3)[1] == 0 and: { ~hmPump.(0.7)[1] == 1 }, "Speed: left = hand, right = foot", [~hmPump.(0.3), ~hmPump.(0.7)]);

// --- drones ---
~hmReset.(0);
~p = ~hmPlan.(5);
~t.(~p[\drones] == [nil, nil, nil, nil] and: { ~p[\mel] == 60 }, "at rest: no drones, the melody on middle C", ~p[\drones] ++ [~p[\mel]]);
~hmHandle.(\record, 1, 5); ~hmHandle.(\freeze, 1, 5);
~p = ~hmPlan.(5);
~t.(~p[\drones] == [36, nil, nil, 60], "Record lit = the pedal (C2), Freeze lit = drone 4 (C4) in Sa Pa", ~p[\drones]);
~hmHandle.(\file, 1, 5); ~hmHandle.(\source, 1, 5);
~t.(~hmPlan.(5)[\drones] == [36, 48, 55, 60], "all four lit: C2 C3 G3 C4", ~hmPlan.(5)[\drones]);
~hmHandle.(\file, 2, 5);
~t.(~hmPlan.(5)[\drones][1].isNil, "File: an incrementing value counts by its parity", ~hmPlan.(5)[\drones]);
~hmReset.(0);
~hmHandle.(\sourcegate, 1, 5);
~t.(~hmPlan.(5)[\drones] == [nil, nil, nil, nil], "sourcegate before any gate level (older firmware: the stock 10 ms trigger): ignored", ~hmPlan.(5)[\drones]);
~hmHandle.(\recordgate, 0, 5); ~hmHandle.(\sourcegate, 1, 5);
~t.(~hmPlan.(5)[\drones] == [nil, nil, 55, nil], "Source's jack high = drone 3 while high (uf2_18 gate levels)", ~hmPlan.(5)[\drones]);
~hmHandle.(\sourcegate, 0, 5);
~t.(~hmPlan.(5)[\drones] == [nil, nil, nil, nil], "Source's jack low: off", ~hmPlan.(5)[\drones]);
~hmHandle.(\freeze, 1, 5); ~hmHandle.(\freezegate, 1, 5); ~hmHandle.(\freezegate, 0, 5);
~t.(~hmPlan.(5)[\drones][3] == 60, "a lit button stays on whatever its jack does", ~hmPlan.(5)[\drones]);
// drone sets
~hmReset.(0);
[\record, \file, \source, \freeze].do { |b| ~hmHandle.(b, 1, 5) };
~r = (0..7).collect { |i| ~hmHandle.(\size, (i + 0.5) / 8, 5); ~hmPlan.(5)[\drones] - 48 };
~t.(~r == ~hmSets.collect(_[\notes]), "Size steps through the eight drone sets", ~r);
~hmHandle.(\size, 4.5 / 8, 5);
~t.(~hmPlan.(5)[\drones] == [36, 51, 55, 60], "minor: C2 Eb3 G3 C4", ~hmPlan.(5)[\drones]);

// --- the melody ---
~hmReset.(0);
~hmHandle.(\pitch, 0.6 + (7 / 60), 5);
~t.(~hmPlan.(5)[\mel] == 67, "Pitch +7 semitones = G4", ~hmPlan.(5)[\mel]);
~hmHandle.(\pitch, 0.6 + (7.4 / 60), 5);
~t.(~hmPlan.(5)[\mel] == 67, "Pitch: hysteresis (7.4 stays on G4)", ~hmPlan.(5)[\mel]);
~hmHandle.(\pitch, 0.6 + (7.7 / 60), 5);
~t.(~hmPlan.(5)[\mel] == 68, "Pitch: 7.7 = G#4", ~hmPlan.(5)[\mel]);
~hmHandle.(\pitch, 0.6 - (12 / 60), 5);
~t.(~hmPlan.(5)[\mel] == 48, "Pitch -1 V = an octave down", ~hmPlan.(5)[\mel]);
~hmHandle.(\pitch, 0.6, 5);
~r = (0..14).collect { |i| ~hmHandle.(\start, (i + 0.5) / 15, 5); ~hmPlan.(5)[\mel] - 60 };
~t.(~r == [0, 2, 4, 5, 7, 9, 11, 12, 14, 16, 17, 19, 21, 23, 24], "Start: two octaves of the major scale (Sa Pa)", ~r);
~hmHandle.(\size, 1.5 / 8, 5);
~hmHandle.(\start, 0.0, 5);
~r = (0..10).collect { |i| ~hmHandle.(\start, (i + 0.5) / 11, 5); ~hmPlan.(5)[\mel] - 60 };
~t.(~r == [0, 3, 5, 8, 10, 12, 15, 17, 20, 22, 24], "Start in Sa Ma: Malkauns, 11 keys", ~r);
~hmReset.(0);
~hmHandle.(\size_alt, 0.1, 5); ~hmHandle.(\size_alt, 2.5 / 12, 5.005);
~hmHandle.(\record, 1, 5);
~p = ~hmPlan.(5);
~t.(~hmState[\key] == 2 and: { ~p[\mel] == 62 } and: { ~p[\drones][0] == 38 }, "alt Size = the key: D moves the melody and the drones", [~hmState[\key], ~p[\mel], ~p[\drones]]);
~hmHandle.(\size_alt, 0.9, 5.01);
~t.(~hmState[\key] == 0, "alt reset (a jump over 0.2): back to C", ~hmState[\key]);

// --- Blend, stops ---
~t.(~hmBalance.(0) == [1, 0] and: { ~hmBalance.(0.5) == [1, 1] } and: { ~hmBalance.(1) == [0, 1] } and: { ~hmBalance.(0.25) == [1, 0.5] },
	"Blend: drones only .. both full at noon .. melody only", [~hmBalance.(0.25), ~hmBalance.(0.75)]);
~hmReset.(0);
~hmHandle.(\blend, 0, 5);
~t.(~hmPlan.(5)[\mel].isNil, "Blend fully anticlockwise: no melody voice at all", ~hmPlan.(5)[\mel]);
~hmHandle.(\blend, 1, 5); ~hmHandle.(\record, 1, 5);
~t.(~hmPlan.(5)[\drones] == [nil, nil, nil, nil] and: { ~hmPlan.(5)[\dronesOn][0] == 36 }, "Blend fully clockwise: no drone voices (the button still counts)", ~hmPlan.(5)[\drones]);
~r = (0..5).collect { |i| ~hmHandle.(\density, (i + 0.5) / 6, 5); ~hmPlan.(5)[\ranks].collect { |x| x.round(0.001) } };
~t.(~r[0] == [0, 1, 0, 0] and: { ~r[2][0] > 0 } and: { ~r[3][2] > 0 } and: { ~r[5].every { |x| x > 0 } } and: { ~r[1][3] > 0 },
	"Density: 8', + celeste, 16' + 8', 8' + 4', three, full", ~r);
~t.(~r[5].sum > ~r[0].sum and: { ~r[5].sum < (~r[0].sum * 2.5) }, "more stops = louder, but not four times", [~r[0].sum, ~r[5].sum]);

// --- the bellows ---
~hmReset.(0);
~hmHandle.(\speed, 0.5, 2);
~t.(~hmPlan.(2)[\mode] == 0, "Speed in the middle: steady wind", ~hmPlan.(2)[\mode]);
~hmHandle.(\speed, 0.3, 2);
~p = ~hmPlan.(2);
~t.(~p[\mode] == 1 and: { ~p[\style] == 0 } and: { ~p[\rate] > 0.3 }, "Speed left of the click: pumped by hand", [~p[\mode], ~p[\style], ~p[\rate]]);
~hmHandle.(\reset, 1, 0.5); ~hmHandle.(\reset, 0, 0.51);
~t.(~hmPlan.(0.55)[\push] == 0 and: { ~hmPlan.(0.55)[\mode] == 1 }, "Reset within 1 s of load: ignored", ~hmPlan.(0.55)[\push]);
~hmHandle.(\reset, 1, 3); ~hmHandle.(\reset, 0, 3.01);
~t.(~hmPlan.(3.05)[\push] == 1 and: { ~hmPlan.(3.05)[\mode] == 2 }, "a Reset pulse: a stroke (push), the gates take over", [~hmPlan.(3.05)[\push], ~hmPlan.(3.05)[\mode]]);
~t.(~hmPlan.(3.13)[\push] == 0, "a pulse alone pushes for 0.12 s", ~hmPlan.(3.13)[\push]);
~hmHandle.(\resetgate, 1, 4); ~hmHandle.(\reset, 1, 4);
~t.(~hmPlan.(4.5)[\push] == 1, "resetgate high: still pushing at 0.5 s", ~hmPlan.(4.5)[\push]);
~hmHandle.(\resetgate, 0, 4.6); ~hmHandle.(\reset, 0, 4.6);
~t.(~hmPlan.(4.61)[\push] == 0 and: { ~hmPlan.(4.61)[\mode] == 2 }, "resetgate low: the push ends, still on gate strokes", [~hmPlan.(4.61)[\push], ~hmPlan.(4.61)[\mode]]);
~t.(~hmPlan.(8.5)[\mode] == 2 and: { ~hmPlan.(8.7)[\mode] == 1 }, "4 s after the last stroke: back to Speed's pumping", [~hmPlan.(8.5)[\mode], ~hmPlan.(8.7)[\mode]]);
~hmHandle.(\speed, 0.5, 9);
~t.(~hmPlan.(9)[\mode] == 0, "and to steady wind with Speed in the middle", ~hmPlan.(9)[\mode]);
~hmReset.(0);
[\record, \file].do { |b| ~hmHandle.(b, 1, 5) };
~t.(~hmPlan.(5)[\open] == 3, "the keys open: melody + two drones = 3 (they use the wind)", ~hmPlan.(5)[\open]);

// --- alt layer ---
~hmReset.(0);
~hmHandle.(\density_alt, 0.7, 5); ~hmHandle.(\density_alt, 0.705, 5.005);
~t.(~near.(~hmState[\celeste], 2 * (15 ** 0.45)), "alt Density: a stored value does nothing (pickup)", ~hmState[\celeste]);
~hmHandle.(\density_alt, 0.75, 5.01);
~t.(~near.(~hmState[\celeste], 2 * (15 ** 0.75)), "alt Density: turned = celeste 2 * 15^v cents", ~hmState[\celeste]);
~hmHandle.(\pitch_alt, 0.0, 6); ~hmHandle.(\pitch_alt, 0.1, 6.005);
~t.(~near.(~hmState[\tune], 10), "alt Pitch: tune up 100 cents x v", ~hmState[\tune]);
~hmHandle.(\window_alt, 0.3, 7); ~hmHandle.(\window_alt, 0.45, 7.005); ~hmHandle.(\window_alt, 0.6, 7.01);
~t.(~near.(~hmState[\room], 0.6), "alt Window: room", ~hmState[\room]);
~t.(~hmAltDefaults.keys.every { |k| ~hmAltMap[k].notNil }, "every alt default has a mapping", ~hmAltDefaults.keys);

// --- the messages ---
~hmReset.(0);
~hmCtx = (root: 0, bus0: 100, reed: 4, mech: 6, gHead: 10, gKeys: 11, bellows: 1000, out: 1001, nextID: 2000);
~msgs = [];
~hmStart.value;
~hmCommit.(2);
~t.(~cmds.(\s_new).count { |m| ~isReed.(m) } == 1, "at rest: one key (the melody)", ~cmds.(\s_new).collect(_[1]));
~msgs = [];
~hmCommit.(2.1);
~t.(~msgs.isEmpty, "nothing changed: nothing sent", ~msgs);
~hmHandle.(\record, 1, 2.2); ~hmCommit.(2.2);
~k = ~cmds.(\s_new).select { |m| ~isReed.(m) };
~t.(~k.size == 1 and: { ~near.(~k[0][~k[0].indexOf(\freq) + 1], 36.midicps, 1e-3) } and: { ~cmds.(\s_new).any { |m| m[1] == \hm_click } },
	"Record lit: the pedal key starts (C2), a stop knob sound", ~k);
~msgs = [];
~hmHandle.(\pitch, 0.6 + (2 / 60), 2.3); ~hmCommit.(2.3);
~t.(~cmds.(\n_set).count { |m| m[2] == \gate and: { m[3] == 0 } } == 1 and: { ~cmds.(\s_new).count { |m| ~isReed.(m) } == 1 },
	"a new melody note: the old key released, the new one started", ~msgs.collect(_[0]));
~msgs = [];
~hmHandle.(\record, 0, 2.4); ~hmCommit.(2.4);
~t.(~cmds.(\n_set).count { |m| m[2] == \gate and: { m[3] == 0 } } == 1 and: { ~cmds.(\s_new).count { |m| ~isReed.(m) } == 0 },
	"Record off: the pedal released", ~msgs);
~msgs = [];
~hmHandle.(\density, 0.99, 2.5); ~hmCommit.(2.5);
~r = ~cmds.(\s_new).select { |m| ~isReed.(m) }.collect { |m| m[m.indexOf(\rank) + 1] };
~t.(~cmds.(\c_set).size == 4 and: { ~r.sort == [0, 2, 3] }, "full stops: four rank levels, the melody's 16', 4' and celeste reeds start", ~r);
~msgs = [];
~hmHandle.(\density, 0.01, 2.55); ~hmCommit.(2.55);
~t.(~cmds.(\n_set).count { |m| m[2] == \gate and: { m[3] == 0 } } == 3 and: { ~cmds.(\s_new).isEmpty }, "back to 8': those three stop, nothing new", ~msgs);
~msgs = [];
~hmHandle.(\speed, 0.2, 2.6); ~hmCommit.(2.6);
~t.(~cmds.(\n_set).collect(_[2]).includes(\rate) and: { ~cmds.(\n_set).collect(_[2]).includes(\mode) }, "Speed: the bellows' rate and mode", ~msgs);
"HMTEST done".postln;
0.exit;
)
"""


def sc_logic():
    print("[logic]")
    run_sclang("logic", LOGIC)


# ---- NRT renders ---------------------------------------------------------------------------------------------------
# One sclang run writes every score (the patch's ~hmHandle / ~hmCommit driven every 5 ms); the PC's scsynth renders.
SCORES = r"""(
~nrtTest = true;
~hmQuiet = true;
"%(patch)s".load;
~defdir = "%(out)s/defs";
File.mkdir(~defdir);
~hmDefs.value.do { |d| d.writeDefFile(~defdir) };
~score = { |name, events, dur, init|
	var rows = [[0.0, [\d_load, ~defdir +/+ "*.scsyndef"]]], ei = 0;
	~tNow = 0.0;
	~hmSend = { |m| rows = rows.add([~tNow + 0.001, m]) };
	~hmCtx = (root: 0, bus0: 100, reed: 4, mech: 6, gHead: 10, gKeys: 11, bellows: 1000, out: 1001, nextID: 2000);
	~hmReset.(-10);
	(init ? []).do { |e| ~hmHandle.(e[0], e[1], -10) };
	~hmStart.value;
	events = events.sort { |a, b| a[0] <= b[0] };
	(0, 0.005 .. dur - 0.01).do { |t|
		~tNow = t;
		while({ ei < events.size and: { events[ei][0] <= (t + 1e-9) } }, { ~hmHandle.(events[ei][1], events[ei][2], t); ei = ei + 1 });
		~hmCommit.(t);
	};
	rows = rows.add([dur, [\c_set, 0, 0]]);
	Score(rows).sort.writeOSCFile("%(out)s/" ++ name ++ ".osc");
	("HMTEST score " ++ name).postln;
};
// quiet noises and dry for the measurements (alt Blend 0, alt Window 0, alt Overlap 0) unless a test wants them
~dry = [\blend_alt, \window_alt, \overlap_alt].collect { |k| [0.15, 0.1, 0.05, 0.0].collect { |v| [k, v] } }.flatten(1);
// an alt knob turned to v: a first value 0.05 away (the stream starts there), then v (picked up: moved > 0.02)
~alt = { |name, v, t| [[t, name, if(v < 0.5, v + 0.05, v - 0.05)], [t + 0.005, name, v]] };
// tune: the melody alone, 8', steady wind, Blend fully clockwise; C4, then Pitch +7 (G4), Start 3rd key (E4),
// the key D (D4), back to C4
~score.(\tune, [[2, \pitch, 0.6 + (7/60)], [4, \pitch, 0.6], [4, \start, 2.5 / 15], [6, \start, 0]]
	++ ~alt.(\size_alt, 2.5 / 12, 6), 8, ~dry ++ [[\blend, 1], [\density, 0.05], [\speed, 0.5], [\overlap, 0.35], [\window, 0.7]]);
// drones: drones only, Sa Pa all four (0-3 s), then minor (3-6 s)
~score.(\drones, [[3, \size, 4.5 / 8]], 6, ~dry ++ [[\blend, 0], [\density, 0.05], [\record, 1], [\file, 1], [\source, 1], [\freeze, 1]]);
// stops: the melody on A3 (220 Hz): 8' (0-2), 16' + 8' (2-4), 8' + 4' (4-6), 8' + celeste (6-9)
~score.(\stops, [[2, \density, 2.5 / 6], [4, \density, 3.5 / 6], [6, \density, 1.5 / 6]], 9,
	~dry ++ [[\blend, 1], [\density, 0.05], [\pitch, 0.6 - (3/60)]]);
// pump: depth 1; steady (0-3), hand pumping at 0.8 Hz (3-9), foot (9-13), Reset gates every 0.5 s, held 0.2 s
// (13-17), then nothing (Speed in the middle): steady again after 4 s (21-24); depth 0 with hand pumping (24-28)
~ev = [[3, \speed, 0.244], [9, \speed, 0.756], [13, \speed, 0.5]];
(0..7).do { |i| var t = 13 + (i * 0.5); ~ev = ~ev ++ [[t, \reset, 1], [t, \resetgate, 1], [t + 0.01, \reset, 0], [t + 0.2, \resetgate, 0]] };
~ev = ~ev ++ [[24, \overlap, 0], [24, \speed, 0.244]];
~score.(\pump, ~ev, 28, ~dry ++ [[\blend, 1], [\density, 0.05], [\overlap, 1], [\speed, 0.5]]);
// swell: closed (0-2), open (2-4)
~score.(\swell, [[2, \window, 1]], 4, ~dry ++ [[\blend, 1], [\density, 0.05], [\window, 0]]);
// top: the highest melody notes with every stop: C6 with 4' = C7 (0-2), Pitch +2 octaves more clamps at E7 (2-4)
~score.(\top, [[2, \pitch, 0.6 + (40/60)]], 4, ~dry ++ [[\blend, 1], [\density, 0.99], [\window, 1], [\pitch, 0.6 + (24/60)]]);
// full: melody + four drones, every stop, hand pumping, depth 0.6, noises and room at their defaults, the melody
// walking; then everything off (Blend 0, all drones off) = silence
~ev = (0..15).collect { |i| [0.5 + (i * 0.4), \start, ((i * 5) % 15 + 0.5) / 15] };
~ev = ~ev ++ [[7, \record, 0], [7, \file, 0], [7, \source, 0], [7, \freeze, 0], [7, \blend, 0]];
~score.(\full, ~ev, 10, [[\blend, 0.5], [\density, 0.99], [\record, 1], [\file, 1], [\source, 1], [\freeze, 1],
	[\speed, 0.244], [\overlap, 0.6], [\window, 0.8]]);
// noises: the mechanism at full, no reeds audible (swell shut, Blend fully drones, no drones), drones toggled
~score.(\noises, [[1, \record, 1], [1.5, \record, 0], [2, \blend, 1], [3, \pitch, 0.7]], 4,
	[[\blend_alt, 0.25], [\blend_alt, 0.4], [\blend_alt, 0.55], [\blend_alt, 0.7], [\blend_alt, 0.85], [\blend_alt, 1.0],
	[\blend, 0], [\window, 0], [\density, 0.05]]);
"HMTEST done".postln;
0.exit;
)
"""


def scsynth_render(name):
    osc = f"{OUT}/{name}.osc"
    wav = f"{OUT}/{name}.wav"
    if os.path.exists(wav):
        os.remove(wav)
    exe = os.path.join(sctest.SC_DIR, "scsynth.exe")
    cmd = [exe, "-N", osc, "_", wav, str(SR), "WAV", "float", "-o", "2", "-i", "0", "-m", "65536",
           "-U", os.path.join(sctest.SC_DIR, "plugins")]
    r = subprocess.run(cmd, cwd=sctest.SC_DIR, capture_output=True, text=True, errors="replace", timeout=300)
    log = r.stdout + r.stderr
    open(f"{OUT}/{name}.render.log", "w").write(log)
    bad = [ln for ln in log.splitlines() if "FAILURE" in ln or "not found" in ln or "ERROR" in ln]
    ok = r.returncode == 0 and os.path.exists(wav) and not bad
    check(ok, f"{name}: rendered ({bad[:2]})")
    if not ok:
        print(log[-1500:])
        return None
    return N.read_wav(wav)[0].astype(np.float64)


def seg(x, t0, t1):
    return x[int(t0 * SR):int(t1 * SR)]


def rms(x):
    return float(np.sqrt(np.mean(x ** 2))) if len(x) else 0.0


def spectrum(x):
    x = x.mean(axis=1) if x.ndim > 1 else x
    n = 1 << int(np.ceil(np.log2(len(x) * 2)))
    sp = np.abs(np.fft.rfft(x * np.hanning(len(x)), n))
    return np.fft.rfftfreq(n, 1 / SR), sp


def peak_near(x, f0, cents=60):
    """the strongest frequency within +-cents of f0 (parabolic interpolation)"""
    f, sp = spectrum(x)
    lo, hi = f0 * 2 ** (-cents / 1200), f0 * 2 ** (cents / 1200)
    band = (f >= lo) & (f <= hi)
    i = int(np.argmax(np.where(band, sp, 0)))
    a, b, c = np.log(sp[i - 1] + 1e-30), np.log(sp[i] + 1e-30), np.log(sp[i + 1] + 1e-30)
    return (i + 0.5 * (a - c) / (a - 2 * b + c)) * SR / (len(sp) - 1) / 2, sp[i]


def level_at(x, f0, cents=40):
    return peak_near(x, f0, cents)[1]


def cents(f, ref):
    return 1200 * np.log2(f / ref)


def centroid(x):
    f, sp = spectrum(x)
    return float((sp * f).sum() / max(sp.sum(), 1e-12))


def envelope(x, hop=0.01):
    m = x.mean(axis=1) if x.ndim > 1 else x
    h = int(hop * SR)
    return np.array([rms(m[i:i + h]) for i in range(0, len(m) - h, h)])


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)


def sc_nrt():
    print("[nrt]")
    out = run_sclang("scores", SCORES)
    if "HMTEST done" not in out:
        return
    y = scsynth_render("tune")
    if y is not None:
        for (a, b, note, what) in ((0.6, 1.9, 60, "C4 at rest"), (2.6, 3.9, 67, "Pitch +7 = G4"),
                                   (4.6, 5.9, 64, "Start's third key in the major scale = E4"),
                                   (6.6, 7.9, 62, "the key D (alt Size) = D4")):
            fr, _ = peak_near(seg(y, a, b), hz(note))
            check(abs(cents(fr, hz(note))) < 3, f"tune: {what} ({cents(fr, hz(note)):+.1f} cents)")
        s = seg(y, 0.6, 1.9)
        h1, h2 = level_at(s, hz(60)), level_at(s, hz(72))
        check(h1 > 0.25 * h2, f"tune: the fundamental is there (h1 / h2 {20 * np.log10(h1 / h2):+.1f} dB): no octave jump")
        lv = rms(s)
        check(0.03 < lv < 0.3, f"tune: the melody alone at a sensible level (rms {lv:.3f})")
    y = scsynth_render("drones")
    if y is not None:
        s = seg(y, 1.0, 2.9)
        got = [20 * np.log10(level_at(s, hz(m)) / level_at(s, hz(48)) + 1e-12) for m in (36, 48, 55, 60)]
        check(all(g > -20 for g in got), "drones: Sa Pa sounds C2 C3 G3 C4 (dB re C3: %s)" % " ".join("%.0f" % g for g in got))
        s2 = seg(y, 4.0, 5.9)
        eb, e_ = level_at(s2, hz(51)), level_at(s2, hz(52))
        check(eb > 10 * e_, f"drones: minor has Eb3 ({20 * np.log10(eb / max(e_, 1e-12)):.0f} dB over E3)")
        g3 = level_at(s, hz(55)) / level_at(s2, hz(55))
        check(0.5 < g3 < 2, f"drones: G3 kept across the change ({20 * np.log10(g3):+.1f} dB)")
        L, R = rms(s[:, 0]), rms(s[:, 1])
        check(abs(20 * np.log10(L / R)) < 4, f"drones: spread over both sides (L/R {20 * np.log10(L / R):+.1f} dB)")
    y = scsynth_render("stops")
    if y is not None:
        a8, a16, a4, ac = seg(y, 0.8, 1.9), seg(y, 2.8, 3.9), seg(y, 4.8, 5.9), seg(y, 6.8, 8.9)
        r16 = level_at(a16, 110) / max(level_at(a8, 110), 1e-12)
        check(r16 > 10, f"stops: 16' adds A2, an octave down ({20 * np.log10(r16):.0f} dB more at 110 Hz)")
        def even_odd(a):
            ev = sum(level_at(a, 220 * k) ** 2 for k in range(2, 13, 2))
            od = sum(level_at(a, 220 * k) ** 2 for k in range(1, 13, 2))
            return ev / od
        r4 = even_odd(a4) / even_odd(a8)
        check(r4 > 1.26, f"stops: 4' adds A4's series, an octave up (even harmonics vs odd {10 * np.log10(r4):+.1f} dB)")
        m = ac.mean(axis=1)
        hop, win = int(0.01 * SR), int(0.2 * SR)
        k = np.arange(win)
        probe = np.hanning(win) * np.exp(-2j * np.pi * 220 * k / SR)
        e = np.array([abs(np.dot(m[i:i + win], probe)) for i in range(0, len(m) - win, hop)])
        e = e - e.mean()
        sp = np.abs(np.fft.rfft(e * np.hanning(len(e)), 8192))
        fr = np.fft.rfftfreq(8192, 0.01)
        band = (fr > 0.2) & (fr < 6)
        beat = fr[band][np.argmax(sp[band])]
        dt = [((((57 * 7919) + (i * 104729)) % 1000) / 1000 - 0.5) * 3 for i in range(4)]
        want = 220 * abs(2 ** ((2 * (15 ** 0.45) + dt[3] - dt[1]) / 1200) - 1)
        check(abs(beat - want) < 0.25, f"stops: the celeste beats against the 8' ({beat:.2f} Hz, tuned {want:.2f})")
    y = scsynth_render("pump")
    if y is not None:
        e = envelope(y, 0.01)
        t = np.arange(len(e)) * 0.01
        e5 = envelope(y, 0.05)          # whole periods don't fit 10 ms: a steady tone would ripple
        t5 = np.arange(len(e5)) * 0.05

        def swing(a, b):
            w = e5[(t5 >= a) & (t5 < b)]
            return 20 * np.log10(np.percentile(w, 95) / max(np.percentile(w, 5), 1e-9))
        sw0, swh, swf, swg, sws, swd = swing(1, 2.9), swing(5, 9), swing(11, 13), swing(14, 17), swing(21.5, 23.9), swing(25.5, 27.9)
        check(sw0 < 1.0, f"pump: steady wind is steady (swing {sw0:.1f} dB)")
        check(swh > 6, f"pump: hand pumping at depth 1 swells (swing {swh:.1f} dB)")
        check(1.0 < swf < swh, f"pump: foot pedals are smoother ({swf:.1f} dB)")
        check(swg > 4, f"pump: Reset gates pump it ({swg:.1f} dB)")
        check(sws < 1.5, f"pump: 4 s after the last gate, steady again ({sws:.1f} dB)")
        check(swd < 1.0, f"pump: depth 0 = pumping never shows ({swd:.1f} dB)")
        w = e[(t >= 5) & (t < 9)]
        w = w - w.mean()
        sp = np.abs(np.fft.rfft(w * np.hanning(len(w)), 8192))
        fr = np.fft.rfftfreq(8192, 0.01)
        band = (fr > 0.2) & (fr < 4)
        rate = fr[band][np.argmax(sp[band])]
        check(abs(rate - 0.8) < 0.1, f"pump: the swells come at Speed's rate ({rate:.2f} Hz, the click = 0.8)")
        # gates: louder within 0.25 s after each gate than just before the next
        g = [(rms(seg(y, 13 + i * 0.5 + 0.15, 13 + i * 0.5 + 0.25)), rms(seg(y, 13 + i * 0.5 + 0.4, 13 + i * 0.5 + 0.5)))
             for i in range(2, 8)]
        check(all(a > b for a, b in g), "pump: each gate is a push (louder after it, fading before the next)")
        # brightness follows the pressure: the swell's peaks are brighter than its troughs
        tops = [k for k in range(len(e)) if 5 <= t[k] < 9 and e[k] > np.percentile(w + e[(t >= 5) & (t < 9)].mean(), 85)]
        lows = [k for k in range(len(e)) if 5 <= t[k] < 9 and e[k] < np.percentile(e[(t >= 5) & (t < 9)], 30)]
        ct = np.mean([centroid(seg(y, t[k], t[k] + 0.01)) for k in tops])
        cl = np.mean([centroid(seg(y, t[k], t[k] + 0.01)) for k in lows])
        check(ct > cl * 1.1, f"pump: harder wind = brighter reeds (centroid {ct:.0f} vs {cl:.0f} Hz)")
    y = scsynth_render("swell")
    if y is not None:
        c0, c1 = centroid(seg(y, 0.8, 1.9)), centroid(seg(y, 2.8, 3.9))
        l0, l1 = rms(seg(y, 0.8, 1.9)), rms(seg(y, 2.8, 3.9))
        check(c1 > 1.5 * c0 and l1 > l0, f"swell: open = brighter ({c0:.0f} -> {c1:.0f} Hz) and louder ({20 * np.log10(l1 / l0):+.1f} dB)")
    y = scsynth_render("top")
    if y is not None:
        for (a, b, top) in ((0.5, 1.9, 84), (2.5, 3.9, 100)):
            f, sp = spectrum(seg(y, a, b))
            harm = np.zeros_like(sp, dtype=bool)
            for base in (hz(top) / 2, hz(top) * 2 ** (2 * (15 ** 0.45) / 1200)):
                for k in range(1, int(20000 / base) + 1):
                    harm |= np.abs(f - k * base) < 25
            p = sp ** 2
            sel = (f > 100) & (f < 20000)
            ratio = 10 * np.log10(p[sel & ~harm].sum() / p[sel & harm].sum())
            check(ratio < -35, f"top: MIDI {top} with every stop: little aliasing (off-harmonic energy {ratio:.0f} dB)")
    y = scsynth_render("full")
    if y is not None:
        pk = float(np.max(np.abs(y)))
        check(np.isfinite(y).all() and pk < 0.98, f"full: melody + four drones, every stop, pumped: finite, below full scale (peak {pk:.2f})")
        lv = rms(seg(y, 1, 6.9))
        check(0.06 < lv < 0.45, f"full: a healthy level (rms {lv:.3f})")
        tail = rms(seg(y, 9.0, 10.0))
        check(tail < 0.002, f"full: everything off = silence after the room's tail (rms {tail:.4f})")
        d2 = np.abs(np.diff(y[:int(6.9 * SR), 0], 2))
        check(float(np.max(d2)) < 0.25, f"full: no clicks as notes change (largest second difference {float(np.max(d2)):.3f})")
    y = scsynth_render("noises")
    if y is not None:
        def hp_peak(a, b):
            s = seg(y, a, b).mean(axis=1)
            sp = np.fft.rfft(s)
            sp[np.fft.rfftfreq(len(s), 1 / SR) < 1500] = 0
            return float(np.max(np.abs(np.fft.irfft(sp, len(s)))))
        q = hp_peak(0.5, 0.95)
        k = hp_peak(0.99, 1.06)
        km = hp_peak(1.99, 2.06)
        kp = hp_peak(2.99, 3.06)
        qp = hp_peak(2.5, 2.95)
        check(k > 10 * max(q, 1e-5), f"noises: a drone's stop knob knocks (peak above 1.5 kHz {k:.4f} vs {q:.5f} before)")
        check(km > 10 * max(q, 1e-5), f"noises: the melody's first key knocks ({km:.4f})")
        check(kp > 3 * max(qp, 1e-5), f"noises: a key change knocks ({kp:.4f} vs {qp:.4f} of the reed before)")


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
OSCdef(\nebtest_state, { ("NEBTEST state " ++ [~hmState[\set], ~hmState[\reg], ~hmState[\key], ~hmPlan.(Main.elapsedTime)[\drones],
	~hmPlan.(Main.elapsedTime)[\mel]]).postln }, '/nebtest/state', recvPort: 3000);
"%s".load;
)
"""


def sc_live():
    print("[live]")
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
    while time.time() < end and not any("25_sc_harmonium running" in ln for ln in lines):
        time.sleep(0.1)
    check(any("25_sc_harmonium running" in ln for ln in lines), "live: boots on the PC")
    sock = scsender.ScSend()

    def bundle(pairs):
        """one pass: the messages in one bundle, as the firmware sends them"""
        sock.send(["%s %s" % (n, v) for n, v in pairs])

    def ctl(name):
        sock.sock.sendto(scsender.osc_message("/nebtest/" + name, 0), ("127.0.0.1", 3000))
        time.sleep(0.2)
    try:
        base = dict(start=0, size=0.06, density=0.05, overlap=0.35, window=0.7, blend=0.5, speed=0.5, pitch=0.6,
                    record=0, file=0, source=0, freeze=0, reset=0, resetgate=0)
        for _ in range(10):
            bundle(base.items())
            time.sleep(0.005)
        time.sleep(1.2)
        steps = [dict(record=1), dict(file=1), dict(size=0.56), dict(density=0.99), dict(speed=0.3),
                 dict(source=1, sourcegate=0), dict(freezegate=1), dict(pitch=0.7), dict(start=0.5)]
        for st_ in steps:
            base.update(st_)
            for _ in range(20):
                bundle(base.items())
                time.sleep(0.0053)
            time.sleep(0.25)
        for i in range(4):                              # Reset gates
            base.update(reset=1, resetgate=1)
            bundle(base.items())
            time.sleep(0.15)
            base.update(reset=0, resetgate=0)
            for _ in range(10):
                bundle(base.items())
                time.sleep(0.03)
        for v in (0.1, 0.15, 2.5 / 12):                 # the key D: alt Size, picked up once it moves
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
    log = [ln[len("sc_harmonium "):] for ln in lines if ln.startswith("sc_harmonium ")]
    want = ["drones 1---", "drones 12--", "drone set 5 minor", "stops 6 full", "wind pumped", "pumping by hand",
            "drones 123-", "drones 1234", "wind gate strokes", "key D"]
    pos, ok = 0, True
    for w_ in want:
        while pos < len(log) and log[pos] != w_:
            pos += 1
        if pos >= len(log):
            ok = False
            break
    check(ok, "live: the log follows the controls in order:\n       %s" % log)
    state = next((ln for ln in lines if ln.startswith("NEBTEST state")), "")
    check("[ 4, 5, 2, [ 38, 53, 57, 62 ], 80 ]" in state.replace("  ", " "),
          f"live: the state (minor, full, key D, drones D2 F3 A3 D4, the melody G#5) {state}")
    cpu = next((ln for ln in lines if ln.startswith("NEBTEST cpu")), "")
    print("  info " + (cpu or "no CPU reading") + " (scsynth on the PC, %; five keys, every stop, pumping)")
    return lines


if __name__ == "__main__":
    want = sys.argv[1:] or ["logic", "nrt", "live"]
    for w_ in want:
        globals()["sc_" + w_]()
    print(f"\n{len(FAILS)} failure(s)" + ("".join("\n  " + f for f in FAILS) if FAILS else ""))
    sys.exit(1 if FAILS else 0)
