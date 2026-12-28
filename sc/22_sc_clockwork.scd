// nebconfigbegin
// ignoregate,record
// pitchsteps,hold
// gatelevels,record,file
// nebconfigend
/*
22_sc_clockwork: two clockwork mechanisms you wind by hand. After the owner's brief CLOCKWORK (2026-12-27; two
walk-through rounds: a new SuperCollider instrument on Mainspring's tines, firmware uf2_18 for the Pitch winding,
the display stays patch-agnostic, everything in one build, Record + File jacks wind, File held = note set, Source =
external audio; docs/CLOCKWORK.md). MIT.

You supply energy, not instructions. Speed winds mechanism A (left), Pitch winds mechanism B (right); each turns a
pinned cylinder against friction, a governor or an escapement, and its pins strike, blow or rub whatever the machine
is made of. Left alone, both run down and stop. The config chunk above (uf2_18, scconfig.py) asks the firmware for
the Pitch encoder's raw steps with its position held at the click (so the pitch value is the V/oct jack alone), the
Record and File jacks' levels, and Record's button without its jack. (File's taps and holds come from
filestate, which follows the button only in any firmware, so the File jack winds B without changing the machine.)

  Speed encoder   wind A (clockwise; anticlockwise lets it down; past full the clutch slips)
  Pitch encoder   wind B (the same); Pitch's jack = 1V/oct for every pitched machine
  Start / Size    escapement rate A / B (the governor's speed; ungoverned machines: how freely it spins)
  Density         pins on the cylinders (B has three quarters of A's)
  Overlap         coupling between A and B (off at 0)
  Window          the resonating material (each machine its own range)
  Blend           friction (and how loud the winding is: the ratchet silent at 0, loud at full)
  File            tap = the next machine (music box, clock tower, broken clock, mechanical birds, tin automaton,
                  flywheel, clocks, clatter); held 1 s = the next note set
  Record          new pin patterns (any change of the latch; its jack winds A instead)
  File jack       a gate winds B (Record jack: A)
  Freeze          lit = the escapements stopped: the springs keep their energy, the resonances ring out
  Reset           the cylinders back to their starting positions (the springs keep their energy)
  Source          lit = the audio input rings the machine's resonators (hold Source = the alt layer, as always)
  alt (hold Source), each 0 = default: Pitch = common tuning (key, 0-12 semitones up), Start / Size = gear ratio A /
    B (1:1 -> 1:6: longer runs, weaker torque), Density = pin distribution (even -> repeating -> clustered ->
    irregular), Overlap = coupling character (elastic -> gear with backlash -> friction clutch -> counter-rotating),
    Window = resonator damping, Blend = spring capacity (40 -> 400 turns); alt Speed = input gain (the module's own)
*/
~neb = ();
~neb.name = \sc_clockwork;
// the controls the output synth holds (tools/sc_osc_tests.py reads them back)
~neb.controls = [\blend];

~ctl = IdentityDictionary[\pitch -> 0.6, \start -> 0.5, \size -> 0.5, \density -> 0.4, \overlap -> 0, \window -> 0.4,
	\blend -> 0.3, \pitch_alt -> 0, \start_alt -> 0, \size_alt -> 0, \density_alt -> 0, \overlap_alt -> 0,
	\window_alt -> 0, \blend_alt -> 0];
~ckWindSteps = 300;        // raw encoder steps from empty to fully wound
~ckClickSteps = 2;         // raw steps per ratchet click
~ckGateDose = 24;          // a gate on the Record / File jack = this many steps of winding
~ckLatency = 0.05;         // events are sent this far ahead, with exact timestamps
~ckTickDt = 0.01;          // the mechanism's tick (100 Hz; events inside it keep their exact times) ...
~ckSub = 2;                // ... in this many physics steps
~ckMaxAwake = 14;          // tines ringing at once (CPU); past it the longest-silent fade out early
~ckMaxPins = 32;           // candidate pins per cylinder
~ckStartWind = 0.4;        // both springs at load (it plays a little, then waits for you)

// ---- small helpers (sclang only: tools/sc_clockwork_tests.py logic) ------------------------------------------------
~ckHash = { |i, k = 0| var x = sin((i * 12.9898) + (k * 78.233)) * 43758.5453; ((x - x.floor) * 2) - 1 };
~ckVdc = { |k| var v = 0, d = 0.5, x = k.asInteger;                     // van der Corput: nested, even for any count
	while({ x > 0 }, { if(x.odd, { v = v + d }); x = x >> 1; d = d * 0.5 }); v };
~ckRate = { |k| k.clip(0, 1).linexp(0, 1, 0.04, 1.6) };                // escapement rate: cylinder turns a second
~ckGear = { |a| 1 + (5 * a.clip(0, 1).squared) };                      // spring : cylinder gear ratio, 1 .. 6
~ckCap = { |a| 40 * (10 ** a.clip(0, 1)) };                            // cylinder turns per full wind at 1:1
~ckFric = { |b| 0.25 + (3 * b.clip(0, 1).squared) };                   // friction scale
~ckK = { |ov| if(ov < 0.02, { 0 }, { ((ov - 0.02) / 0.98).clip(0, 1) }) };   // coupling strength
~ckPinCount = { |d| (1 + (31 * (d.clip(0, 1) ** 1.3))).round.asInteger };
~ckKey = { |a| (a.clip(0, 1) * 12).round };                            // common tuning: semitones up
~ckTranspose = { |p| (p - 0.6) * 60 };                                 // 1V/oct
~ckDamp = { |a| 1 - (0.93 * (a.clip(0, 1) ** 0.7)) };                  // resonator damping: ring-time scale
~ckSigma = { |phi, s| if(phi <= 0, { 0 }, { phi ** s }) };             // the spring's torque at wind phi
// the spring's stored energy (torque x turns at the cylinder): N x phi^(s+1) / (s+1)
~ckSpringE = { |phi, s, n| n * (phi.max(0) ** (s + 1)) / (s + 1) };
// a scale degree -> semitones above C (the note set in cents, floor division for negative degrees)
~ckDegNote = { |deg, cents| var n = cents.size, o = (deg / n).floor.asInteger, i = deg - (o * n);
	(12 * o) + (cents[i] / 100) };
// a note folded into [lo, hi] by octaves
~ckFold = { |x, lo, hi| var y = x; while({ y > hi }, { y = y - 12 }); while({ y < lo }, { y = y + 12 }); y };

// ---- note sets (cents) and machines ---------------------------------------------------------------------------------
~ckSets = [
	["pentatonic", [0, 200, 400, 700, 900]],
	["major", [0, 200, 400, 500, 700, 900, 1100]],
	["minor", [0, 200, 300, 500, 700, 800, 1000]],
	["dorian", [0, 200, 300, 500, 700, 900, 1000]],
	["lydian", [0, 200, 400, 600, 700, 900, 1100]],
	["whole tone", [0, 200, 400, 600, 800, 1000]],
	["harmonic series", [8, 9, 10, 11, 12, 13, 14, 15].collect { |n| 1200 * log2(n / 8) }],
	["hirajoshi", [0, 200, 300, 700, 800]]
];
// gov: governor (1 firm, small = soft, 0 none: an air brake on Start / Size instead); I: inertia; cc: friction;
// sigma: the spring's torque curve (phi^sigma; < 1 = flatter, like a fusee); rate: escapement-rate multiplier;
// mat: Window's material range; inh: inharmonicity; ring: a C5 fundamental's T60 (s); regA / regB: the registers;
// beats: escapement beats per turn (0 = a fan governor or none); load: what a strike takes from the cylinder;
// caseAmt: the wooden case; imperf: the tines' tuning errors; drag: the fan's (or escapement's) drag at the
// escapement rate, as a share of a full spring's torque (it grows with speed squared: a weakening spring slows
// gently over its last turns instead of stopping dead); level: the voices' level (balanced by ear and rms);
// cap: its spring's size (a tin toy's is small); beatsB: B's beats a turn when it differs from A's
~ckMachines = [
	(name: "music box", sound: \tine, gov: 1, I: 0.02, cc: 0.1, sigma: 0.8, rate: 1, mat: [0, 1], inh: 0, ring: 2.5,
		regA: [74, 93], regB: [55, 74], beats: 0, load: 1, caseAmt: 1, imperf: 0.12, fan: 1, drag: 0.1, level: 1, cap: 1),
	(name: "clock tower", sound: \tine, gov: 1, I: 0.3, cc: 0.08, sigma: 0.7, rate: 0.5, mat: [0.55, 1], inh: 0, ring: 7,
		regA: [67, 86], regB: [43, 62], beats: 8, load: 3, caseAmt: 0.35, imperf: 0.3, fan: 0, drag: 0.08, level: 0.45, cap: 1),
	(name: "broken clock", sound: \tine, gov: 1, I: 0.04, cc: 0.1, sigma: 0.8, rate: 1, mat: [0.15, 0.75], inh: 0.25,
		ring: 1.6, regA: [69, 88], regB: [52, 71], beats: 12, load: 1.5, caseAmt: 0.9, imperf: 0.8, fan: 0, drag: 0.1, level: 1.3, cap: 1),
	(name: "mechanical birds", sound: \bird, gov: 1, I: 0.03, cc: 0.1, sigma: 0.8, rate: 1, mat: [0, 1], inh: 0,
		ring: 0, regA: [86, 100], regB: [81, 96], beats: 0, load: 0.5, caseAmt: 0.3, imperf: 0, fan: 1, drag: 0.15, level: 3, cap: 1),
	(name: "tin automaton", sound: \tine, gov: 0, I: 0.04, cc: 0.08, sigma: 1, rate: 1, mat: [0.6, 1], inh: 0.75,
		ring: 0.9, regA: [62, 86], regB: [50, 74], beats: 0, load: 2.5, caseAmt: 0.6, imperf: 0.5, fan: 0, drag: 0, level: 0.8, cap: 0.4),
	(name: "flywheel", sound: \wheel, gov: 0.08, I: 0.8, cc: 0.015, sigma: 1, rate: 4, mat: [0, 1], inh: 0, ring: 3,
		regA: [60, 84], regB: [48, 72], beats: 0, load: 0, caseAmt: 0.5, imperf: 0, fan: 0, drag: 0.02, level: 0.22, cap: 1),
	// the owner's 2026-12-28 request, "one to sound just like clock mechanisms": no notes, only the works. A = a
	// pendulum clock (4 beats a turn: about one a second at noon), B = a watch (20 a turn); the pins are the clock's
	// other noises (~ckClockEv); Window = the size, a pocket watch to a grandfather clock
	(name: "clocks", sound: \clock, gov: 1, I: 0.08, cc: 0.08, sigma: 0.7, rate: 1, mat: [0, 1], inh: 0, ring: 0,
		regA: [60, 84], regB: [60, 84], beats: 4, beatsB: 20, load: 0.2, caseAmt: 0, imperf: 0, fan: 0, drag: 0.06, level: 2,
		cap: 1),
	// the owner's 2026-12-28 follow-up, "JUST clockwork sounds, no chimes, lots of clatter and crank": nothing tuned,
	// nothing that rings (no Ringz: every hit is a noise burst through a broad band drawn fresh each time). A crank and
	// connecting rod (crank turns a cylinder turn: a knock at each dead centre), the gear train's clatter and its
	// backlash, pawls snapping over ratchets, the escapement ticking; the pins trip levers, cams, pawls and chains
	// (~ckClatterEv). A heavy iron engine, B a lighter brass one; Window = light brass -> heavy iron
	(name: "clatter", sound: \clatter, gov: 0.4, I: 0.12, cc: 0.1, sigma: 0.8, rate: 1, mat: [0, 1], inh: 0, ring: 0,
		regA: [60, 84], regB: [60, 84], beats: 6, beatsB: 10, crank: 3, crankB: 5, load: 0.6, caseAmt: 0, imperf: 0, fan: 0,
		drag: 0.08, level: 2.2, cap: 1)
];
~ckClockWheels = [1, 0.25, 1 / 6];   // the clock tower's wheels (the slowest strikes only when aligned with the middle)
~ckFlyStep = 10;                     // the flywheel turns 10x its drive shaft
~ckTeeth = 12;                       // the broken clock's escape wheel

// the clocks machine: a pin's noise as [[seconds later, n_set pairs], ...] for its ck_clock voice. Kinds: 0 a gear
// click, 1 a lever dropping, 2 the click spring's double click, 3 (pin 0, once a turn) the striking train: the warning
// click, then the train runs (its wheels and the fly's fan) and the hammer drops
~ckClockEv = { |kind, amp|
	if(kind == 3, { [[0, [\t_ev, amp * 0.8, \evk, 3]], [0.22, [\t_run, amp.clip(0.2, 1), \rdur, 0.45 + (0.6 * amp.clip(0, 1))]]] },
		{ [[0, [\t_ev, amp, \evk, kind]]] })
};

// the clatter machine: a pin's noise for its ck_clatter voice (kinds 0 a lever tripping, 1 a cam follower's thump,
// 2 a pawl's double snap, 3 a chain rattling), in ~ckClockEv's shape
~ckClatterEv = { |kind, amp| [[0, [\t_ev, amp, \evk, kind]]] };

// ---- materials (Mainspring's six anchors): [mode ratios, amplitudes, upper-mode decay exponent, ring scale, hardness]
~ckMats = [
	[[1, 3.99, 9.2, 15.6, 22.8, 31.0], [1, 0.4, 0.15, 0.06, 0.03, 0.015], 1.1, 0.35, 2500],           // soft wood
	[[1, 6.267, 17.55, 34.39, 56.84, 84.9], [1, 0.35, 0.12, 0.05, 0.02, 0.01], 0.7, 1.0, 5000],       // kalimba
	[[1, 4.95, 13.6, 26.7, 44.0, 65.8], [1, 0.5, 0.3, 0.15, 0.08, 0.05], 0.45, 1.2, 9000],            // music box
	[[1, 2.756, 5.404, 8.933, 13.34, 18.64], [1, 0.6, 0.4, 0.25, 0.15, 0.1], 0.3, 1.6, 14000],        // glass
	[[1, 0.5, 1.2, 1.5, 2.0, 2.66], [1, 0.55, 0.5, 0.3, 0.45, 0.25], 0.2, 2.0, 7000],                 // bell
	[[1, 1.59, 2.14, 2.3, 2.65, 2.92], [1, 0.8, 0.7, 0.6, 0.5, 0.45], 0.15, 2.5, 4000]                // heavy metal
];
~ckNyquist = 21600;
// w (0..1 across the six) + inharmonicity -> [ratios, amps (normalised), alpha, ring scale, hardness, longest ring]
~ckMaterial = { |w, inh = 0|
	var last = ~ckMats.size - 1, x = w.clip(0, 1) * last, i = x.floor.asInteger.min(last - 1), f = x - i;
	var a = ~ckMats[i], b = ~ckMats[i + 1], ratios, amps, alpha, dscale, hard, norm, longest;
	ratios = a[0].collect { |r, k| exp((log(r) * (1 - f)) + (log(b[0][k]) * f)) };
	amps = a[1].collect { |v, k| (v * (1 - f)) + (b[1][k] * f) };
	alpha = (a[2] * (1 - f)) + (b[2] * f);
	dscale = exp((log(a[3]) * (1 - f)) + (log(b[3]) * f));
	hard = exp((log(a[4]) * (1 - f)) + (log(b[4]) * f));
	ratios = ratios.collect { |r, k|
		if(k == 0, { r }, { (r ** (1 + (0.22 * inh.clip(0, 1)))) * (1 + (inh.clip(0, 1) * 0.07 * ~ckHash.(k, 11))) }) };
	norm = 1 / (amps.squared.sum.sqrt);
	longest = ratios.collect { |r| (1 / r) ** alpha }.maxItem.max(1);
	[ratios, amps * norm, alpha, dscale, hard, longest]
};
// the machine's material at Window w (its own range of the six)
~ckMachMat = { |mach, w| var r = mach[\mat]; ~ckMaterial.(r[0] + ((r[1] - r[0]) * w.clip(0, 1)), mach[\inh]) };
// each mode's ring (T60) for a C5 tine
~ckDks = { |mat, mach, damp| mat[0].collect { |r| (mach[\ring] * mat[3] * damp * ((1 / r) ** mat[2])).clip(0.005, 60) } };
// a strike's six mode values (a softer strike is darker)
~ckWeights = { |note, amp, mat, transpose = 0|
	var f1 = (note + transpose).midicps, bright = mat[4] * (0.15 + (0.85 * amp.clip(0, 1).squared));
	mat[0].collect { |r, k| var f = f1 * r; if(f < ~ckNyquist, { (amp * mat[1][k]) / (1 + ((f / bright) ** 2)) }, { 0 }) }
};
~ckSymIntervals = IdentityDictionary[12 -> 1.0, 24 -> 0.55, 19 -> 0.6, 7 -> 0.5, 5 -> 0.3, 0 -> 0.8];

// ---- pin patterns ----------------------------------------------------------------------------------------------------
// Both cylinders' 32 candidate pins for a seed and note set, nested (the first n are the active ones at any Density,
// so turning Density adds pins without moving the others). Each pin has four positions (even, repeating, clustered,
// irregular: alt Density morphs between them), a note, a strength and a kind. A's notes walk the scale; B's pin k
// sits a consonant interval (octave, fifth, third, twelfth, in scale steps) below A's note for the same motif step,
// so when the cylinders turn together they agree. Deterministic until Record (a new seed).
~ckPattern = { |seed, setIdx, mach|
	var cents = ~ckSets[setIdx][1], n = cents.size, mx = ~ckMaxPins, deg = 0, degs = Array.newClear(mx), ivs;
	var reps = [2, 3, 4][((~ckHash.(seed, 31) + 1) * 1.5).floor.clip(0, 2).asInteger];
	var nc = 2 + ((~ckHash.(seed, 32) + 1) * 1.5).floor.clip(0, 2).asInteger;
	ivs = [n, (n * 4 / 7).round.asInteger.max(1), (n * 2 / 7).round.asInteger.max(1), n + (n * 4 / 7).round.asInteger];
	mx.do { |j|
		var u = ~ckHash.(seed, 100 + j), v = ~ckHash.(seed, 140 + j), st;
		st = (u * 3.4).round.asInteger;
		if(v > 0.8, { st = if(u >= 0, { n }, { n.neg }) });
		deg = deg + st;
		if(deg > (2 * n), { deg = deg - n });
		if(deg < 0, { deg = deg + n });
		degs[j] = deg;
	};
	[0, 1].collect { |side|
		var reg = if(side == 0, { mach[\regA] }, { mach[\regB] }), lo = reg[0], hi = reg[1], base = (lo / 12).floor * 12;
		var centres = (0 .. (nc - 1)).collect { |i| (i / nc) + (0.1 * ~ckHash.(seed, 40 + i + (side * 10))) };
		var posE, posR, posC, posI, note, vel, kind, s50 = side * 50;
		posE = Array.fill(mx, { |k| ~ckVdc.(k) });
		posR = Array.fill(mx, { |k| (~ckVdc.(k.div(reps)) + (k % reps)) / reps });
		posC = Array.fill(mx, { |k| var x = centres[k % nc] + (k.div(nc) * 0.016); x - x.floor });
		posI = Array.fill(mx, { |k| var x = (~ckHash.(seed, 200 + k + s50) + 1) * 0.5; x - x.floor });
		note = Array.fill(mx, { |k| var j = k.div(reps), d = degs[j];
			if(side == 1, { d = d - ivs[((~ckHash.(seed, 260 + j) + 1) * 2).floor.clip(0, 3).asInteger] });
			~ckFold.(base + ~ckDegNote.(d, cents), lo, hi) });
		vel = Array.fill(mx, { |k| if(k == 0, { 1.0 }, { 0.55 + (0.45 * ~ckHash.(seed, 300 + k + s50).abs) }) });
		kind = Array.fill(mx, { |k| ((~ckHash.(seed, 400 + k + s50) + 1) * 2).floor.clip(0, 3).asInteger });
		(posE: posE, posR: posR, posC: posC, posI: posI, note: note, vel: vel, kind: kind, degs: degs, cents: cents,
			base: base, lo: lo, hi: hi, ivs: ivs, reps: reps, nc: nc)
	}
};
// pin k's position at distribution a (0 even, 1/3 repeating, 2/3 clustered, 1 irregular; the short way round)
~ckPinPos = { |pat, k, a|
	var x = a.clip(0, 1) * 3, i = x.floor.asInteger.min(2), f = x - i, an = [pat[\posE], pat[\posR], pat[\posC], pat[\posI]];
	var p1 = an[i][k], d = an[i + 1][k] - p1, p;
	d = d - d.round;
	p = p1 + (d * f);
	p - p.floor
};
// one side's wheels (an Array of Events: ratio, pos sorted, note, vel, kind, key (pin k), gated) for the machine
~ckActive = { |pat, side, mach, dens, distr|
	var n = ~ckPinCount.(dens), groups, wheel;
	if(side == 1, { n = (n * 0.75).round.asInteger.max(1) });
	wheel = { |keys, ratio, gated, noteFn|
		var ps = keys.collect { |k| [~ckPinPos.(pat, k, distr), k] }.sort { |x, y| x[0] <= y[0] };
		(ratio: ratio, pos: ps.collect(_[0]), key: ps.collect(_[1]), gated: gated,
			note: ps.collect { |pk| noteFn.(pk[1]) }, vel: ps.collect { |pk| pat[\vel][pk[1]] },
			kind: ps.collect { |pk| pat[\kind][pk[1]] })
	};
	case
	{ mach[\name] == "clock tower" } {
		var m = (n.div(3)).max(1).min(~ckMaxPins - 1 - n.min(~ckMaxPins - 2)), n1 = n.min(~ckMaxPins - 2);
		[wheel.((0 .. (n1 - 1)), ~ckClockWheels[0], false, { |k| pat[\note][k] }),
			wheel.((n1 .. (n1 + m - 1)), ~ckClockWheels[1], false, { |k| ~ckFold.(pat[\note][k] - 12, pat[\lo] - 12, pat[\hi] - 12) }),
			wheel.([~ckMaxPins - 1], ~ckClockWheels[2], true, { |k| pat[\lo] - 12 + (pat[\cents][0] / 100) })]
	}
	{ mach[\name] == "tin automaton" } {
		// four objects a side: root, fifth, octave, tenth of the register's bottom; each pin strikes one (its kind)
		var objs = [0, pat[\ivs][1], pat[\ivs][0], pat[\ivs][0] + pat[\ivs][2]].collect { |d|
			~ckFold.(pat[\base] + ~ckDegNote.(d, pat[\cents]), pat[\lo], pat[\hi]) };
		[wheel.((0 .. (n - 1)), 1, false, { |k| objs[pat[\kind][k]] })]
	}
	{ true } { [wheel.((0 .. (n - 1)), 1, false, { |k| pat[\note][k] })] }
};
// the broken clock's escape-wheel teeth: wear 0..1 each, three or four badly worn (> 0.6), per seed
~ckWear = { |seed| Array.fill(~ckTeeth, { |t| var h = (~ckHash.(seed, 600 + t) + 1) * 0.5; if(h > 0.7, { 0.6 + (0.4 * ((h - 0.7) / 0.3)) }, { h * 0.5 }) }) };

// ---- the mechanisms --------------------------------------------------------------------------------------------------
// Two shafts (cylinder turns th, speed om in turns a second), each driven by its spring (wind phi 0..1; the cylinder
// unwinds it by 1/N a turn and winds it back turning backwards), held by friction (Coulomb with stiction + viscous),
// a governor (a one-sided brake above the escapement rate, implicit) or an air brake, and the coupling's torque.
// Strikes take a little speed (load). Everything in ~c* variables; ~ckFire / ~ckMech are the live part's hooks.
~ckNewMech = { |side| (side: side, phi: ~ckStartWind, th: 0.0, om: 0.0, clickAcc: 0, slipAt: -1, rel: 0,
	state: \running, finalArmed: true, press: 0, valveUntil: 0, tload: 0, wset: 0.25, fric: 0, said: -1, stateAt: 0) };
~ckInit = {
	~cA = ~ckNewMech.(0); ~cB = ~ckNewMech.(1); ~cM = [~cA, ~cB];
	~cLink = (psi: 0, psiB: 0, psiC: 0, slip: 0, slipAt: -1, engaged: false);
	~cClock = 0; ~cFrozen = false; ~cMach = 0; ~cSet = 0; ~cSeed = 1; ~cStepsA = 0; ~cStepsB = 0;
	~cWear = ~ckWear.(~cSeed);
	~ckBuild.();
};
~ckBuild = { var mach = ~ckMachines[~cMach];
	~cPat = ~ckPattern.(~cSeed, ~cSet, mach);
	~cWheels = [0, 1].collect { |s| ~ckActive.(~cPat[s], s, mach, ~ctl[\density], ~ctl[\density_alt]) };
	~cWear = ~ckWear.(~cSeed);
	~ckOnBuild.();
};
// a side's parameters this tick
~ckParams = { |mach, knob, galt|
	var w = ~ckRate.(knob) * mach[\rate], fr = ~ckFric.(~ctl[\blend]), g = ~ckGear.(galt), cv;
	cv = if(mach[\gov] > 0, { 0.02 * (0.6 + (0.4 * fr)) }, { (0.6 + (0.4 * fr)) / (1.6 * w) });
	(wset: w, G: if(mach[\gov] > 0, { (mach[\gov] * 40) / w.max(0.01) }, { 0 }), cv: cv, cc: mach[\cc] * fr,
		cf: mach[\drag] / w.max(0.01).squared,
		I: mach[\I], g: g, N: ~ckCap.(~ctl[\blend_alt]) * g * mach[\cap], sig: mach[\sigma])
};
// the broken clock's worn teeth catch: extra friction near them
~ckExtraCC = { |m, mach, p|
	var x, d, e = 0;
	if(mach[\name] == "broken clock", {
		x = m[\th] * ~ckTeeth;
		~cWear.do { |wr, t| if(wr > 0.6, { d = (x - t) / ~ckTeeth; d = d - d.round; e = e + (exp((d / 0.012).squared.neg) * (wr - 0.6) * 18) }) };
		e * p[\cc]
	}, { 0 })
};
// one physics step of one shaft: tc = the coupling's torque on it
~ckIntegrate = { |m, p, tc, dt, extra, frz|
	var om = m[\om], drive, cc = p[\cc] + extra, cs, om2, k = dt / p[\I], dth, phi;
	drive = (~ckSigma.(m[\phi], p[\sig]) / p[\g]) + tc + m[\tload];
	cs = cc * 1.4;
	if(frz, {
		// the escapement locked: the shaft brakes to a stop (and holds against the coupling)
		om2 = om * exp(dt.neg / 0.04);
		if(om2.abs < 1e-3, { om2 = 0 });
	}, {
		if(om.abs < 1e-6, {
			om2 = if(drive.abs <= cs, { 0 }, { k * (drive - (cc * drive.sign)) });   // stiction
		}, {
			om2 = (om + (k * (drive - (cc * om.sign)))) / (1 + (k * (p[\cv] + (p[\cf] * om.abs))));
			if((om2 * om) < 0, { om2 = 0 });                                        // friction never reverses it
		});
		if(p[\G] > 0, {
			if(om2 > p[\wset], { om2 = p[\wset] + ((om2 - p[\wset]) / (1 + (k * p[\G]))) });
			if(om2 < p[\wset].neg, { om2 = p[\wset].neg + ((om2 + p[\wset]) / (1 + (k * p[\G]))) });
		});
	});
	m[\om] = om2;
	dth = om2 * dt;
	m[\th] = m[\th] + dth;
	m[\fric] = (m[\fric] * 0.999) + (0.001 * (cc * om2.abs));      // friction power (the scrape)
	phi = m[\phi] - (dth / p[\N]);
	if(phi > 1, { phi = 1; if((~cClock - m[\slipAt]) > 0.12, { m[\slipAt] = ~cClock; ~ckMech.(m[\side], \slip, 1, 0) }) });
	m[\phi] = phi.max(0);
};
// the coupling: [torque on A, torque on B]. Four laws crossfaded by alt Overlap c: an elastic link that slips past
// its limit (synchronises), a gear with backlash (engages, knocks, skips teeth), a friction clutch (drags), a
// counter-rotating gear (each pushes the other backwards: the stronger spring winds the weaker). Equal and opposite
// torques with damping and slipping: the coupling only moves or loses energy, it never makes any.
~ckCouple = { |a, b, pa, pb, lk, k, c, dt|
	var inv, kk, d, ts, rel, relc, x, i, f, w0 = 0, w1 = 0, w2 = 0, w3 = 0, tEl = 0, tBl = 0, tCl = 0, tCr = 0, gap, e, same;
	if(k <= 0, {
		lk[\psi] = lk[\psi] * 0.9; lk[\psiB] = lk[\psiB] * 0.9; lk[\psiC] = lk[\psiC] * 0.9;
		[0, 0]
	}, {
		inv = (1 / pa[\I]) + (1 / pb[\I]);
		kk = k * (0.2 / (dt.squared * inv)).min(300);
		d = 2 * 0.35 * (kk / inv).sqrt;
		ts = 0.1 + (1.2 * k);                         // the most torque the link passes before it slips
		rel = a[\om] - b[\om];
		relc = a[\om] + b[\om];
		x = c.clip(0, 1) * 3; i = x.floor.asInteger.min(2); f = x - i;
		case { i == 0 } { w0 = 1 - f; w1 = f } { i == 1 } { w1 = 1 - f; w2 = f } { true } { w2 = 1 - f; w3 = f };
		if(w0 > 0, {
			lk[\psi] = lk[\psi] + (rel * dt);
			if((kk * lk[\psi]).abs > ts, { lk[\psi] = (ts / kk) * lk[\psi].sign; lk[\slip] = 1 });
			tEl = (kk * lk[\psi]) + (d * rel);
		}, { lk[\psi] = lk[\psi] * 0.9 });
		if(w1 > 0, {
			gap = 0.03 * (1.2 - k);
			lk[\psiB] = lk[\psiB] + (rel * dt);
			e = (lk[\psiB].abs - gap).max(0) * lk[\psiB].sign;
			if(e != 0, {
				if(lk[\engaged].not and: { rel.abs > 0.01 }, { ~ckMech.(2, \knock, (rel.abs * 4).clip(0.05, 1) * w1, 0) });
				lk[\engaged] = true;
				tBl = (kk * 4 * e) + (d * rel);
				if((kk * 4 * e).abs > ts, {                                       // a tooth skips
					lk[\psiB] = gap.neg * lk[\psiB].sign; lk[\engaged] = false; lk[\slip] = 1;
					~ckMech.(2, \knock, 0.6 * w1, 0);
				});
			}, { lk[\engaged] = false });
		}, { lk[\psiB] = lk[\psiB] * 0.9 });
		if(w2 > 0, { tCl = ts * tanh(rel / 0.03); if(rel.abs > 0.02, { lk[\slip] = rel.abs.min(1) }) });
		if(w3 > 0, {
			lk[\psiC] = lk[\psiC] + (relc * dt);
			if((kk * lk[\psiC]).abs > ts, { lk[\psiC] = (ts / kk) * lk[\psiC].sign; lk[\slip] = 1 });
			tCr = (kk * lk[\psiC]) + (d * relc);
		}, { lk[\psiC] = lk[\psiC] * 0.9 });
		same = (w0 * tEl) + (w1 * tBl) + (w2 * tCl);
		[same.neg - (w3 * tCr), same - (w3 * tCr)]
	})
};
// the link's stored energy (for the tests' energy account)
~ckLinkE = { |lk, pa, pb, k, c, dt|
	var inv, kk, x, i, f, w = [0, 0, 0, 0], gap, e;
	if(k <= 0, { 0 }, {
		inv = (1 / pa[\I]) + (1 / pb[\I]); kk = k * (0.2 / (dt.squared * inv)).min(300);
		x = c.clip(0, 1) * 3; i = x.floor.asInteger.min(2); f = x - i; w[i] = 1 - f; w[i + 1] = f;
		gap = 0.03 * (1.2 - k); e = (lk[\psiB].abs - gap).max(0);
		(w[0] * 0.5 * kk * lk[\psi].squared) + (w[1] * 0.5 * kk * 4 * e.squared) + (w[3] * 0.5 * kk * lk[\psiC].squared)
	})
};
// winding a side by raw steps (clockwise winds, ratchet clicks; past full the clutch slips; anticlockwise lets down)
~ckWind = { |m, steps, spread = 0|
	var per = 1 / ~ckWindSteps, nclick = 0;
	if(steps > 0, {
		if(m[\phi] >= 0.999, {
			m[\phi] = 1;
			if((~cClock - m[\slipAt]) > 0.12, { m[\slipAt] = ~cClock; ~ckMech.(m[\side], \slip, 1, 0) });
		}, {
			m[\phi] = (m[\phi] + (steps * per)).min(1);
			m[\clickAcc] = m[\clickAcc] + steps;
			while({ m[\clickAcc] >= ~ckClickSteps }, {
				m[\clickAcc] = m[\clickAcc] - ~ckClickSteps;
				~ckMech.(m[\side], \ratchet, m[\phi], nclick * spread);
				nclick = nclick + 1;
			});
		});
	}, {
		m[\phi] = (m[\phi] + (steps * per)).max(0);
		m[\rel] = (m[\rel] + (steps.abs * 0.06)).min(1);
	});
};
// the pins crossed between w0 and w1 (forward or back; any distance), in order: fn.(index, fraction of the move)
~ckCross = { |w0, w1, pos, fn|
	var span = w1 - w0, r, rEnd, t, n = pos.size, j;
	if(span.abs > 4, { span = 0 });                          // a jump (or a fault), not a turn: nothing struck
	case
	{ span > 0 } {
		r = w0.floor; rEnd = w1.floor;
		while({ r <= rEnd }, {
			n.do { |jj| t = r + pos[jj]; if((t > w0) and: { t <= w1 }, { fn.(jj, (t - w0) / span) }) };
			r = r + 1;
		});
	}
	{ span < 0 } {
		r = w0.floor; rEnd = w1.floor;
		while({ r >= rEnd }, {
			j = n - 1;
			while({ j >= 0 }, { t = r + pos[j]; if((t <= w0) and: { t > w1 }, { fn.(j, (w0 - t) / span.abs) }); j = j - 1 });
			r = r - 1;
		});
	};
};
// a pin reached its striking point: how hard (speed, the spring's strength, the pin), what else happens (double
// strikes on the broken clock's worn teeth, the tin automaton's loose objects rattling, the birds' syllables), the
// load it takes from the cylinder. t = seconds into this tick
~ckPinHit = { |m, wh, j, t, mach, p|
	var side = m[\side], amp, sp, en, nt = wh[\note][j], key = wh[\key][j], kind = wh[\kind][j], x, near, nxt, gap, sdur;
	sp = (m[\om].abs / p[\wset].max(0.01)).clip(0, 1).sqrt;
	en = (~ckSigma.(m[\phi], p[\sig]) / 0.25).clip(0, 1);
	amp = wh[\vel][j] * (0.45 + (0.55 * sp)) * (0.4 + (0.6 * en));
	// the clock tower's slowest wheel strikes only when the middle wheel is at one of its pins too
	if(wh[\gated], {
		x = m[\th] * ~ckClockWheels[1];
		near = ~cWheels[side][1][\pos].any { |q| var d2 = (x - q) - (x - q).round; d2.abs < 0.05 };
		if(near.not, { amp = 0 }, { amp = 1.0 });
	});
	if(mach[\sound] == \clock, { kind = if(key == 0, { 3 }, { kind % 3 }) });
	if(amp > 0, {
		case
		{ mach[\sound] == \bird } {
			// a syllable lasting most of the way to the next pin, blown by the bellows' pressure
			nxt = if(j + 1 < wh[\pos].size, { wh[\pos][j + 1] }, { wh[\pos][0] + 1 });
			gap = (nxt - wh[\pos][j]).max(0.002);
			if(gap > 0.999, { gap = 1 });
			sdur = (0.7 * gap / m[\om].abs.max(0.01)).clip(0.03, 0.6);
			m[\valveUntil] = ~cClock + t + sdur;
			~ckFire.(side, nt, amp * m[\press].clip(0, 1.2).sqrt, t, kind, sdur);
		}
		{ true } {
			if(wh[\gated] or: { wh[\ratio] < 1 }, { amp = amp * 1.25 });
			~ckFire.(side, nt, amp, t, kind, 0);
			// the broken clock: a pin near a worn tooth bounces (a second, weaker strike)
			if(mach[\name] == "broken clock", {
				x = ((wh[\pos][j] * ~ckTeeth).round.asInteger) % ~ckTeeth;
				if((~cWear[x] > 0.45) and: { ~ckHash.(~cSeed, 500 + key + (side * 50)) > 0 }, {
					~ckFire.(side, nt, amp * 0.45, t + 0.025 + (0.03 * ~ckHash.(key, 9).abs), kind, 0) });
			});
			// the tin automaton: objects 1 and 3 are loose: struck hard, they rattle (a bouncing sequence)
			if((mach[\name] == "tin automaton") and: { kind.odd } and: { amp > 0.35 }, {
				var tt = t, a2 = amp, dtb = 0.035 + (0.02 * ~ckHash.(key, 13).abs);
				(2 + (amp * 3).floor.asInteger).do { tt = tt + dtb; dtb = dtb * 0.68; a2 = a2 * 0.55; ~ckFire.(side, nt, a2, tt, kind, 0) };
			});
		};
		// the strike's load
		x = (0.0008 * mach[\load] * amp) / p[\I];
		if(m[\om] > 0, { m[\om] = (m[\om] - x).max(0) }, { if(m[\om] < 0, { m[\om] = (m[\om] + x).min(0) }) });
	});
};
// one tick (dt s) of both mechanisms
~ckTick = { |dt|
	var mach = ~ckMachines[~cMach], a = ~cA, b = ~cB, pa, pb, k = ~ckK.(~ctl[\overlap]), c = ~ctl[\overlap_alt];
	var sub = dt / ~ckSub, ths = [a[\th], b[\th]], tc, ps, wantFly = mach[\sound] == \wheel;
	~cClock = ~cClock + dt;
	if(~cStepsA != 0, { ~ckWind.(a, ~cStepsA) }); ~cStepsA = 0;
	if(~cStepsB != 0, { ~ckWind.(b, ~cStepsB) }); ~cStepsB = 0;
	pa = ~ckParams.(mach, ~ctl[\start], ~ctl[\start_alt]);
	pb = ~ckParams.(mach, ~ctl[\size], ~ctl[\size_alt]);
	ps = [pa, pb];
	// the birds' bellows: pumped by the shaft (two strokes a turn), leaking, emptied through an open whistle valve;
	// the pressure pushes back on the shaft
	~cM.do { |m|
		var pump, flow, cam;
		m[\rel] = m[\rel] * exp(dt.neg / 0.08);
		m[\wset] = ps[m[\side]][\wset];
		if(mach[\sound] == \bird, {
			cam = 0.5 + (0.5 * sin(2pi * 2 * m[\th]));
			pump = 6 * m[\om].abs * cam;
			flow = if(~cClock < m[\valveUntil], { 3 * m[\press] }, { 0 });
			m[\press] = (m[\press] + ((pump - (0.8 * m[\press]) - flow) * dt)).clip(0, 1.5);
			m[\tload] = if(m[\om] > 0, { -0.25 * m[\press] * cam }, { 0 });
		}, { m[\press] = 0; m[\tload] = 0 });
	};
	~ckSub.do {
		tc = ~ckCouple.(a, b, pa, pb, ~cLink, k, c, sub);
		~ckIntegrate.(a, pa, tc[0], sub, ~ckExtraCC.(a, mach, pa), ~cFrozen);
		~ckIntegrate.(b, pb, tc[1], sub, ~ckExtraCC.(b, mach, pb), ~cFrozen);
	};
	~cLink[\slip] = ~cLink[\slip] * exp(dt.neg / 0.05);
	~cM.do { |m|
		var s = m[\side], p = ps[s], th0 = ths[s], st, beats = if(s == 1, { mach[\beatsB] ? mach[\beats] }, { mach[\beats] }), b0, b1;
		var cr = (if(s == 1, { mach[\crankB] ? mach[\crank] }, { mach[\crank] })) ? 0, c0, c1;
		// pins (the flywheel has holes, not pins: its sound follows the speed)
		if(wantFly.not, {
			~cWheels[s].do { |wh| ~ckCross.(th0 * wh[\ratio], m[\th] * wh[\ratio], wh[\pos], { |j, fr| ~ckPinHit.(m, wh, j, fr * dt, mach, p) }) };
		});
		// the escapement's beats: tick, tock; louder with more drive; a worn tooth ticks twice
		if(beats > 0, {
			b0 = (th0 * beats).floor; b1 = (m[\th] * beats).floor;
			if(b0 != b1, {
				var bb = b1.max(b0), amp = (0.3 + (0.7 * ~ckSigma.(m[\phi], p[\sig]).sqrt)) * (0.5 + (0.5 * (m[\om].abs / p[\wset].max(0.01)).clip(0, 1)));
				~ckMech.(s, \tick, amp, 0, bb.asInteger.odd.binaryValue);
				if((mach[\name] == "broken clock") and: { ~cWear[bb.asInteger % ~ckTeeth] > 0.6 }, {
					~ckMech.(s, \tick, amp * 0.6, 0.018, 1) });
			});
		});
		// the clatter machine's crank: a knock at top and bottom dead centre (tdc 1 = top: the heavier one)
		if(cr > 0, {
			c0 = (th0 * cr * 2).floor; c1 = (m[\th] * cr * 2).floor;
			if(c0 != c1, {
				var cc = c1.max(c0), amp = (0.3 + (0.7 * ~ckSigma.(m[\phi], p[\sig]).sqrt)) * (0.5 + (0.5 * (m[\om].abs / p[\wset].max(0.01)).clip(0, 1)));
				~ckMech.(s, \crank, amp, 0, cc.asInteger.even.binaryValue);
			});
		});
		// state: running; exhausted (still, and the spring can no longer beat plain friction: run down, the last
		// click); stalled (still with strength left: held by a worn tooth, the coupling, a heavy gear ratio)
		st = case { ~cFrozen } { \frozen } { m[\om].abs > 1e-4 } { \running }
			{ (~ckSigma.(m[\phi], p[\sig]) / p[\g]) > (1.4 * p[\cc]) } { \stalled } { true } { \exhausted };
		if(st != m[\state], {
			if((st == \exhausted) and: { m[\finalArmed] }, { m[\finalArmed] = false; ~ckMech.(s, \final, 1, 0) });
			if(st == \running, { m[\finalArmed] = true });
			m[\state] = st; m[\stateAt] = ~cClock; ~ckMech.(s, \state, st, 0);
		});
	};
};
// total energy (springs + motion + link), for the tests
~ckEnergy = {
	var mach = ~ckMachines[~cMach], pa = ~ckParams.(mach, ~ctl[\start], ~ctl[\start_alt]), pb = ~ckParams.(mach, ~ctl[\size], ~ctl[\size_alt]);
	~ckSpringE.(~cA[\phi], pa[\sig], pa[\N]) + ~ckSpringE.(~cB[\phi], pb[\sig], pb[\N])
		+ (0.5 * pa[\I] * ~cA[\om].squared) + (0.5 * pb[\I] * ~cB[\om].squared)
		+ ~ckLinkE.(~cLink, pa, pb, ~ckK.(~ctl[\overlap]), ~ctl[\overlap_alt], ~ckTickDt / ~ckSub)
};
~ckReset = { ~cA[\th] = 0.0; ~cB[\th] = 0.0; ~cLink[\psi] = 0; ~cLink[\psiB] = 0; ~cLink[\psiC] = 0 };
// hooks; the live part replaces them
~ckFire = { |side, note, amp, t, kind, sdur| };
~ckMech = { |side, what, v, t, x| };
~ckOnBuild = { };

// ---- the synths -----------------------------------------------------------------------------------------------------
~ckSymPulses = [[0.008, 0.35], [0.017, 0.65]];
~ckSymScale = 0.22;
~neb.defs = [
	// a tine (Mainspring's): six Ringz; a strike = six trigger values from sclang (~ckWeights), T2A'd onto one sample;
	// linear (a strike on a ringing tine adds); 1e-15 DC keeps the filters out of denormals
	SynthDef(\ck_tine, { |out = 0, note = 60, cents0 = 0, imperf = 0, transpose = 0, pan = 0, level = 0.3, damp = 1,
		ratios = #[1, 4.95, 13.6, 26.7, 44.0, 65.8], dks = #[1.2, 0.583, 0.37, 0.27, 0.22, 0.183]|
		var str = \str.tr(0 ! 6), f1, exc;
		f1 = (note + transpose + (((cents0 + (LFNoise1.kr(0.03 + (0.04 * ((note % 7) / 7))) * 6)) * imperf) / 100)).midicps;
		exc = T2A.ar(str) + 1e-15;
		Out.ar(out, Pan2.ar(Ringz.ar(exc, f1 * ratios, dks * ((523.25 / f1).sqrt.clip(0.3, 3) * damp)).sum * level, pan));
	}),
	// a mechanical bird: a whistle blown by the bellows. A syllable (t_syl = its strength) glides f0 -> f1 over sdur,
	// with a trill; tone (Window): pure pipe -> warbling water whistle -> reedy squeak
	SynthDef(\ck_bird, { |out = 0, pan = 0, press = 0, t_syl = 0, f0 = 2000, f1 = 2400, sdur = 0.1, trill = 0, tdepth = 0,
		tone = 0.3, transpose = 0, level = 0.25|
		var env, fr, p = Lag.kr(press, 0.03), sig, warb, tr = t_syl, amp = Latch.kr(t_syl, t_syl);
		env = EnvGen.kr(Env([0, 1, 1, 0], [0.008, sdur.max(0.01), 0.03], [2, 0, -3]), tr);
		fr = EnvGen.kr(Env([f0, f0, f1], [0, sdur.max(0.01)], \exp), tr) * transpose.midiratio;
		fr = fr * (1 + (tdepth * SinOsc.kr(trill.max(0.1)))) * (1 + (0.03 * p));
		warb = 1 - (tone.clip(0, 1) * 0.6 * (0.5 + (0.5 * SinOsc.kr(23 + (LFNoise1.kr(3) * 6)))));
		sig = SinOsc.ar(fr) + (SinOsc.ar(fr * 2) * 0.12) + (BPF.ar(PinkNoise.ar, fr.min(18000), 0.06) * 0.5);
		sig = (sig * (1 + (4 * tone.clip(0, 1).squared))).tanh / (1 + (2 * tone.clip(0, 1).squared));
		sig = sig * warb * env * amp * p.clip(0, 1.2).sqrt;
		Out.ar(out, Pan2.ar(sig * level, pan));
	}),
	// a flywheel: a siren (the holes = the pins' positions, a profile in buf) at rps turns a second, a resonating
	// body (tone: wood -> metal), six singing resonators tuned to the pins' notes, friction squeal, bearing rumble
	SynthDef(\ck_wheel, { |out = 0, pan = 0, buf = 0, rps = 0, holes = 8, fric = 0, tone = 0.4, transpose = 0, damp = 1,
		level = 0.3, notes = #[60, 64, 67, 72, 76, 79]|
		var r = Lag.kr(rps, 0.05), frames = BufFrames.kr(buf), ph, siren, air, body, sing, sq, rumble, tn = tone.clip(0, 1);
		ph = Phasor.ar(0, r * frames / SampleRate.ir, 0, frames);
		siren = LeakDC.ar(BufRd.ar(1, buf, ph, 1, 4));
		air = (r / 20).clip(0, 1.5).sqrt;
		body = Resonz.ar(siren, [260, 610, 1150, 2300] * (0.7 + tn), 0.25 - (0.17 * tn)).sum;
		sing = Ringz.ar(siren * 0.004, (notes + transpose).midicps, (0.4 + (3 * tn)) * damp).sum;
		sq = BPF.ar(WhiteNoise.ar, (1600 + (r * holes * 3)).min(9000), 0.05) * (Lag.kr(fric, 0.1) * 4).clip(0, 1).sqrt * 0.08;
		rumble = LPF.ar(BrownNoise.ar, 90 + (r * 4)) * (r / 30).clip(0, 1) * 0.25;
		Out.ar(out, Pan2.ar((((siren * 0.12) + (body * 0.06) + sing) * air) + sq + rumble, pan) * level);
	}),
	// the audio input ringing the machine's resonators (Source): eight Ringz a side on the pins' notes
	SynthDef(\ck_inres, { |out = 0, level = 0.5, ring = 1.5, transpose = 0, gain = 1,
		fa = #[72, 74, 76, 79, 81, 84, 86, 88], fb = #[55, 57, 60, 62, 64, 67, 69, 72]|
		var in = SoundIn.ar([0, 1]) * 0.004 * Lag.kr(gain, 0.05), l, r;
		l = Ringz.ar(in[0], (fa + transpose).midicps, ring).sum;
		r = Ringz.ar(in[1], (fb + transpose).midicps, ring).sum;
		Out.ar(out, [(l * 0.8) + (r * 0.2), (r * 0.8) + (l * 0.2)] * level);
	}),
	// the clocks machine's voice, one a side (big 1 = A's pendulum clock, 0 = B's watch; tone = Window = size). A beat
	// is three impacts (the pallet unlocking, the impulse, the drop), the drop loudest, through the escapement's metal
	// and the case; the tock a little lower and later. Pins: t_ev with evk (~ckClockEv); t_run = the striking train
	SynthDef(\ck_clock, { |out = 0, pan = 0, tone = 0.4, big = 1, damp = 1, level = 1, t_tick = 0, tock = 0, t_ev = 0, evk = 0,
		t_run = 0, rdur = 0.8|
		var sz = (tone.clip(0, 1) * 0.55) + (big * 0.45), sc = 2 ** ((0.5 - sz) * 2.6), tf = 1 - (0.09 * tock);
		var tr = T2A.ar(t_tick), ev = T2A.ar(t_ev), d1 = 0.0012 + (0.006 * sz), d2 = d1 + 0.0015 + (0.009 * sz);
		var k = evk.clip(0, 3), evf, evd, exc, evx, env, train, fanS, thunk, clk, metalT, metalE, body, sig;
		exc = (tr * 0.35) + (DelayN.ar(tr, 0.05, d1) * 0.25) + DelayN.ar(tr, 0.05, d2 * (1 + (0.15 * tock)));
		evf = Select.kr(k, [1.8, 0.6, 1.25, 0.8]);
		evd = Select.kr(k, [0.5, 2.0, 0.8, 1.6]);
		evx = ev + (DelayN.ar(ev, 0.05, 0.011) * 0.7 * ((k > 1.5) * (k < 2.5)));
		env = EnvGen.ar(Env([0, 1, 1, 0], [0.01, rdur.max(0.1), 0.06]), t_run, Latch.kr(t_run, t_run));
		train = Impulse.ar(19 + (10 * sc)) * env * 0.3;
		fanS = BPF.ar(WhiteNoise.ar, 700 * sc.sqrt, 0.5) * env * (0.6 + (0.4 * LFPulse.ar(31))) * 0.05;
		thunk = Ringz.ar(TDelay.ar(T2A.ar(t_run), rdur.max(0.1) + 0.02), [110, 210, 370] * sc, [0.08, 0.05, 0.03] * damp).sum * 0.25;
		clk = LPF.ar(Decay2.ar(exc + (evx * 0.8) + train, 0.00005, 0.0005 + (0.0012 * sz)) * WhiteNoise.ar,
			2500 + (14000 * (1 - sz).squared));   // a big clock's click is duller
		metalT = Ringz.ar(exc + (train * 0.5), [3100, 4700, 6900, 9800] * sc.sqrt * tf,
			[0.004, 0.003, 0.002, 0.0015] * (1 + (2 * sz)) * damp).sum;
		metalE = Ringz.ar(evx, [2300, 3900, 6100] * sc.sqrt * evf, [0.006, 0.004, 0.003] * evd * (1 + sz) * damp).sum;
		body = Ringz.ar(clk, [140, 233, 361, 512, 790, 1130] * sc * tf,
			[0.07, 0.06, 0.045, 0.035, 0.025, 0.018] * (0.4 + (2 * sz)) * damp).sum;
		sig = (clk * 0.35) + (metalT * 0.2) + (metalE * 0.15) + (body * (0.03 + (0.15 * sz.squared))) + fanS + thunk;
		sig = (HPF.ar(sig, 40) * 2).tanh * 0.5;                  // the sharpest clicks rounded (as the case would)
		Out.ar(out, Pan2.ar(sig * level, pan));
	}),
	// the clatter machine's voice, one a side (heavy 1 = A's iron engine, 0 = B's brass one; tone = Window). No resonators:
	// every hit is a noise burst through a broad band whose centre is drawn fresh (TRand), so nothing has a pitch. rate =
	// the cylinder's turns a second (the gear clatter, the pawls, the backlash when it slows); t_crank (tdc), t_tick, t_ev
	SynthDef(\ck_clatter, { |out = 0, pan = 0, rate = 0, tone = 0.4, heavy = 1, damp = 1, level = 1, t_tick = 0, tock = 0,
		t_crank = 0, tdc = 0, t_ev = 0, evk = 0|
		var r = Lag.kr(rate.abs, 0.05), mv = r > 0.004, hv = (tone.clip(0, 1) * 0.6) + (heavy * 0.4), br = 1 - (0.6 * hv);
		var wn = WhiteNoise.ar, k = evk.clip(0, 3), dm = damp.clip(0.07, 1), burst, gearT, gearS, pawlT, pawl, dec, knock;
		var ck, crank, tk, exc, tick, ev, lever, cam, snap, rattle, sig;
		burst = { |trig, lo, hi, d, rq = 0.9| BPF.ar(Decay2.ar(trig, 0.0002, d * dm) * wn, TRand.ar(lo, hi, trig), rq) };
		// the gear train: teeth meshing unevenly, loose wheels rattling (denser the faster it turns)
		gearT = (Dust.ar(r * 80) * 0.8) + (CoinGate.ar(0.6, Impulse.ar(r * 36)) * 0.35);   // some teeth skipped: no buzz
		gearS = burst.(gearT, 1400 * br, 6000 * br, 0.0015) * 1.4 * mv;
		// pawls snapping over the ratchet wheels while it runs, each with its drop
		pawlT = Impulse.ar(r * 16);
		pawl = burst.(pawlT + (DelayN.ar(pawlT, 0.01, 0.004) * 0.35), 3000 * br, 7500 * br, 0.0009, 1.2) * 0.8 * mv;
		// backlash: slowing down (or the coupling tugging), the teeth knock back
		dec = Slope.kr(Lag.kr(rate.abs, 0.08)).neg.max(0);
		knock = burst.(Dust.ar((dec * 15).min(25)), 120 + (150 * br), 500 + (700 * br), 0.02, 1.1) * 1.2;
		// the crank: a thump and a clunk at the top, a clank at the bottom, the rod's slack a moment later
		ck = T2A.ar(t_crank);
		crank = (burst.(ck, (110 + (200 * br)) * (1 + (0.6 * (1 - tdc))), (300 + (500 * br)) * (1 + (1 - tdc)), 0.03 + (0.04 * hv), 1.2) * 1.3)
			+ (burst.(DelayN.ar(ck, 0.05, 0.006 + (0.012 * hv)), 1200 * br, 4500 * br, 0.006, 0.8) * 0.6)
			+ (LPF.ar(Decay2.ar(ck * tdc, 0.001, (0.07 + (0.08 * hv)) * dm) * wn, 180 + (300 * br)) * 1.2 * (0.4 + hv));
		// the escapement: three impacts, a click and a knock (the tock a little duller and later)
		tk = T2A.ar(t_tick);
		exc = (tk * 0.35) + (DelayN.ar(tk, 0.03, 0.002 + (0.004 * hv)) * 0.25) + DelayN.ar(tk, 0.03, (0.005 + (0.01 * hv)) * (1 + (0.15 * tock)));
		tick = (burst.(exc, 2500 * br * (1 - (0.12 * tock)), 6500 * br, 0.001, 1.1) * 0.9) + (burst.(exc, 250 + (300 * br), 900 + (600 * br), 0.006, 1.2) * 0.5);
		// the pins: a lever trips (a snap, then it drops), a cam follower thumps, a pawl snaps twice, a chain rattles
		ev = T2A.ar(t_ev);
		lever = (burst.(ev * ((k - 0).abs < 0.5), 2500 * br, 6000 * br, 0.001) * 0.8)
			+ (burst.(DelayN.ar(ev * ((k - 0).abs < 0.5), 0.1, 0.03 + (0.04 * hv)), 300 + (200 * br), 1500 * br + 300, 0.012, 1) * 0.9);
		cam = (LPF.ar(Decay2.ar(ev * ((k - 1).abs < 0.5), 0.002, 0.05 * dm) * wn, 220 + (400 * br)) * 1.4)
			+ (burst.(ev * ((k - 1).abs < 0.5), 600, 2000, 0.004) * 0.3);
		snap = burst.((ev * ((k - 2).abs < 0.5)) + (DelayN.ar(ev * ((k - 2).abs < 0.5), 0.05, 0.012) * 0.7), 3000 * br, 7500 * br, 0.0008, 1.2) * 0.9;
		rattle = burst.(Dust.ar(260) * EnvGen.ar(Env.perc(0.002, 0.13 * (0.5 + hv)), ev * ((k - 3).abs < 0.5)) * Latch.ar(ev, ev),
			1500 * br, 5500 * br, 0.0015) * 0.9;
		sig = gearS + pawl + knock + crank + tick + lever + cam + snap + rattle;
		sig = (HPF.ar(sig, 30) * 2).tanh * 0.5;
		Out.ar(out, Pan2.ar(sig * level, pan));
	}),
	// one mechanism's noises (side = -1 A left, 1 B right): gears, the governor's fan, ratchet, clutch slip, letting
	// down, spring creak, friction scrape, the escapement's tick-tock, wing flutter (birds), the last click, the pins
	SynthDef(\ck_mech, { |out = 0, side = -1, rate = 0, tension = 0, fan = 0, fric = 0, rel = 0, flutter = 0, kind = 0,
		t_ratchet = 0, t_slip = 0, t_final = 0, t_tick = 0, tock = 0, t_pin = 0, pinPan = 0, blend = 0.3|
		var ar = Lag.kr(rate.abs, 0.03), moving = ar > 0.004, ten = Lag.kr(tension, 0.1), gear, fanS, creak, ratT, rat;
		var slipEnv, slip, whirr, scrape, fin, tk, tick, wing, pin, sig, wn = WhiteNoise.ar, kd = kind.clip(0, 1), bl, wg;
		// CPU (PC bench 2026-12-28: two of these cost more than ten tines): one noise source shared, two modes where
		// three did, and one tick resonator whose modes follow kind (the clock tower's wooden tock / the small escapement)
		gear = Ringz.ar((Impulse.ar(ar * 24) * 0.5) + (Dust.ar(ar * 6) * 0.3), [2300, 5200], [0.005, 0.003]).sum * 0.05 * moving;
		fanS = BPF.ar(wn, 500 + (ar.min(4) * 300), 0.7) * (0.6 + (0.4 * SinOsc.ar(ar * 30))) * (ar.min(2) / 2).sqrt
			* Lag.kr(fan, 0.2) * 0.07;
		creak = Ringz.ar(Dust.ar(((ten * 2) + (Lag.kr(rel, 0.05) * 40)) * (ar.min(1) + rel)) * 0.3, [880, 1430], 0.03).sum * 0.04;
		ratT = T2A.ar(t_ratchet > 0);
		rat = (Ringz.ar(Decay2.ar(ratT, 0.0002, 0.002) * wn, 2600 * (1 + (ten * 0.4)), 0.012) * 0.4) + (Ringz.ar(ratT, 320, 0.03) * 0.15);
		slipEnv = EnvGen.ar(Env.perc(0.001, 0.15), t_slip);
		slip = (Ringz.ar((Impulse.ar(70) * 0.3) + (wn * 0.02), 3000, 0.01) * slipEnv);
		whirr = BPF.ar(wn, 1800, 0.25) * (0.5 + (0.5 * LFPulse.ar(90 + (rel * 60)))) * Lag.kr(rel, 0.05) * 0.15;
		scrape = BPF.ar(wn, LFNoise1.kr(2).range(2000, 5000), 0.15) * ((LFNoise1.kr(5).max(0).squared * 0.7) + 0.3)
			* (Lag.kr(fric, 0.1) * 20).clip(0, 1).sqrt * 0.12;
		fin = Ringz.ar(T2A.ar(t_final > 0), [170, 520], [0.35, 0.12]).sum * 0.08;
		tk = T2A.ar(t_tick);
		tick = Ringz.ar(tk, ([180, 410, 1250] * (1 - kd) * (1 - (0.12 * tock))) + ([2700, 4300, 7100] * kd * (1 - (0.08 * tock))),
			([0.09, 0.04, 0.015] * (1 - kd)) + ([0.012, 0.007, 0.004] * kd)).sum * (0.1 - (0.02 * kd));
		wing = BPF.ar(wn, 1400, 0.9) * LFPulse.ar((ar * 12) + 6, 0, 0.3).lag(0.004) * Lag.kr(flutter, 0.05) * 0.05;
		pin = BPF.ar(wn * Decay2.ar(T2A.ar(t_pin, 63), 0.0002, 0.003), 3500, 0.6) * 0.3;
		// the winding noises (ratchet, clutch slip, letting down) follow Blend further than the rest: silent at 0, about
		// 4x louder at 1 than before (the owner, 2026-12-28); ck_out's own Blend scaling is divided back out
		bl = Lag.kr(blend.clip(0, 1), 0.05);
		wg = 6 * (bl ** 1.5) / (0.6 + (0.8 * bl));
		sig = (gear * 0.8) + (fanS * 0.5) + (creak * 0.5) + (((rat * 0.5) + (slip * 0.5) + (whirr * 0.5)) * wg) + scrape
			+ (fin * 0.6) + tick + wing;
		Out.ar(out, Pan2.ar(sig, side * 0.6) + Pan2.ar(pin, Lag.kr(pinPan, 0.005)));
	}),
	// the coupling: gear knocks (t_knock = strength) and the squeal of a slipping link or clutch (slip), centred
	SynthDef(\ck_link, { |out = 0, t_knock = 0, slip = 0|
		var kn = Ringz.ar(T2A.ar(t_knock), [600, 1450, 3300], [0.03, 0.015, 0.008]).sum * 0.12;
		var sq = BPF.ar(WhiteNoise.ar, LFNoise1.kr(3).range(2600, 3400), 0.02) * Lag.kr(slip, 0.05) * 0.4;
		Out.ar(out, (kn + sq) ! 2);
	}),
	// the output: the voices, a small wooden case (eight broad body resonances, early reflections: caseAmt), the
	// mechanisms' noises (louder with more friction: blend), a limiter
	SynthDef(\ck_out, { |vin = 16, min = 18, out = 0, caseAmt = 1, blend = 0.3|
		var t = In.ar(vin, 2), m = In.ar(min, 2) * (0.25 * (0.6 + (0.8 * Lag.kr(blend.clip(0, 1), 0.05))));
		var mono = (t[0] + t[1]) * 0.5, body, er, sig, ca = Lag.kr(caseAmt, 0.3);
		body = Resonz.ar(mono, [212, 337, 478, 693, 907, 1324, 1810, 2650], 0.06) * 0.35 * ca;
		er = [(DelayN.ar(t[1], 0.02, 0.0071) * 0.16) + (DelayN.ar(t[0], 0.02, 0.0123) * 0.1),
			(DelayN.ar(t[0], 0.02, 0.0089) * 0.16) + (DelayN.ar(t[1], 0.02, 0.0147) * 0.1)];
		er = LPF.ar(er, 6000) * ca;
		sig = t + er + [body[0] + body[2] + body[4] + body[6], body[1] + body[3] + body[5] + body[7]] + m;
		Out.ar(out, Limiter.ar(LeakDC.ar(sig), 0.95, 0.005));
	})
];

// ---- live -----------------------------------------------------------------------------------------------------------
if(~nrtTest.isNil, {
	s.waitForBoot({
		var t0;
		~neb.defs.do(_.add);
		~vbus = Bus.audio(s, 2);
		~mbus = Bus.audio(s, 2);
		~tg = Group.head(s);                               // tines
		~vg = Group.after(~tg);                            // birds, wheels, input resonators
		~flyBufs = [Buffer.alloc(s, 1024), Buffer.alloc(s, 1024)];
		s.sync;
		~mechS = [-1, 1].collect { |sd| Synth.after(~vg, \ck_mech, [\out, ~mbus, \side, sd, \blend, ~ctl[\blend]]) };
		~link = Synth.after(~vg, \ck_link, [\out, ~mbus]);
		~out = Synth.tail(s, \ck_out, [\vin, ~vbus, \min, ~mbus]);
		~nebSynth = ~out;
		t0 = Main.elapsedTime;
		~settled = { Main.elapsedTime - t0 > 1.0 };        // edges in the first second after load are ignored
		~tNode = IdentityDictionary.new;                   // key -> its tine
		~tNote = IdentityDictionary.new;
		~tSide = IdentityDictionary.new;
		~tPaused = IdentityDictionary.new;
		~tUntil = IdentityDictionary.new;
		~tDamped = IdentityDictionary.new;
		~voices = [nil, nil];                              // birds / wheels / clocks
		~inres = nil;
		~mach = { ~ckMachines[~cMach] };
		~transpose = { ~ckTranspose.(~ctl[\pitch]) + ~ckKey.(~ctl[\pitch_alt]) };
		~tkey = { |side, note| ((side * 100000) + (note * 100).round).asInteger };
		~mat = ~ckMachMat.(~ckMachines[0], ~ctl[\window]);
		~dksNow = { ~ckDks.(~mat, ~mach.(), ~ckDamp.(~ctl[\window_alt])) };
		~sendMat = {
			~mat = ~ckMachMat.(~mach.(), ~ctl[\window]);
			~tg.setn(\ratios, ~mat[0], \dks, ~dksNow.());
			~voices.do { |v| if(v.notNil, { v.set(\tone, ~ctl[\window], \damp, ~ckDamp.(~ctl[\window_alt])) }) };
		};
		// a tine's pan: A to the left, B to the right, by pitch; coupling draws them in a little
		~tPan = { |side, note| var w = ~cWheels[side].collect(_[\note]).flat, lo = w.minItem ? note, hi = w.maxItem ? note, x;
			x = if(hi > lo, { (note - lo) / (hi - lo) }, { 0.5 });
			(if(side == 0, { x.linlin(0, 1, -0.85, -0.25) }, { x.linlin(0, 1, 0.25, 0.85) })) * (1 - (0.4 * ~ckK.(~ctl[\overlap]))) };
		~ringFor = { |nt| var f1 = (nt + ~transpose.()).midicps;
			(~mach.()[\ring] * ~mat[3] * ~ckDamp.(~ctl[\window_alt]) * (523.25 / f1).sqrt.clip(0.3, 3) * ~mat[5] * 1.15) + 0.3 };
		~ringing = { ~tNode.keys.select { |k| (~tPaused[k] == false) and: { ~tDamped[k].isNil } } };
		~damp = { |key| s.sendMsg(\n_set, ~tNode[key].nodeID, \damp, 0.02); ~tDamped[key] = Main.elapsedTime };
		~wake = { |key, when| var msgs = [], r;
			if(~tPaused[key] == true, {
				r = ~ringing.().asArray;
				if(r.size >= ~ckMaxAwake, { ~damp.(r.sort { |a, b| ~tUntil[a] <= ~tUntil[b] }.first) });
				msgs = [[\n_run, ~tNode[key].nodeID, 1]]; ~tPaused[key] = false });
			if(~tDamped[key].notNil, { msgs = msgs.add([\n_set, ~tNode[key].nodeID, \damp, 1]); ~tDamped.removeAt(key) });
			~tUntil[key] = ~tUntil[key].max(Main.elapsedTime + when);
			msgs };
		~sleepCheck = {
			var now = Main.elapsedTime, ringing;
			~tNode.keysValuesDo { |key, x|
				if((~tPaused[key] == false) and: {
					(now > (~tUntil[key] + ~ringFor.(~tNote[key]))) or: { ~tDamped[key].notNil and: { (now - ~tDamped[key]) > 0.15 } } }, {
					s.sendMsg(\n_run, x.nodeID, 0); ~tPaused[key] = true;
					if(~tDamped[key].notNil, { s.sendMsg(\n_set, x.nodeID, \damp, 1); ~tDamped.removeAt(key) });
				});
			};
			ringing = ~ringing.().asArray.sort { |a, b| ~tUntil[a] <= ~tUntil[b] };
			(ringing.size - ~ckMaxAwake).max(0).do { |k| ~damp.(ringing[k]) };
		};
		// the tines the pins need (both sides), new ones paused; ones no pin needs are freed once they've rung
		~makeTines = {
			var want = IdentityDictionary.new, mach = ~mach.();
			if(mach[\sound] == \tine, {
				[0, 1].do { |side| ~cWheels[side].do { |wh| wh[\note].do { |nt| want[~tkey.(side, nt)] = [side, nt] } } };
			});
			want.keysValuesDo { |key, sn|
				if(~tNode[key].isNil, {
					~tNode[key] = Synth.newPaused(\ck_tine, [\out, ~vbus, \note, sn[1], \cents0, ~ckHash.(sn[1] * 7, 7) * 35,
						\imperf, mach[\imperf], \transpose, ~transpose.(), \ratios, ~mat[0], \dks, ~dksNow.(), \level, 0.3 * mach[\level]], ~tg);
					~tNote[key] = sn[1]; ~tSide[key] = sn[0]; ~tPaused[key] = true; ~tUntil[key] = 0;
				});
				~tNode[key].set(\pan, ~tPan.(sn[0], sn[1]), \imperf, mach[\imperf], \level, 0.3 * mach[\level]);
			};
			~tNode.keys.asArray.do { |key| var x;
				if(want[key].isNil, {
					x = ~tNode[key];
					[~tNode, ~tNote, ~tSide, ~tPaused, ~tUntil, ~tDamped].do(_.removeAt(key));
					SystemClock.sched(8, { x.free; nil });
				});
			};
		};
		// the flywheel's holes: a profile of narrow bumps at the pins' positions
		~sendHoles = {
			[0, 1].do { |side| var pos = ~cWheels[side][0][\pos], n = pos.size.max(1), wd = 0.3 / n, prof;
				prof = Array.fill(1024, { |i| var x = i / 1024;
					pos.sum { |p| var d = (x - p) - (x - p).round; exp((d / wd).squared.neg) } });
				~flyBufs[side].setn(0, prof);
				if(~voices[side].notNil, { ~voices[side].set(\holes, n, \notes, ~cWheels[side][0][\note].copy.extend(6, ~cWheels[side][0][\note].last)) });
			};
		};
		// the machine's own voices (birds, flywheels): made for it, freed after it
		~makeVoices = {
			var mach = ~mach.();
			~voices.do { |v| if(v.notNil, { v.free }) };
			~voices = [nil, nil];
			case
			{ mach[\sound] == \bird } {
				~voices = [0, 1].collect { |side| Synth.tail(~vg, \ck_bird, [\out, ~vbus, \pan, [-0.6, 0.6][side],
					\tone, ~ctl[\window], \transpose, ~transpose.(), \level, 0.25 * mach[\level]]) };
			}
			{ mach[\sound] == \wheel } {
				~voices = [0, 1].collect { |side| Synth.tail(~vg, \ck_wheel, [\out, ~vbus, \pan, [-0.6, 0.6][side],
					\buf, ~flyBufs[side], \tone, ~ctl[\window], \transpose, ~transpose.(), \damp, ~ckDamp.(~ctl[\window_alt]),
					\level, 0.3 * mach[\level]]) };
				~sendHoles.();
			}
			{ mach[\sound] == \clatter } {
				~voices = [0, 1].collect { |side| Synth.tail(~vg, \ck_clatter, [\out, ~vbus, \pan, [-0.6, 0.6][side], \heavy, 1 - side,
					\tone, ~ctl[\window], \damp, ~ckDamp.(~ctl[\window_alt]), \level, mach[\level]]) };
			}
			{ mach[\sound] == \clock } {
				~voices = [0, 1].collect { |side| Synth.tail(~vg, \ck_clock, [\out, ~vbus, \pan, [-0.6, 0.6][side], \big, 1 - side,
					\tone, ~ctl[\window], \damp, ~ckDamp.(~ctl[\window_alt]), \level, mach[\level]]) };
			};
			~out.set(\caseAmt, mach[\caseAmt]);
			[0, 1].do { |side| ~mechS[side].set(\fan, mach[\fan], \kind, if(mach[\name] == "broken clock", { 1 }, { 0 })) };
		};
		~sendInres = { if(~inres.notNil, {
			var notes = { |side| var w = ~cWheels[side].collect(_[\note]).flat.asSet.asArray.sort; if(w.isEmpty, { [60] }, { w }) };
			~inres.setn(\fa, notes.(0).copy.extend(8, notes.(0).last).keep(8), \fb, notes.(1).copy.extend(8, notes.(1).last).keep(8));
			~inres.set(\transpose, ~transpose.(), \ring, 1.5 * ~mat[3] * ~ckDamp.(~ctl[\window_alt]));
		}) };
		~ckOnBuild = { ~makeTines.(); if(~mach.()[\sound] == \wheel, { ~sendHoles.() }); ~sendInres.() };
		// a strike: the tine, its sympathetic partners (more with coupling, across both sides), the pin's tick
		~strike = { |side, nt, amp, t|
			var key = ~tkey.(side, nt), x = ~tNode[key], sa = 0.15 + (0.6 * ~ckK.(~ctl[\overlap])), tr = ~transpose.();
			var nRing = ~ringing.().size;
			if(x.notNil, {
				s.sendBundle(t, *(~wake.(key, t) ++ [[\n_setn, x.nodeID, \str, 6] ++ ~ckWeights.(nt, amp, ~mat, tr),
					[\n_set, ~mechS[side].nodeID, \t_pin, amp * 0.5, \pinPan, ~tPan.(side, nt)]]));
				~tNode.keysValuesDo { |k2, y|
					var iv = (~tNote[k2] - nt).abs.round.asInteger, wt = ~ckSymIntervals[iv], ok;
					if(k2 != key and: { wt.notNil } and: { (~tSide[k2] == side) or: { ~ckK.(~ctl[\overlap]) > 0 } }, {
						ok = (~tPaused[k2] == false) or: { nRing < (~ckMaxAwake - 2) };
						if(ok and: { ~tPaused[k2] == true }, { nRing = nRing + 1 });
						if(ok, { var a2 = amp * sa * wt * ~ckSymScale * (if(~tSide[k2] == side, { 1 }, { ~ckK.(~ctl[\overlap]) })),
							t1 = t + (0.015 * ~ckHash.(~tNote[k2], nt).abs);
							if(a2 > 0.004, { ~ckSymPulses.do { |sp| var ts = t1 + sp[0];
								s.sendBundle(ts, *(~wake.(k2, ts) ++ [[\n_setn, y.nodeID, \str, 1, a2 * sp[1]]])) } });
						});
					});
				};
			});
		};
		~ckFire = { |side, nt, amp, t, kind, sdur|
			var mach = ~mach.(), when = (t + ~ckLatency).max(0.005), f0, f1, tr, td, v;
			if(~ckLog == true, { ("CKLOG strike " ++ ["A", "B"][side] ++ " " ++ nt.round(0.01) ++ " " ++ amp.round(0.01)).postln });
			case
			{ mach[\sound] == \tine } { ~strike.(side, nt, amp.clip(0, 1.5), when) }
			{ mach[\sound] == \bird } {
				v = ~voices[side];
				if(v.notNil, {
					f0 = nt.midicps;
					// four syllables: an up-chirp, a down-chirp, a trill, a warble
					#f1, tr, td = [[f0 * 1.5, 0, 0], [f0 / 1.4, 0, 0], [f0, 22 + (6 * kind), 0.07], [f0 * 1.06, 9, 0.03]][kind];
					s.sendBundle(when, [\n_set, v.nodeID, \f0, f0, \f1, f1, \sdur, sdur, \trill, tr, \tdepth, td, \t_syl, amp.clip(0, 1.2)]);
				});
			}
			{ (mach[\sound] == \clock) or: { mach[\sound] == \clatter } } {
				v = ~voices[side];
				if(v.notNil, { (if(mach[\sound] == \clock, { ~ckClockEv }, { ~ckClatterEv })).(kind, amp.clip(0, 1.2)).do { |e|
					s.sendBundle(when + e[0], [\n_set, v.nodeID] ++ e[1]) } });
			};
		};
		~ckMech = { |side, what, v, t, x|
			var when = ~ckLatency + t, node = if(side < 2, { ~mechS[side].nodeID }, { ~link.nodeID }), nm = ["A", "B", "link"][side];
			switch(what,
				\ratchet, { s.sendBundle(when, [\n_set, node, \t_ratchet, 1]) },
				\slip, { s.sendBundle(when, [\n_set, node, \t_slip, 1]) },
				\final, { s.sendBundle(when, [\n_set, node, \t_final, 1]) },
				\tick, { if([\clock, \clatter].includes(~mach.()[\sound]) and: { side < 2 } and: { ~voices[side].notNil },
					{ s.sendBundle(when, [\n_set, ~voices[side].nodeID, \t_tick, v, \tock, x]) },
					{ s.sendBundle(when, [\n_set, node, \t_tick, v, \tock, x]) }) },
				\knock, { s.sendBundle(when, [\n_set, ~link.nodeID, \t_knock, v]) },
				\crank, { if((side < 2) and: { ~voices[side].notNil }, { s.sendBundle(when, [\n_set, ~voices[side].nodeID, \t_crank, v, \tdc, x]) }) },
				\state, { if(v != \frozen, { ("sc_clockwork " ++ nm ++ " " ++ v).postln }) }
			);
		};

		~ckInit.();
		~makeVoices.();
		~sendMat.();
		("sc_clockwork machine 1 " ++ ~mach.()[\name] ++ ", note set 1 " ++ ~ckSets[0][0]).postln;

		// ---- the tick -----------------------------------------------------------------------------------------------
		~ticker = Routine({
			var c = 0, dt = ~ckTickDt, failed = false;
			loop {
				try { ~ckTick.(dt) } { |e| if(failed.not, { failed = true; e.reportError }) };
				c = c + 1;
				if((c % 4) == 0, {
					[~cA, ~cB].do { |m|
						s.sendBundle(~ckLatency, [\n_set, ~mechS[m[\side]].nodeID, \rate, m[\om], \tension, m[\phi], \fric, m[\fric],
							\rel, m[\rel], \flutter, if(~mach.()[\sound] == \bird, { m[\press] * m[\om].abs.min(1) }, { 0 })]);
						if(~voices[m[\side]].notNil and: { ~mach.()[\sound] != \clock }, {
							s.sendBundle(~ckLatency, case
								{ ~mach.()[\sound] == \bird } { [\n_set, ~voices[m[\side]].nodeID, \press, m[\press]] }
								{ ~mach.()[\sound] == \clatter } { [\n_set, ~voices[m[\side]].nodeID, \rate, m[\om]] }
								{ true } { [\n_set, ~voices[m[\side]].nodeID, \rps, m[\om] * ~ckFlyStep, \fric, m[\fric]] });
						});
					};
					s.sendBundle(~ckLatency, [\n_set, ~link.nodeID, \slip, ~cLink[\slip] * ~ckK.(~ctl[\overlap])]);
				});
				if((c % 10) == 0, { ~sleepCheck.(); ~windLog.() });
				if(((c % 2000) == 0) and: { ~ckLog == true }, {
					("CKLOG state A " ++ ~cA[\phi].round(0.001) ++ " " ++ ~cA[\om].round(0.001) ++ " B " ++ ~cB[\phi].round(0.001)
						++ " " ++ ~cB[\om].round(0.001)).postln });
				dt.wait;
			};
		}).play(SystemClock);

		// ---- knobs --------------------------------------------------------------------------------------------------
		~rebuildAt = 0;
		~rebuildSoon = { var now = Main.elapsedTime;          // Density / alt Density: rebuilt at most every 40 ms
			if(now > ~rebuildAt, { ~rebuildAt = now + 0.04; SystemClock.sched(0.04, { ~ckBuild.(); nil }) }) };
		[\start, \size, \start_alt, \size_alt, \overlap_alt, \blend_alt].do { |n|
			OSCdef(("neb_" ++ n).asSymbol, { |msg| ~ctl[n] = msg[1] }, ("/neb/" ++ n).asSymbol, recvPort: 3000);
		};
		OSCdef(\neb_overlap, { |msg| if((msg[1] - ~ctl[\overlap]).abs > 0.002, { ~ctl[\overlap] = msg[1];
			~tNode.keysValuesDo { |k, x| x.set(\pan, ~tPan.(~tSide[k], ~tNote[k])) } }) }, '/neb/overlap', recvPort: 3000);
		[\density, \density_alt].do { |n|
			OSCdef(("neb_" ++ n).asSymbol, { |msg| if((msg[1] - ~ctl[n]).abs > 0.003, { ~ctl[n] = msg[1]; ~rebuildSoon.() }) },
				("/neb/" ++ n).asSymbol, recvPort: 3000);
		};
		OSCdef(\neb_pitch, { |msg| if(~gotPitchSteps and: { msg[1] != ~ctl[\pitch] }, { ~ctl[\pitch] = msg[1]; ~retune.() });
			~pitchFallback.(msg[1]) }, '/neb/pitch', recvPort: 3000);
		OSCdef(\neb_pitch_alt, { |msg| if(msg[1] != ~ctl[\pitch_alt], { ~ctl[\pitch_alt] = msg[1]; ~retune.() }) }, '/neb/pitch_alt', recvPort: 3000);
		~retune = { var tr = ~transpose.();
			~tg.set(\transpose, tr); ~voices.do { |v| if(v.notNil, { v.set(\transpose, tr) }) };
			if(~inres.notNil, { ~inres.set(\transpose, tr) }) };
		[\window, \window_alt].do { |n|
			OSCdef(("neb_" ++ n).asSymbol, { |msg| if((msg[1] - ~ctl[n]).abs > 0.0005, { ~ctl[n] = msg[1]; ~sendMat.(); ~sendInres.() }) },
				("/neb/" ++ n).asSymbol, recvPort: 3000);
		};
		OSCdef(\neb_blend, { |msg| ~ctl[\blend] = msg[1]; ~out.set(\blend, msg[1]); ~mechS.do(_.set(\blend, msg[1])) },
			'/neb/blend', recvPort: 3000);
		// winding: raw steps from firmware uf2_17 (Speed) and uf2_18 (Pitch)
		~gotSpeedSteps = false;
		OSCdef(\neb_speedsteps, { |msg| ~gotSpeedSteps = true; if(~settled.(), { ~cStepsA = ~cStepsA + msg[1]; ~noteWind.(0, msg[1]) }) },
			'/neb/speedsteps', recvPort: 3000);
		// firmware before uf2_17 (no speedsteps): Speed's position winds A, roughly (its acceleration undone, a click's
		// jump ignored), as Mainspring does
		~lastSpeed = nil;
		OSCdef(\neb_speed, { |msg| var dlt, n;
			if(~gotSpeedSteps.not and: { ~lastSpeed.notNil } and: { ~settled.() }, {
				dlt = msg[1] - ~lastSpeed;
				if((dlt.abs > 0.0001) and: { dlt.abs < 0.2 }, { n = dlt.sign * ((dlt.abs / 0.001) ** (1 / 3)) * 2;
					~cStepsA = ~cStepsA + n; ~noteWind.(0, n) });
			});
			~lastSpeed = msg[1];
		}, '/neb/speed', recvPort: 3000);
		// the log (neb_sclog.txt via zz_sc_log): each bout of winding, once it pauses for half a second
		~windSum = [0, 0]; ~windAt = [0, 0];
		~noteWind = { |side, n| if(n != 0, { ~windSum[side] = ~windSum[side] + n; ~windAt[side] = Main.elapsedTime }) };
		~windLog = { [0, 1].do { |side| if((~windSum[side] != 0) and: { (Main.elapsedTime - ~windAt[side]) > 0.5 }, {
			("sc_clockwork " ++ ["A", "B"][side] ++ " wound " ++ ~windSum[side].round(1) ++ " steps, now " ++ ~cM[side][\phi].round(0.01)).postln;
			~windSum[side] = 0 }) } };
		~gotPitchSteps = false;
		OSCdef(\neb_pitchsteps, { |msg|
			if(~gotPitchSteps.not, { ~gotPitchSteps = true; ~ctl[\pitch] = 0.6 });
			if(~settled.(), { ~cStepsB = ~cStepsB + msg[1]; ~noteWind.(1, msg[1]) });
		}, '/neb/pitchsteps', recvPort: 3000);
		// older firmware (no pitchsteps): Pitch's position winds B, roughly, and nothing is transposed
		~lastPitch = nil;
		~pitchFallback = { |v| var dlt;
			if(~gotPitchSteps.not and: { ~lastPitch.notNil } and: { ~settled.() }, {
				dlt = v - ~lastPitch;
				if((dlt.abs > 0.0001) and: { dlt.abs < 0.15 }, { var n = dlt.sign * ((dlt.abs / 0.001) ** (1 / 3)) * 2;
					~cStepsB = ~cStepsB + n; ~noteWind.(1, n) });
			});
			~lastPitch = v;
		};
		SystemClock.sched(3, { if(~gotPitchSteps.not, {
			"sc_clockwork no pitchsteps: firmware uf2_18 winds B with the Pitch encoder (older: a rough fallback)".postln }); nil });
		// the winding gates (uf2_18 gatelevels): a rising edge on the Record jack winds A, on the File jack B
		~lastGate = [0, 0];
		[\recordgate, \filegate].do { |n, side|
			OSCdef(("neb_" ++ n).asSymbol, { |msg|
				if((msg[1] > 0.5) and: { ~lastGate[side] < 0.5 } and: { ~settled.() }, {
					~ckWind.(~cM[side], ~ckGateDose, 0.006); ~noteWind.(side, ~ckGateDose);
					if(~ckLog == true, { ("CKLOG gate " ++ ["A", "B"][side]).postln });
				});
				~lastGate[side] = msg[1];
			}, ("/neb/" ++ n).asSymbol, recvPort: 3000);
		};

		// ---- buttons ------------------------------------------------------------------------------------------------
		// Record (its button only: uf2_18 ignoregate): any change of its latch = new pin patterns
		~lastRec = nil;
		OSCdef(\neb_record, { |msg|
			var v = msg[1] > 0.5;
			if(~lastRec.notNil and: { v != ~lastRec } and: { ~settled.() }, {
				~cSeed = ~cSeed + 1; ~ckBuild.();
				("sc_clockwork new patterns " ++ ~cSeed).postln;
			});
			~lastRec = v;
		}, '/neb/record', recvPort: 3000);
		// Source: lit = the input rings the resonators
		~srcOn = false;
		OSCdef(\neb_source, { |msg|
			var v = msg[1] > 0.5;
			if(v != ~srcOn, {
				~srcOn = v;
				if(v, { ~inres = Synth.tail(~vg, \ck_inres, [\out, ~vbus]); ~sendInres.() }, { if(~inres.notNil, { ~inres.free; ~inres = nil }) });
				("sc_clockwork input " ++ ["off", "on"][v.binaryValue]).postln;
			});
		}, '/neb/source', recvPort: 3000);
		// Freeze: lit = the escapements stopped
		OSCdef(\neb_freeze, { |msg|
			var v = msg[1] > 0.5;
			if(v != ~cFrozen, { ~cFrozen = v; ("sc_clockwork freeze " ++ ["off", "on"][v.binaryValue]).postln });
		}, '/neb/freeze', recvPort: 3000);
		// Reset (button or jack): the cylinders back to the start
		~lastReset = 0;
		OSCdef(\neb_reset, { |msg|
			if((msg[1] > 0.5) and: { ~lastReset < 0.5 } and: { ~settled.() }, { ~ckReset.(); "sc_clockwork reset".postln });
			~lastReset = msg[1];
		}, '/neb/reset', recvPort: 3000);
		// File: a tap = the next machine; held 1 s = the next note set
		~lastFile = 0; ~filePress = 0; ~fileHeld = false; ~fileDown = false;
		~setMachine = { |i|
			~cMach = i % ~ckMachines.size;
			~mat = ~ckMachMat.(~mach.(), ~ctl[\window]);
			~ckBuild.();
			~makeVoices.();
			~sendMat.();
			("sc_clockwork machine " ++ (~cMach + 1) ++ " " ++ ~mach.()[\name]).postln;
		};
		OSCdef(\neb_filestate, { |msg|
			var id;
			if((msg[1] > 0.5) and: { ~lastFile < 0.5 } and: { ~settled.() }, {
				~filePress = ~filePress + 1; id = ~filePress; ~fileHeld = false; ~fileDown = true;
				SystemClock.sched(1.0, {
					if(~fileDown and: { ~filePress == id }, {
						~fileHeld = true;
						~cSet = (~cSet + 1) % ~ckSets.size; ~ckBuild.();
						("sc_clockwork note set " ++ (~cSet + 1) ++ " " ++ ~ckSets[~cSet][0]).postln;
					});
					nil
				});
			});
			if((msg[1] < 0.5) and: { ~lastFile > 0.5 } and: { ~fileDown }, {
				~fileDown = false;
				if(~fileHeld.not, { ~setMachine.(~cMach + 1) });
			});
			~lastFile = msg[1];
		}, '/neb/filestate', recvPort: 3000);
		"22_sc_clockwork running".postln;
	});
});
