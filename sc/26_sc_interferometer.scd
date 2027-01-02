// nebconfigbegin
// ignoregate,freeze
// gatelevels,freeze
// start_alt,0.5
// density_alt,0.2
// overlap_alt,0.2
// window_alt,0.5
// blend_alt,1
// nebconfigend
/*
26_sc_interferometer: a spectral interferometer. Quadrature ring modulation, true frequency shifting, a resonant
band-pass and a feedback loop that shifts and filters the sound again on every pass. After the owner's brief
(2026-12-29, "Spectral Interferometer", inspired by the ideas behind quadrature lock-in amplifiers; an original
instrument); three walk-through rounds, all recommended (docs/INTERFEROMETER.md). MIT. Firmware uf2_18 makes the
Freeze jack a held gate (the config chunk above); without it a gate toggles Freeze, as the button does.

  Speed           the reference frequency, signed: the centre is exactly 0 Hz (the sound unshifted), right =
                  up, left = down, +-4 kHz at the ends (a power curve: 5 Hz at the click, 141 Hz halfway,
                  1 kHz three quarters); the click flips the direction
  Pitch           fine tune + 1V/oct on the reference (click = no change)
  Start           loop time 2 ms .. 1 s (two read heads crossfade: no pitch bend)
  Size            filter centre 20 Hz .. 12 kHz
  Density         filter Q 0.5 .. 25 (fully anticlockwise = no filter); in Resonance the ring time 5 ms .. 4 s
  Overlap         bandwidth: the low-pass after the multipliers 20 Hz .. open; in Detection the lock-in's
                  bandwidth 0.1 .. 50 Hz; in Recursion split -> anchor: the return is the up branch alone
                  (chirps climb out of the band), the down branch joins towards noon (it spreads both ways), then
                  the band unshifted joins (the anchor: the band rings on, the shifted copies swirl round it)
  Window          mode: Interference, Translation, Recursion, Detection, Resonance (five zones)
  Blend           feedback: 0 until the knob first moves after a load; 0.8 at noon, unity at 0.9, 1.5 at the top
                  (an energy governor keeps it bounded)
  Reset           ping: an impulse or a noise burst into the filter
  Record          sync: each press or gate snaps the reference phase to 0 (a 4 ms dip)
  File            tap = clear the loop; hold = hush (the loop muted while held)
  Freeze          hold the loop: input shut, the loop held at its level (a gain that keeps it at 0.7 x the loudest
                  it has been since Freeze came on, at most x3); in Detection it also holds the detected magnitude
                  and phase
  Source          lit = internal noise instead of the live input; hold = the alt layer
  alt (hold Source; each acts once its knob moves): Start = input drive, Size = filter tracking (fully
    anticlockwise = off; up = the filter glides onto the reference, Size then the offset), Density = loop
    damping, Overlap = ping colour (impulse .. noise burst), Window = stereo routing (branch A both sides .. A left
    B right .. B both sides), Blend = dry / wet; Pitch unused

How it is built: one synth (si_core) holds the whole signal path; OSC /neb/<name> (port 3000) goes to ~siHandle
(the control state), ~siCommit turns the state into synth settings sent through ~siSend, so
tools/sc_interferometer_tests.py renders exactly what the module plays. With ~nrtTest set only the functions and
the SynthDef are defined.
*/

// ---- curves --------------------------------------------------------------------------------------------------------
~siK = log(800) / log(4);       // Speed's power curve: 4 kHz * a^K, a = 0.25 at the click -> 5 Hz
~siRefMax = 4000;
// the reference in Hz, signed: Speed's distance from the centre (a power curve through 0) x Pitch (1V/oct)
~siRef = { |speed, pitch|
	var d = speed.clip(0, 1) - 0.5, a = (d.abs * 2).clip(0, 1);
	(~siRefMax * a.pow(~siK) * (2 ** ((pitch - 0.6) * 5))).min(20000) * d.sign
};
~siLoop = { |v| 0.002 * (500 ** v.clip(0, 1)) };                 // 2 ms .. 1 s
~siFc = { |v| 20 * (600 ** v.clip(0, 1)) };                      // 20 Hz .. 12 kHz
// Density -> [flat 1..0 (no filter over the first 8 %), Q 0.5 .. 25]
~siFilt = { |v| var x = v.clip(0, 1);
	[(1 - (x / 0.08)).clip(0, 1), 0.5 * (50 ** ((x - 0.08) / 0.92).clip(0, 1))] };
~siRingT = { |v| 0.005 * (800 ** v.clip(0, 1)) };                // Resonance: 5 ms .. 4 s
// Overlap -> [low-pass Hz, open 0..1 (the filter crossfades out over the last 8 %)]
~siBw = { |v| var x = v.clip(0, 1); [(20 * (1000 ** x)).min(20000), ((x - 0.92) / 0.08).clip(0, 1)] };
~siDetBw = { |v| 0.1 * (500 ** v.clip(0, 1)) };                  // Detection: 0.1 .. 50 Hz
// Recursion's return from Overlap -> [down weight, the shifted pair's gain, anchor]: the up branch alone at 0, the
// down branch joining to noon (power kept), then the band unshifted (the anchor) joining by 0.8 while the shifted
// pair falls to half, and to 0.3 at the end (shifted copies as strong as the anchor make its loop gain swing
// through zero every cycle: on average it loses; fully clockwise = a steady drone with a gentle swirl)
~siSplit = { |v| var x = v.clip(0, 1), lo = (2 * x).min(1), d = ((x - 0.5) / 0.3).clip(0, 1);
	[lo, (1 - (0.5 * d) - (0.2 * ((x - 0.8) / 0.2).clip(0, 1))) / sqrt(1 + (lo * lo)), d] };
// Blend -> loop gain: most of the travel in the useful region near regeneration (0.8 at noon, 1.0 at 0.9, 1.5 at
// the top: a shift walks energy out of the filter's band every pass, so sustaining a narrow band needs more than
// unity; the governor sets the level)
~siFb = { |b| var x = b.clip(0, 1);
	case { x < 0.5 } { 1.6 * x } { x < 0.9 } { 0.8 + (0.5 * (x - 0.5)) } { 1.0 + (5 * (x - 0.9)) } };
~siDrive = { |v| 4 ** ((2 * v.clip(0, 1)) - 1) };                // 0.25 .. 4 (x1 at noon)
~siDamp = { |v| 18000 * (0.02 ** v.clip(0, 1)) };                // 18 kHz .. 360 Hz
// the filter centre with tracking t: from Size's frequency towards the reference (offset +-2 octaves by Size)
~siTrack = { |size, t, ref|
	var f0 = ~siFc.(size), tg = ref.abs.max(20) * (2 ** ((size.clip(0, 1) - 0.5) * 4));
	exp((log(f0) * (1 - t)) + (log(tg) * t)).clip(20, 12000)
};
// a stepped knob with hysteresis (as 25_sc_harmonium): leaving a zone takes 0.08 of a zone past its edge
~siZone = { |v, n, cur|
	var x = v.clip(0, 1) * n, z = x.floor.asInteger.clip(0, n - 1);
	if(cur.notNil and: { z != cur } and: { (x - (cur + 0.5)).abs < 0.58 }, { cur }, { z })
};
~siModes = ["Interference", "Translation", "Recursion", "Detection", "Resonance"];
// filter-dependent gains (control rate): an impulse that rings the band-pass at 0.5 (RBJ: the ring's amplitude is
// 2 alpha x the impulse), noise that comes out of it at rms 0.15 whatever the band (its noise bandwidth is
// pi/2 x fc/Q), the resonator's input scaled to unity gain at its centre (Ringz peaks at 1 / 2(1 - R))
~siSR = 48000;
~siGains = { |fc, q, ringT|
	var w = 2pi * fc / ~siSR, alpha = sin(w) / (2 * q);
	var r = 0.001 ** (1 / (ringT * ~siSR));
	(kImp: (0.25 / alpha).clip(0.5, 4000),
		nzBP: (0.15 / sqrt((0.5pi * fc / q) / (~siSR / 2))).clip(0.15, 40),
		normR: 2 * (1 - r),
		nzRing: (0.15 / sqrt((3.454 / ringT) / (~siSR / 2))).clip(0.15, 40))
};
~siAltDefaults = (start_alt: 0.5, size_alt: 0, density_alt: 0.2, overlap_alt: 0.2, window_alt: 0.5, blend_alt: 1,
	pitch_alt: 0);
~siAltMap = (
	start_alt: [\drive, { |v| ~siDrive.(v) }],
	size_alt: [\track, { |v| v.clip(0, 1) }],
	density_alt: [\damp, { |v| ~siDamp.(v) }],
	overlap_alt: [\pingCol, { |v| v.clip(0, 1) }],
	window_alt: [\route, { |v| v.clip(0, 1) }],
	blend_alt: [\mix, { |v| v.clip(0, 1) }],
	pitch_alt: [\unused, { |v| v }]
);

~siReset = { |now = 0|
	~siState = (speed: 0.5, pitch: 0.6, start: 0.3, size: 0.6, density: 0.5, overlap: 0.6, window: 0.1, mode: 0,
		blend: 0, fbLive: false, blendBase: nil, src: 0, frzLatch: 0, frzJack: 0, recLatch: nil, lastReset: 0,
		fileState: 0, filePress: -100, hushUntil: -100, pings: 0, syncs: 0, clears: 0, loaded: now);
	~siAltMap.keysValuesDo { |k, m| ~siState[m[0]] = m[1].(~siAltDefaults[k]) };
	~siPicks = ();
	~siHeads = (t: [0.05, 0.05], cur: 0, last: -100);
};
~siReset.value;

// pickup (as 25_sc_harmonium): an alt value does nothing until its knob moves 0.02 from where its stream started;
// 150 ms quiet = a new stream (Source let go); a jump over 0.2 in a stream (the alt reset) = the default
~siPick = { |name, v, now|
	var p = ~siPicks[name], reset = false;
	if(p.notNil and: { now - p[\t] <= 0.15 } and: { (v - p[\last]).abs > 0.2 }, { reset = true });
	if(p.isNil or: { now - p[\t] > 0.15 } or: { reset }, { p = (base: v, live: false) });
	p[\t] = now;
	p[\last] = v;
	if(p[\live].not and: { (v - p[\base]).abs > 0.02 }, { p[\live] = true });
	~siPicks[name] = p;
	if(reset, { \reset }, { p[\live] })
};

// one control value in: the state changes (the synth follows at the next ~siCommit)
~siHandle = { |name, v, now|
	var st = ~siState, primed = (now - st[\loaded]) > 1.0;
	switch(name,
		\speed, { st[\speed] = v },
		\pitch, { st[\pitch] = v },
		\start, { st[\start] = v },
		\size, { st[\size] = v },
		\density, { st[\density] = v },
		\overlap, { st[\overlap] = v },
		\window, { st[\window] = v; st[\mode] = ~siZone.(v, 5, st[\mode]) },
		// feedback stays 0 after a load until Blend moves (the knob may sit near regeneration)
		\blend, { st[\blend] = v;
			if(st[\blendBase].isNil, { st[\blendBase] = v });
			if(st[\fbLive].not and: { (v - st[\blendBase]).abs > 0.02 }, { st[\fbLive] = true }) },
		\source, { st[\src] = if(v > 0.5, 1, 0) },
		\freeze, { st[\frzLatch] = if(v > 0.5, 1, 0) },
		\freezegate, { st[\frzJack] = if(v > 0.5, 1, 0) },
		// Record: any change of its latch = sync (a press, or a gate's rising edge on any firmware)
		\record, { var b = if(v > 0.5, 1, 0);
			if(st[\recLatch].notNil and: { b != st[\recLatch] } and: { primed }, { st[\syncs] = st[\syncs] + 1 });
			st[\recLatch] = b },
		// Reset: a ping per rising edge (the 10 ms pulse)
		\reset, { if(v > 0.5 and: { st[\lastReset] <= 0.5 } and: { primed }, { st[\pings] = st[\pings] + 1 });
			st[\lastReset] = v },
		// File: tap = clear (the loop muted until it has emptied: the loop time + 30 ms), hold = hush
		\filestate, { var b = if(v > 0.5, 1, 0);
			if(primed, {
				if(b == 1 and: { st[\fileState] == 0 }, { st[\filePress] = now; st[\clears] = st[\clears] + 1 });
				if(b == 0 and: { st[\fileState] == 1 }, {
					st[\hushUntil] = max(now, st[\filePress] + ~siLoop.(st[\start]) + 0.03) });
				st[\fileState] = b });
		},
		{
			var m = ~siAltMap[name], pk;
			if(m.notNil, {
				pk = ~siPick.(name, v, now);
				if(pk == \reset, { st[m[0]] = m[1].(~siAltDefaults[name]) }, { if(pk == true, { st[m[0]] = m[1].(v) }) });
			});
		}
	);
	nil
};

// the state at time `now` -> the synth's settings
~siPlan = { |now|
	var st = ~siState, ref = ~siRef.(st[\speed], st[\pitch]), filt = ~siFilt.(st[\density]), bw = ~siBw.(st[\overlap]);
	var fc = ~siTrack.(st[\size], st[\track], ref), ringT = ~siRingT.(st[\density]);
	var g = ~siGains.(fc, filt[1], ringT), sp = ~siSplit.(st[\overlap]);
	var hush = (st[\fileState] == 1) or: { now < st[\hushUntil] };
	var frz = (st[\frzLatch] == 1) or: { st[\frzJack] == 1 };
	(ref: ref, loop: ~siLoop.(st[\start]), fc: fc, flat: filt[0], rq: 1 / filt[1], ringT: ringT,
		kImp: g[\kImp], nzBP: g[\nzBP], normR: g[\normR], nzRing: g[\nzRing],
		mode: st[\mode], bw: bw[0], bwOpen: bw[1], detBw: ~siDetBw.(st[\overlap]), wLo: sp[0], nLo: sp[1], wDir: sp[2],
		fb: if(st[\fbLive], { ~siFb.(st[\blend]) }, 0), frz: if(frz, 1, 0), hush: if(hush, 1, 0), src: st[\src],
		drive: st[\drive], damp: st[\damp], pingCol: st[\pingCol], route: st[\route], mix: st[\mix])
};

// ---- the SynthDef --------------------------------------------------------------------------------------------------
~siDefs = {
	[
		SynthDef(\si_core, { |out = 0, ref = 0, t_sync = 0, t_ping = 0, pingCol = 0.2, src = 0, drive = 1, fc = 1000,
			flat = 0, rq = 0.5, kImp = 1, nzBP = 1, ringT = 0.5, normR = 0.001, nzRing = 1, mode = 0, bw = 2000,
			bwOpen = 0, detBw = 5, wLo = 0, nLo = 1, wDir = 0, route = 0.5, mix = 1, fb = 0, frz = 0, hush = 0, tA = 0.05, tB = 0.05,
			xf = 0, damp = 8000|
			var sr = SampleRate.ir, blk = ControlDur.ir;
			var inL, inR, live, srcA, frzA, hushA, fbIn, imp, burst, x, bpIn, flatIn, bp, rz, ringIn, y, h, hr, hi;
			var syncA, dip, ph, c, s, up, lo, lp, iDet, qDet, aDet, bDet, gs, a, b, ret, dl, xfA, loopSig, env, gr;
			var fbG, frzG, wl, wr, wet, dry, o, cl, dd;
			#inL, inR = SoundIn.ar([0, 1]);
			live = (inL + inR) * 0.7071;
			srcA = Lag.kr(src, 0.03);
			frzA = Lag.kr(frz, 0.03);
			hushA = Lag.kr(1 - hush, 0.01);
			fbIn = LocalIn.ar(1);
			gs = 5.collect { |i| Lag.kr((mode - i).abs < 0.5, 0.05) };          // the five modes, crossfaded
			// the pings: an impulse (scaled to ring the band at 0.5) or a 12 ms noise burst
			imp = T2A.ar(t_ping > 0);
			burst = WhiteNoise.ar * EnvGen.ar(Env.perc(0.0005, 0.012, 1, -6), t_ping);
			// the input: the live input (or the noise, added after the drive and scaled to the band) + the return,
			// through the drive (linear to 0.7, then a soft knee towards 1; gain compensated past unity, so noon is
			// clean and the top saturates); the input shuts while frozen
			x = (live * (1 - srcA) * (1 - frzA)) + fbIn;
			x = x * drive;
			cl = x.clip(-0.7, 0.7);
			dd = x - cl;
			x = (cl + (dd * 0.3 / (0.3 + dd.abs))) / drive.max(1).sqrt;
			bpIn = x + (WhiteNoise.ar * nzBP * srcA * (1 - frzA)) + (imp * kImp * (1 - pingCol)) + (burst * kImp * pingCol / 8.5);
			flatIn = x + (WhiteNoise.ar * 0.15 * srcA * (1 - frzA)) + (imp * 0.5 * (1 - pingCol)) + (burst * 0.3 * pingCol);
			bp = (BPF.ar(bpIn, fc.lag(0.02), rq.lag(0.02)) * (1 - flat)) + (flatIn * flat);
			// Resonance: the same input rings a resonator (unity gain at its centre; the pings ring it at 0.5)
			ringIn = ((x + (WhiteNoise.ar * nzRing * srcA * (1 - frzA))) * normR) + (imp * 0.5 * (1 - pingCol))
				+ (burst * 0.06 * pingCol);
			rz = Ringz.ar(ringIn, fc.lag(0.02), Select.kr(hush > 0.5, [ringT, 0.005]));
			y = (bp * (1 - gs[4])) + (rz * gs[4]);
			// the reference: one phase accumulator, cos and sin from it; sync = a 4 ms dip, the phase to 0 at its foot
			syncA = TDelay.ar(T2A.ar(t_sync > 0), 0.004);
			dip = EnvGen.ar(Env([1, 0, 1], [0.004, 0.004]), t_sync);
			ph = Phasor.ar(syncA, ref.lag(0.02) / sr, 0, 1);
			c = SinOsc.ar(0, (2pi * ph) + 0.5pi);
			s = SinOsc.ar(0, 2pi * ph);
			// true frequency shift (SC's Hilbert: up = re cos + im sin; measured 55-62 dB rejection 50 Hz-8 kHz)
			h = Hilbert.ar(y);
			hr = h[0];
			hi = h[1];
			up = (hr * c) + (hi * s);
			lo = (hr * c) - (hi * s);
			// the bandwidth: a 4-pole low-pass after the multipliers, open over the last 8 % of Overlap
			lp = { |z| (LPF.ar(LPF.ar(z, bw.lag(0.02)), bw.lag(0.02)) * (1 - bwOpen)) + (z * bwOpen) };
			// Detection: I and Q through the lock-in's low-pass, held while frozen; heard as the narrow band
			// resynthesised at the reference (A = in phase, B = its quadrature: AC-coupled outputs need audio)
			iDet = Gate.ar(LPF.ar(LPF.ar(y * c, detBw.lag(0.05)), detBw.lag(0.05)), frzA < 0.5);
			qDet = Gate.ar(LPF.ar(LPF.ar(y * s, detBw.lag(0.05)), detBw.lag(0.05)), frzA < 0.5);
			aDet = 2 * ((iDet * c) + (qDet * s));
			bDet = 2 * ((iDet * s) - (qDet * c));
			// the two branches per mode
			a = (gs[0] * lp.(y * c * 1.4142)) + (gs[1] * lp.(up)) + (gs[2] * up) + (gs[3] * aDet) + (gs[4] * lp.(hr));
			b = (gs[0] * lp.(y * s * 1.4142)) + (gs[1] * lp.(lo)) + (gs[2] * lo) + (gs[3] * bDet) + (gs[4] * lp.(up));
			// the return: branch A; in Recursion the up branch + wLo x the down branch (power kept) + wDir x the band
			// unshifted (the anchor: a shifted return alone walks out of the filter's band every pass, so only the
			// anchor lets the band ring on while the shifted copies swirl round it)
			ret = (a - (gs[2] * up)) + (gs[2] * ((((up + (wLo.lag(0.05) * lo)) * nLo.lag(0.05))) + (wDir.lag(0.05) * hr)));
			// the loop: two crossfaded read heads (the block of LocalIn taken off), damping, DC block, the gain,
			// hush, a slow energy governor and a soft clip. Freeze = a level hold: the gain that keeps the loop at
			// 0.7 x the loudest it has been since Freeze came on (at most x3), so a shifting loop stays alive
			xfA = Lag.kr(xf, 0.04);
			dl = (DelayC.ar(ret, 1.05, (tA - blk).max(0)) * (1 - xfA)) + (DelayC.ar(ret, 1.05, (tB - blk).max(0)) * xfA);
			dl = LeakDC.ar(LPF.ar(dl, damp.lag(0.05)), 0.9995);
			env = Amplitude.kr(dl, 0.05, 0.3);
			frzG = ((0.7 * RunningMax.kr(env, frz > 0.5)) / env.max(1e-9)).clip(0, 3).lag(0.05);
			fbG = ((Lag.kr(fb, 0.05) * (1 - frzA)) + (frzG * frzA)) * hushA;
			loopSig = dl * fbG;
			env = Amplitude.kr(loopSig, 0.02, 0.4);
			gr = (0.5 / env.max(0.5)).pow(0.8).lag(0.01);
			loopSig = (loopSig * gr).tanh;
			LocalOut.ar(loopSig);
			// out: stereo routing (0 = A both sides, 0.5 = A left B right, 1 = B both sides), dry / wet (equal
			// power), DC block, a soft clip (linear to 0.7, towards 1 without pinning)
			wl = ((2 * route) - 1).max(0).lag(0.05);
			wr = (1 - (2 * route)).max(0).lag(0.05);
			wet = [(a * (1 - wl)) + (b * wl), (b * (1 - wr)) + (a * wr)] * dip;
			dry = [inL, inR];
			o = (dry * cos(0.5pi * mix.lag(0.05))) + (wet * sin(0.5pi * mix.lag(0.05)));
			o = LeakDC.ar(o, 0.9995);
			cl = o.clip(-0.7, 0.7);
			dd = o - cl;
			o = cl + (dd * 0.3 / (0.3 + dd.abs));
			Out.ar(out, o);
		})
	]
};

// ---- the plan -> messages (~siSend: the server live, a score in the tests) ----------------------------------------
~siSent = ();
~siCtx = (core: 1000);
~siLog = { |text| if(~siQuiet != true, { ("sc_interferometer " ++ text).postln }) };
~siSet = { |k, v| if(~siSent[k] != v, { ~siSent[k] = v; ~siSend.([\n_set, ~siCtx[\core], k, v]) }) };
~siLast = ();
~siCommit = { |now|
	var st = ~siState, pl = ~siPlan.(now), hd = ~siHeads, keys;
	// the loop time: a new value goes to the head not playing, then the crossfade turns to it (at most every 50 ms)
	if(((pl[\loop] - hd[\t][hd[\cur]]).abs > (pl[\loop] * 0.002)) and: { (now - hd[\last]) >= 0.05 }, {
		hd[\cur] = 1 - hd[\cur];
		hd[\t][hd[\cur]] = pl[\loop];
		hd[\last] = now;
	});
	keys = [\ref, \fc, \flat, \rq, \ringT, \kImp, \nzBP, \normR, \nzRing, \mode, \bw, \bwOpen, \detBw, \wLo, \nLo, \wDir, \fb,
		\frz, \hush, \src, \drive, \damp, \pingCol, \route, \mix];
	keys.do { |k| ~siSet.(k, pl[k]) };
	~siSet.(\tA, hd[\t][0]);
	~siSet.(\tB, hd[\t][1]);
	~siSet.(\xf, hd[\cur]);
	// the triggers: one per press, sent as they come (the counters only grow)
	if(st[\pings] != (~siLast[\pings] ? 0), { ~siLast[\pings] = st[\pings]; ~siSend.([\n_set, ~siCtx[\core], \t_ping, 1]) });
	if(st[\syncs] != (~siLast[\syncs] ? 0), { ~siLast[\syncs] = st[\syncs]; ~siSend.([\n_set, ~siCtx[\core], \t_sync, 1]) });
	// the log (zz_sc_log): every change a player would want to know about
	[[\mode, { "mode " ++ (st[\mode] + 1) ++ " " ++ ~siModes[st[\mode]] }],
		[\src, { "source " ++ ["live input", "noise"][st[\src]] }],
		[\frz, { "freeze " ++ ["off", "on"][pl[\frz]] }],
		[\fbLive, { if(st[\fbLive], { "feedback on Blend" }, { "feedback waits for Blend to move" }) }],
		[\clears, { if(st[\clears] > 0, { "clear" }, nil) }]
	].do { |e|
		var v = switch(e[0], \mode, { st[\mode] }, \src, { st[\src] }, \frz, { pl[\frz] }, \fbLive, { st[\fbLive] },
			\clears, { st[\clears] });
		if(~siLast[e[0]] != v, { var t = e[1].value; ~siLast[e[0]] = v; if(t.notNil, { ~siLog.(t) }) });
	};
};

// the start (ids from ~siCtx; the live start and the tests share it)
~siStart = {
	~siSent = ();
	~siLast = (pings: ~siState[\pings], syncs: ~siState[\syncs]);
	~siSend.([\s_new, \si_core, ~siCtx[\core], 0, 1]);
};

if(~nrtTest.isNil, {
	s.waitForBoot({
		var names = [\start, \size, \density, \overlap, \window, \blend, \speed, \pitch, \record, \filestate, \source,
			\freeze, \freezegate, \reset, \start_alt, \size_alt, \density_alt, \overlap_alt, \window_alt, \blend_alt,
			\pitch_alt];
		var pending = false;
		~siDefs.value.do(_.add);
		~siSR = s.sampleRate ? 48000;
		s.sync;
		~siCtx = (core: s.nextNodeID);
		~siSend = { |msg| s.sendMsg(*msg) };
		~siReset.(Main.elapsedTime);
		~siStart.value;
		s.sync;
		// every message changes the state; the synth follows once the pass's bundle is in (1 ms), and 50 times a
		// second anyway (the end of a clear)
		names.do { |name|
			OSCdef(("si_" ++ name).asSymbol, { |msg|
				~siHandle.(name, msg[1], Main.elapsedTime);
				if(pending.not, { pending = true;
					SystemClock.sched(0.001, { pending = false; ~siCommit.(Main.elapsedTime); nil }) });
			}, ("/neb/" ++ name).asSymbol, recvPort: 3000);
		};
		SystemClock.sched(0.02, { ~siCommit.(Main.elapsedTime); 0.02 });
		// the CPU in the log (zz_sc_log): after 20 s, then whenever it passes 70 % (at most once every 10 s)
		SystemClock.sched(20, { var lastHigh = ~siCpuLogged ? -100;
			if(~siCpuFirst != true or: { s.peakCPU > 70 and: { Main.elapsedTime - lastHigh > 10 } }, {
				~siCpuFirst = true;
				~siCpuLogged = Main.elapsedTime;
				("sc_interferometer cpu " ++ s.avgCPU.round(0.1) ++ " % (peak " ++ s.peakCPU.round(0.1) ++ "), mode "
					++ ~siModes[~siState[\mode]]).postln });
			1 });
		"26_sc_interferometer running".postln;
	});
});
