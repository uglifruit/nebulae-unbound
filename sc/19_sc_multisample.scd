/*
19_sc_multisample: a multisample player. Designed with the owner 2026-12-16 (four walk-through steps, all recommended
options; docs/SC_MULTISAMPLE.md). After the norns scripts timber and mx.samples (ideas only, no code). MIT.

Your sample sets live in the stick's samples/ folder, one subfolder per instrument (firmware uf2_15 copies it to the
module): samples/clarinet/C4_v1.wav, F#2.wav, Bb4_v2_rr3.flac ... Each file is named by its note (C4 = middle C;
# or b); _v1, _v2 .. are velocity layers (v1 the softest), _rr1, _rr2 .. round robins. Notes without a sample are
pitched from the nearest one. Played by gates on Reset at 1V/oct, 8 voices (the oldest is stolen). A note sustains
while its gate is high with firmware uf2_16 (the gate level, "resetgate"); on older firmware each gate plays the
whole sample. A note starts 12 ms after its gate, so the pitch that comes with the gate is the one it plays.

  Pitch + V/oct   the note (click = C3), in semitones
  Speed           octave: none between the clicks, -1 / -2 anticlockwise, +1 / +2 clockwise
  Density         velocity (knob + CV): the layer, the level and the tone
  Size            release (20 ms -> 5 s)
  Overlap         attack (1 ms -> 2 s)
  Window          tone: a low-pass that opens with velocity (dark -> fully open)
  Start           where in the sample a note starts (the start -> 90 % in)
  Blend           space: dry -> a big room
  Reset           a gate plays a note at Pitch (held = sustained, released = the release; firmware uf2_16)
  File            tap = the next instrument; held 1 s = the previous
  Freeze          the sustain pedal: lit = notes ring on after their gates
  Record          lit = sample your input (up to 20 s); unlit = it becomes an instrument tuned to Pitch's note
  Source          lit = round robin (each repeat of a note takes the next _rr file)
  alt (hold Source), each 0 = default: Start = loop sustain (off -> a short loop at the sample's end),
    Size = voices 8 -> 1, Density = velocity curve (even -> steep), Overlap = detune and spread,
    Window = filter resonance, Blend = your input mixed in
*/
~neb = ();
~neb.name = \sc_multisample;
// the controls the output synth holds (tools/sc_osc_tests.py reads them back)
~neb.controls = [\blend, \blend_alt];
~neb.maxSeconds = 30;                        // each file: up to its first 30 s
~neb.budget = 600;                           // each instrument: up to 600 s of audio (115 MB as mono)
~neb.recSeconds = 20;

~ctl = IdentityDictionary[\pitch -> 0.6, \speed -> 0.5, \start -> 0, \size -> 0.3, \density -> 0.8, \overlap -> 0,
	\window -> 1, \window_alt -> 0, \start_alt -> 0, \size_alt -> 0, \density_alt -> 0, \overlap_alt -> 0];

// ---- names, notes, velocity (sclang only: tools/sc_multisample_tests.py logic) ------------------------------------
~msNames = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];
~msName = { |m| ~msNames[m % 12] ++ ((m div: 12) - 1) };
~msPc = IdentityDictionary[$C -> 0, $D -> 2, $E -> 4, $F -> 5, $G -> 7, $A -> 9, $B -> 11];
// a file name -> [MIDI note, velocity layer, round robin], or nil when it names no note. The name's parts are split
// at _ and spaces; the note is the first part like C4, F#2, Bb4, c-1; v2 and rr3 parts anywhere
~msParse = { |name|
	var base = name.splitext[0], note, layer = 1, rr = 1;
	base.replace(" ", "_").split($_).do { |t|
		var tl = t.toLower;
		case
		{ note.isNil and: { "^[A-Ga-g][#b]?-?[0-9]$".matchRegexp(t) } } {
			var rest = t.drop(1), acc = 0;
			if(rest[0] == $#, { acc = 1; rest = rest.drop(1) }, {
				if(rest[0] == $b, { acc = -1; rest = rest.drop(1) }) });
			note = ((rest.asInteger + 1) * 12) + ~msPc[t[0].toUpper] + acc;
		}
		{ "^v[0-9]+$".matchRegexp(tl) } { layer = tl.drop(1).asInteger }
		{ "^rr[0-9]+$".matchRegexp(tl) } { rr = tl.drop(2).asInteger };
	};
	if(note.isNil or: { note < 0 } or: { note > 127 }, { nil }, { [note, layer, rr] })
};
// [[note, layer, rr, item] ..] -> (roots: sorted notes, groups: note -> layers (softest first) -> items (rr order))
~msMap = { |entries|
	var raw = Dictionary.new, groups = Dictionary.new;
	entries.do { |e|
		var d = raw[e[0]] ?? { Dictionary.new }, l;
		raw[e[0]] = d;
		l = d[e[1]] ?? { List.new };
		d[e[1]] = l;
		l.add([e[2], e[3]]);
	};
	raw.keysValuesDo { |m, d|
		groups[m] = d.keys.asArray.sort.collect { |k| d[k].asArray.sort { |a, b| a[0] <= b[0] }.collect(_[1]) };
	};
	(roots: groups.keys.asArray.sort, groups: groups, rr: Dictionary.new)
};
// the sample for a note: the nearest root (a tie: the one below), the layer from velocity, the next round robin
~msPick = { |map, note, vel, rrOn = false|
	var roots = map[\roots], root, layers, li, vars, key, k = 0;
	if(roots.isEmpty, { nil }, {
		root = roots[roots.collect { |r| (r - note).abs + (if(r > note, 0.1, 0)) }.minIndex];
		layers = map[\groups][root];
		li = (vel.clip(0, 1) * layers.size).floor.asInteger.clip(0, layers.size - 1);
		vars = layers[li];
		if(rrOn and: { vars.size > 1 }, {
			key = (root * 100) + li;
			k = map[\rr][key] ? 0;
			map[\rr][key] = (k + 1) % vars.size;
		});
		[root, vars[k], li, k]
	})
};
~msOct = { |sp| case { sp < 0.2 } { -2 } { sp < 0.36 } { -1 } { sp <= 0.64 } { 0 } { sp <= 0.8 } { 1 } { true } { 2 } };
~msNote = { (48 + ((~ctl[\pitch] - 0.6) * 60)).round.asInteger + (12 * ~msOct.(~ctl[\speed])) };
~msVoices = { 8 - (~ctl[\size_alt].clip(0, 1) * 7.999).floor.asInteger };
// level: -30 dB at velocity 0 .. 0 dB at 1, through the curve (alt Density: exponent 1 -> 4)
~msAmp = { |vel| 0.5 * (10 ** (-1.5 * (1 - (vel.clip(0, 1) ** (4 ** ~ctl[\density_alt].clip(0, 1)))))) };
// loop sustain (alt Start): off below 0.02, then a loop of the sample's last 60 % -> 5 % (at least 2048 frames)
~msLoop = { |frames, startF|
	var a = ~ctl[\start_alt];
	if(a > 0.02, { ((frames - startF) * a.linexp(0.02, 1, 0.6, 0.05)).max(2048).min(frames - startF - 4).max(0) },
		{ 0 })
};
// the instruments: each subfolder of dir with named audio files (sorted), and dir's own files as one more
~msScan = { |dir|
	var ok = { |pn| var f = pn.fileName;
		(f[0] != $.) and: { [".wav", ".aif", ".aiff", ".flac"].any { |x| f.toLower.endsWith(x) } }
			and: { ~msParse.(f).notNil } };
	var pn = PathName(dir), out = [], top;
	top = pn.files.select(ok).collect(_.fullPath).sort;
	if(top.size > 0, { out = out.add([dir.withoutTrailingSlash.basename, top]) });
	pn.folders.select { |f| f.folderName[0] != $. }.sort { |a, b| a.folderName <= b.folderName }.do { |f|
		var fs = f.files.select(ok).collect(_.fullPath).sort;
		if(fs.size > 0, { out = out.add([f.folderName, fs]) });
	};
	out
};
// the built-in instrument when there are no samples: a soft FM tone at C4, 2.5 s
~msTone = { |sr|
	var n = (2.5 * sr).asInteger, w = 2pi * 261.6256;
	FloatArray.fill(n, { |i| var t = i / sr;
		sin((w * t) + (sin(w * 2 * t) * 1.2 * exp(t.neg * 4))) * 0.5 * exp(t.neg * 2.2) * (1 - exp(t.neg * 400)) })
};

// ---- the synths -----------------------------------------------------------------------------------------------------
// a voice: the sample from startF at rate (a double-free Sweep for the first pass, then a Phasor loop if looping),
// a 5 ms fade at the sample's end when not looping, ASR envelope, low-pass opening with velocity, pan
~msVoiceDef = { |name, nch|
	SynthDef(name, { |out = 0, buf = 0, frames = 48000, rate = 1, startF = 0, amp = 0.5, vel = 1, gate = 1, pan = 0,
		loopLen = 0, overlap = 0, size = 0.3, window = 1, window_alt = 0|
		var r = rate * BufRateScale.kr(buf), sr = SampleRate.ir;
		var endF = (frames - 2).max(1);
		var first = (startF + Sweep.ar(0, r * sr)).min(endF);
		var reached = first >= endF;
		var loopOn = loopLen > 64;
		var ls = (endF - loopLen).max(startF);
		var lp = Phasor.ar(reached, r, ls, endF, ls);
		var pos = Select.ar(reached * loopOn, [first, lp]);
		var tail = Select.ar(loopOn, [((endF - first) / ((r * sr * 0.005) + 1)).clip(0, 1), DC.ar(1)]);
		var sig = BufRd.ar(nch, buf, pos, 0, 4);
		var atk = overlap.clip(0, 1).linexp(0, 1, 0.001, 2), rel = size.clip(0, 1).linexp(0, 1, 0.02, 5);
		var env = EnvGen.ar(Env.asr(atk, 1, rel, [2, -4]), gate, doneAction: 2);
		var cutoff = (window.clip(0, 1).linexp(0, 1, 150, 19000) * (2 ** ((vel - 1) * 2))).clip(30, 19000);
		var rq = (1 - (window_alt.clip(0, 1) * 0.85)).min(19000 / cutoff);
		sig = if(nch == 1, { Pan2.ar(sig, pan) }, { Balance2.ar(sig[0], sig[1], pan) });
		sig = RLPF.ar(sig, Lag.kr(cutoff, 0.02), Lag.kr(rq, 0.02));
		FreeSelf.kr(A2K.kr(reached) * (1 - loopOn));
		Out.ar(out, sig * env * tail * amp);
	})
};
~neb.defs = [
	~msVoiceDef.(\ms_voice1, 1),
	~msVoiceDef.(\ms_voice2, 2),
	// the output: the voices' bus, the room (Blend), your input (alt Blend; and while sampling), a limiter
	SynthDef(\ms_out, { |in = 16, out = 0, blend = 0.2, blend_alt = 0, mon = 0|
		var sig = In.ar(in, 2), b = Lag.kr(blend.clip(0, 1), 0.05);
		var wet = FreeVerb2.ar(sig[0], sig[1], 1, 0.85, 0.4);
		sig = (sig * (1 - (b * 0.5))) + (wet * b * 1.5);
		sig = sig + (SoundIn.ar([0, 1]) * (blend_alt + mon).clip(0, 1));
		Out.ar(out, Limiter.ar(LeakDC.ar(sig), 0.95));
	}),
	// samples the input until gate 0 or the buffer is full, then reports the length
	SynthDef(\ms_rec, { |buf = 0, gate = 1, maxf = 960000|
		var n = A2K.kr(Sweep.ar(0, SampleRate.ir)), in = SoundIn.ar([0, 1]);
		var tr = Trig1.kr(((gate < 0.5) + (n >= maxf)) > 0, 1);
		var pk = A2K.kr(RunningMax.ar(in[0].abs.max(in[1].abs)));
		RecordBuf.ar(in, buf, loop: 0);
		SendReply.kr(tr, '/ms_rec', [n, pk]);
		FreeSelf.kr(TDelay.kr(tr, 0.02));
	})
];

// ---- live -----------------------------------------------------------------------------------------------------------
if(~nrtTest.isNil, {
	// hardware 2026-12-20 (neb_sclog.txt): "No more buffer numbers" on the second set's load, so File did nothing.
	// The firmware's startup file sets Technobear's maxLogins = 4, which splits the server's buffer numbers four
	// ways: 1024 -> 256 for this patch, and two sets of 185 samples don't fit while the old one waits to be freed.
	// 8192 -> 2048 each (the table costs a few hundred kB)
	s.options.numBuffers = 8192;
	s.waitForBoot({
		var t0;
		~neb.defs.do(_.add);
		~bus = Bus.audio(s, 2);
		~vg = Group.head(s);
		~recBuf = Buffer.alloc(s, ~neb.recSeconds * s.sampleRate, 2);
		s.sync;
		~out = Synth.after(~vg, \ms_out, [\in, ~bus]);
		~nebSynth = ~out;
		t0 = Main.elapsedTime;
		~settled = { Main.elapsedTime - t0 > 1.0 };        // edges in the first second after load are ignored
		~insts = ~msScan.(~msDir ? "/home/alarm/samples");
		if(~insts.isEmpty, {
			"sc_multisample no samples (a samples folder on the stick, firmware uf2_15): the built-in tone".postln;
			~insts = [["tone", \tone]];
		});
		~instIdx = -1;
		~cur = nil;                                 // the instrument that plays
		~loaded = nil;                              // the stick instrument in memory (~cur, or behind your sample)
		~recInst = nil;
		~loading = false;
		~voices = List.new;
		~sustained = List.new;
		~held = nil;
		~sustain = false;
		~rrOn = false;
		~count = { ~insts.size + (if(~recInst.notNil, 1, 0)) };
		~announce = { |idx, inst, extra|
			("sc_multisample instrument " ++ (idx + 1) ++ " " ++ inst[\name] ++ " (" ++ extra ++ ")").postln };
		// loads instrument idx in the background (the old one plays until the new one is ready). File taps while a
		// load runs aren't lost (hardware 2026-12-20: a 185-file set takes seconds on the module's card): ~want is
		// where the taps lead, and when a load ends it goes on to ~want, skipping the sets in between
		~want = nil;
		~step = { |d| ~want = ((~want ? ~instIdx) + d) % ~count.(); ~loadInst.(~want) };
		~loadInst = { |idx|
			var spec;
			if(~loading.not, {
				if(idx >= ~insts.size, {
					if(~recInst.notNil, { ~cur = ~recInst; ~instIdx = idx; ~announce.(idx, ~recInst, "your sample") });
					~want = nil;
				}, {
					~loading = true;
					spec = ~insts[idx];
					Routine({
						var entries = [], secs = 0, over = 0, bufs = [], old, t1 = Main.elapsedTime, failed = 0;
						if(spec[1] == \tone, {
							var b = Buffer.loadCollection(s, ~msTone.(s.sampleRate), 1);
							s.sync;
							bufs = [b];
							entries = [[60, 1, 1, [b, b.numFrames, 1]]];
							secs = 2.5;
						}, {
							spec[1].do { |path, k|
								var p = ~msParse.(path.basename), sf = SoundFile.openRead(path), nf, ch, fsr, b;
								if(sf.notNil, {
									fsr = sf.sampleRate;
									nf = sf.numFrames.min(~neb.maxSeconds * fsr).asInteger;
									ch = sf.numChannels.clip(1, 2);
									sf.close;
									if((secs + (nf / fsr)) > ~neb.budget, { over = over + 1 }, {
										// a file that can't get a buffer is counted, not thrown: a throw here ended the
										// load with ~loading still set, and File was dead from then on
										b = try { Buffer.readChannel(s, path, 0, nf, (0 .. (ch - 1))) } { nil };
										if(b.isNil, { failed = failed + 1 }, {
											secs = secs + (nf / fsr);
											bufs = bufs.add(b);
											entries = entries.add([p[0], p[1], p[2], [b, nf, ch]]);
										});
										if((k % 16) == 15, { s.sync });
									});
								});
							};
							s.sync;
						});
						old = ~loaded;
						~loaded = (name: spec[0], map: ~msMap.(entries), bufs: bufs);
						~cur = ~loaded;
						~instIdx = idx;
						~loading = false;
						~announce.(idx, ~cur, entries.size.asString ++ " samples, " ++ secs.round(0.1) ++ " s"
							++ (if(over > 0, { ", " ++ over ++ " over the " ++ ~neb.budget ++ " s budget" }, { "" }))
							++ (if(failed > 0, { ", " ++ failed ++ " NOT loaded (no buffer)" }, { "" })));
						("ms_timing loaded in " ++ (Main.elapsedTime - t1).round(0.01) ++ " s").postln;
						// the old samples go once their notes have rung out
						if(old.notNil, { SystemClock.sched(6, { old[\bufs].do(_.free); nil }) });
						if(~want.notNil and: { ~want != idx }, { ~loadInst.(~want) }, { ~want = nil });
					}).play(SystemClock);
				});
			});
		};
		~loadInst.(0);

		// ---- notes ------------------------------------------------------------------------------------------------
		~noteOn = {
			var note = ~msNote.(), vel = ~ctl[\density].clip(0, 1), sp = ~ctl[\overlap_alt].clip(0, 1);
			var pick, root, item, frames, startF, x, detune;
			if(~cur.notNil, {
				pick = ~msPick.(~cur[\map], note, vel, ~rrOn);
				if(pick.notNil, {
					root = pick[0];
					item = pick[1];
					while({ ~voices.size >= ~msVoices.() }, {           // the oldest voice is stolen (10 ms)
						var v = ~voices.removeAt(0);
						v.set(\gate, -1.01);
						~sustained.remove(v);
						if(~held == v, { ~held = nil });
					});
					detune = sp * 30 * 1.0.rand2;                           // cents
					frames = item[1];
					startF = (~ctl[\start].clip(0, 1) * 0.9 * frames).asInteger;
					x = Synth.head(~vg, if(item[2] == 1, \ms_voice1, \ms_voice2), [\out, ~bus, \buf, item[0],
						\frames, frames, \rate, 2 ** ((note - root + (detune / 100)) / 12), \startF, startF,
						\amp, ~msAmp.(vel), \vel, vel, \pan, sp * 0.7 * 1.0.rand2,
						\loopLen, if(~gateMode, { ~msLoop.(frames, startF) }, { 0 }),         // one-shots don't loop
						\overlap, ~ctl[\overlap], \size, ~ctl[\size], \window, ~ctl[\window],
						\window_alt, ~ctl[\window_alt]]);
					~voices.add(x);
					x.onFree({ ~voices.remove(x); ~sustained.remove(x); if(~held == x, { ~held = nil }) });
					~held = x;
					if(~msLog == true, { ("MSLOG note " ++ ~msName.(note) ++ " from " ++ ~msName.(root) ++ " layer "
						++ (pick[2] + 1) ++ " rr " ++ (pick[3] + 1) ++ " voices " ++ ~voices.size).postln });
				});
			});
		};
		~noteOff = {
			if(~held.notNil, {
				if(~sustain, { ~sustained.add(~held) }, {
					~held.set(\gate, 0);
					if(~msLog == true, { "MSLOG release".postln });
				});
				~held = nil;
			});
		};
		// Gates. The firmware's "reset" is a 10 ms pulse per rising edge; firmware uf2_16 also sends "resetgate", the
		// real gate level (the jack high or the button held), so a note sustains while the gate is high. Without it
		// (older firmware) each pulse plays a one-shot note: the whole sample. A note starts ~msCatch after its gate,
		// so a sequencer's pitch, which arrives with the gate or a poll pass later, is the one it plays (on the module
		// the note was a step behind). A gate that ends before its note has started releases it as soon as it does
		~msCatch = 0.012;
		~gateMode = false;
		~pending = false;
		~releaseNow = false;
		~noteSoon = {
			~pending = true;
			~releaseNow = false;
			SystemClock.sched(~msCatch, {
				~pending = false;
				~noteOn.();
				if(~releaseNow, { ~noteOff.() });
				nil
			});
		};
		~lastGate = 0;
		OSCdef(\neb_resetgate, { |msg|
			~gateMode = true;
			if((msg[1] > 0.5) and: { ~lastGate < 0.5 } and: { ~settled.() }, { ~noteSoon.() });
			if((msg[1] < 0.5) and: { ~lastGate > 0.5 }, { if(~pending, { ~releaseNow = true }, { ~noteOff.() }) });
			~lastGate = msg[1];
		}, '/neb/resetgate', recvPort: 3000);
		~lastReset = 0;
		OSCdef(\neb_reset, { |msg|
			if(~gateMode.not and: { msg[1] > 0.5 } and: { ~lastReset < 0.5 } and: { ~settled.() }, { ~noteSoon.() });
			~lastReset = msg[1];
		}, '/neb/reset', recvPort: 3000);

		// ---- knobs ------------------------------------------------------------------------------------------------
		[\pitch, \speed, \start, \density, \overlap, \start_alt, \size_alt, \density_alt, \overlap_alt].do { |n|
			OSCdef(("neb_" ++ n).asSymbol, { |msg| ~ctl[n] = msg[1] }, ("/neb/" ++ n).asSymbol, recvPort: 3000);
		};
		[\size, \window, \window_alt].do { |n|                     // these follow the knob in sounding notes too
			OSCdef(("neb_" ++ n).asSymbol, { |msg| ~ctl[n] = msg[1]; ~vg.set(n, msg[1]) }, ("/neb/" ++ n).asSymbol,
				recvPort: 3000);
		};
		~neb.controls.do { |n|
			OSCdef(("neb_" ++ n).asSymbol, { |msg| ~out.set(n, msg[1]) }, ("/neb/" ++ n).asSymbol, recvPort: 3000);
		};

		// ---- buttons ----------------------------------------------------------------------------------------------
		// Freeze: the sustain pedal
		OSCdef(\neb_freeze, { |msg|
			var v = msg[1] > 0.5;
			if(v != ~sustain, {
				~sustain = v;
				if(v.not, { ~sustained.do { |x| x.set(\gate, 0) }; ~sustained.clear });
				("sc_multisample sustain " ++ ["off", "on"][v.binaryValue]).postln;
			});
		}, '/neb/freeze', recvPort: 3000);
		// Source: round robin
		OSCdef(\neb_source, { |msg|
			var v = msg[1] > 0.5;
			if(v != ~rrOn, { ~rrOn = v; ("sc_multisample round robin " ++ ["off", "on"][v.binaryValue]).postln });
		}, '/neb/source', recvPort: 3000);
		// Record: lit = sampling your input (you hear it); unlit = it becomes an instrument at Pitch's note
		~recSynth = nil;
		~lastRec = nil;
		OSCdef(\neb_record, { |msg|
			var v = msg[1] > 0.5;
			if(~lastRec.notNil and: { v != ~lastRec } and: { ~settled.() }, {
				if(v, {
					if(~recSynth.isNil, {
						~recSynth = Synth.before(~out, \ms_rec, [\buf, ~recBuf, \maxf, ~recBuf.numFrames]);
						~out.set(\mon, 1);
						"sc_multisample sampling".postln;
					});
				}, {
					if(~recSynth.notNil, { ~recSynth.set(\gate, 0) });
				});
			});
			~lastRec = v;
		}, '/neb/record', recvPort: 3000);
		OSCdef(\ms_rec, { |msg|
			var n = msg[3].asInteger, note = ~msNote.(), pk = msg[4] ? 1;
			~recSynth = nil;
			~out.set(\mon, 0);
			// hardware 2026-12-20: Record with nothing at the input made a silent instrument (every note silent).
			// A sample that never reached -60 dB is dropped and the instrument stays
			if(pk < (~msSilent ? 0.001), {
				("sc_multisample nothing heard while sampling (peak " ++ pk.ampdb.round(1) ++ " dB), dropped").postln;
			}, {
			if(n > (0.1 * s.sampleRate), {
				~recInst = (name: "your sample", map: ~msMap.([[note, 1, 1, [~recBuf, n, 2]]]), bufs: []);
				~cur = ~recInst;
				~instIdx = ~insts.size;
				~want = nil;
				("sc_multisample sampled " ++ (n / s.sampleRate).round(0.1) ++ " s at " ++ ~msName.(note)).postln;
			}, { "sc_multisample sample too short, dropped".postln });
			});
		}, '/ms_rec');
		// File: a tap (released within 1 s) = the next instrument; held 1 s = the previous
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
						~step.(-1);
					});
					nil
				});
			});
			if((msg[1] < 0.5) and: { ~lastFile > 0.5 } and: { ~fileDown }, {
				~fileDown = false;
				if(~fileHeld.not, { ~step.(1) });
			});
			~lastFile = msg[1];
		}, '/neb/filestate', recvPort: 3000);
		"19_sc_multisample running".postln;
	});
});
