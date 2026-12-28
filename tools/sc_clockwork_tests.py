#!/usr/bin/env python3
"""Tests of sc/22_sc_clockwork.scd in SuperCollider 3.10.4 + sc3-plugins (the module's versions) on the PC.

  python tools/sc_clockwork_tests.py [syntax logic nrt machines buttons]

  syntax    sclang compiles the file
  logic     in sclang (no server): the pin crossing (every pin, in order, either way, any distance), the patterns
            (deterministic per seed, nested with Density, the four distributions, registers, note sets, B harmonising
            A), the mechanisms (governed at the escapement rate whatever the wind, ungoverned slowing as it unwinds,
            the run-down: slowing, weaker strikes, one last click, exhausted; winding: ratchet clicks, the clutch
            slipping past full, letting down; the gate dose; Freeze; Reset; gear ratio; capacity), the coupling
            (independent at 0, synchronised by the elastic link, backlash knocks, the clutch slipping, the
            counter-rotating gear winding the weaker spring, a running side restarting a stopped one, and no
            coupling ever making energy), the six machines (clock tower ticks and the gated slow wheel, the broken
            clock's jams, restarts and double strikes, the birds' bellows and syllables, the tin automaton's rattles,
            the flywheel spinning up and coasting)
  nrt       the synths on their own: the tine's tuning, a bird syllable's glide, the flywheel's siren pitch
            (holes x turns a second), the input resonators, the mechanism and link noises, the output bounded
  machines  each of the six machines rendered whole (the engine run offline in sclang, its events into an NRT
            score): sound, bounded, A on the left and B on the right, silent once run down
  buttons   live, driven by the firmware's OSC sender: winding by speedsteps / pitchsteps, the Record / File jacks'
            gates, Record = new patterns, File tap = the next machine (all six) / held = the next note set, Freeze,
            Reset, Source, the CPU
Renders and logs go to firmware/dist/sc_clockwork/.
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

PATCH = os.path.join(ROOT, "sc", "22_sc_clockwork.scd").replace("\\", "/")
OUT = os.path.join(ROOT, "firmware", "dist", "sc_clockwork").replace("\\", "/")
SR = 48000
FAILS = []


def check(ok, msg):
    print(("  ok   " if ok else "  FAIL ") + msg)
    if not ok:
        FAILS.append(msg)


def run_sclang_checks(name, script, timeout=400):
    os.makedirs(OUT, exist_ok=True)
    path = f"{OUT}/{name}.scd"
    prog = f"{OUT}/{name}.progress"
    if os.path.exists(prog):
        os.remove(prog)
    open(path, "w").write(script.replace("%(patch)s", PATCH).replace("%(progress)s", prog))
    code, out = sctest.sclang(path, timeout)
    if "CKTEST" not in out and os.path.exists(prog):        # killed: sclang's output was lost, the file wasn't
        out = open(prog).read() + out
    open(f"{OUT}/{name}.log", "w").write(out)
    for ln in out.splitlines():
        if ln.startswith("CKTEST ok") or ln.startswith("CKTEST FAIL"):
            check(ln.startswith("CKTEST ok"), ln[12:])
        elif ln.startswith("CKTEST info"):
            print("  info " + ln[12:])
    errs = [ln for ln in out.splitlines() if "ERROR" in ln]
    check("CKTEST done" in out and not errs, f"{name} script ran to the end ({errs[:2]})")
    if errs or "CKTEST done" not in out:
        print(out[-3000:])
    return out


def sc_syntax():
    print("[syntax]")
    check(sctest.check([PATCH]) == 0, "sclang compiles 22_sc_clockwork.scd")


COMMON = r"""
~nrtTest = true;
thisProcess.interpreter.executeFile("%(patch)s");
~progress = "%(progress)s";
~say = { |ok, msg| var ln = (if(ok, { "CKTEST ok   " }, { "CKTEST FAIL " })) ++ msg;
	ln.postln; File.use(~progress, "a", { |f| f.write(ln ++ "
") }) };
~info = { |msg| ("CKTEST info " ++ msg).postln; File.use(~progress, "a", { |f| f.write("CKTEST info " ++ msg ++ "
") }) };
~near = { |a, b, tol = 1e-6| (a.size == b.size) and: { a.every { |x, k| (x - b[k]).abs <= tol } } };
~defaults = IdentityDictionary[\pitch -> 0.6, \start -> 0.5, \size -> 0.5, \density -> 0.4, \overlap -> 0, \window -> 0.4,
	\blend -> 0.3, \pitch_alt -> 0, \start_alt -> 0, \size_alt -> 0, \density_alt -> 0, \overlap_alt -> 0,
	\window_alt -> 0, \blend_alt -> 0];
~ev = List.new;
~ckFire = { |side, note, amp, t, kind, sdur| ~ev.add([\fire, ~cClock - ~ckTickDt + t, side, note, amp, kind, sdur]) };
~ckMech = { |side, what, v, t, x| ~ev.add([what, ~cClock - ~ckTickDt + t, side, v, x]) };
~setup = { |mach, phiA, phiB, ctl|
	~defaults.keysValuesDo { |k, v| ~ctl[k] = v };
	(ctl ? ()).keysValuesDo { |k, v| ~ctl[k] = v };
	~ckInit.();
	~cMach = mach; ~ckBuild.();
	~cA[\phi] = phiA; ~cB[\phi] = phiB;
	~ev = List.new;
};
~run = { |secs, fn| (secs / ~ckTickDt).round.asInteger.do { |i| ~ckTick.(~ckTickDt); fn.(i) } };
~fires = { |side| ~ev.select { |e| (e[0] == \fire) and: { side.isNil or: { e[2] == side } } } };
~of = { |what, side| ~ev.select { |e| (e[0] == what) and: { side.isNil or: { e[2] == side } } } };
~meanOm = { |m, secs| var acc = 0, n = 0; ~run.(secs, { acc = acc + m[\om]; n = n + 1 }); acc / n };
"""

LOGIC = COMMON + r"""
// ---- crossing
~h = List.new; ~ckCross.(0.05, 3.05, [0.1, 0.5, 0.9], { |j, f| ~h.add([j, f]) });
~say.((~h.collect(_[0]) == [0, 1, 2, 0, 1, 2, 0, 1, 2]) and: { ~h.collect(_[1]) == ~h.collect(_[1]).copy.sort },
	"crossing forwards 3 turns: every pin each turn, in order " ++ ~h.collect(_[0]));
~h = List.new; ~ckCross.(3.05, 0.05, [0.1, 0.5, 0.9], { |j, f| ~h.add([j, f]) });
~say.((~h.collect(_[0]) == [2, 1, 0, 2, 1, 0, 2, 1, 0]) and: { ~h.collect(_[1]) == ~h.collect(_[1]).copy.sort },
	"... backwards: reversed " ++ ~h.collect(_[0]));
~h = List.new; ~ckCross.(0.3, 0.3, [0.1, 0.5], { |j| ~h.add(j) });
~ckCross.(0.45, 0.55, [0.1, 0.5], { |j| ~h.add(j) }); ~ckCross.(0.55, 0.45, [0.1, 0.5], { |j| ~h.add(j) });
~say.(~h.asArray == [1, 1], "no move = nothing; over a pin and back = it strikes twice " ++ ~h);
~h = List.new; ~ckCross.(-0.95, -0.05, [0.1, 0.5, 0.9], { |j| ~h.add(j) });
~say.(~h.asArray == [0, 1, 2], "negative turns too " ++ ~h);
// ---- helpers
~say.(~near.((0 .. 7).collect(~ckVdc), [0, 0.5, 0.25, 0.75, 0.125, 0.625, 0.375, 0.875]), "van der Corput: nested even positions");
~pc = (0, 0.05 .. 1).collect(~ckPinCount);
~say.((~pc.first == 1) and: { ~pc.last == 32 } and: { ~pc == ~pc.copy.sort }, "Density: 1 .. 32 pins, rising " ++ ~pc);
~say.(((~ckRate.(0) - 0.04).abs < 1e-9) and: { (~ckRate.(1) - 1.6).abs < 1e-9 }, "escapement rate 0.04 .. 1.6 turns a second");
~say.([0, 0.5, 1].collect(~ckKey) == [0, 6, 12], "alt Pitch: common tuning 0 .. 12 semitones");
// ---- patterns
~m0 = ~ckMachines[0];
~pa = ~ckPattern.(5, 1, ~m0); ~pb = ~ckPattern.(5, 1, ~m0); ~pz = ~ckPattern.(6, 1, ~m0);
~say.((~pa[0][\note] == ~pb[0][\note]) and: { ~pa[1][\posI] == ~pb[1][\posI] } and: { ~pa[0][\note] != ~pz[0][\note] },
	"patterns: the same seed = the same pins, a new seed = new ones");
~keys = { |w| w.collect(_[\key]).flat };
~w1 = ~ckActive.(~pa[0], 0, ~m0, 0.3, 0.5); ~w2 = ~ckActive.(~pa[0], 0, ~m0, 0.8, 0.5);
~sh = ~keys.(~w1).every { |k| ~keys.(~w2).includes(k) };
~same = ~keys.(~w1).every { |k| var i1 = ~w1[0][\key].indexOf(k), i2 = ~w2[0][\key].indexOf(k); (~w1[0][\pos][i1] - ~w2[0][\pos][i2]).abs < 1e-9 };
~say.(~sh and: { ~same } and: { ~keys.(~w2).size > ~keys.(~w1).size }, "Density adds pins without moving the others ("
	++ ~keys.(~w1).size ++ " -> " ++ ~keys.(~w2).size ++ ")");
~d8 = (0, 0.001 .. 1).detect { |d| ~ckPinCount.(d) == 8 };
~we = ~ckActive.(~pa[0], 0, ~m0, ~d8, 0);
~say.(~near.(~we[0][\pos], (0 .. 7) / 8, 1e-9), "even: 8 pins exactly 1/8 apart " ++ ~we[0][\pos].round(0.001));
~reps = ~pa[0][\reps]; ~d12 = (0, 0.001 .. 1).detect { |d| ~ckPinCount.(d) == (~reps * 4) };
~wr = ~ckActive.(~pa[0], 0, ~m0, ~d12, 1 / 3);
~pr = ~wr[0][\pos]; ~nr = ~wr[0][\note];
~sh = ~pr.every { |p, i| var q = p + (1 / ~reps); q = q - q.floor; ~pr.any { |p2, i2| ((p2 - q).abs < 1e-6) and: { ~nr[i2] == ~nr[i] } } };
~say.(~sh, "repeating: the pattern repeats " ++ ~reps ++ " times a turn, notes too");
~wc = ~ckActive.(~pa[0], 0, ~m0, 0.75, 2 / 3); ~pcl = ~wc[0][\pos];
~gaps = ~pcl.collect { |p, i| var q = ~pcl[(i + 1) % ~pcl.size]; (q - p) - (q - p).floor };
~say.(~gaps.count { |g| g < 0.02 } >= (~pcl.size / 2), "clustered: most pins close together (" ++ ~gaps.count { |g| g < 0.02 } ++ " of " ++ ~pcl.size ++ " gaps < 0.02)");
~wi = ~ckActive.(~pa[0], 0, ~m0, ~d8, 1);
~say.(~near.(~wi[0][\pos], (0 .. 7) / 8, 0.01).not, "irregular: not the even spacing " ++ ~wi[0][\pos].round(0.01));
~cont = (0, 0.01 .. 0.99).every { |a| var p1 = ~ckActive.(~pa[0], 0, ~m0, 0.6, a), p2 = ~ckActive.(~pa[0], 0, ~m0, 0.6, a + 0.01);
	p1[0][\key].every { |k, i| var j = p2[0][\key].indexOf(k), d = p2[0][\pos][j] - p1[0][\pos][i]; (d - d.round).abs < 0.05 } };
~say.(~cont, "alt Density morphs the positions smoothly (no pin jumps > 0.05 a turn per 0.01)");
~okReg = true;
~ckMachines.do { |mc, mi| ~ckSets.size.do { |si| [1, 2, 3].do { |sd| var pt = ~ckPattern.(sd, si, mc);
	[0, 1].do { |side| var r = if(side == 0, { mc[\regA] }, { mc[\regB] }), ws = ~ckActive.(pt[side], side, mc, 1, 0.5);
		ws.do { |wh, wi| var lo = r[0], hi = r[1];
			if(wi == 1, { lo = lo - 12; hi = hi - 12 });
			if(wi == 2, { lo = r[0] - 12; hi = r[0] - 10 });
			if(wh[\note].every { |n| (n >= (lo - 1e-6)) and: { n <= (hi + 1e-6) } }.not, { ~okReg = false; ~info.("register " ++ [mc[\name], si, sd, side, wi, wh[\note]]) });
		} } } } };
~say.(~okReg, "every machine, note set and seed: the notes in their registers");
~maj = ~ckSets[1][1];
~pm = ~ckPattern.(3, 1, ~m0);
~say.([0, 1].every { |side| ~pm[side][\note].every { |n| ~maj.includes(((n % 12) * 100).round.asInteger) } }, "major: every note in the set");
~cons = (0 .. 31).count { |k| [0, 3, 4, 7, 8, 9].includes((~pm[0][\note][k] - ~pm[1][\note][k]).round.asInteger % 12) };
~say.(~cons >= 29, "B harmonises A pin for pin (" ++ ~cons ++ " of 32 consonant)");
~ph = ~ckPattern.(3, 6, ~m0);
~say.(~ph[0][\note].any { |n| (n - n.round).abs > 0.1 }, "harmonic series: just intervals off the semitone grid");
// ---- the mechanisms
~setup.(0, 0.9, 0.9, (start: 0.5, size: 0.7));
~run.(1.0);
~oa = ~meanOm.(~cA, 1.0); ~ob = ~cB[\om];
~say.(((~oa / ~ckRate.(0.5)) - 1).abs < 0.04 and: { ((~ob / ~ckRate.(0.7)) - 1).abs < 0.04 },
	"governed: each at its escapement rate (" ++ [~oa, ~ob].round(0.001) ++ " vs " ++ [~ckRate.(0.5), ~ckRate.(0.7)].round(0.001) ++ ")");
~ev = List.new; ~th0 = ~cA[\th]; ~run.(4.0);
~nA = ~fires.(0).size; ~exp = (~cA[\th] - ~th0) * ~ckPinCount.(0.4);
~say.((~nA - ~exp).abs <= 2, "A strikes every pin each turn (" ++ ~nA ++ " for " ++ ~exp.round(0.1) ++ ")");
~say.(~fires.(1).size > ~fires.(0).size, "B, faster, strikes more (" ++ ~fires.(1).size ++ ")");
~cA[\phi] = 0.9; ~o9 = ~meanOm.(~cA, 1); ~cA[\phi] = 0.15; ~run.(0.3); ~o2 = ~meanOm.(~cA, 1);
~say.(((~o2 / ~o9) - 1).abs < 0.03, "governed: the same speed at 0.9 and 0.15 wound " ++ [~o9, ~o2].round(0.001));
// ungoverned (tin automaton)
~setup.(4, 0.9, 0.0);
~run.(1.5); ~u9 = ~meanOm.(~cA, 1); ~cA[\phi] = 0.25; ~run.(1.5); ~u2 = ~meanOm.(~cA, 1);
~say.(~u9 > (2 * ~u2), "ungoverned: slows as the spring unwinds " ++ [~u9, ~u2].round(0.001));
// the run-down
~setup.(0, 0.12, 0.0);
~oms = List.new; ~t = 0;
while({ (~cA[\state] != \exhausted) and: { ~t < 200 } }, { ~ckTick.(~ckTickDt); ~t = ~t + ~ckTickDt; ~oms.add(~cA[\om]) });
~fa = ~fires.(0); ~fin = ~of.(\final, 0);
~say.((~cA[\state] == \exhausted) and: { ~cA[\om].abs < 1e-3 } and: { ~cA[\phi] < 0.05 } and: { ~fin.size == 1 },
	"run-down: exhausted after " ++ ~t.round(0.1) ++ " s with " ++ ~cA[\phi].round(0.001) ++ " left (too weak for friction), one last click (" ++ ~fin.size ++ ")");
~w = ~ckRate.(0.5); ~slow = ~oms.count { |o| (o > 0.01) and: { o < (0.85 * ~w) } } * ~ckTickDt;
~say.(~slow > 3.0, "... slowing audibly first (" ++ ~slow.round(0.01) ++ " s below 85 % of its rate)");
~a0 = ~fa.keep(10).collect(_[4]).mean; ~a1 = ~fa.keep(-3).collect(_[4]).mean;
~say.(~a1 < (0.8 * ~a0), "... and the last strikes weaker " ++ [~a0, ~a1].round(0.01));
~say.((~fires.(1).size == 0) and: { ~cB[\state] == \exhausted }, "B never wound: exhausted, silent");
// winding
~setup.(0, 0.5, 0.5);
~ev = List.new; ~cStepsA = 30; ~ckTick.(~ckTickDt);
~say.(((~cA[\phi] - 0.6).abs < 0.002) and: { ~of.(\ratchet, 0).size == 15 }, "winding: 30 steps = +0.1, 15 ratchet clicks " ++ [~cA[\phi].round(0.0001), ~of.(\ratchet, 0).size]);
~cStepsA = 300; ~ckTick.(~ckTickDt); ~ev = List.new;
20.do { ~cStepsA = 8; ~ckTick.(~ckTickDt) };
~say.((~cA[\phi] > 0.999) and: { ~of.(\slip, 0).size.inclusivelyBetween(1, 2) } and: { ~of.(\ratchet, 0).size == 0 },
	"past full: the clutch slips (" ++ ~of.(\slip, 0).size ++ " slips in 0.1 s, rate-limited), no more clicks");
~cStepsA = -60; ~ckTick.(~ckTickDt);
~say.((~cA[\phi] - 0.8).abs < 0.003 and: { ~cA[\rel] > 0 }, "anticlockwise lets it down (-60 = -0.2) " ++ ~cA[\phi].round(0.001));
~ev = List.new; ~p0 = ~cB[\phi]; ~ckWind.(~cB, ~ckGateDose, 0.006); ~rt = ~of.(\ratchet, 1).collect(_[1]);
~say.(((~cB[\phi] - ~p0) - 0.08).abs < 1e-6 and: { ~rt.size == 12 } and: { (~rt.last - ~rt.first - 0.066).abs < 1e-6 },
	"a gate: +0.08, 12 clicks spread over 66 ms");
// Freeze, Reset
~setup.(0, 0.8, 0.8); ~run.(1);
~cFrozen = true; ~run.(0.3); ~pf = [~cA[\phi], ~cB[\phi]]; ~ev = List.new; ~run.(1);
~say.((~cA[\om] == 0) and: { ~cB[\om] == 0 } and: { ~fires.().size == 0 } and: { [~cA[\phi], ~cB[\phi]] == ~pf } and: { ~cA[\state] == \frozen },
	"Freeze: both stopped, silent, the springs keep their energy");
~cFrozen = false; ~run.(0.5);
~say.(((~cA[\om] / ~ckRate.(0.5)) - 1).abs < 0.05, "... unfrozen: running again " ++ ~cA[\om].round(0.001));
~pf = ~cA[\phi]; ~ckReset.(); ~ev = List.new; ~ckTick.(~ckTickDt);
~say.((~cA[\th] < 0.01) and: { ~cB[\th] < 0.01 } and: { (~cA[\phi] - ~pf).abs < 1e-3 } and: { ~fires.().size <= 1 },
	"Reset: both cylinders back to the start, the springs untouched, no burst of strikes");
// gear ratio and capacity
~use = { |ctl| var p0, t0; ~setup.(0, 0.8, 0.8, ctl); ~run.(0.5); p0 = ~cA[\phi]; t0 = ~cA[\th]; ~run.(4); (p0 - ~cA[\phi]) / (~cA[\th] - t0) };
~u1 = ~use.(()); ~u6 = ~use.((start_alt: 1)); ~uc = ~use.((blend_alt: 1));
~say.((((~u1 / ~u6) / 6) - 1).abs < 0.1 and: { (((~u1 / ~uc) / 10) - 1).abs < 0.1 },
	"alt Start = gear ratio (1:6 = a sixth of the spring a turn), alt Blend = capacity (10x): spring per turn " ++ [~u1, ~u6, ~uc].round(0.00001));
~setup.(0, 0.2, 0.2, (start_alt: 1)); ~run.(2);
~say.((~cA[\state] != \running) and: { ~cA[\om] == 0 }, "... and at 1:6 a weak spring can't turn the cylinder (" ++ ~cA[\state] ++ ")");
// strikes weaker with less energy
~setup.(0, 0.9, 0); ~run.(3); ~ah = ~fires.(0).collect(_[4]).mean;
~setup.(0, 0.06, 0); ~run.(3); ~al = ~fires.(0).collect(_[4]).mean;
~say.(~al < (0.8 * ~ah), "strikes weaker on a weak spring " ++ [~ah, ~al].round(0.01));
// ---- coupling
~setup.(0, 0.9, 0.9, (start: 0.4, size: 0.7)); ~run.(1);
~say.((((~cA[\om] / ~ckRate.(0.4)) - 1).abs < 0.05) and: { ((~cB[\om] / ~ckRate.(0.7)) - 1).abs < 0.05 }, "Overlap 0: independent " ++ [~cA[\om], ~cB[\om]].round(0.001));
~setup.(0, 0.9, 0.9, (start: 0.4, size: 0.7, overlap: 1, overlap_alt: 0)); ~run.(1); ~oa = ~meanOm.(~cA, 1); ~ob = ~meanOm.(~cB, 1);
~say.((~oa - ~ob).abs < (0.05 * ~ob), "elastic link at full: synchronised " ++ [~oa, ~ob].round(0.001));
~setup.(0, 0.9, 0.9, (start: 0.4, size: 0.7, overlap: 0.25, overlap_alt: 0)); ~run.(1); ~oa = ~meanOm.(~cA, 1); ~ob = ~meanOm.(~cB, 1);
~say.(((~oa - ~ob).abs > (0.05 * ~ob)) and: { ~oa > ~ckRate.(0.4) } , "... weaker: it slips, A pulled along, B held back " ++ [~oa, ~ob].round(0.001));
~setup.(0, 0.9, 0.9, (start: 0.4, size: 0.7, overlap: 0.6, overlap_alt: 1 / 3)); ~run.(3);
~say.(~of.(\knock).size > 3, "gear with backlash: knocks as it engages and skips (" ++ ~of.(\knock).size ++ " in 3 s)");
~setup.(0, 0.9, 0.9, (start: 0.4, size: 0.7, overlap: 0.6, overlap_alt: 2 / 3)); ~mx = 0; ~run.(2, { ~mx = ~mx.max(~cLink[\slip]) });
~say.(~mx > 0.1, "friction clutch: slips (squeal " ++ ~mx.round(0.01) ++ ")");
~setup.(0, 1.0, 0.05, (start: 0.5, size: 0.5, overlap: 1, overlap_alt: 1)); ~run.(3);
~say.((~cB[\phi] > 0.06) and: { ~cA[\phi] < 1 } and: { ~cB[\om] < 0 }, "counter-rotating: A drives B backwards and winds its spring " ++ [~cA[\phi], ~cB[\phi], ~cB[\om]].round(0.001));
~setup.(0, 0.9, 0.0, (overlap: 0.8, overlap_alt: 0)); ~run.(2);
~say.((~fires.(1).size > 2) and: { ~cB[\om] > 0 }, "a running A restarts an exhausted B (" ++ ~fires.(1).size ++ " B strikes)");
~worst = [0, 1 / 3, 2 / 3, 1].collect { |c| var e0, es = List.new, inc = 0;
	~setup.(0, 0.9, 0.3, (start: 0.35, size: 0.8, overlap: 0.8, overlap_alt: c));
	e0 = ~ckEnergy.();
	~run.(4, { |i| if((i % 20) == 0, { es.add(~ckEnergy.()) }) });
	es.doAdjacentPairs { |a, b| inc = inc.max(b - a) };
	inc / e0 };
~say.(~worst.every { |x| x < 2e-4 }, "the coupling never makes energy (worst rise per 0.1 s, as a share of the start, for the four characters: " ++ ~worst.collect { |x| x.round(1e-7) } ++ ")");
~worst = [0, 1 / 3, 2 / 3, 1].collect { |c| var ok = true;
	~setup.(5, 0.9, 0.1, (start: 0.2, size: 0.9, overlap: 1, overlap_alt: c));
	~run.(3, { if((~cA[\om].abs > 50) or: { ~cB[\om].abs > 50 } or: { ~cA[\om].isNaN } or: { ~cB[\om].isNaN }, { ok = false }) });
	ok };
~say.(~worst.every(_ == true), "the coupling stays stable with the heavy flywheels too " ++ ~worst);
// ---- the machines
~ckMachines.do { |mc, mi|
	var fa, fb;
	~setup.(mi, 0.5, 0.5); ~run.(4);
	fa = ~fires.(0).size; fb = ~fires.(1).size;
	if(mc[\sound] == \wheel, {
		~say.((fa == 0) and: { ~cA[\om] > 0.5 }, mc[\name] ++ ": no strikes, the wheel spun up to " ++ ~cA[\om].round(0.01) ++ " turns a second");
	}, {
		~say.((fa > 3) and: { fb > 3 }, mc[\name] ++ ": both sides play (" ++ [fa, fb] ++ " strikes in 4 s)");
	});
};
~setup.(1, 0.9, 0.9); ~run.(4); ~tk = ~of.(\tick, 0);
~say.(((~tk.size - (~cA[\th] * 8)).abs <= 2) and: { ~tk.collect(_[4]).asSet.size == 2 }, "clock tower: tick, tock, 8 a turn (" ++ ~tk.size ++ ")");
~wh = ~cWheels[0][2]; ~w2 = ~cWheels[0][1];
~ev = List.new; ~cA[\th] = ~w2[\pos][0] / ~ckClockWheels[1]; ~ckPinHit.(~cA, ~wh, 0, 0, ~ckMachines[1], ~ckParams.(~ckMachines[1], 0.5, 0));
~al = ~fires.(0).size;
~ev = List.new; ~cA[\th] = (~w2[\pos][0] + 0.5).frac / ~ckClockWheels[1];
~far = ~w2[\pos].every { |q| var d = ((~cA[\th] * ~ckClockWheels[1]) - q); (d - d.round).abs >= 0.05 };
~ckPinHit.(~cA, ~wh, 0, 0, ~ckMachines[1], ~ckParams.(~ckMachines[1], 0.5, 0));
~say.((~al == 1) and: { ~far.not or: { ~fires.(0).size == 0 } }, "clock tower: the slowest wheel's bell only when the middle wheel lines up");
// broken clock: jams on a worn tooth with a weak spring, winding restarts it, double strikes
~setup.(2, 0.06, 0, (density: 0.9)); ~run.(20);
~jam = (~cA[\state] == \stalled) and: { ~cA[\phi] > 0.01 };
~say.(~jam, "broken clock: a weak spring jams on a worn tooth (" ++ ~cA[\state] ++ ", " ++ ~cA[\phi].round(0.001) ++ " left)");
~cStepsA = 90; ~run.(1);
~say.(~cA[\state] == \running, "... winding gets it going again (" ++ ~cA[\state] ++ ")");
~setup.(2, 0.9, 0.9, (density: 1)); ~run.(6); ~fa = ~fires.(0);
~dbl = ~fa.count { |e, i| (i > 0) and: { (e[3] == ~fa[i - 1][3]) and: { (e[1] - ~fa[i - 1][1]) < 0.07 } and: { e[4] < ~fa[i - 1][4] } } };
~say.(~dbl > 0, "broken clock: double strikes (" ++ ~dbl ++ ")");
~tk = ~of.(\tick, 0);
~say.(~tk.size > (~cA[\th] * 12), "... and double ticks on the worn teeth (" ++ ~tk.size ++ " ticks for " ++ (~cA[\th] * 12).round(0.1) ++ " beats)");
// birds
~setup.(3, 0.8, 0.8); ~run.(3); ~fa = ~fires.(0);
~say.((~cA[\press] > 0.2) and: { ~fa.every { |e| e[6].inclusivelyBetween(0.03, 0.6) } } and: { ~fa.keep(-5).every { |e| e[4] > 0.05 } },
	"birds: the bellows hold pressure (" ++ ~cA[\press].round(0.01) ++ "), syllables 30-600 ms, blown");
~say.(~fa.collect(_[5]).asSet.size >= 3, "... several kinds of syllable " ++ ~fa.collect(_[5]).asSet);
// tin automaton rattles
~setup.(4, 1.0, 1.0, (density: 0.8)); ~run.(4); ~fa = ~fires.(0);
~rat = ~fa.count { |e, i| (i > 0) and: { (e[3] == ~fa[i - 1][3]) and: { (e[1] - ~fa[i - 1][1]) < 0.06 } and: { e[4] < ~fa[i - 1][4] } } };
~say.(~rat > 3, "tin automaton: loose objects rattle (" ++ ~rat ++ " bounces)");
// flywheel
~setup.(5, 0.6, 0.6); ~run.(5); ~top = ~cA[\om]; ~cA[\phi] = 0; ~run.(4);
~say.((~top > 1) and: { ~cA[\om] > (0.4 * ~top) } and: { ~cA[\om] < ~top }, "flywheel: spins up (" ++ ~top.round(0.01) ++ "), coasts long after the spring is empty (" ++ ~cA[\om].round(0.01) ++ " 4 s later)");
~r1 = ~cA[\om] / ~top;
~setup.(5, 0.6, 0.6, (blend: 1)); ~run.(5); ~top2 = ~cA[\om]; ~cA[\phi] = 0; ~run.(4);
~say.((~cA[\om] / ~top2) < (0.8 * ~r1), "... friction (Blend) stops it sooner (" ++ [~r1, ~cA[\om] / ~top2].round(0.01) ++ " of its speed left)");
"CKTEST done".postln;
0.exit;
"""


def sc_logic():
    print("[logic]")
    run_sclang_checks("logic", LOGIC)


# ---- NRT renders -----------------------------------------------------------------------------------------------------
NRT = r"""
~nrtTest = true;
thisProcess.interpreter.executeFile("%(patch)s");
~rows = ~neb.defs.collect { |d| [0.0, ['/d_recv', d.asBytes]] };
~rows = ~rows.add([0.0, [\g_new, 100, 0, 0]]);
~rows = ~rows.add([0.0, [\g_new, 200, 3, 100]]);
~add = { |t, msg| ~rows = ~rows.add([t, msg.asOSCArgArray]) };
%(events)s
~rows = ~rows.add([%(dur)s, [\c_set, 0, 0]]);
~score = Score(~rows);
~score.sort;
~opts = ServerOptions.new.numOutputBusChannels_(2).numInputBusChannels_(2).memSize_(65536).maxNodes_(4096);
~score.recordNRT(outputFilePath: "%(wav)s", inputFilePath: "%(inp)s", sampleRate: 48000, headerFormat: "WAV",
	sampleFormat: "float", options: ~opts, duration: %(dur)s, action: { "SCNRT done".postln; 0.exit });
SystemClock.sched(170, { "SCNRT timeout".postln; 1.exit; nil });
"""


def render(name, events, dur, inp=None):
    os.makedirs(OUT, exist_ok=True)
    if inp is None:
        inp = OUT + "/in_silent.wav"
        if not os.path.exists(inp):
            sil = np.zeros(2 * SR, dtype=np.float32)
            N.write_wav(inp, [sil, sil])
    wav = f"{OUT}/{name}.wav"
    if os.path.exists(wav):
        os.remove(wav)
    scd = (NRT.replace("%(patch)s", PATCH).replace("%(events)s", events).replace("%(dur)s", repr(float(dur)))
           .replace("%(wav)s", wav).replace("%(inp)s", inp))
    path = f"{OUT}/{name}.scd"
    open(path, "w").write(scd)
    code, log = sctest.sclang(path, 200)
    if not os.path.exists(wav) and "TIMEOUT" in log:          # sclang on Windows now and then hangs starting up
        code, log = sctest.sclang(path, 200)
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


def rms(x, t0=0, t1=None):
    s = x[int(t0 * SR):] if t1 is None else seg(x, t0, t1)
    return float(np.sqrt(np.mean(s ** 2))) if len(s) else 0.0


def peak_hz(x, t0, t1, lo=20, hi=20000):
    """The strongest frequency in [lo, hi] (Hann window, zero-padded, parabolic interpolation)."""
    s = seg(x, t0, t1)
    n = 1 << int(np.ceil(np.log2(len(s) * 4)))
    sp = np.abs(np.fft.rfft(s * np.hanning(len(s)), n))
    f = np.fft.rfftfreq(n, 1 / SR)
    band = (f >= lo) & (f <= hi)
    i = int(np.argmax(np.where(band, sp, 0)))
    if 0 < i < len(sp) - 1:
        a, b, c = np.log(sp[i - 1] + 1e-30), np.log(sp[i] + 1e-30), np.log(sp[i + 1] + 1e-30)
        i = i + 0.5 * (a - c) / (a - 2 * b + c)
    return i * SR / n


def cents(f, ref):
    return 1200 * np.log2(f / ref)


def centroid(x, t0, t1):
    seg = x[int(t0 * SR):int(t1 * SR)]
    if seg.ndim > 1:
        seg = seg.mean(axis=1)
    sp = np.abs(np.fft.rfft(seg * np.hanning(len(seg))))
    f = np.fft.rfftfreq(len(seg), 1 / SR)
    return float((sp * f).sum() / max(sp.sum(), 1e-12))


def sane(x, name):
    ok = np.all(np.isfinite(x)) and float(np.max(np.abs(x))) <= 1.0
    check(ok, f"{name}: finite and within full scale (peak {float(np.max(np.abs(x))):.3f})")
    return ok


def sc_nrt():
    print("[nrt]")
    tine = r"""
~mc = ~ckMachines[0]; ~mat = ~ckMachMat.(~mc, 0.4);
~add.(0.0, [\s_new, \ck_tine, 1001, 0, 100, \out, 0, \note, 69, \ratios, ~mat[0], \dks, ~ckDks.(~mat, ~mc, 1), \imperf, 0, \pan, 0]);
~add.(0.01, [\n_setn, 1001, \str, 6] ++ ~ckWeights.(69, 1, ~mat, 0));
~add.(2.0, [\s_new, \ck_tine, 1002, 0, 100, \out, 0, \note, 69, \transpose, 12, \ratios, ~mat[0], \dks, ~ckDks.(~mat, ~mc, 1), \imperf, 0, \pan, 0]);
~add.(2.01, [\n_setn, 1002, \str, 6] ++ ~ckWeights.(69, 1, ~mat, 12));
~add.(1.99, [\n_free, 1001]);
"""
    x = render("tine", tine, 4.0)
    m = x.mean(axis=1)
    f1, f2 = peak_hz(m, 0.3, 1.8, 200, 700), peak_hz(m, 2.3, 3.8, 600, 1200)
    check(abs(cents(f1, 440)) < 1 and abs(cents(f2, 880)) < 1,
          f"tine: A4 in tune ({cents(f1, 440):+.2f} c), transposed an octave ({cents(f2, 880):+.2f} c)")
    sane(x, "tine")
    bird = r"""
~add.(0.0, [\s_new, \ck_bird, 1001, 0, 200, \out, 0, \press, 1, \tone, 0, \pan, 0]);
~add.(0.1, [\n_set, 1001, \f0, 2000, \f1, 3000, \sdur, 0.4, \trill, 0, \tdepth, 0, \t_syl, 1]);
"""
    x = render("bird", bird, 1.0)
    m = x.mean(axis=1)
    fa, fb = peak_hz(m, 0.104, 0.12, 1000, 6000), peak_hz(m, 0.505, 0.53, 1000, 6000)
    check(rms(m, 0, 0.09) < 1e-5 and abs(fa / 2060 - 1) < 0.04 and abs(fb / 3090 - 1) < 0.04,
          f"bird: silent until the syllable, glides {fa:.0f} -> {fb:.0f} Hz (2000 -> 3000, +3 % blown)")
    check(rms(m, 0.75, 1.0) < 0.05 * rms(m, 0.2, 0.45), "bird: the syllable ends")
    sane(x, "bird")
    wheel = r"""
~prof = Array.fill(1024, { |i| var x = i / 1024; (0 .. 7).sum { |k| var d = (x - (k / 8)) - (x - (k / 8)).round; exp((d / (0.3 / 8)).squared.neg) } });
~add.(0.0, [\b_alloc, 0, 1024]);
~add.(0.0, [\b_setn, 0, 0, 1024] ++ ~prof);
~add.(0.001, [\s_new, \ck_wheel, 1001, 0, 200, \out, 0, \buf, 0, \rps, 20, \holes, 8, \tone, 0.3, \pan, 0]);
~add.(1.5, [\n_set, 1001, \rps, 40]);
"""
    x = render("wheel", wheel, 3.0)
    m = x.mean(axis=1)
    fa, fb = peak_hz(m, 0.5, 1.4, 80, 600), peak_hz(m, 2.0, 2.9, 80, 600)
    check(abs(fa / 160 - 1) < 0.03 and abs(fb / 320 - 1) < 0.03,
          f"flywheel: the siren = holes x turns a second ({fa:.1f} Hz for 8 x 20, {fb:.1f} for 8 x 40)")
    check(rms(m, 2, 2.9) > rms(m, 0.5, 1.4), "flywheel: louder spinning faster")
    sane(x, "wheel")
    clock = r"""
~add.(0.0, [\s_new, \ck_clock, 1001, 0, 200, \out, 0, \big, 1, \tone, 0.5, \pan, 0]);
~add.(0.0, [\s_new, \ck_clock, 1002, 0, 200, \out, 0, \big, 0, \tone, 0, \pan, 0]);
~add.(0.2, [\n_set, 1001, \t_tick, 1, \tock, 0]);
~add.(0.7, [\n_set, 1001, \t_tick, 1, \tock, 1]);
~add.(1.2, [\n_set, 1002, \t_tick, 1, \tock, 0]);
~add.(1.5, [\n_set, 1001, \t_ev, 1, \evk, 0]);
~add.(1.8, [\n_set, 1001, \t_ev, 1, \evk, 1]);
~add.(2.1, [\n_set, 1001, \t_ev, 1, \evk, 2]);
~add.(2.5, [\n_set, 1001, \t_ev, 0.8, \evk, 3]);
~add.(2.72, [\n_set, 1001, \t_run, 1, \rdur, 0.8]);
"""
    x = render("clock", clock, 4.2)
    m = x.mean(axis=1)
    q = rms(m, 0, 0.18)
    tick, tock, watch = rms(m, 0.2, 0.3), rms(m, 0.7, 0.8), rms(m, 1.2, 1.3)
    check(q < 1e-5 and tick > 1e-3 and tock > 1e-3 and watch > 1e-4, f"clocks: silent until the tick; tick, tock and the "
          f"watch's tick sound (rms {tick:.4f}, {tock:.4f}, {watch:.4f})")
    ct, cw = centroid(m, 0.2, 0.3), centroid(m, 1.2, 1.3)
    check(cw > 1.3 * ct, f"clocks: the watch is smaller and higher than the pendulum clock (centroid {cw:.0f} vs {ct:.0f} Hz)")
    check(rms(m, 0.33, 0.6) < 0.05 * tick, "clocks: a tick is short (gone within 0.1 s)")
    evs = [rms(m, a, a + 0.1) for a in (1.5, 1.8, 2.1, 2.5)]
    check(all(v > 1e-4 for v in evs), "clocks: the pins' noises sound (gear click, lever, click spring, warning: "
          + ", ".join(f"{v:.4f}" for v in evs) + ")")
    run, after = rms(m, 2.9, 3.4), rms(m, 3.545, 3.65)
    check(run > 1e-3 and after > 1e-4 and rms(m, 4.15, 4.2) < run, f"clocks: the striking train runs ({run:.4f}) and the "
          f"hammer drops at its end ({after:.4f})")
    sane(x, "clock")
    clat = r"""
~add.(0.0, [\s_new, \ck_clatter, 1001, 0, 200, \out, 0, \heavy, 1, \tone, 0.5, \pan, 0]);
~add.(0.2, [\n_set, 1001, \t_crank, 1, \tdc, 1]);
~add.(0.5, [\n_set, 1001, \t_crank, 1, \tdc, 0]);
~add.(0.8, [\n_set, 1001, \t_tick, 1, \tock, 0]);
~add.(1.1, [\n_set, 1001, \t_ev, 1, \evk, 0]);
~add.(1.4, [\n_set, 1001, \t_ev, 1, \evk, 1]);
~add.(1.7, [\n_set, 1001, \t_ev, 1, \evk, 2]);
~add.(2.0, [\n_set, 1001, \t_ev, 1, \evk, 3]);
~add.(2.5, [\n_set, 1001, \rate, 1]);
~add.(4.0, [\n_set, 1001, \rate, 0]);
"""
    x = render("clatter", clat, 5.0)
    m = x.mean(axis=1)
    hits = [rms(m, a, a + 0.12) for a in (0.2, 0.5, 0.8, 1.1, 1.4, 1.7, 2.0)]
    check(rms(m, 0, 0.18) < 1e-5 and all(v > 3e-4 for v in hits), "clatter: crank top / bottom, tick, lever, cam, pawl, chain "
          "all sound (" + ", ".join(f"{v:.4f}" for v in hits) + ")")
    check(all(rms(m, a + 0.2, a + 0.29) < 0.05 * h for a, h in zip((0.2, 0.5, 0.8, 1.1, 1.4, 1.7), hits[:6])),
          "clatter: nothing rings (each hit gone within 0.2 s)")
    run, still = rms(m, 2.8, 3.9), rms(m, 4.6, 5.0)
    check(run > 3e-3 and still < 0.1 * run, f"clatter: running = gear clatter and pawls ({run:.4f}); still = quiet ({still:.5f})")
    seg = m[int(2.8 * SR):int(3.9 * SR)]
    sp = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))) ** 2
    f = np.fft.rfftfreq(len(seg), 1 / SR)
    band = (f > 200) & (f < 10000)
    # no tone: the strongest 20 Hz slice holds a small share of the 0.2-10 kHz energy (a tine or chime holds most)
    sl = np.add.reduceat(sp[band], np.arange(0, band.sum(), int(20 / (f[1] - f[0])) or 1))
    share = float(sl.max() / sl.sum())
    check(share < 0.02, f"clatter: no pitch while running (the strongest 20 Hz band holds {share * 100:.2f} % of the energy)")
    sane(x, "clatter")
    wind = r"""
~add.(0.0, [\s_new, \ck_mech, 901, 1, 0, \out, 18, \side, 0, \blend, 0]);
~add.(0.0, [\s_new, \ck_out, 999, 1, 0, \vin, 16, \min, 18, \blend, 0]);
5.do { |i| ~add.(0.1 + (i * 0.04), [\n_set, 901, \t_ratchet, 1]) };
~add.(0.6, [\n_set, 901, \blend, 0.3]); ~add.(0.6, [\n_set, 999, \blend, 0.3]);
5.do { |i| ~add.(0.7 + (i * 0.04), [\n_set, 901, \t_ratchet, 1]) };
~add.(1.2, [\n_set, 901, \blend, 1]); ~add.(1.2, [\n_set, 999, \blend, 1]);
5.do { |i| ~add.(1.3 + (i * 0.04), [\n_set, 901, \t_ratchet, 1]) };
"""
    x = render("wind", wind, 1.8)
    r0, r3, r1 = rms(x, 0.1, 0.35), rms(x, 0.7, 0.95), rms(x, 1.3, 1.55)
    check(r0 < 0.02 * r3 and r1 > 3 * r3, f"winding noise on Blend: silent at 0 ({r0:.5f}), {r3:.4f} at 0.3, "
          f"{r1:.4f} at 1 ({r1 / max(r3, 1e-9):.1f}x)")
    noise = (np.random.RandomState(1).uniform(-0.5, 0.5, 2 * SR) * (np.arange(2 * SR) < 0.1 * SR)).astype(np.float32)
    inp = OUT + "/in_burst.wav"
    N.write_wav(inp, [noise, noise])
    inres = r"""
~add.(0.0, [\s_new, \ck_inres, 1001, 0, 200, \out, 0, \fa, 69 ! 8, \fb, 76 ! 8, \ring, 1.5, \level, 0.5]);
"""
    x = render("inres", inres, 1.5, inp=inp)
    fl, fr = peak_hz(x[:, 0], 0.2, 1.2, 200, 1000), peak_hz(x[:, 1], 0.2, 1.2, 200, 1000)
    check(abs(cents(fl, 440)) < 5 and abs(cents(fr, 659.26)) < 5 and rms(x, 0.2, 1.2) > 1e-3,
          f"input resonators: the input rings A's notes on the left ({fl:.1f} Hz), B's on the right ({fr:.1f} Hz)")
    sane(x, "inres")
    mech = r"""
~add.(0.0, [\s_new, \ck_mech, 901, 1, 0, \out, 18, \side, -1, \fan, 1]);
~add.(0.0, [\s_new, \ck_link, 903, 1, 0, \out, 18]);
~add.(0.0, [\s_new, \ck_out, 999, 1, 0, \vin, 16, \min, 18, \blend, 0.3]);
~add.(0.1, [\n_set, 901, \t_ratchet, 1]);
~add.(0.3, [\n_set, 901, \t_tick, 1, \tock, 0]);
~add.(0.5, [\n_set, 903, \t_knock, 1]);
~add.(0.7, [\n_set, 901, \t_slip, 1]);
~add.(1.0, [\n_set, 901, \rate, 1, \tension, 0.8, \fric, 0.05]);
~add.(2.0, [\n_set, 901, \rate, 0, \fric, 0]);
~add.(2.2, [\n_set, 901, \t_final, 1]);
"""
    x = render("mech", mech, 3.0)
    ev = [rms(x, a, b) for a, b in [(0.1, 0.15), (0.3, 0.4), (0.5, 0.56), (0.7, 0.85), (1.2, 1.9), (2.2, 2.5)]]
    check(all(v > 1e-4 for v in ev), "mechanism: ratchet, tick, gear knock, clutch slip, running gears + fan + scrape, "
          "the last click all sound (" + ", ".join(f"{v:.4f}" for v in ev) + ")")
    check(rms(x[:, 0], 1.2, 1.9) > 1.5 * rms(x[:, 1], 1.2, 1.9), "mechanism A sits on the left")
    check(rms(x, 2.6, 3.0) < 0.2 * ev[4], "mechanism: quiet when still")
    sane(x, "mech")
    loud = r"""
~mc = ~ckMachines[0]; ~mat = ~ckMachMat.(~mc, 0.4);
~add.(0.0, [\s_new, \ck_out, 999, 1, 0, \vin, 16, \min, 18]);
40.do { |i| ~add.(0.0, [\s_new, \ck_tine, 1001 + i, 0, 100, \out, 16, \note, 48 + i, \ratios, ~mat[0], \dks, ~ckDks.(~mat, ~mc, 1), \level, 0.3]);
	~add.(0.01, [\n_setn, 1001 + i, \str, 6] ++ ~ckWeights.(48 + i, 1.5, ~mat, 0)) };
"""
    x = render("loud", loud, 1.0)
    check(float(np.max(np.abs(x))) <= 0.951, f"40 tines struck at once: the limiter holds ({float(np.max(np.abs(x))):.3f})")


# ---- whole machines: the engine run offline, its events into an NRT score --------------------------------------------
MACHINE = r"""
~defaults = IdentityDictionary[\pitch -> 0.6, \start -> 0.5, \size -> 0.62, \density -> 0.5, \overlap -> 0, \window -> 0.4,
	\blend -> 0.3, \pitch_alt -> 0, \start_alt -> 0, \size_alt -> 0, \density_alt -> 0, \overlap_alt -> 0,
	\window_alt -> 0, \blend_alt -> 0];
~defaults.keysValuesDo { |k, v| ~ctl[k] = v };
%(ctl)s
~ckInit.(); ~cMach = %(mi)s; ~ckBuild.(); ~cA[\phi] = %(pa)s; ~cB[\phi] = %(pb)s;
~mc = ~ckMachines[~cMach]; ~mat = ~ckMachMat.(~mc, ~ctl[\window]);
~add.(0.0, [\s_new, \ck_mech, 901, 1, 0, \out, 18, \side, -1, \fan, ~mc[\fan], \kind, if(~mc[\name] == "broken clock", 1, 0)]);
~add.(0.0, [\s_new, \ck_mech, 902, 1, 0, \out, 18, \side, 1, \fan, ~mc[\fan], \kind, if(~mc[\name] == "broken clock", 1, 0)]);
~add.(0.0, [\s_new, \ck_link, 903, 1, 0, \out, 18]);
~add.(0.0, [\s_new, \ck_out, 999, 1, 0, \vin, 16, \min, 18, \caseAmt, ~mc[\caseAmt], \blend, ~ctl[\blend]]);
~nid = 2000; ~tn = IdentityDictionary.new; ~voice = [nil, nil];
~tkey = { |side, note| ((side * 100000) + (note * 100).round).asInteger };
if(~mc[\sound] == \tine, {
	[0, 1].do { |side| ~cWheels[side].do { |wh| wh[\note].do { |nt| var key = ~tkey.(side, nt);
		if(~tn[key].isNil, { ~tn[key] = ~nid; ~nid = ~nid + 1;
			~add.(0.0, [\s_new, \ck_tine, ~tn[key], 0, 100, \out, 16, \note, nt, \ratios, ~mat[0], \dks, ~ckDks.(~mat, ~mc, 1),
				\pan, [-0.55, 0.55][side], \imperf, ~mc[\imperf], \cents0, ~ckHash.(nt * 7, 7) * 35, \level, 0.3 * ~mc[\level]]) }) } } };
});
if(~mc[\sound] == \bird, { [0, 1].do { |side| ~voice[side] = 1100 + side;
	~add.(0.0, [\s_new, \ck_bird, 1100 + side, 0, 200, \out, 16, \pan, [-0.6, 0.6][side], \tone, ~ctl[\window], \level, 0.25 * ~mc[\level]]) } });
if(~mc[\sound] == \wheel, { [0, 1].do { |side| var pos = ~cWheels[side][0][\pos], n = pos.size.max(1), wd = 0.3 / n, prof;
	prof = Array.fill(1024, { |i| var x = i / 1024; pos.sum { |p| var d = (x - p) - (x - p).round; exp((d / wd).squared.neg) } });
	~add.(0.0, [\b_alloc, side, 1024]); ~add.(0.0, [\b_setn, side, 0, 1024] ++ prof);
	~voice[side] = 1100 + side;
	~add.(0.001, [\s_new, \ck_wheel, 1100 + side, 0, 200, \out, 16, \pan, [-0.6, 0.6][side], \buf, side, \holes, n, \tone, ~ctl[\window],
		\notes, ~cWheels[side][0][\note].copy.extend(6, ~cWheels[side][0][\note].last), \level, 0.3 * ~mc[\level]]) } });
if(~mc[\sound] == \clatter, { [0, 1].do { |side| ~voice[side] = 1100 + side;
	~add.(0.0, [\s_new, \ck_clatter, 1100 + side, 0, 200, \out, 16, \pan, [-0.6, 0.6][side], \heavy, 1 - side, \tone, ~ctl[\window],
		\level, ~mc[\level]]) } });
if(~mc[\sound] == \clock, { [0, 1].do { |side| ~voice[side] = 1100 + side;
	~add.(0.0, [\s_new, \ck_clock, 1100 + side, 0, 200, \out, 16, \pan, [-0.6, 0.6][side], \big, 1 - side, \tone, ~ctl[\window],
		\level, ~mc[\level]]) } });
~nstrikes = [0, 0];
~ckFire = { |side, nt, amp, t, kind, sdur| var when = ~cClock - ~ckTickDt + t + ~ckLatency, f0, f1, tr, td;
	~nstrikes[side] = ~nstrikes[side] + 1;
	case
	{ ~mc[\sound] == \tine } { var id = ~tn[~tkey.(side, nt)];
		if(id.notNil, { ~add.(when, [\n_setn, id, \str, 6] ++ ~ckWeights.(nt, amp.clip(0, 1.5), ~mat, 0));
			~add.(when, [\n_set, 901 + side, \t_pin, amp * 0.5, \pinPan, [-0.55, 0.55][side]]) }) }
	{ ~mc[\sound] == \bird } { f0 = nt.midicps;
		#f1, tr, td = [[f0 * 1.5, 0, 0], [f0 / 1.4, 0, 0], [f0, 22 + (6 * kind), 0.07], [f0 * 1.06, 9, 0.03]][kind];
		~add.(when, [\n_set, ~voice[side], \f0, f0, \f1, f1, \sdur, sdur, \trill, tr, \tdepth, td, \t_syl, amp.clip(0, 1.2)]) }
	{ ~mc[\sound] == \clock } { ~ckClockEv.(kind, amp.clip(0, 1.2)).do { |e| ~add.(when + e[0], [\n_set, ~voice[side]] ++ e[1]) } }
	{ ~mc[\sound] == \clatter } { ~ckClatterEv.(kind, amp.clip(0, 1.2)).do { |e| ~add.(when + e[0], [\n_set, ~voice[side]] ++ e[1]) } };
};
~ckMech = { |side, what, v, t, x| var when = ~cClock - ~ckTickDt + t + ~ckLatency, node = if(side < 2, { 901 + side }, { 903 });
	switch(what,
		\ratchet, { ~add.(when, [\n_set, node, \t_ratchet, 1]) },
		\slip, { ~add.(when, [\n_set, node, \t_slip, 1]) },
		\final, { ~add.(when, [\n_set, node, \t_final, 1]) },
		\tick, { ~add.(when, [\n_set, if([\clock, \clatter].includes(~mc[\sound]) and: { side < 2 }, { ~voice[side] }, { node }), \t_tick, v, \tock, x]) },
		\crank, { if(~voice[side].notNil, { ~add.(when, [\n_set, ~voice[side], \t_crank, v, \tdc, x]) }) },
		\knock, { ~add.(when, [\n_set, 903, \t_knock, v]) });
};
~script = [%(script)s];
((%(dur)s - 0.5) / ~ckTickDt).round.asInteger.do { |i|
	var now = i * ~ckTickDt;
	~script.do { |sc| if((sc[0] - now).abs < (~ckTickDt / 2), { sc[1].value }) };
	~ckTick.(~ckTickDt);
	if((i % 2) == 0, {
		[~cA, ~cB].do { |m| var when = ~cClock + ~ckLatency;
			~add.(when, [\n_set, 901 + m[\side], \rate, m[\om], \tension, m[\phi], \fric, m[\fric], \rel, m[\rel],
				\flutter, if(~mc[\sound] == \bird, { m[\press] * m[\om].abs.min(1) }, { 0 })]);
			if(~voice[m[\side]].notNil and: { ~mc[\sound] == \clatter }, { ~add.(when, [\n_set, ~voice[m[\side]], \rate, m[\om]]) });
			if(~voice[m[\side]].notNil and: { ~mc[\sound] != \clock } and: { ~mc[\sound] != \clatter }, { ~add.(when, if(~mc[\sound] == \bird, { [\n_set, ~voice[m[\side]], \press, m[\press]] },
				{ [\n_set, ~voice[m[\side]], \rps, m[\om] * ~ckFlyStep, \fric, m[\fric]] })) });
		};
		~add.(~cClock + ~ckLatency, [\n_set, 903, \slip, ~cLink[\slip] * ~ckK.(~ctl[\overlap])]);
	});
};
("CKMACH strikes " ++ ~nstrikes ++ " end " ++ [~cA[\state], ~cB[\state]]).postln;
"""


LEVELS = {}


def sc_machines():
    print("[machines]")
    names = ["music_box", "clock_tower", "broken_clock", "birds", "tin_automaton", "flywheel", "clocks", "clatter"]
    for mi, nm in enumerate(names):
        # both wound, winding at 1 s, coupling (elastic) from 6 s, a new character at 9 s
        script = ("[1.0, { ~cStepsA = 40; ~cStepsB = 40 }], [6.0, { ~ctl[\\overlap] = 0.5 }], "
                  "[9.0, { ~ctl[\\overlap_alt] = 0.4 }]")
        ev = MACHINE.replace("%(ctl)s", "").replace("%(mi)s", str(mi)).replace("%(pa)s", "0.5").replace("%(pb)s", "0.6") \
            .replace("%(script)s", script).replace("%(dur)s", "12.0")
        x = render("full_" + nm, ev, 12.0)
        # loudness: the 99th percentile of 10 ms frames' rms (fair to sparse clicks as well as ringing tines)
        seg = x[int(0.5 * SR):int(11.5 * SR)]
        fr = np.sqrt((seg[:len(seg) // 480 * 480].reshape(-1, 480, seg.shape[1]) ** 2).mean(axis=(1, 2)))
        r = float(np.percentile(fr, 99))
        LEVELS[nm] = r
        check(0.08 < r < 0.5, f"{nm}: plays at a sensible level (loudness {r:.4f}, rms {rms(x, 0.5, 11.5):.4f})")
        sane(x, "full_" + nm)
        # A alone, nearly run down: on the left, then quiet
        pa = {"clock_tower": "0.03", "tin_automaton": "0.07", "music_box": "0.045", "clocks": "0.05", "clatter": "0.06"}.get(nm, "0.1")
        ev = MACHINE.replace("%(ctl)s", "").replace("%(mi)s", str(mi)).replace("%(pa)s", pa).replace("%(pb)s", "0") \
            .replace("%(script)s", "").replace("%(dur)s", "16.0")
        x = render("aonly_" + nm, ev, 16.0)
        lft, rgt = rms(x[:, 0], 0.3, 6), rms(x[:, 1], 0.3, 6)
        check(lft > 1.5 * rgt, f"{nm}: A alone sits on the left (L {lft:.4f}, R {rgt:.4f})")
        loud = max(rms(x, t, t + 2) for t in np.arange(0, 12, 0.5))
        end = rms(x, 14, 16)
        lim = {"clock_tower": 0.6, "flywheel": 0.9}.get(nm, 0.25)      # the flywheel coasts on by design
        check(end < lim * loud, f"{nm}: run down, the end quieter ({end:.4f} vs its loudest {loud:.4f})")
    lv = [LEVELS[n] for n in names]
    check(max(lv) / min(lv) < 3, "the eight machines within ~10 dB of each other: " + ", ".join(f"{n} {v:.3f}" for n, v in LEVELS.items()))


# ---- live: the firmware's OSC sender -> sclang -> scsynth (muted) ----------------------------------------------------
WRAP = r"""(
Server.local.options.numInputBusChannels = 2;
Server.local.options.numOutputBusChannels = 2;
Server.local.options.maxLogins = 4;
Server.local.options.memSize = 16 * 8192;
s = Server.default;
s.volume.mute;                                      // silent on the PC's speakers (the owner, 2026-12-27)
("NEBTEST port " ++ thisProcess.openUDPPort(3000)).postln;
~ckLog = true;
OSCdef(\nebtest_mark, { |msg| ("NEBTEST mark " ++ msg[1]).postln }, '/nebtest/mark', recvPort: 3000);
OSCdef(\nebtest_state, { ("NEBTEST state " ++ ~cA[\phi].round(0.0001) ++ " " ++ ~cB[\phi].round(0.0001) ++ " " ++ ~cMach
    ++ " " ++ ~cSet ++ " " ++ ~cSeed).postln }, '/nebtest/state', recvPort: 3000);
OSCdef(\nebtest_cpu, { ("NEBTEST cpu " ++ s.avgCPU.round(0.1) ++ " peak " ++ s.peakCPU.round(0.1) ++ " tines awake "
    ++ ~tPaused.values.count { |p| p == false } ++ " of " ++ ~tNode.size).postln }, '/nebtest/cpu', recvPort: 3000);
"%s".load;
)
"""


def sc_buttons():
    print("[buttons]")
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
    while time.time() < end and not any("22_sc_clockwork running" in ln for ln in lines):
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

    def steps(name, total, chunk=4, gap=0.006):
        for _ in range(abs(total) // chunk):
            send(name, chunk if total > 0 else -chunk)
            time.sleep(gap)

    def state():
        time.sleep(0.15)
        ctl("state")
        time.sleep(0.15)
    try:
        for n, v in [("record", 0), ("source", 0), ("freeze", 0), ("filestate", 0), ("start", 0.5), ("size", 0.62),
                     ("density", 0.5), ("blend", 0.3), ("overlap", 0), ("window", 0.4), ("pitch", 0.6)]:
            send(n, v)
        steps("speedsteps", 40)                 # in the first second: ignored
        time.sleep(1.3)
        mark()                                  # 1: plays at load, both sides
        time.sleep(2.5)
        state()                                 # state 1
        mark()                                  # 2: winding
        steps("speedsteps", 60)
        steps("pitchsteps", 30)
        state()                                 # state 2: A +0.2, B +0.1
        tap("recordgate", 0.05, 0.1)
        tap("filegate", 0.05, 0.1)
        state()                                 # state 3: +0.08 each
        send("pitch", 0.7)                      # the jack (V/oct): a whole step up, nothing wound
        time.sleep(0.3)
        state()                                 # state 4: unchanged
        send("pitch", 0.6)
        send("record", 1)                       # new patterns
        time.sleep(0.4)
        send("freeze", 1)
        time.sleep(0.3)
        mark()                                  # 3: frozen
        time.sleep(1.2)
        mark()                                  # 4: unfrozen
        send("freeze", 0)
        time.sleep(0.8)
        tap("reset")
        for _ in range(8):                      # every machine, back to the music box
            tap("filestate", 0.15, 1.6)
        tap("filestate", 1.4, 0.5)              # held: the next note set
        send("source", 1)
        time.sleep(0.6)
        send("source", 0)
        time.sleep(0.3)
        steps("speedsteps", 300)
        steps("pitchsteps", 300)
        send("density", 1.0)
        send("overlap", 0.6)
        send("overlap_alt", 0.4)
        send("window", 0.8)
        time.sleep(4.0)
        ctl("cpu")
        time.sleep(0.3)
    finally:
        sock.close()
        p.kill()
        subprocess.run(["taskkill", "/F", "/IM", "scsynth.exe"], capture_output=True)
        th.join(2)
        os.remove(w)
        os.makedirs(OUT, exist_ok=True)
        open(OUT + "/buttons.log", "w").write("\n".join(lines))
    errs = [ln for ln in lines if "ERROR" in ln]
    check(not errs, f"no sclang errors ({errs[:2]})")
    seg_strikes, cur = {}, 0
    for ln in lines:
        m = re.match(r"NEBTEST mark (\d+)", ln)
        if m:
            cur = int(m.group(1))
        elif ln.startswith("CKLOG strike"):
            seg_strikes.setdefault(cur, []).append(ln.split()[2])
    a1 = seg_strikes.get(1, [])
    check(a1.count("A") > 3 and a1.count("B") > 3, f"plays at load, both sides ({a1.count('A')} A, {a1.count('B')} B strikes)")
    st = [[float(v) for v in ln.split()[2:4]] for ln in lines if ln.startswith("NEBTEST state")]
    if len(st) >= 4:
        da, db = st[1][0] - st[0][0], st[1][1] - st[0][1]
        ga, gb = st[2][0] - st[1][0], st[2][1] - st[1][1]
        check(abs(da - 0.2) < 0.02 and abs(db - 0.1) < 0.02, f"Speed winds A (+{da:.3f} for 60 steps), Pitch winds B (+{db:.3f} for 30)")
        check(abs(ga - 0.08) < 0.015 and abs(gb - 0.08) < 0.015, f"a gate on the Record jack winds A (+{ga:.3f}), on the File jack B (+{gb:.3f})")
        check(st[3][1] <= st[2][1] + 0.002, "the pitch value (the V/oct jack) winds nothing")
    else:
        check(False, f"state readings missing ({st})")
    check(len(seg_strikes.get(3, [])) == 0, f"Freeze: silent ({len(seg_strikes.get(3, []))} strikes)")
    ev = [ln for ln in lines if ln.startswith("sc_clockwork ") and " A " not in ln and " B " not in ln
          and not ln.startswith("sc_clockwork A") and not ln.startswith("sc_clockwork B") and "pitchsteps" not in ln and " wound " not in ln]
    want = ["sc_clockwork machine 1 music box, note set 1 pentatonic", "sc_clockwork new patterns 2", "sc_clockwork freeze on",
            "sc_clockwork freeze off", "sc_clockwork reset", "sc_clockwork machine 2 clock tower",
            "sc_clockwork machine 3 broken clock", "sc_clockwork machine 4 mechanical birds",
            "sc_clockwork machine 5 tin automaton", "sc_clockwork machine 6 flywheel", "sc_clockwork machine 7 clocks", "sc_clockwork machine 8 clatter",
            "sc_clockwork machine 1 music box",
            "sc_clockwork note set 2 major", "sc_clockwork input on", "sc_clockwork input off"]
    check(ev == want, "Record = new patterns, Freeze, Reset, File tap through all eight machines, held = the next note "
                      "set, Source = input:\n       %s" % ev)
    cpu = [ln for ln in lines if ln.startswith("NEBTEST cpu")]
    m = re.search(r"tines awake (\d+) of (\d+)", cpu[0]) if cpu else None
    check(m is not None and int(m.group(1)) <= 14 + 3, "the cap keeps at most ~14 tines ringing: " + (m.group(0) if m else "no reading"))
    print("  info " + (cpu[0] if cpu else "no CPU reading") + " (scsynth on the PC, %)")
    return lines


if __name__ == "__main__":
    want = sys.argv[1:] or ["syntax", "logic", "nrt", "machines", "buttons"]
    for w_ in want:
        globals()["sc_" + w_]()
    print(f"\n{len(FAILS)} failure(s)" + ("".join("\n  " + f for f in FAILS) if FAILS else ""))
    sys.exit(1 if FAILS else 0)
