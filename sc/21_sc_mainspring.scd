/*
21_sc_mainspring: a clockwork music box that plays MIDI files. After the owner's brief MAINSPRING (2026-12-27; one
walk-through round: SuperCollider, raw Speed steps from firmware uf2_17, Record cycles the four transports, the
display stays patch-agnostic; docs/MAINSPRING.md). MIT.

A MIDI file is the pin pattern on the cylinder; you drive the mechanism and shape the tines. Files live in the
stick's midi/ folder (firmware uf2_17 copies it to the module; subfolders too, .mid / .midi). Type 0 and 1 files,
every track merged, tempo changes kept, the percussion channel (10) and program changes ignored. A note is a strike:
its length and note-off don't matter, each tine rings until its energy is gone, and a tine struck again while it
rings gets more energy (it never restarts). No files: a built-in study.

  Speed encoder   wind the mainspring (clockwise; anticlockwise lets it down), or turn the crank (Crank)
  Pitch + V/oct   tuning (click = as written), in semitones; playback speed never changes it
  Start           playback speed 0.1x -> 1x (noon, a small dead zone) -> 4x the file's tempo
  Size            rake: anticlockwise high -> low, noon together (dead zone), clockwise low -> high, up to 250 ms
  Density         mechanical instability: the cylinder's speed wanders, hesitates, strikes drift
  Overlap         tine ring: short muted plinks -> several seconds
  Window          material: wood -> kalimba -> music-box steel (0.4) -> glass -> bell -> heavy metal
  Blend           the mechanism's noises (ratchet, gears, governor fan, spring, scraping, the last click)
  Record          tap = next transport: Governed -> Ungoverned -> Crank -> Motor (loads in Governed)
  Source          lit = loop, unlit = play once (hold Source = the alt layer, as always)
  File            tap = the next MIDI file; held 1 s = the previous
  Reset           back to the start (the spring keeps its energy)
  Freeze          lit = paused: the cylinder stops where it is, the tines ring out, the spring keeps its energy
  alt (hold Source), each 0 = default: Pitch = tine tuning imperfection (each tine its own, repeatable, + slow
    drift), Start = inertia (light -> heavy), Size = rake irregularity (pins and tines that differ), Density = drift
    speed (slow -> fast), Overlap = sympathetic resonance, Window = inharmonicity, Blend = spring capacity
    (60 s -> 10 min of music at 1x); alt Speed = input gain (the module's own)
*/
~neb = ();
~neb.name = \sc_mainspring;
// the controls the output synth holds (tools/sc_osc_tests.py reads them back)
~neb.controls = [\blend];

~ctl = IdentityDictionary[\pitch -> 0.6, \start -> 0.5, \size -> 0.5, \density -> 0, \overlap -> 0.5,
	\window -> 0.4, \blend -> 0.25, \pitch_alt -> 0, \start_alt -> 0, \size_alt -> 0, \density_alt -> 0,
	\overlap_alt -> 0, \window_alt -> 0, \blend_alt -> 0];
~mspModes = [\governed, \ungoverned, \crank, \motor];
~mspWindSteps = 300;       // raw encoder steps from empty to fully wound
~mspClickSteps = 2;        // raw steps per ratchet click
~mspCrankStep = 0.0125;    // score seconds per raw step in Crank (times the Start speed)
~mspLatency = 0.05;        // strikes are sent this far ahead, with exact timestamps
~mspTickDt = 0.005;        // the mechanism's tick (200 Hz)
~mspMaxAwake = 14;         // tines ringing at once (CPU); past it the longest-silent fade out early

// ---- small helpers (sclang only: tools/sc_mainspring_tests.py logic) -----------------------------------------------
// a repeatable pseudo-random value in -1..1 for an integer (a pin's, a tine's own error)
~mspHash = { |i, k = 0| var x = sin((i * 12.9898) + (k * 78.233)) * 43758.5453; ((x - x.floor) * 2) - 1 };
// Start -> playback speed: 0.1x .. 1x (noon +- 0.03) .. 4x, logarithmic each side
~mspRate = { |st| var d = st - 0.5;
	if(d.abs < 0.03, { 1.0 }, { if(d > 0, { 4 ** ((d - 0.03) / 0.47) }, { 0.1 ** ((d.neg - 0.03) / 0.47) }) }) };
// Size -> rake -1 (high -> low) .. 0 (dead zone +- 0.04) .. 1 (low -> high)
~mspRakeAmt = { |sz| var d = sz - 0.5;
	if(d.abs < 0.04, { 0 }, { d.sign * ((d.abs - 0.04) / 0.46).clip(0, 1) }) };
// a strike's rake delay (s): its rank by pitch in a chord of g notes; i = the event (its pins' own irregularity)
~mspRakeOffset = { |rank, g, amt, irr, i|
	var frac, spread, off = 0;
	if(g > 1, {
		frac = rank / (g - 1);
		if(amt < 0, { frac = 1 - frac });
		spread = 0.25 * amt.abs;
		off = frac * spread;
		// irregularity: each pin early or late by up to 45 % of a step, and a ragged spread even with no rake
		off = off + (irr * (spread / (g - 1)) * 0.45 * ~mspHash.(i, 1));
		off = off + (irr * 0.014 * (~mspHash.(i, 2).abs));
	});
	off.max(0)
};
~mspDecayT = { |ov| ov.clip(0, 1).linexp(0, 1, 0.06, 8) };              // a C5 fundamental's ring (T60, s)
~mspCapacity = { |a| a.clip(0, 1).linexp(0, 1, 60, 600) };              // seconds of music at 1x per full wind
~mspTau = { |a| 0.03 + (4 * a.clip(0, 1).squared) };                    // inertia: the speed's time constant (s)
~mspTranspose = { |p| (p - 0.6) * 60 };                                 // semitones, 1V/oct
~mspCents = { |note| ~mspHash.(note, 7) * 35 };                          // a tine's own error at full imperfection
~mspPan = { |note, lo, hi| if(hi > lo, { ((note - lo) / (hi - lo)).linlin(0, 1, -0.55, 0.55) }, { 0 }) };

// ---- materials: [mode ratios, mode amplitudes, decay exponent of the higher modes, ring scale, hardness Hz] --------
~mspMats = [
	[[1, 3.99, 9.2, 15.6, 22.8, 31.0], [1, 0.4, 0.15, 0.06, 0.03, 0.015], 1.1, 0.35, 2500],           // soft wood
	[[1, 6.267, 17.55, 34.39, 56.84, 84.9], [1, 0.35, 0.12, 0.05, 0.02, 0.01], 0.7, 1.0, 5000],       // kalimba
	[[1, 4.95, 13.6, 26.7, 44.0, 65.8], [1, 0.5, 0.3, 0.15, 0.08, 0.05], 0.45, 1.2, 9000],            // music box
	[[1, 2.756, 5.404, 8.933, 13.34, 18.64], [1, 0.6, 0.4, 0.25, 0.15, 0.1], 0.3, 1.6, 14000],        // glass
	[[1, 0.5, 1.2, 1.5, 2.0, 2.66], [1, 0.55, 0.5, 0.3, 0.45, 0.25], 0.2, 2.0, 7000],                 // bell
	[[1, 1.59, 2.14, 2.3, 2.65, 2.92], [1, 0.8, 0.7, 0.6, 0.5, 0.45], 0.15, 2.5, 4000]                // heavy metal
];
~mspMatNames = ["wood", "kalimba", "music box", "glass", "bell", "heavy metal"];
~mspNyquist = 21600;       // modes above 0.45 x 48 kHz aren't struck
// each mode's ring (T60, s) for a C5 tine: Overlap's ring x the material's scale, the higher modes shorter
~mspDks = { |mat, ov| mat[0].collect { |r| (~mspDecayT.(ov) * mat[3] * ((1 / r) ** mat[2])).clip(0.005, 60) } };
// a strike's six mode values: amp x the mode's amplitude x the hardness roll-off (a softer strike is darker)
~mspWeights = { |note, amp, mat, transpose = 0|
	var f1 = (note + transpose).midicps, bright = mat[4] * (0.15 + (0.85 * amp.clip(0, 1).squared));
	mat[0].collect { |r, k| var f = f1 * r; if(f < ~mspNyquist, { (amp * mat[1][k]) / (1 + ((f / bright) ** 2)) }, { 0 }) }
};
// Window (+ alt Window = inharmonicity) -> [ratios, amps (normalised), alpha, ring scale, hardness, the longest
// mode's ring relative to the fundamental's]. Neighbouring materials crossfade: ratios in log, the rest linearly
~mspMaterial = { |w, inh = 0|
	var last = ~mspMats.size - 1, x = w.clip(0, 1) * last, i = x.floor.asInteger.min(last - 1), f = x - i;
	var a = ~mspMats[i], b = ~mspMats[i + 1], ratios, amps, alpha, dscale, hard, norm, longest;
	ratios = a[0].collect { |r, k| exp((log(r) * (1 - f)) + (log(b[0][k]) * f)) };
	amps = a[1].collect { |v, k| (v * (1 - f)) + (b[1][k] * f) };
	alpha = (a[2] * (1 - f)) + (b[2] * f);
	dscale = exp((log(a[3]) * (1 - f)) + (log(b[3]) * f));
	hard = exp((log(a[4]) * (1 - f)) + (log(b[4]) * f));
	ratios = ratios.collect { |r, k|
		if(k == 0, { r }, { (r ** (1 + (0.22 * inh.clip(0, 1)))) * (1 + (inh.clip(0, 1) * 0.07 * ~mspHash.(k, 11))) }) };
	norm = 1 / (amps.squared.sum.sqrt);
	longest = ratios.collect { |r| (1 / r) ** alpha }.maxItem.max(1);
	[ratios, amps * norm, alpha, dscale, hard, longest]
};

// ---- MIDI files -----------------------------------------------------------------------------------------------------
// the file's bytes as an Array of 0..255, or nil
~mspBytes = { |path|
	var f, a, n;
	if(File.exists(path).not, { nil }, {
		f = File.open(path, "rb");
		if(f.isOpen.not, { nil }, {
			n = f.length;
			a = Int8Array.newClear(n);
			f.read(a);
			f.close;
			a.collect { |x| x & 255 }
		})
	})
};
// a Standard MIDI File (type 0/1; type 2 is merged too) -> (times (s, sorted), notes, vels, length (s), format,
// tracks), or nil when it isn't one / has no notes. Every track merged; running status; note-on velocity 0 is a
// note-off (ignored: only strikes matter); channel 10 (percussion) ignored; tempo changes from any track; SMPTE
// time too; the same note at the same tick twice = one strike (the louder). At most 20000 notes
~mspParse = { |b|
	block { |done|
		var pos = 0, n = b.size, u8, u16, u32, vlq, hlen, fmt, ntrk, div, tempos = List.new, ons = List.new;
		var endTick = 0, toSecs, kept = List.new, times, notes, vels, endSec, last, len;
		u8 = { var v = if(pos < n, { b[pos] }, { 0 }); pos = pos + 1; v };
		u16 = { var hi = u8.value; (hi << 8) + u8.value };
		u32 = { var hi = u16.value; (hi << 16) + u16.value };
		vlq = { var c = u8.value, v = c & 127, guard = 0;
			while({ (c >= 128) and: { guard < 4 } }, { c = u8.value; v = (v << 7) + (c & 127); guard = guard + 1 });
			v };
		if((n < 14) or: { [b[0], b[1], b[2], b[3]] != [77, 84, 104, 100] }, { done.value(nil) });
		pos = 4;
		hlen = u32.value;
		fmt = u16.value;
		ntrk = u16.value;
		div = u16.value;
		pos = 8 + hlen;
		while({ (pos + 8) <= n }, {
			var id = [u8.value, u8.value, u8.value, u8.value], clen = u32.value, endp = (pos + clen).min(n);
			var tick = 0, status = 0, c, ev, type, l2, hi, ch, d1, d2;
			if(id == [77, 84, 114, 107], {
				while({ pos < endp }, {
					tick = tick + vlq.value;
					c = if(pos < n, { b[pos] }, { 0 });
					if(c >= 128, { pos = pos + 1; ev = c; if(c < 240, { status = c }) }, { ev = status });
					case
					{ ev == 255 } {
						type = u8.value;
						l2 = vlq.value;
						if((type == 81) and: { l2 == 3 } and: { (pos + 2) < n }, {
							tempos.add([tick, ((b[pos] << 16) + (b[pos + 1] << 8)) + b[pos + 2]]) });
						pos = pos + l2;
					}
					{ (ev == 240) or: { ev == 247 } } { l2 = vlq.value; pos = pos + l2 }
					{ ev < 128 } { pos = endp }                    // a data byte and no status: skip the broken rest
					{ ev > 240 } { }                               // other system bytes: just the status byte
					{ true } {
						hi = ev & 240;
						ch = ev & 15;
						if((hi == 192) or: { hi == 208 }, { pos = pos + 1 }, {
							d1 = u8.value;
							d2 = u8.value;
							if((hi == 144) and: { d2 > 0 } and: { ch != 9 } and: { ons.size < 20000 }, {
								ons.add([tick, d1 & 127, d2 & 127]) });
						});
					};
				});
				endTick = endTick.max(tick);
			});
			pos = endp;
		});
		if(ons.isEmpty, { done.value(nil) });
		// ticks -> seconds
		tempos = tempos.asArray.sort { |x, y| x[0] <= y[0] };
		toSecs = if(div >= 32768, {
			var fps = 256 - (div >> 8), tpf = div & 255, spt;
			spt = 1 / (fps.max(1) * tpf.max(1));
			{ |ticks| ticks.collect { |t| t * spt } }
		}, {
			var ppq = div.max(1), segs = List[[0, 0.0, 500000]];
			tempos.do { |tp| var lst = segs.last, sec;
				sec = lst[1] + (((tp[0] - lst[0]).asFloat * lst[2]) / (1e6 * ppq));   // floats: ticks x us overflow 32 bits
				if(tp[0] == lst[0], { segs[segs.size - 1] = [lst[0], lst[1], tp[1]] }, { segs.add([tp[0], sec, tp[1]]) });
			};
			// ticks sorted ascending: one walk along the tempo segments
			{ |ticks| var k = 0;
				ticks.collect { |t|
					while({ ((k + 1) < segs.size) and: { segs[k + 1][0] <= t } }, { k = k + 1 });
					segs[k][1] + (((t - segs[k][0]).asFloat * segs[k][2]) / (1e6 * ppq)) } }
		});
		ons = ons.asArray.sort { |x, y| if(x[0] != y[0], { x[0] < y[0] }, { x[1] <= y[1] }) };
		ons.do { |o|
			if(kept.notEmpty and: { kept.last[0] == o[0] } and: { kept.last[1] == o[1] }, {
				kept[kept.size - 1] = [o[0], o[1], kept.last[2].max(o[2])] }, { kept.add(o) });
		};
		times = toSecs.(kept.collect(_[0]) ++ [endTick]);
		endSec = times.pop;
		notes = kept.collect(_[1]).asArray;
		vels = kept.collect(_[2]).asArray;
		last = times.last;
		len = if(endSec > (last + 0.05), { endSec.min(last + 4) }, { last + 0.5 });
		(times: times.asArray, notes: notes, vels: vels, length: len, format: fmt, tracks: ntrk)
	}
};
~mspReadMidi = { |path| var b = ~mspBytes.(path); if(b.isNil, { nil }, { try { ~mspParse.(b) } { nil } }) };

// a parsed file -> a song: chords (notes within 30 ms of the chord's first) ranked by pitch for the rake, the tines
// (one per pitch), their range, and each tine's sympathetic partners [[note, weight] ..] among the song's tines
~mspSymIntervals = IdentityDictionary[12 -> 1.0, 24 -> 0.55, 19 -> 0.6, 7 -> 0.5, 5 -> 0.3, 28 -> 0.3, 31 -> 0.3,
	36 -> 0.35, 1 -> 0.12, 2 -> 0.12];
~mspSong = { |p, name|
	var times = p[\times], notes = p[\notes], n = times.size, rank = Array.fill(n, 0), gsize = Array.fill(n, 1);
	var i = 0, tines, sym = IdentityDictionary.new;
	while({ i < n }, {
		var j = i, idx;
		while({ ((j + 1) < n) and: { (times[j + 1] - times[i]) <= 0.03 } }, { j = j + 1 });
		idx = (i .. j).sort { |a, b| if(notes[a] != notes[b], { notes[a] < notes[b] }, { a <= b }) };
		idx.do { |e, r| rank[e] = r; gsize[e] = idx.size };
		i = j + 1;
	});
	tines = notes.asSet.asArray.sort;
	tines.do { |a|
		sym[a] = tines.select { |b2| ~mspSymIntervals[(a - b2).abs].notNil }
			.collect { |b2| [b2, ~mspSymIntervals[(a - b2).abs]] };
	};
	(times: times, notes: notes, vels: p[\vels], rank: rank, gsize: gsize, length: p[\length], name: name,
		tines: tines, sym: sym, lo: tines.first, hi: tines.last, format: p[\format], tracks: p[\tracks])
};
// the built-in study when there are no files: 8 bars of 3/4 at 120, a bass and block chord, then an arpeggio
~mspBuiltin = {
	var t = List.new, nn = List.new, vv = List.new, beat = 0.5;
	var prog = [[48, [60, 64, 67]], [45, [60, 64, 69]], [41, [60, 65, 69]], [43, [59, 62, 67]],
		[48, [64, 67, 72]], [40, [59, 64, 67]], [41, [57, 60, 65, 69]], [43, [59, 62, 65, 67]]];
	var mel = [[76, 79], [81, 79, 76], [77, 81, 84], [83, 79], [84, 83, 81, 79], [79, 76, 71], [81, 77, 74, 71], [72]];
	prog.do { |pc, bar|
		var t0 = bar * 3 * beat, m = mel[bar], step = 3 * beat / m.size;
		t.add(t0); nn.add(pc[0] + 12); vv.add(80);
		pc[1].do { |c| t.add(t0 + beat); nn.add(c + 12); vv.add(60) };
		pc[1].do { |c| t.add(t0 + (2 * beat)); nn.add(c + 12); vv.add(55) };
		m.do { |x, k| t.add(t0 + (k * step)); nn.add(x + 12); vv.add(96) };
	};
	~mspParseList.(t.asArray, nn.asArray, vv.asArray, 8 * 3 * beat)
};
// times/notes/vels in any order -> the parser's result (sorted, de-duplicated)
~mspParseList = { |t, nn, vv, len|
	var o = t.collect { |x, k| [x, nn[k], vv[k]] }.sort { |x, y| if(x[0] != y[0], { x[0] < y[0] }, { x[1] <= y[1] }) };
	(times: o.collect(_[0]), notes: o.collect(_[1]), vels: o.collect(_[2]), length: len, format: 0, tracks: 1)
};
// the MIDI files under dir (subfolders too, no hidden files), sorted by their path below dir
~mspScan = { |dir|
	var pn = PathName(dir), base = dir.withoutTrailingSlash.size + 1;
	if(File.exists(dir).not, { [] }, {
		pn.deepFiles.collect { |f| f.fullPath.replace("\\", "/") }.select { |full| var nm = full.basename.toLower;
			(nm[0] != $.) and: { nm.endsWith(".mid") or: { nm.endsWith(".midi") } }
				and: { full.drop(base).split($/).every { |part| part[0] != $. } } }
			.sort { |a, b| a.drop(base).toLower <= b.drop(base).toLower }
	})
};

// ---- the mechanism ------------------------------------------------------------------------------------------------
// State in ~m* variables. Each tick advances the cylinder; every event crossed (either way, however far) is fired
// through ~mspFire.(event, seconds into the tick); mechanical sounds go through ~mspMech.(what, value).
~mspInit = { |song|
	~song = song;
	~mPos = -0.02; ~mIdx = 0; ~mVel = 0; ~mEnergy = 1.0; ~mMode = \governed; ~mFrozen = false; ~mLoop = false;
	~mAtEnd = false; ~mCrank = ~mPos; ~mSteps = 0; ~mClickAcc = 0; ~mRel = 0; ~mFinalArmed = true; ~mHes = 0;
	~mSlipAt = -1; ~mClock = 0; ~mVN = IdentityDictionary.new; ~mVelDrift = 0;
};
~mspGoto = { |p| ~mPos = p; ~mCrank = p; ~mAtEnd = false;
	~mIdx = ~song[\times].indexOfGreaterThan(p) ? ~song[\times].size };
~mspReset = { ~mspGoto.(-0.02) };
// smooth value noise in -1..1 at rate r (Hz), one per key
~mspVNoise = { |key, r, dt|
	var st = ~mVN[key] ?? { [1.0, 0.0, 1.0.rand2] };
	st[0] = st[0] + (r * dt);
	while({ st[0] >= 1 }, { st[0] = st[0] - 1; st[1] = st[2]; st[2] = 1.0.rand2 });
	~mVN[key] = st;
	st[1] + ((st[2] - st[1]) * ((1 - cos(pi * st[0])) * 0.5))
};
// instability: the speed multiplier around 1 (slow wander + flutter + hesitations); also the strike drift
~mspWobble = { |dt, d|
	var r = ~ctl[\density_alt].clip(0, 1).linexp(0, 1, 0.15, 6), n1, n2, m, chance;
	n1 = ~mspVNoise.(\a, r, dt);
	n2 = ~mspVNoise.(\b, r * 3.7, dt);
	~mVelDrift = ~mspVNoise.(\c, r * 0.5, dt);
	if(~mHes > 0, { ~mHes = ~mHes - dt }, {
		chance = d.squared * 0.25 * (r / 0.6).sqrt * dt;
		if(1.0.rand < chance, { ~mHes = rrand(0.06, 0.25) * (1 + d); ~mspMech.(\hes, d) });
	});
	m = 1 + (d * ((0.12 * n1) + (0.05 * n2)));
	if(~mHes > 0, { m = m * (0.15 + (0.3 * (1 - d))) });
	m.max(0)
};
~mspGovern = { |e| if(e >= 0.06, { 1 }, { (e / 0.06).max(0) ** 0.6 }) };     // the governor gives up near empty
~mspUngov = { |e| var v; if(e <= 0, { 0 }, { v = (0.25 + (1.75 * (e ** 0.8))) * (e / 0.02).clip(0, 1);
	if(v < 0.05, { 0 }, { v }) }) };                                         // full = 2x, slowing as it unwinds
// the Speed encoder's raw steps in a spring mode: wind (ratchet clicks; past full the clutch slips) or let down
~mspWind = { |steps|
	var per = 1 / ~mspWindSteps;
	if(steps > 0, {
		if(~mEnergy >= 1, {
			if((~mClock - ~mSlipAt) > 0.12, { ~mSlipAt = ~mClock; ~mspMech.(\slip, 1) });
		}, {
			~mEnergy = (~mEnergy + (steps * per)).min(1);
			~mClickAcc = ~mClickAcc + steps;
			while({ ~mClickAcc >= ~mspClickSteps }, { ~mClickAcc = ~mClickAcc - ~mspClickSteps; ~mspMech.(\ratchet, ~mEnergy) });
		});
	}, {
		~mEnergy = (~mEnergy + (steps * per)).max(0);
		~mRel = (~mRel + (steps.abs * 0.06)).min(1);
	});
};
~mspTick = { |dt|
	var r0 = ~mspRate.(~ctl[\start]), d = ~ctl[\density].clip(0, 1), cap = ~mspCapacity.(~ctl[\blend_alt]);
	var tau = ~mspTau.(~ctl[\start_alt]), steps = ~mSteps, m, want, k, p0 = ~mPos, spring;
	~mSteps = 0;
	~mClock = ~mClock + dt;
	~mRel = ~mRel * exp(dt.neg / 0.08);
	spring = (~mMode == \governed) or: { ~mMode == \ungoverned };
	m = ~mspWobble.(dt, d);
	if(~mMode == \crank, {
		if(~mFrozen, { ~mCrank = ~mPos }, { ~mCrank = ~mCrank + (steps * ~mspCrankStep * r0) });
	}, {
		if(steps != 0, { ~mspWind.(steps) });
	});
	if(~mAtEnd and: { ~mLoop }, { ~mAtEnd = false });
	want = case
	{ ~mFrozen } { 0 }
	{ ~mMode == \crank } { ((~mCrank - ~mPos) / (4.2 * (0.012 + (tau * 0.25)))) * (1 + ((m - 1) * 0.5)) }
	{ ~mAtEnd } { 0 }
	{ ~mMode == \motor } { r0 * m }
	{ ~mMode == \governed } {
		if(~mEnergy <= 0, { 0 }, {
			// near empty the governor loses its grip: the speed sags and stumbles
			r0 * m * ~mspGovern.(~mEnergy) * (1 - ((1 - (~mEnergy / 0.06).clip(0, 1)) * 0.35 * ~mspVNoise.(\g, 3, dt).abs)) })
	}
	{ true } { r0 * m * ~mspUngov.(~mEnergy) };
	k = case
	{ ~mFrozen } { 1 - exp(dt.neg / 0.04) }
	{ ~mMode == \crank } { 1 - exp(dt.neg / (0.012 + (tau * 0.25))) }
	{ true } { 1 - exp(dt.neg / tau) };
	~mVel = ~mVel + ((want - ~mVel) * k);
	if((want == 0) and: { ~mVel.abs < 1e-3 }, { ~mVel = 0 });
	if(spring, {
		~mEnergy = (~mEnergy - ((~mVel.abs * dt) / cap)).max(0);
		// friction: a nearly empty spring can't turn the cylinder any more, and that's its end
		if((~mMode == \governed) and: { ~mEnergy < 0.004 }, { ~mEnergy = 0 });
		if((~mMode == \ungoverned) and: { ~mspUngov.(~mEnergy) == 0 }, { ~mEnergy = 0 });
		if((~mEnergy <= 0) and: { ~mFinalArmed }, { ~mFinalArmed = false; ~mspMech.(\final, 1) });
	});
	if(~mEnergy > 0.03, { ~mFinalArmed = true });
	~mspCross.(p0, p0 + (~mVel * dt), dt);
};
// fires every event between p0 and p1 (forward or back), wrapping (loop) or stopping (once) at the ends
~mspCross = { |p0, p1, dt|
	var times = ~song[\times], n = times.size, len = ~song[\length], span = (p1 - p0).abs, at;
	at = { |dist| if(span > 0, { (dist / span) * dt }, { 0 }) };
	case
	{ p1 > p0 } {
		while({ (~mIdx < n) and: { times[~mIdx] <= p1.min(len) } }, { ~mspFire.(~mIdx, at.(times[~mIdx] - p0)); ~mIdx = ~mIdx + 1 });
		if(p1 >= len, {
			if(~mLoop, {
				var q = p1 - len;
				~mIdx = 0;
				while({ (~mIdx < n) and: { times[~mIdx] <= q } }, {
					~mspFire.(~mIdx, at.((len - p0) + times[~mIdx])); ~mIdx = ~mIdx + 1 });
				~mPos = q;
				~mCrank = ~mCrank - len;
			}, {
				~mPos = len; ~mVel = 0; ~mCrank = ~mCrank.min(len);
				if(~mAtEnd.not, { ~mAtEnd = true; ~mspMech.(\end, 1) });
			});
		}, { ~mPos = p1 });
	}
	{ p1 < p0 } {
		~mAtEnd = false;
		while({ (~mIdx > 0) and: { times[~mIdx - 1] > p1.max(-0.02) } }, {
			~mspFire.(~mIdx - 1, at.(p0 - times[~mIdx - 1])); ~mIdx = ~mIdx - 1 });
		if(p1 < -0.02, {
			if(~mLoop, {
				var q = p1 + 0.02 + len;
				~mIdx = n;
				while({ (~mIdx > 0) and: { times[~mIdx - 1] > q } }, {
					~mspFire.(~mIdx - 1, at.((p0 + 0.02) + (len - times[~mIdx - 1]))); ~mIdx = ~mIdx - 1 });
				~mPos = q;
				~mCrank = ~mCrank + len;
			}, { ~mPos = -0.02; ~mVel = 0; ~mCrank = ~mCrank.max(-0.02) });
		}, { ~mPos = p1 });
	};
};
// hooks; the live part replaces them
~mspFire = { |i, t| };
~mspMech = { |what, v| };

// ---- the synths -----------------------------------------------------------------------------------------------------
// a sympathetic swell: [seconds after the partner's strike, share of its energy] pulses into the fundamental
~mspSymPulses = [[0.008, 0.35], [0.017, 0.65]];
~mspSymScale = 0.28;          // at alt Overlap fully up, an octave partner (calibrated in tools/sc_mainspring_tests.py nrt)
~neb.defs = [
	// a tine: six modes (Ringz). A strike is six trigger values, one per mode (str: velocity x the mode's weight, from
	// ~mspWeights in sclang: amplitude, the hardness roll-off with softer strikes darker, nothing above 0.45 x the
	// sample rate), each put on one sample by T2A. A sympathetic swell is two small pulses into the fundamental alone
	// (sent by sclang, ~mspSymPulses), no extra UGens. Linear: a strike on a ringing tine adds to it. dks = each mode's ring for a C5 tine (~mspDks: Overlap,
	// material), scaled here by the tine's pitch; damp < 1 shortens them (the awake-tines cap fades a tine out).
	// CPU (bench 2026-12-27): everything that depends only on the knobs or the strike is worked out in sclang (the
	// first version's per-mode control maths cost twice its resonators); the pin's tick is in the mechanism synth;
	// 1e-15 / 1e-12 DC on the inputs keeps the filters' state out of denormals (the upper modes and the swell's
	// envelope decayed into them and the cost climbed as the tines rang out)
	SynthDef(\msp_tine, { |out = 0, note = 60, cents0 = 0, imperf = 0, transpose = 0, pan = 0, level = 0.3, damp = 1,
		ratios = #[1, 4.95, 13.6, 26.7, 44.0, 65.8], dks = #[1.2, 0.583, 0.37, 0.27, 0.22, 0.183]|
		var str = \str.tr(0 ! 6), f1, exc;
		f1 = (note + transpose + (((cents0 + (LFNoise1.kr(0.03 + (0.04 * ((note % 7) / 7))) * 6)) * imperf) / 100)).midicps;
		exc = T2A.ar(str) + 1e-15;
		Out.ar(out, Pan2.ar(Ringz.ar(exc, f1 * ratios, dks * ((523.25 / f1).sqrt.clip(0.3, 3) * damp)).sum * level, pan));
	}),
	// the mechanism: everything follows the cylinder's speed (rate), the spring's tension and the instability,
	// set by sclang every 20 ms; one-off sounds on triggers
	SynthDef(\msp_mech, { |out = 0, rate = 0, tension = 1, instab = 0, fan = 1, motor = 0, crank = 0, rel = 0,
		t_ratchet = 0, t_slip = 0, t_final = 0, t_hes = 0, t_pin = 0, pinPan = 0|
		var ar = Lag.kr(rate.abs, 0.03), moving = ar > 0.01, ten = Lag.kr(tension, 0.1), ins = Lag.kr(instab, 0.2);
		var gearTr, gear, fanS, hum, creak, rat, ratT, slip, slipEnv, whirr, scrape, fin, hes, squeak, pin, l, r;
		gearTr = Impulse.ar(ar * 16) + (Dust.ar(ar * 10 * ins) * 0.7);
		gear = Ringz.ar(gearTr * 0.5, [2100, 3900, 6100], [0.006, 0.004, 0.003]).sum * 0.05 * moving;
		fanS = BPF.ar(PinkNoise.ar, 600 + (ar.min(4) * 250), 0.7) * (0.65 + (0.35 * SinOsc.ar(ar * 22)))
			* (ar.min(3) / 3).sqrt * Lag.kr(fan, 0.2) * 0.12;
		hum = ((SinOsc.ar(100) + (SinOsc.ar(200) * 0.4)) * 0.6 + (BPF.ar(WhiteNoise.ar, 1200 * ar.max(0.1), 0.2) * 0.5))
			* Lag.kr(motor, 0.2) * 0.015 * moving;
		creak = Ringz.ar(Dust.ar(((ten * 2) + (Lag.kr(rel, 0.05) * 40)) * (ar.min(1) + rel)) * 0.3, [880, 1170, 1430],
			0.03).sum * 0.03;
		ratT = T2A.ar(t_ratchet > 0);
		rat = (Ringz.ar(Decay2.ar(ratT, 0.0002, 0.002) * WhiteNoise.ar, [2600, 4100] * (1 + (ten * 0.4)), 0.012).sum
			* 0.25) + (Ringz.ar(ratT, 320, 0.03) * 0.15);
		slipEnv = EnvGen.ar(Env.perc(0.001, 0.15), t_slip);
		slip = (Ringz.ar(Impulse.ar(70) * slipEnv, 3000, 0.01) * 0.3) + (BPF.ar(WhiteNoise.ar, 2400, 0.3) * slipEnv * 0.06);
		whirr = BPF.ar(WhiteNoise.ar, 1800, 0.25) * (0.5 + (0.5 * LFPulse.ar(90 + (rel * 60)))) * Lag.kr(rel, 0.05) * 0.15;
		scrape = BPF.ar(WhiteNoise.ar, LFNoise1.kr(2).range(2500, 5000), 0.15) * (LFNoise1.kr(4).max(0) ** 2)
			* ins * ar.min(2) * 0.2;
		fin = Ringz.ar(T2A.ar(t_final > 0), [170, 520, 1500], [0.35, 0.12, 0.04]).sum * 0.07;
		hes = Ringz.ar(T2A.ar(t_hes), [240, 1900], [0.08, 0.02]).sum * 0.06;
		squeak = BPF.ar(WhiteNoise.ar, LFNoise1.kr(0.7).range(1900, 2600), 0.04) * (LFNoise1.kr(ar * 2 + 0.1).max(0) ** 3)
			* Lag.kr(crank, 0.2) * ar.min(1) * 0.5;
		// the pin's tick as it lets a tine go (the last strike's, placed where its tine sits)
		pin = BPF.ar(WhiteNoise.ar * Decay2.ar(T2A.ar(t_pin, 63), 0.0002, 0.003), 3500, 0.6) * 0.3;
		pin = Pan2.ar(pin, Lag.kr(pinPan, 0.005) * 0.7);
		l = (gear * 0.8) + (fanS * 0.5) + (hum * 0.5) + (creak * 0.3) + (rat * 0.4) + (slip * 0.4) + (whirr * 0.4)
			+ (scrape * 0.6) + (fin * 0.6) + (hes * 0.5) + (squeak * 0.3);
		r = (gear * 0.4) + (fanS * 0.5) + (hum * 0.5) + (creak * 0.8) + (rat * 0.7) + (slip * 0.7) + (whirr * 0.7)
			+ (scrape * 0.5) + (fin * 0.5) + (hes * 0.5) + (squeak * 0.8);
		Out.ar(out, [l, r] + pin);
	}),
	// the output: the tines, a small wooden case (eight broad body resonances and early reflections), the
	// mechanism's noises at Blend, a limiter
	SynthDef(\msp_out, { |tin = 16, min = 18, out = 0, blend = 0.25|
		var t = In.ar(tin, 2), m = In.ar(min, 2) * (Lag.kr(blend.clip(0, 1), 0.05).squared * 2.5);
		var mono = (t[0] + t[1]) * 0.5, body, er, sig;
		body = Resonz.ar(mono, [212, 337, 478, 693, 907, 1324, 1810, 2650], 0.06) * 0.35;
		er = [(DelayN.ar(t[1], 0.02, 0.0071) * 0.16) + (DelayN.ar(t[0], 0.02, 0.0123) * 0.1),
			(DelayN.ar(t[0], 0.02, 0.0089) * 0.16) + (DelayN.ar(t[1], 0.02, 0.0147) * 0.1)];
		er = LPF.ar(er, 6000);
		sig = t + er + [body[0] + body[2] + body[4] + body[6], body[1] + body[3] + body[5] + body[7]] + m;
		Out.ar(out, Limiter.ar(LeakDC.ar(sig), 0.95, 0.005));
	})
];

// ---- live -----------------------------------------------------------------------------------------------------------
if(~nrtTest.isNil, {
	s.waitForBoot({
		var t0;
		~neb.defs.do(_.add);
		~tbus = Bus.audio(s, 2);
		~mbus = Bus.audio(s, 2);
		~tg = Group.head(s);
		s.sync;
		~mech = Synth.after(~tg, \msp_mech, [\out, ~mbus]);
		~out = Synth.after(~mech, \msp_out, [\tin, ~tbus, \min, ~mbus]);
		~nebSynth = ~out;
		t0 = Main.elapsedTime;
		~settled = { Main.elapsedTime - t0 > 1.0 };        // edges in the first second after load are ignored
		~tNode = IdentityDictionary.new;                   // MIDI note -> its tine's Synth
		~tPaused = IdentityDictionary.new;
		~tUntil = IdentityDictionary.new;                  // when its last strike sounds (Main.elapsedTime)
		~mat = ~mspMaterial.(~ctl[\window], ~ctl[\window_alt]);
		~sendMat = {
			~mat = ~mspMaterial.(~ctl[\window], ~ctl[\window_alt]);
			~tg.setn(\ratios, ~mat[0], \dks, ~mspDks.(~mat, ~ctl[\overlap]));
		};
		// the song's tines: new pitches get a (paused) tine, tines it no longer needs are freed once they've rung
		~makeTines = { |song|
			song[\tines].do { |nt|
				if(~tNode[nt].isNil, {
					~tNode[nt] = Synth.newPaused(\msp_tine, [\out, ~tbus, \note, nt, \cents0, ~mspCents.(nt),
						\imperf, ~ctl[\pitch_alt], \transpose, ~mspTranspose.(~ctl[\pitch]),
						\ratios, ~mat[0], \dks, ~mspDks.(~mat, ~ctl[\overlap])], ~tg);
					~tPaused[nt] = true;
					~tUntil[nt] = 0;
				});
				~tNode[nt].set(\pan, ~mspPan.(nt, song[\lo], song[\hi]));
			};
			~tNode.keys.asArray.do { |nt|
				var x;
				if(song[\tines].includes(nt).not, {
					x = ~tNode[nt];
					~tNode.removeAt(nt); ~tPaused.removeAt(nt); ~tUntil.removeAt(nt);
					SystemClock.sched(8, { x.free; nil });
				});
			};
		};
		// how long a tine rings now (its longest mode, with a margin)
		~ringFor = { |nt| var f1 = (nt + ~mspTranspose.(~ctl[\pitch])).midicps;
			(~mspDecayT.(~ctl[\overlap]) * ~mat[3] * (523.25 / f1).sqrt.clip(0.3, 3) * ~mat[5] * 1.15) + 0.3 };
		~tDamped = IdentityDictionary.new;                 // tines fading out early (the cap): when it began
		~ringing = { ~tNode.keys.select { |k| (~tPaused[k] == false) and: { ~tDamped[k].isNil } } };
		// the cap: waking a tine when ~mspMaxAwake ring already fades out the one struck longest ago
		~damp = { |nt| s.sendMsg(\n_set, ~tNode[nt].nodeID, \damp, 0.02); ~tDamped[nt] = Main.elapsedTime };
		~wake = { |nt, when| var msgs = [], r;
			if(~tPaused[nt] == true, {
				r = ~ringing.().asArray;
				if(r.size >= ~mspMaxAwake, { ~damp.(r.sort { |a, b| ~tUntil[a] <= ~tUntil[b] }.first) });
				msgs = [[\n_run, ~tNode[nt].nodeID, 1]]; ~tPaused[nt] = false });
			if(~tDamped[nt].notNil, { msgs = msgs.add([\n_set, ~tNode[nt].nodeID, \damp, 1]); ~tDamped.removeAt(nt) });
			~tUntil[nt] = ~tUntil[nt].max(Main.elapsedTime + when);
			msgs };
		// tines that have rung out are paused (no CPU); past ~mspMaxAwake ringing, the ones struck longest ago are
		// damped (a fast fade, no click) and paused 0.15 s later
		~sleepCheck = {
			var now = Main.elapsedTime, ringing;
			~tNode.keysValuesDo { |nt, x|
				if((~tPaused[nt] == false) and: {
					(now > (~tUntil[nt] + ~ringFor.(nt))) or: { ~tDamped[nt].notNil and: { (now - ~tDamped[nt]) > 0.15 } } }, {
					s.sendMsg(\n_run, x.nodeID, 0); ~tPaused[nt] = true;
					if(~tDamped[nt].notNil, { s.sendMsg(\n_set, x.nodeID, \damp, 1); ~tDamped.removeAt(nt) });
				});
			};
			ringing = ~ringing.().asArray.sort { |a, b| ~tUntil[a] <= ~tUntil[b] };
			(ringing.size - ~mspMaxAwake).max(0).do { |k| ~damp.(ringing[k]) };
		};
		// a strike: tine note at amplitude amp, t seconds from this tick's logical time; and its sympathetic partners
		~strike = { |nt, amp, t|
			var x = ~tNode[nt], sa = ~ctl[\overlap_alt].clip(0, 1);
			if(x.notNil, {
				s.sendBundle(t, *(~wake.(nt, t) ++ [[\n_setn, x.nodeID, \str, 6] ++ ~mspWeights.(nt, amp, ~mat, ~mspTranspose.(~ctl[\pitch])),
					[\n_set, ~mech.nodeID, \t_pin, amp, \pinPan, ~mspPan.(nt, ~song[\lo], ~song[\hi])]]));
				if(~mspLog == true, { ("MSPLOG strike " ++ nt ++ " " ++ amp.round(0.01)).postln });
				if(sa > 0.02, {
					(~song[\sym][nt] ? []).do { |pw|
						var y = ~tNode[pw[0]], t0 = t + (0.015 * ~mspHash.(pw[0], nt).abs), a = amp * sa * pw[1] * ~mspSymScale;
						// a quiet partner is woken only with room under the cap (a swell isn't worth a fade-out)
						if(y.notNil and: { (~tPaused[pw[0]] == false) or: { ~ringing.().size < (~mspMaxAwake - 2) } }, {
							~mspSymPulses.do { |sp| var ts = t0 + sp[0];
								s.sendBundle(ts, *(~wake.(pw[0], ts) ++ [[\n_setn, y.nodeID, \str, 1, a * sp[1]]])) };
						});
					};
				});
			});
		};
		~mspFire = { |i, t|
			var nt = ~song[\notes][i], v = ~song[\vels][i] / 127, g = ~song[\gsize][i], rk = ~song[\rank][i];
			var irr = ~ctl[\size_alt].clip(0, 1), d = ~ctl[\density].clip(0, 1), off, amp;
			off = ~mspRakeOffset.(rk, g, ~mspRakeAmt.(~ctl[\size]), irr, i);
			off = off + (~mspHash.(i, 3) * d * 0.006);                        // bent pins: a little early or late
			amp = (v ** 1.4) * (1 + (d * 0.3 * ~mVelDrift));
			if(g > 1, { amp = amp * (1 + (irr * 0.35 * ~mspHash.(i, 5))) });   // tines of differing stiffness
			~strike.(nt, amp.clip(0, 1.5), (t + ~mspLatency + off).max(0.005));
		};
		~mspMech = { |what, v|
			switch(what,
				\ratchet, { s.sendBundle(~mspLatency, [\n_set, ~mech.nodeID, \t_ratchet, 1]) },
				\slip, { s.sendBundle(~mspLatency, [\n_set, ~mech.nodeID, \t_slip, 1]) },
				\final, { s.sendBundle(~mspLatency, [\n_set, ~mech.nodeID, \t_final, 1]);
					"sc_mainspring the spring has run down".postln },
				\hes, { s.sendBundle(~mspLatency, [\n_set, ~mech.nodeID, \t_hes, v]) },
				\end, { "sc_mainspring the end (Source lit = loop; Reset = from the start)".postln }
			);
		};

		// ---- files --------------------------------------------------------------------------------------------------
		~midiDir = ~mspDir ? "/home/alarm/midi";
		~files = ~mspScan.(~midiDir);
		if(~files.isEmpty, { "sc_mainspring no MIDI files (a midi folder on the stick, firmware uf2_17): the built-in study".postln });
		~fileIdx = 0;
		~loadSong = { |k|
			var p, name, tries = 0, song, dir = if(k < ~fileIdx, { -1 }, { 1 });
			if(~files.isEmpty, { p = ~mspBuiltin.(); name = "built-in study" }, {
				// a file that isn't a MIDI file (or has no notes) is skipped, on in the direction of the step
				while({ p.isNil and: { tries < ~files.size } }, {
					~fileIdx = (k + (tries * dir)) % ~files.size;
					p = ~mspReadMidi.(~files[~fileIdx]);
					if(p.isNil, { ("sc_mainspring not a MIDI file (or no notes): " ++ ~files[~fileIdx].basename).postln });
					tries = tries + 1;
				});
				if(p.isNil, { p = ~mspBuiltin.(); name = "built-in study" }, { name = ~files[~fileIdx].basename });
			});
			song = ~mspSong.(p, name);
			~makeTines.(song);
			~song = song;
			~mspReset.();
			("sc_mainspring file " ++ (~fileIdx + 1) ++ " " ++ name ++ " (" ++ song[\notes].size ++ " notes, "
				++ song[\tines].size ++ " tines, " ++ song[\length].round(0.1) ++ " s)").postln;
		};
		~mspInit.(nil);
		~loadSong.(0);

		// ---- the tick -----------------------------------------------------------------------------------------------
		~ticker = Routine({
			var c = 0, dt = ~mspTickDt, failed = false;
			loop {
				try { ~mspTick.(dt) } { |e| if(failed.not, { failed = true; e.reportError }) };
				c = c + 1;
				if((c % 4) == 0, {
					s.sendBundle(~mspLatency, [\n_set, ~mech.nodeID, \rate, ~mVel, \tension, ~mEnergy,
						\instab, ~ctl[\density], \fan, (~mMode == \governed).binaryValue,
						\motor, (~mMode == \motor).binaryValue, \crank, (~mMode == \crank).binaryValue, \rel, ~mRel]);
				});
				if((c % 10) == 0, { ~sleepCheck.() });
				if((c % 2000) == 0 and: { ~mspLog == true }, {
					("MSPLOG state pos " ++ ~mPos.round(0.01) ++ " vel " ++ ~mVel.round(0.01) ++ " energy "
						++ ~mEnergy.round(0.001)).postln });
				dt.wait;
			};
		}).play(SystemClock);

		// ---- knobs --------------------------------------------------------------------------------------------------
		[\start, \size, \density, \start_alt, \size_alt, \density_alt, \overlap_alt, \blend_alt].do { |n|
			OSCdef(("neb_" ++ n).asSymbol, { |msg| ~ctl[n] = msg[1] }, ("/neb/" ++ n).asSymbol, recvPort: 3000);
		};
		OSCdef(\neb_pitch, { |msg| if(msg[1] != ~ctl[\pitch], { ~ctl[\pitch] = msg[1];
			~tg.set(\transpose, ~mspTranspose.(msg[1])) }) }, '/neb/pitch', recvPort: 3000);
		OSCdef(\neb_pitch_alt, { |msg| if(msg[1] != ~ctl[\pitch_alt], { ~ctl[\pitch_alt] = msg[1];
			~tg.set(\imperf, msg[1]) }) }, '/neb/pitch_alt', recvPort: 3000);
		OSCdef(\neb_overlap, { |msg| if(msg[1] != ~ctl[\overlap], { ~ctl[\overlap] = msg[1];
			~tg.setn(\dks, ~mspDks.(~mat, msg[1])) }) }, '/neb/overlap', recvPort: 3000);
		[\window, \window_alt].do { |n|
			OSCdef(("neb_" ++ n).asSymbol, { |msg| if((msg[1] - ~ctl[n]).abs > 0.0005, { ~ctl[n] = msg[1]; ~sendMat.() }) },
				("/neb/" ++ n).asSymbol, recvPort: 3000);
		};
		OSCdef(\neb_blend, { |msg| ~ctl[\blend] = msg[1]; ~out.set(\blend, msg[1]) }, '/neb/blend', recvPort: 3000);
		// the Speed encoder: raw steps from firmware uf2_17; older firmware: the position's changes, roughly
		// (its acceleration undone; a click's jump ignored)
		~gotSteps = false;
		~lastSpeed = nil;
		OSCdef(\neb_speedsteps, { |msg|
			~gotSteps = true;
			if(~settled.(), { ~mSteps = ~mSteps + msg[1] });
		}, '/neb/speedsteps', recvPort: 3000);
		OSCdef(\neb_speed, { |msg|
			var dlt;
			if(~gotSteps.not and: { ~lastSpeed.notNil } and: { ~settled.() }, {
				dlt = msg[1] - ~lastSpeed;
				if((dlt.abs > 0.0001) and: { dlt.abs < 0.2 }, { ~mSteps = ~mSteps + (dlt.sign * ((dlt.abs / 0.001) ** (1 / 3)) * 2) });
			});
			~lastSpeed = msg[1];
		}, '/neb/speed', recvPort: 3000);

		// ---- buttons ------------------------------------------------------------------------------------------------
		// Record: any change of its latch = the next transport
		~lastRec = nil;
		OSCdef(\neb_record, { |msg|
			var v = msg[1] > 0.5;
			if(~lastRec.notNil and: { v != ~lastRec } and: { ~settled.() }, {
				~mMode = ~mspModes[(~mspModes.indexOf(~mMode) + 1) % ~mspModes.size];
				if(~mMode == \crank, { ~mCrank = ~mPos });
				("sc_mainspring transport " ++ (~mspModes.indexOf(~mMode) + 1) ++ " " ++ ~mMode).postln;
			});
			~lastRec = v;
		}, '/neb/record', recvPort: 3000);
		// Source: lit = loop
		OSCdef(\neb_source, { |msg|
			var v = msg[1] > 0.5;
			if(v != ~mLoop, { ~mLoop = v; ("sc_mainspring loop " ++ ["off (play once)", "on"][v.binaryValue]).postln });
		}, '/neb/source', recvPort: 3000);
		// Freeze: lit = paused
		OSCdef(\neb_freeze, { |msg|
			var v = msg[1] > 0.5;
			if(v != ~mFrozen, { ~mFrozen = v; ("sc_mainspring pause " ++ ["off", "on"][v.binaryValue]).postln });
		}, '/neb/freeze', recvPort: 3000);
		// Reset (button or jack): to the start
		~lastReset = 0;
		OSCdef(\neb_reset, { |msg|
			if((msg[1] > 0.5) and: { ~lastReset < 0.5 } and: { ~settled.() }, { ~mspReset.(); "sc_mainspring reset".postln });
			~lastReset = msg[1];
		}, '/neb/reset', recvPort: 3000);
		// File: a tap (released within 1 s) = the next file; held 1 s = the previous
		~lastFile = 0;
		~filePress = 0;
		~fileHeld = false;
		~fileDown = false;
		OSCdef(\neb_filestate, { |msg|
			var id;
			if((msg[1] > 0.5) and: { ~lastFile < 0.5 } and: { ~settled.() }, {
				~filePress = ~filePress + 1;
				id = ~filePress;
				~fileHeld = false;
				~fileDown = true;
				SystemClock.sched(1.0, {
					if(~fileDown and: { ~filePress == id }, { ~fileHeld = true; ~loadSong.(~fileIdx - 1) });
					nil
				});
			});
			if((msg[1] < 0.5) and: { ~lastFile > 0.5 } and: { ~fileDown }, {
				~fileDown = false;
				if(~fileHeld.not, { ~loadSong.(~fileIdx + 1) });
			});
			~lastFile = msg[1];
		}, '/neb/filestate', recvPort: 3000);
		"21_sc_mainspring running".postln;
	});
});
