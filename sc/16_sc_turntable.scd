/*
16_sc_turntable: a turntable for scratching. Designed with the owner 2026-12-16 (six walk-through steps, all
recommended options; docs/SC_TURNTABLE.md). After the norns scripts turntable and rpmate (ideas only, no code). MIT.

The record is an audio file from the stick's records/ folder (firmware uf2_12 copies it to the module; up to each
file's first 3 minutes) or a dubplate you cut from your input. The records stay out of the stick's root, so the
Csound instruments, which load every root audio file, don't load them too (the owner's request). The platter has a motor with inertia, your hand is Start (knob or CV), and Reset plays scratch patterns.

  Start           THE HAND: move it and the record follows (a whole turn = 1 s of record); stop and the hand
                  lets go after 0.15 s, the platter drifts back to motor speed. CV into Start scratches
  Speed           the scratch PATTERN Reset plays: baby, forward, chirp, tear, scribble, transformer, flare, crab,
                  random
  Pitch + V/oct   pitch: the motor's speed (the click = normal, 1V/oct = twice as fast)
  Size            motor torque: snappy direct drive -> slow belt drive (start and stop times)
  Density         loop: the whole record -> a short locked groove where the needle was
  Overlap         wear: crackle, hiss, wow, worn highs
  Window          the mixer's filter: low-pass <- centre off -> high-pass
  Blend           the crossfader (the patterns cut it)
  Freeze          the motor: lit = running (spins up), unlit = stopped (slows to a halt)
  File            tap = the next record (records/ folder) onto the platter; held 1 s = back to your last dubplate
  Record          lit = cut your input onto a dubplate (up to 45 s); unlit = it's on the platter
  Source          needle drop: back to the top of the record (or of the loop)
  Reset           one scratch pattern, a beat long (the beat = the time between Reset gates)
  alt (hold Source), each 0 = default: Start = hand range (1 -> 4 s a turn), Size = warp (a bent record),
    Density = pattern length 1 -> 4 beats, Overlap = rumble and hum, Window = filter resonance,
    Blend = your input under the record
*/
~neb = ();
~neb.name = \sc_turntable;
// the deck synth's controls under their panel names (tools/sc_osc_tests.py reads them back)
~neb.controls = [\pitch, \size, \density, \overlap, \window, \blend, \size_alt, \overlap_alt, \window_alt,
	\blend_alt];
~neb.maxSeconds = 180;                       // the owner's choice: up to the first 3 minutes of a file
~neb.dubSeconds = 45;
~neb.envSegs = 48;                           // the pattern envelopes' fixed size

~ctl = IdentityDictionary[\speed -> 0.0, \density_alt -> 0, \start_alt -> 0];

// ---- the scratch patterns: [name, hand points [t, record s], fader points [t, level]] over t = 0..1 of the
// pattern; the fader changes over 3 ms. Positions return to 0, so the record ends where it began -------------------
~patNames = ["baby", "forward", "chirp", "tear", "scribble", "transformer", "flare", "crab"];
~patDefs = { |i, dur|
	var w = 0.025 / dur;                     // a fader click: 25 ms off
	var clicks = { |ts| var f = [[0, 1]]; ts.do { |t| f = f ++ [[t, 1], [t, 0], [t + w, 0], [t + w, 1]] }; f };
	var stroke = [[0, 0], [0.5, 0.3], [1, 0]];
	switch(i,
		0, { [[[0, 0], [0.25, 0.12], [0.5, 0], [0.75, 0.12], [1, 0]], [[0, 1]]] },
		1, { [[[0, 0], [0.2, 0.15], [0.5, 0], [0.7, 0.15], [1, 0]],
			[[0, 1], [0.2, 1], [0.2, 0], [0.5, 0], [0.5, 1], [0.7, 1], [0.7, 0], [1, 0]]] },
		2, { [[[0, 0], [0.25, 0.12], [0.5, 0], [0.75, 0.12], [1, 0]],
			[[0, 1], [0.18, 1], [0.24, 0], [0.25, 0], [0.25, 1], [0.43, 1], [0.49, 0], [0.5, 0], [0.5, 1],
				[0.68, 1], [0.74, 0], [0.75, 0], [0.75, 1], [0.93, 1], [0.99, 0], [1, 0]]] },
		3, { [[[0, 0], [0.08, 0.06], [0.16, 0.06], [0.25, 0.13], [0.5, 0], [0.58, 0.06], [0.66, 0.06], [0.75, 0.13],
			[1, 0]], [[0, 1]]] },
		4, { [(0..32).collect { |k| [k / 32, if(k.odd, 0.025, 0)] }, [[0, 1]]] },
		5, { [stroke, [[0, 1]] ++ (1..15).collect { |k| [k / 16, if(k.odd, 0, 1)] }] },
		6, { [stroke, clicks.([0.22, 0.72])] },
		7, { [stroke, clicks.([0.08, 0.16, 0.24, 0.32, 0.58, 0.66, 0.74, 0.82])] }
	)
};
// points -> an Env padded to envSegs segments. Hand: sine segments; fader: a 3 ms ramp at each change
~ttEnv = { |pts, dur, fader = false|
	var lv = [], tm = [], cv = [], n = ~neb.envSegs, last;
	if(fader, {
		var p = [pts[0]];
		pts.drop(1).do { |q| var prev = p.last;
			if(q[1] != prev[1], { p = p.add([q[0].max(prev[0]), prev[1]]); p = p.add([q[0].max(prev[0]) + (0.003 / dur), q[1]]) },
				{ p = p.add(q) }) };
		pts = p;
	});
	lv = pts.collect(_[1]);
	tm = pts.drop(1).collect { |q, k| ((q[0] - pts[k][0]) * dur).max(0) };
	cv = Array.fill(tm.size, { if(fader, \lin, \sin) });
	last = lv.last;
	while({ tm.size < n }, { lv = lv.add(last); tm = tm.add(0); cv = cv.add(\lin) });
	Env(lv.keep(n + 1), tm.keep(n), cv.keep(n))
};
~patIndex = { var z = (~ctl[\speed].clip(0, 1) * 9).floor.asInteger.clip(0, 8); if(z == 8, { 8.rand }, { z }) };
~patBeats = { 1 + (~ctl[\density_alt].clip(0, 1) * 3.99).floor.asInteger };

// the records: the audio files in the stick's records/ folder (/home/alarm/records since firmware uf2_12), sorted
~ttFindFiles = { |dir|
	var isAudio = { |p| [".wav", ".aif", ".aiff", ".flac"].any { |x| p.toLower.endsWith(x) } };
	(dir +/+ "*").pathMatch.select(isAudio).sort
};

// ---- the deck ----------------------------------------------------------------------------------------------------
~neb.defs = [
	SynthDef(\tt_deck, { |out = 0, buf = 0, frames = 48000, motor = 0, hand = 0, grab = 0, range = 1,
		t_drop = 0, t_new = 0, t_pat = 0, pdur = 0.5, lift = 0, mon = 0,
		pitch = 0.6, size = 0.4, density = 0, overlap = 0.15, window = 0.5, blend = 1,
		size_alt = 0, overlap_alt = 0, window_alt = 0, blend_alt = 0|
		var penv = \penv.kr(Env.newClear(48).asArray), fenv = \fenv.kr(Env.newClear(48).asArray);
		var bd = ControlDur.ir, bs = BlockSize.ir;
		var brs = BufRateScale.kr(buf), bsr = BufSampleRate.kr(buf);
		var fb = LocalIn.kr(2), prev = fb[0], posPrev = fb[1];
		// the pattern: a hand path (record seconds) and a fader, both enveloped; the rate = the path's slope
		var patOn = Trig1.kr(t_pat, pdur);
		var patPos = EnvGen.ar(penv, t_pat);
		var patVel = Slope.ar(patPos);
		var fader = Select.ar(K2A.ar(patOn), [DC.ar(1), EnvGen.ar(fenv, t_pat)]);
		// the hand: its speed (turns a second x the range) while it holds the record. Knob values come in steps
		// (every 5.3 ms on the module); a one-pole lag left the speed pulsing at that rate (an FM buzz), so two
		// poles (7 ms each) smooth it: ripple about 1.5 % at 190 Hz, 14 ms behind the hand
		var handVel = Slope.kr(Lag2.kr(hand, 0.05)) * range;
		// the motor: a linear ramp to its speed (start and stop times from Size)
		var target = motor * (2 ** ((pitch - 0.6) * 5)).clip(0.25, 4);
		var tUp = size.linexp(0, 1, 0.08, 2.5), tDn = size.linexp(0, 1, 0.3, 4);
		var dmax = bd / Select.kr(target.abs >= prev.abs, [tDn, tUp]);
		var free = prev + (target - prev).clip(dmax.neg, dmax);
		var rk = Select.kr(patOn, [Select.kr(grab, [free, handVel]), A2K.kr(patVel)]);
		// wow (wear) and warp (alt Size) at the platter's turning rate (33 1/3 rpm = 0.556 Hz)
		var wowD = (overlap * 0.004) + (size_alt * 0.025);
		var wow = 1 + (wowD * SinOsc.kr(0.5556 * Lag.kr(rk.abs, 0.3)));
		var rate = Select.ar(K2A.ar(patOn), [K2A.ar(Select.kr(grab, [free, handVel])), patVel]) * K2A.ar(wow);
		// where the needle is, block by block (Phasor keeps double precision): loop region and wraps
		var loopOn = density > 0.02;
		var ls = Latch.kr(Select.kr(t_new > 0, [posPrev, 0]), Trig1.kr(loopOn, bd) + t_new);
		var lsU = Select.kr(loopOn, [0, ls]);
		var len = Select.kr(loopOn, [frames, density.linexp(0.02, 1, 20, 0.08) * bsr]).min(frames).max(64);
		var lend = (lsU + len).min(frames);
		var rkw = rk * wow;
		var pos = Phasor.kr(t_drop + t_new, rkw * brs * bs, lsU, lend, Select.kr(t_new > 0, [lsU, 0]));
		var jump = ((pos - Delay1.kr(pos)).abs > ((rkw.abs * brs * bs * 2) + 8)) + t_drop + t_new;
		var flip = ToggleFF.kr(jump);
		var xf = Lag.ar(K2A.ar(flip), 0.004);
		var pa = PlayBuf.ar(2, buf, rate * brs, jump * flip, pos, 1);
		var pb = PlayBuf.ar(2, buf, rate * brs, jump * (1 - flip), pos, 1);
		var sig = (pa * xf) + (pb * (1 - xf));
		var sp = Lag.kr(rk.abs, 0.05).clip(0, 1.5), w = overlap.clip(0, 1), r = overlap_alt.clip(0, 1);
		var mot = Lag.kr(motor, 0.5);
		var lpOn = ((0.45 - window) / 0.45).clip(0, 1), hpOn = ((window - 0.55) / 0.45).clip(0, 1);
		var rq = (1.0 - (window_alt * 0.85)).clip(0.15, 1.0);
		var crack, hiss, rumble, inp, lpf, hpf;
		LocalOut.kr([rk, pos]);
		sig = sig * (1 - Lag.kr(lift, 0.03));
		// wear: worn highs, crackle and hiss that move with the record (they stop when it stops)
		sig = LPF.ar(sig, 20000 - (w * 13000));
		crack = HPF.ar(Decay2.ar(Dust.ar([1, 1] * ((w * 60) + 2) * sp), 0.0001, 0.0012) * WhiteNoise.ar([1, 1]), 1200)
			* w * 0.5 * sp.min(1);
		hiss = HPF.ar(PinkNoise.ar([1, 1]), 1800) * 0.02 * w * sp.min(1);
		rumble = (LPF.ar(BrownNoise.ar([1, 1]), 35) * 0.3 * r * mot)
			+ ((SinOsc.ar(50) + (SinOsc.ar(100) * 0.5)) * 0.012 * r);
		sig = sig + crack + hiss + rumble;
		// the filter: low-pass left of centre (15 kHz -> 80 Hz), high-pass right (20 Hz -> 8 kHz). RLPF/RHPF go
		// unstable when freq x rq nears Nyquist (20 kHz at rq 1.4 blew up), so rq is held under 19 kHz / freq
		lpf = 15000 * (0.0053 ** lpOn);
		hpf = 20 * (400 ** hpOn);
		sig = RLPF.ar(sig, lpf, (1.0 + ((rq - 1.0) * (lpOn * 4).clip(0, 1))).min(19000 / lpf));
		sig = RHPF.ar(sig, hpf, (1.0 + ((rq - 1.0) * (hpOn * 4).clip(0, 1))).min(19000 / hpf));
		// the crossfader: a sharp scratch curve; the patterns cut it
		sig = sig * blend.lag(0.01).lincurve(0, 1, 0, 1, -4) * fader;
		inp = SoundIn.ar([0, 1]) * (blend_alt + mon).clip(0, 1);
		Out.ar(out, Limiter.ar(LeakDC.ar(sig + inp), 0.95));
	}),
	// cuts a dubplate: the input until gate 0 or the buffer is full, then reports the length
	SynthDef(\tt_rec, { |buf = 0, gate = 1, maxf = 2160000|
		var n = A2K.kr(Sweep.ar(0, SampleRate.ir));
		var tr = Trig1.kr(((gate < 0.5) + (n >= maxf)) > 0, 1);
		RecordBuf.ar(SoundIn.ar([0, 1]), buf, loop: 0);
		SendReply.kr(tr, '/tt_rec', n);
		FreeSelf.kr(TDelay.kr(tr, 0.02));
	})
];

// ---- live -----------------------------------------------------------------------------------------------------------
if(~nrtTest.isNil, {
	s.waitForBoot({
		var t0;
		~neb.defs.do(_.add);
		~files = ~ttFindFiles.(~ttDir ? "/home/alarm/records");
		~dubBuf = Buffer.alloc(s, ~neb.dubSeconds * s.sampleRate, 2);
		~dubFrames = 0;
		s.sync;
		~deck = Synth(\tt_deck, [\buf, ~dubBuf, \frames, 64]);
		~nebSynth = ~deck;
		t0 = Main.elapsedTime;
		~settled = { Main.elapsedTime - t0 > 1.0 };        // edges in the first second after load are ignored
		~fileIdx = -1;
		~curBuf = nil;
		~loading = false;
		// put a record on: lift the needle, switch, drop it at the top
		~putOn = { |buf, frames, what|
			~deck.set(\lift, 1);
			SystemClock.sched(0.04, {
				~deck.set(\buf, buf, \frames, frames, \t_new, 1);
				SystemClock.sched(0.01, { ~deck.set(\lift, 0); nil });
				nil
			});
			("sc_turntable " ++ what).postln;
		};
		~loadNext = {
			var path, sf, nf, ch, b;
			if(~files.size > 0 and: { ~loading.not }, {
				~fileIdx = (~fileIdx + 1) % ~files.size;
				path = ~files[~fileIdx];
				sf = SoundFile.openRead(path);
				if(sf.notNil, {
					nf = sf.numFrames.min(~neb.maxSeconds * sf.sampleRate).asInteger;
					ch = if(sf.numChannels == 1, { [0, 0] }, { [0, 1] });
					sf.close;
					~loading = true;
					Buffer.readChannel(s, path, 0, nf, ch, action: { |nb|
						var old = ~curBuf;
						~curBuf = nb;
						~loading = false;
						~putOn.(nb, nf, "record " ++ (~fileIdx + 1) ++ " " ++ path.basename ++ " ("
							++ (nf / nb.sampleRate).round(0.1) ++ " s)");
						if(old.notNil, { SystemClock.sched(1, { old.free; nil }) });
					});
				});
			});
		};
		~loadNext.();
		if(~files.isEmpty, { "sc_turntable no records (a records folder on the stick, firmware uf2_12): cut a dubplate (Record)".postln });

		// the hand: Start moving more than 0.006 from where it was last seen = holding the record, until it rests
		// 0.15 s (so knob and CV noise don't hold the platter)
		~anchor = nil;
		~grab = false;
		~grabUntil = 0;
		OSCdef(\neb_start, { |msg|
			var v = msg[1];
			~deck.set(\hand, v);
			if(~anchor.isNil, { ~anchor = v });
			if((v - ~anchor).abs > 0.006, {
				~anchor = v;
				~grabUntil = SystemClock.seconds + 0.15;
				if(~grab.not, { ~grab = true; ~deck.set(\grab, 1); if(~ttLog == true, { "TTLOG grab".postln }) });
			});
		}, '/neb/start', recvPort: 3000);
		~handRoutine = Routine({ loop {
			if(~grab and: { SystemClock.seconds > ~grabUntil }, {
				~grab = false; ~deck.set(\grab, 0); if(~ttLog == true, { "TTLOG let go".postln });
			});
			0.01.wait;
		} }).play(SystemClock);
		OSCdef(\neb_start_alt, { |msg| ~ctl[\start_alt] = msg[1]; ~deck.set(\range, 4 ** msg[1].clip(0, 1)) },
			'/neb/start_alt', recvPort: 3000);
		[\speed, \density_alt].do { |n|
			OSCdef(("neb_" ++ n).asSymbol, { |msg| ~ctl[n] = msg[1] }, ("/neb/" ++ n).asSymbol, recvPort: 3000);
		};
		~neb.controls.do { |n|
			OSCdef(("neb_" ++ n).asSymbol, { |msg| ~deck.set(n, msg[1]) }, ("/neb/" ++ n).asSymbol, recvPort: 3000);
		};
		// Freeze = the motor
		~motor = nil;
		OSCdef(\neb_freeze, { |msg|
			var m = (msg[1] > 0.5).binaryValue;
			if(m != ~motor, { ~motor = m; ~deck.set(\motor, m); ("sc_turntable motor " ++ ["off", "on"][m]).postln });
		}, '/neb/freeze', recvPort: 3000);
		// Source: every change of its latch = a needle drop
		~lastSrc = nil;
		OSCdef(\neb_source, { |msg|
			var v = msg[1] > 0.5;
			if(~lastSrc.notNil and: { v != ~lastSrc } and: { ~settled.() }, {
				~deck.set(\t_drop, 1); "sc_turntable needle drop".postln });
			~lastSrc = v;
		}, '/neb/source', recvPort: 3000);
		// Record: lit = cutting a dubplate (you hear your input while it cuts); unlit = it goes on the platter
		~recSynth = nil;
		~lastRec = nil;
		OSCdef(\neb_record, { |msg|
			var v = msg[1] > 0.5;
			if(~lastRec.notNil and: { v != ~lastRec } and: { ~settled.() }, {
				if(v, {
					if(~recSynth.isNil, {
						~recSynth = Synth.before(~deck, \tt_rec, [\buf, ~dubBuf, \maxf, ~dubBuf.numFrames]);
						~deck.set(\mon, 1);
						"sc_turntable cutting a dubplate".postln;
					});
				}, {
					if(~recSynth.notNil, { ~recSynth.set(\gate, 0) });
				});
			});
			~lastRec = v;
		}, '/neb/record', recvPort: 3000);
		OSCdef(\tt_rec, { |msg|
			var n = msg[3].asInteger;
			~recSynth = nil;
			~deck.set(\mon, 0);
			if(n > (0.25 * s.sampleRate), {
				~dubFrames = n;
				~putOn.(~dubBuf, n, "dubplate (" ++ (n / s.sampleRate).round(0.1) ++ " s)");
			}, { "sc_turntable dubplate too short, dropped".postln });
		}, '/tt_rec');
		// File: a tap (released within 1 s) = the next record; held 1 s = back to the dubplate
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
					if(~fileDown and: { ~filePress == id }, {
						~fileHeld = true;
						if(~dubFrames > 0, { ~putOn.(~dubBuf, ~dubFrames, "dubplate (" ++ (~dubFrames / s.sampleRate)
							.round(0.1) ++ " s)") }, { "sc_turntable no dubplate yet".postln });
					});
					nil
				});
			});
			if((msg[1] < 0.5) and: { ~lastFile > 0.5 } and: { ~fileDown }, {
				~fileDown = false;
				if(~fileHeld.not, { ~loadNext.() });
			});
			~lastFile = msg[1];
		}, '/neb/filestate', recvPort: 3000);
		// Reset: a scratch pattern; the beat = the time since the last gate (if under 2 s), else the last beat
		~beat = 0.5;
		~lastReset = 0;
		~lastGate = nil;
		~patEnd = 0;
		~patDur = 1;
		OSCdef(\neb_reset, { |msg|
			var now = SystemClock.seconds, i, dur, d;
			if(msg[1] > 0.5 and: { ~lastReset < 0.5 }, {
				if(~lastGate.notNil and: { (now - ~lastGate) < 2 }, { ~beat = (now - ~lastGate).clip(0.1, 2) });
				~lastGate = now;
				// a gate while a pattern runs is ignored unless it is nearly done (a clock on every beat with a
				// pattern of several beats plays one pattern per pattern length)
				if((~patEnd - now) < (0.15 * ~patDur), {
					i = ~patIndex.();
					dur = ~beat * ~patBeats.();
					d = ~patDefs.(i, dur);
					~patDur = dur;
					~patEnd = now + dur;
					s.makeBundle(nil, {
						~deck.setn(\penv, ~ttEnv.(d[0], dur).asArray, \fenv, ~ttEnv.(d[1], dur, true).asArray);
						~deck.set(\pdur, dur, \t_pat, 1);
					});
					("sc_turntable pattern " ++ ~patNames[i]).postln;
				});
			});
			~lastReset = msg[1];
		}, '/neb/reset', recvPort: 3000);
		"16_sc_turntable running".postln;
	});
});
