// nebconfigbegin
// ignoregate,record,file,source,freeze
// gatelevels,record,file,source,freeze
// start_alt,0.5
// density_alt,0.45
// overlap_alt,0.3
// window_alt,0.3
// blend_alt,0.3
// nebconfigend
/*
25_sc_harmonium: a reed organ with drones, a solo melody and bellows. The owner's brief (2026-12-28): "the buttons
add/remove pedal / drone notes; a knob steps through scales / types of drone note; a gate / a knob adds pumping,
as a speed, or triggered if the gate is used; a bit like the hurdy-gurdy: the melody instrument (solo)"; built
while the owner was away (docs/HARMONIUM.md lists the decisions). MIT. Firmware uf2_18 makes the four drone jacks
held gates (the config chunk above); without it a gate toggles that drone, as the button does.

  Pitch           the melody (solo), 1V/oct, semitone keys; the encoder transposes it (click = the key's tonic)
  Start           the melody walked through the drone set's scale, two octaves (CV too); leave it fully
                  anticlockwise when a sequencer plays Pitch
  Size            drone set: Sa Pa, Sa Ma, Sa Ni, major, minor, open fifths, Bhairav, quartal (the four drone notes
                  and the melody's scale)
  Density         stops: 8', 8' + celeste, 16' + 8', 8' + 4', 16' + 8' + 4', full
  Overlap         pump depth: 0 = steady wind (pumping never shows), fully clockwise = all the wind from the pump
  Window          the swell shutter: closed (dark, distant) .. open
  Blend           balance: drones only .. both full at noon .. melody only
  Speed           pumping: steady wind between the clicks (a blower); left of them = one hand on a bellows (deep
                  swells), right = two foot pedals into a reservoir (smooth); further out = faster
  Record          drone 1, the pedal (an octave below)     (lit = sounding; jack: sounds while high)
  File            drone 2
  Source          drone 3
  Freeze          drone 4
  Reset           a bellows stroke: a gate pushes for as long as it is high; gates take over from Speed
  alt (hold Source; each acts once its knob moves): Start = width, Size = key (C .. B), Density = celeste beat,
    Overlap = reed breath, Window = room, Blend = key and bellows noises, Pitch = tune (up to +1 semitone)

How it is built: OSC /neb/<name> (port 3000) goes to ~hmHandle (the control state); ~hmCommit turns the state into
voices and bus values (one hm_reed synth per stop drawn on each sounding key, the bellows synth writes the wind pressure to a control
bus every key reads), sent through ~hmSend, so tools/sc_harmonium_tests.py renders exactly what the module plays.
With ~nrtTest set only the functions and SynthDefs are defined.
*/

// ---- the instrument's tables ----------------------------------------------------------------------------------------
// drone sets: the four drone notes (semitones from the key's tonic an octave below middle C: -12 = the pedal) and
// the melody's scale for Start
~hmSets = [
	(name: "Sa Pa", notes: [-12, 0, 7, 12], scale: [0, 2, 4, 5, 7, 9, 11]),
	(name: "Sa Ma", notes: [-12, 0, 5, 12], scale: [0, 3, 5, 8, 10]),
	(name: "Sa Ni", notes: [-12, 0, 11, 12], scale: [0, 1, 4, 6, 9, 11]),
	(name: "major", notes: [-12, 4, 7, 12], scale: [0, 2, 4, 5, 7, 9, 11]),
	(name: "minor", notes: [-12, 3, 7, 12], scale: [0, 2, 3, 5, 7, 8, 10]),
	(name: "open fifths", notes: [-12, -5, 0, 7], scale: [0, 2, 3, 5, 7, 9, 10]),
	(name: "Bhairav", notes: [-12, 0, 1, 7], scale: [0, 1, 4, 5, 7, 8, 11]),
	(name: "quartal", notes: [-12, 0, 5, 10], scale: [0, 3, 5, 7, 10])
];
// stops: 16', 8', 4', celeste (a second 8' tuned sharp: it beats)
~hmRegs = [
	(name: "8'", r: [0, 1, 0, 0]),
	(name: "8' + celeste", r: [0, 1, 0, 1]),
	(name: "16' + 8'", r: [1, 1, 0, 0]),
	(name: "8' + 4'", r: [0, 1, 1, 0]),
	(name: "16' + 8' + 4'", r: [1, 1, 1, 0]),
	(name: "full", r: [1, 1, 1, 1])
];
~hmRankGain = [0.8, 1.0, 0.75, 0.9];
~hmKeyNames = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];
~hmDronePan = [-0.25, 0.25, -0.6, 0.6];
~hmMelodyBase = 60;          // the melody's tonic in C: middle C
~hmDroneBase = 48;           // drone notes count from the C below
~hmGateHold = 4;             // s after the last stroke that gates keep the bellows (then Speed again)

// ---- curves --------------------------------------------------------------------------------------------------------
// a stepped knob with hysteresis: n zones; leaving the current zone takes 0.08 of a zone past its edge
~hmZone = { |v, n, cur|
	var x = v.clip(0, 1) * n, z = x.floor.asInteger.clip(0, n - 1);
	if(cur.notNil and: { z != cur } and: { (x - (cur + 0.5)).abs < 0.58 }, { cur }, { z })
};
// Speed -> [pump rate in Hz (0 = steady wind), style 0 hand / 1 foot]: steady between the clicks (0.375 .. 0.625,
// where Speed often loads: it carries over between instruments); outside them 0.25 Hz just past the click, 7 Hz at
// the end (exponential: 0.8 Hz, an easy hand, at 0.244 / 0.756)
~hmPump = { |v|
	var d = v.clip(0, 1) - 0.5, a = d.abs;
	if(a <= 0.125, { [0, if(d < 0, 0, 1)] }, { [0.25 * (28 ** ((a - 0.125) / 0.375)), if(d < 0, 0, 1)] })
};
// Start: index into two octaves of the scale (2n + 1 keys)
~hmScaleNote = { |scale, i| scale[i % scale.size] + (12 * (i div: scale.size)) };
~hmBalance = { |b| [(2 * (1 - b)).clip(0, 1), (2 * b).clip(0, 1)] };     // [drones, melody]
~hmSemis = { |pitch| (pitch - 0.6) * 60 };
~hmAltDefaults = (start_alt: 0.5, size_alt: 0, density_alt: 0.45, overlap_alt: 0.3, window_alt: 0.3, blend_alt: 0.3,
	pitch_alt: 0);
~hmAltMap = (
	start_alt: [\width, { |v| v.clip(0, 1) }],
	size_alt: [\key, { |v| (v.clip(0, 1) * 12).floor.asInteger.clip(0, 11) }],
	density_alt: [\celeste, { |v| 2 * (15 ** v.clip(0, 1)) }],              // 2 .. 30 cents
	overlap_alt: [\air, { |v| v.clip(0, 1) }],
	window_alt: [\room, { |v| v.clip(0, 1) }],
	blend_alt: [\mech, { |v| v.clip(0, 1) }],
	pitch_alt: [\tune, { |v| v.clip(0, 1) * 100 }]                          // cents up
);

~hmReset = { |now = 0|
	~hmState = (start: 0, startIdx: 0, set: 0, reg: 0, depth: 0.35, swell: 0.7, blend: 0.5, speed: 0.5,
		pitchSemis: 0, melSemis: 0, latch: [0, 0, 0, 0], jack: [0, 0, 0, 0], resetGate: 0, gotResetGate: false,
		lastReset: 0, strokeMin: -100, lastStroke: -100, pushing: false, loaded: now);
	~hmAltMap.keysValuesDo { |k, m| ~hmState[m[0]] = m[1].(~hmAltDefaults[k]) };
	~hmPicks = ();
};
~hmReset.value;

// pickup (as 20_sc_spectral / 23_sc_hindsight): an alt value does nothing until its knob moves 0.02 from where its
// stream started; 150 ms quiet = a new stream (Source let go); a jump over 0.2 in a stream (the alt reset: Pitch
// clicked while Source is held) = that setting's default
~hmPick = { |name, v, now|
	var p = ~hmPicks[name], reset = false;
	if(p.notNil and: { now - p[\t] <= 0.15 } and: { (v - p[\last]).abs > 0.2 }, { reset = true });
	if(p.isNil or: { now - p[\t] > 0.15 } or: { reset }, { p = (base: v, live: false) });
	p[\t] = now;
	p[\last] = v;
	if(p[\live].not and: { (v - p[\base]).abs > 0.02 }, { p[\live] = true });
	~hmPicks[name] = p;
	if(reset, { \reset }, { p[\live] })
};

// one control value in: the state changes (the voices follow at the next ~hmCommit)
~hmHandle = { |name, v, now|
	var st = ~hmState, set;
	switch(name,
		\start, { st[\start] = v },
		\size, { st[\set] = ~hmZone.(v, ~hmSets.size, st[\set]) },
		\density, { st[\reg] = ~hmZone.(v, ~hmRegs.size, st[\reg]) },
		\overlap, { st[\depth] = v.clip(0, 1) },
		\window, { st[\swell] = v.clip(0, 1) },
		\blend, { st[\blend] = v.clip(0, 1) },
		\speed, { st[\speed] = v },
		\pitch, { var x = ~hmSemis.(v);
			if((x - st[\pitchSemis]).abs > 0.65, { st[\pitchSemis] = x.round.asInteger }) },
		// the drone buttons: lit = sounding (the latch, whatever its stored state at load); jacks: while high
		\record, { st[\latch][0] = if(v > 0.5, 1, 0) },
		\file, { st[\latch][1] = v.round.asInteger % 2 },
		\source, { st[\latch][2] = if(v > 0.5, 1, 0) },
		\freeze, { st[\latch][3] = if(v > 0.5, 1, 0) },
		\recordgate, { st[\jack][0] = if(v > 0.5, 1, 0); st[\gotLevels] = true },
		\filegate, { st[\jack][1] = if(v > 0.5, 1, 0); st[\gotLevels] = true },
		\freezegate, { st[\jack][3] = if(v > 0.5, 1, 0); st[\gotLevels] = true },
		// sourcegate is also the stock trigger channel (a 10 ms pulse per gate): a level only once uf2_18's other
		// gate levels are seen (every pass); within a pass the level comes last, and the voices follow 1 ms later
		\sourcegate, { if(st[\gotLevels] == true, { st[\jack][2] = if(v > 0.5, 1, 0) }) },
		// Reset: a stroke. The pulse (10 ms, any firmware) starts one of at least 0.12 s; resetgate (uf2_16: the
		// jack high or the button held) holds the push
		\reset, { if(v > 0.5 and: { st[\lastReset] <= 0.5 } and: { (now - st[\loaded]) > 1.0 }, {
				st[\strokeMin] = now + 0.12; st[\lastStroke] = now + 0.12 });
			st[\lastReset] = v },
		\resetgate, { var was = st[\resetGate];
			st[\gotResetGate] = true;
			st[\resetGate] = if(v > 0.5 and: { (now - st[\loaded]) > 1.0 }, 1, 0);
			if(st[\resetGate] == 1 or: { was == 1 }, { st[\lastStroke] = now }) },     // the hold counts from its end
		{
			var m = ~hmAltMap[name], pk;
			if(m.notNil, {
				pk = ~hmPick.(name, v, now);
				if(pk == \reset, { st[m[0]] = m[1].(~hmAltDefaults[name]) }, { if(pk == true, { st[m[0]] = m[1].(v) }) });
			});
		}
	);
	set = ~hmSets[st[\set]];
	st[\startIdx] = ~hmZone.(st[\start], (2 * set[\scale].size) + 1, st[\startIdx].min(2 * set[\scale].size));
	nil
};

// the state at time `now` -> what should sound
~hmPlan = { |now|
	var st = ~hmState, set = ~hmSets[st[\set]], reg = ~hmRegs[st[\reg]], bal = ~hmBalance.(st[\blend]);
	var push = (st[\resetGate] == 1) or: { now < st[\strokeMin] };
	var pump = ~hmPump.(st[\speed]), mode, nOn, ranks, open;
	var mel = (~hmMelodyBase + st[\key] + ~hmScaleNote.(set[\scale], st[\startIdx]) + st[\pitchSemis]).clip(24, 100);
	var drones = 4.collect { |i| if((st[\latch][i] == 1) or: { st[\jack][i] == 1 }, {
		~hmDroneBase + st[\key] + set[\notes][i] }, { nil }) };
	mode = case { push or: { (now - st[\lastStroke]) < ~hmGateHold } } { 2 } { pump[0] > 0 } { 1 } { 0 };
	nOn = reg[\r].sum;
	ranks = reg[\r].collect { |r, i| r * ~hmRankGain[i] * (nOn ** -0.3) };
	open = (if(bal[1] > 0, 1, 0)) + (if(bal[0] > 0, drones.count(_.notNil), 0));
	(mel: if(bal[1] > 0, mel, nil), drones: if(bal[0] > 0, drones, [nil, nil, nil, nil]), dronesOn: drones,
		ranks: ranks, droneLvl: bal[0], melLvl: bal[1], push: if(push, 1, 0), mode: mode, rate: pump[0],
		style: pump[1], open: open)
};

// ---- SynthDefs -----------------------------------------------------------------------------------------------------
// control buses from bus0: 0 pressure (the bellows writes it), 1-4 ranks 16' 8' 4' celeste, 5 melody level,
// 6 drone level, 7 celeste cents, 8 reed breath, 9 width, 10 tune ratio
~hmNBus = 11;
~hmDefs = {
	[
		// one reed of one key (a rank: 16', 8', 4' or the celeste, a second 8' tuned sharp so it beats; only the
		// stops drawn run, so a key on 8' alone costs a quarter of full). The reed swings through its slot; the air
		// through it is radiated as its rate of change. The wind: how loud, how bright (the reed swings wider past the
		// slot), when it speaks at all, a few cents flat when blown hard. hm_reedb (the 8', in every registration)
		// also breathes: air noise, and a chiff as the reed starts to speak
	] ++ [\hm_reed, \hm_reedb].collect { |name, withBreath|
		SynthDef(name, { |out = 0, bus0 = 0, freq = 261.63, gate = 1, isMel = 0, rank = 1, mult = 1, sOff = 0, cel = 0,
			pan = 0, att = 0.04, rel = 0.05, dt = 0|
			var c = In.kr(bus0, ~hmNBus);
			var lvl = Select.kr(isMel, [c[6], c[5]]).lag(0.05) * Select.kr(rank, [c[1], c[2], c[3], c[4]]).lag(0.08);
			var env = EnvGen.kr(Env.asr(att, 1, rel, [2, -3]), gate, doneAction: 2);
			var pk = c[0] * env;
			var a = ((pk - 0.07) / 0.93).clip(0, 1.5);
			var s = 0.2 + (0.4 * a.min(1.3)) + sOff;
			var norm = exp(1.7 * (s - sOff - 0.32));
			var fr = freq * mult * c[10].max(0.5) * (1 - (0.0017 * (pk - 1))) * ((c[7] * cel) + dt).midiratio;
			// The air: a cubic knee (C2; the same spectrum as 0.5 (u + sqrt(u^2 + e^2)) at 2.4x the width, without
			// an audio-rate sqrt), u = sin - s. With q0 = (u + e) / 2e straight from the oscillator's mul / add and
			// q = q0 clipped to 0..1: air = 2e (q^2 (q - q^2 / 2) + max(q0 - 1, 0)); every factor fixed for the
			// block (2e, the level, the derivative's 1 / (2 pi f / sr)) is one control-rate gain. The corners:
			// rounded in a soft wind (mellow), sharp in a hard one (buzzy), and never so sharp that the top harmonics
			// fold back past 24 kHz (aliasing under -55 dB to C7)
			var e = (0.000528 * fr).max(2.4 * (0.05 + (0.22 * (1 - a).clip(0, 1)))), k = 0.5 / e;
			var q0 = SinOsc.ar(fr, 0, k, (e - s) * k), q = q0.clip(0, 1), q2 = q * q;
			var g = a.pow(0.85) * norm * lvl * 0.18 * 4 * e * SampleRate.ir / (2pi * fr);
			var sig = HPZ1.ar((q2 * q2.madd(-0.5, q)) + (q0 - 1).max(0)) * g;
			if(withBreath == 1, {
				var onset = EnvGen.kr(Env.perc(0.004, 0.07), gate);
				sig = sig + (BPF.ar(WhiteNoise.ar, (fr * 3).clip(200, 9000), 0.7) * c[8]
					* ((0.05 * a) + (0.6 * onset * a.min(1))) * Select.kr(isMel, [c[6], c[5]]));
			});
			Out.ar(out, Pan2.ar(sig, (pan * c[9]).clip(-1, 1)));
		})
	} ++ [
		// the bellows: the wind pressure, written to bus0 at control rate. mode 0 = steady wind (a blower), 1 =
		// pumped at `rate` (style 0: one hand, a push 60 % of each stroke then the refill; style 1: two pedals
		// into a reservoir), 2 = strokes from the Reset gate (push). A reservoir: dP/dt = (Q - G P) / tau, G grows
		// with the keys open. The wind = (1 - depth) + depth x P. Its noises (valve clacks, the air) go to mech
		SynthDef(\hm_bellows, { |bus0 = 0, mech = 0, depth = 0.35, rate = 0, style = 0, push = 0, mode = 0, open = 2,
			mechAmt = 0.3|
			var cr = ControlRate.ir, steadyA = Lag.kr(mode < 0.5, 0.5), autoA = Lag.kr((mode > 0.5) * (mode < 1.5), 0.5);
			var gateA = Lag.kr(mode > 1.5, 0.25), sty = Lag.kr(style, 0.5), r = rate.max(0.01);
			var ph = Phasor.kr(0, rate / cr, 0, 1);
			var qHand = (ph < 0.6) * sin(pi * (ph / 0.6).clip(0, 1)) / 0.382;
			var qFoot = (0.2 + (0.8 * sin(2pi * ph).abs)) / 0.7093;
			var pushEnv = EnvGen.kr(Env([0, 1, 0.15, 0], [0.04, 1.6, 0.06], [2, -3, -2], releaseNode: 2), push);
			var g = 0.85 + (0.075 * open.lag(0.2));
			var q = (steadyA * g) + (autoA * ((qHand * (1 - sty)) + (qFoot * sty))) + (gateA * 2 * pushEnv);
			var tau = (steadyA * 0.3) + (autoA * (((0.3 / r).clip(0.03, 0.15) * (1 - sty)) + ((0.4 / r).clip(0.05, 0.3) * sty)))
				+ (gateA * 0.18);
			var p = OnePole.kr(q / g, exp((g * -1) / (tau.max(0.03) * cr))).clip(0, 1.8);
			var d = depth.lag(0.1);
			var wind = ((1 - d) + (d * p)) * (1 + (LFNoise2.kr(3) * 0.01 * (autoA + gateA)));
			var stroke = (autoA * (HPZ1.kr(Select.kr(sty > 0.5, [ph, (ph * 2).frac])) < 0)) + (gateA * (HPZ1.kr(push) > 0));
			var clack = BPF.ar(WhiteNoise.ar * EnvGen.ar(Env.perc(0.001, 0.035), T2A.ar(stroke > 0)), 900, 0.7) * 1.6
				+ (SinOsc.ar(95) * EnvGen.ar(Env.perc(0.002, 0.08), T2A.ar(stroke > 0)) * 0.4);
			var air = BPF.ar(PinkNoise.ar, 700, 1.2) * q.lag(0.05) * (autoA + gateA) * 0.05;
			ReplaceOut.kr(bus0, wind);
			Out.ar(mech, Pan2.ar((clack + air) * d * mechAmt.lag(0.1) * 0.25, -0.3));
		}),
		// a key or stop knob: a wooden knock, and for a stop the air rushing in
		SynthDef(\hm_click, { |mech = 0, freq = 1800, amp = 0.1, rush = 0, pan = 0|
			var n = BPF.ar(WhiteNoise.ar, freq, 0.5) * EnvGen.ar(Env.perc(0.0005, 0.012)) * 3;
			var t = SinOsc.ar(freq * 0.37) * EnvGen.ar(Env.perc(0.001, 0.03));
			var r = BPF.ar(PinkNoise.ar, 1200, 1.5) * EnvGen.ar(Env.perc(0.02, 0.25)) * rush;
			Line.kr(0, 1, 0.35, doneAction: 2);
			Out.ar(mech, Pan2.ar(((n + (t * 0.3)) * amp) + (r * amp * 0.6), pan));
		}),
		// the case (a nasal reed-chamber colour, wood), the swell shutter, the noises, the room, a soft clip
		SynthDef(\hm_out, { |reed = 0, mech = 0, swell = 0.7, room = 0.3|
			var x = In.ar(reed, 2), w = swell.lag(0.08), rm = room.lag(0.1), y, l, r, c, d;
			x = BPeakEQ.ar(x, 1150, 0.8, 5);
			x = BPeakEQ.ar(x, 2700, 1.0, 3);
			x = LPF.ar(x, 700 * (24 ** w), 0.3 + (0.7 * w));
			y = x + In.ar(mech, 2);
			#l, r = FreeVerb2.ar(y[0], y[1], rm * 0.55, 0.7, 0.45);
			y = [l, r];
			// soft clip: linear to 0.7, then towards 1 without ever pinning
			c = y.clip(-0.7, 0.7);
			d = y - c;
			y = c + (d * 0.3 / (0.3 + d.abs));
			Out.ar(0, y);
		})
	]
};

// ---- voices: the plan -> messages (~hmSend: the server live, a score in the tests) ---------------------------------
~hmVoices = (mel: nil, drones: [nil, nil, nil, nil]);     // each a key: (note, ids of its reeds, ...)
~hmSent = ();                                             // bus values and bellows settings last sent
~hmCtx = (root: 0, bus0: 0, reed: 0, mech: 0, gHead: 10, gKeys: 11, bellows: 1000, out: 1001, nextID: 2000);
~hmNewID = { ~hmCtx[\nextID] = ~hmCtx[\nextID] + 1; ~hmCtx[\nextID] };
// each reed a cent or two off, the same every time for a note
~hmDetunes = { |note| 4.collect { |i| ((((note.asInteger * 7919) + (i * 104729)) % 1000) / 1000 - 0.5) * 3 } };
~hmLog = { |text| if(~hmQuiet != true, { ("sc_harmonium " ++ text).postln }) };

// a key = one reed synth per stop drawn: [mult, slot offset, celeste] for 16', 8', 4', celeste (the 16' reed is
// a little mellower, the 4' a little brighter)
~hmRankSpec = [[0.5, -0.06, 0], [1, 0, 0], [2, 0.02, 0], [1, 0, 1]];
~hmStartRank = { |vo, r|
	var id = ~hmNewID.value, sp = ~hmRankSpec[r], lo = (vo[\note] - 36).clip(0, 48) / 48;
	~hmSend.([\s_new, if(r == 1, \hm_reedb, \hm_reed), id, 0, ~hmCtx[\gKeys], \out, ~hmCtx[\reed], \bus0, ~hmCtx[\bus0],
		\freq, vo[\note].midicps, \isMel, vo[\isMel], \rank, r, \mult, sp[0], \sOff, sp[1], \cel, sp[2],
		\pan, vo[\pan] + (0.5 * vo[\celSide] * sp[2]),
		\att, if(vo[\isMel] == 1, 0.06 - (0.035 * lo), 0.12 - (0.06 * lo)), \rel, 0.06 - (0.03 * lo),
		\dt, vo[\dt][r] / 100]);
	vo[\ids][r] = id;
};
~hmStartKey = { |note, isMel, pan, celSide, active|
	var vo = (note: note, isMel: isMel, pan: pan, celSide: celSide, ids: [nil, nil, nil, nil], dt: ~hmDetunes.(note));
	active.do { |on, r| if(on, { ~hmStartRank.(vo, r) }) };
	vo
};
~hmStopKey = { |vo| vo[\ids].do { |id| if(id.notNil, { ~hmSend.([\n_set, id, \gate, 0]) }) } };
// new stops: the ranks drawn start (a stop's reeds speak like a key), the ones pushed in stop
~hmSyncRanks = { |vo, active|
	4.do { |r|
		if(active[r] and: { vo[\ids][r].isNil }, { ~hmStartRank.(vo, r) });
		if(active[r].not and: { vo[\ids][r].notNil }, { ~hmSend.([\n_set, vo[\ids][r], \gate, 0]); vo[\ids][r] = nil });
	};
};
~hmClick = { |freq, amp, rush, pan|
	var m = ~hmState[\mech];
	if(m > 0.001, { ~hmSend.([\s_new, \hm_click, ~hmNewID.value, 0, ~hmCtx[\gHead], \mech, ~hmCtx[\mech],
		\freq, freq, \amp, amp * m, \rush, rush, \pan, pan]) });
};
~hmBusSet = { |i, v| if(~hmSent[i] != v, { ~hmSent[i] = v; ~hmSend.([\c_set, ~hmCtx[\bus0] + i, v]) }) };
~hmBellowsSet = { |k, v| if(~hmSent[k] != v, { ~hmSent[k] = v; ~hmSend.([\n_set, ~hmCtx[\bellows], k, v]) }) };
~hmOutSet = { |k, v| if(~hmSent[k] != v, { ~hmSent[k] = v; ~hmSend.([\n_set, ~hmCtx[\out], k, v]) }) };

~hmLast = ();
~hmCommit = { |now|
	var st = ~hmState, pl = ~hmPlan.(now), v = ~hmVoices, w = st[\width], active = pl[\ranks].collect { |r| r > 0 };
	// shared values
	pl[\ranks].do { |r, i| ~hmBusSet.(1 + i, r) };
	~hmBusSet.(5, pl[\melLvl]);
	~hmBusSet.(6, pl[\droneLvl]);
	~hmBusSet.(7, st[\celeste] / 100);
	~hmBusSet.(8, st[\air]);
	~hmBusSet.(9, w);
	~hmBusSet.(10, (st[\tune] / 100).midiratio);
	[\depth, st[\depth], \rate, pl[\rate], \style, pl[\style], \push, pl[\push], \mode, pl[\mode], \open, pl[\open],
		\mechAmt, st[\mech]].pairsDo { |k, x| ~hmBellowsSet.(k, x) };
	~hmOutSet.(\swell, st[\swell]);
	~hmOutSet.(\room, st[\room]);
	// the melody: a new note = a key change (the old reed stops, the new one speaks)
	if(v[\mel].isNil.not and: { v[\mel][\note] != pl[\mel] }, {
		~hmStopKey.(v[\mel]);
		if(pl[\mel].notNil, { ~hmClick.(2400, 0.08, 0, 0) });
		v[\mel] = nil });
	if(pl[\mel].notNil and: { v[\mel].isNil }, {
		v[\mel] = ~hmStartKey.(pl[\mel], 1, -0.15, 1, active);
		~hmClick.(1700, 0.16, 0, 0) });
	// the drones
	4.do { |i|
		var cur = v[\drones][i], want = pl[\drones][i];
		if(cur.notNil and: { cur[\note] != want }, {
			~hmStopKey.(cur);
			if(want.isNil, { ~hmClick.(330, 0.24, 0.4, ~hmDronePan[i]) });
			v[\drones][i] = nil });
		if(want.notNil and: { v[\drones][i].isNil }, {
			v[\drones][i] = ~hmStartKey.(want, 0, ~hmDronePan[i], ~hmDronePan[i].sign.neg, active);
			if(cur.isNil, { ~hmClick.(330, 0.24, 1, ~hmDronePan[i]) }) });
	};
	// the stops on every sounding key
	([v[\mel]] ++ v[\drones]).do { |vo| if(vo.notNil, { ~hmSyncRanks.(vo, active) }) };
	// the log (zz_sc_log): every change a player would want to know about
	[[\set, { "drone set " ++ (st[\set] + 1) ++ " " ++ ~hmSets[st[\set]][\name] }],
		[\reg, { "stops " ++ (st[\reg] + 1) ++ " " ++ ~hmRegs[st[\reg]][\name] }],
		[\key, { "key " ++ ~hmKeyNames[st[\key]] }],
		[\mode, { "wind " ++ ["steady", "pumped", "gate strokes"][pl[\mode]] }],
		[\style, { if(pl[\mode] == 1, { "pumping by " ++ ["hand", "foot"][pl[\style]] }, nil) }],
		[\drones, { "drones " ++ pl[\dronesOn].collect { |n, i| if(n.isNil, "-", (i + 1).asString) }.join }]
	].do { |e|
		var now_ = switch(e[0], \set, { st[\set] }, \reg, { st[\reg] }, \key, { st[\key] }, \mode, { pl[\mode] },
			\style, { [pl[\mode], pl[\style]] }, \drones, { pl[\dronesOn].collect(_.notNil) });
		if(~hmLast[e[0]] != now_, { var t = e[1].value; ~hmLast[e[0]] = now_; if(t.notNil, { ~hmLog.(t) }) });
	};
};

// the start: groups, buses, the bellows and the output (ids from ~hmCtx; the live start and the tests share it)
~hmStart = {
	~hmVoices = (mel: nil, drones: [nil, nil, nil, nil]);
	~hmSent = ();
	~hmLast = ();
	~hmSend.([\g_new, ~hmCtx[\gHead], 0, ~hmCtx[\root]]);
	~hmSend.([\g_new, ~hmCtx[\gKeys], 3, ~hmCtx[\gHead]]);
	~hmSend.([\c_set, ~hmCtx[\bus0], 1] ++ ((1..(~hmNBus - 1)).collect { |i| [~hmCtx[\bus0] + i, 0] }.flatten));
	~hmSend.([\s_new, \hm_bellows, ~hmCtx[\bellows], 0, ~hmCtx[\gHead], \bus0, ~hmCtx[\bus0], \mech, ~hmCtx[\mech]]);
	~hmSend.([\s_new, \hm_out, ~hmCtx[\out], 3, ~hmCtx[\gKeys], \reed, ~hmCtx[\reed], \mech, ~hmCtx[\mech]]);
};

if(~nrtTest.isNil, {
	s.waitForBoot({
		var names = [\start, \size, \density, \overlap, \window, \blend, \speed, \pitch, \record, \file, \source,
			\freeze, \recordgate, \filegate, \sourcegate, \freezegate, \reset, \resetgate, \start_alt, \size_alt,
			\density_alt, \overlap_alt, \window_alt, \blend_alt, \pitch_alt];
		var pending = false;
		~hmDefs.value.do(_.add);
		s.sync;
		~hmCtx = (root: 1, bus0: Bus.control(s, ~hmNBus).index, reed: Bus.audio(s, 2).index, mech: Bus.audio(s, 2).index,
			gHead: s.nextNodeID, gKeys: s.nextNodeID, bellows: s.nextNodeID, out: s.nextNodeID, nextID: 0);
		~hmNewID = { s.nextNodeID };
		~hmSend = { |msg| s.sendMsg(*msg) };
		~hmReset.(Main.elapsedTime);
		~hmStart.value;
		s.sync;
		// every message changes the state; the voices follow once the pass's bundle is in (1 ms), and 50 times a
		// second anyway (a stroke's end, the bellows going back to Speed after the gates stop)
		names.do { |name|
			OSCdef(("hm_" ++ name).asSymbol, { |msg|
				~hmHandle.(name, msg[1], Main.elapsedTime);
				if(pending.not, { pending = true;
					SystemClock.sched(0.001, { pending = false; ~hmCommit.(Main.elapsedTime); nil }) });
			}, ("/neb/" ++ name).asSymbol, recvPort: 3000);
		};
		SystemClock.sched(0.02, { ~hmCommit.(Main.elapsedTime); 0.02 });
		SystemClock.sched(4, { if(~hmState[\gotResetGate].not, {
			"sc_harmonium no resetgate yet: a Reset gate pushes for 0.12 s (firmware uf2_16 holds the push)".postln });
			nil });
		// the CPU in the log (zz_sc_log): after 20 s, then whenever it passes 70 % (at most once every 10 s), with
		// what was sounding (keys x stops), so a hardware run says what the module can carry
		SystemClock.sched(20, { var pl = ~hmPlan.(Main.elapsedTime), keys, stops, lastHigh = ~hmCpuLogged ? -100;
			keys = (if(pl[\mel].notNil, 1, 0)) + pl[\drones].count(_.notNil);
			stops = pl[\ranks].count { |r| r > 0 };
			if(~hmCpuFirst != true or: { s.peakCPU > 70 and: { Main.elapsedTime - lastHigh > 10 } }, {
				~hmCpuFirst = true;
				~hmCpuLogged = Main.elapsedTime;
				("sc_harmonium cpu " ++ s.avgCPU.round(0.1) ++ " % (peak " ++ s.peakCPU.round(0.1) ++ "), " ++ keys
					++ " keys x " ++ stops ++ " stops").postln });
			1 });
		"25_sc_harmonium running".postln;
	});
});
