#!/usr/bin/env python3
"""Tests of sc/28_sc_vessel.scd (Pressure Vessel on our Vessel UGen; docs/VESSEL.md).

  python tools/sc_vessel_tests.py [logic] [nrt] [live]     (all by default)

logic  the patch's functions in the PC's sclang (no server): valves (latches, File, Reset's tap / hold, gates),
       chord sets, transposition, the Pitch jack, pump / vent from the encoders, alt pickup
nrt    scores built by the patch's own functions (sclang with sc/ugens/specsnap/classes on its include path),
       rendered by the module's own scsynth (armhf) under qemu with firmware/dist/specsnap/Vessel.so
live   the patch in the PC's sclang (no Vessel plugin on Windows: the fallback beep), every control through the
       firmware's own sender (scsender): it boots, says what is missing, handles everything without an error
Uses tools/sc_friction_tests.py's encoder simulator, analysis helpers and module renderer.
"""
import os
import re
import subprocess
import sys
import tempfile
import threading
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "firmware", "src", "QB_Nebulae_V2", "Code", "nebulae"))
import sctest               # noqa: E402
import sc_nrt_tests as N    # noqa: E402
import sc_friction_tests as T   # noqa: E402

ROOT = os.path.dirname(HERE)
PATCH = os.path.join(ROOT, "sc", "28_sc_vessel.scd").replace("\\", "/")
OUT = os.path.join(ROOT, "firmware", "dist", "sc_vessel").replace("\\", "/")
UGEN = os.path.join(ROOT, "firmware", "dist", "specsnap").replace("\\", "/")
CLASSES = os.path.join(ROOT, "sc", "ugens", "specsnap", "classes").replace("\\", "/")
SR = 48000
check = T.check
FAILS = T.FAILS
mono, rms, seg, env, db, peak_freq = T.mono, T.rms, T.seg, T.env, T.db, T.peak_freq


def run_sclang(name, script, timeout=600, conf=None):
    os.makedirs(OUT, exist_ok=True)
    path = f"{OUT}/{name}.scd"
    open(path, "w").write(script.replace("%(patch)s", PATCH).replace("%(outwsl)s", T.wsl_path(OUT)).replace("%(out)s", OUT))
    env_ = dict(os.environ, PATH=sctest.SC_DIR + os.pathsep + os.environ.get("PATH", ""))
    cmd = [sctest.SCLANG] + (["-l", conf] if conf else []) + [path]
    try:
        r = subprocess.run(cmd, cwd=sctest.SC_DIR, env=env_, capture_output=True, text=True, timeout=timeout,
                           errors="replace")
        out = r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        out = "TIMEOUT"
    open(f"{OUT}/{name}.log", "w").write(out)
    for ln in out.splitlines():
        if ln.startswith("VSTEST ok") or ln.startswith("VSTEST FAIL"):
            check(ln.startswith("VSTEST ok"), ln[12:])
    errs = [ln for ln in out.splitlines() if "ERROR" in ln]
    check("VSTEST done" in out and not errs, f"{name}: the script ran to the end ({errs[:2]})")
    if errs or "VSTEST done" not in out:
        print(out[-3000:])
    return out


def conf_file():
    os.makedirs(OUT, exist_ok=True)
    conf = OUT + "/sclang_conf.yaml"
    open(conf, "w").write("includePaths:\n    -   " + CLASSES + "\nexcludePaths:\n    []\n"
                          "postInlineWarnings: false\nexcludeDefaultPaths: false\n")
    return conf


# ---- logic ---------------------------------------------------------------------------------------------------------
LOGIC = r"""(
~nrtTest = true;
~vsQuiet = true;
"%(patch)s".load;
""" + T.ENC + r"""
~t = { |ok, what, v| ("VSTEST " ++ if(ok, "ok   ", "FAIL ") ++ what ++ " (" ++ v ++ ")").postln };
~feed = { |ev| ev.sort { |a, b| a[0] <= b[0] }.do { |e| ~vsHandle.(e[1], e[2], e[0]) } };
// as live: the events, and the plan every 10 ms (the gesture's engagement builds up over its calls); the plan at t1
~tick = { |ev, t0, t1| var ei = 0, pl;
	ev = ev.sort { |a, b| a[0] <= b[0] };
	(t0, t0 + 0.01 .. t1).do { |t|
		while({ ei < ev.size and: { ev[ei][0] <= t } }, { ~vsHandle.(ev[ei][1], ev[ei][2], ev[ei][0]); ei = ei + 1 });
		pl = ~vsPlan.(t);
	};
	pl
};
~op = { ~vsPlan.(~now ? 5)[\op] };

// defaults
~vsReset.(0);
~t.(~op.value == [1, 0, 1, 0, 0], "at load: the reed (A) and the free reed (B) open", ~op.value);

// latches: the value at load sets the baseline; changes in the first second don't count; later each change toggles
~vsReset.(0);
~vsHandle.(\record, 1, 0.1); ~vsHandle.(\record, 0, 0.5); ~vsHandle.(\record, 1, 0.6);
~t.(~vsState[\valve][0] == 1, "Record's latch moving in the first second (stored states arriving): no toggle", ~vsState[\valve]);
~vsHandle.(\record, 0, 2);
~t.(~vsState[\valve][0] == 0, "a Record press later: the reed closes", ~vsState[\valve]);
~vsHandle.(\record, 1, 3);
~t.(~vsState[\valve][0] == 1, "  and opens again on the next", ~vsState[\valve]);
~vsHandle.(\freeze, 0, 0.1); ~vsHandle.(\freeze, 1, 2);
~vsHandle.(\source, 1, 0.1); ~vsHandle.(\source, 0, 2);
~t.(~vsState[\valve][2] == 0 and: { ~vsState[\valve][3] == 1 }, "Freeze closes the free reed, Source opens the whistle", ~vsState[\valve]);

// File: a press toggles the flue
~vsReset.(0);
~vsHandle.(\filestate, 1, 2); ~vsHandle.(\filestate, 0, 2.1);
~t.(~vsState[\valve][1] == 1, "a File press opens the flue (the release does nothing)", ~vsState[\valve]);
~vsHandle.(\filestate, 1, 3); ~vsHandle.(\filestate, 0, 3.1);
~t.(~vsState[\valve][1] == 0, "  the next closes it", ~vsState[\valve]);
~vsHandle.(\filestate, 1, 0.3);
~vsReset.(0); ~vsHandle.(\filestate, 1, 0.3); ~vsHandle.(\filestate, 0, 0.4);
~t.(~vsState[\valve][1] == 0, "  but not in the first second", ~vsState[\valve]);

// Reset (resetgate): a tap toggles the squealer; held = open while held
~vsReset.(0);
~vsHandle.(\resetgate, 1, 2.0); ~now = 2.05;
~t.(~op.value[4] == 1, "Reset down: the squealer open at once", ~op.value);
~vsHandle.(\resetgate, 0, 2.1); ~now = 2.2;
~t.(~vsState[\valve][4] == 1 and: { ~op.value[4] == 1 }, "  released within a quarter second (a tap): it stays open", ~op.value);
~vsHandle.(\resetgate, 1, 3.0); ~vsHandle.(\resetgate, 0, 3.1); ~now = 3.2;
~t.(~op.value[4] == 0, "  another tap closes it", ~op.value);
~vsHandle.(\resetgate, 1, 4.0); ~now = 4.8;
~t.(~op.value[4] == 1, "  a held gate opens it while high", ~op.value);
~vsHandle.(\resetgate, 0, 5.0); ~now = 5.1;
~t.(~op.value[4] == 0 and: { ~vsState[\valve][4] == 0 }, "  and closes it again when it falls (no toggle)", ~op.value);
// firmware before uf2_16: the Reset pulse toggles
~vsReset.(0);
~vsHandle.(\reset, 1, 2); ~vsHandle.(\reset, 0, 2.01);
~t.(~vsState[\valve][4] == 1, "no resetgate (before uf2_16): each Reset pulse toggles the squealer", ~vsState[\valve]);

// gates
~vsReset.(0);
~vsHandle.(\record, 0, 0.1); ~vsHandle.(\record, 1, 2);    // the reed closed
~vsHandle.(\recordgate, 1, 2.5); ~now = 2.6;
~t.(~op.value[0] == 1, "the Record jack high opens the closed reed", ~op.value);
~vsHandle.(\recordgate, 0, 3); ~now = 3.1;
~t.(~op.value[0] == 0, "  and it closes when the gate falls", ~op.value);
~vsHandle.(\sourcegate, 1, 3.2);
~vsReset.(0); ~vsHandle.(\sourcegate, 1, 2); ~now = 2.1;
~t.(~op.value[3] == 0, "sourcegate before any other gate level: the stock trigger, ignored", ~op.value);

// pitches
~vsReset.(0);
~vsState[\start] = 0.5; ~vsState[\size] = 0;
~f = ~vsFreqs.(~vsState);
~t.((~f[0] - 130.8128).abs < 0.01 and: { (~f[1] - 261.6256).abs < 0.01 }, "Start noon = C3: the reed on C3, the flue an octave up (octaves set)", ~f.round(0.01));
~vsState[\size] = 0.99;
~t.(~vsSet.(0.99) == 7 and: { ~vsSet.(0.0) == 0 } and: { ~vsSet.(0.13) == 1 }, "Size: 8 chord sets in steps", [~vsSet.(0), ~vsSet.(0.13), ~vsSet.(0.99)]);
~vsState[\size] = 0; ~vsState[\start_alt] = 1;
~g = ~vsFreqs.(~vsState);
~t.((~g[0] / ~f[0] - 1).abs < 1e-6 and: { (~g[2] / ~f[2] - 2).abs < 1e-4 } and: { (~g[3] / ~f[3] - 2).abs < 1e-4 } and: { (~g[4] / ~f[4] - 1).abs < 1e-6 },
	"alt Start up: B's voices (free reed, whistle) an octave up, A's and the squealer stay", (~g / ~f).round(0.001));
~vsState[\start_alt] = 0.5; ~vsState[\pitch] = 0.8;
~h = ~vsFreqs.(~vsState);
~t.((~h[0] / ~f[0] - 2).abs < 1e-4, "the Pitch jack +0.2 (1 V): every voice an octave up", (~h / ~f).round(0.001));

// pump and vent from the encoders
~vsReset.(0);
~p = ~tick.(~encEvents.(\speedsteps, { 12 }, 2, 3.5), 1.9, 3.3);
~t.(~p[\pumpA] > 0.5 and: { ~p[\pumpB] == 0 } and: { ~p[\ventA] == 0 }, "Speed clockwise: chamber A pumps (B and the vent untouched)", [~p[\pumpA], ~p[\pumpB], ~p[\ventA]]);
~p = ~tick.(~encEvents.(\speedsteps, { -20 }, 4, 4.5), 3.31, 4.4);
~t.(~p[\ventA] > 0.1 and: { ~p[\pumpA] == 0 }, "anticlockwise: the vent opens, no pumping", [~p[\ventA], ~p[\pumpA]]);
~p = ~tick.([], 4.41, 6);
~t.(~p[\ventA] == 0 and: { ~p[\pumpA] == 0 }, "still: nothing in or out (it holds)", [~p[\ventA], ~p[\pumpA]]);
~vsReset.(0);
~q = ~tick.(~encEvents.(\pitchsteps, { 40 }, 2, 3.5), 1.9, 3.3);
~vsReset.(0);
~p = ~tick.(~encEvents.(\pitchsteps, { 12 }, 2, 3.5), 1.9, 3.3);
~t.(~p[\pumpB] > 0.3 and: { ~q[\pumpB] > (~p[\pumpB] * 1.2) } and: { ~p[\pumpA] == 0 }, "Pitch clockwise pumps B, faster = more", [~p[\pumpB], ~q[\pumpB]]);
~vsReset.(0);
~p = ~tick.(~encEvents.(\speedsteps, { 12 }, 0.2, 1.0), 0.1, 0.9);
~t.(~p[\pumpA] == 0, "turning in the first second after a load: ignored", ~p[\pumpA]);

// alt pickup
~vsReset.(0);
~vsHandle.(\window_alt, 0.1, 2); ~vsHandle.(\window_alt, 0.1, 2.05);
~t.(~vsState[\window_alt] == 0.564, "an alt value does nothing until its knob moves", ~vsState[\window_alt]);
~vsHandle.(\window_alt, 0.15, 2.1);
~t.(~vsState[\window_alt] == 0.15, "  then follows it", ~vsState[\window_alt]);
~t.(~vsInGain.(0) == 0 and: { ~vsInGain.(1) > 0.9 }, "alt Blend: the input off fully anticlockwise, full clockwise", [~vsInGain.(0), ~vsInGain.(1)]);
~t.(~vsConnect.(0) == 0 and: { ~vsConnect.(0.015) == 0 } and: { ~vsConnect.(1) == 1 }, "Overlap: the chambers apart at 0", [~vsConnect.(0), ~vsConnect.(1)]);
// the Speed jack (uf2_20 speedcv): both chambers, both ways, a deadband, the encoders on top
~vsReset.(0);
~vsHandle.(\speedcv, 0.01, 2); ~p = ~tick.([], 1.9, 2.1);
~t.(~p[\pumpA] == 0 and: { ~p[\pumpB] == 0 } and: { ~p[\ventA] == 0 }, "Speed jack near 0 V: nothing (deadband)", [~p[\pumpA], ~p[\pumpB]]);
~vsHandle.(\speedcv, 0.3, 2.2); ~p = ~tick.([], 2.11, 2.3);
~t.(~p[\pumpA] > 1 and: { ~p[\pumpB] == ~p[\pumpA] } and: { ~p[\ventA] == 0 }, "Speed jack +1.5 V: both chambers pumped alike", [~p[\pumpA], ~p[\pumpB]]);
~vsHandle.(\speedcv, -0.4, 2.4); ~p = ~tick.([], 2.31, 2.5);
~t.(~p[\ventA] > 0.2 and: { ~p[\ventB] == ~p[\ventA] } and: { ~p[\pumpA] == 0 }, "Speed jack negative: both vented", [~p[\ventA], ~p[\ventB]]);
~vsHandle.(\speedcv, 0, 2.6);
~p = ~tick.(~encEvents.(\pitchsteps, { 12 }, 3, 4.5), 2.61, 4.3);
~t.(~p[\pumpB] > 0.5 and: { ~p[\pumpA] == 0 }, "Speed jack at 0 V, Pitch turned: only B pumps (the encoders work as before)", [~p[\pumpA], ~p[\pumpB]]);
// alt Window fully clockwise = no vent: anticlockwise turns and the jack's negative half do nothing; pumping still works
~t.(~vsVent.(0.94) == 1 and: { (~vsVent.(0.955) - 1).abs < 1e-9 } and: { ~vsVent.(0.96) == 0 } and: { (~vsVent.(0.564) - ~vsVent.(0.6 * 0.94)).abs < 1e-9 },
	"alt Window: vent size over 0 .. 0.94, no vent from 0.96", [~vsVent.(0.94), ~vsVent.(0.955), ~vsVent.(0.96)]);
~vsReset.(0); ~vsState[\window_alt] = 1.0;
~vsHandle.(\speedcv, -0.6, 2); ~p = ~tick.([], 1.9, 2.1);
~t.(~p[\ventA] == 0 and: { ~p[\ventB] == 0 }, "no vent: the Speed jack's negative half does nothing", [~p[\ventA], ~p[\ventB]]);
~vsHandle.(\speedcv, 0.3, 2.2); ~p = ~tick.([], 2.11, 2.3);
~t.(~p[\pumpA] > 1 and: { ~p[\pumpB] == ~p[\pumpA] }, "  its positive half still pumps both", [~p[\pumpA], ~p[\pumpB]]);
~vsHandle.(\speedcv, 0, 2.4);
~p = ~tick.(~encEvents.(\pitchsteps, { -12 }, 3, 4.5), 2.41, 4.3);
~t.(~p[\ventB] == 0 and: { ~p[\pumpB] == 0 }, "  Pitch turned anticlockwise: nothing", [~p[\ventB], ~p[\pumpB]]);
~vsReset.(0); ~vsState[\window_alt] = 0.95;
~p = ~tick.(~encEvents.(\pitchsteps, { -12 }, 3, 4.5), 2.41, 4.3);
~t.(~p[\ventB] > 0.2, "alt Window just below fully clockwise: Pitch anticlockwise vents", ~p[\ventB]);
"VSTEST done".postln;
0.exit;
)
"""


def sc_logic():
    print("[logic]")
    run_sclang("logic", LOGIC, timeout=300)


# ---- nrt -----------------------------------------------------------------------------------------------------------
SCORES = r"""(
~nrtTest = true;
~vsQuiet = true;
"%(patch)s".load;
if(~vsCls.notNil, { "VSTEST ok the Vessel class is there".postln }, { "VSTEST FAIL no Vessel class".postln });
""" + T.ENC + r"""
~defdir = "%(out)s/defs";
File.mkdir(~defdir);
~vsDefs.value.do { |d| d.writeDefFile(~defdir) };
// init: [name, value] handled before the load (knobs, latches); extra: [t, msg] raw messages (test hooks)
~score = { |name, events, dur, init, extra|
	var rows = [[0.0, [\d_load, ~defdir +/+ "*.scsyndef"]]], ei = 0;
	~tNow = 0.0;
	~vsSend = { |m| rows = rows.add([~tNow + 0.001, m]) };
	~vsCtx = (core: 1000);
	~vsReset.(-10);
	~vsHandle.(\speedsteps, 0, -10); ~vsHandle.(\pitchsteps, 0, -10);      // firmware uf2_18
	~vsHandle.(\record, 0, -10); ~vsHandle.(\freeze, 0, -10); ~vsHandle.(\source, 0, -10);
	(init ? []).do { |e| ~vsHandle.(e[0], e[1], -10) };
	~vsStart.value;
	(extra ? []).do { |e| rows = rows.add([e[0] + 0.002, e[1]]) };
	events = events.sort { |a, b| a[0] <= b[0] };
	(0, 0.005 .. dur - 0.01).do { |t|
		~tNow = t;
		while({ ei < events.size and: { events[ei][0] <= (t + 1e-9) } }, { ~vsHandle.(events[ei][1], events[ei][2], events[ei][0]); ei = ei + 1 });
		~vsCommit.(t);
	};
	rows = rows.add([dur, [\c_set, 0, 0]]);
	rows[0] = [0.0, [\d_load, "%(outwsl)s/defs/*.scsyndef"]];
	Score(rows).sort.writeOSCFile("%(out)s/" ++ name ++ "_m.osc");
	("VSTEST score " ++ name).postln;
};
~rf = { |rate| var f = rate; if(rate.isNumber, { f = { rate } }); f };
~a = { |rate, t0, t1| ~encEvents.(\speedsteps, ~rf.(rate), t0, t1, true) };
~b = { |rate, t0, t1| ~encEvents.(\pitchsteps, ~rf.(rate), t0, t1, true) };
~press = { |name, t| [[t, name, 1], [t + 0.1, name, 0]] };
~base = [[\start, 0.5]];       // C3
~score.(\boot, (0, 0.0053 .. 3.9).collect { |t| [t, \start, 0.5] }, 4, ~base);
~score.(\pumpA, ~a.(12, 1, 5), 10, ~base);
~score.(\pumpB, ~b.(12, 1, 5), 10, ~base);
~score.(\vent, ~a.(14, 1, 4) ++ ~a.(-40, 4, 4.3), 8, ~base);
~score.(\steal, ~a.(5, 1, 11) ++ ~press.(\filestate, 6), 12, ~base);
~score.(\stealp, ~a.(5, 1, 11) ++ ~press.(\filestate, 6), 12, ~base, [[0, [\n_set, 1000, \probe, 1]]]);
~score.(\relief0, ~a.(40, 1, 7), 8, ~base ++ [[\window, 0.0], [\blend, 0.7]]);
~score.(\relief1, ~a.(40, 1, 7), 8, ~base ++ [[\window, 1.0], [\blend, 0.7]]);
~score.(\couple0, ~a.(14, 1, 7), 8, ~base ++ [[\overlap, 0]]);
~score.(\couple1, ~a.(14, 1, 7), 8, ~base ++ [[\overlap, 1]]);
~ev = ~a.(12, 1, 10) ++ ~b.(12, 1, 10);
(2..9).do { |i| ~ev = ~ev ++ [[i, \size, (i - 2) / 8 + 0.01]] };
~score.(\chords, ~ev, 11, ~base);
~score.(\gate, [[1.5, \record, 1]] ++ ~a.(12, 2, 7) ++ [[4, \recordgate, 1], [6, \recordgate, 0]], 8, ~base);
~score.(\reset, ~a.(12, 1, 9) ++ [[3, \resetgate, 1], [3.1, \resetgate, 0], [6, \resetgate, 1], [6.1, \resetgate, 0]], 10, ~base);
~score.(\input, [], 6, ~base ++ [[\blend_alt, 1.0]]);
~score.(\pitchcv, ~a.(12, 1, 6) ++ [[3.5, \pitch, 0.8]], 6, ~base);
// the Speed jack: +1.5 V for 3 s (both chambers pumped: the reed and the free reed), then -2 V (both vented)
~score.(\speedcv, [[1, \speedcv, 0.3], [4, \speedcv, -0.4], [4.5, \speedcv, 0]], 7, ~base);
// stress: everything at random every 5 ms for 40 s (a fixed seed), bursts on both encoders, then both vented hard
thisThread.randSeed = 2468;
~ev = [];
(0, 0.005 .. 39.995).do { |t|
	if(0.2.coin, { ~ev = ~ev.add([t, [\start, \size, \density, \overlap, \window, \blend, \pitch].choose, 1.0.rand]) });
	if(0.01.coin, { ~ev = ~ev.add([t, [\record, \freeze, \source, \recordgate, \filegate, \freezegate, \sourcegate, \resetgate].choose, 2.rand]) });
	if(0.004.coin, { ~ev = ~ev.add([t, ~vsAltKeys.choose, 1.0.rand]) });
	if(0.003.coin, { ~ev = ~ev ++ ~press.(\filestate, t) });
};
(0, 0.5 .. 39.5).do { |t| var r = 60.rand2 + 15, q = 60.rand2 + 15;
	~ev = ~ev ++ ~a.(r, t, t + 0.4.rand) ++ ~b.(q, t + 0.1, t + 0.1 + 0.4.rand) };
~ev = ~ev ++ [[40, \recordgate, 0], [40, \filegate, 0], [40, \freezegate, 0], [40, \sourcegate, 0], [40, \resetgate, 0],
	[40, \window_alt, 0.9], [40.05, \window_alt, 0.95]];
~ev = ~ev ++ ~a.(-60, 40.5, 43) ++ ~b.(-60, 40.5, 43);
~score.(\stress, ~ev, 48, ~base);
"VSTEST done".postln;
0.exit;
)
"""
NAMES = ["boot", "pumpA", "pumpB", "vent", "steal", "stealp", "relief0", "relief1", "couple0", "couple1", "chords", "gate",
         "reset", "input", "pitchcv", "speedcv", "stress"]


def inputs():
    """the input file for `input`: a click every 0.5 s"""
    x = np.zeros(6 * SR)
    for c in np.arange(1.0, 5.5, 0.5):
        i = int(c * SR)
        x[i:i + 48] = 0.5 * np.hanning(48)
    return {"input": (x, x)}


def band(x, f, width=0.04):
    """rms of x in a band f +- width (relative)"""
    sp = np.abs(np.fft.rfft(x * np.hanning(len(x))))
    fr = np.fft.rfftfreq(len(x), 1 / SR)
    m = (fr > f * (1 - width)) & (fr < f * (1 + width))
    return float(np.sqrt(np.sum(sp[m] ** 2)) / len(x))


def hf_clicks(x, t0, t1, lo=3000):
    """transients above lo Hz: the number of 2 ms frames over 4x the median, a second"""
    sp = np.fft.rfft(x)
    sp[np.fft.rfftfreq(len(x), 1 / SR) < lo] = 0
    h = np.fft.irfft(sp, len(x))
    n = 96
    e = np.sqrt(np.mean(h[:len(h) // n * n].reshape(-1, n) ** 2, axis=1))[int(t0 * SR) // n:int(t1 * SR) // n]
    med = float(np.median(e)) + 1e-12
    peaks = [i for i in range(1, len(e) - 1) if e[i] > 4 * med and e[i] >= e[i - 1] and e[i] >= e[i + 1]]
    return len(peaks) / (t1 - t0)


def sc_nrt():
    print("[nrt]")
    os.makedirs(OUT, exist_ok=True)
    plug = OUT + "/plugins"
    os.makedirs(plug, exist_ok=True)
    with open(UGEN + "/Vessel.so", "rb") as a, open(plug + "/Vessel.so", "wb") as b:
        b.write(a.read())
    for k, (l_, r_) in inputs().items():
        N.write_wav(f"{OUT}/{k}_in.wav", [l_, r_])
    run_sclang("scores", SCORES, timeout=900, conf=conf_file())
    R = {}
    for nm in NAMES:
        inp = f"{OUT}/{nm}_in.wav" if nm == "input" else None
        y = T.module_render(nm, inp, out_dir=OUT, plugins=plug)
        if y is not None:
            R[nm] = y
            fin = bool(np.isfinite(y).all())
            pk = float(np.max(np.abs(y))) if fin else 99
            check(fin and pk < 1.0, f"{nm}: finite, below full scale (peak {pk:.3f})")
    analyse(R)
    return R


def analyse(R):
    C3 = 130.8128

    def has(*n):
        return all(k in R for k in n)
    if has("boot"):
        check(float(np.max(np.abs(R["boot"]))) < 1e-4, f"boot: silence until something is pumped (peak {np.max(np.abs(R['boot'])):.1e})")
    if has("pumpA"):
        y = mono(R["pumpA"])
        e = env(y)
        on = [i * 0.01 for i in range(len(e)) if e[i] > 0.01]
        t_on = on[0] if on else None
        lv = rms(seg(y, 4, 5))
        check(t_on is not None and 1.0 < t_on < 4.0 and lv > 0.02, f"pump A at 12 detents/s: the reed speaks after {t_on} s and sings (rms {lv:.3f}, {20 * np.log10(max(lv, 1e-9)):.1f} dBFS)")
        f1 = peak_freq(seg(y, 4, 5), 120, 142)
        check(abs(T.cents(f1, C3)) < 35, f"  the reed on C3 ({f1:.2f} Hz, {T.cents(f1, C3):+.0f} c)")
        b2 = band(seg(y, 4, 5), 2 * C3)
        check(b2 < band(seg(y, 4, 5), C3) * 0.7, f"  chamber B's free reed (an octave up) silent: B wasn't pumped ({db(b2, band(seg(y, 4, 5), C3)):+.1f} dB)")
        l7, l9 = rms(seg(y, 6, 6.5)), rms(seg(y, 9.3, 9.8))
        check(l9 < l7, f"  stopped: the open reed uses the air, it fades ({db(l9, l7):+.1f} dB over 3 s)")
    if has("pumpB"):
        y = mono(R["pumpB"])
        f2 = peak_freq(seg(y, 4, 5), 245, 280)
        lv = rms(seg(y, 4, 5))
        check(lv > 0.02 and abs(T.cents(f2, 2 * C3)) < 35, f"pump B: the free reed speaks an octave up ({f2:.2f} Hz, {T.cents(f2, 2 * C3):+.0f} c, rms {lv:.3f})")
    if has("vent"):
        y = mono(R["vent"])
        e = env(y)
        t30 = T.t_db(e, 4.0, 30)
        check(t30 is not None and t30 < 0.6, f"a flick anticlockwise vents it: -30 dB in {t30} s")
    if has("steal"):
        y = mono(R["steal"])
        # (pumped gently, below the safety valve: a second voice on the same air makes the pressure sag)
        r0, r1 = band(seg(y, 4.5, 5.8), C3), band(seg(y, 8, 10), C3)
        fl = max(band(seg(y, 8, 10), 2 * C3, 0.08), band(seg(y, 8, 10), 4 * C3, 0.08))
        print(f"  info steal: the reed's C3 {db(r1, r0):+.1f} dB (a reed under less pressure beats less: more fundamental)")
        print(f"  info steal: C3 before {20 * np.log10(r0 + 1e-12):.1f}, after {20 * np.log10(r1 + 1e-12):.1f}, the flue's octave after {20 * np.log10(fl + 1e-12):.1f} dB")
    if has("stealp"):
        p = R["stealp"][:, 0] * 10
        p0, p1 = float(np.mean(seg(p, 5, 5.9))), float(np.mean(seg(p, 9, 10)))
        check(p1 < 0.8 * p0 and p0 > 0.3, f"File opens the flue on the same gentle pumping: chamber A's pressure sags ({p0:.2f} -> {p1:.2f})")
    if has("relief0", "relief1"):
        c0, c1 = hf_clicks(mono(R["relief0"]), 3, 7), hf_clicks(mono(R["relief1"]), 3, 7)
        check(c0 > 3 and c0 > 2 * c1, f"Window low + hard pumping: the safety valve chatters ({c0:.1f} transients/s; high Window {c1:.1f})")
    if has("couple0", "couple1"):
        b0 = band(seg(mono(R["couple0"]), 4, 7), 2 * C3)
        b1 = band(seg(mono(R["couple1"]), 4, 7), 2 * C3)
        check(db(b1, b0) > 10, f"Overlap up: pumping A feeds B's free reed (its octave {db(b1, b0):+.1f} dB against Overlap 0)")
    if has("chords"):
        y = mono(R["chords"])
        f1 = peak_freq(seg(y, 9.2, 10), 120, 142)
        check(abs(T.cents(f1, C3)) < 40, f"chord sets stepped through while sounding: the reed stays on the root ({f1:.2f} Hz)")
        # (a click = the 0.3 s after a change louder above 12 kHz than the steady sound between changes: the reed
        # and the squealer have sharp corners of their own when pushed)
        aft = max(T.clicks(y, t, t + 0.3)[0] + db(rms(seg(y, t, t + 0.3)), rms(seg(y, 1.5, 10))) for t in range(2, 10))
        std = max(T.clicks(y, t + 0.5, t + 0.95)[0] + db(rms(seg(y, t + 0.5, t + 0.95)), rms(seg(y, 1.5, 10))) for t in range(2, 10))
        check(aft < std + 6, f"  no clicks as the sets change (above 12 kHz: after a change {aft:.0f} dB, steady {std:.0f} dB)")
    if has("gate"):
        y = mono(R["gate"])
        # (the reed's own pitch: the pump's chuff and the vent sound in every segment)
        a, b, c = band(seg(y, 3, 3.9), C3), band(seg(y, 4.6, 5.9), C3), band(seg(y, 6.8, 7.5), C3)
        check(db(b, a) > 15 and db(c, b) < -10, f"the reed closed, pumped: the Record jack opens it while high (C3 {db(b, a):+.1f} dB, after {db(c, b):+.1f} dB)")
    if has("reset"):
        y = mono(R["reset"])
        a, b, c = seg(y, 2, 2.9), seg(y, 4, 5.5), seg(y, 7.2, 8.8)
        ca, cb, cc = T.centroid(a), T.centroid(b), T.centroid(c)
        check(abs(cb - ca) > 0.15 * ca and abs(cc - cb) > 0.1 * cb, f"a Reset tap opens the squealer, the next closes it (centroid {ca:.0f} -> {cb:.0f} -> {cc:.0f} Hz)")
    if has("input", "boot"):
        y = mono(R["input"])
        pk = float(env(y)[100:500].max())
        pb = float(env(mono(R["boot"]))[100:390].max())
        check(pk > 3e-4 and db(pk, pb) > 20, f"the input (alt Blend up) rings the open reed with nothing pumped (peak frame {pk:.4f}, {db(pk, pb):+.0f} dB over silence)")
    if has("pitchcv"):
        y = mono(R["pitchcv"])
        f1, f2 = peak_freq(seg(y, 2.5, 3.4), 120, 142), peak_freq(seg(y, 4.5, 5.5), 245, 280)
        check(abs(T.cents(f2 / f1, 2)) < 30, f"the Pitch jack +1 V: an octave up ({f1:.1f} -> {f2:.1f} Hz)")
    if has("speedcv"):
        y = mono(R["speedcv"])
        a, b = band(seg(y, 3, 4), C3), band(seg(y, 3, 4), 2 * C3)
        e = env(y)
        t30 = T.t_db(e, 4.0, 30)
        check(a > 1e-4 and b > 1e-4 and rms(seg(y, 3, 4)) > 0.02, f"Speed jack +1.5 V: both chambers pumped (the reed {20 * np.log10(a + 1e-12):.0f} dB, the free reed {20 * np.log10(b + 1e-12):.0f} dB)")
        check(t30 is not None and t30 < 0.6, f"  -2 V: both vented (-30 dB in {t30} s)")
    if has("stress"):
        y = mono(R["stress"])
        lv = rms(seg(y, 1, 40))
        end = rms(seg(y, 45, 47.9))
        check(lv > 0.005, f"stress: sounding throughout (rms {lv:.3f})")
        check(end < 0.005, f"stress: both vented hard at the end: quiet (rms {end:.4f})")


# ---- live ----------------------------------------------------------------------------------------------------------
WRAP = r"""(
Server.local.options.numInputBusChannels = 2;
Server.local.options.numOutputBusChannels = 2;
Server.local.options.maxLogins = 4;
s = Server.default;
s.volume.mute;                                      // silent on the PC's speakers (the owner, 2026-12-27)
("NEBTEST port " ++ thisProcess.openUDPPort(3000)).postln;
OSCdef(\nebtest_state, { var st = ~vsState;
	("NEBTEST state " ++ [st[\valve], ~vsSent[\pumpA], ~vsSent[\pumpB], ~vsSent[\op]]).postln }, '/nebtest/state', recvPort: 3000);
"%s".load;
)
"""


def sc_live():
    print("[live]")
    import scsender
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
    while time.time() < end and not any("28_sc_vessel running" in ln for ln in lines):
        time.sleep(0.1)
    check(any("28_sc_vessel running" in ln for ln in lines), "live: boots on the PC")
    sock = scsender.ScSend()

    def bundle(pairs):
        sock.send(["%s %s" % (n, v) for n, v in pairs])

    def passes(base, n, extra=None):
        for i in range(n):
            bundle(list(base.items()) + (extra(i) if extra else [("speedsteps", 0), ("pitchsteps", 0)]))
            time.sleep(0.0053)
    try:
        base = dict(start=0.5, size=0.2, density=0.5, overlap=0.3, window=0.5, blend=0.4, speed=0.6, pitch=0.6,
                    record=0, filestate=0, source=0, freeze=0, reset=0, resetgate=0, recordgate=0, filegate=0,
                    freezegate=0, sourcegate=0)
        passes(base, 250)
        passes(base, 300, lambda i: [("speedsteps", 2), ("pitchsteps", 1)])
        sock.sock.sendto(scsender.osc_message("/nebtest/state", 0), ("127.0.0.1", 3000))
        time.sleep(0.2)
        # (a Reset tap: 8 passes, ~0.1 s even with Windows' coarse sleep; a quarter second or more is a hold)
        for st_, n_ in [(dict(record=1), 30), (dict(filestate=1), 30), (dict(filestate=0), 30), (dict(freeze=1), 30),
                        (dict(source=1), 30), (dict(resetgate=1), 8), (dict(resetgate=0), 30), (dict(recordgate=1), 30),
                        (dict(sourcegate=1), 30), (dict(sourcegate=0), 30), (dict(recordgate=0), 30)]:
            base.update(st_)
            passes(base, n_)
        passes(base, 60, lambda i: [("speedsteps", -3), ("pitchsteps", 0)])
        sock.sock.sendto(scsender.osc_message("/nebtest/state", 0), ("127.0.0.1", 3000))
        time.sleep(0.2)
        passes(base, 200)
    finally:
        sock.close()
        p.kill()
        subprocess.run(["taskkill", "/F", "/IM", "scsynth.exe"], capture_output=True)
        th.join(2)
        os.remove(w)
        os.makedirs(OUT, exist_ok=True)
        open(OUT + "/live.log", "w").write("\n".join(lines))
    errs = [ln for ln in lines if "ERROR" in ln]
    check(not errs, f"live: no sclang errors ({errs[:2]})")
    log = [ln[len("sc_vessel "):] for ln in lines if ln.startswith("sc_vessel ")]
    check(any(l_.startswith("no Vessel UGen") for l_ in log), "live: without the Vessel UGen it says so (and beeps)")
    check(any(l_.startswith("A (Speed):") for l_ in log) and any(l_.startswith("B (Pitch):") for l_ in log)
          and any(l_.startswith("open:") for l_ in log),
          "live: the log follows (a bout per encoder, the valves):\n       %s" % log)
    states = [ln for ln in lines if ln.startswith("NEBTEST state")]
    print("  info " + " | ".join(states))
    s0 = states[0].replace(" ", "") if states else ""
    m = re.match(r"NEBTESTstate\[\[1,0,1,0,0\],([0-9.]+),([0-9.]+)", s0)
    check(bool(m) and float(m.group(1)) > 0.5 and float(m.group(2)) > 0.3,
          f"live: both encoders pumping through the firmware's sender, the default valves ({s0})")
    s1 = states[1].replace(" ", "") if len(states) > 1 else ""
    check(s1.startswith("NEBTESTstate[[0,1,0,1,1]"), f"live: Record, File, Freeze, Source presses and a Reset tap toggled their valves ({s1})")


if __name__ == "__main__":
    want = sys.argv[1:] or ["logic", "nrt", "live"]
    for w_ in want:
        globals()["sc_" + w_]()
    print(f"\n{len(FAILS)} failure(s)" + ("".join("\n  " + f for f in FAILS) if FAILS else ""))
    sys.exit(1 if FAILS else 0)
