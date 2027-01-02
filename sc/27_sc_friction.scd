// nebconfigbegin
// pitchsteps,hold
// speedsteps,hold
// ignoregate,record,freeze,source
// gatelevels,record,file,freeze,source
// start_alt,0.5
// size_alt,0.22
// density_alt,0.25
// overlap_alt,0.6
// window_alt,0.376
// blend_alt,0.5
// pitch_alt,0.5
// nebconfigend
/*
27_sc_friction: Friction, an instrument for sounding and silencing virtual objects with the two encoders.
Clockwise bows a body (energy goes in), anticlockwise chokes it (energy comes out of the resonators themselves,
not a volume knob), no turning lets it ring. Two bodies, A on Speed and B on Pitch, that can pass energy between
them. After the owner's brief (2026-12-30, "FRICTION: an expressive bowed-resonator instrument"); one walk-through
round, all recommended (docs/FRICTION.md). MIT. Firmware uf2_18: Pitch's raw steps (its jack is then clean 1V/oct)
and the four jacks as held gates (the config chunk above); uf2_17 for Speed's raw steps. Older firmware: a rough
fallback from the encoders' positions.

  Speed (encoder) body A: clockwise bows, anticlockwise chokes, the faster the stronger; still = it rings on
  Pitch (encoder)  body B, the same; the Pitch jack = 1V/oct for both bodies (it never bows or chokes)
  Start           tuning: C1 .. C6 (both bodies; the material sets the octave)
  Size            body size: stretches the partials' spacing (not the pitch) and the ring time
  Density         resonances: 3 .. 16 modes a body
  Overlap         coupling: 0 = independent (fully anticlockwise), up = B rings when A is bowed and back
  Window          ring time 0.15 .. 15 s (x the material's)
  Blend           bow pressure: airy and breathy .. full tone (noon) .. crunchy, scratchy
  File            tap = next material (String, Bowl, Glass, Plate, Wood, Impossible); hold 1 s = previous
  Freeze          sustain: natural loss x 1/10 (the bodies ring until you choke them)
  Source          lit = the audio input excites both bodies (hold = the alt layer, as always)
  Record          lit = B's interval snaps (unison, near unison, thirds, fourth, fifth, octave, down too)
  Reset           strike both bodies (button or jack)
  jacks (uf2_18, while high): Record = bow A, File = bow B, Freeze = damp A, Source = damp B; a choke (encoder
    or jack) always beats a bow on the same body
  alt (hold Source; each acts once its knob moves): Start = B's interval (+-12 semitones; default 8 cents up),
    Size = bow position (bridge .. middle), Density = inharmonicity / detune, Overlap = stereo separation,
    Window = choke character (soft: the top dies first .. abrupt: everything at once; fully clockwise = no choke:
    turning back and the Speed jack's negative half do nothing, the damp jacks still damp), Blend = input level,
    Pitch = gesture sensitivity (x0.25 .. x4); alt Speed = the module's input gain, untouched

How it is built: the gesture estimator (a reusable block, below) turns each encoder's raw steps into a bow and a
choke amount; one synth (fr_core) holds both bodies: 16 Ringz modes each whose loss = natural + choke + bow
contact, a bow excitation (slip pulses at the body's lock mode + friction noise), coupling through a bounded
cross-feed. OSC /neb/<name> (port 3000) goes to ~frHandle (the control state), ~frCommit turns the state into
synth settings sent through ~frSend, so tools/sc_friction_tests.py renders exactly what the module plays. With
~nrtTest set only the functions and the SynthDef are defined.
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

// ---- the materials --------------------------------------------------------------------------------------------------
// Each: the mode ratios (16, or 8 pairs split into doublets that beat), relative ring times, radiation weights, the
// lock mode (where the bow's slip pulses sit), the bow contact loss at a full bow (1/s: how fast a bow builds the
// tone and holds it), the excitation (tone share, harmonics, noise share and colour, jitter), the octave above Start,
// the ring-time scale and the level. Synthesis families, not acoustic simulations.
~frN = 16;
~frSR = 48000;
~frPairs = { |base, t60, out| [base.collect { |r| [r, r] }.flat, t60.collect { |t| [t, t * 0.9] }.flat,
	out.collect { |o| [o, o * 0.8] }.flat] };
~frMats = [
	(name: "String", kind: \string, t60f: (1..16).collect { |k| 1 / (1 + (0.06 * (k - 1))) },
		out: (1..16).collect { |k| k ** -0.5 }, lock: 0, sb: 20, tone: 1.0, nh: 64, noise: 0.5, col: 6, jit: 1.0,
		oct: 0, tscale: 1.0, level: 1.0),
	(name: "Bowl", kind: \pairs, split: 0.004,
		base: [1, 2.76, 5.40, 8.93, 13.34, 18.64, 24.8, 31.9], bt60: [1, 0.75, 0.55, 0.42, 0.33, 0.27, 0.22, 0.18],
		bout: [1, 0.7, 0.5, 0.38, 0.3, 0.22, 0.17, 0.13], lock: 0, sb: 2.5, tone: 1.0, nh: 3, noise: 0.25, col: 3,
		jit: 0.4, oct: 1, tscale: 4.0, level: 2.1),
	(name: "Glass", kind: \pairs, split: 0.0015,
		base: [1, 2.32, 4.25, 6.63, 9.38, 12.5, 16.0, 19.9], bt60: [1, 0.6, 0.85, 0.45, 0.7, 0.35, 0.5, 0.3],
		bout: [1, 0.85, 0.7, 0.6, 0.5, 0.42, 0.36, 0.3], lock: 0, sb: 5, tone: 1.0, nh: 2, noise: 0.18, col: 4,
		jit: 0.25, oct: 2, tscale: 2.5, level: 1.7),
	(name: "Plate", kind: \fixed,
		ratios: [1, 1.58, 2.24, 2.87, 3.32, 4.03, 4.61, 5.19, 5.73, 6.41, 7.12, 7.68, 8.39, 9.05, 9.81, 10.6],
		t60f: (0..15).collect { |k| 1 / (1 + (0.04 * k)) }, out: (1..16).collect { |k| k ** -0.25 }, lock: 5, sb: 8,
		tone: 0.5, nh: 6, noise: 1.0, col: 8, jit: 1.3, oct: 0, tscale: 1.6, level: 3.9),
	(name: "Wood", kind: \fixed,
		ratios: [1, 2.57, 3.97, 5.33, 6.89, 8.20, 9.71, 11.3, 12.6, 14.1, 15.8, 17.2, 18.9, 20.3, 22.1, 23.6],
		t60f: [1, 0.45, 0.6, 0.3, 0.4, 0.22, 0.3, 0.18, 0.24, 0.15, 0.2, 0.12, 0.16, 0.1, 0.13, 0.09],
		out: (1..16).collect { |k| k ** -1.1 }, lock: 0, sb: 30, tone: 0.6, nh: 12, noise: 0.6, col: 2.5, jit: 1.1,
		oct: 1, tscale: 0.22, level: 3.6),
	(name: "Impossible", kind: \fixed,
		ratios: [1, 1.5, 1.618, 2.414, 2.618, 3.1416, 4.236, 4.5, 5.828, 6.854, 7.389, 9.87, 11.09, 13.6, 17.94, 22.4],
		t60f: (0..15).collect { |k| 0.4 + (0.08 * k) }, out: (1..16).collect { |k| k ** -0.35 }, lock: 2, sb: 10,
		tone: 0.9, nh: 24, noise: 0.35, col: 5, jit: 0.7, oct: 0, tscale: 1.4, level: 3.1)
];
// Rosin (the stick-slip engine, our Rosin UGen; docs/FRICTION.md "Rosin"): each material's contact. mus / mud:
// static / dynamic friction; v0: the slip speed between them; rough / rhz: the pressure's grain (rosin, scrape);
// slack / cf / cd: a compliant contact (0 = rigid; how far it winds before it slips, its ring: a leather stick on a
// bowl, a wet finger on glass, a creaking hinge on wood); fnk: the pressure scale; vmax: the bow speed at a full
// bow; fe: pressure follows bow speed ^fe (1 = in step; 0.5 = relatively heavier when slow: slow and heavy creaks);
// pr: Blend's range in decades of pressure (bowls and glass sing only while light: 1.3 .. 1.5, the top chatters);
// pw: how the bow's weight falls over the modes for bowls and glass (rubbed at the rim: all modes, the low ones
// most); lv: the level (balanced on a steady bow, as the Ringz levels). Tuned 2026-12-30 on the patch's own modes
// (the regimes in docs/FRICTION.md "Rosin").
~frRo = [
	(mus: 0.8, mud: 0.3, v0: 0.005, rough: 0.08, rhz: 3000, slack: 0, cf: 40, cd: 0.05, fnk: 0.5, fe: 1.25, pr: 2,
		vmax: 0.3, lv: 1.0),
	(mus: 0.7, mud: 0.35, v0: 0.02, rough: 0.04, rhz: 1500, slack: 0.0001, cf: 2000, cd: 0.3, fnk: 0.04, fe: 0.5,
		pr: 1.5, vmax: 0.3, pw: 6, lv: 3.63),
	(mus: 0.9, mud: 0.4, v0: 0.01, rough: 0.02, rhz: 1500, slack: 0.00005, cf: 4000, cd: 0.3, fnk: 0.03, fe: 0.5,
		pr: 1.3, vmax: 0.3, pw: 6, lv: 3.85),
	(mus: 0.8, mud: 0.25, v0: 0.02, rough: 0.5, rhz: 5000, slack: 0, cf: 40, cd: 0.05, fnk: 1.0, fe: 0.5, pr: 2,
		vmax: 0.3, lv: 1.32),
	(mus: 0.9, mud: 0.3, v0: 0.01, rough: 0.2, rhz: 2000, slack: 0.002, cf: 150, cd: 0.05, fnk: 1.0, fe: 0.5, pr: 2,
		vmax: 0.3, lv: 3.16),
	(mus: 1.0, mud: 0.2, v0: 0.02, rough: 0.1, rhz: 3000, slack: 0, cf: 40, cd: 0.05, fnk: 1.0, fe: 0.5, pr: 2,
		vmax: 0.3, lv: 0.84)
];
// the Rosin UGen is in the runtime (sc_runtime.tgz with Rosin.so + Rosin.sc): the stick-slip engine; else the
// Ringz version (slip pulses + friction noise), as before
// (the class through a symbol: a missing class named in the code would stop the whole file compiling)
~frRosinCls = \Rosin.asClass;
~frRosin = (~frRosinCls.notNil and: { ~frForceRingz != true });
~frVbMap = { |bowE, vmax| vmax * (bowE.max(0) ** 1.4) };                // the bow amount -> bow speed
// Blend -> pressure (velocity units; equal to fnk x 0.15 x 10^(pr x Blend) x vb at a third of the full bow speed)
~frFnMap = { |vb, press, vmax, fnk, fe, pr| fnk * 0.15 * (10 ** (pr * press)) * (vb.max(0) ** fe) * ((vmax * 0.33) ** (1 - fe)) };
// a fixed pseudo-random table in -1..1 (the same on every run and machine): per-mode detune patterns
~frRand = { |i| var x = ((i * 7919) + 104729) % 65521; ((((x * x) % 65521) / 65520) * 2) - 1 };
// the 16 raw ratios, ring-time factors and radiation weights of a material; inh 0..1 (alt Density); body 0 / 1
// (B's detune pattern differs from A's, so the two bodies never match exactly unless asked)
~frModeSet = { |mat, inh, body|
	var r, t, o, d;
	switch(mat[\kind],
		\string, {
			var b = 0.00002 + (0.002 * inh * inh);
			r = (1..16).collect { |k| k * sqrt((1 + (b * k * k)) / (1 + b)) };
			t = mat[\t60f]; o = mat[\out];
		},
		\pairs, {
			var p = ~frPairs.(mat[\base], mat[\bt60], mat[\bout]);
			r = p[0].collect { |x, i| var k = (i / 2).floor, sgn = if(i.even, -0.5, 0.5);
				d = mat[\split] * (1 + (0.3 * k)) * (0.5 + (3 * inh));
				x * (1 + (sgn * d)) * (1 + (inh * 0.01 * ~frRand.(i + (body * 31)) * (k > 0).binaryValue)) };
			t = p[1]; o = p[2];
		},
		{
			r = mat[\ratios].collect { |x, i| if(i == 0, x, { x * (1 + (inh * 0.03 * ~frRand.(i + 7 + (body * 31)))) }) };
			t = mat[\t60f]; o = mat[\out];
		}
	);
	[r, t, o]
};

// ---- the controls' curves ---------------------------------------------------------------------------------------------
~frMidi = { |start| 24 + (60 * start.clip(0, 1)) };                  // Start: C1 .. C6
~frStretch = { |size| 2 ** ((size.clip(0, 1) - 0.5) * 0.5) };        // Size: partial spacing ^0.84 .. ^1.19
~frSizeT = { |size| 2 ** (size.clip(0, 1) - 0.5) };                  // and ring time x0.71 .. x1.41
~frModes = { |density| 3 + (13 * density.clip(0, 1)) };              // Density: 3 .. 16 modes
~frT60 = { |window| 0.15 * (100 ** window.clip(0, 1)) };             // Window: 0.15 .. 15 s
~frKappa = { |overlap| 0.85 * (((overlap.clip(0, 1) - 0.03) / 0.97).clip(0, 1) ** 1.2) };  // Overlap: coupling
~frSens = { |v| 4 ** ((v.clip(0, 1) - 0.5) * 2) };                   // alt Pitch: gesture sensitivity x0.25 .. x4
~frOffB = { |v| (v.clip(0, 1) - 0.5) * 24 };                          // alt Start: B's interval +-12 semitones
~frSnaps = [-12, -7, -5, -4, -3, 0, 0.08, 3, 4, 5, 7, 12];           // Record lit: the intervals B snaps to
~frSnap = { |x| var best = ~frSnaps[0]; ~frSnaps.do { |s| if((s - x).abs < (best - x).abs, { best = s }) }; best };
~frBeta = { |v| 0.03 + (0.45 * v.clip(0, 1)) };                       // alt Size: bow position (from the bridge)
// alt Window: [gamma, tilt, max loss] over 0 .. 0.94 (0.94 .. 0.96 = the most abrupt); 0.96 and up = no choke (the
// owner: "fully clockwise should be no-choke"): the encoders' anticlockwise turns and the Speed jack's negative half
// are ignored (the damp jacks still damp: a gate is a deliberate damp)
~frCharMax = 0.94;
~frNoChokeAt = 0.96;
~frChar = { |v| var c = (v / ~frCharMax).clip(0, 1); [2.2 - (1.4 * c), (3.5 * (1 - c)) + 0.3, 30 + (50 * c)] };
~frNoChoke = { |v| (v ? 0) >= ~frNoChokeAt };
~frInGain = { |v| 0.02 * (50 ** v.clip(0, 1)) };                      // alt Blend: input 0.02 .. 1
~frMatNames = ~frMats.collect { |m| m[\name] };
~frAltDefaults = (start_alt: 0.5, size_alt: 0.22, density_alt: 0.25, overlap_alt: 0.6, window_alt: 0.376,
	blend_alt: 0.5, pitch_alt: 0.5);
~frAltKeys = [\start_alt, \size_alt, \density_alt, \overlap_alt, \window_alt, \blend_alt, \pitch_alt];

~frReset = { |now = 0|
	~frState = (start: 0.4, size: 0.5, density: 0.6, overlap: 0, window: 0.5, blend: 0.5, pitch: 0.6, mat: 0,
		frz: 0, src: 0, snap: 0, offB: 0.08, gate: [0, 0], damp: [0, 0], gateEng: [0, 0], tGate: nil,
		strikes: 0, lastReset: 0, fileState: 0, filePress: -100, fileHeldDone: false, matAt: -100,
		gotSpeedSteps: false, gotPitchSteps: false, gotLevels: false, lastSpeed: nil, lastPitch: nil, cv: 0,
		dirty: true, loaded: now);
	~frAltKeys.do { |k| ~frState[k] = ~frAltDefaults[k] };
	~frState[\offB] = 0.08;
	~frPicks = ();
	~frG = [~gestNew.value, ~gestNew.value];
};
~frReset.value;

// pickup (as 26_sc_interferometer): an alt value does nothing until its knob moves 0.02 from where its stream
// started; 150 ms quiet = a new stream (Source let go); a jump over 0.2 in a stream (the alt reset) = the default
~frPick = { |name, v, now|
	var p = ~frPicks[name], reset = false;
	if(p.notNil and: { now - p[\t] <= 0.15 } and: { (v - p[\last]).abs > 0.2 }, { reset = true });
	if(p.isNil or: { now - p[\t] > 0.15 } or: { reset }, { p = (base: v, live: false) });
	p[\t] = now;
	p[\last] = v;
	if(p[\live].not and: { (v - p[\base]).abs > 0.02 }, { p[\live] = true });
	~frPicks[name] = p;
	if(reset, { \reset }, { p[\live] })
};

// raw steps for body x (0 = A / Speed, 1 = B / Pitch): ignored for 1 s after a load (no stored action)
~frSteps = { |x, n, now|
	if((now - ~frState[\loaded]) > 1.0, { ~gestIn.(~frG[x], n, now, ~gestCfg) });
};

// one control value in: the state changes (the synth follows at the next ~frCommit)
~frHandle = { |name, v, now|
	var st = ~frState, primed = (now - st[\loaded]) > 1.0, dlt, n;
	switch(name,
		\start, { if(v != st[\start], { st[\start] = v; st[\dirty] = true }) },
		\size, { if(v != st[\size], { st[\size] = v; st[\dirty] = true }) },
		\density, { if(v != st[\density], { st[\density] = v; st[\dirty] = true }) },
		\overlap, { if(v != st[\overlap], { st[\overlap] = v; st[\dirty] = true }) },
		\window, { if(v != st[\window], { st[\window] = v; st[\dirty] = true }) },
		\blend, { st[\blend] = v },
		\speedsteps, { st[\gotSpeedSteps] = true; ~frSteps.(0, v, now) },
		\speedcv, { st[\cv] = v },
		\pitchsteps, { if(st[\gotPitchSteps].not, { st[\gotPitchSteps] = true; st[\pitch] = 0.6; st[\dirty] = true });
			~frSteps.(1, v, now) },
		// firmware before uf2_17: Speed's position bows / chokes A, roughly (its acceleration undone, as Clockwork)
		\speed, {
			if(st[\gotSpeedSteps].not and: { st[\lastSpeed].notNil }, {
				dlt = v - st[\lastSpeed];
				if((dlt.abs > 0.0001) and: { dlt.abs < 0.2 }, { ~frSteps.(0, dlt.sign * ((dlt.abs / 0.001) ** (1 / 3)) * 2, now) });
			});
			st[\lastSpeed] = v;
		},
		// Pitch: the 1V/oct jack alone with uf2_18 (pitchsteps,hold); older firmware: the encoder's position is in it
		// too, so it bows / chokes B roughly and nothing is transposed
		\pitch, {
			if(st[\gotPitchSteps], { if(v != st[\pitch], { st[\pitch] = v; st[\dirty] = true }) }, {
				if(st[\lastPitch].notNil, {
					dlt = v - st[\lastPitch];
					if((dlt.abs > 0.0001) and: { dlt.abs < 0.15 }, { ~frSteps.(1, dlt.sign * ((dlt.abs / 0.001) ** (1 / 3)) * 2, now) });
				});
				st[\lastPitch] = v;
			});
		},
		\record, { var b = if(v > 0.5, 1, 0); if(b != st[\snap], { st[\snap] = b; st[\dirty] = true }) },
		\freeze, { var b = if(v > 0.5, 1, 0); if(b != st[\frz], { st[\frz] = b; st[\dirty] = true }) },
		\source, { st[\src] = if(v > 0.5, 1, 0) },
		\recordgate, { st[\gate][0] = if(v > 0.5, 1, 0); st[\gotLevels] = true },
		\filegate, { st[\gate][1] = if(v > 0.5, 1, 0); st[\gotLevels] = true },
		\freezegate, { st[\damp][0] = if(v > 0.5, 1, 0); st[\gotLevels] = true },
		// sourcegate is also the stock trigger channel (a 10 ms pulse): a level only once the other levels are seen
		\sourcegate, { if(st[\gotLevels], { st[\damp][1] = if(v > 0.5, 1, 0) }) },
		// Reset (button or jack): a strike per rising edge
		\reset, { if(v > 0.5 and: { st[\lastReset] <= 0.5 } and: { primed }, { st[\strikes] = st[\strikes] + 1 });
			st[\lastReset] = v },
		// File: tap = next material; held 1 s = previous (at the second, once)
		\filestate, { var b = if(v > 0.5, 1, 0);
			if(primed, {
				if(b == 1 and: { st[\fileState] == 0 }, { st[\filePress] = now; st[\fileHeldDone] = false });
				if(b == 0 and: { st[\fileState] == 1 } and: { st[\fileHeldDone].not }, { ~frSetMat.(st[\mat] + 1, now) });
			});
			st[\fileState] = b;
		},
		{
			var pk;
			if(~frAltKeys.includes(name), {
				pk = ~frPick.(name, v, now);
				if(pk == \reset, { st[name] = ~frAltDefaults[name]; if(name == \start_alt, { st[\offB] = 0.08 }); st[\dirty] = true });
				if(pk == true, { st[name] = v; if(name == \start_alt, { st[\offB] = ~frOffB.(v) }); st[\dirty] = true });
			});
		}
	);
	nil
};
~frSetMat = { |i, now| ~frState[\mat] = i.wrap(0, ~frMats.size - 1); ~frState[\matAt] = now; ~frState[\dirty] = true };

// one body's modes for the state: frequencies, natural loss, choke tilt, bow / strike weights, coupling weights,
// the coupling bound, the lock mode, pans
~frBody = { |st, x|
	var mat = ~frMats[st[\mat]], ms = ~frModeSet.(mat, st[\density_alt], x), s = ~frStretch.(st[\size]);
	var off = if(x == 1, { if(st[\snap] == 1, { ~frSnap.(st[\offB]) }, { st[\offB] }) }, 0);
	var midi = ~frMidi.(st[\start]) + (12 * mat[\oct]) + ((st[\pitch] - 0.6) * 60) + off;
	var f0 = midi.midicps, nm = ~frModes.(st[\density]), beta = ~frBeta.(st[\size_alt]);
	var tw = ~frT60.(st[\window]) * mat[\tscale] * ~frSizeT.(st[\size]);
	var f, a, o, t60, sn, fmax, rel, w, cn, m, lock, fl, nh, sep, px, sp, ph, cnu, ro = ~frRo[st[\mat]];
	f = ms[0].collect { |r| (f0 * (r ** s)).clip(20, 20000) };
	a = f.collect { |fk, k| (nm - k).clip(0, 1) * ((16000 - fk) / 2000).clip(0, 1) };
	o = ms[2].collect { |ok, k| ok * a[k] };
	t60 = ms[1].collect { |tk| ((tw * tk).clip(0.03, 30) * if(st[\frz] == 1, 10, 1)).min(120) };
	sn = t60.collect { |t| 6.9078 / t };
	fmax = 20; f.do { |fk, k| if(a[k] > 0, { fmax = max(fmax, fk) }) };
	rel = f.collect { |fk| (fk / fmax).clip(0.001, 1) };
	w = f.collect { |fk, k| var r = if(mat[\kind] == \string, { k + 1 }, { ms[0][k] ** s });
		if(mat[\kind] == \string, { 0.08 + (0.92 * sin(pi * r * beta).abs) }, { 0.15 + (0.85 * sin(pi * r * beta).abs) }) };
	lock = mat[\lock].min(nm.floor.asInteger - 1).max(0);
	w[lock] = max(w[lock], 0.6);
	w = w / w.maxItem;
	// Rosin: the bow's weight on each mode (its shape at the bow point; for rubbed bowls and glass the low modes
	// most, alt Size still moving it) with Density's fade, apart from the radiation (o): the bow feels the body's
	// motion at the bow point, the ear hears the radiation
	ph = if(mat[\kind] == \pairs, {
		f.collect { |fk, k| var pr = (k / 2).floor; (1 / (1 + (ro[\pw] * pr))) * (0.6 + (0.4 * w[k])) } }, { w.copy });
	ph = ph / ph.maxItem;
	ph = ph.collect { |pk, k| pk * a[k] };
	w = w.collect { |wk, k| wk * o[k] };
	cnu = sn.collect { |sk| 2 * (1 - (sk.neg / ~frSR).exp) };
	cn = cnu.collect { |c, k| c * o[k] };
	// the bound on the body's gain from its coupling input to its output (Lorentzian per mode, normalised to 1 at
	// its centre: a choke or a bow only widens and lowers a peak, so the natural loss is the worst case)
	m = 0;
	(f ++ (f.size - 1).collect { |k| (f[k] + f[k + 1]) / 2 }).do { |fe|
		var hsum = 0;
		f.do { |fk, k| hsum = hsum + (o[k] * sn[k] / sqrt((sn[k] * sn[k]) + (2pi * (fe - fk)).squared)) };
		m = max(m, hsum);
	};
	fl = f[lock];
	nh = min(mat[\nh], (0.45 * ~frSR / fl).floor).max(1);
	sep = st[\overlap_alt].clip(0, 1);
	px = 0.9 * sep * if(x == 0, -1, 1);
	sp = 0.3 * (1 - (0.5 * sep));
	(f: f, sn: sn, rel: rel, w: w, cn: cn, m: m.max(1e-6), fl: fl, nh: nh, pan0: (px - sp).clip(-1, 1),
		pan1: (px + sp).clip(-1, 1), f0: f0, nm: nm, off: off, sb: mat[\sb], tone: mat[\tone], noise: mat[\noise],
		col: mat[\col], jit: mat[\jit], ph: ph, o: o, cnu: cnu, ro: ro)
};

// the state at time `now` -> the synth's settings (the bodies; the gestures are sent on their own)
~frPlan = { |now|
	var st = ~frState, a = ~frBody.(st, 0), b = ~frBody.(st, 1), ch = ~frChar.(st[\window_alt]);
	var kappa = ~frKappa.(st[\overlap]);
	(a: a, b: b, g: kappa / (1.1 * sqrt(a[\m] * b[\m])), kappa: kappa, gamma: ch[0], tilt: ch[1], smax: ch[2],
		glide: if((now - st[\matAt]) < 0.4, 0.25, 0.012),
		level: if(~frRosin, { ~frRo[st[\mat]][\lv] }, { ~frMats[st[\mat]][\level] }))
};

// the Speed jack as a turn (firmware uf2_20: speedsteps,hold sends it alone as speedcv, about -1 .. +1 for
// -5 .. +5 V): positive = clockwise, negative = anticlockwise, the same strength as turning at x5 the voltage in
// detents/s over the gesture's scale; a deadband round 0 V. Both bodies / chambers at once (the owner's pick)
~cvTurn = { |cv, sens = 1|
	var c = cv ? 0, dz = 0.02;
	[if(c > dz, { ~gestBowCurve.((c - dz) * 5 * sens) }, 0), if(c < dz.neg, { ~gestChokeCurve.((c.neg - dz) * 5 * sens) }, 0)]
};
// the gestures at time `now`: [bow, choke] per body, from the encoders, the Speed jack (both bodies) and the gate
// jacks (a held bow gate places a bow at 0.5 that settles in over 0.1 s; a damp gate = a choke of 0.8; a choke beats a
// bow in the synth); the strongest of each wins
~frGestures = { |now|
	var st = ~frState, sens = ~frSens.(st[\pitch_alt]), dt = if(st[\tGate].isNil, 0, { (now - st[\tGate]).clip(0, 0.1) });
	var cv = ~cvTurn.(st[\cv], sens), live = if(~frNoChoke.(st[\window_alt]), 0, 1);
	st[\tGate] = now;
	[0, 1].collect { |x|
		var e = ~gestOut.(~frG[x], now, ~gestCfg, sens);
		if(st[\gate][x] == 1, { st[\gateEng][x] = st[\gateEng][x] + ((1 - st[\gateEng][x]) * (1 - (dt.neg / 0.1).exp)) },
			{ st[\gateEng][x] = 0 });
		[max(max(e[0], 0.5 * st[\gateEng][x]), cv[0]), max(live * max(e[1], cv[1]), 0.8 * st[\damp][x]), e[2]]
	}
};

// ---- the SynthDef --------------------------------------------------------------------------------------------------
~frDefs = {
	var nm = ~frN;
	[
		SynthDef(\fr_core, { |out = 0|
			var sr = SampleRate.ir, press = \press.kr(0.5).lag(0.05), gamma = \gamma.kr(1.5).lag(0.1);
			var tilt = \tilt.kr(2).lag(0.1), smax = \smax.kr(50).lag(0.1), g = \g.kr(0).lag(0.05), glide = \glide.kr(0.012);
			var over = ((press - 0.75) * 4).clip(0, 1), inL, inR, live, strk, fb, bodies, o, cl, dd;
			#inL, inR = SoundIn.ar([0, 1]);
			live = (inL + inR) * 0.7071 * Lag.kr(\src.kr(0), 0.05) * \lg.kr(0.3).lag(0.05);
			// a strike: a 1 ms contact (peak `strike`): the struck modes ring at about its height
			strk = EnvGen.ar(Env.perc(0.0001, 0.0009, 1, -4), \t_strike.tr(0)) * \strikeAmp.kr(0.4);
			fb = LocalIn.ar(2);
			bodies = [0, 1].collect { |x|
				var sfx = ["A", "B"][x];
				var ctl = { |name, def| (name ++ sfx).asSymbol.kr(def) };
				var f = Lag.kr(ctl.("f", 220 ! nm), glide), sn = Lag.kr(ctl.("sn", 1 ! nm), 0.05);
				var rel = Lag.kr(ctl.("rel", 1 ! nm), 0.05), w = Lag.kr(ctl.("w", 0 ! nm), 0.05);
				var cn = Lag.kr(ctl.("cn", 0 ! nm), 0.05);
				var bow = LagUD.kr(ctl.("bow", 0), 0.02, 0.05), chk = LagUD.kr(ctl.("choke", 0), 0.008, 0.08);
				var bowE = bow * (1 - (chk * 4)).clip(0, 1);
				// the loss of each mode: natural + choke (a soft choke takes the top first: rel^(tilt x (1 - choke)))
				// + the bow's contact (a bow on the body damps it too: the tone builds fast and holds steady)
				var sc = ((rel.pow(tilt * (1 - chk)) * 0.75) + 0.25) * (smax * chk.pow(gamma));
				var st = sn + sc + (Lag.kr(ctl.("sb", 10), 0.1) * bowE);
				var dec = 6.9078 / st;
				var bn = (1 - (st.neg / sr).exp) * 2 * w;   // bow input: unity at a mode's centre, whatever its loss
				// the bow: slip pulses at the lock mode (harmonics to Blend's brightness, irregular when slow or
				// pressed too hard, a subharmonic past 3/4 pressure) + friction noise (breathy when light)
				var fl = Lag.kr(ctl.("fl", 220), glide), nh = ctl.("nh", 20);
				var jit = (((1 - bowE).squared * 0.6) + (over * 0.4)) * Lag.kr(ctl.("jit", 1), 0.1);
				var fm = 1 + (LFNoise1.ar(fl * 0.37 + 30) * jit * 0.012);
				var per = LPF.ar(Blip.ar(fl * fm, nh) * nh, (fl * (2 + (30 * press))).clip(50, 18000));
				var tAmt = bowE.pow(1.4) * Lag.kr(ctl.("tone", 1), 0.1) * (0.35 + (1.3 * press)).min(1) * (1 - (over * 0.3));
				var nAmt = bowE.pow(0.7) * Lag.kr(ctl.("noise", 0.5), 0.1) * (0.15 + (0.6 * (1 - press).squared) + (0.8 * over * (1 - bowE)));
				var nz = BPF.ar(WhiteNoise.ar, (fl * Lag.kr(ctl.("col", 5), 0.1) * (0.6 + (0.8 * press))).clip(60, 15000), 1.0);
				var exc, coup, lv, sw, modes, g0, g1, ro, vmax, vb, fnv;
				// the other body's output a block ago, through the bounded coupling gain
				coup = fb[1 - x] * g;
				// the input (Source): rings the modes like a strike; a governor eases it off as the body fills
				lv = live * (0.25 / Amplitude.kr(fb[x], 0.01, 0.3).max(0.25));
				sw = strk + lv;
				if(~frRosin, {
					// Rosin: the bow is a contact with real stick-slip friction on the same modes (no contact loss
					// added: a sticking bow holds the bow point by itself); bow speed from the bow amount, pressure
					// from Blend (relatively heavier when slow: slow and heavy creaks)
					vmax = Lag.kr(ctl.("vmax", 0.3), 0.1);
					// (smoothed: a turn arrives as uneven steps a pass, and a real bow's speed doesn't jitter at
					// 100 Hz, it would go raucous; quick down, so a choke or a lift acts at once, and a landing bow
					// doesn't bite)
					vb = LagUD.kr(~frVbMap.(bowE, vmax), 0.06, 0.015);
					fnv = LagUD.kr(~frFnMap.(vb, press, vmax, Lag.kr(ctl.("fnk", 1), 0.1), Lag.kr(ctl.("fe", 0.5), 0.1),
						Lag.kr(ctl.("pr", 2), 0.1)), 0.06, 0.01);
					// a choke lifts the bow at once (unsmoothed): a bow still pressing while the choke clamps the
					// body drags and scratches
					fnv = fnv * Lag.kr((1 - (chk * 4)).clip(0, 1), 0.005);
					ro = ~frRosinCls.ar(sw, coup, vb, fnv, Lag.kr(ctl.("mus", 0.8), 0.1), Lag.kr(ctl.("mud", 0.3), 0.1),
						Lag.kr(ctl.("v0", 0.02), 0.1), Lag.kr(ctl.("rough", 0), 0.1), ctl.("rhz", 2000),
						Lag.kr(ctl.("slack", 0), 0.1), ctl.("cf", 40), ctl.("cd", 0.05), nm,
						f, sn + sc, Lag.kr(ctl.("ph", 0 ! nm), 0.05), Lag.kr(ctl.("o", 0 ! nm), 0.05),
						Lag.kr(ctl.("cnu", 0 ! nm), 0.05));
					g0 = ro[0];
					g1 = ro[1];
				}, {
				per = per * (1 - (jit * 0.35 * (LFNoise0.ar(fl * 0.5) + 1)));
				per = per * (1 + (over * LFPulse.ar(fl * 0.5, 0, 0.5, 1.2, -0.6)));
				exc = (per * tAmt) + (nz * nAmt * \nzk.kr(6));
				modes = nm.collect { |k| Ringz.ar((exc * bn[k]) + (coup * cn[k]) + (sw * w[k]), f[k], dec[k]) };
				g0 = Mix(modes[0, 2 ..]);
				g1 = Mix(modes[1, 3 ..]);
				});
				[g0 + g1, Pan2.ar(g0, Lag.kr(ctl.("pan0", 0), 0.1)) + Pan2.ar(g1, Lag.kr(ctl.("pan1", 0), 0.1))]
			};
			LocalOut.ar([bodies[0][0], bodies[1][0]]);
			// out: both bodies, the level, DC block, a soft clip (linear to 0.7, towards 1 without pinning: a safety,
			// not the choke)
			// (mixA / mixB: each body's share of the output, 1 = both: the tests listen to one body alone)
			o = ((bodies[0][1] * \mixA.kr(1)) + (bodies[1][1] * \mixB.kr(1))) * \level.kr(0.3).lag(0.1);
			o = LeakDC.ar(o, 0.9995);
			cl = o.clip(-0.7, 0.7);
			dd = o - cl;
			o = cl + (dd * 0.3 / (0.3 + dd.abs));
			Out.ar(out, o);
		})
	]
};

// ---- the plan -> messages (~frSend: the server live, a score in the tests) ----------------------------------------
~frSent = ();
~frCtx = (core: 1000);
~frLevel = 0.3;
~frStrike = 0.03;      // a strike's height (0.4 until the owner's first hardware try: 16 dB over a steady bow)
~frLog = { |text| if(~frQuiet != true, { ("sc_friction " ++ text).postln }) };
~frSet = { |k, v| if(~frSent[k] != v, { ~frSent[k] = v; ~frSend.([\n_set, ~frCtx[\core], k, v]) }) };
~frSetN = { |k, arr| var r = arr.collect { |v| v.asFloat }; if(~frSent[k] != r, { ~frSent[k] = r; ~frSend.([\n_setn, ~frCtx[\core], k, r.size] ++ r) }) };
~frLast = ();
~frCommit = { |now|
	var st = ~frState, ge = ~frGestures.(now), pl;
	// File held for a second: the previous material (once a press)
	if((st[\fileState] == 1) and: { st[\fileHeldDone].not } and: { (now - st[\filePress]) >= 1.0 }, {
		st[\fileHeldDone] = true; ~frSetMat.(st[\mat] - 1, now) });
	// the gestures, every call (100 times a second live, and at once on each encoder message)
	[0, 1].do { |x| var sfx = ["A", "B"][x];
		~frSet.(("bow" ++ sfx).asSymbol, ge[x][0].round(0.001));
		~frSet.(("choke" ++ sfx).asSymbol, ge[x][1].round(0.001));
	};
	~frSet.(\press, st[\blend].round(0.001));
	~frSet.(\src, st[\src]);
	~frSet.(\lg, ~frInGain.(st[\blend_alt]).round(0.0001));
	// the bodies, when something they depend on changed (and once more as a material's glide ends)
	if(st[\dirty] or: { (~frLast[\glide] == 0.25) and: { (now - st[\matAt]) >= 0.4 } }, {
		st[\dirty] = false;
		pl = ~frPlan.(now);
		~frSet.(\glide, pl[\glide]);           // first: the new frequencies glide from the start
		[[\a, "A"], [\b, "B"]].do { |e| var bd = pl[e[0]], sfx = e[1];
			[\f, \sn, \rel, \w, \cn].do { |k| ~frSetN.((k ++ sfx).asSymbol, bd[k].collect { |v| v.round(1e-7) }) };
			[\fl, \nh, \pan0, \pan1, \sb, \tone, \noise, \col, \jit].do { |k| ~frSet.((k ++ sfx).asSymbol, bd[k].round(1e-5)) };
			if(~frRosin, {
				[\ph, \o, \cnu].do { |k| ~frSetN.((k ++ sfx).asSymbol, bd[k].collect { |v| v.round(1e-7) }) };
				[\mus, \mud, \v0, \rough, \rhz, \slack, \cf, \cd, \fnk, \fe, \pr, \vmax].do { |k|
					~frSet.((k ++ sfx).asSymbol, bd[\ro][k].round(1e-6)) };
			});
		};
		~frSet.(\g, pl[\g].round(1e-6));
		~frSet.(\gamma, pl[\gamma].round(0.001));
		~frSet.(\tilt, pl[\tilt].round(0.001));
		~frSet.(\smax, pl[\smax].round(0.01));
		~frSet.(\level, (~frLevel * pl[\level]).round(0.0001));
		// a strike as loud as a steady bow on every material (the level balances the bowing: divided out here)
		~frSet.(\strikeAmp, (~frStrike / pl[\level]).round(0.0001));
		~frLast[\glide] = pl[\glide];
		~frLast[\plan] = pl;
	});
	// strikes: one per press, sent as they come (the counter only grows)
	if(st[\strikes] != (~frLast[\strikes] ? 0), { ~frLast[\strikes] = st[\strikes]; ~frSend.([\n_set, ~frCtx[\core], \t_strike, 1]) });
	// the log (zz_sc_log): each bout of turning, and every change a player would want to know about
	[[~frG[0], "A (Speed)"], [~frG[1], "B (Pitch)"]].do { |e| var t = ~gestBout.(e[0], now, e[1], ~gestCfg); if(t.notNil, { ~frLog.(t) }) };
	[[\mat, { "material " ++ (st[\mat] + 1) ++ " " ++ ~frMatNames[st[\mat]] }],
		[\frz, { "sustain " ++ ["off", "on"][st[\frz]] }],
		[\src, { "input " ++ ["off", "on"][st[\src]] }],
		[\snap, { "B's interval " ++ ["free", "snapped"][st[\snap]] }],
		[\gate, { if(st[\gate].sum + st[\damp].sum > 0, { "jacks: bow " ++ st[\gate] ++ " damp " ++ st[\damp] }, nil) }]
	].do { |e|
		var v = switch(e[0], \mat, { st[\mat] }, \frz, { st[\frz] }, \src, { st[\src] }, \snap, { st[\snap] },
			\gate, { st[\gate] ++ st[\damp] });
		if(~frLast[e[0]] != v, { var t = e[1].value; ~frLast[e[0]] = v.copy; if(t.notNil, { ~frLog.(t) }) });
	};
};

// the start (ids from ~frCtx; the live start and the tests share it)
~frStart = {
	~frSent = ();
	~frLast = (strikes: ~frState[\strikes]);
	~frSend.([\s_new, \fr_core, ~frCtx[\core], 0, 1]);
};

if(~nrtTest.isNil, {
	s.waitForBoot({
		var names = [\start, \size, \density, \overlap, \window, \blend, \speed, \pitch, \speedsteps, \pitchsteps,
			\speedcv, \record, \filestate, \source, \freeze, \reset, \recordgate, \filegate, \freezegate, \sourcegate,
			\start_alt, \size_alt, \density_alt, \overlap_alt, \window_alt, \blend_alt, \pitch_alt];
		var pending = false;
		~frDefs.value.do(_.add);
		~frSR = s.sampleRate ? 48000;
		s.sync;
		~frCtx = (core: s.nextNodeID);
		~frSend = { |msg| s.sendMsg(*msg) };
		~frReset.(Main.elapsedTime);
		~frStart.value;
		s.sync;
		// every message changes the state; the synth follows once the pass's bundle is in (1 ms), and 100 times a
		// second anyway (the gestures' decay, a held File)
		names.do { |name|
			OSCdef(("fr_" ++ name).asSymbol, { |msg|
				~frHandle.(name, msg[1], Main.elapsedTime);
				if(pending.not, { pending = true;
					SystemClock.sched(0.001, { pending = false; ~frCommit.(Main.elapsedTime); nil }) });
			}, ("/neb/" ++ name).asSymbol, recvPort: 3000);
		};
		SystemClock.sched(0.01, { ~frCommit.(Main.elapsedTime); 0.01 });
		SystemClock.sched(3, {
			if(~frState[\gotSpeedSteps].not, { ~frLog.("no speedsteps: firmware uf2_17 or later gives Speed's raw steps (now a rough fallback)") });
			if(~frState[\gotPitchSteps].not, { ~frLog.("no pitchsteps: firmware uf2_18 gives Pitch's raw steps and a clean 1V/oct jack (now a rough fallback, no tuning from Pitch)") });
			nil });
		// the CPU in the log (zz_sc_log): after 20 s, then whenever it passes 70 % (at most once every 10 s)
		SystemClock.sched(20, { var lastHigh = ~frCpuLogged ? -100;
			if(~frCpuFirst != true or: { s.peakCPU > 70 and: { Main.elapsedTime - lastHigh > 10 } }, {
				~frCpuFirst = true;
				~frCpuLogged = Main.elapsedTime;
				("sc_friction cpu " ++ s.avgCPU.round(0.1) ++ " % (peak " ++ s.peakCPU.round(0.1) ++ "), material "
					++ ~frMatNames[~frState[\mat]]).postln });
			1 });
		"27_sc_friction running".postln;
	});
});
