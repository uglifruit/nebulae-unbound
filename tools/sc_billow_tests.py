#!/usr/bin/env python3
"""Tests of sc/29_sc_billow.scd (Billow, an envelope-driven reverb on our Billow UGen; docs/BILLOW.md).

  python tools/sc_billow_tests.py [logic] [nrt] [live]     (all by default)

logic  the patch's functions in the PC's sclang (no server): File tap / hold, swells (latch, gate, no doubles), bursts,
       Reset held = clear, the latches, alt pickup and the dead zone, the curves
nrt    scores built by the patch's own functions (sclang with sc/ugens/specsnap/classes on its include path),
       rendered by the module's own scsynth (armhf) under qemu with firmware/dist/specsnap/Billow.so
live   the patch in the PC's sclang (no Billow plugin on Windows: the fallback), every control through the firmware's
       own sender (scsender): it boots, says what is missing, follows File / Reset / Source without an error
Uses tools/sc_friction_tests.py's analysis helpers and module renderer.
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
PATCH = os.path.join(ROOT, "sc", "29_sc_billow.scd").replace("\\", "/")
OUT = os.path.join(ROOT, "firmware", "dist", "sc_billow").replace("\\", "/")
UGEN = os.path.join(ROOT, "firmware", "dist", "specsnap").replace("\\", "/")
CLASSES = os.path.join(ROOT, "sc", "ugens", "specsnap", "classes").replace("\\", "/")
SR = 48000
check = T.check
FAILS = T.FAILS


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
        if ln.startswith("BLTEST ok") or ln.startswith("BLTEST FAIL"):
            check(ln.startswith("BLTEST ok"), ln[12:])
    errs = [ln for ln in out.splitlines() if "ERROR" in ln]
    check("BLTEST done" in out and not errs, f"{name}: the script ran to the end ({errs[:2]})")
    if errs or "BLTEST done" not in out:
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
~blQuiet = true;
"%(patch)s".load;
~t = { |ok, what, v| ("BLTEST " ++ if(ok, "ok   ", "FAIL ") ++ what ++ " (" ++ v ++ ")").postln };
~pl = { |now = 5| ~blPlan.(now) };

// defaults
~blReset.(0);
~t.(~pl.value[\space] == 0 and: { ~pl.value[\mode] == 0 }, "at load: Cavern, Input", [~pl.value[\space], ~pl.value[\mode]]);
~t.(~pl.value[\amts] == [0, 0, 0, 0, 0, 0], "at load: no modulation (the alt knobs at noon)", ~pl.value[\amts]);
~t.(~pl.value[\thr] == 0, "at load: threshold 0 (-54 dB)", ~pl.value[\thr]);

// curves
~t.((~blRise.(0.375) - 0.049).abs < 0.002 and: { (~blRise.(0.625) - 0.41).abs < 0.01 }, "Speed's click: rise 49 ms / 0.41 s",
	[~blRise.(0.375), ~blRise.(0.625)]);
~t.((~blFall.(0.6) - 1.22).abs < 0.02, "Pitch's click: fall 1.2 s", ~blFall.(0.6));
~t.(~blRise.(0) == 0.002 and: { (~blRise.(1) - 10).abs < 1e-6 } and: { (~blFall.(1) - 30).abs < 1e-6 }, "the ends: 2 ms .. 10 s, .. 30 s",
	[~blRise.(0), ~blRise.(1), ~blFall.(1)]);
~t.(~blAmt.(0.5) == 0 and: { ~blAmt.(0.53) == 0 } and: { ~blAmt.(0.47) == 0 }, "the alt dead zone at noon (+-0.04)", ~blAmt.(0.53));
~t.(~blAmt.(1) == 1 and: { ~blAmt.(0) == -1 }, "the alt ends: +-1", [~blAmt.(0), ~blAmt.(1)]);

// File: tap = the next space (on the release); held a second = the next envelope mode (once per hold)
~blReset.(0);
~blHandle.(\filestate, 1, 2.0); ~blHandle.(\filestate, 0, 2.2);
~t.(~blState[\space] == 1 and: { ~blState[\mode] == 0 }, "a File tap: the next space (Mist)", [~blState[\space], ~blState[\mode]]);
~blHandle.(\filestate, 1, 3.0); ~blCommit = ~blCommit; ~blTick.(3.5);
~t.(~blState[\space] == 1, "  a press does nothing until it is let go or held", ~blState[\space]);
~blTick.(4.05);
~t.(~blState[\mode] == 1, "File held a second: the next envelope mode (Wet), at once", ~blState[\mode]);
~blTick.(5.5); ~blHandle.(\filestate, 0, 6.0);
~t.(~blState[\mode] == 1 and: { ~blState[\space] == 1 }, "  once per hold; letting go after a hold changes no space", [~blState[\space], ~blState[\mode]]);
6.do { |i| ~blHandle.(\filestate, 1, 7 + i); ~blHandle.(\filestate, 0, 7.1 + i) };
~t.(~blState[\space] == 1, "six taps: round the six spaces", ~blState[\space]);
~blReset.(0); ~blHandle.(\filestate, 1, 0.3); ~blHandle.(\filestate, 0, 0.4);
~t.(~blState[\space] == 0, "  but nothing in the first second (stored states arriving)", ~blState[\space]);

// swells: the Source latch flipping, or a Source gate; both from one gate = one swell
~blReset.(0);
~blHandle.(\source, 0, 0.1); ~blHandle.(\source, 1, 0.5);
~t.(~blState[\swells] == 0, "the Source latch moving in the first second: no swell", ~blState[\swells]);
~blHandle.(\source, 0, 2.0);
~t.(~blState[\swells] == 1, "a Source tap (the latch flips): a swell", ~blState[\swells]);
~blHandle.(\sourcegate, 1, 3.0); ~blHandle.(\source, 1, 3.01); ~blHandle.(\sourcegate, 0, 3.02);
~t.(~blState[\swells] == 2, "  a gate into Source (latch + gate together): one swell", ~blState[\swells]);
~blHandle.(\sourcegate, 1, 4.0); ~blHandle.(\sourcegate, 0, 4.01);
~t.(~blState[\swells] == 3, "  a gate alone: a swell", ~blState[\swells]);

// Reset: a press = a burst; held a second = clear (once per hold); a tap clears nothing
~blReset.(0);
~blHandle.(\reset, 1, 2.0); ~blHandle.(\resetgate, 1, 2.0); ~blHandle.(\reset, 0, 2.01); ~blHandle.(\resetgate, 0, 2.15);
~blTick.(4);
~t.(~blState[\bursts] == 1 and: { ~blState[\clears] == 0 }, "a Reset tap: a burst, no clear", [~blState[\bursts], ~blState[\clears]]);
~blHandle.(\reset, 1, 5.0); ~blHandle.(\resetgate, 1, 5.0); ~blHandle.(\reset, 0, 5.01);
~blTick.(5.9);
~t.(~blState[\clears] == 0, "  held 0.9 s: not yet", ~blState[\clears]);
~blTick.(6.02);
~t.(~blState[\clears] == 1, "  held a second: clear", ~blState[\clears]);
~blTick.(8); ~blHandle.(\resetgate, 0, 8.5);
~t.(~blState[\clears] == 1 and: { ~blState[\bursts] == 2 }, "  once per hold (and the press was a burst)", [~blState[\bursts], ~blState[\clears]]);

// the latches are the states
~blReset.(0);
~blHandle.(\record, 1, 0.1); ~blHandle.(\freeze, 1, 0.1);
~t.(~pl.value[\rev] == 1 and: { ~pl.value[\frz] == 1 }, "Record / Freeze lit = reverse / freeze on (whenever they arrive)", [~pl.value[\rev], ~pl.value[\frz]]);
~blHandle.(\record, 0, 3); ~blHandle.(\freeze, 0, 3);
~t.(~pl.value[\rev] == 0 and: { ~pl.value[\frz] == 0 }, "  and off", [~pl.value[\rev], ~pl.value[\frz]]);

// alt pickup
~blReset.(0);
~blHandle.(\size_alt, 0.9, 2.0); ~blHandle.(\size_alt, 0.905, 2.005);
~t.(~pl.value[\amts][1] == 0, "alt Size arriving at 0.9 (another patch's value): ignored until it moves", ~pl.value[\amts]);
~blHandle.(\size_alt, 0.95, 2.01);
~t.((~pl.value[\amts][1] - ~blAmt.(0.95)).abs < 1e-6, "  moved: the amount follows the knob", ~pl.value[\amts]);
~blHandle.(\overlap_alt, 0.2, 2.0); ~blHandle.(\overlap_alt, 0.1, 2.01);
~t.(~pl.value[\amts][3] < -0.7, "alt Overlap anticlockwise: a negative amount", ~pl.value[\amts]);
~blHandle.(\pitch_alt, 0.3, 2.0); ~blHandle.(\pitch_alt, 0.4, 2.01);
~t.((~pl.value[\thr] - 0.4).abs < 1e-6, "alt Pitch: the threshold", ~pl.value[\thr]);
~blHandle.(\size_alt, 0.95, 3.0); ~blHandle.(\size_alt, 0.5, 3.005);
~t.(~pl.value[\amts][1] == 0, "the alt reset (a jump within a stream): back to noon", ~pl.value[\amts]);

// knobs and encoders reach the plan
~blReset.(0);
[[\speed, 0.625], [\pitch, 0.6], [\start, 0.5], [\size, 0.2], [\density, 0.3], [\overlap, 0.7], [\blend, 0.8], [\window, 0.9]].do { |e|
	~blHandle.(e[0], e[1], 2) };
~t.(~pl.value[\knobs] == [0.5, 0.2, 0.3, 0.7, 0.8, 0.9], "the six knobs in the UGen's order", ~pl.value[\knobs]);
~t.((~pl.value[\rise] - 0.41).abs < 0.01 and: { (~pl.value[\fall] - 1.22).abs < 0.02 }, "Speed = rise, Pitch = fall",
	[~pl.value[\rise], ~pl.value[\fall]]);
"BLTEST done".postln;
0.exit;
)
"""


def sc_logic():
    print("[logic]")
    run_sclang("logic", LOGIC, timeout=300)


# ---- nrt -----------------------------------------------------------------------------------------------------------
SCORES = r"""(
~nrtTest = true;
~blQuiet = true;
"%(patch)s".load;
if(~blCls.notNil, { "BLTEST ok the Billow class is there".postln }, { "BLTEST FAIL no Billow class".postln });
~defdir = "%(out)s/defs";
File.mkdir(~defdir);
~blDefs.value.do { |d| d.writeDefFile(~defdir) };
// init: [name, value] handled before the load (knobs, latches); extra: [t, msg] raw messages (test hooks)
~score = { |name, events, dur, init, extra|
	var rows = [[0.0, [\d_load, ~defdir +/+ "*.scsyndef"]]], ei = 0;
	~tNow = 0.0;
	~blSend = { |m| rows = rows.add([~tNow + 0.001, m]) };
	~blCtx = (core: 1000);
	~blReset.(-10);
	[\record, \freeze, \source].do { |k| ~blHandle.(k, 0, -10) };
	~blHandle.(\resetgate, 0, -10); ~blHandle.(\filestate, 0, -10);
	(init ? []).do { |e| ~blHandle.(e[0], e[1], -10) };
	~blStart.value;
	(extra ? []).do { |e| rows = rows.add([e[0] + 0.002, e[1]]) };
	events = events.sort { |a, b| a[0] <= b[0] };
	(0, 0.005 .. dur - 0.01).do { |t|
		~tNow = t;
		while({ ei < events.size and: { events[ei][0] <= (t + 1e-9) } }, { ~blHandle.(events[ei][1], events[ei][2], events[ei][0]); ei = ei + 1 });
		~blCommit.(t);
	};
	rows = rows.add([dur, [\c_set, 0, 0]]);
	rows[0] = [0.0, [\d_load, "%(outwsl)s/defs/*.scsyndef"]];
	Score(rows).sort.writeOSCFile("%(out)s/" ++ name ++ "_m.osc");
	("BLTEST score " ++ name).postln;
};
~press = { |name, t, len = 0.1| [[t, name, 1], [t + len, name, 0]] };
// an alt knob moved to v (as with Source held: a stream from noon, then v)
// (in steps of 0.02 a pass, as a knob arrives: a jump over 0.2 within a stream is the alt reset, back to noon)
~alt = { |name, v, t| var n = ((v - 0.5).abs / 0.02).ceil.max(1);
	(0..n).collect { |i| [t + (i * 0.0053), name, 0.5 + ((v - 0.5) * i / n)] } };
~reset = { |t, len = 0.1| [[t, \reset, 1], [t, \resetgate, 1], [t + 0.01, \reset, 0], [t + len, \resetgate, 0]] };
~base = [[\start, 0], [\size, 0.5], [\density, 0.6], [\overlap, 0.5], [\blend, 1], [\window, 0.3], [\speed, 0.375], [\pitch, 0.6]];
~score.(\boot, [], 3, ~base);
~score.(\tail, [], 6, ~base);
~score.(\dry, [], 4, ~base ++ [[\blend, 0]]);
~ev = []; (0..5).do { |i| ~ev = ~ev ++ ~press.(\filestate, 1.5 + (i * 1.5)) };
~score.(\spaces, ~ev, 11, ~base);
// Triggered (File held), Source taps; the envelope on the probe
~score.(\swell, ~press.(\filestate, 1.2, 1.2) ++ ~press.(\filestate, 2.6, 1.2) ++ [[4, \source, 1], [6, \source, 0]], 8,
	~base ++ [[\speed, 0.5], [\pitch, 0.5]], [[0, [\n_set, 1000, \probe, 1]]]);
// the input's envelope grows the room: Labyrinth (three File taps), no diffusion, a short decay, Size anticlockwise,
// alt Size clockwise, Triggered (File held twice), the longest fall (30 s, linear); clicks at 4.5 s (the room small)
// and 9.5 s (grown): the sound's energy sits later
~grow = (1..3).collect { |i| ~press.(\filestate, 1.05 + (i * 0.15), 0.05) }.flatten(1) ++ ~press.(\filestate, 1.6, 1.1)
	++ ~press.(\filestate, 2.8, 1.1);
~gbase = ~base ++ [[\size, 0], [\density, 0], [\overlap, 0.2], [\speed, 0.2], [\pitch, 1.0]];
~score.(\grow, ~grow ++ ~alt.(\size_alt, 1.0, 1.2), 12, ~gbase);
~score.(\nogrow, ~grow, 12, ~gbase);
~score.(\growp, ~grow ++ ~alt.(\size_alt, 1.0, 1.2), 12, ~gbase, [[0, [\n_set, 1000, \probe, 1]]]);
// breathing: loud = shorter (alt Overlap anticlockwise) under a long decay; one hit at 1.5 s
~score.(\breathe, ~alt.(\overlap_alt, 0.0, 1.2), 6, ~base ++ [[\overlap, 0.8]]);
~score.(\nobreathe, [], 6, ~base ++ [[\overlap, 0.8]]);
// freeze just after the first hit (0.5 .. 0.62 s); the later hits stay out
~score.(\freeze, [[0.8, \freeze, 1]], 8, ~base);
~score.(\clear, ~reset.(2.0, 1.3), 6, ~base ++ [[\overlap, 0.8]]);
~score.(\burst, ~reset.(1.5), 5, ~base);
~score.(\reverse, [], 5, ~base ++ [[\record, 1], [\start, 0.6]]);
~score.(\collapse, (0..4).collect { |i| ~press.(\filestate, 1.2 + (i * 0.3)) }.flatten(1), 12, ~base ++ [[\overlap, 1.0]]);
// stress: everything at random every 5 ms for 40 s (a fixed seed)
thisThread.randSeed = 1357;
~ev = [];
(0, 0.005 .. 39.995).do { |t|
	if(0.2.coin, { ~ev = ~ev.add([t, [\start, \size, \density, \overlap, \window, \blend, \speed, \pitch].choose, 1.0.rand]) });
	if(0.01.coin, { ~ev = ~ev.add([t, [\record, \freeze, \source, \sourcegate].choose, 2.rand]) });
	if(0.006.coin, { ~ev = ~ev.add([t, ~blAltKeys.choose, 1.0.rand]) });
	if(0.003.coin, { ~ev = ~ev ++ ~press.(\filestate, t, [0.1, 1.2].choose) });
	if(0.002.coin, { ~ev = ~ev ++ ~reset.(t, [0.05, 1.2].choose) });
};
~score.(\stress, ~ev, 42, ~base);
"BLTEST done".postln;
0.exit;
)
"""
NAMES = ["boot", "tail", "dry", "spaces", "swell", "grow", "nogrow", "growp", "breathe", "nobreathe", "freeze", "clear",
         "burst", "reverse", "collapse", "stress"]
SILENT = {"boot", "swell", "burst"}


def inputs():
    """input files: hits = a 0.12 s noise burst every 2 s from 0.5 s; tone = 330 Hz throughout (0.4)"""
    rng = np.random.default_rng(7)
    n = 42 * SR
    hits = np.zeros(n)
    for t in np.arange(0.5, 42, 2.0):
        i = int(t * SR)
        hits[i:i + int(0.12 * SR)] = 0.5 * rng.uniform(-1, 1, int(0.12 * SR))
    tt = np.arange(n) / SR
    tone = 0.4 * np.sin(2 * np.pi * 330 * tt)
    # clicks: a 1 ms click (0.8) at 4.5 s and 9.5 s; hit1: one 0.12 s burst at 1.5 s
    clicks = np.zeros(n)
    for t in (4.5, 9.5):
        i = int(t * SR)
        clicks[i:i + 48] = 0.8 * np.hanning(48)
    hit1 = np.zeros(n)
    i = int(1.5 * SR)
    hit1[i:i + int(0.12 * SR)] = 0.5 * rng.uniform(-1, 1, int(0.12 * SR))
    return {"hits": hits, "tone": tone, "clicks": clicks, "hit1": hit1}


INPUT_OF = {"tail": "hits", "dry": "hits", "spaces": "tone", "grow": "clicks", "nogrow": "clicks", "growp": "clicks",
            "breathe": "hit1", "nobreathe": "hit1", "freeze": "hits", "clear": "hits", "reverse": "tone",
            "collapse": "hits", "stress": "hits"}


def centre(y, t0, span=0.5):
    """the energy's centre of time (s after t0) in [t0, t0 + span), left channel: a bigger room puts it later (the
    wet starts with the input since the 2026-12-31 diffuser, so the first echo's arrival no longer shows the size)"""
    s = seg(y[:, 0], t0, t0 + span).astype(np.float64) ** 2
    if s.sum() <= 0:
        return 99.0
    return float(np.sum(np.arange(len(s)) * s) / np.sum(s)) / SR


def sc_nrt():
    print("[nrt]")
    os.makedirs(OUT, exist_ok=True)
    plug = OUT + "/plugins"
    os.makedirs(plug, exist_ok=True)
    with open(UGEN + "/Billow.so", "rb") as a, open(plug + "/Billow.so", "wb") as b:
        b.write(a.read())
    ins = inputs()
    for k, x in ins.items():
        N.write_wav(f"{OUT}/{k}_in.wav", [x, x])
    run_sclang("scores", SCORES, timeout=900, conf=conf_file())
    R = {}
    for nm in NAMES:
        inp = f"{OUT}/{INPUT_OF[nm]}_in.wav" if nm in INPUT_OF else None
        y = T.module_render(nm, inp, out_dir=OUT, plugins=plug)
        if y is not None:
            R[nm] = y
            fin = bool(np.isfinite(y).all())
            pk = float(np.max(np.abs(y))) if fin else 99
            check(fin and pk <= 1.0, f"{nm}: finite, within full scale (peak {pk:.3f})")
    analyse(R, ins)
    return R


def seg(x, t0, t1):
    return x[int(t0 * SR):int(t1 * SR)]


def rms(x):
    return float(np.sqrt(np.mean(np.asarray(x, dtype=np.float64) ** 2))) if len(x) else 0.0


def dbv(x):
    return 20 * np.log10(x + 1e-12)


def spikes(x, t0, t1):
    """the worst |second difference| over its 20 ms frame's mean (a click = a lone spike)"""
    s = seg(x, t0, t1)
    d = np.abs(np.diff(s, 2))
    F = SR // 50
    w = 0.0
    for i in range(0, len(d) - F, F):
        f = d[i:i + F]
        w = max(w, float(f.max() / (f.mean() + 1e-9)))
    return w


def tail_time(y, t_hit, floor_db=-40):
    """seconds after t_hit until the left channel's 20 ms rms falls floor_db below its peak after the hit"""
    m = y[:, 0]
    F = SR // 50
    a = int(t_hit * SR)
    fr = [rms(m[i:i + F]) for i in range(a, min(len(m) - F, a + 4 * SR), F)]
    pk = max(fr) + 1e-12
    for k in range(len(fr) - 1, -1, -1):
        if dbv(fr[k]) - dbv(pk) > floor_db:
            return (k + 1) * F / SR
    return 0.0


def analyse(R, ins):
    def has(*n):
        return all(k in R for k in n)
    if has("boot"):
        check(rms(R["boot"]) < 1e-6, f"boot: silence in, silence out (rms {rms(R['boot']):.2e})")
    if has("tail"):
        y = R["tail"]
        t = rms(seg(y[:, 0], 0.7, 1.5))
        check(t > 0.01, f"tail: a hit rings on after it ends (rms 0.7-1.5 s {t:.3f})")
        check(rms(seg(y[:, 0], 0, 0.45)) < 1e-6, "tail: nothing before the first hit")
        check(rms(seg(y[:, 1], 0.7, 1.5)) > 0.01 and abs(np.corrcoef(seg(y[:, 0], 0.7, 1.5), seg(y[:, 1], 0.7, 1.5))[0, 1]) < 0.5,
              "tail: stereo, the two sides decorrelated")
    if has("dry"):
        y = R["dry"]
        x = ins["hits"][:len(y)]
        err = float(np.max(np.abs(y[:, 0] - x[:len(y)])))
        check(err < 1e-4, f"dry: Blend 0 = the input untouched (max error {err:.2e})")
    if has("spaces"):
        y = R["spaces"]
        lv = [rms(seg(y[:, 0], 1.6 + i * 1.5, 2.9 + i * 1.5)) for i in range(6)]
        check(min(lv) > 0.02, "spaces: every space sounds with a tone in (rms %s)" % [round(v, 3) for v in lv])
        sp = spikes(y[:, 0], 1.0, 10.5)
        base = spikes(y[:, 0], 0.5, 1.4)
        check(sp < 3 * base + 10, f"spaces: changing space six times: no clicks (worst spike {sp:.1f}, steady {base:.1f})")
    if has("swell"):
        e = R["swell"][:, 1]
        # Triggered: rise 0.1 s (Speed 0.5), fall ~0.55 s (Pitch 0.5); taps at 4 and 6 s (the latch flips)
        check(float(np.max(seg(e, 3.0, 3.95))) < 0.01, f"swell: Triggered and no input: still before the tap ({np.max(seg(e, 3.0, 3.95)):.3f})")
        check(float(np.max(seg(e, 4.0, 4.5))) > 0.95, f"swell: a Source tap rises to the top ({np.max(seg(e, 4.0, 4.5)):.3f})")
        check(float(np.max(seg(e, 5.2, 5.9))) < 0.01, "swell: and falls away")
        check(float(np.max(seg(e, 6.0, 6.5))) > 0.95, "swell: the next tap (the latch flipping back) fires again")
    if has("grow", "nogrow", "growp"):
        e = R["growp"][:, 1]
        check(float(np.max(seg(e, 4.52, 4.7))) > 0.9 and float(np.min(seg(e, 6, 9.4))) > 0.7,
              f"grow: the click triggers the envelope and the slow fall holds it ({np.max(seg(e, 4.52, 4.7)):.2f}, {np.min(seg(e, 6, 9.4)):.2f})")
        a, b = centre(R["grow"], 4.5), centre(R["grow"], 9.5)
        c, d = centre(R["nogrow"], 4.5), centre(R["nogrow"], 9.5)
        # (Labyrinth's network turns, so two clicks in the same room differ a little)
        check(b - d > 0.02 and b - max(a, c) > 0.015,
              f"grow: alt Size clockwise: the room has grown by the second click (energy centre: first clicks "
              f"{a * 1000:.1f} / {c * 1000:.1f} ms, second click {d * 1000:.1f} ms without -> {b * 1000:.1f} ms with)")
    if has("breathe", "nobreathe"):
        a, b = rms(seg(R["nobreathe"][:, 0], 3.5, 4.5)), rms(seg(R["breathe"][:, 0], 3.5, 4.5))
        check(dbv(a) - dbv(b) > 6,
              f"breathe: alt Overlap anticlockwise: a loud hit shortens its own decay (2-3 s later {dbv(a):.1f} dB -> {dbv(b):.1f} dB)")
    if has("freeze"):
        y = R["freeze"][:, 0]
        a, b = rms(seg(y, 1.6, 2.4)), rms(seg(y, 6.6, 7.4))
        check(a > 0.01 and abs(dbv(b) - dbv(a)) < 3, f"freeze: the tank holds (rms {a:.3f} -> {b:.3f}) while hits keep coming")
    if has("clear"):
        y = R["clear"][:, 0]
        a = rms(seg(y, 1.5, 2.0))
        b = rms(seg(y, 3.6, 4.4))
        check(a > 0.01 and b < 1e-4, f"clear: Reset held a second empties the tank (rms {a:.3f} -> {b:.2e})")
        check(rms(seg(y, 4.6, 5.5)) > 0.01, "clear: and the next hit rings again")
    if has("burst"):
        y = R["burst"][:, 0]
        check(rms(seg(y, 0, 1.45)) < 1e-6 and rms(seg(y, 1.6, 2.4)) > 0.004,
              f"burst: a Reset press, no input: noise blooms in the tank (rms {rms(seg(y, 1.6, 2.4)):.3f})")
    if has("reverse"):
        y = R["reverse"][:, 0]
        check(rms(seg(y, 2, 4.5)) > 0.02, f"reverse: sounds (rms {rms(seg(y, 2, 4.5)):.3f})")
        check(spikes(y, 2, 4.5) < 15, f"reverse: the windows crossfade without clicks ({spikes(y, 2, 4.5):.1f})")
    if has("collapse"):
        y = R["collapse"][:, 0]
        check(rms(seg(y, 8, 12)) > 0.003, f"collapse: Overlap fully clockwise: it sustains itself ({rms(seg(y, 8, 12)):.4f})")
        fr = [rms(seg(y, t, t + 0.05)) for t in np.arange(3, 11.9, 0.05)]
        check(max(fr) / (min(fr) + 1e-9) > 4, f"collapse: and swings (collapses and blooms: frame rms {min(fr):.4f} .. {max(fr):.4f})")
    if has("stress"):
        y = R["stress"]
        check(rms(seg(y[:, 0], 1, 40)) > 0.005, "stress: sounding throughout")


# ---- live ----------------------------------------------------------------------------------------------------------
WRAP = r"""(
Server.local.options.numInputBusChannels = 2;
Server.local.options.numOutputBusChannels = 2;
Server.local.options.maxLogins = 4;
s = Server.default;
s.volume.mute;                                      // silent on the PC's speakers (the owner, 2026-12-27)
("NEBTEST port " ++ thisProcess.openUDPPort(3000)).postln;
OSCdef(\nebtest_state, { var st = ~blState;
	("NEBTEST state " ++ [st[\space], st[\mode], st[\swells], st[\bursts], st[\clears], st[\rev], st[\frz]]).postln }, '/nebtest/state', recvPort: 3000);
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
    while time.time() < end and not any("29_sc_billow running" in ln for ln in lines):
        time.sleep(0.1)
    check(any("29_sc_billow running" in ln for ln in lines), "live: boots on the PC")
    sock = scsender.ScSend()

    def passes(base, n):
        for _ in range(n):
            sock.send(["%s %s" % kv for kv in base.items()])
            time.sleep(0.0053)
    try:
        base = dict(start=0.1, size=0.5, density=0.6, overlap=0.5, window=0.4, blend=0.4, speed=0.375, pitch=0.6,
                    record=0, filestate=0, source=0, freeze=0, reset=0, resetgate=0, sourcegate=0)
        passes(base, 250)
        # File tap, File held 1.3 s, Source tap, a Source gate, Reset tap, Reset held 1.3 s, Record, Freeze
        for st_, n_ in [(dict(filestate=1), 20), (dict(filestate=0), 30), (dict(filestate=1), 250), (dict(filestate=0), 30),
                        (dict(source=1), 30), (dict(sourcegate=1), 4), (dict(sourcegate=0), 30),
                        (dict(reset=1, resetgate=1), 2), (dict(reset=0), 8), (dict(resetgate=0), 30),
                        (dict(reset=1, resetgate=1), 2), (dict(reset=0), 250), (dict(resetgate=0), 30),
                        (dict(record=1, freeze=1), 30)]:
            base.update(st_)
            passes(base, n_)
        sock.sock.sendto(scsender.osc_message("/nebtest/state", 0), ("127.0.0.1", 3000))
        time.sleep(0.2)
        passes(base, 100)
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
    log = [ln[len("sc_billow "):] for ln in lines if ln.startswith("sc_billow ")]
    check(any(l_.startswith("no Billow UGen") for l_ in log), "live: without the Billow UGen it says so (and passes the input)")
    check("space 2 Mist" in log and "envelope Wet" in log and "clear" in log and "reverse pre-delay on" in log
          and "freeze on" in log, "live: the log follows (space, envelope, clear, reverse, freeze):\n       %s" % log)
    states = [ln for ln in lines if ln.startswith("NEBTEST state")]
    s0 = states[0].replace(" ", "") if states else ""
    # (Windows' coarse sleep stretches the passes: the held File and Reset run well past a second)
    check(s0 == "NEBTESTstate[1,1,2,2,1,1,1]",
          f"live: File tap + hold, Source tap + gate, two Reset presses + one hold, Record, Freeze ({s0})")


if __name__ == "__main__":
    want = sys.argv[1:] or ["logic", "nrt", "live"]
    for w_ in want:
        globals()["sc_" + w_]()
    print(f"\n{len(FAILS)} failure(s)" + ("".join("\n  " + f for f in FAILS) if FAILS else ""))
    sys.exit(1 if FAILS else 0)
