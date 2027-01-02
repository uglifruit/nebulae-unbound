// nebconfigbegin
// pitchsteps,hold
// speedsteps,hold
// ignoregate,freeze
// gatelevels,freeze
// start_alt,0.5
// size_alt,0.5
// density_alt,0.5
// overlap_alt,0.5
// window_alt,0.25
// blend_alt,0.5
// nebconfigend
/*
30_sc_helix: Helix, endless pitch on two wheels. Shepard-Risset tones (every voice a stack of partials an octave
apart under a fixed bell-shaped loudness curve), so the sound can rise or fall for ever: a fully rotary encoder has no
end stop, and here that is the point. Speed turns the chroma wheel (a glide), Pitch turns the circle of fifths (the
chord changes key with smooth voice leading). After the owner's pick from the encoder ideas (2026-12-31, "Make it!
Helix is a great name"); one walk-through round, all recommended (docs/HELIX.md). MIT.
Firmware: uf2_18 (Pitch's raw steps, its jack then clean 1V/oct; the Freeze jack held), uf2_19 (every step count
sent; older: the missing ones are filled in), uf2_20 (speedsteps,hold: Speed stays put and its jack arrives alone as
speedcv = a glide). Older firmware: a rough fallback from the encoders' positions.

  Speed (encoder) the chroma wheel: about 10 cents a detent turned slowly, accelerating to an octave a turn spun
                  fast; clockwise rises for ever, anticlockwise falls for ever
  Speed jack      (uf2_20) a glide: + rises, - falls, up to 2 octaves a second at +-5 V
  Pitch (encoder) the wheel of keys: each detent moves the chord one step (File chooses the wheel: fifths ...),
                  re-voiced with the smallest moves
  Pitch jack      1V/oct transpose (semitones on the helix)
  Start           the bell's centre: dark (80 Hz) .. bright (2.5 kHz)
  Size            the bell's width: narrow (a real, placeable pitch) .. wide (the pure endless illusion)
  Density         chord: unison, fifth, major, minor, seventh, cluster
  Overlap         flywheel: fully anticlockwise = stops dead; up = a flick coasts on (up to 10 s)
  Window          partials: sine .. reed (noon) .. inharmonic bell
  Blend           the chord .. the input through the helix
  Record          cruise: lit = the helix keeps gliding at the speed it had; turning Speed changes the cruise speed
  File            the wheel of keys: fifths, diatonic, whole tone, minor thirds, chromatic
  Source          lit = the input harmonised (a helix copy on every chord tone), unlit = the root only
  Reset           strike: a brighter, louder swell that fades back to the drone
  Freeze          brake: the glide stops and the chord holds (the jack while high with uf2_18)
  alt (hold Source; each acts once its knob moves): Start = stereo width, Size = strike depth, Density = voice-leading
    glide (20 ms .. 2 s), Overlap = Speed sensitivity (x0.25 .. x4), Window = room, Blend = input level, Pitch = tune
    (up to a semitone); alt Speed = the module's input gain, untouched

How it is built: the gesture estimator (sc_friction's reusable block, plus a step count) reads each encoder's raw
steps; ~hxTick (100 Hz live) moves the helix (steps, flywheel, cruise, the Speed jack), glides the voices and sends
each voice's position (in octaves, wrapped to the 10-octave stack); one synth (hx_core) builds the four Shepard voices
and the input helix. OSC /neb/<name> (port 3000) -> ~hxHandle (the state); ~hxTick -> ~hxSend, so
tools/sc_helix_tests.py renders exactly what the module plays. With ~nrtTest set only the functions and the SynthDef
are defined.
*/

// ==== gesture estimator (sc_friction's reusable block; one addition: g[\acc], the accepted raw steps, signed) =======
// Raw signed encoder steps in (one message per firmware pass, ~5.3 ms; uf2_17 speedsteps / uf2_18 pitchsteps). API:
//   g = ~gestNew.value;                      one per encoder
//   ~gestIn.(g, n, now, ~gestCfg)            each /neb/speedsteps (or pitchsteps) message (n signed, + = clockwise)
//   ~gestOut.(g, now, ~gestCfg, sens)        -> [bow, choke, signed rate in detents/s]; call it often (100 Hz)
// uf2_17 / uf2_18's sender passes a value only when it differs from the last pass's; ~gestIn puts the missing passes
// back (and stops doing so for good once two equal counts arrive within 20 ms: uf2_19 sends every pass). `chatter`
// raw steps against a motion still in progress are needed to reverse it (an encoder bouncing at a detent).
~gestCfg = (spd: 4, win: 0.08, idle: 0.12, chatter: 2, guard: 0.15, pend: 0.05, vBow: 16, vChoke: 14,
	engUp: 0.15, engDown: 0.25, engFloor: 0.2, pass: 0.0053);
~gestNew = { (dir: 0, hist: [], times: [], tLast: -100, revN: 0, revT: -100, eng: 0, tEng: nil,
	bT0: nil, tAny: -100, bMsgs: 0, bPos: 0, bNeg: 0, bRev: 0, bPeak: 0,
	inLast: 0, inT: -100, inDone: 0, dedupe: true, acc: 0) };
~gestFill = { |g, now, cfg|
	var due;
	if(g[\dedupe] and: { g[\inLast] != 0 } and: { (now - g[\inT]) < 1.2 }, {
		due = (((now - g[\inT]) / cfg[\pass]) - 0.5).floor.asInteger - g[\inDone];
		due.do { |i| ~gestSteps.(g, g[\inLast], g[\inT] + ((g[\inDone] + i + 1) * cfg[\pass]), cfg) };
		if(due > 0, { g[\inDone] = g[\inDone] + due });
	});
};
~gestIn = { |g, n, now, cfg|
	var gap, missed;
	if((n != 0) and: { n == g[\inLast] } and: { (now - g[\inT]) < 0.02 }, { g[\dedupe] = false });
	if(g[\dedupe] and: { g[\inLast] != 0 }, {
		gap = ((now - g[\inT]) / cfg[\pass]).round.asInteger - 1;
		missed = (gap - g[\inDone]).clip(0, (1.2 / cfg[\pass]).floor.asInteger - g[\inDone]);
		missed.do { |i| ~gestSteps.(g, g[\inLast], g[\inT] + ((g[\inDone] + i + 1) * cfg[\pass]), cfg) };
	});
	g[\inLast] = n; g[\inT] = now; g[\inDone] = 0;
	~gestSteps.(g, n, now, cfg);
};
~gestFlip = { |g, s|
	if(g[\dir] != 0, { g[\bRev] = g[\bRev] + 1 });
	g[\dir] = s; g[\hist] = []; g[\times] = []; g[\revN] = 0;
};
~gestSteps = { |g, n, now, cfg|
	var s = n.sign, m = n.abs, accept = 0;
	if(m > 0, {
		if(g[\bT0].isNil, { g[\bT0] = now });
		g[\tAny] = now;
		g[\bMsgs] = g[\bMsgs] + 1;
		if(s > 0, { g[\bPos] = g[\bPos] + m }, { g[\bNeg] = g[\bNeg] + m });
		case
		{ (g[\dir] == 0) or: { g[\dir] == s } } { g[\dir] = s; g[\revN] = 0; accept = m }
		{ (now - g[\tLast]) > cfg[\guard] } { ~gestFlip.(g, s); accept = m }
		{ true } {
			if((now - g[\revT]) > cfg[\pend], { g[\revN] = 0 });
			g[\revN] = g[\revN] + m;
			g[\revT] = now;
			if(g[\revN] >= cfg[\chatter], { accept = g[\revN]; ~gestFlip.(g, s) });
		};
		if(accept > 0, {
			g[\hist] = g[\hist].add([now, accept]);
			g[\times] = (g[\times] ++ (now ! accept.ceil.asInteger)).keep(-24);
			g[\tLast] = now;
			g[\acc] = g[\acc] + (accept * s);            // (Helix's addition: where the encoder has got to)
		});
	});
	nil
};
~gestRate = { |g, now, cfg|
	var spd = cfg[\spd], sum = 0, r, t, span, hold;
	g[\hist] = g[\hist].select { |h| h[0] > (now - cfg[\win]) };
	g[\hist].do { |h| sum = sum + h[1] };
	r = sum / spd / cfg[\win];
	t = g[\times];
	if(t.size > spd, {
		span = t[t.size - 1] - t[t.size - 1 - spd];
		hold = (1.3 * span).clip(0.03, cfg[\idle]);
		if((span > 0.003) and: { (now - g[\tLast]) < hold }, { r = max(r, 1 / span) });
	});
	r
};
// ==== end of the gesture estimator ==================================================================================

// ---- tables --------------------------------------------------------------------------------------------------------
~hxN = 10;                              // octaves in each voice's stack
~hxFLow = 16.3516;                      // C0: the stack's floor, so position 0 = C
~hxShapes = [
	(name: "unison", st: [0], deg: [0]),
	(name: "fifth", st: [0, 7], deg: [0, 4]),
	(name: "major", st: [0, 4, 7], deg: [0, 2, 4]),
	(name: "minor", st: [0, 3, 7], deg: [0, 2, 4]),
	(name: "seventh", st: [0, 4, 7, 10], deg: [0, 2, 4, 6]),
	(name: "cluster", st: [0, 2, 3, 7], deg: [0, 1, 2, 4])
];
// the wheel of keys: semitones per Pitch detent (diatonic: the root walks the major scale, chords from the scale)
~hxWheels = [(name: "fifths", step: 7), (name: "diatonic", step: nil), (name: "whole tone", step: 2),
	(name: "minor thirds", step: 3), (name: "chromatic", step: 1)];
~hxScale = [0, 2, 4, 5, 7, 9, 11];
~hxNames = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"];

// ---- curves --------------------------------------------------------------------------------------------------------
~hxCen = { |v| log2(80) + (v.clip(0, 1) * log2(2500 / 80)) };          // Start: the bell's centre, log2 Hz
~hxSig = { |v| 0.35 * ((3 / 0.35) ** v.clip(0, 1)) };                   // Size: the bell's width, octaves (sigma)
~hxTau = { |v| if(v < 0.03, 0, { 0.1 * (100 ** ((v - 0.03) / 0.97).clip(0, 1)) }) };   // Overlap: coast 0, 0.1 .. 10 s
~hxGlide = { |v| 0.02 * (100 ** v.clip(0, 1)) };                       // alt Density: 20 ms .. 2 s
~hxSens = { |v| 4 ** ((v.clip(0, 1) - 0.5) * 2) };                      // alt Overlap: x0.25 .. x4
~hxInGain = { |v| 4 ** ((v.clip(0, 1) - 0.5) * 2) };                    // alt Blend: x0.25 .. x4
// cents a detent: 10 turned slowly, up to 60 spun fast (28 detents a second or more: about an octave a turn); the
// estimator can read a slow turn at up to twice its speed, so the acceleration starts at 8 detents a second
~hxGain = { |rate, sens = 1| 10 * sens * (1 + (5 * ((rate - 8) / 20).clip(0, 1))) };
~hxJackRate = { |cv| var a = cv.abs; if(a < 0.03, 0, { 2400 * cv.sign * ((a - 0.03) / 0.97).clip(0, 1) }) };   // cents/s
// a stepped knob with hysteresis (as 25_sc_harmonium)
~hxZone = { |v, n, cur|
	var x = v.clip(0, 1) * n, z = x.floor.asInteger.clip(0, n - 1);
	if(cur.notNil and: { z != cur } and: { (x - (cur + 0.5)).abs < 0.58 }, { cur }, { z })
};
// the chord's pitch classes for wheel w, key position n (Pitch detents), shape s
~hxChord = { |w, n, s|
	var wh = ~hxWheels[w], sh = ~hxShapes[s], root;
	if(wh[\step].isNil, {
		sh[\deg].collect { |d| ~hxScale[(n + d) % 7] }
	}, {
		root = (n * wh[\step]) % 12;
		sh[\st].collect { |t| (root + t) % 12 }
	})
};
~hxRoot = { |w, n| var wh = ~hxWheels[w]; if(wh[\step].isNil, { ~hxScale[n % 7] }, { (n * wh[\step]) % 12 }) };
// the smallest move (cents) from T to pitch class q, ties (a tritone) towards dir
~hxMove = { |t, q, dir|
	var r = ((q * 100) - t) % 1200;
	if((r < 600) or: { (r == 600) and: { dir >= 0 } }, r, { r - 1200 })
};
// voice leading: the chord's pitch classes onto voices 0 .. m-1, the assignment with the least total movement
~hxLead = { |cur, pcs, dir|
	var best = nil, bestCost = inf;
	pcs.size.factorial.do { |i|
		var p = pcs.permute(i), moves = p.collect { |q, v| ~hxMove.(cur[v], q, dir) }, cost = moves.abs.sum;
		if(cost < (bestCost - 1e-9), { bestCost = cost; best = moves });
	};
	best
};
~hxAltDefaults = (start_alt: 0.5, size_alt: 0.5, density_alt: 0.5, overlap_alt: 0.5, window_alt: 0.25,
	blend_alt: 0.5, pitch_alt: 0);
~hxAltMap = (
	start_alt: [\width, { |v| v.clip(0, 1) }],
	size_alt: [\depth, { |v| v.clip(0, 1) }],
	density_alt: [\glide, { |v| ~hxGlide.(v) }],
	overlap_alt: [\sens, { |v| ~hxSens.(v) }],
	window_alt: [\room, { |v| v.clip(0, 1) }],
	blend_alt: [\inGain, { |v| ~hxInGain.(v) }],
	pitch_alt: [\tune, { |v| v.clip(0, 1) * 100 }]
);

~hxReset = { |now = 0|
	var pcs;
	~hxState = (h: 0, vLast: 0, vCoast: 0, turning: false, tTurn: -100, cruise: false, vCruise: 0, recLatch: nil,
		frzLatch: 0, frzJack: 0, src: 0, lastReset: 0, strikes: 0, fileState: 0, wheel: 0, shape: 2, key: 0,
		pRem: 0, pUsed: 0, sUsed: 0, pDir: 1, jackCents: 0, speedCv: 0, lastSpeed: nil, gotSpeedSteps: false,
		gotPitchSteps: false, gotSpeedCv: false, cen: ~hxCen.(0.5), sig: ~hxSig.(0.8), tau: 0, tim: 0, mix: 0,
		pending: nil, loaded: now, tTick: nil);
	~hxAltMap.keysValuesDo { |k, m| ~hxState[m[0]] = m[1].(~hxAltDefaults[k]) };
	~hxPicks = ();
	~hxGS = ~gestNew.value;
	~hxGP = ~gestNew.value;
	pcs = ~hxChord.(0, 0, 2);
	~hxT = 4.collect { |v| if(v < pcs.size, { pcs[v] * 100 }, { pcs[0] * 100 }) }.asFloat;
	~hxTsm = ~hxT.copy;
	~hxOn = 4.collect { |v| if(v < pcs.size, 1, 0) };
};

// pickup (as 25_sc_harmonium): an alt value acts once its knob moves 0.02; 150 ms quiet = a new stream; a jump over 0.2
// in a stream (the alt reset) = the default
~hxPick = { |name, v, now|
	var p = ~hxPicks[name], reset = false;
	if(p.notNil and: { now - p[\t] <= 0.15 } and: { (v - p[\last]).abs > 0.2 }, { reset = true });
	if(p.isNil or: { now - p[\t] > 0.15 } or: { reset }, { p = (base: v, live: false) });
	p[\t] = now;
	p[\last] = v;
	if(p[\live].not and: { (v - p[\base]).abs > 0.02 }, { p[\live] = true });
	~hxPicks[name] = p;
	if(reset, { \reset }, { p[\live] })
};

~hxFrozen = { (~hxState[\frzLatch] == 1) or: { ~hxState[\frzJack] == 1 } };
// a new chord (wheel, key or shape changed): voice-lead onto it (not while frozen: it waits for the release)
~hxRechord = { |dir = 1|
	var st = ~hxState, pcs = ~hxChord.(st[\wheel], st[\key], st[\shape]), moves = ~hxLead.(~hxT, pcs, dir);
	moves.do { |d, v| ~hxT[v] = ~hxT[v] + d };
	~hxOn = 4.collect { |v| if(v < pcs.size, 1, 0) };
};

// one control value in
~hxHandle = { |name, v, now|
	var st = ~hxState, primed = (now - st[\loaded]) > 1.0, z;
	switch(name,
		\speedsteps, { st[\gotSpeedSteps] = true; ~gestIn.(~hxGS, v, now, ~gestCfg) },
		\pitchsteps, { st[\gotPitchSteps] = true; ~gestIn.(~hxGP, v, now, ~gestCfg) },
		\speedcv, { st[\gotSpeedCv] = true; st[\speedCv] = v },
		// Speed without uf2_17's steps: its position moves 0.001 x (raw steps a pass)^3 (ui.py): the steps back
		\speed, { if(st[\gotSpeedSteps].not and: { st[\lastSpeed].notNil }, {
				var d = v - st[\lastSpeed];
				if(d.abs > 1e-6, { ~gestIn.(~hxGS, (d.abs / 0.001).cbrt.round.max(1) * d.sign, now, ~gestCfg) }) });
			st[\lastSpeed] = v },
		// Pitch = the 1V/oct jack alone with uf2_18 (pitchsteps,hold); older firmware: the encoder's position too
		\pitch, { st[\jackCents] = (v - 0.6) * 6000 },
		\start, { st[\cen] = ~hxCen.(v) },
		\size, { st[\sig] = ~hxSig.(v) },
		\density, { z = ~hxZone.(v, 6, st[\shape]); if(z != st[\shape], { st[\shape] = z; st[\pending] = 1 }) },
		\overlap, { st[\tau] = ~hxTau.(v) },
		\window, { st[\tim] = v.clip(0, 1) },
		\blend, { st[\mix] = v.clip(0, 1) },
		\source, { st[\src] = if(v > 0.5, 1, 0) },
		\freeze, { st[\frzLatch] = if(v > 0.5, 1, 0) },
		\freezegate, { st[\frzJack] = if(v > 0.5, 1, 0) },
		// Record: lit = cruise at the speed the helix had (turning, or coasting)
		\record, { var b = if(v > 0.5, 1, 0);
			if(b != st[\recLatch], {
				if(b == 1, { st[\cruise] = true; st[\vCruise] = if(st[\turning], { st[\vLast] }, { st[\vCoast] }) },
					{ st[\cruise] = false; st[\vCruise] = 0 });
				st[\turning] = false; st[\vCoast] = 0;        // (the turn so far is now the cruise, or it stops)
			});
			st[\recLatch] = b },
		\reset, { if(v > 0.5 and: { st[\lastReset] <= 0.5 } and: { primed }, { st[\strikes] = st[\strikes] + 1 });
			st[\lastReset] = v },
		\filestate, { var b = if(v > 0.5, 1, 0);
			if(primed and: { b == 1 } and: { st[\fileState] == 0 }, {
				st[\wheel] = (st[\wheel] + 1) % ~hxWheels.size; st[\pending] = 1 });
			st[\fileState] = b },
		{
			var m = ~hxAltMap[name], pk;
			if(m.notNil, {
				pk = ~hxPick.(name, v, now);
				if(pk == \reset, { st[m[0]] = m[1].(~hxAltDefaults[name]) }, { if(pk == true, { st[m[0]] = m[1].(v) }) });
			});
		}
	);
	nil
};

// the motion at time `now`: the helix (steps, flywheel, cruise, the Speed jack), the key wheel, the voices' glides
~hxMotion = { |now|
	var st = ~hxState, dt, g, rate, sgn, gain, ds, dp, frozen = ~hxFrozen.value;
	dt = if(st[\tTick].isNil, 0, { (now - st[\tTick]).clip(0, 0.05) });
	st[\tTick] = now;
	~gestFill.(~hxGS, now, ~gestCfg);
	~gestFill.(~hxGP, now, ~gestCfg);
	rate = ~gestRate.(~hxGS, now, ~gestCfg);
	sgn = ~hxGS[\dir];
	gain = ~hxGain.(rate, st[\sens]);
	ds = ~hxGS[\acc] - st[\sUsed];
	st[\sUsed] = ~hxGS[\acc];
	dp = ~hxGP[\acc] - st[\pUsed];
	st[\pUsed] = ~hxGP[\acc];
	if(frozen.not, {
		// the chroma wheel
		case
		{ st[\cruise] } {
			st[\vCruise] = st[\vCruise] + (ds / 4 * gain);
			st[\h] = st[\h] + (st[\vCruise] * dt);
		}
		// turning = the estimator still has a rate (it holds between a slow turn's steps, up to 0.12 s)
		{ (ds != 0) or: { rate > 0 } } {
			st[\h] = st[\h] + (ds / 4 * gain);
			if(ds != 0, { st[\vLast] = rate * sgn * gain });       // (on a step: the rate fades out after the last one)
			st[\vCoast] = 0;
			st[\turning] = true;
		}
		{ true } {
			if(st[\turning], {
				st[\turning] = false;
				st[\vCoast] = if(st[\tau] > 0, { st[\vLast] }, 0);
			});
			if(st[\turning].not and: { st[\tau] > 0 }, {
				st[\h] = st[\h] + (st[\vCoast] * dt);
				st[\vCoast] = st[\vCoast] * (dt.neg / st[\tau]).exp;
				if(st[\vCoast].abs < 0.5, { st[\vCoast] = 0 });          // at rest (below half a cent a second)
			}, { if(st[\turning].not, { st[\vCoast] = 0 }) });
		};
		st[\h] = st[\h] + (~hxJackRate.(st[\speedCv]) * dt);
		// the key wheel: a detent = 4 raw steps
		st[\pRem] = st[\pRem] + dp;
		while({ st[\pRem].abs >= 4 }, {
			var s = st[\pRem].sign.asInteger;
			st[\key] = st[\key] + s; st[\pRem] = st[\pRem] - (4 * s); st[\pDir] = s; st[\pending] = 1 });
		if(st[\pending].notNil, { st[\pending] = nil; ~hxRechord.(st[\pDir]) });
	});
	// the voices glide to their notes (also while frozen: a chord already on its way arrives)
	4.do { |v| ~hxTsm[v] = ~hxTsm[v] + ((~hxT[v] - ~hxTsm[v]) * (1 - (dt.neg / (st[\glide] / 3)).exp)) };
	nil
};

// the state -> the synth's settings: each voice's position in octaves, wrapped to the stack (the synth smooths it on
// a circle, so the wrap never glides back)
~hxPlan = { |now|
	var st = ~hxState;
	(u: 4.collect { |v| ((st[\h] + ~hxTsm[v] + st[\jackCents] + st[\tune]) / 1200) % ~hxN },
		on: ~hxOn, harm: st[\src], cen: st[\cen], sig: st[\sig], tim: st[\tim], mix: st[\mix], width: st[\width],
		depth: st[\depth], room: st[\room], inGain: st[\inGain])
};

// ---- the SynthDefs -------------------------------------------------------------------------------------------------
// hx_core (the four Shepard voices; writes each voice's smoothed position and level to control buses) -> hx_in (the
// input helix on the root voice) -> hx_harm (on the other voices) -> hx_out (Blend, room, the soft clip). The two
// input synths are paused while unused (Blend fully anticlockwise / Source unlit): their eight pitch shifters cost
// about as much as the voices.
// buses: pos = 8 control (4 positions, 4 voice levels); chord, inp = 2 audio each
~hxDefs = {
	var n = ~hxN, fLow = ~hxFLow;
	// a voice's two input copies: an octave apart on a two-octave window, each fading out where it wraps
	var copies = { |inp, p| [p.wrap(0, 2), (p + 1).wrap(0, 2)].collect { |q|
		PitchShift.ar(inp, 0.1, 2 ** (q - 1), 0, 0.004) * (0.5pi * q).sin.squared }.sum };
	[
		SynthDef(\hx_core, { |chord = 4, pos = 100, u0 = 0, u1 = 0.333, u2 = 0.583, u3 = 0, on0 = 1, on1 = 1, on2 = 1,
			on3 = 0, cen = 8.6, sig = 2, tim = 0, width = 0.5, depth = 0.5, t_strike = 0|
			var us = [u0, u1, u2, u3], ons = [on0, on1, on2, on3].collect { |o| Lag.kr(o, 0.15) };
			var env = EnvGen.kr(Env.perc(0.005, 0.9, 1, -4), t_strike) * depth.lag(0.05);
			var cenE = cen.lag(0.1) + (1.2 * env), sg = sig.lag(0.1), tm = tim.lag(0.05);
			var fb = (tm * 2.4).clip(0, 1.2) * (1 - ((tm - 0.5) * 2).clip(0, 1)), bellA = ((tm - 0.5) * 2).clip(0, 1);
			var pans = [-0.6, 0.6, -0.25, 0.25] * width.lag(0.1), sum = [0, 0], ps = [];
			us.do { |u, v|
				var ang = 2pi * u / n, cs = Lag.kr(cos(ang), 0.03), sn = Lag.kr(sin(ang), 0.03);
				var p = (sn.atan2(cs) / 2pi).wrap(0, 1) * n;           // the position on the stack, 0 .. n octaves
				var xs = n.collect { |k| (p + k).wrap(0, n) };
				var amps = xs.collect { |x|
					exp(-0.5 * (((log2(fLow) + x) - cenE) / sg).squared)
					* ((x.clip(0, 1) * 0.5pi).sin.squared) * (((n - x).clip(0, 1) * 0.5pi).sin.squared) };
				var nrm = (amps.squared.sum + 1e-6).sqrt.reciprocal;
				var sig1 = xs.collect { |x, k|
					var f = fLow * (2 ** x);
					(SinOscFB.ar(f, fb * ((8000 - f) / 6000).clip(0, 1))
						+ (SinOsc.ar(f * 2.756) * bellA * 0.7 * (f < 5800))) * amps[k]
				}.sum * nrm * ons[v];
				sum = sum + Pan2.ar(sig1, pans[v]);
				ps = ps.add(p);
			};
			ReplaceOut.kr(pos, ps ++ ons);
			Out.ar(chord, sum * 0.25 * (1 + (1.5 * env)) / ons.sum.max(1).sqrt);
		}),
		// the input helix: the root voice (hx_in) and the other three (hx_harm, Source)
		SynthDef(\hx_in, { |inp = 6, pos = 100, width = 0.5, inGain = 1, harm = 0|
			var x = (SoundIn.ar(0) + SoundIn.ar(1)) * 0.7071 * inGain.lag(0.05), c = In.kr(pos, 8);
			var pan = -0.6 * width.lag(0.1), hm = harm.lag(0.1), nOn = c[4..7].sum;
			Out.ar(inp, Pan2.ar(copies.(x, c[0]) * c[4], pan) * 0.8 / (1 + (hm * (nOn - 1))).max(1).sqrt);
		}),
		SynthDef(\hx_harm, { |inp = 6, pos = 100, width = 0.5, inGain = 1, harm = 0|
			var x = (SoundIn.ar(0) + SoundIn.ar(1)) * 0.7071 * inGain.lag(0.05), c = In.kr(pos, 8);
			var pans = [0.6, -0.25, 0.25] * width.lag(0.1), hm = harm.lag(0.1), nOn = c[4..7].sum;
			Out.ar(inp, (1..3).collect { |v| Pan2.ar(copies.(x, c[v]) * c[4 + v], pans[v - 1]) }.sum
				* hm * 0.8 / (1 + (hm * (nOn - 1))).max(1).sqrt);
		}),
		SynthDef(\hx_out, { |out = 0, chord = 4, inp = 6, mix = 0, room = 0.25|
			var m = mix.lag(0.05), o, l, r, c, d;
			o = (In.ar(chord, 2) * cos(0.5pi * m)) + (In.ar(inp, 2) * sin(0.5pi * m));
			#l, r = FreeVerb2.ar(o[0], o[1], room.lag(0.1) * 0.6, 0.8, 0.5);
			o = LeakDC.ar([l, r], 0.9995);
			c = o.clip(-0.7, 0.7);
			d = o - c;
			Out.ar(out, c + (d * 0.3 / (0.3 + d.abs)));
		})
	]
};

// ---- the plan -> messages (~hxSend: the server live, a score in the tests) ----------------------------------------
// ids and buses: the tests' fixed numbers (live: from the server)
~hxCtx = (core: 1000, inr: 1001, harm: 1002, out: 1003, pos: 100, chord: 4, inp: 6);
~hxLog = { |text| if(~hxQuiet != true, { ("sc_helix " ++ text).postln }) };
~hxSet = { |node, k, v, eps = 0| var key = (node ++ k).asSymbol;
	if(~hxSent[key].isNil or: { (~hxSent[key] - v).abs > eps }, {
		~hxSent[key] = v; ~hxSend.([\n_set, ~hxCtx[node], k, v]) }) };
// run or pause a synth (paused 0.25 s after it falls silent: its fade has finished)
~hxRun = { |node, want, now|
	var key = (node ++ \run).asSymbol, offAt = (node ++ \offAt).asSymbol;
	if(want, { ~hxRunAt[offAt] = nil; if(~hxSent[key] != 1, { ~hxSent[key] = 1; ~hxSend.([\n_run, ~hxCtx[node], 1]) }) }, {
		if(~hxSent[key] == 1, {
			if(~hxRunAt[offAt].isNil, { ~hxRunAt[offAt] = now + 0.25 });
			if(now >= ~hxRunAt[offAt], { ~hxSent[key] = 0; ~hxRunAt[offAt] = nil; ~hxSend.([\n_run, ~hxCtx[node], 0]) });
		});
	});
};
~hxLast = ();
~hxTick = { |now|
	var st = ~hxState, pl, root, inOn;
	~hxMotion.(now);
	pl = ~hxPlan.(now);
	pl[\u].do { |u, v| ~hxSet.(\core, ("u" ++ v).asSymbol, u, 1e-6) };
	pl[\on].do { |o, v| ~hxSet.(\core, ("on" ++ v).asSymbol, o) };
	[\cen, \sig, \tim, \width, \depth].do { |k| ~hxSet.(\core, k, pl[k]) };
	[\inr, \harm].do { |nd| [\width, \inGain, \harm].do { |k| ~hxSet.(nd, k, pl[k]) } };
	[\mix, \room].do { |k| ~hxSet.(\out, k, pl[k]) };
	inOn = pl[\mix] > 0.001;
	~hxRun.(\inr, inOn, now);
	~hxRun.(\harm, inOn and: { pl[\harm] == 1 }, now);
	if(st[\strikes] != (~hxLast[\strikes] ? 0), { ~hxLast[\strikes] = st[\strikes]; ~hxSend.([\n_set, ~hxCtx[\core], \t_strike, 1]) });
	// the log (zz_sc_log)
	root = ~hxRoot.(st[\wheel], st[\key]);
	[[\wheel, { "wheel " ++ ~hxWheels[st[\wheel]][\name] }],
		[\chord, { "chord " ++ ~hxShapes[st[\shape]][\name] ++ " on " ++ ~hxNames[root] }],
		[\cruise, { if(st[\cruise], { "cruise on" }, { "cruise off" }) }],
		[\frz, { "brake " ++ if(~hxFrozen.value, "on", "off") }],
		[\src, { "input " ++ ["root only", "harmonised"][st[\src]] }]
	].do { |e|
		var v = switch(e[0], \wheel, { st[\wheel] }, \chord, { [st[\shape], root, st[\wheel]] }, \cruise, { st[\cruise] },
			\frz, { ~hxFrozen.value }, \src, { st[\src] });
		if(~hxLast[e[0]] != v, { ~hxLast[e[0]] = v; ~hxLog.(e[1].value) });
	};
};

// the start: the four synths in order
~hxStart = {
	var c = ~hxCtx;
	~hxSent = ();
	~hxRunAt = ();
	~hxLast = (strikes: ~hxState[\strikes]);
	~hxSend.([\s_new, \hx_core, c[\core], 1, 1, \chord, c[\chord], \pos, c[\pos]]);
	~hxSend.([\s_new, \hx_in, c[\inr], 1, 1, \inp, c[\inp], \pos, c[\pos]]);
	~hxSend.([\s_new, \hx_harm, c[\harm], 1, 1, \inp, c[\inp], \pos, c[\pos]]);
	~hxSend.([\s_new, \hx_out, c[\out], 1, 1, \chord, c[\chord], \inp, c[\inp]]);
	// (they start running; the first ticks pause them if unused: a pause sent here could share a timestamp with the
	// first tick's run, and a sorted score doesn't keep their order)
	~hxSent[\inrrun] = 1;
	~hxSent[\harmrun] = 1;
};

~hxReset.value;

if(~nrtTest.isNil, {
	s.waitForBoot({
		var names = [\start, \size, \density, \overlap, \window, \blend, \speed, \pitch, \speedsteps, \pitchsteps,
			\speedcv, \record, \filestate, \source, \freeze, \freezegate, \reset, \start_alt, \size_alt, \density_alt,
			\overlap_alt, \window_alt, \blend_alt, \pitch_alt];
		~hxDefs.value.do(_.add);
		s.sync;
		~hxCtx = (core: s.nextNodeID, inr: s.nextNodeID, harm: s.nextNodeID, out: s.nextNodeID,
			pos: Bus.control(s, 8).index, chord: Bus.audio(s, 2).index, inp: Bus.audio(s, 2).index);
		~hxSend = { |msg| s.sendMsg(*msg) };
		~hxReset.(Main.elapsedTime);
		~hxStart.value;
		s.sync;
		names.do { |name|
			OSCdef(("hx_" ++ name).asSymbol, { |msg| ~hxHandle.(name, msg[1], Main.elapsedTime) },
				("/neb/" ++ name).asSymbol, recvPort: 3000);
		};
		SystemClock.sched(0.01, { ~hxTick.(Main.elapsedTime); 0.01 });
		SystemClock.sched(4, {
			if(~hxState[\gotSpeedSteps].not, { ~hxLog.("no speedsteps: firmware uf2_17 or later gives Speed's raw steps (now a rough fallback)") });
			if(~hxState[\gotPitchSteps].not, { ~hxLog.("no pitchsteps: firmware uf2_18 gives Pitch's raw steps (now Pitch only transposes)") });
			if(~hxState[\gotSpeedCv].not, { ~hxLog.("no speedcv: firmware uf2_20 makes the Speed jack a glide") });
			nil });
		SystemClock.sched(20, { var lastHigh = ~hxCpuLogged ? -100;
			if(~hxCpuFirst != true or: { s.peakCPU > 70 and: { Main.elapsedTime - lastHigh > 10 } }, {
				~hxCpuFirst = true;
				~hxCpuLogged = Main.elapsedTime;
				("sc_helix cpu " ++ s.avgCPU.round(0.1) ++ " % (peak " ++ s.peakCPU.round(0.1) ++ ")").postln });
			1 });
		"30_sc_helix running".postln;
	});
});
