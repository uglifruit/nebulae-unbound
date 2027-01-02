// nebconfigbegin
// pitchsteps,hold
// ignoregate,freeze,source
// gatelevels,freeze,source,file
// size_alt,0.18
// density_alt,0.35
// window_alt,0.12
// pitch_alt,0.5
// nebconfigend
/*
23_sc_hindsight: the last 30 minutes, in hindsight. The owner's pick "Time machine. Go!" (2026-12-28, five
walk-through steps, docs/HINDSIGHT.md). MIT. Needs the sc_runtime.tgz that carries our Hindsight UGen and firmware
uf2_18 (the config chunk above: the Pitch encoder's raw steps with its position held at the click, so the pitch
value is the V/oct jack alone; Freeze's and Source's jacks as levels, not toggles; File's jack level).

It records the stereo input all the time into a 30-minute tape in RAM (21 SC buffers of 2^22 frames: the Hindsight
UGen treats them as one ring, with exact positions). The input passes through live; a playhead travels into the
past and plays on from there; Blend mixes the two.

  Start           how far back: now · 10 s · 1 min · 5 min · 30 min (curved; CV scans the past)
  Pitch encoder   jog: nudges the playhead (clockwise = later), audible tape scrubbing with inertia
  Pitch jack      transpose the past, 1V/oct, its place in time kept (a pitch shifter)
  Speed           tape speed: 1x between the clicks, up to 2x, down through a stop to -2x
  Size            loop size: the marked loop shrunk from its in point (1, 1/2, 1/4, 1/8, 1/16)
  Density         ghosts: echoes from further back bleed in
  Overlap         age: the further back, the more worn (duller, wow); 0 = perfect recall
  Window          tone of the past: dark - flat at noon - bright
  Blend           live / past
  Record          in, then out (the span loops), then loop off (button or jack)
  File            save: the loop, or the last minute up to the playhead, to hindsight/hs_NNN.wav on the stick (the
                  jack saves too, at most once every 30 s)
  Source          protect: lit = recording stops, the tape you have is kept (jack: while high)
  Reset           back to now; looping: the loop's start (a clock keeps the loop in time)
  Freeze          pause the playhead (jack: while high)
  alt (hold Source; each acts once its knob moves): Start = range 30 / 5 / 1 min, Size = loop seam fade, Density =
    ghost spacing, Overlap = hiss, Window = jog sensitivity, Blend = the past's level (to +6 dB), Pitch = fine tune
    +-1 semitone; alt Speed = input gain (the module's own)

How it is built: OSC /neb/<name> (port 3000) goes to ~hsHandle, a function of the control state that returns the
synth settings to change (as 20_sc_spectral); with ~nrtTest set, only the functions and the SynthDef are defined
(tools/sc_hindsight_tests.py).
*/
~hsCls = \Hindsight.asClass;
~hsSeconds = ~hsSeconds ? 1800;           // the tape (whole chunks: 21 x 2^22 frames = 30.6 min at 48 kHz)
~hsChunkFrames = ~hsChunkFrames ? (2 ** 22);
~hsSaveDir = ~hsSaveDir ? "/mnt/memory/hindsight";
~hsJackSaveGap = 30;                       // s between saves from the File jack

// ---- curves --------------------------------------------------------------------------------------------------------
// Speed: 1x between the clicks (0.375 .. 0.625); up to 2x at the right end; left: 1x -> 0 by 0.21, a stop zone
// 0.17 .. 0.21, then reverse to -2x at the left end
~hsRate = { |v|
	case
	{ v >= 0.625 } { 2 ** ((v.min(1) - 0.625) / 0.375) }
	{ v >= 0.375 } { 1 }
	{ v >= 0.21 } { (v - 0.21) / 0.165 }
	{ v >= 0.17 } { 0 }
	{ -2 * ((0.17 - v.max(0)) / 0.17) }
};
~hsLoopFrac = { |v| [1/16, 1/8, 1/4, 1/2, 1].at((v.clip(0, 1) * 5).floor.asInteger.clip(0, 4)) };
~hsGhosts = { |v| if(v < 0.02, { 0 }, { ((v - 0.02) / 0.98).clip(0, 1).squared }) };
~hsAge = { |v| if(v < 0.02, { 0 }, { ((v - 0.02) / 0.98).clip(0, 1) }) };
~hsSemis = { |pitch| (pitch - 0.6) * 60 };   // the jack, 1V/oct (uf2_18 holds the knob at its click, 0.6)
~hsAltDefaults = (start_alt: 0, size_alt: 0.18, density_alt: 0.35, overlap_alt: 0, window_alt: 0.12, blend_alt: 0,
	pitch_alt: 0.5);
~hsAltMap = (
	start_alt: [\range, { |v| [1800, 300, 60].at((v.clip(0, 1) * 3).floor.asInteger.clip(0, 2)) }],
	size_alt: [\seam, { |v| 0.01 * (20 ** v.clip(0, 1)) }],                 // 10 .. 200 ms
	density_alt: [\spacing, { |v| 0.15 * (1200 ** v.clip(0, 1)) }],         // 0.15 s .. 3 min
	overlap_alt: [\hiss, { |v| v.clip(0, 1) }],
	window_alt: [\jogStep, { |v| 0.025 * (80 ** v.clip(0, 1)) }],          // 25 ms .. 2 s a step
	blend_alt: [\level, { |v| 2 ** v.clip(0, 1) }],                         // 0 .. +6 dB
	pitch_alt: [\fine, { |v| ((v - 0.5) * 2).clip(-1, 1) }]                 // +-1 semitone
);

~hsReset = { |now = 0|
	~hsState = (start: 0, range: 1800, jog: 0, rate: 1, pause: 0, protect: 0, loopFrac: 1, seam: 0.02, ghosts: 0,
		spacing: 1, age: 0, hiss: 0, tone: 0.5, semis: 0, blend: 0.5, level: 1,
		jogStep: 0.04, fine: 0, pitchSemis: 0,
		freezeLatch: 0, freezeGate: 0, srcLatch: 0, srcGate: 0, lastRec: nil, lastReset: 0, lastFile: 0,
		lastFileGate: 0, lastJackSave: -1000, loaded: now, jogT: -1, jogRate: 0, gotSteps: false);
	~hsAltMap.keysValuesDo { |k, m| ~hsState[m[0]] = m[1].(~hsAltDefaults[k]) };
	~hsPicks = ();
};
~hsReset.value;

// pickup (as 20_sc_spectral): an alt value does nothing until its knob moves 0.02 from where its stream started.
// Alt values stream only while Source is held: 150 ms quiet starts a new stream. A jump over 0.2 inside a stream
// (the alt reset: Pitch clicked while Source is held) puts that setting back to its default.
~hsPick = { |name, v, now|
	var p = ~hsPicks[name], reset = false;
	if(p.notNil and: { now - p[\t] <= 0.15 } and: { (v - p[\last]).abs > 0.2 }, { reset = true });
	if(p.isNil or: { now - p[\t] > 0.15 } or: { reset }, { p = (base: v, live: false) });
	p[\t] = now;
	p[\last] = v;
	if(p[\live].not and: { (v - p[\base]).abs > 0.02 }, { p[\live] = true });
	~hsPicks[name] = p;
	if(reset, { \reset }, { p[\live] })
};

// the jog: raw encoder steps -> seconds, faster when spun (steps a second / 40, 1x .. 16x)
~hsJogSeconds = { |steps, now|
	var st = ~hsState, dt = now - st[\jogT], inst, accel;
	inst = steps.abs / dt.max(0.0053);
	st[\jogRate] = if(dt > 0.15, { inst }, { (0.6 * st[\jogRate]) + (0.4 * inst) });
	st[\jogT] = now;
	accel = (st[\jogRate] / 40).clip(1, 16);
	steps * st[\jogStep] * accel
};

~hsKeys = [\start, \range, \jog, \rate, \pause, \protect, \loopFrac, \seam, \ghosts, \spacing, \age, \hiss, \tone,
	\semis, \blend, \level];
~hsArgs = { ~hsKeys.collect { |k| [k, ~hsState[k]] }.flatten };

// one control value in; returns the synth settings that change (\t_mark / \t_reset / \t_save = triggers)
~hsHandle = { |name, v, now|
	var st = ~hsState, before = ~hsArgs.value, after, out = [], primed = (now - st[\loaded]) > 1.0;
	switch(name,
		\start, { st[\start] = v.clip(0, 1) },
		\size, { st[\loopFrac] = ~hsLoopFrac.(v) },
		\density, { st[\ghosts] = ~hsGhosts.(v) },
		\overlap, { st[\age] = ~hsAge.(v) },
		\window, { st[\tone] = v.clip(0, 1) },
		\blend, { st[\blend] = v.clip(0, 1) },
		\speed, { st[\rate] = ~hsRate.(v) },
		\pitch, { st[\pitchSemis] = ~hsSemis.(v) },
		\pitchsteps, {
			st[\gotSteps] = true;
			if(v != 0 and: { primed }, {
				var j = st[\jog] + ~hsJogSeconds.(v, now);
				st[\jog] = ((j + 500) % 1000) - 500;        // the UGen unwraps it
			});
		},
		// Freeze / Source: the button's latch or the jack held high (uf2_18: ignoregate + gatelevels)
		\freeze, { st[\freezeLatch] = if(v > 0.5, 1, 0) },
		\freezegate, { st[\freezeGate] = if(v > 0.5, 1, 0) },
		\source, { st[\srcLatch] = if(v > 0.5, 1, 0) },
		\sourcegate, { st[\srcGate] = if(v > 0.5, 1, 0) },
		// Record (button or jack): any change of its latch = a mark
		\record, { var b = v > 0.5;
			if(st[\lastRec].notNil and: { b != st[\lastRec] } and: { primed }, { out = out ++ [\t_mark, 1] });
			st[\lastRec] = b },
		\reset, { if(v > 0.5 and: { st[\lastReset] <= 0.5 } and: { primed }, { out = out ++ [\t_reset, 1] });
			st[\lastReset] = v },
		// File: the button (filestate follows the button only) saves; the jack saves at most every 30 s
		\filestate, { if(v > 0.5 and: { st[\lastFile] <= 0.5 } and: { primed }, { out = out ++ [\t_save, 1] });
			st[\lastFile] = v },
		\filegate, { if(v > 0.5 and: { st[\lastFileGate] <= 0.5 } and: { primed }
			and: { now - st[\lastJackSave] >= ~hsJackSaveGap }, { out = out ++ [\t_save, 1]; st[\lastJackSave] = now });
			st[\lastFileGate] = v },
		{
			var m = ~hsAltMap[name], pk;
			if(m.notNil, {
				pk = ~hsPick.(name, v, now);
				if(pk == \reset, { st[m[0]] = m[1].(~hsAltDefaults[name]) }, { if(pk == true, { st[m[0]] = m[1].(v) }) });
			});
		}
	);
	st[\pause] = st[\freezeLatch].max(st[\freezeGate]);
	st[\protect] = st[\srcLatch].max(st[\srcGate]);
	st[\semis] = st[\pitchSemis] + st[\fine];
	after = ~hsArgs.value;
	after.pairsDo { |k, val, i| if(val != before[i + 1], { out = out ++ [k, val] }) };
	out
};

~hsDef = {
	SynthDef(\hindsight, { |first = 0, nb = 0, start = 0, range = 1800, jog = 0, rate = 1, pause = 0, protect = 0,
		t_mark = 0, t_reset = 0, t_save = 0, loopFrac = 1, seam = 0.02, ghosts = 0, spacing = 1, age = 0, hiss = 0,
		tone = 0.5, semis = 0, blend = 0.5, level = 1|
		var in = SoundIn.ar([0, 1]);
		var h = ~hsCls.ar(first, nb, in[0], in[1], start, range, jog, rate, pause, protect, t_mark, t_reset, t_save,
			loopFrac, seam, ghosts, spacing, age);
		var past = [h[0], h[1]], gh = [h[2], h[3]];
		var delay = A2K.kr(h[4]), serial = A2K.kr(h[6]);
		var ageAmt, m, lp, t, tm, toned, st, sm, shifted, mix, out;
		// ghosts: darker, like a memory
		past = past + LPF.ar(gh, 3500);
		// age: a low-pass that closes the further back the playhead is, crossfaded in from 0 (age 0 = exact)
		ageAmt = (age * (log(1 + (delay / 5)) / log(361)).clip(0, 1)).lag(0.3);
		m = (ageAmt * 4).clip(0, 1);
		lp = LPF.ar(LPF.ar(past, 18000 * ((1500 / 18000) ** ageAmt)), 18000 * ((1500 / 18000) ** ageAmt));
		past = (past * (1 - m)) + (lp * m) + ([PinkNoise.ar, PinkNoise.ar] * hiss.lag(0.1) * ageAmt * 0.05);
		// tone: a tilt (shelves at 250 Hz / 2.5 kHz, +-12 dB), crossfaded in so noon is exact
		t = ((tone - 0.5) * 2).lag(0.05);
		tm = ((t.abs - 0.03) * 10).clip(0, 1);
		toned = BHiShelf.ar(BLowShelf.ar(past, 250, 1, -12 * t), 2500, 1, 12 * t);
		past = (past * (1 - tm)) + (toned * tm);
		// transpose: a pitch shifter, crossfaded out within +-0.02 semitones (0 = exact)
		st = semis.lag(0.02);
		sm = (st.abs > 0.02).lag(0.05);
		shifted = PitchShift.ar(past, 0.08, st.midiratio, 0, 0.002);
		past = (past * (1 - sm)) + (shifted * sm);
		mix = blend.lag(0.02);
		out = (in * (1 - mix)) + (past * mix * level.lag(0.05));
		// soft clip: linear to 0.7, then towards 1 without ever pinning
		out = out.clip(-0.7, 0.7) + ((out - out.clip(-0.7, 0.7)) * 0.3 / (0.3 + (out - out.clip(-0.7, 0.7)).abs));
		SendReply.kr(Changed.kr(serial), '/hs_save', [serial, A2K.kr(h[7]), A2K.kr(h[8]), A2K.kr(h[9]), A2K.kr(h[10]),
			A2K.kr(h[12])]);
		SendReply.kr(Impulse.kr(2), '/hs_state', [delay, A2K.kr(h[5]), A2K.kr(h[11]), A2K.kr(h[12])]);
		Out.ar(0, out);
	})
};

~hsTickDef = {
	SynthDef(\hs_tick, { |freq = 2000, amp = 0.06, n = 1|
		var env = EnvGen.ar(Env.perc(0.001, 0.025), Impulse.ar(8) * (Line.kr(n, 0, n / 8) > 0.01));
		Line.kr(0, 1, (n / 8) + 0.1, doneAction: 2);
		Out.ar(0, (SinOsc.ar(freq) * env * amp) ! 2);
	})
};

// the save: copy the span out of the ring (chunk by chunk, /b_gen copy, non-real-time thread) and write it
~hsSaveSegments = { |start, len, cf, nchunks|
	var segs = [], pos = start, dst = 0, left = len, total = cf * nchunks, c, off, n;
	while({ left > 0 }, {
		c = (pos / cf).floor.asInteger;
		off = pos - (c * cf);
		n = left.min(cf - off);
		segs = segs.add([dst, c, off, n]);
		pos = pos + n;
		if(pos >= total, { pos = pos - total });
		dst = dst + n;
		left = left - n;
	});
	segs
};
~hsNextName = { |dir|
	var nums = (dir +/+ "hs_*.wav").pathMatch.collect { |p|
		var b = PathName(p).fileNameWithoutExtension;
		b.copyRange(3, b.size - 1).asInteger };
	dir +/+ ("hs_" ++ ((nums.maxItem ? 0) + 1).asString.padLeft(3, "0") ++ ".wav")
};
~hsSaving = false;
~hsSave = { |msg|
	var serial = msg[3], start = (msg[4] * 65536) + msg[5], len = (msg[6] * 65536) + msg[7], lenSec = msg[8];
	var sr = s.sampleRate, cf = ~hsChunkFrames, nch = (lenSec * sr / cf).round.asInteger;
	if(~hsSaving, { "sc_hindsight save: still writing the last one".postln }, {
		if(len < (0.05 * sr) or: { nch < 1 }, {
			"sc_hindsight save: nothing on the tape yet".postln;
			Synth(\hs_tick, [\freq, 500, \n, 2]);
		}, {
			~hsSaving = true;
			Routine({
				var buf, path, ok = true;
				try {
					File.mkdir(~hsSaveDir);
					path = ~hsNextName.(~hsSaveDir);
					buf = Buffer.alloc(s, len.asInteger, 2);
					s.sync;
					~hsSaveSegments.(start, len.asInteger, cf, nch).do { |g|
						s.sendMsg(\b_gen, buf.bufnum, "copy", g[0], ~hsBufs[g[1]].bufnum, g[2], g[3]);
					};
					s.sync;
					buf.write(path, "wav", "int24");
					s.sync;
					buf.free;
					ok = File.exists(path);
					("sc_hindsight saved " ++ PathName(path).fileName ++ " (" ++ (len / sr).round(0.1) ++ " s)"
						++ if(ok, "", ": NOT FOUND after writing")).postln;
				} { |e| ok = false; ("sc_hindsight save failed: " ++ e.errorString).postln };
				Synth(\hs_tick, if(ok, { [\freq, 2000, \n, 1] }, { [\freq, 500, \n, 2] }));
				~hsSaving = false;
			}).play(SystemClock);
		});
	});
};

~hsSynth = nil;
~hsApply = { |changes| if(changes.notEmpty and: { ~hsSynth.notNil }, { ~hsSynth.set(*changes) }) };

if(~nrtTest.isNil, {
	s.waitForBoot({
		if(~hsCls.isNil, {
			"HINDSIGHT Hindsight class MISSING: put the sc_runtime.tgz that carries it on the stick".postln;
			{ Out.ar(0, SoundIn.ar([0, 1])) }.play;
			Routine({ loop { { Out.ar(0, (SinOsc.ar(110) * EnvGen.kr(Env.perc(0.005, 0.5), doneAction: 2) * 0.2) ! 2) }.play;
				2.wait } }).play;
		}, {
			var nch = (~hsSeconds * s.sampleRate / ~hsChunkFrames).roundUp.asInteger, lastFlags = -1, told = false;
			~hsDef.value.add;
			~hsTickDef.value.add;
			~hsBufs = Buffer.allocConsecutive(nch, s, ~hsChunkFrames, 2);
			s.sync;
			~hsReset.(Main.elapsedTime);
			~hsSynth = Synth(\hindsight, [\first, ~hsBufs[0].bufnum, \nb, nch] ++ ~hsArgs.value);
			[\start, \size, \density, \overlap, \window, \blend, \speed, \pitch, \pitchsteps, \freeze, \freezegate,
				\source, \sourcegate, \record, \reset, \filestate, \filegate, \start_alt, \size_alt, \density_alt,
				\overlap_alt, \window_alt, \blend_alt, \pitch_alt].do { |name|
				OSCdef(("hs_" ++ name).asSymbol, { |msg|
					~hsApply.(~hsHandle.(name, msg[1], Main.elapsedTime))
				}, ("/neb/" ++ name).asSymbol, recvPort: 3000);
			};
			OSCdef(\hs_save, { |msg| ~hsSave.(msg) }, '/hs_save');
			// the state, for the log: the tape's length once, and every change of the flags
			OSCdef(\hs_state, { |msg|
				var f = msg[4].asInteger;
				if(told.not and: { msg[6] > 0 }, { told = true;
					("sc_hindsight tape " ++ msg[6].round(0.1) ++ " s (" ++ nch ++ " buffers asked)").postln });
				if(f != lastFlags, { lastFlags = f;
					("sc_hindsight " ++ [[1, "live"], [2, "looping"], [4, "in marked"], [8, "protected"], [16, "paused"]]
						.select { |x| (f & x[0]) != 0 }.collect { |x| x[1] }.join(", ")
						++ " (" ++ msg[3].round(0.01) ++ " s back, " ++ msg[5].round(1) ++ " s on tape)").postln });
			}, '/hs_state');
			SystemClock.sched(3, { if(~hsState[\gotSteps].not, {
				"sc_hindsight no pitchsteps yet: the jog needs firmware uf2_18 (turn Pitch to check)".postln }); nil });
			"23_sc_hindsight running".postln;
		});
	});
});
