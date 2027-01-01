#!/usr/bin/env python3
"""Tests of sc/31_sc_weather.scd (Weather: wind, rain, sea and thunder from noise; docs/WEATHER.md) in SuperCollider
3.10.4.

  python tools/sc_weather_tests.py [logic nrt module live calib]

  logic   in sclang (no server): Speed's steps (40 detents, faster spun, the ends), the fallback to Speed's position,
          File's scenes and the 5 s crossfade, the alt layer levels (pickup, the next scene, the alt reset), howl /
          width / tune, Reset's event per scene, Record's wander and fronts (bounded, settling when off), Freeze
          (nothing changes, waves keep their size), the waves' period (Density), thunder's rate, the howl's tuning,
          pausing the silent layers, the latches
  nrt     scores built by the patch's own ~wxHandle / ~wxTick, rendered by the PC's scsynth: the wind grows and
          brightens with Speed, the howl is in tune and follows Pitch, rain's Density (big drops .. fine) and its
          surfaces, the waves' timing and the big wave, thunder (close = a crack, far = a dark roll), indoors, distance,
          the input out in the weather, no clicks at a scene change, Freeze holds the gusts, levels, stress
  module  the storm and stress scores through the module's own scsynth (armhf) under qemu
  live    the patch in the PC's sclang (server muted): boots, every control handled, the log, the CPU
  calib   each layer alone at intensity 0.5 (rms): for setting the patch's gains
Renders and logs go to firmware/dist/sc_weather/.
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

PATCH = os.path.join(ROOT, "sc", "31_sc_weather.scd").replace("\\", "/")
OUT = os.path.join(ROOT, "firmware", "dist", "sc_weather").replace("\\", "/")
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


def run_sclang(name, script, timeout=600):
    os.makedirs(OUT, exist_ok=True)
    path = f"{OUT}/{name}.scd"
    open(path, "w").write(script.replace("%(patch)s", PATCH).replace("%(outwsl)s", wsl_path(OUT)).replace("%(out)s", OUT))
    code, out = sctest.sclang(path, timeout)
    open(f"{OUT}/{name}.log", "w").write(out)
    for ln in out.splitlines():
        if ln.startswith("WXTEST ok") or ln.startswith("WXTEST FAIL"):
            check(ln.startswith("WXTEST ok"), ln[12:])
    errs = [ln for ln in out.splitlines() if "ERROR" in ln]
    check("WXTEST done" in out and not errs, f"{name}: the script ran to the end ({errs[:2]})")
    if errs or "WXTEST done" not in out:
        print(out[-3000:])
    return out


# ---- logic ---------------------------------------------------------------------------------------------------------
LOGIC = r"""(
~nrtTest = true;
~wxQuiet = true;
"%(patch)s".load;
~t = { |ok, what, v| ("WXTEST " ++ if(ok, "ok   ", "FAIL ") ++ what ++ " (" ++ v ++ ")").postln };
~near = { |a, b, e = 1e-6| (a - b).abs < e };
~sent = [];
~wxSend = { |m| ~sent = ~sent.add(m) };
~fresh = { |now = 0| ~wxReset.(now); ~wxStart.value; ~sent = [] };
// run the weather from t0 to t1 (50 Hz ticks); returns nothing
// an alt knob moved from noon to v in steps of 0.02 a pass (a jump over 0.2 within a stream is the alt reset)
~alt = { |name, v, t| var n = ((v - 0.5).abs / 0.02).ceil.max(1);
	(0..n).do { |i| ~wxHandle.(name, 0.5 + ((v - 0.5) * i / n), t + (i * 0.0053)) } };
~run = { |t0, t1| var t = t0; while({ t < (t1 - 1e-9) }, { ~wxTick.(t); t = t + 0.02 }) };
thisThread.randSeed = 11;

// load
~fresh.(0);
~t.(~wxState[\scene] == 0 and: { ~wxMix.(5) == [1.0, 0, 0, 0] } and: { ~wxState[\int] == 0.4 }, "at load: WIND, the wind alone, intensity 0.4",
	[~wxState[\scene], ~wxMix.(5), ~wxState[\int]]);

// Speed's steps
~fresh.(0);
4.do { |i| ~wxHandle.(\speedsteps, 1, 2 + (i * 0.02)); ~wxHandle.(\speedsteps, 0, 2.01 + (i * 0.02)) };
~t.(~near.(~wxState[\int], 0.425), "one detent turned slowly (4 raw steps): +0.025 (40 detents calm .. full)", ~wxState[\int]);
~wxState[\int] = 0; 160.do { |i| ~wxHandle.(\speedsteps, 1, 3 + (i * 0.01)) };
~t.(~near.(~wxState[\int], 1.0), "  160 raw steps from calm: full", ~wxState[\int]);
~wxHandle.(\speedsteps, 4, 5);
~t.(~wxState[\int] == 1, "  and it stops at the top", ~wxState[\int]);
~wxState[\int] = 0.5; ~wxHandle.(\speedsteps, 3, 6);
~t.(~near.(~wxState[\int], 0.5 + (3 * 2 / 160)), "  spun fast (3 raw steps a pass): each counts twice", ~wxState[\int]);
~wxState[\int] = 0.02; ~wxHandle.(\speedsteps, -4, 7);
~t.(~wxState[\int] == 0, "  anticlockwise stops at calm", ~wxState[\int]);

// the fallback without steps: Speed's position, after 2 s
~fresh.(0);
~wxHandle.(\speed, 0.8, 0.5); ~wxTick.(1.5);
~t.(~wxState[\int] == 0.4, "no speedsteps: Speed's position not used in the first 2 s", ~wxState[\int]);
~wxTick.(2.5);
~t.(~wxState[\int] == 0.8, "  then intensity = Speed's position", ~wxState[\int]);
~fresh.(0);
~wxHandle.(\speedsteps, 0, 0.5); ~wxHandle.(\speed, 0.8, 0.5); ~wxTick.(2.5);
~t.(~wxState[\int] == 0.4, "  with speedsteps arriving (even zeros): the position is ignored", ~wxState[\int]);

// File: scenes, the crossfade
~fresh.(0);
~wxHandle.(\filestate, 1, 0.5); ~wxHandle.(\filestate, 0, 0.6);
~t.(~wxState[\scene] == 0, "File in the first second: nothing (stored states arriving)", ~wxState[\scene]);
~wxHandle.(\filestate, 1, 2); ~wxHandle.(\filestate, 0, 2.1);
~t.(~wxState[\scene] == 1, "a File tap: RAIN", ~wxState[\scene]);
~t.(~wxMix.(2) == [1.0, 0, 0, 0], "  crossfading from the wind alone", ~wxMix.(2));
~m = ~wxMix.(4.5);
~t.(~near.(~m[1], 0.5) and: { ~near.(~m[0], 0.675) }, "  halfway at 2.5 s", ~m);
~t.(~wxMix.(7.01) == [0.35, 1.0, 0, 0], "  RAIN's mix after 5 s", ~wxMix.(7.01));
[3, 4, 5].do { |i| ~wxHandle.(\filestate, 1, 8 + i); ~wxHandle.(\filestate, 0, 8.1 + i) };
~t.(~wxState[\scene] == 0, "  SEA, STORM, then WIND again", ~wxState[\scene]);

// the alt layer levels
~fresh.(0);
~wxHandle.(\size_alt, 0.9, 2.0); ~wxHandle.(\size_alt, 0.905, 2.005);
~t.(~wxMix.(3)[1] == 0, "alt Size arriving at 0.9 (another patch's value): no rain until it moves", ~wxMix.(3));
~wxHandle.(\size_alt, 0.95, 2.01);
~t.(~wxMix.(3)[1] == 0.95, "  moved: rain on the wind (level 0.95)", ~wxMix.(3));
~wxHandle.(\start_alt, 0.5, 2.0); ~wxHandle.(\start_alt, 0.3, 2.01);
~t.(~wxMix.(3)[0] == 0.3, "  alt Start: the wind's level", ~wxMix.(3));
~wxHandle.(\density_alt, 0.5, 2.0); ~wxHandle.(\density_alt, 0.6, 2.01);
~wxHandle.(\overlap_alt, 0.5, 2.0); ~wxHandle.(\overlap_alt, 0.7, 2.01);
~t.(~wxMix.(3) == [0.3, 0.95, 0.6, 0.7], "  alt Density / Overlap: the sea's, thunder's", ~wxMix.(3));
~wxHandle.(\size_alt, 0.9, 3.0); ~wxHandle.(\size_alt, 0.5, 3.005);
~t.(~wxMix.(4)[1] == 0, "  the alt reset (a jump within a stream): the scene's mix again", ~wxMix.(4));
~wxHandle.(\filestate, 1, 5); ~wxHandle.(\filestate, 0, 5.1);
~t.(~wxState[\over] == [nil, nil, nil, nil] and: { ~wxMix.(10.1) == [0.35, 1.0, 0, 0] }, "  the next scene: its own mix (the overrides end)", ~wxMix.(10.1));
~fresh.(0);
~alt.(\window_alt, 0.9, 2.0);
~alt.(\blend_alt, 0.0, 2.0);
~wxHandle.(\pitch_alt, 0.3, 2.0); ~wxHandle.(\pitch_alt, 0.4, 2.01);
~p = ~wxPlan.(3, ~wxMix.(3));
~t.(~p[\howl] == 0.9 and: { ~p[\width] == 0 } and: { ~near.(~p[\root], 130.8128 * (2 ** (0.4 / 12)), 1e-3) },
	"alt Window = howl, alt Blend = width (anticlockwise mono), alt Pitch = tune", [~p[\howl], ~p[\width], ~p[\root]]);
~t.(~near.(~wxWidth.(0.5), 1) and: { ~near.(~wxWidth.(1), 1.6) } and: { ~wxState.copy.put(\x, 0).notNil }, "width: noon = as recorded, clockwise 1.6", [~wxWidth.(0.5), ~wxWidth.(1)]);

// the howl's root
~t.(~near.(~wxRoot.(0.6), 130.8128, 1e-3) and: { ~near.(~wxRoot.(0.6 + (7 / 60)), 195.998, 1e-2) }
	and: { ~near.(~wxRoot.(0.8), 261.626, 1e-2) } and: { ~near.(~wxRoot.(0.4), 65.406, 1e-2) },
	"Pitch: C3 at the click, +7 semitones = G, an octave up / down", [~wxRoot.(0.6), ~wxRoot.(0.6 + (7 / 60)), ~wxRoot.(0.8), ~wxRoot.(0.4)]);
~t.(~near.(~wxRoot.(1.0), 261.626, 1e-2) and: { ~near.(~wxRoot.(0.2), 65.406, 1e-2) } and: { ~near.(~wxRoot.(0.6 + (1 / 60)), 138.59, 1e-2) },
	"  folded into 65 .. 520 Hz (two octaves up = C4, down = C2), in semitones", [~wxRoot.(1.0), ~wxRoot.(0.2), ~wxRoot.(0.6 + (1 / 60))]);
~t.(~near.(~wxRoot.(0.6 + (0.4 / 60)), 130.8128, 1e-3), "  a jack a little off a semitone: the semitone", ~wxRoot.(0.6 + (0.4 / 60)));

// Reset: the scene's event
~ev = { |scene| var e; ~fresh.(0); ~wxState[\scene] = scene; ~wxState[\from] = ~wxScenes[scene][\mix].copy;
	~wxState[\to] = ~wxScenes[scene][\mix].copy; ~wxHandle.(\reset, 1, 2); e = ~wxState[\pend]; ~wxHandle.(\reset, 0, 2.01); e };
~e = ~ev.(0);
~t.(~e == [[\sky, \t_blast, 1]], "Reset in WIND: a blast", ~e);
~e = ~ev.(1);
~t.(~e == [[\sky, \t_burst, 1]], "Reset in RAIN: a cloudburst", ~e);
~e = ~ev.(2);
~t.(~e.size == 1 and: { ~e[0][0] == \sea } and: { ~e[0][2] > (1.6 * (0.1 + (0.9 * 0.4))) }, "Reset in SEA: a big wave (1.6 times a usual one or more)", ~e);
~e = ~ev.(3);
~t.(~e.size == 1 and: { ~e[0][0] == \thunder } and: { ~e[0][2] < 0.25 }, "Reset in STORM: thunder close by", ~e);
~fresh.(0); ~wxState[\scene] = 2; ~wxState[\over] = [nil, nil, 0, nil]; ~wxHandle.(\reset, 1, 2);
~t.(~wxState[\pend] == [], "  SEA with the sea turned down: nothing", ~wxState[\pend]);
~fresh.(0); ~wxHandle.(\reset, 1, 0.5);
~t.(~wxState[\pend] == [], "  nothing in the first second", ~wxState[\pend]);

// the latches
~fresh.(0);
~wxHandle.(\record, 1, 0.1); ~wxHandle.(\freeze, 1, 0.1); ~wxHandle.(\source, 1, 0.1);
~t.(~wxState[\rec] == 1 and: { ~wxState[\frz] == 1 } and: { ~wxState[\ind] == 1 }, "Record / Freeze / Source lit = change / hold / indoors", [~wxState[\rec], ~wxState[\frz], ~wxState[\ind]]);

// Record: the wander, fronts; off settles
~fresh.(0);
~wxHandle.(\record, 1, 0.1);
~ws = []; ~fr = 0;
~t0 = 0; 30000.do { |k| var t = k * 0.02; ~sent = []; ~wxTick.(t); if(k % 50 == 0, { ~ws = ~ws.add(~wxState[\wI]) }); ~fr = ~fr.max(~wxState[\front]) };
~sd = (~ws.collect(_.squared).mean - ~ws.mean.squared).sqrt;
~t.(~sd > 0.06 and: { ~ws.every { |w| w.abs <= 0.4 } }, "Record lit: intensity wanders (10 minutes: sd %, within +-0.4)".format(~sd.round(0.01)), ~ws.maxItem(_.abs));
~t.(~fr > 0.15, "  a front passes (peak %)".format(~fr.round(0.01)), ~fr);
~t.(~wxState[\drift].any { |d| d.abs > 0.02 }, "  the layers' shares drift", ~wxState[\drift]);
~wxHandle.(\record, 0, 600);
~run.(600, 640);
~t.(~wxState[\wI].abs < 0.01 and: { ~wxState[\front] < 0.01 } and: { ~wxState[\drift].every { |d| d.abs < 0.01 } }, "  Record off: it settles back in 40 s", [~wxState[\wI], ~wxState[\front]]);

// Freeze: nothing changes
~fresh.(0);
~wxHandle.(\record, 1, 0.1);
~run.(0, 100);
~wxHandle.(\freeze, 1, 100);
~a = [~wxState[\wI], ~wxState[\front], ~wxState[\drift].copy];
~run.(100, 160);
~t.(~a == [~wxState[\wI], ~wxState[\front], ~wxState[\drift]], "Freeze with Record lit: the wander stops where it is", ~a);
~wxHandle.(\record, 0, 160); ~run.(160, 200);
~t.(~a[0] == ~wxState[\wI], "  and Record off doesn't settle it while held", ~wxState[\wI]);

// the waves: the period (Density), Freeze keeps the size
~waves = { |d, frz = 0| var n0, sizes = [], t = 0; ~fresh.(0); ~wxState[\scene] = 2; ~wxState[\from] = [0.4, 0, 1, 0]; ~wxState[\to] = [0.4, 0, 1, 0];
	~wxState[\density] = d; ~wxState[\frz] = frz; n0 = ~wxState[\waves];
	while({ t < 400 }, { ~sent = []; ~wxTick.(t); ~sent.do { |m| if(m[1] == 1003 and: { m.includes(\t_w0) or: { m.includes(\t_w1) } }, { sizes = sizes.add(m[3]) }) }; t = t + 0.02 });
	sizes };
~s0 = ~waves.(0); ~s1 = ~waves.(1);
~t.((~s0.size - (400 / 14)).abs < 6 and: { (~s1.size - (400 / 3.5)).abs < 15 }, "SEA: a wave every 14 s (Density anticlockwise) .. 3.5 s (clockwise)", [~s0.size, ~s1.size]);
~t.(~s1.asSet.size > 10, "  their sizes vary (Overlap at noon)", ~s1.asSet.size);
~sf = ~waves.(0.5, 1);
~t.(~sf.asSet.size == 1 and: { ~sf.size > 20 }, "  Freeze: the waves keep coming at one size", [~sf.size, ~sf.asSet.size]);
~fresh.(0); ~run.(0, 100);
~t.(~wxState[\waves] == 0 and: { ~wxState[\thunders] == 0 }, "  WIND: no waves, no thunder", [~wxState[\waves], ~wxState[\thunders]]);

// thunder: STORM at intensity 0.5: about one every 18 s, never closer than 4 s
~fresh.(0); ~wxState[\scene] = 3; ~wxState[\from] = [0.9, 0.9, 0.7, 1]; ~wxState[\to] = [0.9, 0.9, 0.7, 1]; ~wxState[\int] = 0.5;
~tt = []; ~t0 = 0; 30000.do { |k| var t = k * 0.02; ~sent = []; ~wxTick.(t); ~sent.do { |m| if(m[1] == 1004 and: { m.includes(\t_t0) or: { m.includes(\t_t1) } }, { ~tt = ~tt.add(t) }) } };
~gaps = ~tt.differentiate.drop(1);
~t.(~tt.size > 15 and: { ~tt.size < 60 } and: { ~gaps.minItem >= 3.99 }, "STORM: thunder %  times in 10 minutes, at least 4 s apart".format(~tt.size), ~gaps.minItem);

// pausing the silent layers; events never reach a paused synth
~fresh.(0);
~run.(0, 1.5);
~r = ~sent.select { |m| m[0] == \n_run };
~t.(~r.collect { |m| [m[1], m[2]] }.asSet == [[1002, 0], [1003, 0], [1004, 0], [1005, 0]].asSet,
	"WIND: rain, sea, thunder and the input paused after a second", ~r);
~sent = [];
~wxHandle.(\filestate, 1, 2); ~wxHandle.(\filestate, 0, 2.1);
~run.(1.5, 2.2);
~t.(~sent.any { |m| m == [\n_run, 1002, 1] }, "  File (RAIN): rain runs at once", ~sent.select { |m| m[0] == \n_run });
~fresh.(0); ~wxState[\scene] = 2; ~wxState[\from] = [0.4, 0, 1, 0]; ~wxState[\to] = [0.4, 0, 1, 0];
~run.(0, 3);
~i = ~sent.detectIndex { |m| m[0] == \n_set and: { m[1] == 1003 } and: { m.includes(\t_w0) } };
~t.(~i.notNil and: { ~sent[..~i].any { |m| m[0] == \n_run and: { m[1] == 1003 } }.not }, "  SEA: the sea never paused, its first wave sent", ~i);

// the plan
~fresh.(0);
~wxHandle.(\speedcv, 0.5, 2); ~wxHandle.(\blend, 0.7, 2); ~wxHandle.(\start, 0.9, 2);
~p = ~wxPlan.(3, ~wxMix.(3));
~t.(~p[\cv] == 0.5 and: { ~p[\blend] == 0.7 } and: { ~p[\far] == 0.9 } and: { ~p[\int] == 0.4 }, "the Speed jack, Blend, Start reach the synths", ~p);
"WXTEST done".postln;
0.exit;
)
"""


def sc_logic():
    print("[logic]")
    run_sclang("logic", LOGIC)


# ---- NRT -----------------------------------------------------------------------------------------------------------
# test-only events: [t, \st, [key, value]] sets the state; [t, \scene, n] = that scene at once (no crossfade);
# [t, \over, [k, v]] = layer k's level
SCORE_HEAD = r"""(
~nrtTest = true;
~wxQuiet = true;
"%(patch)s".load;
~defdir = "%(out)s/defs";
File.mkdir(~defdir);
~wxDefs.value.do { |d| d.writeDefFile(~defdir) };
~score = { |name, events, dur, init, seed = 1|
	var rows = [[0.0, [\d_load, ~defdir +/+ "*.scsyndef"]]], ei = 0, k = 0, apply;
	~tNow = 0.0;
	~wxSend = { |m| k = k + 1; rows = rows.add([~tNow + 0.001 + (k * 1e-6), m]) };
	~wxCtx = (sky: 1000, wind: 1001, rain: 1002, sea: 1003, thunder: 1004, in: 1005, out: 1006, skyb: 100, mix: 4, inb: 6);
	thisThread.randSeed = seed;
	~wxReset.(-10);
	apply = { |e|
		switch(e[1],
			\st, { ~wxState[e[2][0]] = e[2][1] },
			\scene, { ~wxState[\scene] = e[2]; ~wxState[\from] = ~wxScenes[e[2]][\mix].copy; ~wxState[\to] = ~wxScenes[e[2]][\mix].copy;
				~wxState[\tX] = -100 },
			\over, { ~wxState[\over][e[2][0]] = e[2][1] },
			\thunder, { ~wxThunder.(e[0], e[2]) },
			{ ~wxHandle.(e[1], e[2], e[0]) })
	};
	(init ? []).do { |e| apply.([-10] ++ e) };
	~wxStart.(seed);
	events = events.sort { |a, b| a[0] <= b[0] };
	(0, 0.02 .. dur - 0.02).do { |t|
		~tNow = t; k = 0;
		while({ ei < events.size and: { events[ei][0] <= (t + 1e-9) } }, { apply.(events[ei]); ei = ei + 1 });
		~wxTick.(t);
	};
	rows = rows.add([dur, [\c_set, 0, 0]]);
	Score(rows).sort.writeOSCFile("%(out)s/" ++ name ++ ".osc");
	rows[0] = [0.0, [\d_load, "%(outwsl)s/defs/*.scsyndef"]];
	Score(rows).sort.writeOSCFile("%(out)s/" ++ name ++ "_m.osc");
	("WXTEST score " ++ name).postln;
};
// the layers alone: wind, rain, sea, thunder
~solo = { |k| 4.collect { |j| [\over, [j, if(j == k, 1, 0)]] } };
~press = { |name, t, len = 0.1| [[t, name, 1], [t + len, name, 0]] };
"""

CALIB = SCORE_HEAD + r"""
[\wind, \rain, \sea].do { |nm, k| ~score.(("c_" ++ nm).asSymbol, [], 30, [[\scene, 3], [\st, [\int, 0.5]]] ++ ~solo.(k)) };
~score.(\c_thunder, ~press.(\reset, 2) ++ ~press.(\reset, 12), 22, [[\scene, 3], [\st, [\int, 0.5]], [\st, [\start, 0]]] ++ ~solo.(3));
~score.(\c_windhi, [], 20, [[\scene, 0], [\st, [\int, 0.9]], [\st, [\howl, 1]]]);
~score.(\c_windlo, [], 20, [[\scene, 0], [\st, [\int, 0.1]]]);
[0, 1, 2, 3].do { |s| ~score.(("c_surf" ++ s).asSymbol, [], 12, [[\scene, 1], [\st, [\int, 0.6]], [\st, [\window, s / 3]]] ++ ~solo.(1)) };
"WXTEST done".postln;
0.exit;
)
"""


def scsynth_render(name, inp=None, dur=None):
    osc, wav = f"{OUT}/{name}.osc", f"{OUT}/{name}.wav"
    if inp is None:
        inp = f"{OUT}/silence_in.wav"
        if not os.path.exists(inp):
            N.write_wav(inp, [np.zeros(SR * 2, np.float32), np.zeros(SR * 2, np.float32)])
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


def module_render(name, inp=None):
    osc, wav = f"{OUT}/{name}_m.osc", f"{OUT}/{name}_module.wav"
    inp = inp or f"{OUT}/silence_in.wav"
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
    x = np.asarray(x, dtype=np.float64)
    return float(np.sqrt(np.mean(x ** 2))) if x.size else 0.0


def db(x):
    return 20 * np.log10(x + 1e-12)


def mono(x):
    return x.mean(axis=1) if x.ndim == 2 else x


def centroid(x):
    m = mono(x)
    S = np.abs(np.fft.rfft(m * np.hanning(len(m)))) ** 2
    f = np.fft.rfftfreq(len(m), 1 / SR)
    return float(np.sum(f * S) / (np.sum(S) + 1e-20))


def band_power(x, lo, hi):
    m = mono(x)
    S = np.abs(np.fft.rfft(m * np.hanning(len(m)))) ** 2
    f = np.fft.rfftfreq(len(m), 1 / SR)
    return float(np.sum(S[(f >= lo) & (f < hi)]))


def env_db(x, hop=0.1):
    m = mono(x)
    h = int(hop * SR)
    return np.array([db(rms(m[i:i + h])) for i in range(0, len(m) - h, h)])


def crest(x, frame=0.5):
    """the median over frames of peak / rms: sparse big drops = high, a fine wash = low"""
    m = mono(x)
    F = int(frame * SR)
    v = [np.max(np.abs(m[i:i + F])) / (rms(m[i:i + F]) + 1e-12) for i in range(0, len(m) - F, F)]
    return float(np.median(v))


SCORES = SCORE_HEAD + r"""
~w = [[\scene, 0]];
~score.(\w_lo, [], 12, ~w ++ [[\st, [\int, 0.15]]]);
~score.(\w_hi, [], 12, ~w ++ [[\st, [\int, 0.85]]]);
// the howl: full, a strong wind, steady (no gusts); then the Pitch jack +7 semitones
~score.(\howl, [], 14, ~w ++ [[\st, [\int, 0.8]], [\st, [\howl, 1]], [\st, [\overlap, 0]]]);
~score.(\howl7, [], 14, ~w ++ [[\st, [\int, 0.8]], [\st, [\howl, 1]], [\st, [\overlap, 0]], [\pitch, 0.6 + (7 / 60)]]);
// rain alone: big sparse drops vs fine dense rain; the four surfaces
~score.(\r_d0, [], 12, [[\scene, 1], [\st, [\int, 0.7]], [\st, [\density, 0]]] ++ ~solo.(1));
~score.(\r_d1, [], 12, [[\scene, 1], [\st, [\int, 0.7]], [\st, [\density, 1]]] ++ ~solo.(1));
4.do { |s| ~score.(("r_s" ++ s).asSymbol, [], 10, [[\scene, 1], [\st, [\int, 0.6]], [\st, [\window, s / 3]]] ++ ~solo.(1)) };
// the sea alone: a wave every 7 s (Density noon), a big wave (Reset) at 32 s
~score.(\sea, ~press.(\reset, 32), 42, [[\scene, 2], [\st, [\int, 0.5]], [\st, [\overlap, 0.3]]] ++ ~solo.(2), 5);
// thunder alone: Reset (close) at 3 s; far thunder at 3 s
~score.(\th_near, ~press.(\reset, 3), 14, [[\scene, 3], [\st, [\int, 0.5]], [\st, [\start, 0]], [\st, [\nextThunder, 1000]]] ++ ~solo.(3));
~score.(\th_far, [[3, \thunder, 1.0]], 14, [[\scene, 3], [\st, [\int, 0.5]], [\st, [\start, 0]], [\st, [\nextThunder, 1000]]] ++ ~solo.(3));
// indoors: the storm outside vs through the window
~score.(\storm, [], 16, [[\scene, 3], [\st, [\int, 0.6]]], 7);
~score.(\storm_in, [], 16, [[\scene, 3], [\st, [\int, 0.6]], [\source, 1]], 7);
// the worst case for level: close strikes (Reset) over a full storm, near
~score.(\storm_hit, ~press.(\reset, 4) ++ ~press.(\reset, 10), 16, [[\scene, 3], [\st, [\int, 0.9]], [\st, [\start, 0]]], 11);
// distance: wind and rain near vs far
~score.(\near, [], 10, [[\scene, 1], [\st, [\int, 0.6]], [\start, 0]]);
~score.(\far, [], 10, [[\scene, 1], [\st, [\int, 0.6]], [\start, 1]]);
// the input (440 Hz + 3 kHz): weather only, out in the wind, indoors
~score.(\in_none, [], 10, ~w ++ [[\st, [\int, 0.4]], [\blend, 0]]);
~score.(\in_out, [], 10, ~w ++ [[\st, [\int, 0.4]], [\blend, 1]]);
~score.(\in_in, [], 10, ~w ++ [[\st, [\int, 0.4]], [\blend, 1], [\source, 1]]);
// a scene change: WIND -> RAIN at 4 s (the crossfade 4 .. 9 s)
~score.(\xfade, ~press.(\filestate, 4), 12, ~w ++ [[\st, [\int, 0.5]], [\st, [\loaded, -10]]]);
// Freeze holds the gusts: wild gusts, free vs held from 4 s
~score.(\gust, [], 30, ~w ++ [[\st, [\int, 0.45]], [\overlap, 1]], 3);
~score.(\gusthold, [[4, \freeze, 1]], 30, ~w ++ [[\st, [\int, 0.45]], [\overlap, 1]], 3);
// the events: a blast (WIND), a cloudburst (RAIN) at 3 s; the Speed jack +5 V at 5 s
~score.(\blast, ~press.(\reset, 3), 10, ~w ++ [[\st, [\int, 0.3]], [\overlap, 0.2]]);
~score.(\burst, ~press.(\reset, 3), 12, [[\scene, 1], [\st, [\int, 0.3]], [\overlap, 0.2]] ++ ~solo.(1));
~score.(\cv, [[5, \speedcv, 1]], 10, ~w ++ [[\st, [\int, 0.3]], [\overlap, 0.2]]);
// levels: each scene at intensity 0.2, 0.5, 0.9 (10 s each)
4.do { |s| ~score.(("lv" ++ s).asSymbol, [[10, \st, [\int, 0.5]], [20, \st, [\int, 0.9]]], 30, [[\scene, s], [\st, [\int, 0.2]]], 20 + s) };
// stress: everything at random every 20 ms for 40 s (a fixed seed), then quiet
thisThread.randSeed = 4321;
~ev = [];
(0, 0.02 .. 39.98).do { |t|
	if(0.3.coin, { ~ev = ~ev.add([t, [\start, \size, \density, \overlap, \window, \blend, \pitch].choose, 1.0.rand]) });
	if(0.2.coin, { ~ev = ~ev.add([t, \speedsteps, 8.rand2]) });
	if(0.03.coin, { ~ev = ~ev.add([t, \speedcv, 1.0.rand2]) });
	if(0.02.coin, { ~ev = ~ev.add([t, [\reset, \record, \freeze, \source, \filestate].choose, 2.rand]) });
	if(0.01.coin, { ~ev = ~ev.add([t, [\start_alt, \size_alt, \density_alt, \overlap_alt, \window_alt, \blend_alt, \pitch_alt].choose, 1.0.rand]) });
};
~ev = ~ev ++ [[40, \speedcv, 0], [40, \freeze, 0], [40, \blend, 0]];
~score.(\stress, ~ev, 46, [], 9);
"WXTEST done".postln;
0.exit;
)
"""
INPUTS = {"in_none": "tones", "in_out": "tones", "in_in": "tones", "stress": "noise"}


def make_inputs():
    t = np.arange(12 * SR) / SR
    x = 0.2 * np.sin(2 * np.pi * 440 * t) + 0.1 * np.sin(2 * np.pi * 3000 * t)
    N.write_wav(f"{OUT}/tones_in.wav", [x.astype(np.float32), x.astype(np.float32)])
    rng = np.random.default_rng(3)
    t = np.arange(46 * SR) / SR
    x = (rng.normal(0, 0.2, len(t)) + 0.2 * np.sin(2 * np.pi * 300 * t)) * (t < 40)
    N.write_wav(f"{OUT}/noise_in.wav", [x.astype(np.float32), x.astype(np.float32)])


def band_db(x, lo, hi):
    return 10 * np.log10(band_power(x, lo, hi) + 1e-20)


def hf_env(x, lo=1000, hi=6000, hop=0.05):
    """a band's level (dB) every hop s"""
    m = mono(x)
    h = int(hop * SR)
    out = []
    for i in range(0, len(m) - h, h):
        f = np.fft.rfft(m[i:i + h] * np.hanning(h))
        fr = np.fft.rfftfreq(h, 1 / SR)
        out.append(10 * np.log10(np.sum(np.abs(f[(fr >= lo) & (fr < hi)]) ** 2) + 1e-20))
    return np.array(out)


def crashes(e, hop, thr_db=6, gap=2.0):
    """the times of peaks in a level curve that stand thr_db over its median, at least gap s apart"""
    med = np.median(e)
    out = []
    for i in range(1, len(e) - 1):
        if e[i] > med + thr_db and e[i] >= e[i - 1] and e[i] >= e[i + 1]:
            t = i * hop
            if not out or t - out[-1] >= gap:
                out.append(t)
            elif e[i] > e[int(out[-1] / hop)]:
                out[-1] = t
    return out


def sc_nrt():
    print("[nrt]")
    os.makedirs(OUT, exist_ok=True)
    make_inputs()
    run_sclang("scores", SCORES, timeout=900)
    R = {}

    def render(nm):
        inp = f"{OUT}/{INPUTS[nm]}_in.wav" if nm in INPUTS else None
        y = scsynth_render(nm, inp)
        if y is not None:
            R[nm] = y
        return y

    # the wind grows and brightens with Speed
    a, b = render("w_lo"), render("w_hi")
    if a is not None and b is not None:
        la, lb = db(rms(seg(a, 2, 12))), db(rms(seg(b, 2, 12)))
        ca, cb = centroid(seg(a, 2, 12)), centroid(seg(b, 2, 12))
        check(lb - la > 12 and cb > ca * 1.3, f"wind: Speed up = louder and brighter ({la:.1f} -> {lb:.1f} dB, centroid {ca:.0f} -> {cb:.0f} Hz)")
        c = np.corrcoef(seg(b[:, 0], 2, 12), seg(b[:, 1], 2, 12))[0, 1]
        check(abs(c) < 0.5, f"wind: stereo, the sides decorrelated (correlation {c:.2f})")
    # the howl: in tune, follows Pitch
    a, b = render("howl"), render("howl7")
    if a is not None and b is not None:
        C = [130.81, 196.0, 261.63, 392.44]
        G = [f * 2 ** (7 / 12) for f in C]
        G = [g / 2 if g >= 520 * 1.5 else g for g in G]

        def tuned(y, fs):
            x = seg(y, 3, 14)
            on = np.mean([band_db(x, f * 0.985, f * 1.015) for f in fs])
            off = np.mean([band_db(x, f * 1.08, f * 1.11) for f in fs] + [band_db(x, f * 0.9, f * 0.925) for f in fs])
            return on - off
        ta, tb = tuned(a, C), tuned(b, G)
        check(ta > 5, f"howl: C (the click): root, fifth, octave, twelfth stand {ta:.1f} dB over the gaps")
        check(tb > 5 and tuned(b, C) < tb - 3, f"howl: the Pitch jack +7 = on G ({tb:.1f} dB; on C {tuned(b, C):.1f} dB)")
    # rain: Density, the surfaces
    a, b = render("r_d0"), render("r_d1")
    if a is not None and b is not None:
        ca, cb = crest(seg(a, 2, 12)), crest(seg(b, 2, 12))
        check(ca > cb * 1.4, f"rain: Density anticlockwise = big separate drops, clockwise = fine dense rain (crest {ca:.1f} vs {cb:.1f})")
        la, lb = db(rms(seg(a, 2, 12))), db(rms(seg(b, 2, 12)))
        check(abs(la - lb) < 8, f"rain: about as loud either way ({la:.1f} / {lb:.1f} dB)")
    cs = []
    for s in range(4):
        y = render(f"r_s{s}")
        if y is not None:
            cs.append(centroid(seg(y, 2, 10)))
            check(db(rms(seg(y, 2, 10))) > -40, f"rain surface {['leaves', 'roof', 'tent', 'water'][s]}: sounds ({db(rms(seg(y, 2, 10))):.1f} dB, centroid {cs[-1]:.0f} Hz)")
    if len(cs) == 4:
        check(cs[2] < cs[1] < cs[0] and cs[3] > cs[1], f"rain surfaces: tent darkest, then roof, water and leaves brightest ({[round(c) for c in cs]})")
    # the sea: waves every ~7 s, the big wave
    y = render("sea")
    if y is not None:
        hop = 0.05
        e = hf_env(y, 800, 8000, hop)
        cr = crashes(e[int(1 / hop):], hop, gap=3.5)
        cr = [c + 1 for c in cr]
        early = [c for c in cr if c < 31.5]
        check(3 <= len(early) <= 6, f"sea: a crash every ~7 s (Density noon) in 30 s: {len(early)} at {[round(c, 1) for c in early]}")
        peaks = [float(np.max(e[int((c - 0.3) / hop):int((c + 0.3) / hop)])) for c in early]
        big = float(np.max(e[int(32.5 / hop):int(38 / hop)]))
        check(big > np.median(peaks) + 2, f"sea: Reset = a big wave ({big - np.median(peaks):+.1f} dB over the usual crash)")
    # thunder: close = a crack then a roll; far = a dark roll, no crack
    a, b = render("th_near"), render("th_far")
    if a is not None and b is not None:
        lf0, lf1 = band_db(seg(a, 1, 2.9), 20, 200), band_db(seg(a, 3.2, 6), 20, 200)
        check(lf1 - lf0 > 15, f"thunder: Reset in STORM rolls ({lf1 - lf0:+.1f} dB below 200 Hz)")
        hn = band_db(seg(a, 3.0, 3.2), 2000, 8000) - band_db(seg(a, 3.2, 6), 20, 200)
        hf = band_db(seg(b, 3.0, 3.6), 2000, 8000) - band_db(seg(b, 3.2, 8), 20, 200)
        check(hn - hf > 12, f"thunder: close has the crack, far doesn't (2-8 kHz against the roll: {hn:.1f} vs {hf:.1f} dB)")
        ta, tb = db(rms(seg(a, 9, 14))), db(rms(seg(a, 3.2, 5)))
        check(tb - ta > 10, f"thunder: and it dies away ({tb:.1f} -> {ta:.1f} dB)")
        # a close strike has weight (the owner, 2027-01-01: "more like a whip"): a low boom lands with the crack
        wt = band_db(seg(a, 3.0, 3.1), 60, 250) - band_db(seg(a, 3.0, 3.1), 2000, 8000)
        check(wt > 15, f"thunder: a close strike lands with weight (60-250 Hz over 2-8 kHz in its first 0.1 s: {wt:+.1f} dB)")
        cr = band_db(seg(a, 3.0, 3.1), 4000, 8000) - band_db(seg(a, 3.3, 3.8), 4000, 8000)
        check(cr > 8, f"thunder: and still cracks (4-8 kHz in the first 0.1 s over the roll after it: {cr:+.1f} dB)")
    a = render("storm_hit")
    if a is not None:
        pk = float(np.max(np.abs(a)))
        check(pk < 0.98, f"thunder: close strikes over a full storm (intensity 0.9, near) stay below full scale (peak {pk:.2f})")
    # indoors
    a, b = render("storm"), render("storm_in")
    if a is not None and b is not None:
        ha, hb = band_db(seg(a, 3, 16), 2000, 12000), band_db(seg(b, 3, 16), 2000, 12000)
        check(ha - hb > 12, f"indoors: the storm through the glass ({ha - hb:.1f} dB less above 2 kHz)")
        check(db(rms(seg(b, 3, 16))) > -45, f"indoors: still there ({db(rms(seg(b, 3, 16))):.1f} dB)")
        # no clicks indoors (the owner, 2027-01-01: "lots of clicking"): the rain on the glass taps softly. The peaks of
        # the 1 ms level above 3 kHz against the whole sound's level (the old 3-8 kHz ticks: median -21, loudest -11 dB)
        x = seg(b, 4, 15)
        x = x.mean(axis=1) if x.ndim == 2 else x
        F = np.fft.rfft(x)
        F[np.fft.rfftfreq(len(x), 1 / SR) < 3000] = 0
        e = np.sqrt(np.convolve(np.fft.irfft(F, len(x)) ** 2, np.ones(48) / 48, "same"))
        pk = np.nonzero((e[1:-1] > 4 * np.median(e)) & (e[1:-1] >= e[:-2]) & (e[1:-1] > e[2:]))[0] + 1
        hts = 20 * np.log10(e[pk] + 1e-12) - db(rms(x)) if len(pk) else np.array([-99.0])
        check(np.median(hts) < -30 and hts.max() < -14,
              f"indoors: no clicks, the rain taps the glass softly (peaks above 3 kHz: median {np.median(hts):.1f}, loudest {hts.max():.1f} dB under the whole)")
    # distance
    a, b = render("near"), render("far")
    if a is not None and b is not None:
        d = band_db(seg(a, 2, 10), 4000, 16000) - band_db(seg(b, 2, 10), 4000, 16000)
        check(d > 10, f"Start: far = the highs gone ({d:.1f} dB less at 4-16 kHz)")
    # the input
    a, b, c = render("in_none"), render("in_out"), render("in_in")
    if a is not None and b is not None and c is not None:
        d = band_db(seg(b, 2, 10), 430, 450) - band_db(seg(a, 2, 10), 430, 450)
        check(d > 20, f"Blend: the input out in the weather ({d:+.1f} dB at 440 Hz)")
        d3 = band_db(seg(c, 2, 10), 2950, 3050) - band_db(seg(b, 2, 10), 2950, 3050)
        check(abs(d3) < 6, f"indoors: the input is in the room with you, not behind the glass (3 kHz {d3:+.1f} dB)")
        e = hf_env(seg(b, 2, 10), 400, 480, 0.1)
        check(float(np.std(e)) > 0.3, f"Blend: the input wavers in the wind (440 Hz level sd {np.std(e):.2f} dB)")
    # the scene change: no jump
    y = render("xfade")
    if y is not None:
        e0, e = env_db(seg(y, 0.5, 4), 0.05), env_db(seg(y, 4, 10), 0.05)
        j0, j = float(np.max(np.abs(np.diff(e0)))), float(np.max(np.abs(np.diff(e))))
        check(j < j0 + 2, f"File: WIND -> RAIN crossfades smoothly (largest step {j:.1f} dB in 50 ms; the gusts alone {j0:.1f})")
        h = hf_env(seg(y, 1, 12), 10000, 20000, 0.02)
        check(float(np.max(h) - np.median(h)) < 15, f"File: no click in the crossfade (10-20 kHz peak {np.max(h) - np.median(h):.1f} dB over median)")
        r1, r2 = crest(seg(y, 1, 3.9)), crest(seg(y, 9.5, 12))
        check(r2 > r1 * 1.2, f"File: the drops arrive (crest {r1:.1f} -> {r2:.1f})")
    # Freeze holds the gusts
    a, b = render("gust"), render("gusthold")
    if a is not None and b is not None:
        sa, sb = float(np.std(env_db(seg(a, 6, 30), 0.25))), float(np.std(env_db(seg(b, 6, 30), 0.25)))
        check(sb < 0.6 * sa, f"Freeze: the gusts stop where they are (level sd {sa:.2f} -> {sb:.2f} dB)")
    # the events
    for nm, t1, t2, want in (("blast", (3.5, 5.5), (1, 2.9), 5), ("burst", (5, 9), (1, 2.9), 5), ("cv", (6, 9.5), (2, 4.9), 5)):
        y = render(nm)
        if y is not None:
            d = db(rms(seg(y, *t1))) - db(rms(seg(y, *t2)))
            what = {"blast": "Reset in WIND: a blast", "burst": "Reset in RAIN: a cloudburst", "cv": "the Speed jack +5 V: it blows harder"}[nm]
            check(d > want, f"{what} ({d:+.1f} dB)")
    # levels
    for s in range(4):
        y = render(f"lv{s}")
        if y is not None:
            lv = [db(rms(seg(y, a0 + 2, a0 + 10))) for a0 in (0, 10, 20)]
            pk = float(np.max(np.abs(y)))
            name = ["WIND", "RAIN", "SEA", "STORM"][s]
            check(lv[0] < lv[1] < lv[2] and -34 < lv[1] < -12 and pk < 1.0,
                  f"levels {name}: intensity 0.2 / 0.5 / 0.9 = {lv[0]:.1f} / {lv[1]:.1f} / {lv[2]:.1f} dB, peak {pk:.2f}")
    y = render("stress")
    if y is not None:
        pk = float(np.max(np.abs(y)))
        check(bool(np.isfinite(y).all()) and pk < 1.0, f"stress: 40 s of everything at random: finite, below full scale (peak {pk:.3f})")
        check(rms(seg(y, 2, 40)) > 0.003, f"stress: sounding throughout (rms {rms(seg(y, 2, 40)):.3f})")
    return R


def sc_module():
    print("[module]")
    for name in ("storm", "stress"):
        if not os.path.exists(f"{OUT}/{name}_m.osc"):
            check(False, f"{name}: no score (run nrt first)")
            continue
        inp = f"{OUT}/{INPUTS[name]}_in.wav" if name in INPUTS else None
        y = module_render(name, inp)
        if y is None:
            continue
        pc = N.read_wav(f"{OUT}/{name}.wav")[0].astype(np.float64)
        n = min(len(pc), len(y))
        diff = float(np.max(np.abs(pc[:n] - y[:n])))
        dl = db(rms(y[:n])) - db(rms(pc[:n]))
        pk = float(np.max(np.abs(y)))
        check(bool(np.isfinite(y).all()) and pk < 1.0 and abs(dl) < 0.5,
              f"module {name}: finite, below full scale (peak {pk:.3f}), level as the PC's ({dl:+.2f} dB; largest sample difference {diff:.2e})")


# ---- live ----------------------------------------------------------------------------------------------------------
WRAP = r"""(
Server.local.options.numInputBusChannels = 2;
Server.local.options.numOutputBusChannels = 2;
Server.local.options.maxLogins = 4;
s = Server.default;
s.volume.mute;                                      // silent on the PC's speakers (the owner, 2026-12-27)
("NEBTEST port " ++ thisProcess.openUDPPort(3000)).postln;
OSCdef(\nebtest_cpu, { ("NEBTEST cpu " ++ s.avgCPU.round(0.1) ++ " peak " ++ s.peakCPU.round(0.1)).postln }, '/nebtest/cpu', recvPort: 3000);
OSCdef(\nebtest_state, { var st = ~wxState; ("NEBTEST state " ++ [st[\scene], st[\ind], st[\rec], st[\frz], st[\int].round(0.001), st[\events]]).postln }, '/nebtest/state', recvPort: 3000);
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
    while time.time() < end and not any("31_sc_weather running" in ln for ln in lines):
        time.sleep(0.1)
    check(any("31_sc_weather running" in ln for ln in lines), "live: boots on the PC")
    sock = scsender.ScSend()

    def passes(base, n, extra=()):
        for _ in range(n):
            sock.send(["%s %s" % kv for kv in list(base.items()) + list(extra)])
            time.sleep(0.0053)

    def ctl(name):
        sock.sock.sendto(scsender.osc_message("/nebtest/" + name, 0), ("127.0.0.1", 3000))
        time.sleep(0.2)
    try:
        base = dict(start=0.2, size=0.5, density=0.5, overlap=0.5, window=0.3, blend=0.3, speed=0.5, pitch=0.6,
                    record=0, filestate=0, source=0, freeze=0, reset=0, speedcv=0)
        passes(base, 250, [("speedsteps", 0)])
        for _ in range(8):                              # two detents clockwise, slowly
            passes(base, 1, [("speedsteps", 1)])
            passes(base, 3, [("speedsteps", 0)])
        # File x3 (RAIN, SEA, STORM), Reset (thunder), Source (indoors), Record, Freeze
        for st_, n_ in [(dict(filestate=1), 20), (dict(filestate=0), 30), (dict(filestate=1), 20), (dict(filestate=0), 30),
                        (dict(filestate=1), 20), (dict(filestate=0), 400), (dict(reset=1), 2), (dict(reset=0), 60),
                        (dict(source=1), 30), (dict(record=1), 30), (dict(freeze=1), 30)]:
            base.update(st_)
            passes(base, n_, [("speedsteps", 0)])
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
    log = [ln[len("sc_weather "):] for ln in lines if ln.startswith("sc_weather ")]
    want = ["scene 1 WIND", "scene 2 RAIN", "scene 3 SEA", "scene 4 STORM", "event thunder", "indoors", "change on", "hold on"]
    pos, ok = 0, True
    for w_ in want:
        while pos < len(log) and log[pos] != w_:
            pos += 1
        if pos >= len(log):
            ok = False
            break
    check(ok, "live: the log follows the controls in order:\n       %s" % log)
    state = next((ln for ln in lines if ln.startswith("NEBTEST state")), "")
    check(state.replace(" ", "").startswith("NEBTESTstate[3,1,1,1,0.45,1]"), f"live: the state (STORM, indoors, change, hold, intensity 0.45, one event) {state}")
    cpu = next((ln for ln in lines if ln.startswith("NEBTEST cpu")), "")
    print("  info " + (cpu or "no CPU reading") + " (scsynth on the PC, %; STORM: every layer)")


def sc_calib():
    print("[calib]")
    run_sclang("calib", CALIB)
    for nm in ["c_wind", "c_rain", "c_sea", "c_thunder", "c_windlo", "c_windhi"] + [f"c_surf{s}" for s in range(4)]:
        y = scsynth_render(nm)
        if y is None:
            continue
        print(f"  info {nm}: rms {rms(seg(y, 2, len(y) / SR)):.4f}  peak {np.max(np.abs(y)):.3f}  "
              f"centroid {centroid(seg(y, 2, len(y) / SR)):.0f} Hz  crest {crest(seg(y, 2, len(y) / SR)):.1f}")


if __name__ == "__main__":
    want = sys.argv[1:] or ["logic", "nrt", "module", "live"]
    for w_ in want:
        globals()["sc_" + w_]()
    print(f"\n{len(FAILS)} failure(s)" + ("".join("\n  " + f for f in FAILS) if FAILS else ""))
    sys.exit(1 if FAILS else 0)
