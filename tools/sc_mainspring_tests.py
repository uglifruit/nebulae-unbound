#!/usr/bin/env python3
"""Tests of sc/21_sc_mainspring.scd in SuperCollider 3.10.4 + sc3-plugins (the module's versions) on the PC.

  python tools/sc_mainspring_tests.py [syntax logic nrt buttons]

  syntax   sclang compiles the file
  logic    in sclang (no server): the MIDI parser (type 0 / 1, tempo changes, running status, note-off as velocity 0,
           percussion and program changes ignored, sysex and unknown chunks skipped, SMPTE time, duplicates merged,
           junk and truncated files), the demo files; Start -> speed, Size -> rake, chords ranked, rake offsets
           (isolated notes untouched, pins repeatable), sympathetic partners, materials (anchors, continuity,
           inharmonicity), tine tuning offsets, pan; the mechanism: Motor at 1x and 4x with no event skipped or out
           of order, the governed spring running down after its capacity (one last click), Ungoverned slowing as it
           unwinds, Crank forwards / backwards / a huge turn (every event, in order, reversed going back), Freeze,
           winding (ratchet clicks, the clutch slipping past full, letting down), play once / loop, inertia,
           instability (exact at 0, wandering and hesitating at 1); the MIDI folder scan
  nrt      the tine, mechanism and output synths: tuning (and transposition, imperfection), the ring time from
           Overlap, a second strike adds to a ringing tine (linear: never restarted), the six materials' modes,
           inharmonicity, softer strikes darker, the sympathetic swell, the mechanism's noises at Blend, 40 tines at
           once bounded, the top of the keyboard
  buttons  live, driven by the firmware's OSC sender, with a midi folder of two files: playing at load (Governed,
           wound), winding, the four transports on Record, the crank (still when not turned, backwards), Freeze,
           Reset, loop / once on Source, File tap / hold, the CPU
Renders and logs go to firmware/dist/sc_mainspring/.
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
import mainspring_midi as M  # noqa: E402

PATCH = os.path.join(ROOT, "sc", "21_sc_mainspring.scd").replace("\\", "/")
OUT = os.path.join(ROOT, "firmware", "dist", "sc_mainspring").replace("\\", "/")
SR = 48000
FAILS = []


def check(ok, msg):
    print(("  ok   " if ok else "  FAIL ") + msg)
    if not ok:
        FAILS.append(msg)


# ---- test MIDI files ---------------------------------------------------------------------------------------------------
def test_files(d):
    os.makedirs(d, exist_ok=True)
    files = {}
    # type 0, 96 ppq, 120 bpm: notes at 0 (C4), 0.5 (E4), 1.0 (G4 + C5); running status, note-offs as velocity 0,
    # a drum note on channel 10, a program change, a sysex, a text meta, an unknown chunk before the track
    ev = [M.tempo(0, 120), M.text(0, "hello"), (0, bytes([0xC0, 5])), (10, b"\xf0\x03\x7e\x01\xf7")]
    ev += M.note(0, 60, 100, 48) + M.note(96, 64, 90, 48) + M.note(192, 67, 80, 96) + M.note(192, 72, 81, 96)
    ev += M.note(96, 36, 127, 10, ch=9)
    files["type0"] = M.smf(0, 96, [M.track(ev, running=True, end=384)], extra_chunks=b"XFIH" + (3).to_bytes(4, "big") + b"abc")
    # type 1: a tempo track (120 bpm, then 60 bpm from tick 192) + two note tracks; real note-offs in one; the same
    # note at the same tick in both (merged, the louder kept)
    t0 = M.track([M.tempo(0, 120), M.tempo(192, 60)], end=400)
    t1 = M.track(M.note(0, 72, 100, 90, off_as_zero=False) + M.note(192, 74, 100, 90, off_as_zero=False)
                 + M.note(288, 76, 60, 90, off_as_zero=False))
    t2 = M.track(M.note(96, 48, 70, 90, ch=1) + M.note(288, 76, 110, 90, ch=1), running=True)
    files["type1"] = M.smf(1, 96, [t0, t1, t2])
    # SMPTE: 25 fps x 40 ticks a frame = 1000 ticks a second
    files["smpte"] = M.smf(0, ((256 - 25) << 8) | 40, [M.track(M.note(500, 60, 100, 100) + M.note(1500, 62, 100, 100))])
    files["drums"] = M.smf(0, 96, [M.track(M.note(0, 36, 100, 10, ch=9) + M.note(96, 38, 100, 10, ch=9))])
    files["junk"] = b"hello, not a MIDI file at all"
    files["trunc"] = files["type1"][:40]
    files["waltz"] = M.waltz()
    files["chorale"] = M.chorale()
    for k, v in files.items():
        with open(os.path.join(d, k + ".mid"), "wb") as f:
            f.write(v)
    return files


LOGIC = r"""
~nrtTest = true;
thisProcess.interpreter.executeFile("%(patch)s");
~say = { |ok, msg| ((if(ok, { "MSPTEST ok   " }, { "MSPTEST FAIL " })) ++ msg).postln };
~near = { |a, b, tol = 1e-6| (a.size == b.size) and: { a.every { |x, k| (x - b[k]).abs <= tol } } };
~rd = { |nm| ~mspReadMidi.("%(dir)s/" ++ nm ++ ".mid") };
// ---- the parser
~p = ~rd.("type0");
~say.(~p.notNil and: { ~near.(~p[\times], [0, 0.5, 1.0, 1.0]) } and: { ~p[\notes] == [60, 64, 67, 72] }
	and: { ~p[\vels] == [100, 90, 80, 81] },
	"type 0: running status, velocity-0 note-offs, drums / program change / sysex / text / unknown chunk skipped "
	++ [~p !? { ~p[\times] }, ~p !? { ~p[\notes] }]);
~say.(~p.notNil and: { (~p[\length] - 2.0).abs < 1e-6 }, "type 0: length = the end of the track (2 s) " ++ (~p !? { ~p[\length] }));
~p = ~rd.("type1");
~say.(~p.notNil and: { ~near.(~p[\times], [0, 0.5, 1.0, 2.0]) } and: { ~p[\notes] == [72, 48, 74, 76] }
	and: { ~p[\vels] == [100, 70, 100, 110] } and: { ~p[\format] == 1 } and: { ~p[\tracks] == 3 },
	"type 1: three tracks merged, 120 -> 60 bpm at tick 192, real note-offs, the same note twice = one strike (louder) "
	++ [~p !? { ~p[\times] }, ~p !? { ~p[\notes] }, ~p !? { ~p[\vels] }]);
~p = ~rd.("smpte");
~say.(~p.notNil and: { ~near.(~p[\times], [0.5, 1.5]) }, "SMPTE time (25 fps x 40) " ++ (~p !? { ~p[\times] }));
~say.(~rd.("drums").isNil, "only percussion: no notes, refused");
~say.(~rd.("junk").isNil, "not a MIDI file: refused");
~say.(try { ~rd.("trunc"); true } { false }, "a truncated file doesn't throw");
~say.(~mspReadMidi.("%(dir)s/nothing.mid").isNil, "no such file: nil");
~p = ~rd.("waltz");
~say.(~p.notNil and: { ~p[\notes].size > 150 } and: { ~p[\times].last > 20 } and: { ~p[\times].last < 25 },
	"the demo waltz: " ++ (~p !? { [~p[\notes].size, ~p[\times].last.round(0.01), ~p[\length].round(0.01)] }));
// tempo: 14 bars at 132 bpm (19.09 s), bar 15 at 112 (1.607 s), bar 16 at 88: the last bar's downbeat at 20.70 s
~say.(~p.notNil and: { (~p[\times][~p[\times].size - 7] - 20.698).abs < 0.01 }, "the waltz's ritardando: the last bar at 20.70 s "
	++ (~p !? { ~p[\times][~p[\times].size - 7].round(0.001) }));
~p = ~rd.("chorale");
~say.(~p.notNil and: { ~p[\notes].size == 54 } and: { ~p[\format] == 0 }, "the demo chorale: 54 notes " ++ (~p !? { ~p[\notes].size }));
// ---- Start, Size, rake
~rr = [0, 0.25, 0.47, 0.5, 0.53, 0.75, 1].collect(~mspRate);
~say.((~rr[0] - 0.1).abs < 1e-6 and: { ~near.(~rr[2..4], [1, 1, 1], 1e-9) } and: { (~rr[6] - 4).abs < 1e-6 }
	and: { ~rr == ~rr.copy.sort }, "Start: 0.1x .. 1x at noon (dead zone) .. 4x, rising " ++ ~rr.round(0.001));
~ra = [0, 0.3, 0.46, 0.5, 0.54, 0.7, 1].collect(~mspRakeAmt);
~say.(~ra[0] == -1 and: { ~near.(~ra[2..4], [0, 0, 0], 1e-9) } and: { ~ra[6] == 1 } and: { ~ra[1] < 0 } and: { ~ra[5] > 0 },
	"Size: high->low anticlockwise, dead zone at noon, low->high clockwise " ++ ~ra.round(0.01));
~ro = (0 .. 3).collect { |k| ~mspRakeOffset.(k, 4, 1, 0, 100 + k) };
~say.(~near.(~ro, [0, 1/12, 2/12, 0.25], 1e-9), "rake fully clockwise: lowest first, 250 ms across " ++ ~ro.round(0.001));
~ro = (0 .. 3).collect { |k| ~mspRakeOffset.(k, 4, -1, 0, 100 + k) };
~say.(~near.(~ro, [0.25, 2/12, 1/12, 0], 1e-9), "rake fully anticlockwise: highest first " ++ ~ro.round(0.001));
~say.([~mspRakeOffset.(0, 1, 1, 0, 5), ~mspRakeOffset.(0, 1, 1, 1, 5), ~mspRakeOffset.(0, 1, -1, 1, 5)] == [0, 0, 0],
	"an isolated note is never raked (nor made irregular)");
~ri = (0 .. 3).collect { |k| ~mspRakeOffset.(k, 4, 0.5, 1, 200 + k) };
~say.((~ri == (0 .. 3).collect { |k| ~mspRakeOffset.(k, 4, 0.5, 1, 200 + k) }) and: { ~ri != (0 .. 3).collect { |k| ~mspRakeOffset.(k, 4, 0.5, 0, 200 + k) } }
	and: { ~ri.every { |x| x >= 0 } }, "irregularity: each pin its own error, the same every pass " ++ ~ri.round(0.001));
~sg = ~mspSong.(~mspParseList.([0, 0, 0.01, 0.5, 0.52], [67, 60, 64, 72, 71], [1, 1, 1, 1, 1], 1), "x");
~say.(~sg[\notes] == [60, 67, 64, 72, 71] and: { ~sg[\rank] == [0, 2, 1, 1, 0] } and: { ~sg[\gsize] == [3, 3, 3, 2, 2] },
	"chords (within 30 ms) ranked by pitch " ++ [~sg[\notes], ~sg[\rank], ~sg[\gsize]]);
~say.(~sg[\tines] == [60, 64, 67, 71, 72] and: { ~sg[\sym][60].collect(_[0]) == [67, 72] } and: { ~sg[\sym][72] == [[60, 1.0], [67, 0.3], [71, 0.12]] },
	"tines and sympathetic partners (octave 1.0, fourth 0.3, semitone 0.12 ...) " ++ ~sg[\sym][72]);
// ---- materials, tuning, pan
~m4 = ~mspMaterial.(0.4, 0);
~say.(~near.(~m4[0], [1, 4.95, 13.6, 26.7, 44.0, 65.8], 1e-9) and: { (~m4[1].squared.sum - 1).abs < 1e-9 },
	"Window 0.4 = the music-box steel exactly, amplitudes normalised");
~jump = (0 .. 999).collect { |k| var a = ~mspMaterial.(k / 1000, 0), b = ~mspMaterial.((k + 1) / 1000, 0);
	[(a[0] / b[0]).log.abs.maxItem, (a[1] - b[1]).abs.maxItem, (a[3] / b[3]).log.abs, (a[4] / b[4]).log.abs].maxItem }.maxItem;
~say.(~jump < 0.02, "Window sweeps smoothly: the largest change in a 1/1000 step " ++ ~jump.round(0.0001));
~mi = ~mspMaterial.(0.4, 1);
~say.(~mi[0][0] == 1 and: { (~mi[0][1] / 4.95) > 1.3 } and: { ~mi[0].every { |r, k| (k == 0) or: { (r / ~m4[0][k] - 1).abs > 0.1 } } },
	"inharmonicity: the overtones pulled away (the fundamental stays) " ++ ~mi[0].round(0.01));
~say.((~mspMaterial.(0.8, 0)[5] - (2 ** 0.2)).abs < 1e-9, "the bell's hum (half the pitch) rings longest: x" ++ ~mspMaterial.(0.8, 0)[5].round(0.001));
~cc = (36 .. 96).collect(~mspCents);
~say.((~cc == (36 .. 96).collect(~mspCents)) and: { ~cc.every { |c| c.abs <= 35 } } and: { ~cc.asSet.size == ~cc.size } and: { ~cc.abs.maxItem > 25 },
	"tine errors: repeatable, each its own, within 35 cents " ++ ~cc.keep(4).round(0.1));
~say.([~mspPan.(60, 60, 84), ~mspPan.(72, 60, 84), ~mspPan.(84, 60, 84), ~mspPan.(60, 60, 60)] == [-0.55, 0, 0.55, 0],
	"pan: low tines left, high right, a narrow box");
// ---- the mechanism
~ev = List.new; ~mech = List.new;
~mspFire = { |i, t| ~ev.add([i, t]) };
~mspMech = { |what, v| ~mech.add(what) };
~song100 = ~mspSong.(~mspParseList.((0 .. 99) * 0.1, (0 .. 99).collect { |k| 60 + (k % 12) }, 80 ! 100, 10), "grid");
~run = { |secs| (secs / 0.005).round.asInteger.do { ~mspTick.(0.005) } };
~fresh = { |mode, energy = 1, loop = true|
	thisThread.randSeed = 7;
	~mspInit.(~song100); ~mMode = mode; ~mEnergy = energy; ~mLoop = loop; ~ev.clear; ~mech.clear;
	~ctl[\start] = 0.5; ~ctl[\density] = 0; ~ctl[\start_alt] = 0; ~ctl[\density_alt] = 0; ~ctl[\blend_alt] = 0 };
~inOrder = { |idx| idx.size < 2 or: { (idx.drop(1) - idx.drop(-1)).every { |d| (d == 1) or: { d == -99 } } } };
~fresh.(\motor);
~run.(2.0);
~say.(~ev.size >= 19 and: { ~ev.size <= 20 } and: { ~ev.first[0] == 0 } and: { ~inOrder.(~ev.collect(_[0])) }
	and: { ~ev.every { |e| (e[1] >= 0) and: { e[1] <= 0.005 } } }, "Motor 1x: 2 s = the first 20 events, in order, each placed inside its tick ("
	++ ~ev.size ++ ")");
~say.((~mEnergy - 1).abs < 1e-9, "Motor doesn't use the spring");
~fresh.(\motor); ~ctl[\start] = 1;
~run.(1.0);
~say.(~ev.size >= 38 and: { ~ev.size <= 40 } and: { ~inOrder.(~ev.collect(_[0])) }, "Motor 4x: 1 s = 39-40 events, none skipped (" ++ ~ev.size ++ ")");
~fresh.(\governed);
~run.(30); ~e30 = ~mEnergy;
~run.(35);
~fi = ~mech.indexOf(\final);
~say.((~e30 - 0.5).abs < 0.03 and: { ~mEnergy == 0 } and: { ~mech.occurrencesOf(\final) == 1 } and: { ~mVel.abs < 0.01 },
	"Governed: a full spring (capacity 60 s) is half gone after 30 s at 1x, then runs down with one last click ("
	++ [~e30.round(0.001), ~mEnergy] ++ ")");
~say.((~ev.size >= 590) and: { ~ev.size <= 605 } and: { ~inOrder.(~ev.collect(_[0])) }, "... having played ~60 s of the file, looping ("
	++ ~ev.size ++ " events)");
~p0 = ~mPos; ~run.(2); ~say.(~mPos == ~p0, "run down: the cylinder stays still");
~fresh.(\ungoverned);
~run.(2); ~v1 = ~mVel;
~mEnergy = 0.2; ~run.(2); ~v2 = ~mVel;
~mEnergy = 0.005; ~run.(3); ~v3 = ~mVel;
~say.(~v1 > 1.8 and: { ~v2 < 0.8 } and: { ~v2 > 0.3 } and: { ~v3 == 0 }, "Ungoverned: fast when fully wound, slower as it unwinds, stuck when nearly empty "
	++ [~v1, ~v2, ~v3].round(0.01));
~fresh.(\crank);
~run.(0.5);
~say.(~ev.isEmpty and: { ~mVel == 0 }, "Crank: still until it's turned");
~mSteps = 100; ~run.(0.5);
~say.((~mPos - 1.23).abs < 0.03 and: { ~ev.size == 13 } and: { ~inOrder.(~ev.collect(_[0])) }, "Crank: 100 steps = 1.25 s of the file, 13 events in order (pos "
	++ ~mPos.round(0.001) ++ ")");
~ev.clear; ~mSteps = -100; ~run.(0.5);
~say.(~ev.collect(_[0]).asArray == (12, 11 .. 0) and: { ~mPos.abs < 0.03 }, "Crank backwards: the same events in reverse order " ++ ~ev.collect(_[0]));
~ev.clear; ~mSteps = 8000; ~run.(3);
~ix = ~ev.collect(_[0]);
~say.(~ix.size == 1000 and: { ~inOrder.(~ix) }, "Crank: one huge turn (100 s of a 10 s loop) fires all 1000 events, in order (" ++ ~ix.size ++ ")");
~fresh.(\motor); ~run.(1); ~mFrozen = true; ~run.(0.15);
~say.(~mVel.abs < 0.05, "Freeze: stopped within 0.15 s (" ++ ~mVel.round(0.001) ++ ")");
~fresh.(\governed, 0.6); ~mFrozen = true; ~run.(5);
~say.(~mEnergy == 0.6, "Freeze keeps the spring's energy");
~fresh.(\governed, 0.5); ~mFrozen = true; ~mSteps = 30; ~run.(0.01);
~say.((~mEnergy - 0.6).abs < 1e-9 and: { ~mech.occurrencesOf(\ratchet) == 15 }, "winding: 30 steps = a tenth of the spring, 15 ratchet clicks");
~mEnergy = 0.99; ~mSteps = 30; ~run.(0.01); ~mSteps = 30; ~run.(0.2);
~say.(~mEnergy == 1 and: { ~mech.occurrencesOf(\slip) == 1 }, "past full: the clutch slips");
~mSteps = -150; ~run.(0.01);
~say.((~mEnergy - 0.5).abs < 1e-9, "anticlockwise lets it down (" ++ ~mEnergy.round(0.001) ++ ")");
~fresh.(\motor, 1, false); ~run.(12);
~say.(~mAtEnd and: { ~mPos == 10 } and: { ~ev.size == 100 } and: { ~mech.occurrencesOf(\end) == 1 }, "play once: stops at the end, each event once");
~mspReset.(); ~ev.clear; ~run.(1);
~say.(~ev.first[0] == 0 and: { ~ev.size == 10 }, "Reset: from the start again");
~fresh.(\motor); ~run.(25);
~say.(~ev.select { |e| e[0] == 0 }.size == 3, "loop: the first event again on every pass");
~fresh.(\motor); ~ctl[\start_alt] = 1; ~run.(1); ~vh = ~mVel;
~fresh.(\motor); ~run.(0.2); ~vl = ~mVel;
~say.(~vh < 0.3 and: { ~vl > 0.99 }, "inertia: heavy is still slow after 1 s, light is at speed in 0.2 s " ++ [~vh, ~vl].round(0.001));
~fresh.(\motor); ~vv = List.new; 4000.do { ~mspTick.(0.005); ~vv.add(~mVel) };
~say.(~vv.drop(200).every { |v| (v - 1).abs < 1e-6 }, "instability 0: exactly the file's tempo");
~fresh.(\motor); ~ctl[\density] = 1; ~vv = List.new; 6000.do { ~mspTick.(0.005); ~vv.add(~mVel) };
~sd = (~vv.collect { |v| (v - 1).squared }.mean).sqrt;
~say.(~sd > 0.05 and: { ~mech.occurrencesOf(\hes) >= 2 } and: { ~vv.minItem < 0.6 } and: { ~vv.minItem >= 0 },
	"instability 1: the speed wanders (rms " ++ ~sd.round(0.001) ++ ") and hesitates (" ++ ~mech.occurrencesOf(\hes) ++ " in 30 s)");
~ctl[\density] = 0;
// ---- files
~sc = ~mspScan.("%(scan)s").collect { |p| p.drop("%(scan)s".size + 1) };
~say.(~sc == ["a.mid", "B.MIDI", "sub/c.mid"], "the midi folder: .mid / .midi, subfolders, no hidden files, sorted " ++ ~sc);
~say.(~mspScan.("%(scan)s/none") == [], "no midi folder: no files");
~b = ~mspBuiltin.();
~say.(~b[\notes].size > 60 and: { ~b[\length] == 12 }, "the built-in study: " ++ ~b[\notes].size ++ " notes, 12 s");
"MSPTEST done".postln;
0.exit;
"""


def sc_syntax():
    print("[syntax]")
    check(sctest.check([PATCH]) == 0, "sclang compiles 21_sc_mainspring.scd")


def sc_logic():
    print("[logic]")
    d = OUT + "/midi_test"
    test_files(d)
    scan = OUT + "/scan"
    import shutil
    if os.path.isdir(scan):
        shutil.rmtree(scan)
    for rel in ("a.mid", "B.MIDI", "sub/c.mid", ".hidden.mid", "x.txt", ".hid/d.mid"):
        os.makedirs(os.path.dirname(os.path.join(scan, rel)), exist_ok=True)
        open(os.path.join(scan, rel), "w").write("x")
    path = OUT + "/logic.scd"
    open(path, "w").write(LOGIC.replace("%(patch)s", PATCH).replace("%(dir)s", d).replace("%(scan)s", scan))
    code, out = sctest.sclang(path, 300)
    open(OUT + "/logic.log", "w").write(out)
    for ln in out.splitlines():
        if ln.startswith("MSPTEST ok") or ln.startswith("MSPTEST FAIL"):
            check(ln.startswith("MSPTEST ok"), ln[13:])
    errs = [ln for ln in out.splitlines() if "ERROR" in ln]
    check("MSPTEST done" in out and not errs, f"logic script ran to the end ({errs[:2]})")
    if errs or "MSPTEST done" not in out:
        print(out[-3000:])


# ---- NRT: the synths on their own ------------------------------------------------------------------------------------
NRT = r"""
~nrtTest = true;
thisProcess.interpreter.executeFile("%(patch)s");
~rows = ~neb.defs.collect { |d| [0.0, ['/d_recv', d.asBytes]] };
~rows = ~rows.add([0.0, [\g_new, 100, 0, 0]]);
~rows = ~rows.add([0.0, [\s_new, \msp_mech, 900, 3, 100, \out, 18] ++ %(mech)s]);
~rows = ~rows.add([0.0, [\s_new, \msp_out, 1000, 3, 900, \tin, 16, \min, 18] ++ %(out)s]);
%(events)s
~rows = ~rows.add([%(dur)s, [\c_set, 0, 0]]);
~score = Score(~rows);
~opts = ServerOptions.new.numOutputBusChannels_(2).numInputBusChannels_(2).memSize_(65536);
~score.recordNRT(outputFilePath: "%(wav)s", inputFilePath: "%(inp)s", sampleRate: 48000, headerFormat: "WAV",
	sampleFormat: "float", options: ~opts, duration: %(dur)s, action: { "SCNRT done".postln; 0.exit });
SystemClock.sched(120, { "SCNRT timeout".postln; 1.exit; nil });
"""


def sets(d):
    parts = []
    for k, v in d.items():
        if isinstance(v, (list, tuple)):
            parts.append("\\%s, %s" % (k, "[" + ", ".join(repr(float(x)) for x in v) + "]"))
        else:
            parts.append("\\%s, %r" % (k, float(v)))
    return "[" + ", ".join(parts) + "]"


def material(w, inh=0.0):
    """Python mirror of ~mspMaterial (checked against sclang in logic)."""
    mats = [
        ([1, 3.99, 9.2, 15.6, 22.8, 31.0], [1, 0.4, 0.15, 0.06, 0.03, 0.015], 1.1, 0.35, 2500),
        ([1, 6.267, 17.55, 34.39, 56.84, 84.9], [1, 0.35, 0.12, 0.05, 0.02, 0.01], 0.7, 1.0, 5000),
        ([1, 4.95, 13.6, 26.7, 44.0, 65.8], [1, 0.5, 0.3, 0.15, 0.08, 0.05], 0.45, 1.2, 9000),
        ([1, 2.756, 5.404, 8.933, 13.34, 18.64], [1, 0.6, 0.4, 0.25, 0.15, 0.1], 0.3, 1.6, 14000),
        ([1, 0.5, 1.2, 1.5, 2.0, 2.66], [1, 0.55, 0.5, 0.3, 0.45, 0.25], 0.2, 2.0, 7000),
        ([1, 1.59, 2.14, 2.3, 2.65, 2.92], [1, 0.8, 0.7, 0.6, 0.5, 0.45], 0.15, 2.5, 4000)]
    x = min(max(w, 0), 1) * 5
    i = min(int(np.floor(x)), 4)
    f = x - i
    a, b = mats[i], mats[i + 1]
    ratios = [float(np.exp(np.log(r) * (1 - f) + np.log(b[0][k]) * f)) for k, r in enumerate(a[0])]
    amps = np.array([v * (1 - f) + b[1][k] * f for k, v in enumerate(a[1])])
    alpha = a[2] * (1 - f) + b[2] * f
    dscale = float(np.exp(np.log(a[3]) * (1 - f) + np.log(b[3]) * f))
    hard = float(np.exp(np.log(a[4]) * (1 - f) + np.log(b[4]) * f))

    def h(i_, k_):
        x_ = np.sin(i_ * 12.9898 + k_ * 78.233) * 43758.5453
        return (x_ - np.floor(x_)) * 2 - 1
    ratios = [r if k == 0 else (r ** (1 + 0.22 * inh)) * (1 + inh * 0.07 * h(k, 11)) for k, r in enumerate(ratios)]
    amps = amps / np.sqrt((amps ** 2).sum())
    return dict(ratios=ratios, amps=list(amps), alpha=alpha, dscale=dscale, hard=hard)


TINES = {}      # node -> (note, material, transpose): what strike() needs for the weights


def decay_t(ov):
    return 0.06 * (8 / 0.06) ** min(max(ov, 0), 1)


def dks(m, decay):
    """Python mirror of ~mspDks (decay = Overlap's ring, s)."""
    return [min(max(decay * m["dscale"] * (1 / r) ** m["alpha"], 0.005), 60) for r in m["ratios"]]


def weights(note, amp, m, transpose=0.0):
    """Python mirror of ~mspWeights."""
    f1 = 440 * 2 ** ((note + transpose - 69) / 12)
    bright = m["hard"] * (0.15 + 0.85 * min(max(amp, 0), 1) ** 2)
    return [(amp * a) / (1 + (f1 * r / bright) ** 2) if f1 * r < 21600 else 0.0 for r, a in zip(m["ratios"], m["amps"])]


def tine(t, node, note, amp=1.0, w=0.4, inh=0.0, decay=1.0, **kw):
    """A tine created at t and struck a block later (+ more strikes with strike())."""
    m = material(w, inh)
    d = dict(out=16, note=note, level=0.3, ratios=m["ratios"], dks=dks(m, decay))
    d.update(kw)
    TINES[node] = (note, m, kw.get("transpose", 0.0))
    # arrays as Synth sends them live: asOSCArgArray (a plain Score row drops the whole render)
    return ("~rows = ~rows.add([%r, ([\\s_new, \\msp_tine, %d, 0, 100] ++ %s).asOSCArgArray]);" % (float(t), node, sets(d))
            + (strike(t + 0.0015, node, amp) if amp else ""))    # a block later (live: tines exist long before)


def strike(t, node, amp=1.0, key="str"):
    if key == "str":
        note, m, tr = TINES[node]
        vals = ", ".join(repr(float(v)) for v in weights(note, amp, m, tr))
        return "~rows = ~rows.add([%r, [\\n_setn, %d, \\str, 6, %s]]);" % (float(t), node, vals)
    return "~rows = ~rows.add([%r, [\\n_set, %d, \\%s, %r]]);" % (float(t), node, key, float(amp))


def nset(t, node, **kw):
    return "~rows = ~rows.add([%r, [\\n_set, %d] ++ %s]);" % (float(t), node, sets(kw))


def render(name, events, dur, out=None, mech=None):
    os.makedirs(OUT, exist_ok=True)
    inp = OUT + "/in_silent.wav"
    if not os.path.exists(inp):
        sil = np.zeros(2 * SR, dtype=np.float32)
        N.write_wav(inp, [sil, sil])
    wav = f"{OUT}/{name}.wav"
    if os.path.exists(wav):
        os.remove(wav)
    scd = (NRT.replace("%(patch)s", PATCH).replace("%(out)s", sets(out or dict(blend=0)))
           .replace("%(mech)s", sets(mech or dict(rate=0))).replace("%(events)s", "\n".join(events))
           .replace("%(dur)s", repr(float(dur))).replace("%(wav)s", wav).replace("%(inp)s", inp))
    path = f"{OUT}/{name}.scd"
    open(path, "w").write(scd)
    code, log = sctest.sclang(path, 150)
    if not os.path.exists(wav) and "TIMEOUT" in log:          # sclang on Windows now and then hangs starting up
        code, log = sctest.sclang(path, 150)
    open(f"{OUT}/{name}.log", "w").write(log)
    if not os.path.exists(wav):
        print(log[-1500:])
        raise SystemExit("no render for " + name)
    errs = [ln for ln in log.splitlines() if "ERROR" in ln or "FAILURE" in ln]
    if errs:
        check(False, f"{name}: errors {errs[:2]}")
    return N.read_wav(wav)[0]


def seg(x, t0, t1):
    return x[int(t0 * SR):int(t1 * SR)]


def rms(x, t0, t1):
    s = seg(x, t0, t1)
    return float(np.sqrt(np.mean(s ** 2))) if len(s) else 0.0


def spectrum(x, t0, t1):
    s = seg(x, t0, t1)
    s = s * np.hanning(len(s))
    n = 1 << int(np.ceil(np.log2(len(s) * 4)))
    return np.abs(np.fft.rfft(s, n)), n


def peak_near(x, t0, t1, f, tol=0.03):
    """(frequency, magnitude dB re the spectrum's max) of the strongest peak within f*(1 +- tol)."""
    sp, n = spectrum(x, t0, t1)
    lo, hi = int(f * (1 - tol) * n / SR), int(f * (1 + tol) * n / SR) + 1
    k = lo + int(np.argmax(sp[lo:hi]))
    a, b, c = sp[k - 1], sp[k], sp[k + 1]
    fk = (k + 0.5 * (a - c) / (a - 2 * b + c)) * SR / n
    return fk, 20 * np.log10(b / sp.max() + 1e-20)


def band_env(x, f, t0, t1, win=0.05):
    """The amplitude of frequency f in successive windows (dB), by projection."""
    out = []
    t = t0
    while t + win <= t1:
        s = seg(x, t, t + win)
        tt = np.arange(len(s)) / SR
        c = np.abs(np.sum(s * np.exp(-2j * np.pi * f * tt))) * 2 / len(s)
        out.append(20 * np.log10(c + 1e-20))
        t += win
    return np.array(out)


def t60(x, f, t0, t1):
    e = band_env(x, f, t0, t1)
    tt = t0 + 0.025 + 0.05 * np.arange(len(e))
    slope = np.polyfit(tt, e, 1)[0]
    return -60 / slope


def centroid(x, t0, t1):
    s = seg(x, t0, t1)
    sp = np.abs(np.fft.rfft(s * np.hanning(len(s)))) ** 2
    f = np.fft.rfftfreq(len(s), 1 / SR)
    return float((sp * f).sum() / (sp.sum() + 1e-20))


def cents(f, ref):
    return 1200 * np.log2(f / ref)


def sc_nrt():
    print("[nrt]")
    # tuning: A4 on the music-box steel; transposed an octave; a tine's own error
    x = render("tune", [tine(0.1, 2000, 69)], 1.2)[:, 0]
    f, _ = peak_near(x, 0.3, 1.1, 440)
    check(abs(cents(f, 440)) < 1, f"A4 tine at {f:.2f} Hz ({cents(f, 440):+.2f} c)")
    x = render("tune12", [tine(0.1, 2000, 69, transpose=12)], 1.2)[:, 0]
    f, _ = peak_near(x, 0.3, 1.1, 880)
    check(abs(cents(f, 880)) < 1, f"transpose +12: {f:.2f} Hz ({cents(f, 880):+.2f} c)")
    x = render("tune_imperf", [tine(0.1, 2000, 69, cents0=30, imperf=1)], 1.2)[:, 0]
    f, _ = peak_near(x, 0.3, 1.1, 440 * 2 ** (30 / 1200))
    check(abs(cents(f, 440) - 30) < 7, f"imperfection: a tine's +30 c error (+ its slow drift) = {cents(f, 440):+.1f} c")
    # ring time: C5 on steel, decay 1 and 4 -> the fundamental's T60 = decay x 1.2 (the steel's scale)
    for dec in (1.0, 4.0):
        x = render(f"ring{int(dec)}", [tine(0.1, 2000, 72, decay=dec)], 0.4 + 1.5 * dec)[:, 0]
        tt = t60(x, 523.25, 0.3, 0.3 + 1.2 * dec)
        check(abs(tt / (1.2 * dec) - 1) < 0.08, f"Overlap: decay {dec:g} -> the fundamental rings {tt:.2f} s (T60, want "
                                                f"{1.2 * dec:.2f})")
    # a second strike adds to the ringing tine: A + C == B (linear, never restarted)
    f750 = 69 + 12 * np.log2(750 / 440)
    a = render("lin_a", [tine(0.1, 2000, f750)], 0.6)[:, 0]
    c = render("lin_c", [tine(0.1, 2000, f750, amp=0), strike(0.2, 2000, 0.7)], 0.6)[:, 0]
    b = render("lin_b", [tine(0.1, 2000, f750), strike(0.2, 2000, 0.7)], 0.6)[:, 0]
    err = float(np.abs(b - (a + c)).max())
    check(err < 1e-3 * float(np.abs(b).max()), f"a second strike adds energy to the ringing tine (B = A + C to "
                                                  f"{err:.2e}, peak {np.abs(b).max():.3f})")
    ratio = rms(b, 0.21, 0.25) / rms(a, 0.21, 0.25)
    check(ratio > 1.5, f"... struck in phase it rings louder, not restarted ({ratio:.2f}x)")
    # the materials: their second mode where the material puts it; wood darkest, glass brightest
    cen = {}
    for name, w in [("wood", 0.0), ("kalimba", 0.2), ("musicbox", 0.4), ("glass", 0.6), ("bell", 0.8), ("metal", 1.0)]:
        m = material(w)
        x = render("mat_" + name, [tine(0.1, 2000, 60, w=w)], 1.0)[:, 0]
        cen[name] = centroid(x, 0.1, 0.4)
        f0 = 261.63
        r2 = 0.5 if name == "bell" else m["ratios"][1]                     # the bell: its hum, an octave down
        t1 = 0.16 if name == "wood" else 0.5                                 # wood's overtones are brief
        fk, db = peak_near(x, 0.102, t1, f0 * r2, 0.02)
        check(abs(fk / (f0 * r2) - 1) < 0.01 and db > -50, f"{name}: a mode at {r2:.3f}x ({fk:.1f} Hz, {db:.0f} dB)")
    check(cen["wood"] < cen["musicbox"] < cen["glass"], "brightness: wood < music box < glass (centroids "
          + ", ".join(f"{k} {v:.0f}" for k, v in cen.items()) + " Hz)")
    # inharmonicity moves the second mode
    m = material(0.4, 1.0)
    x = render("inharm", [tine(0.1, 2000, 60, w=0.4, inh=1.0)], 1.0)[:, 0]
    fk, db = peak_near(x, 0.12, 0.5, 261.63 * m["ratios"][1], 0.02)
    check(abs(fk / (261.63 * 4.95) - 1) > 0.1 and db > -50, f"inharmonicity: the second mode moved to {fk / 261.63:.2f}x (was 4.95x)")
    # softer strikes are darker
    hi = render("vel_hi", [tine(0.1, 2000, 60, amp=1.0)], 0.6)[:, 0]
    lo = render("vel_lo", [tine(0.1, 2000, 60, amp=0.25)], 0.6)[:, 0]
    cl, ch = centroid(lo, 0.1015, 0.2), centroid(hi, 0.1015, 0.2)
    check(cl < 0.8 * ch, f"a soft strike is darker (centroid {cl:.0f} vs {ch:.0f} Hz)")
    # the sympathetic swell (two pulses into the fundamental, as ~mspSymPulses x ~mspSymScale): well below a strike
    sym_scale, pulses = 0.28, [(0.008, 0.35), (0.017, 0.65)]
    sy = render("sym", [tine(0.1, 2000, 72, amp=0)] + [
        "~rows = ~rows.add([%r, [\\n_setn, 2000, \\str, 1, %r]]);" % (0.1015 + dt, sym_scale * share) for dt, share in pulses],
        1.0)[:, 0]
    st = render("strike", [tine(0.1, 2000, 72, amp=1.0)], 1.0)[:, 0]
    ps, pt = float(np.abs(sy).max()), float(np.abs(st).max())
    tpk = (int(np.argmax(np.abs(sy))) / SR) - 0.1
    check(0.08 < ps / pt < 0.6, f"sympathetic swell at full: {20 * np.log10(ps / pt):.1f} dB re a full strike")
    check(tpk > 0.01, f"... it swells: its peak {tpk * 1000:.0f} ms after the excitation")
    # the mechanism's noises: at Blend 1 heard, at 0 nothing
    ev = ["~rows = ~rows.add([0.3, [\\n_set, 900, \\t_ratchet, 1]]);",
          "~rows = ~rows.add([0.6, [\\n_set, 900, \\t_slip, 1]]);",
          "~rows = ~rows.add([1.0, [\\n_set, 900, \\t_final, 1]]);",
          "~rows = ~rows.add([1.4, [\\n_set, 900, \\t_hes, 1]]);"]
    on = render("mech_on", ev, 2.0, out=dict(blend=1.0), mech=dict(rate=1, tension=0.8, instab=0.7, fan=1))
    off = render("mech_off", ev, 2.0, out=dict(blend=0.0), mech=dict(rate=1, tension=0.8, instab=0.7, fan=1))
    r_on = rms(on[:, 0], 0.1, 1.9)
    check(0.003 < r_on < 0.2 and float(np.abs(on).max()) < 0.96, f"the mechanism at Blend 1: rms {20 * np.log10(r_on):.0f} dB, "
                                                                 f"peak {np.abs(on).max():.2f}")
    check(float(np.abs(off).max()) < 1e-6, "... and at Blend 0: silent")
    still = render("mech_still", [], 1.0, out=dict(blend=1.0), mech=dict(rate=0, tension=0.5, fan=1))
    moving = rms(on[:, 0], 0.1, 0.25)
    check(rms(still[:, 0], 0.3, 0.9) < 0.2 * moving, f"... and quiet when the cylinder is still "
          f"({20 * np.log10(rms(still[:, 0], 0.3, 0.9) + 1e-9):.0f} vs {20 * np.log10(moving):.0f} dB)")
    lr = rms(on[:, 0], 0.1, 1.9) / (rms(on[:, 1], 0.1, 1.9) + 1e-9)
    check(0.5 < lr < 2 and abs(lr - 1) > 0.02, f"... spread across the stereo field (L/R {lr:.2f})")
    # a single strike's level, and 40 tines at once (every material, loud) bounded
    one = render("level1", [tine(0.1, 2000, 72, amp=1.0, pan=0)], 0.6, out=dict(blend=0))
    p1 = float(np.abs(one).max())
    check(0.05 < p1 < 0.5, f"one full strike peaks at {p1:.3f}")
    evs = [tine(0.1, 2000 + k, 48 + k, amp=1.3, w=(k % 6) / 5, decay=8, pan=(k / 39) * 1.1 - 0.55) for k in range(40)]
    evs += [strike(0.11 + 0.003 * k, 2000 + k, 1.3) for k in range(40)]
    big = render("level40", evs, 2.0, out=dict(blend=1.0), mech=dict(rate=4, tension=1, instab=1, fan=1))
    pk = float(np.abs(big).max())
    check(not np.isnan(big).any() and pk <= 0.96 and rms(big[:, 0], 0.2, 1.5) > 0.05, f"40 tines struck twice, every material, "
                                                                                       f"long ring, noises up: bounded (peak {pk:.3f})")
    # the top of the keyboard: modes above 0.45 x the sample rate are dropped, not aliased
    top = render("top", [tine(0.1, 2000, 108, w=0.4)], 0.5)[:, 0]
    check(not np.isnan(top).any() and float(np.abs(top).max()) < 0.96, f"C8 tine: no NaN, peak {np.abs(top).max():.3f}")


# ---- live buttons --------------------------------------------------------------------------------------------------
WRAP = """(
Server.local.options.numInputBusChannels = 0;
Server.local.options.numOutputBusChannels = 2;
Server.local.options.maxLogins = 4;
Server.local.options.memSize = 16 * 8192;
s = Server.default;
s.volume.mute;                                      // silent on the PC's speakers (the owner, 2026-12-27)
("NEBTEST port " ++ thisProcess.openUDPPort(3000)).postln;
~mspDir = "%s";
~mspLog = true;
OSCdef(\\nebtest_mark, { |msg| ("NEBTEST mark " ++ msg[1]).postln }, '/nebtest/mark', recvPort: 3000);
OSCdef(\\nebtest_state, { ("NEBTEST state " ++ ~mMode ++ " " ++ ~mEnergy.round(0.001) ++ " " ++ ~mPos.round(0.01)
    ++ " " ++ ~mVel.round(0.01) ++ " " ++ ~mLoop).postln }, '/nebtest/state', recvPort: 3000);
OSCdef(\\nebtest_cpu, { ("NEBTEST cpu " ++ s.avgCPU.round(0.1) ++ " peak " ++ s.peakCPU.round(0.1) ++ " tines awake "
    ++ ~tPaused.values.count { |p| p == false } ++ " of " ++ ~tNode.size).postln }, '/nebtest/cpu', recvPort: 3000);
"%s".load;
)
"""


def sc_buttons():
    print("[buttons]")
    import shutil
    d = OUT + "/midi_live"
    if os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(d + "/more")
    open(d + "/01_waltz.mid", "wb").write(M.waltz())
    open(d + "/more/02_chorale.mid", "wb").write(M.chorale())
    open(d + "/00_broken.mid", "wb").write(b"not midi")
    fd, w = tempfile.mkstemp(suffix=".scd")
    with os.fdopen(fd, "w") as f:
        f.write(WRAP % (d, PATCH))
    env = dict(os.environ, PATH=sctest.SC_DIR + os.pathsep + os.environ.get("PATH", ""))
    p = subprocess.Popen([sctest.SCLANG, w], cwd=sctest.SC_DIR, env=env, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, errors="replace")
    lines = []
    th = threading.Thread(target=lambda: [lines.append(ln.rstrip()) for ln in p.stdout], daemon=True)
    th.start()
    end = time.time() + 180
    while time.time() < end and not any("21_sc_mainspring running" in ln for ln in lines):
        time.sleep(0.1)
    sock = scsender.ScSend()
    mark_n = [0]

    def send(name, v):
        sock.sock.sendto(scsender.osc_message("/neb/" + name, v), (sock.host, sock.sport))

    def ctl(name, v=0):
        sock.sock.sendto(scsender.osc_message("/nebtest/" + name, v), ("127.0.0.1", 3000))

    def mark():
        mark_n[0] += 1
        ctl("mark", mark_n[0])
        time.sleep(0.05)

    def tap(name, hold=0.15, after=0.4):
        send(name, 1)
        time.sleep(hold)
        send(name, 0)
        time.sleep(after)
    rec = [0]

    def press_record(after=0.4):                # Record is a latch on the module: each press toggles it
        rec[0] = 1 - rec[0]
        send("record", rec[0])
        time.sleep(after)

    def steps(total, chunk=4, gap=0.006):
        n = abs(total) // chunk
        for _ in range(n):
            send("speedsteps", chunk if total > 0 else -chunk)
            time.sleep(gap)
    try:
        for n, v in [("record", 0), ("source", 1), ("freeze", 0), ("filestate", 0), ("start", 0.5), ("size", 0.5),
                     ("density", 0), ("blend", 0.3), ("overlap", 0.5), ("window", 0.4), ("pitch", 0.6)]:
            send(n, v)
        steps(40)                               # in the first second: ignored
        time.sleep(1.3)
        mark()                                  # 1: playing (Governed, wound at load)
        time.sleep(2.0)
        ctl("state")
        mark()                                  # 2: wind a little (it's full: the clutch slips), let down
        steps(-120)
        time.sleep(0.2)
        ctl("state")
        time.sleep(0.1)
        steps(60)
        time.sleep(0.2)
        ctl("state")
        time.sleep(0.1)
        press_record()                           # 2 ungoverned
        press_record()                           # 3 crank
        time.sleep(0.6)
        mark()                                  # 3: crank, not turned: silent
        time.sleep(1.5)
        mark()                                  # 4: crank forwards
        steps(160)
        time.sleep(0.5)
        mark()                                  # 5: crank backwards
        steps(-160)
        time.sleep(0.5)
        mark()                                  # 6: motor
        press_record()                           # 4 motor
        time.sleep(1.5)
        mark()                                  # 7: paused
        send("freeze", 1)
        time.sleep(0.3)
        mark()                                  # 8: (still paused)
        time.sleep(1.2)
        mark()                                  # 9: unpaused
        send("freeze", 0)
        time.sleep(0.3)
        tap("reset")
        press_record()                           # 1 governed
        send("source", 0)                       # play once
        time.sleep(0.3)
        tap("filestate")                        # the next file: the chorale
        time.sleep(0.5)
        tap("filestate", 1.4)                   # held: the previous (the waltz; the broken file skipped)
        time.sleep(0.5)
        send("overlap_alt", 0.8)
        send("window", 0.8)
        send("overlap", 0.9)
        send("start", 0.75)
        time.sleep(4.0)
        ctl("cpu")
        time.sleep(0.3)
    finally:
        sock.close()
        p.kill()
        subprocess.run(["taskkill", "/F", "/IM", "scsynth.exe"], capture_output=True)
        th.join(2)
        os.remove(w)
        open(OUT + "/buttons.log", "w").write("\n".join(lines))
    errs = [ln for ln in lines if "ERROR" in ln]
    check(not errs, f"no sclang errors ({errs[:2]})")
    seg_strikes, cur = {}, 0
    for ln in lines:
        m = re.match(r"NEBTEST mark (\d+)", ln)
        if m:
            cur = int(m.group(1))
        elif ln.startswith("MSPLOG strike"):
            seg_strikes.setdefault(cur, []).append(int(ln.split()[2]))
    cnt = {k: len(v) for k, v in seg_strikes.items()}
    check(cnt.get(1, 0) > 10, f"plays at load: Governed, the spring wound ({cnt.get(1, 0)} strikes in 2 s)")
    states = [ln for ln in lines if ln.startswith("NEBTEST state")]
    en = [float(s.split()[3]) for s in states]
    check(len(en) == 3 and en[0] > 0.9 and abs(en[1] - (en[0] - 0.4)) < 0.03 and abs(en[2] - (en[1] + 0.2)) < 0.03,
          f"winding: 120 steps back = -0.4, 60 on = +0.2 ({en})")
    check(cnt.get(3, 0) == 0, f"Crank: silent while the encoder is still ({cnt.get(3, 0)} strikes)")
    fw, bw = seg_strikes.get(4, []), seg_strikes.get(5, [])
    check(len(fw) >= 10, f"Crank forwards: {len(fw)} strikes for 160 steps (2 s of the waltz)")
    check(len(bw) >= 0.8 * len(fw) and bw[:5] == list(reversed(fw))[:5],
          f"... backwards: the same notes in reverse ({bw[:5]} vs {list(reversed(fw))[:5]})")
    check(cnt.get(6, 0) > 10, f"Motor: plays ({cnt.get(6, 0)} strikes)")
    check(cnt.get(8, 0) == 0, f"Freeze: paused ({cnt.get(8, 0)} strikes after the first 0.3 s)")
    ev = [ln for ln in lines if ln.startswith("sc_mainspring ")]
    want = ["sc_mainspring file 2 01_waltz.mid", "sc_mainspring loop on", "sc_mainspring transport 2 ungoverned",
            "sc_mainspring transport 3 crank", "sc_mainspring transport 4 motor", "sc_mainspring pause on",
            "sc_mainspring pause off", "sc_mainspring reset", "sc_mainspring transport 1 governed",
            "sc_mainspring loop off (play once)", "sc_mainspring file 3 02_chorale.mid", "sc_mainspring file 2 01_waltz.mid"]
    got = [re.sub(r" \(\d+ notes.*", "", e) for e in ev if not e.startswith("sc_mainspring not a MIDI")]
    check(got == want, "load = the first good file (the broken one skipped); loop on Source; Record cycles the four "
                       "transports; Freeze; Reset; File tap = next, held = previous:\n       %s" % got)
    check(any("not a MIDI file" in e and "00_broken.mid" in e for e in ev), "the broken file is named and skipped")
    cpu = [ln for ln in lines if ln.startswith("NEBTEST cpu")]
    m = re.search(r"tines awake (\d+) of (\d+)", cpu[0]) if cpu else None
    check(m is not None and int(m.group(1)) <= 14 + 3, "the cap: long bell rings, sympathy and 2x speed keep at most "
          "~14 tines ringing (+ the few fading out): " + (m.group(0) if m else "no reading"))
    print("  info " + (cpu[0] if cpu else "no CPU reading") + " (scsynth on the PC, %)")
    return lines


if __name__ == "__main__":
    want = sys.argv[1:] or ["syntax", "logic", "nrt", "buttons"]
    for w_ in want:
        globals()["sc_" + w_]()
    print(f"\n{len(FAILS)} failure(s)" + ("".join("\n  " + f for f in FAILS) if FAILS else ""))
    sys.exit(1 if FAILS else 0)
