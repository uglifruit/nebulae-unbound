/*
24_sc_steamworks: a steampunk clockwork machine. Nothing tuned, nothing that rings: only metal parts striking,
scraping and clattering, driven by one shaft. The owner's ask (2026-12-28, after Clockwork's clocks and clatter):
"all clunks / scrapes / mechanical ticks... a steampunk clockwork machine... metallic, but not tuned", to sit
alongside Clockwork. MIT.

How it works. Twelve parts (an escapement's pallets, gear teeth, pawls, an iron crank, levers, cam followers, an anvil
hammer, chains, valve tappets, latches, loose bolts) are each rendered at load in eight variants: a short contact
pulse into sixteen inharmonic, quickly damped modes of the part and its frame (~swParts). Every hit plays one variant
at random, a little faster or slower, a little softer or harder, so no two are alike and none has a pitch. One shaft
turns with a flywheel's inertia; ten stations hang off it through gears (~swMachines: hits a turn, a pattern of up to
16 steps, a follow-up part such as a lever's drop), all locked to the shaft's angle, so the machine's rhythm repeats
every few turns, as a machine's does. Everything runs in one synth (sample-exact, no OSC per hit).

  Speed (encoder)  the engine's speed (the flywheel takes a moment to follow; fully anticlockwise = stopped)
  Pitch + V/oct    the parts' size (the click = as built; 1V/oct up = half the size, twice as fast a ring)
  Start            the gearbox, three gears: even (every ratio a power of two) / as built / odd (polyrhythms)
  Size             the housing: close and dry -> a great iron engine house
  Density          how many of the ten mechanisms are engaged (2 -> 10)
  Overlap          wear: precise -> worn (sloppy timing, missed teeth, bounces, loose bolts rattling)
  Window           metal: brass -> steel -> cast iron
  Blend            friction: oiled -> scraping and grinding (slides, gear mesh, the brake)
  File             tap = the next machine (clockwork, steam engine, trip hammer, loom, difference engine,
                   automaton); held 1 s = the previous one
  Record           new cam patterns (any change of the latch, or a gate on its jack)
  Freeze           lit = the brake: it scrapes to a stop; off = it spins back up
  Reset            the clutch: every wheel back in step, with a slam (a clock into the jack keeps it in step)
  Source           lit = the steam valve open: chuffs on the piston strokes, leaks, and more drive
  alt (hold Source), each 0 = default: Start = cam slip (the patterns drift, a step now and then), Blend = steam
    pressure; alt Speed = input gain (the module's own)
*/
~neb = ();
~neb.name = \sc_steamworks;
// the raw controls the engine synth holds (tools/sc_osc_tests.py reads them back)
~neb.controls = [\blend, \overlap, \window, \size];

~ctl = IdentityDictionary[\speed -> 0.5, \pitch -> 0.6, \start -> 0.5, \size -> 0.25, \density -> 0.6, \overlap -> 0.15,
	\window -> 0.4, \blend -> 0.3, \start_alt -> 0, \blend_alt -> 0];
~swTurns = 64;            // the shaft's angle wraps here (every ratio x 64 is a multiple of 16: patterns stay in step)
~swSt = 10;               // stations
~swSteps = 16;            // pattern steps per station (a station uses its first nl, nl = 1, 2, 4, 8 or 16)

// ---- small helpers (sclang only: tools/sc_steamworks_tests.py logic) -----------------------------------------------
~swHash = { |i, k = 0| var x = sin((i * 12.9898) + (k * 78.233)) * 43758.5453; x - x.floor };     // 0 .. 1
~swSpeed = { |v| if(v < 0.02, { 0 }, { 0.07 * (45 ** v.clip(0, 1)) }) };    // shaft turns a second (noon: 0.47)
~swScale = { |p| (2 ** ((p - 0.6) * 5)).clip(0.25, 4) };                    // the parts' rate: 1V/oct = x2
~swCount = { |d| (2 + (d.clip(0, 1) * 8)).round.asInteger };                // stations engaged
~swGear = { |st| (st.clip(0, 1) * 2.999).floor.asInteger };                  // 0 even, 1 as built, 2 odd
~swOdd = [1.5, 1.25, 0.75, 1.75, 1.5, 0.75, 1.25, 1.5, 1.75, 0.75];
// a station's hits a turn in gear g (always a multiple of 1/4, at least 1/4)
~swGearN = { |n, i, g|
	case
	{ g == 0 } { (2 ** log2(n).round).max(0.25) }
	{ g == 1 } { n }
	{ true } { ((n * ~swOdd[i] * 4).round / 4).max(0.25) }
};

// ---- the parts ------------------------------------------------------------------------------------------------------
// [name, metal modes' band (Hz), their T60 at the band's foot and the shortest, the frame's band, its T60, the
// contact's width (s: wider = duller), grit (noise in the contact), the frame's share, impacts (a chain's links), gap]
~swParts = [
	[\tick, [2200, 11000], [0.009, 0.002], [500, 1400], 0.012, 0.00006, 0.5, 0.5, 1, 0],       // escape wheel on a pallet
	[\tock, [1700, 9000], [0.011, 0.002], [380, 1100], 0.015, 0.0001, 0.4, 0.7, 1, 0],         // the other pallet
	[\tooth, [1200, 7500], [0.014, 0.003], [300, 900], 0.02, 0.00012, 0.3, 0.6, 1, 0],         // a brass tooth on a pinion
	[\pawl, [3000, 14000], [0.006, 0.0015], [900, 2500], 0.006, 0.00006, 0.6, 0.3, 1, 0],      // a thin steel click
	[\clunk, [250, 2400], [0.05, 0.012], [100, 260], 0.07, 0.0012, 0.2, 1.5, 2, 0.006],         // the iron crank and rod
	[\lever, [600, 6000], [0.02, 0.004], [200, 600], 0.03, 0.0003, 0.3, 1, 1, 0],              // a lever dropping
	[\thud, [150, 1100], [0.035, 0.01], [90, 220], 0.05, 0.003, 0.1, 1.5, 1, 0],               // a cam follower landing
	[\hammer, [300, 5000], [0.08, 0.012], [110, 300], 0.09, 0.0006, 0.3, 1.2, 2, 0.004],        // a hammer on an anvil
	[\chain, [1800, 9000], [0.008, 0.002], [600, 1500], 0.01, 0.00008, 0.5, 0.4, 5, 0.011],    // a chain's links
	[\tappet, [900, 8000], [0.012, 0.0025], [250, 700], 0.025, 0.0002, 0.3, 0.9, 1, 0],        // a valve tappet
	[\latch, [2000, 12000], [0.01, 0.002], [150, 450], 0.04, 0.00008, 0.5, 1.1, 1, 0],         // a spring catch
	[\bolt, [2500, 10000], [0.006, 0.0015], [700, 1600], 0.008, 0.00006, 0.6, 0.4, 3, 0.014]   // a loose bolt
];
~swPartIx = IdentityDictionary.new;
~swParts.do { |p, i| ~swPartIx[p[0]] = i };
~swVars = 8;
~swHitDur = 0.14;
~swLen = { |sr| (~swHitDur * sr).round.asInteger };   // a variant's frames ...
~swSlot = { |sr| ~swLen.(sr) + 1024 };                // ... and its slot (the rest silent)
// part p, variant v: [freqs, T60s, amps] (twelve modes of the part, four of its frame), impact times and strengths;
// the same on every load
~swHitSpec = { |p, v|
	var sp = ~swParts[p], mb = sp[1], md = sp[2], bb = sp[3], u = { |k, s| ~swHash.(k + (p * 40), s + (v * 17)) }, f, d, a, it, ia, t = 0;
	f = Array.fill(16, { |k| if(k < 12, { mb[0] * ((mb[1] / mb[0]) ** u.(k, 600)) }, { bb[0] * ((bb[1] / bb[0]) ** u.(k, 600)) }) });
	d = f.collect { |fr, k| if(k < 12, { (md[0] * ((mb[0] / fr) ** 0.7)).max(md[1]) }, { sp[4] * (0.7 + (0.6 * u.(k, 700))) }) };
	a = f.collect { |fr, k| (0.35 + (0.65 * u.(k + 3, 800))) * if(k < 12, { 1 }, { sp[7] }) };
	it = Array.fill(5, { |j| if(j == 0, { 0 }, { t = t + (sp[9] * (0.5 + u.(j, 900))); t }) });
	ia = Array.fill(5, { |j| if(j < sp[8], { (0.75 ** j) * (0.6 + (0.4 * u.(j, 950))) }, { 0 }) });
	[f, d, a, it, ia]
};
// the messages that render part p's variants into buf
~swHitMsgs = { |p, buf, sr| var part = ~swParts[p];
	~swVars.collect { |v| var sp = ~swHitSpec.(p, v);
		[\s_new, \sw_mkhit, -1, 0, 0, \buf, buf, \off, v * ~swSlot.(sr), \len, ~swLen.(sr), \cw, part[5], \grit, part[6],
			\freqs, sp[0], \decs, sp[1], \amps, sp[2], \itimes, sp[3], \iamps, sp[4]].asOSCArgArray }
};

// ---- the machines ---------------------------------------------------------------------------------------------------
// A station: [part, part B (a pattern's negative steps), follow-up part, hits a turn (as built), pattern steps nl,
// style, its argument, gain, the follow-up's gain, its delay (s), the parts' rate, pan, phase (of a hit)].
// Styles: \every (every hit, the first accented), \alt (A and B in turn: tick-tock, top and bottom dead centre),
// \acc (every hit, accents at random), \eu (arg hits spread evenly over nl), \sp (each step at chance arg), \burst
// (runs of hits: a carry cascading, a chain running out). Density engages them in order.
// level: the machine's (balanced by loudness); scrape: slide strokes a turn; chuff: piston strokes a turn (steam); grind:
// the gear mesh's share; scrF: the slides' metal
~swMachines = [
	(name: "clockwork", level: 2.7, scrape: 1, chuff: 1, grind: 0.3, scrF: 1400, st: [
		[\tick, \tock, nil, 8, 2, \alt, 0, 1.0, 0, 0, 1, 0, 0],               // the escapement
		[\tooth, \tooth, nil, 6, 8, \acc, 0, 0.5, 0, 0, 0.8, -0.4, 0.25],     // the great wheel
		[\pawl, \pawl, \pawl, 4, 4, \every, 0, 0.45, 0.35, 0.005, 1.2, 0.5, 0.5],   // the click spring, and its drop
		[\lever, \lever, \thud, 1, 4, \eu, 3, 0.7, 0.6, 0.04, 1, -0.2, 0.1],   // a lever, and where it lands
		[\tooth, \tooth, nil, 15, 16, \acc, 0, 0.3, 0, 0, 1.3, 0.3, 0],       // the third wheel
		[\latch, \latch, nil, 0.5, 2, \every, 0, 0.7, 0, 0, 1, -0.6, 0.6],    // the detent
		[\pawl, \pawl, nil, 2, 8, \eu, 5, 0.4, 0, 0, 0.8, 0.6, 0.3],          // the motion work
		[\tooth, \tooth, nil, 24, 16, \sp, 0.5, 0.2, 0, 0, 1.6, 0, 0.5],      // the fourth wheel
		[\chain, \chain, \lever, 0.25, 1, \every, 0, 0.6, 0.5, 0.18, 1, 0.4, 0.7],  // the rack falls, the lever stops it
		[\latch, \lever, \thud, 0.25, 4, \eu, 1, 0.8, 0.7, 0.25, 0.9, -0.3, 0.9]    // warning, let-off
	]),
	(name: "steam engine", level: 1.0, scrape: 2, chuff: 4, grind: 0.6, scrF: 700, st: [
		[\clunk, \thud, \bolt, 2, 2, \alt, 0, 1.0, 0.3, 0.012, 1, 0, 0],      // the crank, top and bottom; the rod's slack
		[\tappet, \tappet, nil, 4, 4, \acc, 0, 0.6, 0, 0, 1, 0.4, 0.125],     // the valve tappets
		[\lever, \lever, \bolt, 2, 2, \every, 0, 0.5, 0.3, 0.008, 0.9, -0.4, 0.25],   // the crosshead's knock
		[\tooth, \tooth, nil, 9, 8, \acc, 0, 0.35, 0, 0, 0.85, 0.3, 0],       // the gear drive
		[\pawl, \pawl, nil, 12, 16, \sp, 0.4, 0.3, 0, 0, 1.2, -0.6, 0],       // the governor's ratchet
		[\thud, \thud, nil, 1, 1, \every, 0, 0.7, 0, 0, 0.8, 0, 0.5],         // the eccentric
		[\tappet, \tappet, \thud, 0.5, 2, \every, 0, 0.6, 0.5, 0.03, 1.2, 0.6, 0.3],  // the feed pump
		[\chain, \chain, nil, 6, 8, \eu, 5, 0.3, 0, 0, 1, -0.3, 0.1],         // the chain drive
		[\latch, \latch, nil, 0.25, 4, \eu, 1, 0.6, 0, 0, 0.8, 0.5, 0.8],     // the lubricator's ratchet
		[\tick, \tock, nil, 16, 2, \alt, 0, 0.2, 0, 0, 1.4, -0.5, 0]          // the governor's linkage
	]),
	(name: "trip hammer", level: 1.8, scrape: 1, chuff: 2, grind: 0.5, scrF: 500, st: [
		[\hammer, \hammer, \hammer, 1, 4, \eu, 3, 1.0, 0.25, 0.07, 1, 0, 0],  // the hammer, and its bounce
		[\lever, \lever, \thud, 1, 4, \eu, 3, 0.5, 0.5, 0.03, 1, -0.3, 0.55], // the cam lifts the helve
		[\pawl, \pawl, nil, 6, 8, \every, 0, 0.4, 0, 0, 1, 0.5, 0],           // the feed ratchet
		[\chain, \chain, \chain, 3, 8, \burst, 0, 0.4, 0.3, 0.02, 1, -0.6, 0.2],    // the hoist chain
		[\clunk, \thud, nil, 2, 2, \alt, 0, 0.6, 0, 0, 0.9, 0.2, 0.25],       // the waterwheel's shaft
		[\tooth, \tooth, nil, 7, 8, \acc, 0, 0.35, 0, 0, 0.7, 0.4, 0],        // the gears
		[\latch, \latch, nil, 0.5, 2, \every, 0, 0.6, 0, 0, 1, -0.5, 0.75],   // the tongs' latch
		[\hammer, \hammer, nil, 2, 8, \eu, 3, 0.4, 0, 0, 1.6, 0.6, 0.5],      // a small hammer
		[\bolt, \bolt, nil, 12, 16, \sp, 0.4, 0.25, 0, 0, 1, 0, 0],           // things rattling on the bench
		[\tappet, \tappet, nil, 4, 16, \eu, 7, 0.3, 0, 0, 0.9, -0.2, 0.4]     // the bellows' valve
	]),
	(name: "loom", level: 1.4, scrape: 2, chuff: 2, grind: 0.3, scrF: 1100, st: [
		[\clunk, \clunk, \thud, 2, 2, \every, 0, 0.8, 0.6, 0.06, 1.2, 0, 0],  // the picking stick, the shuttle landing
		[\thud, \thud, nil, 2, 2, \every, 0, 0.7, 0, 0, 0.9, 0, 0.5],         // the beater
		[\tappet, \lever, nil, 4, 2, \alt, 0, 0.5, 0, 0, 1, 0.4, 0.25],       // the heddles
		[\pawl, \pawl, nil, 8, 8, \every, 0, 0.35, 0, 0, 1.1, -0.5, 0],       // the take-up ratchet
		[\latch, \latch, nil, 4, 16, \eu, 6, 0.45, 0, 0, 1, 0.5, 0.125],      // the dobby's pegs
		[\bolt, \chain, nil, 8, 16, \sp, 0.5, 0.25, 0, 0, 1, -0.3, 0],        // the heddles rattling
		[\tooth, \tooth, nil, 6, 8, \acc, 0, 0.3, 0, 0, 0.9, 0.3, 0],         // the gears
		[\lever, \lever, \thud, 1, 2, \every, 0, 0.5, 0.4, 0.05, 1, -0.6, 0.75],  // the treadle
		[\tick, \tock, nil, 4, 2, \alt, 0, 0.3, 0, 0, 1.3, 0.6, 0.4],         // the pick counter
		[\chain, \chain, nil, 0.5, 4, \eu, 1, 0.4, 0, 0, 1, 0, 0.9]           // the warp's let-off chain
	]),
	(name: "difference engine", level: 4.0, scrape: 0.5, chuff: 1, grind: 0.2, scrF: 1600, st: [
		[\tooth, \tooth, nil, 10, 16, \burst, 0, 0.6, 0, 0, 1.2, -0.3, 0],    // the figure wheels
		[\lever, \lever, \latch, 2, 8, \eu, 3, 0.6, 0.5, 0.025, 1, 0.3, 0.5], // the carry levers
		[\clunk, \clunk, nil, 1, 1, \every, 0, 0.7, 0, 0, 1.1, 0, 0],         // the main crank
		[\latch, \latch, nil, 1, 2, \every, 0, 0.5, 0, 0, 1, 0.5, 0.25],      // the locking detents
		[\tooth, \tooth, nil, 20, 16, \burst, 0, 0.35, 0, 0, 1.5, 0.5, 0.1],  // the sector gears
		[\tick, \tock, nil, 4, 2, \alt, 0, 0.4, 0, 0, 1.6, -0.5, 0.125],      // the warning
		[\pawl, \pawl, \pawl, 4, 8, \eu, 5, 0.4, 0.3, 0.004, 1.1, -0.6, 0.6], // the ratchets
		[\hammer, \hammer, nil, 0.25, 1, \every, 0, 0.5, 0, 0, 1.8, 0.6, 0.6],    // the printing hammer
		[\tappet, \tappet, nil, 8, 16, \sp, 0.35, 0.3, 0, 0, 1.3, 0.2, 0.3],  // the adding pins
		[\chain, \chain, nil, 1, 4, \eu, 1, 0.35, 0, 0, 1.2, -0.2, 0.8]       // the carriage
	]),
	(name: "automaton", level: 1.8, scrape: 1.5, chuff: 3, grind: 0.4, scrF: 1000, st: [
		[\thud, \lever, nil, 1.5, 16, \sp, 0.6, 0.8, 0, 0, 1, -0.2, 0],       // the cam followers
		[\latch, \latch, \pawl, 1.25, 8, \eu, 3, 0.6, 0.5, 0.06, 1, 0.4, 0.3],    // springs let go
		[\tick, \tock, nil, 6, 2, \alt, 0, 0.5, 0, 0, 1.2, 0, 0],             // the escapement
		[\tooth, \tooth, nil, 5.25, 8, \acc, 0, 0.4, 0, 0, 1, 0.3, 0.2],      // odd gears
		[\lever, \lever, \thud, 0.75, 4, \eu, 3, 0.6, 0.5, 0.09, 0.9, -0.5, 0.5], // an arm's lever
		[\chain, \bolt, nil, 3.5, 16, \burst, 0, 0.35, 0, 0, 1, 0.6, 0.1],    // a chain
		[\pawl, \pawl, nil, 7, 16, \sp, 0.45, 0.3, 0, 0, 1.3, -0.6, 0],       // ratchets
		[\clunk, \thud, nil, 0.5, 2, \alt, 0, 0.7, 0, 0, 1.1, 0.2, 0.7],      // the crank
		[\tappet, \tappet, nil, 2.75, 16, \sp, 0.5, 0.3, 0, 0, 1.1, 0, 0.4],  // the tappets
		[\hammer, \hammer, nil, 0.25, 2, \every, 0, 0.45, 0, 0, 1.4, -0.3, 0.9]   // a striker
	])
];

// a station's pattern: 16 values (its first nl used; 0 = no hit, > 0 = part A at that strength, < 0 = part B)
~swPattern = { |st, seed, i|
	var nl = st[4], sty = st[5], ag = st[6], h = { |k, s| ~swHash.(k + (i * 31), s + (seed * 7)) }, rot, v;
	v = case
	{ sty == \every } { nl.collect { |k| if(k == 0, { 1 }, { 0.6 + (0.25 * h.(k, 1)) }) } }
	{ sty == \alt } { nl.collect { |k| if(k.even, { 1 }, { -0.85 }) } }
	{ sty == \acc } { nl.collect { |k| if(h.(k, 2) > 0.7, { 1 }, { 0.45 + (0.25 * h.(k, 3)) }) } }
	{ sty == \eu } { rot = (h.(0, 4) * nl).floor;
		nl.collect { |k| var kk = (k + rot) % nl; if(((kk * ag) % nl) < ag, { 0.7 + (0.3 * h.(k, 5)) }, { 0 }) } }
	{ sty == \sp } { nl.collect { |k| if(h.(k, 6) < ag, { 0.5 + (0.5 * h.(k, 7)) }, { 0 }) } }
	{ sty == \burst } { var a = (h.(0, 8) * nl).floor, n = 3 + (h.(1, 9) * (nl / 3)).floor, b = (a + (nl / 2) + (h.(2, 10) * 3).floor) % nl;
		nl.collect { |k| var d1 = (k - a) % nl, d2 = (k - b) % nl;
			if((d1 < n) or: { d2 < (n / 2).ceil }, { (0.9 - (0.08 * d1.min(d2)) + (0.1 * h.(k, 11))).clip(0.3, 1) }, { 0 }) } }
	{ true } { [1] ++ (0 ! (nl - 1)) };
	if(v.every { |x| x == 0 }, { v[0] = 0.8 });
	v ++ (0 ! (~swSteps - nl))
};
// every station's pattern, flat (the mask buffer's 160 values)
~swMasks = { |mach, seed| mach[\st].collect { |st, i| ~swPattern.(st, seed, i) }.flat };
// the engine's per-station arrays for machine mach in gear g
~swArrays = { |mach, g|
	var st = mach[\st], ix = { |s| ~swPartIx[s] };
	[\pa, st.collect { |s| ix.(s[0]) }, \pb, st.collect { |s| ix.(s[1] ? s[0]) }, \pf, st.collect { |s| ix.(s[2] ? s[0]) },
		\nn, st.collect { |s, i| ~swGearN.(s[3], i, g) }, \ll, st.collect { |s| s[4] }, \gg, st.collect { |s| s[7] },
		\gf, st.collect { |s| if(s[2].isNil, { 0 }, { s[8] }) }, \df, st.collect { |s| s[9] }, \rr, st.collect { |s| s[10] },
		\pn, st.collect { |s| s[11] }, \phs, st.collect { |s| s[12] }]
};

// ---- the synths -----------------------------------------------------------------------------------------------------
~neb.defs = [
	// one variant of a part: up to five contacts (raised-cosine pulses, area 1 each before their strengths) with a
	// little grit, into sixteen modes; recorded into its slot (silent from len - 128 on), freed after len + 256 frames
	SynthDef(\sw_mkhit, { |buf = 0, off = 0, len = 6720, cw = 0.0001, grit = 0.3|
		var sr = SampleRate.ir, fr = \freqs.kr(1000 ! 16), dc = \decs.kr(0.01 ! 16), am = \amps.kr(0 ! 16);
		var it = \itimes.kr(0 ! 5), ia = \iamps.kr(#[1, 0, 0, 0, 0]), exc, sig;
		exc = it.collect { |t, j| EnvGen.ar(Env([0, 0, 1, 0], [t, cw * 0.5, cw * 0.5], \sin)) * ia[j] }.sum * (2 / (cw * sr));
		exc = exc + (Decay2.ar(exc, 0.00002, 0.0004) * WhiteNoise.ar * grit * 0.5);
		sig = Ringz.ar(exc, fr.min(sr * 0.45), dc, am).sum * (Sweep.ar(0, sr) < (len - 128));
		RecordBuf.ar(sig, buf, off, loop: 0);
		Line.kr(0, 0, (len + 256) / sr, doneAction: 2);
	}),
	// the machine. buf = the parts (part p, variant v at ((p x nvar) + v) x slot); mbuf = the stations' patterns
	SynthDef(\sw_engine, { |out = 0, buf = 0, mbuf = 0, slot = 7744, len = 6720, nvar = 8, rt = 0, run = 1, steam = 0,
		press = 0, pscale = 1, window = 0.4, size = 0.25, blend = 0.3, overlap = 0.15, non = 6, t_reset = 0,
		t_one = 0, onePart = 4, oneRate = 1, onePan = 0, level = 1, scrape = 1, chuff = 2, grind = 0.5, scrF = 900|
		var pa = \pa.kr(0 ! 10), pb = \pb.kr(0 ! 10), pf = \pf.kr(0 ! 10), nn = \nn.kr(1 ! 10), ll = \ll.kr(1 ! 10);
		var gg = \gg.kr(0 ! 10), gf = \gf.kr(0 ! 10), df = \df.kr(0 ! 10), rr = \rr.kr(1 ! 10), pn = \pn.kr(0 ! 10), phs = \phs.kr(0 ! 10);
		var sr = SampleRate.ir, stm = Lag.kr(steam, 0.5), prs = Lag.kr(press.clip(0, 1), 0.2), wr = Lag.kr(overlap.clip(0, 1), 0.1);
		var mt = Lag.kr(window.clip(0, 1), 0.1), sc = Lag.kr(pscale, 0.05), bl = Lag.kr(blend.clip(0, 1), 0.1), rm = Lag.kr(size.clip(0, 1), 0.2);
		var r, re, ang, imp, play, sig = 0, xr, sv, spd, brake, inten, exc, scr, grd, cp, chEnv, steamS, mono, hs;
		// the shaft: the flywheel follows the speed (steam pushes); the brake stops it in about half a second. The
		// gears are worked out once a block (1.3 ms: CPU; a hit lands up to that late, far inside a machine's slop);
		// the hits themselves play sample-exact from the block after
		r = LagUD.kr(rt * run * (1 + (stm * (0.25 + (0.35 * prs)))), 1.8, Select.kr(run, [0.5, 2.2]));
		re = (r - 0.012).max(0);
		ang = Phasor.kr(t_reset, re / ControlRate.ir, 0, ~swTurns);
		imp = (0.5 + (0.5 * (re / 0.47).clip(0, 1.6).sqrt)) * (1 + (0.3 * stm));     // faster = harder
		// one hit: xk (control rate) is non-zero for one block (its strength; negative = part B). Everything about
		// the hit is chosen at control rate in that block (a variant at random, its rate and strength a little off) and
		// PlayBuf starts it two blocks on (2.7 ms), when those values and the gate have settled (a control value
		// reaches audio rate ramped across the block after it changes; the envelope reaches 1 a block after its trigger;
		// PlayBuf reads its start once, at the trigger), so the hit's click comes through whole; the gate closes as the
		// variant ends (before the next one's slot)
		play = { |xk, a, b, prate|
			var on = xk.abs > 0, isB = Latch.kr(xk < 0, on), g = Latch.kr(xk.abs * TRand.kr(0.75, 1.05, on), on);
			var rate = sc * prate * TRand.kr(0.94, 1.06, on), v = TRand.kr(0, nvar - 0.01, on).floor;
			var start = ((((isB * b) + ((1 - isB) * a)) * nvar) + v) * slot;
			var env = EnvGen.kr(Env([0, 1, 1, 0], [0, (len / (sr * rate)) + (2 * ControlDur.ir), 0.003]), on);
			PlayBuf.ar(1, buf, rate, Delay1.kr(Delay1.kr(on)), start, 0) * (g * env)
		};
		~swSt.do { |i|
			var c = ((ang * nn[i]) + phs[i]).floor, ch = HPZ1.kr(c).abs > 0, nl = ll[i], idx = c - (nl * (c / nl).floor);
			var m = BufRd.kr(1, mbuf, (i * ~swSteps) + idx, 0, 1), x = ch * m * (non > i) * imp * gg[i], rn = TRand.kr(0, 1, x.abs > 0);
			var x2 = DelayN.kr(x * (rn > (0.22 * wr)), 0.02, (rn * 7).frac * 0.014 * wr);                  // a missed tooth; slop
			var xb = DelayN.kr(x2 * ((rn * 13).frac < (0.6 * wr)), 0.05, 0.012 + (0.02 * (rn * 29).frac)) * 0.4;   // a bounce
			var xf = DelayN.kr(x2, 0.3, df[i]) * (gf[i] / gg[i].max(0.01));                                  // the follow-up
			sig = sig + Pan2.ar(play.(x2 + xb, pa[i], pb[i], rr[i]) + play.(xf, pf[i], pf[i], rr[i]), pn[i]);
		};
		// wear: loose bolts and chains rattling while it runs
		xr = Dust.kr(wr * (re * 40).min(30)) * wr * 0.6 * imp;
		xr = xr * ((TRand.kr(0, 1, xr) > 0.5) * 2 - 1);
		sig = sig + Pan2.ar(play.(xr, ~swPartIx[\bolt], ~swPartIx[\chain], 1), LFNoise1.kr(0.7) * 0.7);
		// one-shots from sclang (the clutch, the brake's catch, a gear change, the steam valve, a new machine)
		sig = sig + Pan2.ar(play.(t_one, onePart, onePart, oneRate), onePan);
		// friction (Blend): the slides' strokes (stick-slip through the slide's metal, never still long enough to
		// sing), the gear mesh's grind, the brake
		sv = sin(ang * scrape * pi).abs;
		spd = (re / 0.47).clip(0, 2);
		brake = (Slope.kr(r).neg.max(0) * 1.5).clip(0, 3) * (1 - run);
		inten = ((sv.squared * spd.sqrt) + (brake * 0.8)) * (bl ** 1.3);
		exc = Dust.ar(120 + (2600 * inten.min(1.5))) * (0.4 + (0.6 * LFNoise1.ar(40).abs)) + (WhiteNoise.ar * 0.03);
		scr = Ringz.ar(exc * inten, scrF * sc * [1, 1.37, 1.93, 2.61, 3.12, 4.07, 5.33, 6.8] * (1 + (LFNoise1.kr(3 ! 8) * 0.04)),
			[0.009, 0.008, 0.007, 0.006, 0.005, 0.004, 0.0035, 0.003]).sum * 0.03;
		grd = Ringz.ar(Dust.ar(900 * spd.sqrt) * spd.min(1.5), [380, 610, 990, 1540] * sc, 0.003).sum * grind * (bl ** 1.3) * 0.06;
		sig = sig + Pan2.ar(scr, LFNoise1.kr(0.3) * 0.4) + (grd ! 2);
		// steam (Source): a chuff on every piston stroke, a leak's hiss
		cp = (ang * chuff).frac;
		chEnv = exp(cp.neg * 9) * (re > 0.02) * (0.4 + spd.min(1.5));
		steamS = (BPF.ar(WhiteNoise.ar, 900, 1.4) * chEnv * 0.5) + (LPF.ar(WhiteNoise.ar, 300) * chEnv * 0.9)
			+ (HPF.ar(WhiteNoise.ar, 3000) * LFNoise1.kr(6).range(0.2, 1) * 0.05);
		sig = sig + (Pan2.ar(steamS, LFNoise1.kr(0.2) * 0.3) * stm * (0.4 + (0.8 * prs)) * 0.8);
		// the metal (Window): brass warm, steel bright, cast iron dark and heavy
		hs = ((mt < 0.5) * (-4 + (12 * mt))) + ((mt >= 0.5) * (2 - (28 * (mt - 0.5))));
		sig = BHiShelf.ar(BLowShelf.ar(sig, 250, 1, (mt - 0.5).max(0) * 10), 3500, 1, hs);
		sig = (HPF.ar(sig, 50) * 1.4).tanh;
		// the housing (Size): its broad resonances and its reverberation
		mono = (sig[0] + sig[1]) * 0.5;
		sig = sig + (Resonz.ar(mono, [190, 410, 770, 1330, 2250] * (1.5 - (0.8 * rm)), 0.35).sum * 0.6 * rm);
		sig = FreeVerb2.ar(sig[0], sig[1], 0.05 + (0.45 * rm), 0.3 + (0.6 * rm), 0.45);
		Out.ar(out, Limiter.ar(LeakDC.ar(sig * level), 0.95, 0.005));
	})
];

// ---- live -----------------------------------------------------------------------------------------------------------
if(~nrtTest.isNil, {
	s.waitForBoot({
		var t0, sr = s.sampleRate ? 48000, nP = ~swParts.size, tmp;
		~neb.defs.do(_.add);
		s.sync;
		// the parts: each rendered into its own buffer, normalised, copied into one
		~hitBuf = Buffer.alloc(s, ~swSlot.(sr) * ~swVars * nP);
		~maskBuf = Buffer.alloc(s, ~swSt * ~swSteps);
		tmp = nP.collect { Buffer.alloc(s, ~swSlot.(sr) * ~swVars) };
		s.sync;
		nP.do { |p| ~swHitMsgs.(p, tmp[p].bufnum, sr).do { |m| s.listSendMsg(m) }; if((p % 4) == 3, { 0.05.wait }) };
		(~swHitDur + 0.15).wait;
		s.sync;
		tmp.do { |b| s.listSendMsg([\b_gen, b.bufnum, \normalize, 0.9]) };
		s.sync;
		tmp.do { |b, p| s.listSendMsg([\b_gen, ~hitBuf.bufnum, \copy, p * ~swVars * ~swSlot.(sr), b.bufnum, 0, ~swVars * ~swSlot.(sr)]) };
		s.sync;
		tmp.do(_.free);
		~sw = (mach: 0, gear: ~swGear.(~ctl[\start]), seed: 1, braking: false, steam: false);
		~mask = ~swMasks.(~swMachines[0], ~sw[\seed]);
		~maskBuf.setn(0, ~mask);
		s.sync;
		~eng = Synth(\sw_engine, [\buf, ~hitBuf, \mbuf, ~maskBuf, \slot, ~swSlot.(sr), \len, ~swLen.(sr), \nvar, ~swVars,
			\rt, ~swSpeed.(~ctl[\speed]), \pscale, ~swScale.(~ctl[\pitch]), \window, ~ctl[\window], \size, ~ctl[\size],
			\blend, ~ctl[\blend], \overlap, ~ctl[\overlap], \non, ~swCount.(~ctl[\density])]);
		~nebSynth = ~eng;
		t0 = Main.elapsedTime;
		~settled = { Main.elapsedTime - t0 > 1.0 };        // edges in the first second after load are ignored
		~one = { |part, amp = 1, rate = 1, pan = 0, dt = 0| var go = { ~eng.set(\onePart, ~swPartIx[part], \oneRate, rate, \onePan, pan, \t_one, amp) };
			if(dt > 0, { SystemClock.sched(dt, { go.(); nil }) }, go) };
		~sendMachine = { var m = ~swMachines[~sw[\mach]];
			~eng.set(*(~swArrays.(m, ~sw[\gear]) ++ [\scrape, m[\scrape], \chuff, m[\chuff], \grind, m[\grind], \scrF, m[\scrF],
				\level, m[\level]]));
		};
		~newMasks = { ~mask = ~swMasks.(~swMachines[~sw[\mach]], ~sw[\seed]); ~maskBuf.setn(0, ~mask) };
		~setMachine = { |i|
			~sw[\mach] = i % ~swMachines.size;
			~newMasks.(); ~sendMachine.();
			~one.(\clunk, 1, 0.8); ~one.(\latch, 0.7, 1, 0.3, 0.05);
			("sc_steamworks machine " ++ (~sw[\mach] + 1) ++ " " ++ ~swMachines[~sw[\mach]][\name]).postln;
		};
		~sendMachine.();
		("sc_steamworks machine 1 " ++ ~swMachines[0][\name]).postln;

		// ---- knobs --------------------------------------------------------------------------------------------------
		OSCdef(\neb_speed, { |msg| ~ctl[\speed] = msg[1]; ~eng.set(\rt, ~swSpeed.(msg[1])) }, '/neb/speed', recvPort: 3000);
		OSCdef(\neb_pitch, { |msg| ~ctl[\pitch] = msg[1]; ~eng.set(\pscale, ~swScale.(msg[1])) }, '/neb/pitch', recvPort: 3000);
		OSCdef(\neb_start, { |msg| var g = ~swGear.(msg[1]);
			~ctl[\start] = msg[1];
			if(g != ~sw[\gear], { ~sw[\gear] = g; ~sendMachine.(); ~one.(\clunk, 0.7, 1.3, -0.2); ~one.(\pawl, 0.6, 1, 0.2, 0.03);
				("sc_steamworks gear " ++ (g + 1)).postln });
		}, '/neb/start', recvPort: 3000);
		[\size, \blend, \overlap, \window].do { |n|
			OSCdef(("neb_" ++ n).asSymbol, { |msg| ~ctl[n] = msg[1]; ~eng.set(n, msg[1]) }, ("/neb/" ++ n).asSymbol, recvPort: 3000);
		};
		OSCdef(\neb_density, { |msg| ~ctl[\density] = msg[1]; ~eng.set(\non, ~swCount.(msg[1])) }, '/neb/density', recvPort: 3000);
		OSCdef(\neb_blend_alt, { |msg| ~ctl[\blend_alt] = msg[1]; ~eng.set(\press, msg[1]) }, '/neb/blend_alt', recvPort: 3000);
		OSCdef(\neb_start_alt, { |msg| ~ctl[\start_alt] = msg[1] }, '/neb/start_alt', recvPort: 3000);
		// cam slip (alt Start): now and then one step of an engaged station's pattern comes or goes
		~slipper = Routine({ loop {
			var a = ~ctl[\start_alt], n = ~swCount.(~ctl[\density]), i, st, k, b;
			if((a > 0.02) and: { ~swSpeed.(~ctl[\speed]) > 0 } and: { ~sw[\braking].not } and: { 1.0.rand < (a * 0.8) }, {
				i = n.rand; st = ~swMachines[~sw[\mach]][\st][i]; k = st[4].rand; b = i * ~swSteps;
				~mask[b + k] = if(~mask[b + k] == 0, { 0.5 + 0.4.rand }, { 0 });
				if((0 .. st[4] - 1).every { |j| ~mask[b + j] == 0 }, { ~mask[b] = 0.8 });
				~maskBuf.set(b + k, ~mask[b + k], b, ~mask[b]);
			});
			0.5.wait;
		} }).play(SystemClock);

		// ---- buttons ------------------------------------------------------------------------------------------------
		// Record (button or jack): any change of its latch = new cam patterns
		~lastRec = nil;
		OSCdef(\neb_record, { |msg|
			var v = msg[1] > 0.5;
			if(~lastRec.notNil and: { v != ~lastRec } and: { ~settled.() }, {
				~sw[\seed] = ~sw[\seed] + 1; ~newMasks.(); ~one.(\lever, 0.8, 1, 0.3);
				("sc_steamworks new patterns " ++ ~sw[\seed]).postln;
			});
			~lastRec = v;
		}, '/neb/record', recvPort: 3000);
		// Source: lit = the steam valve open
		OSCdef(\neb_source, { |msg|
			var v = msg[1] > 0.5;
			if(v != ~sw[\steam], {
				~sw[\steam] = v; ~eng.set(\steam, v.binaryValue); ~one.(\tappet, 0.8, 0.8, -0.3);
				("sc_steamworks steam " ++ ["off", "on"][v.binaryValue]).postln;
			});
		}, '/neb/source', recvPort: 3000);
		// Freeze: lit = the brake
		OSCdef(\neb_freeze, { |msg|
			var v = msg[1] > 0.5;
			if(v != ~sw[\braking], {
				~sw[\braking] = v; ~eng.set(\run, (1 - v.binaryValue)); ~one.(\latch, 0.9, 0.8, 0.2);
				("sc_steamworks brake " ++ ["off", "on"][v.binaryValue]).postln;
			});
		}, '/neb/freeze', recvPort: 3000);
		// Reset (button or jack): the clutch
		~lastReset = 0;
		OSCdef(\neb_reset, { |msg|
			if((msg[1] > 0.5) and: { ~lastReset < 0.5 } and: { ~settled.() }, { ~eng.set(\t_reset, 1); ~one.(\clunk, 1, 0.7);
				"sc_steamworks reset".postln });
			~lastReset = msg[1];
		}, '/neb/reset', recvPort: 3000);
		// File: a tap = the next machine; held 1 s = the previous one
		~lastFile = 0; ~filePress = 0; ~fileHeld = false; ~fileDown = false;
		OSCdef(\neb_filestate, { |msg|
			var id;
			if((msg[1] > 0.5) and: { ~lastFile < 0.5 } and: { ~settled.() }, {
				~filePress = ~filePress + 1; id = ~filePress; ~fileHeld = false; ~fileDown = true;
				SystemClock.sched(1.0, {
					if(~fileDown and: { ~filePress == id }, { ~fileHeld = true; ~setMachine.(~sw[\mach] - 1 + ~swMachines.size) });
					nil
				});
			});
			if((msg[1] < 0.5) and: { ~lastFile > 0.5 } and: { ~fileDown }, {
				~fileDown = false;
				if(~fileHeld.not, { ~setMachine.(~sw[\mach] + 1) });
			});
			~lastFile = msg[1];
		}, '/neb/filestate', recvPort: 3000);
		"24_sc_steamworks running".postln;
	});
});
