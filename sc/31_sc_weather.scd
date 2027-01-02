// nebconfigbegin
// speedsteps,hold
// start_alt,1
// window_alt,0.4
// blend_alt,0.5
// nebconfigend
/*
31_sc_weather: Weather, atmospherics from noise. Four layers (wind, rain, sea, thunder) in four scenes on File, one
set of knob roles across them: Speed = how hard it blows / rains / breaks, Start = near or far, Size = the space,
Density = the detail, Overlap = gustiness, Window = the surface. The wind's openings howl in tune (Pitch, 1V/oct),
your sound can be put out in it (Blend), Source takes you indoors. After the owner's pick from the atmospherics ideas
(2027-01-01, "Weather please"); two walk-through rounds, all recommended (docs/WEATHER.md). MIT.
Firmware: uf2_17 (speedsteps,hold: Speed's raw steps, its position held; uf2_19 counts every step), uf2_20 (the Speed
jack alone as speedcv = gusts). Older firmware: intensity follows Speed's position.

  Speed (encoder) intensity: calm .. gale / downpour / heavy swell (40 detents end to end, faster spun; the ends stop)
  Speed jack      (uf2_20) gusts: + blows harder, - calmer (an LFO or an envelope)
  Pitch           the howl's tuning, 1V/oct in semitones (click = C; the openings sound root, fifth, octave, twelfth)
  Start           near (close, bright) .. far (distant, dark, more of the space)
  Size            the space: open ground .. among trees and walls .. a valley (echoes)
  Density         detail: wind turbulence; rain = big sparse drops .. fine dense rain; sea = long swell .. short chop
  Overlap         gustiness: steady .. wild (wind gusts, rain squalls, uneven waves)
  Window          surface: rain on leaves .. roof .. tent .. water; the beach sand .. shingle
  Blend           your sound out in the weather (wavering in the wind, pushed back by Start)
  Record          change: lit = the weather changes on its own (intensity wanders, fronts pass)
  File            the next scene (a 5 s crossfade): WIND, RAIN, SEA, STORM
  Source          indoors: lit = through a window (muffled, rain on the glass, the wind in the frame, a room)
  Reset           the scene's event: WIND a blast, RAIN a cloudburst, SEA a big wave, STORM thunder close by
  Freeze          hold: the weather stops changing where it is (drops still fall, waves still break)
  alt (hold Source; each acts once its knob moves): Start / Size / Density / Overlap = the wind / rain / sea /
    thunder levels (from the scene's mix; the next scene starts again from its own), Window = howl (how much the
    wind sings), Blend = stereo width, Pitch = fine tune (up to a semitone); alt Speed = the module's input gain

How it is built: ~wxHandle (the state, from OSC /neb/<name> on port 3000) and ~wxTick (50 Hz: the scene crossfade,
Record's wander, the waves' and thunder's timing, the synths' settings through ~wxSend), so tools/sc_weather_tests.py
renders exactly what the module plays. Seven synths in order: wx_sky (intensity and gusts to a control bus), wx_wind,
wx_rain, wx_sea, wx_thunder (to the weather bus; each paused while its level is 0), wx_in (the input, wavering),
wx_out (distance, space, indoors, width, a soft clip). With ~nrtTest set only the functions and SynthDefs are defined.
*/

// ---- tables and curves ---------------------------------------------------------------------------------------------
~wxScenes = [
	(name: "WIND", mix: [1.0, 0, 0, 0], ev: "blast"),
	(name: "RAIN", mix: [0.35, 1.0, 0, 0], ev: "cloudburst"),
	(name: "SEA", mix: [0.4, 0, 1.0, 0], ev: "big wave"),
	(name: "STORM", mix: [0.9, 0.9, 0.7, 1.0], ev: "thunder")
];
~wxLayers = [\wind, \rain, \sea, \thunder];
~wxXfade = 5.0;                 // s: a scene change
~wxStep = 1 / 160;              // intensity per raw step (4 a detent: 40 detents calm .. full)
~wxAltLayer = (start_alt: 0, size_alt: 1, density_alt: 2, overlap_alt: 3);
~wxAltMap = (window_alt: [\howl, 0.4], blend_alt: [\width, 0.5], pitch_alt: [\tune, 0]);
~wxPeriod = { |d| 14 * ((3.5 / 14) ** d.clip(0, 1)) };                 // the waves: 14 s .. 3.5 s
// Pitch -> the howl's root (Hz): semitones from C3 at the click (0.6), 1V/oct; folded into 65 .. 520 Hz
~wxRoot = { |p, tune = 0|
	var semis = ((p - 0.6) * 60).round, f = 130.8128 * (2 ** ((semis + tune.clip(0, 1)) / 12));
	while({ f < 65 }, { f = f * 2 });
	while({ f >= 520 }, { f = f / 2 });
	f
};
~wxWidth = { |v| v = v.clip(0, 1); if(v < 0.5, { v * 2 }, { 1 + ((v - 0.5) * 1.2) }) };   // 0 .. 1 (noon) .. 1.6
~wxNames = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"];

~wxReset = { |now = 0|
	var m = ~wxScenes[0][\mix];
	~wxState = (int: 0.4, speed: nil, gotSteps: false, gotCv: false, cv: 0,
		start: 0.2, size: 0.3, density: 0.5, overlap: 0.5, window: 0.3, blend: 0, pitch: 0.6,
		scene: 0, from: m.copy, to: m.copy, tX: -100, over: [nil, nil, nil, nil],
		rec: 0, frz: 0, ind: 0, lastReset: 0, fileState: 0, events: 0,
		wI: 0, drift: [0, 0, 0, 0], front: 0, frontT: nil, frontDur: 60, frontAmp: 0, nextFront: now + 90 + 150.rand,
		nextWave: now + 0.5, waveSize: nil, waves: 0, wv: 0, nextThunder: now + 4 + 8.rand, lastThunder: -100,
		thunders: 0, th: 0, pend: [], tTick: nil, loaded: now);
	~wxAltMap.keysValuesDo { |k, a| ~wxState[a[0]] = a[1] };
	~wxPicks = ();
};

// pickup (as 30_sc_helix): an alt value acts once its knob moves 0.02; 150 ms quiet = a new stream; a jump over 0.2 in
// a stream (the alt reset) = the default
~wxPick = { |name, v, now|
	var p = ~wxPicks[name], reset = false;
	if(p.notNil and: { now - p[\t] <= 0.15 } and: { (v - p[\last]).abs > 0.2 }, { reset = true });
	if(p.isNil or: { now - p[\t] > 0.15 } or: { reset }, { p = (base: v, live: false) });
	p[\t] = now;
	p[\last] = v;
	if(p[\live].not and: { (v - p[\base]).abs > 0.02 }, { p[\live] = true });
	~wxPicks[name] = p;
	if(reset, { \reset }, { p[\live] })
};

// the layers' levels now: the scene crossfade (a smoothstep over 5 s), the alt overrides, Record's drift
~wxMix = { |now|
	var st = ~wxState, x = ((now - st[\tX]) / ~wxXfade).clip(0, 1), sm = x * x * (3 - (2 * x));
	4.collect { |k|
		var v = st[\over][k] ?? { st[\from][k] + ((st[\to][k] - st[\from][k]) * sm) };
		(v * (1 + st[\drift][k])).clip(0, 1)
	}
};
~wxIntensity = { var st = ~wxState; (st[\int] + st[\wI] + st[\front]).clip(0, 1) };

// the scene's event (Reset), as messages for the tick to send
~wxEvent = { |now|
	var st = ~wxState, mix = ~wxMix.(now), i = ~wxIntensity.value;
	switch(st[\scene],
		0, { st[\pend] = st[\pend].add([\sky, \t_blast, 1]); st[\events] = st[\events] + 1 },
		1, { st[\pend] = st[\pend].add([\sky, \t_burst, 1]); st[\events] = st[\events] + 1 },
		2, { if(mix[2] > 0.001, { ~wxWave.(now, ((0.45 + (0.75 * i)) * 1.3).min(1.3)); st[\events] = st[\events] + 1 }) },
		3, { if(mix[3] > 0.001, { ~wxThunder.(now, 0.12.rand); st[\events] = st[\events] + 1 }) }
	);
};

// a wave (size 0 .. 1.3): the two voices take turns
~wxWave = { |now, size|
	var st = ~wxState, v = st[\wv];
	st[\pend] = st[\pend].add([\sea, ("s" ++ v).asSymbol, size, ("b" ++ v).asSymbol, 1.0 + (1.4 * size.min(1)),
		("wt" ++ v).asSymbol, 2.0 + (3.0 * size.min(1)), ("p" ++ v).asSymbol, 0.6.rand2, ("t_w" ++ v).asSymbol, 1]);
	st[\wv] = 1 - v;
	st[\waves] = st[\waves] + 1;
};

// thunder (distance 0 = overhead .. 1 = far off; Start pushes it further): the two voices take turns
~wxThunder = { |now, dist|
	var st = ~wxState, v = st[\th], d = (dist + (0.5 * st[\start].clip(0, 1) * (1 - dist))).clip(0, 1);
	st[\pend] = st[\pend].add([\thunder, ("d" ++ v).asSymbol, d, ("p" ++ v).asSymbol, 0.7.rand2,
		("ts" ++ v).asSymbol, 0.7 + 0.8.rand, ("t_t" ++ v).asSymbol, 1]);
	st[\th] = 1 - v;
	st[\thunders] = st[\thunders] + 1;
	st[\lastThunder] = now;
};

// one control value in
~wxHandle = { |name, v, now|
	var st = ~wxState, primed = (now - st[\loaded]) > 1.0;
	switch(name,
		// Speed: raw steps (uf2_17 speedsteps,hold), 4 a detent; spun fast a step counts up to 2.5 times
		\speedsteps, { st[\gotSteps] = true;
			if(v != 0, { st[\int] = (st[\int] + (v * ~wxStep * (1 + (0.5 * (v.abs - 1).clip(0, 3))))).clip(0, 1) }) },
		\speedcv, { st[\gotCv] = true; st[\cv] = v.clip(-1, 1) },
		\speed, { st[\speed] = v },
		\pitch, { st[\pitch] = v },
		\start, { st[\start] = v.clip(0, 1) },
		\size, { st[\size] = v.clip(0, 1) },
		\density, { st[\density] = v.clip(0, 1) },
		\overlap, { st[\overlap] = v.clip(0, 1) },
		\window, { st[\window] = v.clip(0, 1) },
		\blend, { st[\blend] = v.clip(0, 1) },
		// the latches are the states (their lights show them)
		\record, { st[\rec] = if(v > 0.5, 1, 0) },
		\freeze, { st[\frz] = if(v > 0.5, 1, 0) },
		\source, { st[\ind] = if(v > 0.5, 1, 0) },
		\reset, { if(v > 0.5 and: { st[\lastReset] <= 0.5 } and: { primed }, { ~wxEvent.(now) });
			st[\lastReset] = v },
		// File: the next scene, crossfading from where the levels are now (the alt overrides end)
		\filestate, { var b = if(v > 0.5, 1, 0);
			if(primed and: { b == 1 } and: { st[\fileState] == 0 }, {
				st[\from] = ~wxMix.(now).collect { |x, k| x / (1 + st[\drift][k]).max(0.01) };
				st[\scene] = (st[\scene] + 1) % ~wxScenes.size;
				st[\to] = ~wxScenes[st[\scene]][\mix].copy;
				st[\over] = [nil, nil, nil, nil];
				st[\tX] = now });
			st[\fileState] = b },
		{
			var k = ~wxAltLayer[name], a = ~wxAltMap[name], pk;
			if(k.notNil or: { a.notNil }, {
				pk = ~wxPick.(name, v, now);
				if(k.notNil, {
					// a layer level: from the scene's mix until the knob moves; the alt reset = the scene's mix again
					if(pk == \reset, { st[\over][k] = nil }, { if(pk == true, { st[\over][k] = v.clip(0, 1) }) });
				}, {
					if(pk == \reset, { st[a[0]] = a[1] }, { if(pk == true, { st[a[0]] = v.clip(0, 1) }) });
				});
			});
		}
	);
	nil
};

// the weather moving on its own (Record) and the waves' and thunder's timing
~wxWeather = { |now|
	var st = ~wxState, dt, mix, i, rate, g;
	dt = if(st[\tTick].isNil, 0, { (now - st[\tTick]).clip(0, 0.1) });
	st[\tTick] = now;
	// Speed without uf2_17's steps (after 2 s without any): intensity = Speed's position
	if(st[\gotSteps].not and: { st[\speed].notNil } and: { now - st[\loaded] > 2 }, { st[\int] = st[\speed].clip(0, 1) });
	if(st[\frz] == 0, {
		if(st[\rec] == 1, {
			// the wander: intensity (about +-0.18, 40 s) and each layer's share (+-0.2, 70 s), Ornstein-Uhlenbeck
			st[\wI] = st[\wI] - (st[\wI] * dt / 40) + (0.18 * sqrt(2 * dt / 40) * ~wxGauss.value);
			st[\wI] = st[\wI].clip(-0.4, 0.4);
			st[\drift] = st[\drift].collect { |d| (d - (d * dt / 70) + (0.2 * sqrt(2 * dt / 70) * ~wxGauss.value)).clip(-0.5, 0.5) };
			// a front now and then (every 2 to 6 minutes): a swell of intensity over a minute or so
			if(st[\frontT].isNil and: { now >= st[\nextFront] }, {
				st[\frontT] = now; st[\frontDur] = 50 + 50.rand; st[\frontAmp] = 0.2 + 0.15.rand;
				st[\nextFront] = now + st[\frontDur] + 120 + 240.rand });
			if(st[\frontT].notNil, { var x = (now - st[\frontT]) / st[\frontDur];
				if(x >= 1, { st[\frontT] = nil; st[\front] = 0 }, { st[\front] = st[\frontAmp] * sin(pi * x).squared }) });
		}, {
			// Record off: everything settles back (8 s)
			var k = exp(dt.neg / 8);
			st[\wI] = st[\wI] * k; st[\front] = st[\front] * k; st[\frontT] = nil;
			st[\drift] = st[\drift] * k;
		});
	});
	mix = ~wxMix.(now);
	i = ~wxIntensity.value;
	g = st[\overlap];
	// the sea: a wave every period (Density), uneven with Overlap; Freeze keeps the size where it was
	if(mix[2] > 0.001, {
		if(now >= st[\nextWave], {
			if(st[\frz] == 0 or: { st[\waveSize].isNil }, {
				st[\waveSize] = ((0.1 + (0.9 * i)) * (1 + (g * 0.5 * 1.0.rand2))).clip(0.05, 1.2) });
			~wxWave.(now, st[\waveSize]);
			st[\nextWave] = now + (~wxPeriod.(st[\density]) * (1 + ((0.1 + (0.3 * g)) * 1.0.rand2)));
		});
	}, { st[\nextWave] = now + 0.5 });
	// thunder: random, more often with the thunder level and the intensity (at least 4 s apart)
	if(mix[3] > 0.001, {
		if(now >= st[\nextThunder], {
			~wxThunder.(now, 0.25 + 0.75.rand);
			rate = mix[3] * (0.015 + (0.08 * i));
			st[\nextThunder] = now + (1.0.rand.max(1e-4).log.neg / rate).clip(4, 120);
		});
	}, { st[\nextThunder] = now + 2 + 4.rand });
	mix
};
~wxGauss = { var a = 1.0.rand.max(1e-9), b = 1.0.rand; sqrt(-2 * log(a)) * cos(2pi * b) };

// the state -> each synth's settings
~wxPlan = { |now, mix|
	var st = ~wxState, i = ~wxIntensity.value, root = ~wxRoot.(st[\pitch], st[\tune]);
	(int: i, cv: st[\cv], gust: st[\overlap], det: st[\density], frz: st[\frz], surf: st[\window],
		lw: mix[0], lr: mix[1], ls: mix[2], lt: mix[3], howl: st[\howl], root: root,
		far: st[\start], size: st[\size], ind: st[\ind], width: ~wxWidth.(st[\width]), blend: st[\blend])
};

// ---- the SynthDefs -------------------------------------------------------------------------------------------------
~wxDefs = {
	[
		// intensity and gusts -> the control bus: [wind L, wind R (the gust arrives 0.35 s later), rain, gust]
		SynthDef(\wx_sky, { |sky = 100, seed = 1, int = 0.4, cv = 0, gust = 0.5, det = 0.5, frz = 0, t_blast = 0, t_burst = 0|
			var i, tr, slow, fast, gu, sq, blast, burst, w, r;
			RandSeed.ir(1, seed);
			i = (int.lag(0.6) + (cv.lag(0.05) * 0.5)).clip(0, 1.2);
			tr = 0.5 + (3.5 * det.lag(0.3));
			slow = (LFNoise2.kr(0.07) * 0.6) + (LFNoise2.kr(0.23) * 0.4);
			fast = (LFNoise2.kr(tr) * 0.45) + (LFNoise1.kr(tr * 2.3) * 0.15);
			gu = Gate.kr((slow + fast) * gust.lag(0.3), 1 - frz);
			sq = Gate.kr(LFNoise2.kr(0.05) * gust.lag(0.3), 1 - frz);
			blast = EnvGen.kr(Env([0, 1, 0], [0.3, 3.5], [2, -4]), t_blast) * 0.7;
			burst = EnvGen.kr(Env([0, 1, 1, 0], [2, 4, 6], [2, 0, -2]), t_burst) * 0.6;
			w = (0.04 + (i * (1 + (gu * 0.9))) + blast).clip(0, 1.5);
			r = ((i * (1 + (sq * 0.5))) + burst).clip(0, 1.4);
			Out.kr(sky, [w, DelayN.kr(w, 0.5, 0.35), r, gu]);
		}),
		// wind: the rush, the buffeting, four openings howling (root, fifth, octave, twelfth), three whistles in the
		// gaps (the same series, higher), leaves rustling
		SynthDef(\wx_wind, { |out = 4, sky = 100, seed = 2, lvl = 0, howl = 0.4, root = 130.81, surf = 0.3|
			var s = In.kr(sky, 4), w = s[0..1], lv = lvl.lag(0.3), hw = howl.lag(0.2), rt = root.lag(0.1), bend;
			var rush, buf, hl, wh, lw, rus, pn, wn;
			RandSeed.ir(1, seed);
			// (one pink and one white noise a side feed every filter: the bands they pick out are independent enough)
			pn = PinkNoise.ar([1, 1]);
			wn = WhiteNoise.ar([1, 1]);
			rush = BPF.ar(pn, (250 + (2200 * w.squared)).min(4500), 1.1) * (0.05 + (w * 0.5));
			buf = LPF.ar(BrownNoise.ar([1, 1]), 90 + (250 * w)) * w.squared * 0.2 * (0.7 + (0.3 * LFNoise2.kr([7, 9])));
			bend = 2 ** ((w - 0.6) * 0.08);
			hl = [1, 1.5, 2, 3].collect { |m, k|
				var a = ((w - [0.2, 0.35, 0.5, 0.65][k]) / 0.35).clip(0, 1).squared
					* (0.6 + (0.4 * LFNoise2.kr([0.3, 0.37] + (0.1 * k))));
				Resonz.ar(pn, rt * m * bend, 0.012) * a * [1, 0.8, 0.6, 0.45][k]
			}.sum * hw * ~wxGainHowl;
			wh = [6, 8, 12].collect { |m, k|
				var a = ((w - [0.6, 0.75, 0.9][k]) / 0.3).clip(0, 1).squared;
				Resonz.ar(wn, rt * m * bend * (1 + (0.004 * LFNoise2.kr([3, 3.4]))), 0.004) * a
			}.sum * hw * ~wxGainWhistle;
			lw = 0.3 + (0.7 * (1 - (surf.lag(0.3) * 3)).clip(0, 1));
			rus = BPF.ar(wn * Decay.ar(Dust.ar(20 + (800 * w.squared)), 0.003), 4000, 1.2)
				* w.squared * lw * ~wxGainRustle;
			Out.ar(out, (rush + buf + hl + wh + rus) * lv * ~wxGainWind);
		}),
		// rain: drops (three voices a side, taking turns) on four surfaces (leaves, roof, tent, water) and the wash of
		// the drops too many and far to hear one by one; Density = big sparse drops .. fine dense rain
		SynthDef(\wx_rain, { |out = 4, sky = 100, seed = 3, lvl = 0, det = 0.5, surf = 0.3|
			var s = In.kr(sky, 4), r = s[2], lv = lvl.lag(0.3), d = det.lag(0.3), sf = surf.lag(0.3), wts, rate, amp;
			var drops, wash, fA, decA, gA, g2, gT, tdec, gW;
			RandSeed.ir(1, seed);
			wts = 4.collect { |k| (1 - ((sf * 3) - k).abs).clip(0, 1) };
			rate = r.squared * (30 + (1400 * d.squared));
			amp = r.pow(0.8) / (rate + 1).sqrt;
			// one drop model whose settings glide between the surfaces: a main mode (leaves 2.3 kHz short, a roof
			// 650 Hz, a tent 160 Hz thud), the roof's second mode, a noise tick (leaves, water), a rising bubble (water)
			fA = exp((wts * [2300, 650, 160, 1200].log).sum);
			decA = (wts * [0.004, 0.03, 0.045, 0.01]).sum;
			gA = (wts * [~wxGainLeaves, ~wxGainRoof, 3 * ~wxGainTent, 0]).sum;
			g2 = wts[1] * 0.6 * ~wxGainRoof;
			gT = (wts[0] * 4.5 * ~wxGainLeaves) + (wts[3] * 4 * ~wxGainWater);
			tdec = (wts * [0.006, 0.003, 0.003, 0.003]).sum;
			gW = wts[3] * 6 * ~wxGainWater;
			drops = 2.collect {
				var trig = Dust.ar(rate), hn = HPF.ar(WhiteNoise.ar, 2500);
				2.collect { |v|
					var tv = PulseDivider.ar(trig, 2, v), f = TExpRand.ar(1, 2, tv), x = tv * TRand.ar(0.3, 1, tv) * amp;
					(Ringz.ar(x, fA * f, decA) * gA) + (Ringz.ar(x, 1750 * f, 0.012) * g2)
						+ (hn * Decay2.ar(x, 0.0003, tdec) * gT)
						+ (SinOsc.ar(1000 * f.squared * (1 + (0.9 * (1 - Decay.ar(tv, 0.02).min(1))))) * Decay2.ar(x, 0.0005, 0.012) * gW)
				}.sum
			};
			wash = BPF.ar(PinkNoise.ar([1, 1]), (wts * [5500, 2600, 900, 3200]).sum, 1.3) * r.pow(1.5) * (0.2 + (0.8 * d))
				* ~wxGainWash;
			Out.ar(out, (drops + wash) * lv * ~wxGainRain);
		}),
		// the sea: waves on two voices (a swelling rumble, the crash, the backwash over sand or shingle) over a bed of
		// surf
		SynthDef(\wx_sea, { |out = 4, seed = 4, lvl = 0, int = 0.4, surf = 0.3, t_w0 = 0, t_w1 = 0, s0 = 0.5, s1 = 0.5,
			b0 = 2, b1 = 2, wt0 = 3, wt1 = 3, p0 = 0, p1 = 0|
			var lv = lvl.lag(0.3), sh = surf.lag(0.3), ii = int.lag(1), waves, bed, wn, pn, bn, washes, shingle;
			RandSeed.ir(1, seed);
			// (the noises shared by both voices and the bed)
			wn = WhiteNoise.ar([1, 1]);
			pn = PinkNoise.ar([1, 1]);
			bn = BrownNoise.ar([1, 1]);
			washes = [];
			waves = [[t_w0, s0, b0, wt0, p0], [t_w1, s1, b1, wt1, p1]].collect { |v|
				var t = v[0], sz = v[1], b = v[2], wt = v[3], p = v[4];
				var build = EnvGen.kr(Env([0, 1, 0], [b, 0.6], [3, -3]), t);
				var crash = EnvGen.ar(Env([0, 0, 1, 0.35, 0], [b, 0.04, 0.6, 1.6], [0, 2, -3, -3]), t);
				var wash = EnvGen.kr(Env([0, 0, 1, 0], [b + 0.4, 0.7, wt], [0, 2, -2]), t);
				var rumble = LPF.ar(bn, 120 + (400 * sz * build)) * build * sz * 0.6;
				var cr = LPF.ar((wn * 0.5) + pn, (500 + (9000 * sz * crash)).min(16000)) * crash * sz.pow(1.6);
				var sand = BPF.ar(wn, 1500 + (3500 * wash), 0.9) * wash * sz.sqrt * (1 - sh) * 0.3;
				var o = rumble + cr + sand;
				washes = washes.add(wash * sz.sqrt);
				Balance2.ar(o[0], o[1], p * (1 - (0.6 * wash)))
			}.sum;
			// the shingle rattling as either wave draws back
			shingle = 2.collect {
				var dd = Dust.ar(2500 * washes.sum);
				Ringz.ar(dd * TRand.ar(0.2, 1, dd), TExpRand.ar(2500, 7500, dd), 0.004)
			} * sh * 0.15;
			bed = (LPF.ar(bn, 180) * 0.3 * (0.05 + (0.6 * ii))) + (HPF.ar(pn, 2500) * 0.03 * ii);
			Out.ar(out, (waves + shingle + bed) * lv * ~wxGainSea);
		}),
		// thunder on two voices: a crack (close only) and a rolling rumble, darker and later the further away
		SynthDef(\wx_thunder, { |out = 4, seed = 5, lvl = 0, t_t0 = 0, t_t1 = 0, d0 = 0.5, d1 = 0.5, p0 = 0, p1 = 0, ts0 = 1,
			ts1 = 1|
			var lv = lvl.lag(0.3), hn, bn;
			RandSeed.ir(1, seed);
			hn = LPF.ar(HPF.ar(WhiteNoise.ar([1, 1]), ~wxCrackLo), 6000);
			bn = BrownNoise.ar([1, 1]);
			Out.ar(out, [[t_t0, d0, p0, ts0], [t_t1, d1, p1, ts1]].collect { |v|
				var t = v[0], d = v[1], c = 1 - d, p = v[2], ts = v[3], crackE, crack, boomE, boom, env, bumps, rum, o;
				crackE = EnvGen.ar(Env([0, 1, 0.35, 0], [0.003, 0.08, 0.6], [0, -4, -4]), t) * c.squared;
				crack = hn * crackE * (0.4 + Decay2.kr(Dust.kr(30), 0.002, 0.04).min(1));
				// the weight under a close strike: a low boom landing with the crack, its pitch falling
				boomE = EnvGen.ar(Env([0, 1, 0.45, 0], [0.012, 0.3, 2.2], [0, -3, -4]), t) * c.squared;
				boom = RLPF.ar(bn, EnvGen.kr(Env([140, 70, 45], [0.25, 1.5], \exp), t), 0.5) * boomE;
				env = EnvGen.kr(Env([0, 1, 0.5, 0], [0.08 + (0.5 * d), 1.2, 4], [2, -1, -3]), t, timeScale: ts * (0.8 + d));
				bumps = 0.35 + Decay2.kr(Dust.kr(2 + (5 * c)), 0.04, 0.5).min(1.5);
				rum = LPF.ar(bn, 50 + (450 * c * env.sqrt)) * env * bumps * (0.5 + (0.5 * c));
				o = (crack * ~wxCrackGain) + (boom * ~wxBoomGain) + (rum * 1.8);
				Balance2.ar(o[0], o[1], p)
			}.sum * lv * ~wxGainThunder);
		}),
		// the input, out in the wind: a wavering delay (a little Doppler) and a flutter in level and tone
		SynthDef(\wx_in, { |out = 6, sky = 100, blend = 0|
			var s = In.kr(sky, 4), w = s[0..1].min(1.2), x = SoundIn.ar([0, 1]), o, wob, flut;
			wob = 0.003 + (LFNoise2.kr([1.3, 1.7] * (0.5 + w)) * 0.0015 * w);
			o = DelayC.ar(x, 0.01, wob);
			flut = 1 - (w * 0.3 * ((LFNoise2.kr([5, 6.5]) * 0.5) + 0.5));
			o = LPF.ar(o * flut, 16000 * (1 - (0.6 * w * ((LFNoise2.kr([2, 2.3]) * 0.5) + 0.5))));
			Out.ar(out, o * blend.lag(0.05));
		}),
		// out: distance (air absorption), the space (a room and, with Size up, a valley's echoes), indoors (through
		// the glass, rain on it, the wind in the frame, a room), width, a soft clip
		SynthDef(\wx_out, { |out = 0, mix = 4, inb = 6, sky = 100, seed = 6, far = 0.2, size = 0.3, ind = 0, width = 1,
			lw = 0, lr = 0, root = 130.81|
			var s = In.kr(sky, 4), w = s[0..1], r = s[2], wx = In.ar(mix, 2), x = In.ar(inb, 2);
			var idr = ind.lag(0.6), fr = far.lag(0.2), sz = size.lag(0.3), o, wet, l, rr, ev, fb, e, glass, tick, wh, rat;
			var inside, m, sd, c, dd, pn;
			RandSeed.ir(1, seed);
			o = wx + (x * (1 - idr));
			o = LPF.ar(o, (18000 * (0.12 ** fr)).clip(200, 20000)) * (1 - (0.45 * fr));
			// a valley's echoes (Size past 0.55)
			ev = ((sz - 0.55) / 0.45).clip(0, 1);
			fb = LocalIn.ar(2);
			e = DelayC.ar(LPF.ar((o * ev) + (fb * 0.4), 2200), 1.0, [0.47, 0.71]);
			LocalOut.ar(e.reverse);
			o = o + (e * 0.6);
			// indoors
			glass = (LPF.ar(LPF.ar(o, 750), 750) * 0.9) + (BPF.ar(o, 2800, 0.3) * 0.05);
			// rain on the glass, heard from inside: soft taps (a noise burst with a 1.3 ms rise, 1.2 .. 3 kHz, most of
			// them quiet) and a faint wash of water running down it. Sharp 3 .. 8 kHz ticks here were heard as clicks
			// (the owner, 2027-01-01)
			pn = PinkNoise.ar([1, 1]);
			tick = 2.collect { |k|
				// at control rate (the envelope rises over a block, 1.3 ms: soft, and cheap)
				var t = Dust.kr((r.squared * ~wxTapRate * lr).max(0)), a = TRand.kr(0.15, 0.8, t).squared;
				BPF.ar(pn[k], TExpRand.kr(1200, 3000, t), 0.5) * Decay2.kr(t * a, 0.002, 0.012) * ~wxTapGain
			} + (BPF.ar(pn, 1500, 1.5) * (r * lr * ~wxRunGain) * (0.6 + (0.4 * LFNoise2.kr([0.7, 0.9]))));
			wh = Resonz.ar(pn, root.lag(0.1) * 8 * (2 ** ((w - 0.6) * 0.08)), 0.006)
				* ((w - 0.55) / 0.45).clip(0, 1).squared * lw * 3;
			rat = Ringz.ar(Dust.ar(((w - 0.8) * 12).clip(0, 6) * lw) * 0.3, [92, 97], 0.06);
			inside = glass + tick + wh + rat + (x * idr);
			o = (o * (1 - idr)) + (inside * idr);
			// the space: one reverb, the open air's settings (Size, Start) gliding to a small room's indoors
			wet = ((0.04 + (0.3 * sz) + (0.25 * fr)).clip(0, 0.6) * (1 - idr)) + (0.2 * idr);
			#l, rr = FreeVerb2.ar(o[0], o[1], wet, ((0.3 + (0.65 * sz)) * (1 - idr)) + (0.25 * idr),
				((0.4 + (0.3 * fr)) * (1 - idr)) + (0.6 * idr));
			o = [l, rr];
			// width (mid / side), then a safety soft clip above 0.7
			m = (o[0] + o[1]) * 0.5;
			sd = (o[0] - o[1]) * 0.5 * width.lag(0.1);
			o = LeakDC.ar([m + sd, m - sd], 0.9995);
			c = o.clip(-0.7, 0.7);
			dd = o - c;
			Out.ar(out, c + (dd * 0.3 / (0.3 + dd.abs)));
		})
	]
};
// the layers' gains (calibrated by tools/sc_weather_tests.py's levels)
~wxGainWind = 2.8; ~wxGainHowl = 15; ~wxGainWhistle = 6; ~wxGainRustle = 0.6;
~wxGainRain = 3.35; ~wxGainLeaves = 0.9; ~wxGainRoof = 1; ~wxGainTent = 0.55; ~wxGainWater = 0.27; ~wxGainWash = 0.5;
~wxGainSea = 3.3; ~wxGainThunder = 1.0;
~wxTapRate = 35; ~wxTapGain = 8; ~wxRunGain = 0.02;   // rain on the window, indoors: taps a second at full rain, their level, the wash
~wxCrackLo = 300; ~wxCrackGain = 0.45; ~wxBoomGain = 2.5;   // a close strike: the crack's low edge, crack, boom

// ---- the plan -> messages (~wxSend: the server live, a score in the tests) ----------------------------------------
~wxOrder = [\sky, \wind, \rain, \sea, \thunder, \in, \out];
~wxCtx = (sky: 1000, wind: 1001, rain: 1002, sea: 1003, thunder: 1004, in: 1005, out: 1006, skyb: 100, mix: 4, inb: 6);
~wxLog = { |text| if(~wxQuiet != true, { ("sc_weather " ++ text).postln }) };
~wxSet = { |node, k, v, eps = 0| var key = (node ++ k).asSymbol;
	if(~wxSent[key].isNil or: { (~wxSent[key] - v).abs > eps }, {
		~wxSent[key] = v; ~wxSend.([\n_set, ~wxCtx[node], k, v]) }) };
// run or pause a synth (paused 1 s after it fell silent: its fade has finished)
~wxRun = { |node, want, now|
	var key = (node ++ \run).asSymbol, offAt = (node ++ \offAt).asSymbol;
	if(want, { ~wxRunAt[offAt] = nil; if(~wxSent[key] != 1, { ~wxSent[key] = 1; ~wxSend.([\n_run, ~wxCtx[node], 1]) }) }, {
		if(~wxSent[key] == 1, {
			if(~wxRunAt[offAt].isNil, { ~wxRunAt[offAt] = now + 1.0 });
			if(now >= ~wxRunAt[offAt], { ~wxSent[key] = 0; ~wxRunAt[offAt] = nil; ~wxSend.([\n_run, ~wxCtx[node], 0]) });
		});
	});
};
~wxLast = ();
~wxTick = { |now|
	var st = ~wxState, mix, pl;
	mix = ~wxWeather.(now);
	pl = ~wxPlan.(now, mix);
	// run what is heard (before any event reaches it)
	~wxRun.(\wind, pl[\lw] > 0.001, now);
	~wxRun.(\rain, pl[\lr] > 0.001, now);
	~wxRun.(\sea, pl[\ls] > 0.001, now);
	~wxRun.(\thunder, (pl[\lt] > 0.001) or: { now - st[\lastThunder] < 20 }, now);
	~wxRun.(\in, pl[\blend] > 0.001, now);
	[\int, \cv, \gust, \det, \frz].do { |k| ~wxSet.(\sky, k, pl[k], 0.001) };
	~wxSet.(\wind, \lvl, pl[\lw], 0.001); ~wxSet.(\rain, \lvl, pl[\lr], 0.001);
	~wxSet.(\sea, \lvl, pl[\ls], 0.001); ~wxSet.(\thunder, \lvl, pl[\lt], 0.001);
	[\howl, \surf].do { |k| ~wxSet.(\wind, k, pl[k], 0.001) };
	~wxSet.(\wind, \root, pl[\root], 0.01);
	[\det, \surf].do { |k| ~wxSet.(\rain, k, pl[k], 0.001) };
	[\int, \surf].do { |k| ~wxSet.(\sea, k, pl[k], 0.001) };
	~wxSet.(\in, \blend, pl[\blend], 0.001);
	[\far, \size, \ind, \width, \lw, \lr].do { |k| ~wxSet.(\out, k, pl[k], 0.001) };
	~wxSet.(\out, \root, pl[\root], 0.01);
	// the events (Reset, waves, thunder)
	st[\pend].do { |e| ~wxSend.([\n_set, ~wxCtx[e[0]]] ++ e[1..]) };
	// the log (zz_sc_log)
	if(st[\pend].size > 0 and: { st[\events] != (~wxLast[\events] ? 0) }, { ~wxLast[\events] = st[\events];
		~wxLog.("event " ++ ~wxScenes[st[\scene]][\ev]) });
	st[\pend] = [];
	[[\scene, { "scene " ++ (st[\scene] + 1) ++ " " ++ ~wxScenes[st[\scene]][\name] }],
		[\ind, { ["outdoors", "indoors"][st[\ind]] }],
		[\rec, { "change " ++ ["off", "on"][st[\rec]] }],
		[\frz, { "hold " ++ ["off", "on"][st[\frz]] }]
	].do { |x|
		var v = st[x[0]];
		if(~wxLast[x[0]] != v, { ~wxLast[x[0]] = v; ~wxLog.(x[1].value) });
	};
};

// the start: the seven synths in order (seeds: the tests' fixed ones, live a new sky every load)
~wxStart = { |seed = 1|
	var c = ~wxCtx;
	~wxSent = ();
	~wxRunAt = ();
	~wxLast = (events: ~wxState[\events]);
	~wxSend.([\s_new, \wx_sky, c[\sky], 1, 1, \sky, c[\skyb], \seed, seed]);
	[\wind, \rain].do { |nd, k| ~wxSend.([\s_new, ("wx_" ++ nd).asSymbol, c[nd], 1, 1, \out, c[\mix], \sky, c[\skyb], \seed, seed + k + 1]) };
	~wxSend.([\s_new, \wx_sea, c[\sea], 1, 1, \out, c[\mix], \seed, seed + 3]);
	~wxSend.([\s_new, \wx_thunder, c[\thunder], 1, 1, \out, c[\mix], \seed, seed + 4]);
	~wxSend.([\s_new, \wx_in, c[\in], 1, 1, \out, c[\inb], \sky, c[\skyb]]);
	~wxSend.([\s_new, \wx_out, c[\out], 1, 1, \mix, c[\mix], \inb, c[\inb], \sky, c[\skyb], \seed, seed + 5]);
	// (they start running; the first ticks pause the silent ones)
	[\wind, \rain, \sea, \thunder, \in].do { |nd| ~wxSent[(nd ++ \run).asSymbol] = 1 };
};

~wxReset.value;

if(~nrtTest.isNil, {
	s.waitForBoot({
		var names = [\start, \size, \density, \overlap, \window, \blend, \speed, \pitch, \speedsteps, \speedcv, \record,
			\filestate, \source, \freeze, \reset, \start_alt, \size_alt, \density_alt, \overlap_alt, \window_alt,
			\blend_alt, \pitch_alt];
		~wxDefs.value.do(_.add);
		s.sync;
		~wxCtx = (sky: s.nextNodeID, wind: s.nextNodeID, rain: s.nextNodeID, sea: s.nextNodeID, thunder: s.nextNodeID,
			in: s.nextNodeID, out: s.nextNodeID, skyb: Bus.control(s, 4).index, mix: Bus.audio(s, 2).index,
			inb: Bus.audio(s, 2).index);
		~wxSend = { |msg| s.sendMsg(*msg) };
		~wxReset.(Main.elapsedTime);
		~wxStart.(1000.rand * 10 + 1);
		s.sync;
		names.do { |name|
			OSCdef(("wx_" ++ name).asSymbol, { |msg| ~wxHandle.(name, msg[1], Main.elapsedTime) },
				("/neb/" ++ name).asSymbol, recvPort: 3000);
		};
		SystemClock.sched(0.02, { ~wxTick.(Main.elapsedTime); 0.02 });
		SystemClock.sched(4, {
			if(~wxState[\gotSteps].not, { ~wxLog.("no speedsteps: firmware uf2_17 or later gives Speed's steps (now intensity follows Speed's position)") });
			if(~wxState[\gotCv].not, { ~wxLog.("no speedcv: firmware uf2_20 makes the Speed jack gusts") });
			nil });
		SystemClock.sched(20, { var lastHigh = ~wxCpuLogged ? -100;
			if(~wxCpuFirst != true or: { s.peakCPU > 70 and: { Main.elapsedTime - lastHigh > 10 } }, {
				~wxCpuFirst = true;
				~wxCpuLogged = Main.elapsedTime;
				("sc_weather cpu " ++ s.avgCPU.round(0.1) ++ " % (peak " ++ s.peakCPU.round(0.1) ++ "), scene "
					++ ~wxScenes[~wxState[\scene]][\name]).postln });
			1 });
		"31_sc_weather running".postln;
	});
});
