/*
17_sc_tapedeck: a tape machine for your input, with a tape loop that wears as it goes round. Designed with the owner
2026-12-16 (four walk-through steps, all recommended options; docs/SC_TAPEDECK.md). After the norns script tapedeck
(ideas only, no code). MIT.

Your input always runs through the tape (drive, wow, flutter, age, hiss, dropouts). Record makes a tape loop that
plays round and round, wearing a little more on every pass: the highs fade, it saturates, holes appear and grow.

  Start           DRIVE: clean -> hot, saturated tape
  Size            WOW: slow pitch drift
  Density         FLUTTER: fast shimmer
  Overlap         WEAR: how fast the loop decays on each pass (0 = it never wears)
  Window          AGE: bright new tape -> dull, worn
  Blend           MIX: your input (through the tape) <-> the loop
  Pitch + V/oct   the loop's tape speed (varispeed: pitch and speed together; the click = normal)
  Speed           the motor: how fast the tape stops and starts, snappy -> slow
  Freeze          the transport: lit = running; press = stop (winds down), press = start (winds up)
  Record          the loop: press = start recording, press = close it (it plays and wears)
  File            tape type: reel-to-reel, cassette, VHS, dictaphone, wire recorder
  Reset           a glitch: a dropout, a crinkle or a skip (a clock in Reset = rhythmic tape damage)
  Source          overdub: lit = your input is recorded onto the loop as it goes round; hold = alt layer
  alt (hold Source), each 0 = default: Start = hiss, Size = dropouts, Density = compression,
    Overlap = loop length limit (60 s -> 2 s), Window = stereo (wide -> mono), Blend = echo (a tape delay)
*/
~neb = ();
~neb.name = \sc_tapedeck;
~neb.controls = [\pitch, \speed, \start, \size, \density, \overlap, \window, \blend, \start_alt, \size_alt,
	\density_alt, \window_alt, \blend_alt];
~neb.loopSeconds = 60;

// the tape types (File): bandwidth, low cut, head bump (dB at 90 Hz), hiss, wow and flutter (seconds of delay
// swing), drive, width
~tapes = [
	(name: "reel-to-reel", bw: 18000, lo: 25, bump: 1.5, hiss: 0.002, wow: 0.0002, flut: 0.00001, drv: 1.0, width: 1.0),
	(name: "cassette", bw: 11000, lo: 35, bump: 3.0, hiss: 0.006, wow: 0.0008, flut: 0.00004, drv: 1.3, width: 0.9),
	(name: "VHS", bw: 7500, lo: 45, bump: 2.0, hiss: 0.008, wow: 0.0025, flut: 0.00006, drv: 1.2, width: 0.75),
	(name: "dictaphone", bw: 3500, lo: 250, bump: 0.0, hiss: 0.02, wow: 0.0015, flut: 0.00012, drv: 1.8, width: 0.0),
	(name: "wire recorder", bw: 2600, lo: 300, bump: 0.0, hiss: 0.014, wow: 0.003, flut: 0.00015, drv: 3.0, width: 0.0)
];
~tapeArgs = { |t| [\bw, t[\bw], \lo, t[\lo], \bump, t[\bump], \hiss, t[\hiss], \wowb, t[\wow], \flutb, t[\flut],
	\drvb, t[\drv], \widthb, t[\width]] };
~maxLoop = { |overlapAlt| overlapAlt.clip(0, 1).linexp(0, 1, 60, 2) };

~neb.defs = [
	SynthDef(\td_deck, { |out = 0, lbuf = 0, motor = 0, t_glitch = 0, gtype = 0,
		rec = 0, t_newloop = 0, maxf = 2880000, looplen = 0, loopon = 0, odub = 0,
		bw = 11000, lo = 35, bump = 3, hiss = 0.006, wowb = 0.0008, flutb = 0.00004, drvb = 1.3, widthb = 0.9,
		pitch = 0.6, speed = 0.3, start = 0.2, size = 0.2, density = 0.2, overlap = 0.3, window = 0.2, blend = 0,
		start_alt = 0, size_alt = 0, density_alt = 0, window_alt = 0, blend_alt = 0|
		var bd = ControlDur.ir, sr = SampleRate.ir;
		var fb = LocalIn.kr(2), mprev = fb[0], dprev = fb[1];
		// the motor: a linear ramp (Speed: start 0.08 -> 2 s, stop 0.15 -> 3 s)
		var tUp = speed.linexp(0, 1, 0.08, 2), tDn = speed.linexp(0, 1, 0.15, 3);
		var dm = bd / Select.kr(motor >= mprev, [tDn, tUp]);
		var m = mprev + (motor - mprev).clip(dm.neg, dm);
		// the input through the record electronics: compression (alt Density), drive with a little asymmetry
		var inp = SoundIn.ar([0, 1]);
		var cmp = Compander.ar(inp, inp, 0.25, 1, 1 / (1 + (density_alt * 5)), 0.005, 0.15) * (1 + (density_alt * 1.5));
		var g = drvb * start.clip(0, 1).linexp(0, 1, 1, 14);
		var sat = ((cmp * g) + 0.08).tanh - 0.08.tanh / (1 + (g.sqrt * 0.35));
		// the transport (DAW-style tape stop): the tape records at 1, the play head runs at the motor's speed and
		// falls behind; back at speed it reels back in with a 30 ms crossfade
		var tbuf = LocalBuf(sr * 12, 2).clear;
		var wpos = Phasor.ar(0, 1, 0, sr * 12);
		var dly = (dprev + ((1 - m) * bd)).clip(0.002, 11);
		var catchup = (m > 0.999) * (dly > 0.01);
		var dlyN = Select.kr(catchup, [dly, 0.002]);
		var xf = Lag.kr(catchup, 0.03);
		var live, liveA, liveB, wow, flut, mod, sig, loop, lph, lrd, wear, wr, lp, gl, dropout, hs, echo, wd, mid, side;
		BufWr.ar(sat, tbuf, wpos);
		liveA = BufRd.ar(2, tbuf, (wpos - (Lag.kr(dly, 0.002) * sr)).wrap(0, sr * 12), 1, 4);
		liveB = BufRd.ar(2, tbuf, (wpos - (0.002 * sr)).wrap(0, sr * 12), 1, 4);
		live = (liveA * (1 - xf)) + (liveB * xf);
		LocalOut.kr([m, Select.kr(xf > 0.99, [dly, 0.002])]);
		live = live * (m * 4).clip(0, 1);
		// the loop: recorded from the taped input; then read at its tape speed, worn and written back each pass
		lph = Sweep.ar(t_newloop, sr).min(maxf - 1);
		BufWr.ar(sat, lbuf, Select.ar(K2A.ar(rec > 0.5), [DC.ar(maxf), lph]), 0);   // parked past the loop when idle
		SendReply.kr(Trig1.kr(rec < 0.5, 0.01) * (Delay1.kr(rec) > 0.5), '/td_loop', A2K.kr(lph));
		lp = Phasor.ar(Trig1.kr(loopon > 0.5, 0.01), m * (2 ** ((pitch - 0.6) * 5)).clip(0.25, 4),
			0, looplen.max(64));
		lrd = BufRd.ar(2, lbuf, lp, 1, 4) * loopon.lag(0.02);
		// wear (Overlap), per pass: a gentle low-pass, a touch of saturation and level loss, holes that grow
		wear = overlap.clip(0, 1).squared;
		dropout = 1 - (wear * 0.9 * (LFNoise1.kr(3) > (1 - (wear * 0.35))).lag(0.01));
		// (the saturation fades in with the wear, so at 0 the loop is written back exactly as read)
		wr = lrd + (((lrd * (1 + (wear * 0.6))).tanh / (1 + (wear * 0.6)) - lrd) * (wear * 4).clip(0, 1));
		wr = OnePole.ar(wr, wear * 0.55) * (1 - (wear * 0.004)) * dropout;
		wr = wr + (sat * odub * 0.7);
		BufWr.ar(Select.ar(K2A.ar((loopon > 0.5) * (m > 0.01)), [BufRd.ar(2, lbuf, lp, 1, 1), wr]), lbuf, lp, 1);
		// mix (Blend): the input through the tape <-> the loop
		sig = (live * (1 - blend)) + (lrd * blend.sqrt * 1.2);
		// echo (alt Blend): a tape delay on the live path, 0.33 s, fed back through the tape's tone
		echo = CombC.ar(LPF.ar(live, bw * 0.6), 0.6, 0.33, 2.5) * blend_alt * 0.5;
		sig = sig + echo;
		// wow (Size) and flutter (Density): the play head's speed wanders
		wow = (wowb + (size.clip(0, 1).squared * 0.006)) * (SinOsc.kr(0.55, 0, 0.6) + LFNoise2.kr(0.9, 0.4));
		// (flutter at full: about 0.5 % pitch swing; the first draft (0.35 ms of delay swing) at 7.3 Hz made sidebands as loud
		// as the note)
		flut = (flutb + (density.clip(0, 1).squared * 0.0001)) * (SinOsc.kr(7.3) * 0.7 + LFNoise1.kr(13, 0.3));
		mod = (0.012 + wow + flut).max(0.001);
		sig = DelayC.ar(sig, 0.05, mod);
		// the tape's tone: head bump, low cut, bandwidth (Age), then hiss and dropouts
		sig = BLowShelf.ar(sig, 90, 1, bump);
		sig = HPF.ar(sig, lo);
		sig = LPF.ar(LPF.ar(sig, (bw * window.clip(0, 1).linexp(0, 1, 1, 0.15)).clip(400, 19000)), bw * 1.3);
		hs = HPF.ar(PinkNoise.ar([1, 1]), 1500) * (hiss * (1 + (window * 2)) + (start_alt * 0.1)) * (m * 2).clip(0, 1);
		hs = LPF.ar(hs, bw);
		dropout = 1 - (size_alt * (LFNoise1.kr(4) > (1 - (size_alt * 0.4))).lag(0.015) * 0.9);
		// a glitch (Reset): 0 = dropout (80 ms), 1 = crinkle (fast wobble + crackle, 150 ms), 2 = skip (a stutter)
		gl = EnvGen.kr(Env([0, 1, 1, 0], [0.003, 0.08, 0.06]), t_glitch);
		sig = sig * (1 - (gl * (gtype < 0.5) * 0.92));
		sig = sig + (HPF.ar(Dust.ar([300, 300]) * WhiteNoise.ar, 2000) * 0.15 * gl * (gtype > 0.5) * (gtype < 1.5));
		sig = DelayC.ar(sig, 0.1, gl * (gtype > 0.5) * (gtype < 1.5) * SinOsc.kr(23).range(0, 0.004));
		sig = (sig * (1 - (gl * (gtype > 1.5)))) + (DelayN.ar(sig, 0.1, 0.06) * gl * (gtype > 1.5));
		sig = (sig * dropout) + hs;
		// stereo: the type's width, alt Window narrows it to one head
		wd = widthb * (1 - window_alt);
		mid = (sig[0] + sig[1]) * 0.5;
		side = (sig[0] - sig[1]) * 0.5 * wd;
		Out.ar(out, Limiter.ar(LeakDC.ar([mid + side, mid - side]), 0.95));
	})
];

if(~nrtTest.isNil, {
	s.waitForBoot({
		var t0;
		~neb.defs.do(_.add);
		~loopBuf = Buffer.alloc(s, ~neb.loopSeconds * s.sampleRate, 2);
		s.sync;
		~tapeIdx = 1;                        // cassette at load
		~deck = Synth(\td_deck, [\lbuf, ~loopBuf, \maxf, ~loopBuf.numFrames] ++ ~tapeArgs.(~tapes[~tapeIdx]));
		~nebSynth = ~deck;
		t0 = Main.elapsedTime;
		~settled = { Main.elapsedTime - t0 > 1.0 };
		~ctl = IdentityDictionary[\overlap_alt -> 0];
		~neb.controls.do { |n|
			OSCdef(("neb_" ++ n).asSymbol, { |msg| ~deck.set(n, msg[1]) }, ("/neb/" ++ n).asSymbol, recvPort: 3000);
		};
		OSCdef(\neb_overlap_alt, { |msg| ~ctl[\overlap_alt] = msg[1] }, '/neb/overlap_alt', recvPort: 3000);
		// Freeze = the transport: lit = running (as agreed), so the deck loads stopped, like a real one
		~motor = nil;
		OSCdef(\neb_freeze, { |msg|
			var m = (msg[1] > 0.5).binaryValue;
			if(m != ~motor, { ~motor = m; ~deck.set(\motor, m); ("sc_tapedeck tape " ++ ["stop", "start"][m]).postln });
		}, '/neb/freeze', recvPort: 3000);
		// Source = overdub (its latch)
		OSCdef(\neb_source, { |msg| ~deck.set(\odub, (msg[1] > 0.5).binaryValue) }, '/neb/source', recvPort: 3000);
		// Record: press = record a new loop (the old one fades), press = close it
		~recording = false;
		~recStart = 0;
		~lastRec = nil;
		OSCdef(\neb_record, { |msg|
			var v = msg[1] > 0.5;
			if(~lastRec.notNil and: { v != ~lastRec } and: { ~settled.() }, {
				if(~recording.not, {
					~recording = true;
					~recStart = Main.elapsedTime;
					~deck.set(\loopon, 0, \maxf, (~maxLoop.(~ctl[\overlap_alt]) * s.sampleRate).round.min(~loopBuf.numFrames),
						\t_newloop, 1, \rec, 1);
					"sc_tapedeck recording a loop".postln;
					// the length limit (alt Overlap) closes it by itself
					~recId = (~recId ? 0) + 1;
					{ var id = ~recId; ~maxLoop.(~ctl[\overlap_alt]).wait;
						if(~recording and: { ~recId == id }, { ~closeLoop.() }) }.fork(SystemClock);
				}, { ~closeLoop.() });
			});
			~lastRec = v;
		}, '/neb/record', recvPort: 3000);
		~closeLoop = { ~recording = false; ~deck.set(\rec, 0) };
		OSCdef(\td_loop, { |msg|
			var n = msg[3].asInteger;
			if(n > (0.2 * s.sampleRate), {
				~deck.set(\looplen, n, \loopon, 1);
				("sc_tapedeck loop (" ++ (n / s.sampleRate).round(0.1) ++ " s)").postln;
			}, { "sc_tapedeck loop too short, dropped".postln });
		}, '/td_loop');
		// File = tape type
		~lastFile = 0;
		OSCdef(\neb_filestate, { |msg|
			if((msg[1] > 0.5) and: { ~lastFile < 0.5 } and: { ~settled.() }, {
				~tapeIdx = (~tapeIdx + 1) % ~tapes.size;
				~deck.set(*~tapeArgs.(~tapes[~tapeIdx]));
				("sc_tapedeck tape type " ++ (~tapeIdx + 1) ++ " " ++ ~tapes[~tapeIdx][\name]).postln;
			});
			~lastFile = msg[1];
		}, '/neb/filestate', recvPort: 3000);
		// Reset = a glitch
		~lastReset = 0;
		OSCdef(\neb_reset, { |msg|
			var k;
			if((msg[1] > 0.5) and: { ~lastReset < 0.5 }, {
				k = 3.rand;
				~deck.set(\gtype, k, \t_glitch, 1);
				if(~tdLog == true, { ("TDLOG glitch " ++ ["dropout", "crinkle", "skip"][k]).postln });
			});
			~lastReset = msg[1];
		}, '/neb/reset', recvPort: 3000);
		"17_sc_tapedeck running".postln;
	});
});
