#!/usr/bin/env python3
"""Tests of sc/23_sc_hindsight.scd (the 30-minute tape on our Hindsight UGen, docs/HINDSIGHT.md).

  python tools/sc_hindsight_tests.py [workdir] [--logic]

1. logic, in the PC's sclang (no server): the patch loaded with ~nrtTest; ~hsHandle (a control value in -> the synth
   settings that change) checked control by control: knobs and curves, Speed's clicks and stop zone, Record's latch
   = marks, primed buttons, Freeze / Source latch or jack, the File jack's 30 s gap, the jog (acceleration, the
   +-500 s wrap), the alt pickup, its defaults and the alt reset; the save's chunk segments and file names.
2. renders of the patch's own SynthDef through the module's own scsynth under qemu (as tools/sc_spectral_tests.py),
   from scores built by ~hsHandle, on a small tape (8 buffers of 2^16 frames = 10.9 s, so it wraps):
     calib  a coded ramp (each sample says which input sample it is): live at blend 0.5 and 1 = the input
            bit-exact; a Start jump = the input 2 s late, bit-exact; Record twice = a loop repeating exactly,
            Size = half; Record again = off; Reset = live again; then the save path: /b_gen copy of two spans
            (one across a chunk boundary, one across the ring's wrap) by ~hsSaveSegments into a buffer, b_write
            as 24-bit WAV: each file = the input samples of that span;
     sine   Pitch +12 = an octave up (the pitch shifter), back = exact again;
     noise  tone dark / bright tilts the spectrum, age at 5 s back darkens it, hiss adds noise in the gaps;
     clicks a sine through Start jumps, jogs, a loop clocked by Reset, Freeze and Speed: no corner sharper than
            the crossfades allow.
   Needs firmware/dist/specsnap/Hindsight.so (tools/specsnap_build.sh) and the WSL bench (docs/SC_SNAP.md).
3. the patch live in the PC's sclang (no Hindsight plugin on Windows, so the synth itself fails there), every
   control sent through the firmware's OSC encoder: it boots, handles everything without an sclang error, and the
   state ends where the controls put it.
"""
import os
import shutil
import struct
import subprocess
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sc_snap_tests as st  # noqa: E402

PATCH = os.path.join(st.REPO, "sc", "23_sc_hindsight.scd")
PLUGIN = os.path.join(st.REPO, "firmware", "dist", "specsnap", "Hindsight.so")
SR = st.SR
CF = 1 << 16          # the test tape: 8 chunks of 2^16 frames
NCH = 8
CODE = 1 << 20
results = []


def check(ok, what, value=""):
    results.append(bool(ok))
    print("%s %-74s %s" % ("ok  " if ok else "FAIL", what, value))


def code(n):
    """the coded ramp: (n mod 2^20) / 2^21 on the left (exact in float, under the soft clip), minus on the right"""
    return (np.asarray(n) % CODE).astype(np.float64) / (2.0 * CODE)


def read_wav_any(path):
    """float32 or 16/24-bit PCM WAV -> float64 (frames, channels)"""
    with open(path, "rb") as f:
        raw = f.read()
    assert raw[:4] == b"RIFF" and raw[8:12] == b"WAVE", path
    i, ch, bits, tag, data = 12, 0, 0, 0, None
    while i + 8 <= len(raw):
        cid, size = raw[i:i + 4], struct.unpack("<I", raw[i + 4:i + 8])[0]
        if cid == b"fmt ":
            tag, ch = struct.unpack("<HH", raw[i + 8:i + 12])
            bits = struct.unpack("<H", raw[i + 22:i + 24])[0]
            if tag == 0xFFFE:
                tag = struct.unpack("<H", raw[i + 32:i + 34])[0]
        elif cid == b"data":
            data = raw[i + 8:i + 8 + size]
        i += 8 + size + (size & 1)
    if tag == 3 and bits == 32:
        return np.frombuffer(data, dtype="<f4").reshape(-1, ch).astype(np.float64), bits
    if tag == 1 and bits == 24:
        b = np.frombuffer(data, dtype=np.uint8).reshape(-1, 3).astype(np.int32)
        v = b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16)
        v = np.where(v >= 1 << 23, v - (1 << 24), v)
        return (v.astype(np.float64) / float(1 << 23)).reshape(-1, ch), bits
    if tag == 1 and bits == 16:
        return np.frombuffer(data, dtype="<i2").reshape(-1, ch).astype(np.float64) / 32768.0, bits
    raise AssertionError("unexpected WAV format %s/%s: %s" % (tag, bits, path))


LOGIC = r"""(
~nrtTest = true;
~hsChunkFrames = %(cf)s;
"%(patch)s".load;
~bad = 0;
~t = { |cond, what, val|
	if(cond, { ("HSIGHT ok   " ++ what ++ " | " ++ val).postln }, { ~bad = ~bad + 1; ("HSIGHT FAIL " ++ what ++ " | " ++ val).postln })
};
~has = { |changes, key, val| var i = changes.indexOf(key); i.notNil and: { val.isNil or: { (changes[i + 1] - val).abs < 1e-6 } } };
~near = { |a, b, tol = 1e-6| (a - b).abs < tol };

// --- knobs and curves ---
~hsReset.(0);
~c = ~hsHandle.(\start, 0.3, 2) ++ ~hsHandle.(\window, 0.8, 2) ++ ~hsHandle.(\blend, 0.9, 2);
~t.(~has.(~c, \start, 0.3) and: { ~has.(~c, \tone, 0.8) } and: { ~has.(~c, \blend, 0.9) }, "Start, Window, Blend reach the synth as they are", ~c);
~t.(~hsRate.(0.5) == 1 and: { ~hsRate.(0.375) == 1 } and: { ~hsRate.(0.625) == 1 }, "Speed: 1x between the clicks", [~hsRate.(0.375), ~hsRate.(0.625)]);
~t.(~near.(~hsRate.(1), 2) and: { ~near.(~hsRate.(0.8125), 2 ** 0.5) }, "Speed: up to 2x at the right end (exponential)", ~hsRate.(0.8125));
~t.(~hsRate.(0.19) == 0 and: { ~hsRate.(0.17) == 0 } and: { ~hsRate.(0.21) == 0 }, "Speed: a stop zone 0.17 .. 0.21", ~hsRate.(0.19));
~t.(~near.(~hsRate.(0.2925), 0.5) and: { ~near.(~hsRate.(0), -2) } and: { ~near.(~hsRate.(0.085), -1) }, "Speed: slower to the left, then reverse to -2x", [~hsRate.(0.2925), ~hsRate.(0.085), ~hsRate.(0)]);
~c = ~hsHandle.(\speed, 0.0, 2);
~t.(~has.(~c, \rate, -2), "Speed CCW: rate -2", ~c);
~t.([0, 0.25, 0.5, 0.7, 0.95, 1].collect { |v| ~hsLoopFrac.(v) } == [1/16, 1/8, 1/4, 1/2, 1, 1], "Size: 1/16, 1/8, 1/4, 1/2, 1 (fully clockwise = as marked)", [0, 0.25, 0.5, 0.7, 0.95, 1].collect { |v| ~hsLoopFrac.(v) });
~c = ~hsHandle.(\density, 0.01, 2);
~t.(~c.isEmpty or: { ~has.(~c, \ghosts, 0) }, "Density at 0: no ghosts", ~c);
~c = ~hsHandle.(\density, 1, 2) ++ ~hsHandle.(\overlap, 1, 2);
~t.(~has.(~c, \ghosts, 1) and: { ~has.(~c, \age, 1) }, "Density / Overlap full: ghosts 1, age 1", ~c);
~c = ~hsHandle.(\overlap, 0.01, 2);
~t.(~has.(~c, \age, 0), "Overlap near 0: perfect recall (age 0)", ~c);
~c = ~hsHandle.(\pitch, 0.6 + (12/60), 2);
~t.(~has.(~c, \semis, 12), "Pitch jack +1 V = +12 semitones", ~c);
~c = ~hsHandle.(\pitch, 0.6, 2);
~t.(~has.(~c, \semis, 0), "Pitch at the click = 0", ~c);

// --- buttons ---
~hsReset.(10);
~c = ~hsHandle.(\record, 0, 10.0) ++ ~hsHandle.(\record, 1, 10.5);
~t.(~c.indexOf(\t_mark).isNil, "Record within 1 s of load: ignored (stored states arrive at once)", ~c);
~c = ~hsHandle.(\record, 0, 11.5);
~t.(~has.(~c, \t_mark, 1), "Record: a change of its latch = a mark", ~c);
~c = ~hsHandle.(\record, 0, 11.505);
~t.(~c.indexOf(\t_mark).isNil, "Record: a repeated value is no mark", ~c);
~c = ~hsHandle.(\record, 1, 12);
~t.(~has.(~c, \t_mark, 1), "Record: the next change = the next mark", ~c);
~c = ~hsHandle.(\reset, 1, 12.1);
~t.(~has.(~c, \t_reset, 1), "Reset: a rise", ~c);
~c = ~hsHandle.(\reset, 1, 12.105);
~t.(~c.indexOf(\t_reset).isNil, "Reset held: once", ~c);
~hsHandle.(\reset, 0, 12.2);
~c = ~hsHandle.(\filestate, 1, 12.3);
~t.(~has.(~c, \t_save, 1), "File button: save", ~c);
~hsHandle.(\filestate, 0, 12.4);
~c = ~hsHandle.(\filestate, 1, 12.5);
~t.(~has.(~c, \t_save, 1), "File button again: save again (no gap for the button)", ~c);
~c = ~hsHandle.(\filegate, 1, 13);
~t.(~has.(~c, \t_save, 1), "File jack: save", ~c);
~hsHandle.(\filegate, 0, 13.1);
~c = ~hsHandle.(\filegate, 1, 20);
~t.(~c.indexOf(\t_save).isNil, "File jack again within 30 s: ignored", ~c);
~hsHandle.(\filegate, 0, 20.1);
~c = ~hsHandle.(\filegate, 1, 43.5);
~t.(~has.(~c, \t_save, 1), "File jack after 30 s: save", ~c);
~c = ~hsHandle.(\freeze, 1, 44);
~t.(~has.(~c, \pause, 1), "Freeze latch: pause", ~c);
~c = ~hsHandle.(\freezegate, 1, 44) ++ ~hsHandle.(\freeze, 0, 44);
~t.(~hsState[\pause] == 1, "Freeze: the jack high keeps it paused with the latch off", ~hsState[\pause]);
~c = ~hsHandle.(\freezegate, 0, 44.1);
~t.(~has.(~c, \pause, 0), "Freeze jack low, latch off: playing", ~c);
~c = ~hsHandle.(\source, 1, 45);
~t.(~has.(~c, \protect, 1), "Source latch: protect", ~c);
~c = ~hsHandle.(\source, 0, 45.1) ++ ~hsHandle.(\sourcegate, 1, 45.1);
~t.(~hsState[\protect] == 1, "Source jack high: protect", ~hsState[\protect]);
~c = ~hsHandle.(\sourcegate, 0, 45.2);
~t.(~has.(~c, \protect, 0), "Source jack low, latch off: recording", ~c);

// --- the jog ---
~hsReset.(50);
~c = ~hsHandle.(\pitchsteps, 3, 50.5);
~t.(~c.indexOf(\jog).isNil, "jog within 1 s of load: ignored", ~c);
~c = ~hsHandle.(\pitchsteps, 1, 52);
~t.(~has.(~c, \jog, ~hsState[\jogStep]), "jog: one slow step = the step size (alt Window default ~42 ms)", ~c);
~c = ~hsHandle.(\pitchsteps, -2, 53);
~t.(~near.(~hsState[\jog], -1 * ~hsState[\jogStep]), "jog: anticlockwise = back", ~hsState[\jog]);
~hsReset.(60);
~j0 = 0;
20.do { |i| ~hsHandle.(\pitchsteps, 2, 62 + (i * 0.0053)) };
~t.(~hsState[\jog] > (40 * ~hsState[\jogStep] * 4), "jog: spun fast (2 steps a pass) = accelerated", ~hsState[\jog] / ~hsState[\jogStep]);
~hsState[\jog] = 499.99;
~hsHandle.(\pitchsteps, 1, 70);
~t.(~hsState[\jog] < -499 and: { ~hsState[\jog] >= -500 }, "jog: the running total wraps into [-500, 500)", ~hsState[\jog]);

// --- alt layer ---
~hsReset.(80);
~c = ~hsHandle.(\start_alt, 0.9, 81) ++ ~hsHandle.(\start_alt, 0.905, 81.005);
~t.(~c.indexOf(\range).isNil, "alt Start: a stored value does nothing (pickup)", ~c);
~c = ~hsHandle.(\start_alt, 0.95, 81.01);
~t.(~has.(~c, \range, 60), "alt Start: turned, clockwise third = 1 min range", ~c);
[0.9, 0.7, 0.5].do { |v, i| ~hsHandle.(\start_alt, v, 81.02 + (i * 0.005)) };
~t.(~hsState[\range] == 300, "alt Start: middle third = 5 min", ~hsState[\range]);
~c = ~hsHandle.(\start_alt, 0.0, 81.04);
~t.(~hsState[\range] == 1800, "alt Start: a jump over 0.2 (the alt reset) = back to the default, 30 min", ~hsState[\range]);
~hsHandle.(\size_alt, 0.9, 82); ~hsHandle.(\size_alt, 1, 82.005);
~t.(~near.(~hsState[\seam], 0.2), "alt Size: seam fade 200 ms at full", ~hsState[\seam]);
~hsHandle.(\density_alt, 0.5, 83); ~c = ~hsHandle.(\density_alt, 0.4, 83.005) ++ ~hsHandle.(\density_alt, 0.0, 83.01);
~t.(~near.(~hsState[\spacing], ~hsAltMap[\density_alt][1].(~hsAltDefaults[\density_alt])), "alt Density: a jump to 0 = the default spacing", ~hsState[\spacing]);
~hsHandle.(\density_alt, 0.5, 84); ~hsHandle.(\density_alt, 0.55, 84.005);
~t.(~near.(~hsState[\spacing], 0.15 * (1200 ** 0.55)), "alt Density: ghost spacing 0.15 s * 1200^v", ~hsState[\spacing]);
~hsHandle.(\window_alt, 0.5, 85); ~hsHandle.(\window_alt, 0.6, 85.005);
~t.(~near.(~hsState[\jogStep], 0.025 * (80 ** 0.6)), "alt Window: jog step 25 ms * 80^v", ~hsState[\jogStep]);
~hsHandle.(\blend_alt, 0.5, 86); ~c = ~hsHandle.(\blend_alt, 0.55, 86.005);
~t.(~has.(~c, \level, 2 ** 0.55), "alt Blend: the past's level, 2^v (to +6 dB)", ~c);
~hsHandle.(\overlap_alt, 0.5, 87); ~c = ~hsHandle.(\overlap_alt, 0.45, 87.005);
~t.(~has.(~c, \hiss, 0.45), "alt Overlap: hiss", ~c);
~hsHandle.(\pitch_alt, 0.7, 88); ~c = ~hsHandle.(\pitch_alt, 0.75, 88.005);
~t.(~near.(~hsState[\fine], 0.5) and: { ~has.(~c, \semis, 0.5) }, "alt Pitch: fine tune (v - 0.5) * 2 semitones, added to the jack", ~c);
~c = ~hsHandle.(\pitch_alt, 0.76, 88.5);
~t.(~c.isEmpty, "alt: after 150 ms quiet (Source let go) a new stream starts over (pickup)", ~c);
~hsReset.(0);
~t.(~hsState[\range] == 1800 and: { ~hsState[\level] == 1 } and: { ~hsState[\hiss] == 0 } and: { ~hsState[\fine] == 0 },
	"alt defaults: 30 min, 0 dB, no hiss, in tune", [~hsState[\range], ~hsState[\level], ~hsState[\hiss], ~hsState[\fine]]);

// --- the save's segments and names ---
~sg = ~hsSaveSegments.(60000, 100000, 65536, 8);
~t.(~sg == [[0, 0, 60000, 5536], [5536, 1, 0, 65536], [71072, 2, 0, 28928]], "save: a span across chunk boundaries -> per-chunk copies", ~sg);
~sg = ~hsSaveSegments.(500000, 40000, 65536, 8);
~t.(~sg == [[0, 7, 41248, 24288], [24288, 0, 0, 15712]], "save: a span across the ring's end wraps to chunk 0", ~sg);
~t.(~hsSaveSegments.(0, 65536, 65536, 8) == [[0, 0, 0, 65536]], "save: exactly one chunk", ~hsSaveSegments.(0, 65536, 65536, 8));
~dir = "%(dir)s/names";
File.mkdir(~dir);
~t.(PathName(~hsNextName.(~dir)).fileName == "hs_001.wav", "save: the first file is hs_001.wav", ~hsNextName.(~dir));
File.use(~dir +/+ "hs_007.wav", "w", { |f| f.write("x") });
File.use(~dir +/+ "hs_002.wav", "w", { |f| f.write("x") });
~t.(PathName(~hsNextName.(~dir)).fileName == "hs_008.wav", "save: then the highest number + 1", ~hsNextName.(~dir));

// --- scores through the module's scsynth: the patch's own SynthDef and ~hsHandle ---
~def = ~hsDef.value;
~nset = { |t, changes| [t, [\n_set, 1000] ++ changes] };
~mk = { |events, extra, total|
	var sc, init;
	~hsReset.(-10);
	init = events.select { |e| e[0] == 0 };
	init.do { |e| ~hsHandle.(e[1], e[2], -10) };
	sc = [[0.0, [\d_recv, ~def.asBytes]] ++ (0..%(nch)s - 1).collect { |i| [\b_alloc, i, %(cf)s, 2] }
		++ [[\s_new, \hindsight, 1000, 0, 0, \first, 0, \nb, %(nch)s] ++ ~hsArgs.value ++ extra]];
	events.reject { |e| e[0] == 0 }.do { |e|
		var c;
		if(e[1] == \raw, { sc = sc.add([e[0], e[2]]) }, {
			c = ~hsHandle.(e[1], e[2], e[0]);
			if(c.notEmpty, { sc = sc.add(~nset.(e[0], c)) });
		});
	};
	sc.add([total, [\c_set, 0, 0]])
};
~knob = { |sec, range| (log(1 + (sec * 1049 / range)) / log(1050)) };
// calib: the coded ramp
~save = { |t, start, len, bufnum, path|
	[[t, [\b_alloc, bufnum, len, 2]]] ++ ~hsSaveSegments.(start, len, %(cf)s, %(nch)s).collect { |g|
		[t, [\b_gen, bufnum, "copy", g[0], g[1], g[2], g[3]]] } ++ [[t, [\b_write, bufnum, path, "wav", "int24"]]]
};
~ev = [[0, \start, 0.4], [0, \blend, 0.5], [0, \speed, 0.5], [0, \start_alt, 0.95], [0, \start_alt, 0.95],
	[3.0, \blend, 1], [4.0, \start, ~knob.(2.0, 20)],
	[6.0, \record, 1], [6.5, \record, 0], [8.0, \size, 0.7], [9.0, \record, 1], [9.5, \reset, 1], [9.51, \reset, 0]];
~ev = ~ev ++ ~save.(11.8, 60000, 100000, 100, "%(wdir)s/save_a.wav").collect { |c| [c[0], \raw, c[1]] };
~ev = ~ev ++ ~save.(11.8, 500000, 40000, 101, "%(wdir)s/save_b.wav").collect { |c| [c[0], \raw, c[1]] };
// the record latch starts at 0 (its stored state, before priming)
~ev = [[0, \record, 0]] ++ ~ev;
Score(~mk.(~ev, [\range, 20], 12.0)).writeOSCFile("%(dir)s/score_calib.osc");
// sine: Pitch +12, then back
~ev = [[0, \blend, 1], [1.0, \pitch, 0.6 + (12/60)], [2.0, \pitch, 0.6]];
Score(~mk.(~ev, [], 3.0)).writeOSCFile("%(dir)s/score_sine.osc");
// noise: tone dark (1-2 s), bright (2-3 s), flat; Start 5 s back at 7 s with age 0; age 1 + hiss, then Start
// 10 s back at 10.5 s (it plays 0.5 s.. of the input: the gap at 1.5-1.6 s comes back at 11.5 s)
~ev = [[0, \blend, 1], [0, \start, 0], [1.0, \window, 0], [2.0, \window, 1], [3.0, \window, 0.5],
	[7.0, \start, ~knob.(5.0, 20)], [10.0, \overlap, 1], [10.0, \overlap_alt, 0.9], [10.005, \overlap_alt, 1.0],
	[10.5, \start, ~knob.(10.0, 20)]];
Score(~mk.(~ev, [\range, 20], 13.0)).writeOSCFile("%(dir)s/score_noise.osc");
// clicks: jumps, jogs, a loop clocked by Reset, Freeze, Speed
~ev = [[0, \blend, 1], [0, \record, 0], [2.0, \start, ~knob.(1.0, 20)], [2.6, \start, ~knob.(1.7, 20)]];
(0..9).do { |i| ~ev = ~ev ++ [[3.0 + (i * 0.02), \pitchsteps, -3]] };
~ev = ~ev ++ [[4.0, \record, 1], [4.3, \record, 0]];
(0..7).do { |i| ~ev = ~ev ++ [[4.5 + (i * 0.25), \reset, 1], [4.5 + (i * 0.25) + 0.01, \reset, 0]] };
~ev = ~ev ++ [[6.6, \record, 1], [6.8, \freeze, 1], [7.4, \freeze, 0], [8.0, \speed, 0.8], [8.6, \speed, 0.3], [9.2, \speed, 0.5]];
Score(~mk.(~ev, [\range, 20], 10.0)).writeOSCFile("%(dir)s/score_clicks.osc");
("HSIGHT DONE " ++ ~bad).postln;
~bad.exit;
)
"""

LIVE = r"""(
Server.local.options.numInputBusChannels = 2;
Server.local.options.numOutputBusChannels = 2;
s = Server.default;
s.volume.mute;                                      // silent on the PC's speakers (the owner, 2026-12-27)
~hsSeconds = 20;                                    // one 2^22-frame buffer on the PC
~hsSaveDir = "%(savedir)s";
("HSL port " ++ thisProcess.openUDPPort(3000)).postln;
OSCdef(\hsl_quit, { ("HSL state " ++ ~hsArgs.value).postln; "HSL done".postln; s.quit;
	AppClock.sched(1, { 0.exit }) }, '/hsl/quit', recvPort: 3000);
// the save path without the UGen: a reply as the synth would send it, for a 1 s span across the ring's end
OSCdef(\hsl_save, { var cf = ~hsChunkFrames, sr = s.sampleRate, start = cf - (sr / 2).asInteger;
	("HSL fake save at " ++ start).postln;
	~hsSave.([\hs_save, 1000, -1, 1, (start / 65536).floor, start %% 65536, (sr / 65536).floor, sr %% 65536, cf / sr]);
}, '/hsl/save', recvPort: 3000);
"%(patch)s".load;
)
"""


def render(work, name, score, inp):
    plugdir = os.path.join(work, "plugins")
    os.makedirs(plugdir, exist_ok=True)
    with open(PLUGIN, "rb") as a, open(os.path.join(plugdir, "Hindsight.so"), "wb") as b:
        b.write(a.read())
    bundle = st.WSL_HOME + "/sc_linkcheck/bundle"
    out = os.path.join(work, name + ".wav")
    if os.path.exists(out):
        os.remove(out)
    cmd = ["wsl", "-u", "andy", "--", "qemu-arm-static", "-L", st.WSL_HOME + "/armroot",
           "-E", "LD_LIBRARY_PATH=" + bundle, bundle + "/scsynth",
           "-N", st.wsl_path(os.path.join(work, score)), st.wsl_path(os.path.join(work, inp)), st.wsl_path(out),
           str(SR), "WAV", "float", "-i", "2", "-o", "2", "-z", "64",
           "-U", st.WSL_HOME + "/sc_linkcheck/plugins:" + st.wsl_path(plugdir)]
    r = subprocess.run(cmd, capture_output=True, timeout=1800)
    log = (r.stdout + r.stderr).decode("utf-8", "replace").replace("\0", "")
    with open(os.path.join(work, name + ".log"), "w") as f:
        f.write(log)
    ok = r.returncode == 0 and os.path.isfile(out)
    check(ok, "%s: the module's scsynth (qemu) rendered the patch's SynthDef" % name, "rc=%s" % r.returncode)
    if not ok:
        print(log[-3000:])
        return None, log
    bad = [l for l in log.splitlines() if ("Hindsight" in l and "tape of" not in l) or "not installed" in l
           or "FAILURE" in l]
    check(not bad, "%s: no UGen or command errors in the server log" % name, bad[:2])
    return st.read_wav(out).astype(np.float64), log


def seg(x, a, b):
    return x[int(a * SR):int(b * SR)]


def exact(y, a, b, delay):
    """output samples [a, b) s == the coded input `delay` frames earlier, both channels (bit-exact in float)"""
    k = np.arange(int(a * SR), int(b * SR))
    want = code(k - delay).astype(np.float32).astype(np.float64)
    return bool(np.array_equal(y[k, 0], want) and np.array_equal(y[k, 1], -want))


def decode_delay(y, k):
    idx = y[k, 0] * 2.0 * CODE
    d = (k % CODE) - idx
    return d + CODE if d < -0.5 else d


def calib(work):
    n = int(12.0 * SR)
    k = np.arange(n)
    x = code(k)
    st.write_wav(os.path.join(work, "in_calib.wav"), np.stack([x, -x], axis=1).astype(np.float32))
    y, log = render(work, "calib", "score_calib.osc", "in_calib.wav")
    if y is None:
        return
    check("tape of 8 buffers x 65536 frames" in log, "calib: the UGen found its 8 chunk buffers", "")
    check(exact(y, 0.0, 2.9, 0), "calib: live at blend 0.5 = the input, bit-exact")
    check(exact(y, 3.1, 3.99, 0), "calib: live at blend 1 (past = live) = the input, bit-exact (after Blend's lag)")
    d = decode_delay(y, int(5.0 * SR))
    want = round(20 * (np.exp(np.log(1050) * (np.log(1 + 2.0 * 1049 / 20) / np.log(1050))) - 1) / 1049 * SR)
    check(abs(d - (want - 1)) < 1.5, "calib: Start = 2.0 s back (decoded delay, s)", "%.5f" % (d / SR))
    check(exact(y, 4.1, 5.99, int(round(d))), "calib: then the past at 1x, bit-exact")
    L = y[:, 0]
    a, b = int(6.6 * SR), int(7.9 * SR)
    check(np.array_equal(L[a:b], L[a - 24000:b - 24000]), "calib: Record twice = the 0.5 s between repeats exactly")
    a, b = int(8.4 * SR), int(8.95 * SR)
    check(np.array_equal(L[a:b], L[a - 12000:b - 12000]), "calib: Size = 1/2: repeats every 0.25 s")
    sl = np.diff(L[int(9.1 * SR):int(9.45 * SR)]) * 2 * CODE
    sl = sl[np.abs(sl) < 1000]
    check(np.allclose(sl, 1.0, atol=1e-3), "calib: Record again = loop off, plays on at 1x")
    check(exact(y, 9.6, 11.7, 0), "calib: Reset = back to now, bit-exact")
    # the saves: each file = the input samples of its span (span b wraps the ring: frames 500000.. then 0..)
    for name, start, length in (("save_a", 60000, 100000), ("save_b", 500000, 40000)):
        p = os.path.join(work, name + ".wav")
        if not os.path.isfile(p):
            check(False, "calib: %s.wav written (b_write)" % name)
            continue
        w, bits = read_wav_any(p)
        want = code(np.arange(start, start + length))
        ok = w.shape == (length, 2) and bits == 24
        err = float(np.max(np.abs(w[:, 0] - want)) + np.max(np.abs(w[:, 1] + want))) if ok else -1
        check(ok and err < 2.0 / (1 << 23), "calib: %s = 24-bit stereo, the span's input samples (max error)" % name,
              "%s %s %.2g" % (w.shape, bits, err))


def sine(work):
    n = int(3.0 * SR)
    t = np.arange(n) / SR
    x = 0.4 * np.sin(2 * np.pi * 440 * t)
    st.write_wav(os.path.join(work, "in_sine.wav"), np.stack([x, x], axis=1).astype(np.float32))
    y, _ = render(work, "sine", "score_sine.osc", "in_sine.wav")
    if y is None:
        return
    fr = st.zc_freq(seg(y[:, 0], 1.3, 1.9))
    check(abs(1200 * np.log2(fr / 880.0)) < 10, "sine: Pitch jack +1 V = an octave up (880 Hz, cents)",
          "%.1f" % (1200 * np.log2(fr / 880.0)))
    a, b = int(2.3 * SR), int(2.9 * SR)
    check(np.max(np.abs(y[a:b, 0] - x[a:b])) < 1e-6, "sine: back to the click = exact again (crossfaded out)",
          "%.2g" % np.max(np.abs(y[a:b, 0] - x[a:b])))


def band_ratio(x):
    """high (4-12 kHz) over low (100-500 Hz) power, dB"""
    f = np.fft.rfftfreq(len(x), 1 / SR)
    p = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
    hi = p[(f > 4000) & (f < 12000)].mean()
    lo = p[(f > 100) & (f < 500)].mean()
    return 10 * np.log10(hi / lo)


def hf_ratio(x):
    """very high (12-20 kHz) over mid (1-4 kHz) power, dB"""
    f = np.fft.rfftfreq(len(x), 1 / SR)
    p = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
    return 10 * np.log10(p[(f > 12000) & (f < 20000)].mean() / p[(f > 1000) & (f < 4000)].mean())


def noise(work):
    n = int(13.0 * SR)
    rng = np.random.default_rng(3)
    x = 0.3 * rng.standard_normal((n, 2))
    x[int(1.5 * SR):int(1.6 * SR)] = 0    # a gap, heard back at 11.5 s (10 s back)
    st.write_wav(os.path.join(work, "in_noise.wav"), x.astype(np.float32))
    y, _ = render(work, "noise", "score_noise.osc", "in_noise.wav")
    if y is None:
        return
    L = y[:, 0]
    flat = band_ratio(seg(L, 3.2, 5.8))
    dark = band_ratio(seg(L, 1.1, 1.45))
    bright = band_ratio(seg(L, 2.1, 2.9))
    check(dark < flat - 8, "noise: Window CCW = dark (high/low vs flat, dB)", "%.1f" % (dark - flat))
    check(bright > flat + 8, "noise: Window CW = bright (high/low vs flat, dB)", "%.1f" % (bright - flat))
    check(abs(flat) < 1.5, "noise: Window at noon = flat white noise (high/low, dB)", "%.1f" % flat)
    young = band_ratio(seg(L, 7.2, 9.8))
    check(abs(young) < 1.5, "noise: 5 s back with age 0 = the noise unchanged (dB)", "%.1f" % young)
    hf_flat, hf_old = hf_ratio(seg(L, 3.2, 5.8)), hf_ratio(seg(L, 10.65, 11.45))
    check(hf_old < hf_flat - 3, "noise: age full at 10 s back = the top end worn (12-20 kHz vs flat, dB)",
          "%.1f" % (hf_old - hf_flat))
    # hiss: the input's gap (1.5-1.6 s) comes back at 11.5 s, 10 s back: what's left there is hiss
    h = float(np.sqrt(np.mean(seg(L, 11.52, 11.58) ** 2)))
    check(1e-4 < h < 0.05, "noise: hiss on the aged past, in a silent stretch (rms)", "%.4f" % h)


def clicks(work):
    n = int(10.0 * SR)
    t = np.arange(n) / SR
    x = 0.4 * np.sin(2 * np.pi * 220 * t)
    st.write_wav(os.path.join(work, "in_clicks.wav"), np.stack([x, x], axis=1).astype(np.float32))
    y, _ = render(work, "clicks", "score_clicks.osc", "in_clicks.wav")
    if y is None:
        return
    check(np.isfinite(y).all() and np.max(np.abs(y)) < 1.0, "clicks: finite, below full scale", "%.3f" % np.max(np.abs(y)))
    v = y[:, 0]
    d2 = np.zeros(len(v))
    d2[1:-1] = np.abs(v[2:] - 2 * v[1:-1] + v[:-2])
    om = 2 * np.pi * 220 / SR
    ref = om * om * 0.4
    t = np.arange(len(v)) / SR
    # the jog (3.0-3.95 s) scrubs at up to 12x: the 220 Hz sine becomes a ~2.6 kHz tone, its corners ~144x the
    # sine's own, so it is judged apart. Elsewhere crossfades between phases of the same sine keep corners a few
    # times the sine's at worst; a raw jump would be ~ 0.8 / ref = thousands
    outside = ((t > 0.5) & (t < 2.95)) | ((t > 3.95) & (t < 9.9))
    worst = float(np.max(d2[outside]) / ref)
    check(worst < 4, "clicks: Start jumps, a clocked loop, Freeze, Speed: the sharpest corner vs the sine's",
          "%.1f" % worst)
    # the jog runs into the start of the tape (3 s recorded): the head must never sit on one sample (DC)
    run, longest = 0, 0
    for k in range(int(2.95 * SR), int(4.5 * SR)):
        if v[k] == v[k - 1] and abs(v[k]) > 1e-4:
            run += 1
            longest = max(longest, run)
        else:
            run = 0
    check(longest < 48, "clicks: the jog into the start of the tape: no stuck sample (longest run)", longest)


def live_test(work):
    import socket
    import threading
    import time
    sys.dont_write_bytecode = True
    sys.path.insert(0, os.path.join(st.REPO, "firmware", "src", "QB_Nebulae_V2", "Code", "nebulae"))
    import scsender
    scd = os.path.join(work, "live.scd")
    conf = os.path.join(work, "sclang_conf.yaml")
    savedir = os.path.join(work, "saves")
    shutil.rmtree(savedir, ignore_errors=True)
    with open(scd, "w") as f:
        f.write(LIVE % {"patch": PATCH.replace("\\", "/"), "savedir": savedir.replace("\\", "/")})
    env = dict(os.environ, PATH=st.SC_DIR + os.pathsep + os.environ.get("PATH", ""))
    proc = subprocess.Popen([st.SCLANG, "-l", conf, scd], cwd=st.SC_DIR, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, errors="replace")
    lines = []
    threading.Thread(target=lambda: [lines.append(l.rstrip()) for l in proc.stdout], daemon=True).start()

    def wait_for(text, timeout):
        end = time.time() + timeout
        while time.time() < end:
            if any(text in l for l in lines):
                return True
            time.sleep(0.05)
        return False

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        check(wait_for("23_sc_hindsight running", 90), "live: the patch boots on the PC")
        time.sleep(1.2)
        for name, v in [("start", 0.3), ("size", 0.7), ("density", 0.5), ("overlap", 0.4), ("window", 0.6),
                        ("blend", 0.8), ("speed", 0.8), ("pitch", 0.6 + 7 / 60.0), ("pitchsteps", -2),
                        ("freeze", 1), ("freezegate", 0), ("source", 1), ("sourcegate", 0), ("record", 1),
                        ("record", 0), ("reset", 1), ("reset", 0), ("filegate", 0),
                        ("start_alt", 0.3), ("start_alt", 0.5)]:
            sock.sendto(scsender.osc_message("/neb/" + name, v), ("127.0.0.1", 3000))
            time.sleep(0.03)
        time.sleep(0.5)
        sock.sendto(scsender.osc_message("/hsl/save", 0), ("127.0.0.1", 3000))
        check(wait_for("sc_hindsight saved", 20), "live: the save path (mkdir, name, copy, write) on a faked reply")
        time.sleep(0.3)
        sock.sendto(scsender.osc_message("/hsl/quit", 0), ("127.0.0.1", 3000))
        wait_for("HSL done", 10)
    finally:
        try:
            proc.wait(timeout=20)
        except subprocess.TimeoutExpired:
            proc.kill()
    state = next((l for l in lines if l.startswith("HSL state")), "")
    print("     | " + state[:240])
    items = state.partition("[")[2].rstrip(" ]").split(",")
    got = {}
    for k, v in zip(items[0::2], items[1::2]):
        try:
            got[k.strip()] = float(v)
        except ValueError:
            pass
    want = dict(start=0.3, loopFrac=0.5, tone=0.6, blend=0.8, rate=2 ** ((0.8 - 0.625) / 0.375), semis=7.0, pause=1,
                protect=1, range=300)
    missing = [k for k, v in want.items() if k not in got or abs(got[k] - v) > 1e-4]
    check(not missing, "live: the state after the controls (knobs, Speed, Pitch, latches, alt Start picked up)", missing)
    check(got.get("jog", 0) < 0, "live: the jog moved back", got.get("jog"))
    saved = os.path.join(savedir, "hs_001.wav")
    if os.path.isfile(saved):
        w, bits = read_wav_any(saved)
        check(w.shape[1] == 2 and bits == 24 and abs(w.shape[0] - 48000) <= 4100,
              "live: hindsight/hs_001.wav = 24-bit stereo, the span's length (1 s)", "%s %s" % (w.shape, bits))
    else:
        check(False, "live: hs_001.wav written in the save folder", savedir)
    bad = [l for l in lines if "ERROR" in l and "not found" not in l and "not installed" not in l]
    check(not bad, "live: no sclang errors (the missing Windows plugin aside)", bad[:3])


def main():
    work = os.path.abspath([a for a in sys.argv[1:] if not a.startswith("--")][0]) if any(
        not a.startswith("--") for a in sys.argv[1:]) else tempfile.mkdtemp(prefix="sc_hindsight_")
    os.makedirs(work, exist_ok=True)
    shutil.rmtree(os.path.join(work, "names"), ignore_errors=True)    # the file-name test starts empty
    print("work dir:", work)
    scd = os.path.join(work, "logic.scd")
    conf = os.path.join(work, "sclang_conf.yaml")
    with open(scd, "w") as f:
        f.write(LOGIC % {"patch": PATCH.replace("\\", "/"), "dir": work.replace("\\", "/"), "cf": CF, "nch": NCH,
                         "wdir": st.wsl_path(work)})
    with open(conf, "w") as f:
        f.write(st.CONF % st.CLASSES.replace("\\", "/"))
    env = dict(os.environ, PATH=st.SC_DIR + os.pathsep + os.environ.get("PATH", ""))
    r = subprocess.run([st.SCLANG, "-l", conf, scd], cwd=st.SC_DIR, env=env, capture_output=True, text=True,
                       timeout=120, errors="replace")
    out = r.stdout + r.stderr
    for l in out.splitlines():
        if l.startswith("HSIGHT ok") or l.startswith("HSIGHT FAIL"):
            what, _, val = l[11:].partition(" | ")
            check(l.startswith("HSIGHT ok"), "logic: " + what.strip(), val[:60])
    done = any(l.startswith("HSIGHT DONE") for l in out.splitlines())
    errs = [l for l in out.splitlines() if "ERROR" in l]
    check(done and not errs, "logic: the patch loads in sclang 3.10.4 without errors", errs[:2])
    if not done:
        print(out[-3000:])
        return 1
    if "--logic" not in sys.argv:
        calib(work)
        sine(work)
        noise(work)
        clicks(work)
        live_test(work)
    bad = results.count(False)
    print("%s: %d of %d failed" % ("FAILED" if bad else "PASSED", bad, len(results)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
