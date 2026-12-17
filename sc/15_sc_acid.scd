/*
15_sc_acid: a generative acid bassline, 303-style. Designed with the owner 2026-12-16 (six walk-through steps, all
recommended options, scales the owner's own; docs/SC_ACID.md). After the norns script acid-test (ideas only, no
code). MIT.

A 16-step line (notes, rests, accents, slides, octave jumps) in a scale, played by one monophonic voice: saw/square
into RLPFD (lpf18, the 3-pole TB-303-style filter), a filter envelope, the accent sweep, a distortion pedal.

  Reset           clock in: one step (a 16th) per pulse. No clock = its own tempo (Speed)
  Pitch + V/oct   transpose the whole line (click = C2)
  Speed           tempo with no clock: 60 .. 120 (centre) .. 180 BPM
  Start           CUTOFF
  Size            RESONANCE
  Density         ENV MOD: how far each note opens the filter
  Overlap         DECAY of the filter envelope
  Window          ACCENT: how hard the accented notes hit
  Blend           DRIVE: clean -> a distortion pedal
  Freeze          lit = the line is locked; unlit = it slowly mutates (about one small change per bar)
  File            tap = a brand-new line; hold 1 s = the same line in the next scale (17, wrapping)
                  (swapped round 2026-12-17, the owner's request: a new line is the move you make most)
  Record          back to the previous line (a swap: press again for the other)
  Source          your audio input through the filter instead of the oscillator (the line's envelopes squelch it)
  alt (hold Source), alt values reset to 0 at every load:
    Start = GROOVE: 0 = straight 16ths (no rests) -> up = rests, on the beats first, so the notes push onto the
    off-beats (syncopated); Size = slides, Density = accents, Overlap = octave jumps (each 0 = as generated, up =
    more and wider), Window = length 16 -> 1 steps, Blend = waveform saw -> square
*/
~neb = ();
~neb.name = \sc_acid;
// the controls the voice synth takes under their panel names (tools/sc_osc_tests.py reads them back)
~neb.controls = [\start, \size, \density, \overlap, \window, \blend, \blend_alt, \source];

// ---- state ---------------------------------------------------------------------------------------------------------
~ctl = IdentityDictionary[\pitch -> 0.6, \speed -> 0.5, \start -> 0.4, \size -> 0.6, \density -> 0.5,
	\overlap -> 0.35, \window -> 0.5, \blend -> 0.0, \freeze -> 0, \source -> 0, \record -> 0,
	\start_alt -> 0, \size_alt -> 0, \density_alt -> 0, \overlap_alt -> 0, \window_alt -> 0, \blend_alt -> 0];
~k = 0;                       // clock ticks since the line's start
~sliding = false;             // the last step played slides into this one

// ---- scales: the owner asked for many flavours; File taps through them in this order ---------------------------------
~scaleNames = ["acid minor", "natural minor", "phrygian", "harmonic minor", "phrygian dominant", "hungarian minor",
	"double harmonic", "dorian", "minor pentatonic", "blues", "in-sen", "mixolydian", "major pentatonic", "locrian",
	"whole tone", "diminished", "chromatic"];
~scales = [
	[0, [1, 2], 3, 5, 7, 8, 10],                 // acid minor: the 2nd is flat or natural, by each step's colour
	[0, 2, 3, 5, 7, 8, 10], [0, 1, 3, 5, 7, 8, 10], [0, 2, 3, 5, 7, 8, 11], [0, 1, 4, 5, 7, 8, 10],
	[0, 2, 3, 6, 7, 8, 11], [0, 1, 4, 5, 7, 8, 11], [0, 2, 3, 5, 7, 9, 10], [0, 3, 5, 7, 10], [0, 3, 5, 6, 7, 10],
	[0, 1, 5, 7, 10], [0, 2, 4, 5, 7, 9, 10], [0, 2, 4, 7, 9], [0, 1, 3, 5, 6, 8, 10], [0, 2, 4, 6, 8, 10],
	[0, 1, 3, 4, 6, 7, 9, 10], (0..11)
];
~scaleIdx = 0;
~target = [0, 2, 3, 5, 7, 8, 10];               // the lines are written in 7 degrees (natural minor's places)

// a degree (any integer, 7 per octave) in the current scale, in semitones above the root. Seven-note scales take
// the degree's place in the scale; the others the scale note nearest natural minor's (ties go down); chromatic
// moves a quarter of the notes a semitone down and a quarter up (by the step's colour roll)
~semi = { |d, col = 0.5|
	var sc = ~scales[~scaleIdx], o = d.div(7), i = d % 7, t = ~target[i], st;
	if(sc.size == 7, {
		st = sc[i];
		if(st.isArray, { st = st[(col * st.size).floor.asInteger.clip(0, st.size - 1)] });
	}, {
		if(sc.size == 12, {
			st = t + [-1, 0, 0, 1][(col * 4).floor.asInteger.clip(0, 3)];
		}, {
			st = (sc ++ [12]).minItem { |x| (x - t).abs + (if(x > t, 0.1, 0)) };
		});
	});
	st + (12 * o)
};

// ---- the line: 16 steps, each a degree and five dice. The knobs only move thresholds, so turning one back brings
// the same line back ---------------------------------------------------------------------------------------------------
~degW = [0.30, 0.06, 0.10, 0.07, 0.13, 0.06, 0.12, 0.10, 0.03, 0.03].normalizeSum;   // 0 = root, 4 = 5th, 7 = octave
~newStep = { (deg: ~degW.windex, rest: 1.0.rand, slide: 1.0.rand, acc: 1.0.rand, oct: 1.0.rand, odir: 1.0.rand,
	col: 1.0.rand) };
~newLine = {
	var l = Array.fill(16, { ~newStep.() });
	l[0][\deg] = 0; l[0][\rest] = 1.0; l[0][\oct] = 1.0;   // the first step: always the root, no rest, no jump
	l
};
~thr = { |base, top, a| base + ((top - base) * a.clip(0, 1)) };
// GROOVE (alt Start, 2026-12-17): a step rests if its die is under groove x its place's weight: the beats (1, 5,
// 9, 13) most, the 8ths less, the off-16ths least, so turning it up first takes notes off the beats and leaves
// them pushing on the off-beats. 0 = straight 16ths. The first step never rests (its die is 1)
~restW = { |i| var p = i % 4; if(p == 0, { 1.0 }, { if(p == 2, { 0.6 }, { 0.15 }) }) };
~isRest = { |st, i| st[\rest] < (~ctl[\start_alt].clip(0, 1) * 1.2 * ~restW.(i)).min(0.92) };
~isSlide = { |st| st[\slide] < ~thr.(0.18, 0.75, ~ctl[\size_alt]) };
~isAcc = { |st| st[\acc] < ~thr.(0.28, 0.85, ~ctl[\density_alt]) };
~octOf = { |st|
	var a = ~ctl[\overlap_alt].clip(0, 1), up, two;
	if(st[\oct] < ~thr.(0.2, 0.8, a), {
		up = st[\odir] < 0.6;
		two = (a > 0.5) and: { ((st[\odir] * 7) % 1) < ((a - 0.5) * 0.8) };
		(if(up, { 1 }, { -1 })) * (if(two, { 2 }, { 1 }))
	}, { 0 })
};
~len = { 16 - (~ctl[\window_alt].clip(0, 1) * 15).round.asInteger };
~root = { 36 + ((~ctl[\pitch] - 0.6) * 60) };
~midiOf = { |st| ~root.() + ~semi.(st[\deg], st[\col]) + (12 * ~octOf.(st)) };

// one small change: a step's note or one of its dice (the first step stays the root and never rests)
~mutate = {
	var i = 1 + (~len.() - 1).max(1).rand, f = [\deg, \rest, \slide, \acc, \oct].choose;
	i = i.min(15);
	if(f == \deg, { ~line[i][\deg] = ~degW.windex }, { ~line[i][f] = 1.0.rand });
};

// one tick: [\rest] or [\note | \glide, midi, accent 0/1, gate seconds]. A slide holds the gate into the next step,
// which then glides there without a new attack (a slide into a rest is an ordinary note)
~acidTick = { |dt = 0.125|
	var len = ~len.(), i = ~k % len, st = ~line[i], nx = ~line[(i + 1) % len], ev, sl;
	if(i == 0 and: { ~k == 0 }, { ~sliding = false });
	if(~isRest.(st, i), {
		ev = [\rest];
		~sliding = false;
	}, {
		sl = ~isSlide.(st) and: { ~isRest.(nx, (i + 1) % len).not };
		ev = [if(~sliding, { \glide }, { \note }), ~midiOf.(st), ~isAcc.(st).binaryValue,
			if(sl, { (dt * 1.3) + 0.01 }, { dt * 0.5 })];
		~sliding = sl;
	});
	if((~ctl[\freeze] < 0.5) and: { 1.0.rand < (1 / 16) }, { ~mutate.() });
	~k = ~k + 1;
	ev
};
// the voice's settings for one event (live: ~voice.set(*args); NRT: [\n_set, node] ++ args); nil for a rest
~evArgs = { |ev|
	switch(ev[0],
		\note, { [\freq, ev[1].midicps, \glide, 0, \acc, ev[2], \gdur, ev[3], \t_trig, 1] },
		\glide, { [\freq, ev[1].midicps, \glide, 0.16, \acc, ev[2], \gdur, ev[3], \t_ext, 1] },
		{ nil })
};

// File, Record
~nextScale = { ~scaleIdx = (~scaleIdx + 1) % ~scales.size; ("sc_acid scale " ++ (~scaleIdx + 1) ++ " "
	++ ~scaleNames[~scaleIdx]).postln };
~freshLine = { ~prevLine = ~line; ~line = ~newLine.(); "sc_acid new line".postln };
~swapLine = { var l = ~line; ~line = ~prevLine; ~prevLine = l; "sc_acid swap".postln };
~line = ~newLine.();
~prevLine = ~newLine.();

// ---- the voice ---------------------------------------------------------------------------------------------------
// start = cutoff, size = resonance, density = env mod, overlap = decay, window = accent, blend = drive,
// blend_alt = waveform, source = the input through the filter
~neb.defs = [
	SynthDef(\acid_voice, { |out = 0, freq = 65.41, glide = 0, acc = 0, gdur = 0, t_trig = 0, t_ext = 0,
		start = 0.4, size = 0.6, density = 0.5, overlap = 0.35, window = 0.5, blend = 0, blend_alt = 0, source = 0|
		var tr = t_trig, any = (t_trig + t_ext).clip(0, 1);
		// the gate: a timer each note restarts; one block low on a new note, so the amp envelope attacks again
		var on = (Sweep.kr(any, 1) < gdur) * (1 - tr);
		var f = Lag.kr(freq, glide);
		var accL = Latch.kr(acc, any);
		var vca = EnvGen.ar(Env.adsr(0.003, 1.6, 0.6, 0.012), on);
		var decT = overlap.linexp(0, 1, 0.06, 2.5);
		var dec = Latch.kr(Select.kr(acc > 0.5, [decT, decT.min(0.22)]), tr);   // an accent forces a short decay
		var fenv = EnvGen.kr(Env([0, 1, 0], [0.003, dec], [0, -5]), tr);
		// the accent sweep: accents back to back charge it higher (the 303's RC on the accent line)
		var accEnv = LagUD.kr(Decay2.kr(any * accL, 0.002, 0.15), 0.012, 0.35);
		var res = size.clip(0, 1);
		var base = start.lag(0.03).linexp(0, 1, 45, 5000);
		var octs = (fenv * density * 5) + (accEnv * window * (1.5 + (res * 2)));
		var fc = (base * (2 ** octs)).clip(30, 16000);
		var osc = LinXFade2.ar(Saw.ar(f), Pulse.ar(f, 0.5), (blend_alt.lag(0.05) * 2) - 1);
		var inp = Mix(SoundIn.ar([0, 1])) * 0.5;
		var lev = Amplitude.kr(inp, 0.01, 0.6).max(0.02);
		var src = (inp / lev * 0.4).tanh;                // the input levelled, so any source squelches alike
		var sig = Select.ar(source > 0.5, [osc, src]);
		var drv = blend.lag(0.05).clip(0, 1), dist;
		sig = RLPFD.ar(sig, fc, res * 0.92, 0.1) * 2.2;
		sig = sig * vca * (0.55 + (accL * window * 0.6));
		dist = LPF.ar((HPF.ar(sig, 50) * (1 + (drv.squared * 40))).tanh, 7000 - (drv * 3000)) * 0.25;
		sig = (sig * (1 - drv)) + (dist * drv);
		Out.ar(out, Limiter.ar(LeakDC.ar(sig), 0.95) ! 2);
	})
];

// ---- live: the clock (sc_pattern's), the controls -------------------------------------------------------------------
if(~nrtTest.isNil, {
	s.waitForBoot({
		var t0;
		~neb.defs.do(_.add);
		s.sync;
		~voice = Synth(\acid_voice, ~neb.controls.collect { |n| [n, ~ctl[n]] }.flatten);
		~nebSynth = ~voice;
		t0 = Main.elapsedTime;
		~settled = { Main.elapsedTime - t0 > 1.0 };        // edges in the first second after load are ignored
		~lout = 0.032;                       // the module's output latency (jackd -p512 -n3, measured)
		~ahead = 0.030;                      // send each step this much before its latest moment (sclang stalls)
		~dt = 0.125;                         // seconds per step (external: measured; internal: from Speed)
		~ext = false;
		~lastPulse = nil;
		~nextGrid = SystemClock.seconds + 0.3;
		~lastFiredGrid = -100;
		~pending = false;                    // a note sent but not yet sounding (a clock start may cancel it)
		~internalDt = {
			var sp = ~ctl[\speed].clip(0, 1);
			var bpm = if(sp < 0.5, { 120 * (2 ** ((sp - 0.5) * 2)) }, { 120 * (1.5 ** ((sp - 0.5) * 2)) });
			60 / bpm / 4
		};
		~fire = { |grid|
			var k = ~k;
			var lat0 = grid - ~lout - SystemClock.seconds;
			var lat = lat0.max(0);
			var args = ~evArgs.(~acidTick.(~dt));
			if(args.notNil, { s.makeBundle(lat, { ~voice.set(*args) }) });
			~pending = args.notNil;
			~lastServerTime = SystemClock.seconds + lat;
			~lastFiredGrid = grid;
			if((~scpLog == true) and: { lat0 < 0 }, { ("SCPLOG late " ++ (lat0 * -1000).round(0.1)).postln });
			if(~scpLog == true, { ("SCPLOG fire " ++ k ++ " " ++ grid.round(0.0001) ++ " " ++ grid.round(0.0001)
				++ " " ++ SystemClock.seconds.round(0.0001)).postln });
		};
		~onPulse = {
			var t = SystemClock.seconds, d;
			if(~lastPulse.isNil or: { (t - ~lastPulse) > max(2, 4 * ~dt) }, {
				~k = 0;                       // first pulse, or after a gap: the line's start, now
				~ext = true;
				~pendDt = nil;
				if(~pending and: { ~lastServerTime > SystemClock.seconds }, {
					// a free-running note not yet sounding: undo it at the same moment (same time stamp, sent
					// after it, so it wins), then the line's first step on this pulse
					s.makeBundle(~lastServerTime - SystemClock.seconds, { ~voice.set(\gdur, 0, \t_trig, 0, \t_ext, 0) });
					if(~scpLog == true, { ("SCPLOG cancel " ++ ~lastFiredGrid.round(0.0001)).postln });
					~fire.(t + ~lout);
				}, {
					if(~lastServerTime.notNil and: { (~lastServerTime + ~lout) > (t - 0.05) }, {
						~k = 1;
						~lastFiredGrid = t;
						if(~scpLog == true, { "SCPLOG standin".postln });
					}, {
						~fire.(t + ~lout);
					});
				});
				~nextGrid = t + ~dt;
				~nPulse = 0;
			}, {
				// a phase-locked loop (sc_pattern's): each pulse nudges the tempo and the phase
				var e = t - ~lastFiredGrid;
				d = t - ~lastPulse;
				~ext = true;
				~nPulse = ~nPulse + 1;
				if(~nPulse == 1, {
					~dt = d.clip(0.03, 2);
					~pendDt = nil;
					if(e > (0.5 * d), {
						~fire.(t + ~lout);
						~nextGrid = t + ~dt;
					}, {
						~nextGrid = ~lastFiredGrid + ~dt + (0.5 * e);
					});
				}, { if((e > (-0.4 * ~dt)) and: { e < (0.6 * ~dt) }, {
					if((d - ~dt).abs > (0.15 * ~dt), {
						if(~pendDt.notNil and: { (d - ~pendDt).abs < (0.1 * d) }, {
							~dt = d.clip(0.03, 2);
							~nextGrid = t + ~dt;
							~pendDt = nil;
						}, {
							~pendDt = d;
							~nextGrid = ~lastFiredGrid + ~dt + (0.25 * e.clip(-0.1 * ~dt, 0.1 * ~dt));
						});
					}, {
						~pendDt = nil;
						~dt = (~dt + (0.2 * (d - ~dt))).clip(0.03, 2);
						~nextGrid = ~lastFiredGrid + ~dt + (0.5 * e);
					});
				}, {
					~dt = d.clip(0.03, 2);
					~fire.(t + ~lout);
					~nextGrid = t + ~dt;
				}) });
			});
			if(~scpLog == true, { ("SCPLOG pulse " ++ t.round(0.0001)).postln });
			~lastPulse = t;
		};
		~runner = Routine({
			loop {
				var now = SystemClock.seconds;
				if(~ext and: { ~lastPulse.notNil } and: { (now - ~lastPulse) > max(2, 4 * ~dt) }, {
					~ext = false;             // the clock stopped: carry on at the Speed tempo
				});
				if(~ext.not, { ~dt = ~internalDt.() });
				if(now >= (~nextGrid - ~lout - ~ahead), {
					~fire.(~nextGrid);
					~nextGrid = ~nextGrid + ~dt;
				});
				0.003.wait;
			}
		}).play(SystemClock);

		[\pitch, \speed, \freeze, \start_alt, \size_alt, \density_alt, \overlap_alt, \window_alt].do { |n|
			OSCdef(("neb_" ++ n).asSymbol, { |msg| ~ctl[n] = msg[1] }, ("/neb/" ++ n).asSymbol, recvPort: 3000);
		};
		~neb.controls.do { |n|
			OSCdef(("neb_" ++ n).asSymbol, { |msg| ~ctl[n] = msg[1]; ~voice.set(n, msg[1]) },
				("/neb/" ++ n).asSymbol, recvPort: 3000);
		};
		// Record: every change of its latch is a press = swap with the previous line
		~lastRec = nil;
		OSCdef(\neb_record, { |msg|
			var v = msg[1] > 0.5;
			~ctl[\record] = msg[1];
			if(~lastRec.notNil and: { v != ~lastRec } and: { ~settled.() }, { ~swapLine.() });
			~lastRec = v;
		}, '/neb/record', recvPort: 3000);
		// File: a tap (released within 1 s) = a new line; held 1 s = the next scale
		~lastFile = 0;
		~filePress = 0;
		~fileHeld = false;
		OSCdef(\neb_filestate, { |msg|
			var id;
			if((msg[1] > 0.5) and: { ~lastFile < 0.5 } and: { ~settled.() }, {
				~filePress = ~filePress + 1;
				id = ~filePress;
				~fileHeld = false;
				~fileDown = true;
				SystemClock.sched(1.0, {
					if(~fileDown and: { ~filePress == id }, { ~fileHeld = true; ~nextScale.() });
					nil
				});
			});
			if((msg[1] < 0.5) and: { ~lastFile > 0.5 } and: { ~fileDown == true }, {
				~fileDown = false;
				if(~fileHeld.not, { ~freshLine.() });
			});
			~lastFile = msg[1];
		}, '/neb/filestate', recvPort: 3000);
		~lastReset = 0;
		OSCdef(\neb_reset, { |msg|
			if(msg[1] > 0.5 and: { ~lastReset < 0.5 }, { ~onPulse.() });
			~lastReset = msg[1];
		}, '/neb/reset', recvPort: 3000);
		"15_sc_acid running".postln;
	});
});
