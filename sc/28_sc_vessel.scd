// nebconfigbegin
// pitchsteps,hold
// speedsteps,hold
// ignoregate,record,file,freeze,source
// gatelevels,record,file,freeze,source
// start_alt,0.5
// size_alt,0.48
// density_alt,0.4
// overlap_alt,0.6
// window_alt,0.564
// blend_alt,0.5
// pitch_alt,0.5
// nebconfigend
/*
28_sc_vessel: Pressure Vessel, an unstable drone machine of air. Two chambers you pump up and let down with the
encoders feed five voices through valves: a reed, a flue pipe, a free reed, a whistle and a squealer. Each voice
speaks only above its own pressure, overblows or chokes when pushed, and takes air the others were using. A safety
valve on each chamber chatters when the pressure gets too high. After the owner's pick from a list of follow-up ideas
(2026-12-30, "Pressure Vessel", with Bellows & Valve folded in); three walk-through rounds, all recommended but the
gesture (docs/VESSEL.md). MIT. Needs the Vessel UGen (sc_runtime.tgz from 2026-12-30: Vessel.so + Vessel.sc); without
it the patch beeps softly every 2 s and logs why. Firmware uf2_18 (Pitch's raw steps, a clean 1V/oct Pitch jack, the
jacks as held gates), uf2_19 best (every step arrives).

  Speed (encoder) chamber A: clockwise pumps air in (the faster, the more), anticlockwise opens the vent (the faster,
                  the wider); still = it holds (the open voices use the air, a little leaks)
  Pitch (encoder) chamber B, the same; the Pitch jack = 1V/oct for every voice
  Start           root: C1 .. C5
  Size            chord set: the five voices' pitches (octaves, fifths, sus4, minor 7, harmonics, cluster, Bhairav,
                  quartal)
  Density         chamber size: small = quick and jumpy, large = a slow reservoir
  Overlap         the valve between the chambers: 0 = two machines; up = they share air (a pressure difference
                  whistles through the gap)
  Window          the safety valves: low = they burp early; high = the pressure climbs into overblowing and squeals
  Blend           air and machine: clean pipes .. breath, pump chuff, vent hiss, valve clatter
  Record          valve: the reed (chamber A)        each press toggles its valve; Record and Freeze start open
  File            valve: the flue pipe (chamber A)   (the button lights flip on every press, so they can't show
  Freeze          valve: the free reed (chamber B)    which valves are open: listen)
  Source (tap)    valve: the whistle (chamber B); hold = the alt layer, as always
  Reset           valve: the squealer (on whichever chamber is fuller): a tap toggles it, held = open while held
  jacks           Record / File / Freeze / Source / Reset: that valve open while the gate is high (a trigger into
                  Reset toggles it)
  alt (hold Source; each acts once its knob moves): Start = B's transposition (+-12 semitones), Size = tension (the
    voices' thresholds), Density = leak, Overlap = stereo spread, Window = vent size (fully clockwise = no vent: turning back
    and the Speed jack's negative half do nothing), Blend = input level (the audio
    input rings the open reed, flue and whistle), Pitch = sensitivity (x0.25 .. x4); alt Speed = the module's input
    gain, untouched

How it is built: the gesture estimator (Friction's reusable block) turns each encoder's raw steps into a pump and a
vent amount; one synth (vs_core) holds the Vessel UGen (sc/ugens/specsnap: the chambers, valves and voices). OSC
/neb/<name> (port 3000) goes to ~vsHandle (the control state), ~vsCommit turns the state into synth settings sent
through ~vsSend, so tools/sc_vessel_tests.py renders exactly what the module plays. With ~nrtTest set only the
functions and the SynthDef are defined.
*/

// ==== gesture estimator (reusable: copy this block into another patch) ==============================================
// Raw signed encoder steps in (one message per firmware pass, ~5.3 ms; uf2_17 speedsteps / uf2_18 pitchsteps), a
// bow and a choke amount out (0..1). API:
//   g = ~gestNew.value;                      one per encoder
//   ~gestIn.(g, n, now, ~gestCfg)            each /neb/speedsteps (or pitchsteps) message (n signed, + = clockwise)
//   ~gestOut.(g, now, ~gestCfg, sens)        -> [bow, choke, signed rate in detents/s]; call it often (100 Hz)
//   ~gestBout.(g, now, name, ~gestCfg)       -> a log line once a bout of turning has rested 0.5 s, else nil
// The firmware's sender (uf2_17 / uf2_18 scsender.select) passes a value only when it differs from the last pass's,
// so turning steadily at the same count every pass arrives once. ~gestIn puts the missing passes back: a nonzero
// count repeats every `pass` s until a different value comes (stopping always sends a 0), and the passes between
// two messages are filled in when the second arrives. If two equal counts ever arrive within 20 ms the firmware
// sends every pass (a fixed sender), and the filling stops for good.
// The rate: the steps in the last `win` s (a single detent from rest reads as a short, gentle pulse) or, while
// turning steadily, one detent over the time its `spd` raw steps took (held a little longer than that gap, at
// most `idle`): continuous above ~10 detents a second, each detent its own scrape below. The latest direction wins
// at once, except that `chatter` raw steps against a motion still in progress (within `guard` s) are needed to
// reverse it (an encoder bouncing at a detent). Bow contact builds up (engagement, `engUp`), so one detent is a
// light scrape and a sustained turn a full bow; the choke has no build-up. Nothing is summed over time: spinning
// for an hour leaves no offset, and alternating directions never cancel out.
~gestCfg = (spd: 4, win: 0.08, idle: 0.12, chatter: 2, guard: 0.15, pend: 0.05, vBow: 16, vChoke: 14,
	engUp: 0.15, engDown: 0.25, engFloor: 0.2, pass: 0.0053);
~gestNew = { (dir: 0, hist: [], times: [], tLast: -100, revN: 0, revT: -100, eng: 0, tEng: nil,
	bT0: nil, tAny: -100, bMsgs: 0, bPos: 0, bNeg: 0, bRev: 0, bPeak: 0,
	inLast: 0, inT: -100, inDone: 0, dedupe: true) };
// the passes the sender dropped (a repeat of inLast) up to `now`: each `pass` after the last message, half a pass late
~gestFill = { |g, now, cfg|
	var due;
	// (at most 1.2 s on: the sender repeats every value once a second anyway)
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
		// the passes between the last message and this one repeated it (fewer, if some were filled in already)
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
~gestBowCurve = { |x| 1 - (-1.3 * (x.max(0) ** 0.8)).exp };
~gestChokeCurve = { |x| 1 - (x.max(0) ** 1.5).neg.exp };
~gestOut = { |g, now, cfg, sens = 1|
	var r, bow = 0, choke = 0, dt;
	~gestFill.(g, now, cfg);
	r = ~gestRate.(g, now, cfg);
	dt = if(g[\tEng].isNil, 0, { (now - g[\tEng]).clip(0, 0.1) });
	g[\tEng] = now;
	if((g[\dir] > 0) and: { r > 0 }, {
		g[\eng] = g[\eng] + ((1 - g[\eng]) * (1 - (dt.neg / cfg[\engUp]).exp));
		bow = ~gestBowCurve.(r * sens / cfg[\vBow]) * (cfg[\engFloor] + ((1 - cfg[\engFloor]) * g[\eng]));
	}, {
		g[\eng] = g[\eng] * (dt.neg / cfg[\engDown]).exp;
		if((g[\dir] < 0) and: { r > 0 }, { choke = ~gestChokeCurve.(r * sens / cfg[\vChoke]) });
	});
	if(g[\bT0].notNil, { g[\bPeak] = max(g[\bPeak], r) });
	[bow, choke, r * g[\dir]]
};
~gestNum = { |x| if(x == x.round, { x.asInteger }, { x.round(0.1) }) };
~gestBout = { |g, now, name, cfg|
	var txt = nil;
	if(g[\bT0].notNil and: { (now - g[\tAny]) > 0.5 }, {
		txt = name ++ ": " ++ g[\bMsgs] ++ " messages, " ++ ~gestNum.(g[\bPos]) ++ " raw steps cw + " ++ ~gestNum.(g[\bNeg])
			++ " ccw in " ++ (g[\tAny] - g[\bT0]).round(0.01) ++ " s, " ++ g[\bRev] ++ " reversals, peak "
			++ g[\bPeak].round(0.1) ++ " detents/s (at " ++ cfg[\spd] ++ " raw steps a detent)";
		g[\bT0] = nil; g[\bMsgs] = 0; g[\bPos] = 0; g[\bNeg] = 0; g[\bRev] = 0; g[\bPeak] = 0;
	});
	txt
};
// ==== end of the gesture estimator ==================================================================================

// ---- the voices -----------------------------------------------------------------------------------------------------
~vsN = 5;
~vsNames = ["reed", "flue", "free reed", "whistle", "squealer"];   // Vessel's types 0..4, one per valve
~vsDefaultValves = [1, 0, 1, 0, 0];                                 // at load: the reed (A) and the free reed (B)
// the chord sets: semitones above the root for [reed (A), flue (A), free reed (B), whistle (B), squealer]
~vsSets = [
	[0, 12, 12, 36, 24],    // octaves
	[0, 19, 7, 31, 26],     // fifths
	[0, 17, 5, 34, 22],     // sus4
	[0, 15, 10, 31, 19],    // minor 7
	[0, 19, 12, 36, 28],    // harmonics (1, 3, 2, 8, 5)
	[0, 13, 2, 25, 14],     // cluster
	[0, 13, 4, 31, 20],     // Bhairav (Sa, komal Re, Ga, Pa, komal Dha)
	[0, 17, 10, 27, 15]     // quartal
];
~vsSetNames = ["octaves", "fifths", "sus4", "minor 7", "harmonics", "cluster", "Bhairav", "quartal"];

// ---- the controls' curves ---------------------------------------------------------------------------------------------
~vsMidi = { |start| 24 + (48 * start.clip(0, 1)) };                  // Start: C1 .. C5
~vsSet = { |size| (size.clip(0, 1) * 8).floor.clip(0, 7).asInteger }; // Size: 8 chord sets
~vsVol = { |density| 0.25 * (16 ** density.clip(0, 1)) };            // Density: chamber volume 0.25 .. 4
~vsPumpMax = { |vol| 3 * sqrt(vol) };                                 // a full pump (bigger chambers take more air)
~vsConnect = { |ov| (((ov.clip(0, 1) - 0.02) / 0.98).clip(0, 1)) ** 1.5 };   // Overlap: the valve between them
~vsRelief = { |window| 0.8 * (5 ** window.clip(0, 1)) };              // Window: safety valves 0.8 .. 4
~vsAir = { |blend| 0.05 + (0.7 * blend.clip(0, 1)) };                 // Blend: breath in the voices
~vsMach = { |blend| 0.1 + (1.4 * (blend.clip(0, 1) ** 1.5)) };        //        and the machine's level
~vsOffB = { |v| (v.clip(0, 1) - 0.5) * 24 };                          // alt Start: B +-12 semitones
~vsTension = { |v| 0.6 * (3 ** v.clip(0, 1)) };                       // alt Size: tension 0.6 .. 1.8
~vsLeak = { |v| 0.005 * (100 ** v.clip(0, 1)) };                      // alt Density: leak 0.005 .. 0.5 /s
// alt Window: vent size 0.15 .. 1 over 0 .. 0.94 (0.94 .. 0.96 = the largest); 0.96 and up = no vent (the owner:
// "fully clockwise should be no-choke"): the encoders' anticlockwise turns and the Speed jack's negative half do nothing
~vsVentMax = 0.94;
~vsNoVentAt = 0.96;
~vsVent = { |v| if((v ? 0) >= ~vsNoVentAt, 0, { 0.15 * ((1 / 0.15) ** (v / ~vsVentMax).clip(0, 1)) }) };
~vsInGain = { |v| if(v < 0.02, 0, { 0.02 * (50 ** v.clip(0, 1)) }) }; // alt Blend: input 0 .. 1
~vsSens = { |v| 4 ** ((v.clip(0, 1) - 0.5) * 2) };                    // alt Pitch: sensitivity x0.25 .. x4
~vsAltKeys = [\start_alt, \size_alt, \density_alt, \overlap_alt, \window_alt, \blend_alt, \pitch_alt];
~vsAltDefaults = (start_alt: 0.5, size_alt: 0.48, density_alt: 0.4, overlap_alt: 0.6, window_alt: 0.564,
	blend_alt: 0.5, pitch_alt: 0.5);
~vsTap = 0.25;    // Reset: a press shorter than this toggles the squealer; longer = open while held

~vsReset = { |now = 0|
	~vsState = (start: 0.4, size: 0.0, density: 0.5, overlap: 0, window: 0.55, blend: 0.4, pitch: 0.6,
		valve: ~vsDefaultValves.copy, gate: [0, 0, 0, 0, 0], latch: (), fileState: 0, resetLevel: 0, resetT: -100,
		gotResetGate: false, lastReset: 0, gotSpeedSteps: false, gotPitchSteps: false, gotLevels: false,
		lastSpeed: nil, lastPitch: nil, cv: 0, loaded: now);
	~vsAltKeys.do { |k| ~vsState[k] = ~vsAltDefaults[k] };
	~vsPicks = ();
	~vsG = [~gestNew.value, ~gestNew.value];
};
~vsReset.value;

// pickup (as Friction): an alt value does nothing until its knob moves 0.02 from where its stream started; 150 ms quiet
// = a new stream (Source let go); a jump over 0.2 in a stream (the alt reset) = the default
~vsPick = { |name, v, now|
	var p = ~vsPicks[name], reset = false;
	if(p.notNil and: { now - p[\t] <= 0.15 } and: { (v - p[\last]).abs > 0.2 }, { reset = true });
	if(p.isNil or: { now - p[\t] > 0.15 } or: { reset }, { p = (base: v, live: false) });
	p[\t] = now;
	p[\last] = v;
	if(p[\live].not and: { (v - p[\base]).abs > 0.02 }, { p[\live] = true });
	~vsPicks[name] = p;
	if(reset, { \reset }, { p[\live] })
};

// raw steps for chamber x (0 = A / Speed, 1 = B / Pitch): ignored for 1 s after a load (no stored action)
~vsSteps = { |x, n, now|
	if((now - ~vsState[\loaded]) > 1.0, { ~gestIn.(~vsG[x], n, now, ~gestCfg) });
};

// a button's latch (it flips on every press): each change after the first second toggles valve k (the values that
// arrive at load are where the lights happen to be, not presses)
~vsLatch = { |name, k, v, now|
	var st = ~vsState, b = if(v > 0.5, 1, 0), last = st[\latch][name];
	if(last.notNil and: { b != last } and: { (now - st[\loaded]) > 1.0 }, { st[\valve][k] = 1 - st[\valve][k] });
	st[\latch][name] = b;
};

// one control value in: the state changes (the synth follows at the next ~vsCommit)
~vsHandle = { |name, v, now|
	var st = ~vsState, primed = (now - st[\loaded]) > 1.0, dlt;
	switch(name,
		\start, { st[\start] = v },
		\size, { st[\size] = v },
		\density, { st[\density] = v },
		\overlap, { st[\overlap] = v },
		\window, { st[\window] = v },
		\blend, { st[\blend] = v },
		\speedsteps, { st[\gotSpeedSteps] = true; ~vsSteps.(0, v, now) },
		\speedcv, { st[\cv] = v },
		\pitchsteps, { if(st[\gotPitchSteps].not, { st[\gotPitchSteps] = true; st[\pitch] = 0.6 }); ~vsSteps.(1, v, now) },
		// firmware before uf2_17: Speed's position pumps / vents A, roughly (its acceleration undone, as Friction)
		\speed, {
			if(st[\gotSpeedSteps].not and: { st[\lastSpeed].notNil }, {
				dlt = v - st[\lastSpeed];
				if((dlt.abs > 0.0001) and: { dlt.abs < 0.2 }, { ~vsSteps.(0, dlt.sign * ((dlt.abs / 0.001) ** (1 / 3)) * 2, now) });
			});
			st[\lastSpeed] = v;
		},
		// Pitch: the 1V/oct jack alone with uf2_18 (pitchsteps,hold); older firmware: the encoder is in it too, so it
		// pumps / vents B roughly and nothing is transposed
		\pitch, {
			if(st[\gotPitchSteps], { st[\pitch] = v }, {
				if(st[\lastPitch].notNil, {
					dlt = v - st[\lastPitch];
					if((dlt.abs > 0.0001) and: { dlt.abs < 0.15 }, { ~vsSteps.(1, dlt.sign * ((dlt.abs / 0.001) ** (1 / 3)) * 2, now) });
				});
				st[\lastPitch] = v;
			});
		},
		\record, { ~vsLatch.(\record, 0, v, now) },
		\freeze, { ~vsLatch.(\freeze, 2, v, now) },
		\source, { ~vsLatch.(\source, 3, v, now) },
		// File: a press (the button's momentary state) toggles the flue
		\filestate, { var b = if(v > 0.5, 1, 0);
			if(primed and: { b == 1 } and: { st[\fileState] == 0 }, { st[\valve][1] = 1 - st[\valve][1] });
			st[\fileState] = b;
		},
		\recordgate, { st[\gate][0] = if(v > 0.5, 1, 0); st[\gotLevels] = true },
		\filegate, { st[\gate][1] = if(v > 0.5, 1, 0); st[\gotLevels] = true },
		\freezegate, { st[\gate][2] = if(v > 0.5, 1, 0); st[\gotLevels] = true },
		// sourcegate is also the stock trigger channel (a 10 ms pulse): a level only once the other levels are seen
		\sourcegate, { if(st[\gotLevels], { st[\gate][3] = if(v > 0.5, 1, 0) }) },
		// Reset (uf2_16 resetgate: the button held or the jack high): open while high; released within ~vsTap = a
		// tap, which toggles the squealer's valve
		\resetgate, { var b = if(v > 0.5, 1, 0);
			st[\gotResetGate] = true;
			if(b == 1 and: { st[\resetLevel] == 0 }, { st[\resetT] = now });
			if(b == 0 and: { st[\resetLevel] == 1 } and: { primed } and: { (now - st[\resetT]) < ~vsTap }, {
				st[\valve][4] = 1 - st[\valve][4] });
			st[\resetLevel] = b;
			st[\gate][4] = if(b == 1 and: { primed }, 1, 0);
		},
		// firmware before uf2_16: Reset only as a pulse per press: each toggles the squealer
		\reset, {
			if(st[\gotResetGate].not and: { v > 0.5 } and: { st[\lastReset] <= 0.5 } and: { primed }, {
				st[\valve][4] = 1 - st[\valve][4] });
			st[\lastReset] = v;
		},
		{
			var pk;
			if(~vsAltKeys.includes(name), {
				pk = ~vsPick.(name, v, now);
				if(pk == \reset, { st[name] = ~vsAltDefaults[name] });
				if(pk == true, { st[name] = v });
			});
		}
	);
	nil
};

// the five voices' frequencies from the state
~vsFreqs = { |st|
	var root = ~vsMidi.(st[\start]) + ((st[\pitch] - 0.6) * 60), set = ~vsSets[~vsSet.(st[\size])];
	var offB = ~vsOffB.(st[\start_alt]);
	set.collect { |o, k| (root + o + if((k == 2) or: { k == 3 }, offB, 0)).midicps.clip(20, 12000) }
};

// the state at time `now` -> the synth's settings
// the Speed jack as a turn (firmware uf2_20: speedsteps,hold sends it alone as speedcv, about -1 .. +1 for
// -5 .. +5 V): positive = clockwise, negative = anticlockwise, the same strength as turning at x5 the voltage in
// detents/s over the gesture's scale; a deadband round 0 V. Both bodies / chambers at once (the owner's pick)
~cvTurn = { |cv, sens = 1|
	var c = cv ? 0, dz = 0.02;
	[if(c > dz, { ~gestBowCurve.((c - dz) * 5 * sens) }, 0), if(c < dz.neg, { ~gestChokeCurve.((c.neg - dz) * 5 * sens) }, 0)]
};
~vsPlan = { |now|
	var st = ~vsState, vol = ~vsVol.(st[\density]), sens = ~vsSens.(st[\pitch_alt]), pm = ~vsPumpMax.(vol);
	var vent = ~vsVent.(st[\window_alt]);
	// the encoders, and the Speed jack on both chambers (the strongest wins)
	var cv = ~cvTurn.(st[\cv], sens);
	var ge = [0, 1].collect { |x| var e = ~gestOut.(~vsG[x], now, ~gestCfg, sens); [max(e[0], cv[0]), max(e[1], cv[1])] };
	(pumpA: pm * ge[0][0], pumpB: pm * ge[1][0], ventA: vent * ge[0][1], ventB: vent * ge[1][1],
		connect: ~vsConnect.(st[\overlap]), leak: ~vsLeak.(st[\density_alt]), vol: vol, relief: ~vsRelief.(st[\window]),
		tension: ~vsTension.(st[\size_alt]), air: ~vsAir.(st[\blend]), mach: ~vsMach.(st[\blend]),
		spread: st[\overlap_alt].clip(0, 1), lg: ~vsInGain.(st[\blend_alt]), fr: ~vsFreqs.(st),
		op: ~vsN.collect { |k| max(st[\valve][k], st[\gate][k]) })
};

// ---- the SynthDef --------------------------------------------------------------------------------------------------
// (the class through a symbol: a missing class named in the code would stop the whole file compiling)
~vsCls = \Vessel.asClass;
~vsDefs = {
	[
		SynthDef(\vs_core, { |out = 0|
			var o, cl, dd, pr = \probe.kr(0), pA = DC.kr(0), pB = DC.kr(0);
			if(~vsCls.notNil, {
				var pumpA = \pumpA.kr(0).lag(0.05), pumpB = \pumpB.kr(0).lag(0.05);
				var ventA = \ventA.kr(0).lag(0.02), ventB = \ventB.kr(0).lag(0.02);
				var conn = \connect.kr(0).lag(0.1), leak = \leak.kr(0.03).lag(0.2), vol = \vol.kr(1).lag(0.3);
				var relief = \relief.kr(2).lag(0.1), tension = \tension.kr(1).lag(0.2), air = \air.kr(0.3).lag(0.1);
				var mach = \mach.kr(0.3).lag(0.1), spread = \spread.kr(0.6).lag(0.1);
				var fr = Lag.kr(\fr.kr(220 ! 5), 0.05), op = \op.kr(0 ! 5);
				// the squealer sits on whichever chamber is fuller (the pressures a block ago; a little hysteresis)
				// (Schmitt isn't in SC 3.10's core: the previous block's choice comes back as a third value)
				var pin = LocalIn.kr(3), d0 = pin[1] - pin[0];
				var sqCh = (pin[2] * (d0 > -0.05)) + ((1 - pin[2]) * (d0 > 0.05));
				var ch = [0, 0, 1, 1, sqCh];
				// the audio input rings the open reed, flue and whistle (alt Blend; 0 fully anticlockwise)
				var inp = Mix(SoundIn.ar([0, 1])) * 0.7071 * \lg.kr(0.14).lag(0.1);
				var v = ~vsCls.ar(pumpA, pumpB, ventA, ventB, conn, leak, vol, vol, relief, tension, air, inp,
					5.collect { |k| [fr[k], op[k], ch[k], k] });
				var pans = [-0.45, -0.8, 0.45, 0.8, 0] * spread;
				// (balanced at a full chamber: the free reed's buzz grows strongly with the pressure)
				var gains = [0.35, 0.4, 0.15, 0.25, 0.22];
				var dP, gap;
				pA = A2K.kr(v[7]);
				pB = A2K.kr(v[8]);
				// the gap between the chambers whistles when the valve is open and the pressures differ
				dP = (pA - pB).abs;
				gap = BPF.ar(WhiteNoise.ar, (2200 + (900 * dP.min(3))).lag(0.1), 0.06) *
					(conn * dP.sqrt.min(2)).lag(0.05) * 0.5 * mach;
				LocalOut.kr([pA, pB, sqCh]);
				pans[4] = ((sqCh * 2) - 1) * 0.3 * spread;
				o = Mix(5.collect { |k| Pan2.ar(v[k] * gains[k], pans[k]) }) +
					Pan2.ar(v[5] * mach * 0.5, -0.6 * spread) + Pan2.ar(v[6] * mach * 0.5, 0.6 * spread) + gap;
				o = o * \mixV.kr(1);
			}, {
				// no Vessel UGen in this runtime: a soft beep every 2 s (the log says why)
				o = SinOsc.ar(880) * EnvGen.kr(Env.perc(0.005, 0.15), Impulse.kr(0.5)) * 0.05 ! 2;
			});
			// out: the level, DC block, a soft clip (linear to 0.7): a safety
			o = o * \level.kr(0.6).lag(0.1);
			o = LeakDC.ar(o, 0.9995);
			cl = o.clip(-0.7, 0.7);
			dd = o - cl;
			o = cl + (dd * 0.3 / (0.3 + dd.abs));
			// (probe: a test hook, the chambers' pressures / 10 instead of the sound)
			Out.ar(out, [Select.ar(pr, [o[0], K2A.ar(pA * 0.1)]), Select.ar(pr, [o[1], K2A.ar(pB * 0.1)])]);
		})
	]
};

// ---- the plan -> messages (~vsSend: the server live, a score in the tests) ----------------------------------------
~vsSent = ();
~vsCtx = (core: 1000);
~vsLog = { |text| if(~vsQuiet != true, { ("sc_vessel " ++ text).postln }) };
~vsSetC = { |k, v| if(~vsSent[k] != v, { ~vsSent[k] = v; ~vsSend.([\n_set, ~vsCtx[\core], k, v]) }) };
~vsSetN = { |k, arr| var r = arr.collect { |v| v.asFloat }; if(~vsSent[k] != r, { ~vsSent[k] = r; ~vsSend.([\n_setn, ~vsCtx[\core], k, r.size] ++ r) }) };
~vsLast = ();
~vsCommit = { |now|
	var st = ~vsState, pl = ~vsPlan.(now), open;
	[\pumpA, \pumpB, \ventA, \ventB].do { |k| ~vsSetC.(k, pl[k].round(0.0005)) };
	[\connect, \leak, \vol, \relief, \tension, \air, \mach, \spread, \lg].do { |k| ~vsSetC.(k, pl[k].round(0.0001)) };
	~vsSetN.(\fr, pl[\fr].collect { |f| f.round(0.001) });
	~vsSetN.(\op, pl[\op]);
	// the log (zz_sc_log): each bout of turning, the valves, the chord set
	[[~vsG[0], "A (Speed)"], [~vsG[1], "B (Pitch)"]].do { |e| var t = ~gestBout.(e[0], now, e[1], ~gestCfg); if(t.notNil, { ~vsLog.(t) }) };
	open = pl[\op];
	if(~vsLast[\op] != open, { ~vsLast[\op] = open.copy;
		~vsLog.("open: " ++ (~vsN.collect { |k| if(open[k] > 0, ~vsNames[k], nil) }.reject(_.isNil).join(", ") ? "none")) });
	if(~vsLast[\set] != ~vsSet.(st[\size]), { ~vsLast[\set] = ~vsSet.(st[\size]);
		~vsLog.("chord set " ++ (~vsLast[\set] + 1) ++ " " ++ ~vsSetNames[~vsLast[\set]]) });
};

// the start (ids from ~vsCtx; the live start and the tests share it)
~vsStart = {
	~vsSent = ();
	~vsLast = ();
	~vsSend.([\s_new, \vs_core, ~vsCtx[\core], 0, 1]);
};

if(~nrtTest.isNil, {
	s.waitForBoot({
		var names = [\start, \size, \density, \overlap, \window, \blend, \speed, \pitch, \speedsteps, \pitchsteps,
			\speedcv, \record, \filestate, \source, \freeze, \reset, \resetgate, \recordgate, \filegate, \freezegate, \sourcegate,
			\start_alt, \size_alt, \density_alt, \overlap_alt, \window_alt, \blend_alt, \pitch_alt];
		var pending = false;
		~vsDefs.value.do(_.add);
		s.sync;
		~vsCtx = (core: s.nextNodeID);
		~vsSend = { |msg| s.sendMsg(*msg) };
		~vsReset.(Main.elapsedTime);
		~vsStart.value;
		s.sync;
		if(~vsCls.isNil, { ~vsLog.("no Vessel UGen: copy the sc_runtime.tgz from 2026-12-30 (with Vessel) to the stick") });
		// every message changes the state; the synth follows once the pass's bundle is in (1 ms), and 100 times a
		// second anyway (the gestures' decay)
		names.do { |name|
			OSCdef(("vs_" ++ name).asSymbol, { |msg|
				~vsHandle.(name, msg[1], Main.elapsedTime);
				if(pending.not, { pending = true;
					SystemClock.sched(0.001, { pending = false; ~vsCommit.(Main.elapsedTime); nil }) });
			}, ("/neb/" ++ name).asSymbol, recvPort: 3000);
		};
		SystemClock.sched(0.01, { ~vsCommit.(Main.elapsedTime); 0.01 });
		SystemClock.sched(3, {
			if(~vsState[\gotSpeedSteps].not, { ~vsLog.("no speedsteps: firmware uf2_17 or later gives Speed's raw steps (now a rough fallback)") });
			if(~vsState[\gotPitchSteps].not, { ~vsLog.("no pitchsteps: firmware uf2_18 gives Pitch's raw steps and a clean 1V/oct jack (now a rough fallback)") });
			nil });
		// the CPU in the log (zz_sc_log): after 20 s, then whenever it passes 70 % (at most once every 10 s)
		SystemClock.sched(20, { var lastHigh = ~vsCpuLogged ? -100;
			if(~vsCpuFirst != true or: { s.peakCPU > 70 and: { Main.elapsedTime - lastHigh > 10 } }, {
				~vsCpuFirst = true;
				~vsCpuLogged = Main.elapsedTime;
				("sc_vessel cpu " ++ s.avgCPU.round(0.1) ++ " % (peak " ++ s.peakCPU.round(0.1) ++ ")").postln });
			1 });
		"28_sc_vessel running".postln;
	});
});
