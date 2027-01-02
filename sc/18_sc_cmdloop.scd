// nebconfigbegin
// window_alt,0.5
// nebconfigend
/*
18_sc_cmdloop: a looper played by a sequence of commands. Designed with the owner 2026-12-16 (four walk-through
steps, all recommended options; docs/SC_CMDLOOP.md). After norns' softcut sequencers (ideas only, no code). MIT.

The loop (a grab of your input, or a file from the stick's records/ folder) is cut into 16 slices a bar. On every
step of the clock a command tells the play head what to do with its slice: play, reverse, half speed, double speed,
skip ahead, repeat (stutter), back to the start, hold, mute. Every step starts on the grid, so it never drifts.

  Reset           clock in: one pulse = a 16th. No clock = its own tempo (Speed); a pause, then a clock = step 1
  Start           PROGRAM 1..16 (gentle -> wild; 16 = new random commands every bar)
  Density         MUTATION: random commands replace steps of the program (0 = the program as it is)
  Size            STEP: how long each command lasts: a 16th, an 8th, a quarter, a half note
  Overlap         REPEAT size: the slice a 'repeat' stutters, 1/32 .. 1/4 note
  Window          TRANSITIONS: instant jumps <-> tape-like ramps between speeds
  Blend           MIX: your input <-> the looper
  Pitch + V/oct   transpose (each step restarts on the grid, so it stays in time)
  Speed           tempo when nothing is patched into Reset: 60 .. 120 (centre) .. 180 BPM
  Record          grab 1, 2 or 4 bars of your input (alt Start), from the next bar line
  File            tap = the next file from records/ (firmware uf2_12); held 1 s = back to your last grab
  Freeze          lock the sequence: the mutations stop changing
  Source          bypass (lit): the plain loop, no commands; hold = alt layer
  alt (hold Source), each 0 = default: Start = grab length 1 / 2 / 4 bars, Size = swing, Density = the commands
    mutation uses (all -> speed only), Overlap = loop length (the whole loop -> 1 beat), Window = filter
    (LP <- off -> HP), Blend = how quiet a 'mute' is (silence -> half)
*/
~neb = ();
~neb.name = \sc_cmdloop;
~neb.controls = [\blend, \window_alt];
~neb.maxSeconds = 30;

~ctl = IdentityDictionary[\pitch -> 0.6, \speed -> 0.5, \start -> 0, \size -> 0, \density -> 0, \overlap -> 0.4,
	\window -> 0.1, \blend -> 1, \freeze -> 0, \source -> 0, \start_alt -> 0, \size_alt -> 0, \density_alt -> 0,
	\overlap_alt -> 0, \window_alt -> 0.5, \blend_alt -> 0];

// ---- commands and programs -------------------------------------------------------------------------------------------
// P play, R reverse, H half speed, D double speed, S skip ahead, T repeat (stutter), B back to the start, O hold, M mute
~cmdNames = (P: "play", R: "reverse", H: "half", D: "double", S: "skip", T: "repeat", B: "back", O: "hold", M: "mute");
~programs = [
	"PPPPPPPPPPPPPPPP", "PPPRPPPRPPPRPPPR", "PPPPPPPPPPPPPPHH", "PPPPPPPTPPPPPPTT",
	"PPPPBPPPPPPPBPPP", "PPDDPPDDPPDDPPHH", "PPPPPPPPRRRRPPPP", "PTPSPTPSPTPSPTPS",
	"PPMPPPMPPMPPPMPP", "PHPHPHPHDDDDRRRR", "PSPSSPSPPSPSSPSP", "TTPPTTPPTTPPTTTT",
	"ROROPPRORPRPOOPR", "DDHHRRTTSSBBMMPP", "RTDHSMRTDHSMRTDH", "????????????????"
];
~allCmds = "PRHDSTBOM";
~speedCmds = "PRHD";
~progIndex = { (~ctl[\start].clip(0, 1) * 15.99).floor.asInteger };
~stepDiv = { [1, 2, 4, 8][(~ctl[\size].clip(0, 1) * 3.99).floor.asInteger] };      // clock pulses per command
~grabBars = { [1, 2, 4][(~ctl[\start_alt].clip(0, 1) * 2.99).floor.asInteger] };
// the mutation dice: per step a value (mutated if under Density) and a command; rolled at each bar unless frozen
~dice = Array.fill(16, { 1.0.rand });
~diceCmd = Array.fill(16, { 1.0.rand });
~randProg = Array.fill(16, { ~allCmds.choose });
~rollDice = {
	~dice = Array.fill(16, { 1.0.rand });
	~diceCmd = Array.fill(16, { 1.0.rand });
	~randProg = Array.fill(16, { ~allCmds.choose });
};
// the command for program step i
~cmdAt = { |i|
	var prog = ~programs[~progIndex.()], c = prog[i % 16], pool;
	if(c == $?, { c = ~randProg[i % 16] });
	pool = if(~ctl[\density_alt] > 0.5, { ~speedCmds }, { ~allCmds });
	if(~dice[i % 16] < ~ctl[\density].clip(0, 1), { c = pool[(~diceCmd[i % 16] * pool.size).floor.asInteger.clip(0, pool.size - 1)] });
	if(~ctl[\source] > 0.5, { c = $P });                  // bypass
	c
};

// ---- the loop: a buffer, its used frames and its sample rate; nsteps = 16 per bar ----------------------------------
~loop = nil;                                              // (buf:, frames:, sr:, bars:)
~nsteps = { if(~loop.isNil, { 16 }, { ~loop[\bars] * 16 }) };
// the loop's steps actually used (alt Overlap: the whole loop -> 1 beat = 4 steps)
~usedSteps = { var n = ~nsteps.(); (n * ((4 / n) ** ~ctl[\overlap_alt].clip(0, 1))).round.asInteger.clip(4, n) };

// ---- one tick: the event for clock pulse k (the clock below calls it). Returns [] or [[def, args]] -----------------
~k = 0;
~prev = nil;                                              // the last slice: (pos:, rate:, t:) for 'hold'
~clTick = { |dt|
	var div = ~stepDiv.(), ev = [], c, n, used, sl, slen, pos, rate, rev = 0, rep = 0, dur, amp = 1, bars, step, fr, srate;
	if(~k % (16 * div) == 0 and: { ~ctl[\freeze] < 0.5 }, { ~rollDice.() });
	if(~k % div == 0 and: { ~loop.notNil }, {
		step = (~k / div).floor.asInteger;
		c = ~cmdAt.(step);
		n = ~nsteps.();
		used = ~usedSteps.();
		sl = (step * div) % used;                     // the slice on the grid
		fr = ~loop[\frames];
		slen = fr / n;                                // frames per slice (16 a bar)
		srate = ~loop[\sr] / 48000;                   // file rate against the server's
		pos = sl * slen;
		rate = 1;
		dur = dt * div;
		switch(c,
			$R, { rev = 1; pos = (sl + div) * slen },
			$H, { rate = 0.5 },
			$D, { rate = 2 },
			$S, { pos = ((sl + 4) % used) * slen },
			$T, { rep = ~ctl[\overlap].clip(0, 1).linexp(0, 1, dt * 0.5, dt * 4).min(dur) },
			$B, { pos = 0 },
			$O, { if(~prev.notNil, { pos = (~prev[\pos] + (~prev[\rate] * (SystemClock.seconds - ~prev[\t]) * ~loop[\sr]))
				.wrap(0, used * slen); rate = ~prev[\rate] }) },
			$M, { amp = ~ctl[\blend_alt].clip(0, 1) * 0.5 }
		);
		~prev = (pos: pos, rate: rate * (if(rev == 1, -1, 1)), t: SystemClock.seconds);
		~lastCmd = c;
		if(amp > 0, {
			ev = [[\cl_slice, [\buf, ~loop[\buf], \pos, pos, \frames, (used * slen).round, \rate, rate * srate,
				\rev, rev, \rep, rep, \dur, dur, \amp, amp, \glide, ~ctl[\window].clip(0, 1) * 0.15,
				\fade, 0.002 + (~ctl[\window].clip(0, 1) * 0.018), \pitch, ~ctl[\pitch]]]];
		});
	});
	~k = ~k + 1;
	ev
};

// ---- the voices --------------------------------------------------------------------------------------------------
~neb.defs = [
	// one command: plays the loop from pos at rate (x pitch, backwards if rev), repeating its first `rep` seconds
	// if rep > 0, for dur seconds with short fades; the rate glides in from the last one (Window)
	SynthDef(\cl_slice, { |out = 16, buf = 0, pos = 0, frames = 48000, rate = 1, rev = 0, rep = 0, dur = 0.125, amp = 1,
		glide = 0, fade = 0.003, pitch = 0.6, from = 1|
		var tr = (2 ** ((pitch - 0.6) * 5)).clip(0.25, 4);
		var ra = EnvGen.kr(Env([from, rate], [glide.max(0.0001)], \sin)) * tr;   // frames a sample (rate x file sr)
		var dir = 1 - (2 * rev);
		var ph = Sweep.ar(0, ra * SampleRate.ir);
		var php = Select.ar(K2A.ar(rep > 0), [ph, ph.wrap(0, (rep * SampleRate.ir * ra).max(1))]);
		var idx = (pos + (dir * php)).wrap(0, frames);
		var sig = BufRd.ar(2, buf, idx, 1, 4);
		var env = EnvGen.ar(Env([0, 1, 1, 0], [fade, (dur - fade).max(0.001), fade]), doneAction: 2);
		// a repeat re-attacks: a 3 ms fade out and in at each turn, from the repeat's own phase
		var rf = (rep * SampleRate.ir * ra).max(1);
		var fr = php / rf, edge = 0.003 / rep.max(0.006);
		var rpe = Select.ar(K2A.ar(rep > 0), [DC.ar(1), (fr.min(1 - fr) / edge).clip(0, 1)]);
		Out.ar(out, sig * env * rpe * amp);
	}),
	// the master: looper (bus) <-> input, the filter (alt Window), a limiter
	SynthDef(\cl_master, { |in = 16, out = 0, blend = 1, window_alt = 0.5|
		var loop = In.ar(in, 2), inp = SoundIn.ar([0, 1]);
		var b = blend.lag(0.05).clip(0, 1);
		var sig = (inp * cos(b * 0.5pi)) + (loop * sin(b * 0.5pi));
		var lpOn = ((0.45 - window_alt) / 0.45).clip(0, 1), hpOn = ((window_alt - 0.55) / 0.45).clip(0, 1);
		sig = LPF.ar(sig, 18000 * (0.006 ** lpOn));
		sig = HPF.ar(sig, 20 * (300 ** hpOn));
		Out.ar(out, Limiter.ar(LeakDC.ar(sig), 0.95));
	}),
	// grabs the input into buf until gate 0 (or maxf), then reports the frames
	SynthDef(\cl_rec, { |buf = 0, gate = 1, maxf = 1440000|
		var n = A2K.kr(Sweep.ar(0, SampleRate.ir));
		var tr = Trig1.kr(((gate < 0.5) + (n >= maxf)) > 0, 1);
		RecordBuf.ar(SoundIn.ar([0, 1]), buf, loop: 0);
		SendReply.kr(tr, '/cl_rec', n);
		FreeSelf.kr(TDelay.kr(tr, 0.02));
	})
];
~bus = 16;

// the records folder (shared with the turntable)
~clFindFiles = { |dir|
	var isAudio = { |p| [".wav", ".aif", ".aiff", ".flac"].any { |x| p.toLower.endsWith(x) } };
	(dir +/+ "*").pathMatch.select(isAudio).sort
};

if(~nrtTest.isNil, {
	s.waitForBoot({
		var t0;
		~neb.defs.do(_.add);
		~files = ~clFindFiles.(~clDir ? "/home/alarm/records");
		~grabBufs = 2.collect { Buffer.alloc(s, ~neb.maxSeconds * s.sampleRate, 2) };
		~grabNext = 0;
		~lastGrab = nil;
		s.sync;
		~voices = Group.head(s);
		~nebSynth = Synth.after(~voices, \cl_master, [\in, ~bus, \blend, ~ctl[\blend], \window_alt, 0.5]);
		t0 = Main.elapsedTime;
		~settled = { Main.elapsedTime - t0 > 1.0 };
		~lout = 0.032;
		~ahead = 0.030;
		~dt = 0.125;
		~ext = false;
		~lastPulse = nil;
		~nextGrid = SystemClock.seconds + 0.3;
		~lastFiredGrid = -100;
		~internalDt = {
			var sp = ~ctl[\speed].clip(0, 1);
			var bpm = if(sp < 0.5, { 120 * (2 ** ((sp - 0.5) * 2)) }, { 120 * (1.5 ** ((sp - 0.5) * 2)) });
			60 / bpm / 4
		};
		~swing = { ~ctl[\size_alt].clip(0, 1) * 0.33 };
		~lastRate = 1;
		// a grab waits for the next bar line; it lasts its bars, then becomes the loop
		~grabPending = false;
		~grabbing = nil;
		~onBar = { |lat|
			if(~grabPending, {
				var b = ~grabBufs[~grabNext], bars = ~grabBars.();
				~grabPending = false;
				~grabbing = (buf: b, bars: bars, end: ~k + (bars * 16));
				s.makeBundle(lat, { ~recSynth = Synth.head(s, \cl_rec, [\buf, b, \maxf, b.numFrames]) });
				("sc_cmdloop grabbing " ++ bars ++ " bar" ++ (if(bars > 1, "s", ""))).postln;
			});
			if(~grabbing.notNil and: { ~k >= ~grabbing[\end] }, {
				var rs = ~recSynth;
				s.makeBundle(lat, { rs.set(\gate, 0) });
			});
		};
		~fire = { |grid|
			var k = ~k;
			var t = grid + (if(k.odd, { ~swing.() * ~dt }, { 0 }));
			var lat0 = t - ~lout - SystemClock.seconds;
			var lat = lat0.max(0);
			var ev;
			if(k % 16 == 0, { ~onBar.(lat) });
			ev = ~clTick.(~dt);
			s.makeBundle(lat, {
				~lastNodes = ev.collect { |e| Synth.head(~voices, e[0], [\out, ~bus, \from, ~lastRate] ++ e[1]) };
			});
			ev.do { |e| var a = e[1]; ~lastRate = a[a.indexOf(\rate) + 1] };
			~lastServerTime = SystemClock.seconds + lat;
			~lastFiredGrid = grid;
			if((~scpLog == true) and: { lat0 < 0 }, { ("SCPLOG late " ++ (lat0 * -1000).round(0.1)).postln });
			if(~scpLog == true, { ("SCPLOG fire " ++ k ++ " " ++ grid.round(0.0001) ++ " " ++ t.round(0.0001)
				++ " " ++ SystemClock.seconds.round(0.0001)).postln });
			if((~clLog == true) and: { ev.size > 0 }, { ("CLLOG " ++ ~lastCmd).postln });
		};
		~onPulse = {
			var t = SystemClock.seconds, d;
			if(~lastPulse.isNil or: { (t - ~lastPulse) > max(2, 4 * ~dt) }, {
				~k = 0;                       // first pulse, or after a gap: step 1, now
				~ext = true;
				~pendDt = nil;
				if(~lastNodes.notNil and: { ~lastServerTime > SystemClock.seconds }, {
					var nodes = ~lastNodes;
					s.makeBundle(~lastServerTime - SystemClock.seconds, { nodes.do(_.free) });
					if(~scpLog == true, { ("SCPLOG cancel " ++ ~lastFiredGrid.round(0.0001)).postln });
					~fire.(t + ~lout);
				}, {
					if(~lastServerTime.notNil and: { (~lastServerTime + ~lout) > (t - 0.05) }, {
						~k = 1;
						~lastFiredGrid = t;
						if(~scpLog == true, { "SCPLOG standin".postln });
					}, {
						~fire.(t + ~lout);
					});
				});
				~nextGrid = t + ~dt;
				~nPulse = 0;
			}, {
				var e = t - ~lastFiredGrid;
				d = t - ~lastPulse;
				~ext = true;
				~nPulse = ~nPulse + 1;
				if(~nPulse == 1, {
					~dt = d.clip(0.03, 2);
					~pendDt = nil;
					if(e > (0.5 * d), {
						~fire.(t + ~lout);
						~nextGrid = t + ~dt;
					}, {
						~nextGrid = ~lastFiredGrid + ~dt + (0.5 * e);
					});
				}, { if((e > (-0.4 * ~dt)) and: { e < (0.6 * ~dt) }, {
					if((d - ~dt).abs > (0.15 * ~dt), {
						if(~pendDt.notNil and: { (d - ~pendDt).abs < (0.1 * d) }, {
							~dt = d.clip(0.03, 2);
							~nextGrid = t + ~dt;
							~pendDt = nil;
						}, {
							~pendDt = d;
							~nextGrid = ~lastFiredGrid + ~dt + (0.25 * e.clip(-0.1 * ~dt, 0.1 * ~dt));
						});
					}, {
						~pendDt = nil;
						~dt = (~dt + (0.2 * (d - ~dt))).clip(0.03, 2);
						~nextGrid = ~lastFiredGrid + ~dt + (0.5 * e);
					});
				}, {
					~dt = d.clip(0.03, 2);
					~fire.(t + ~lout);
					~nextGrid = t + ~dt;
				}) });
			});
			if(~scpLog == true, { ("SCPLOG pulse " ++ t.round(0.0001)).postln });
			~lastPulse = t;
		};
		~runner = Routine({
			loop {
				var now = SystemClock.seconds;
				if(~ext and: { ~lastPulse.notNil } and: { (now - ~lastPulse) > max(2, 4 * ~dt) }, { ~ext = false });
				if(~ext.not, { ~dt = ~internalDt.() });
				if(now >= (~nextGrid - ~lout - ~ahead), {
					~fire.(~nextGrid);
					~nextGrid = ~nextGrid + ~dt;
				});
				0.003.wait;
			}
		}).play(SystemClock);

		// files: the next one from records/; its first 4 bars at the current tempo at most
		~fileIdx = -1;
		~loadNext = {
			var path, sf, nf, ch, bars, barS;
			if(~files.size > 0, {
				~fileIdx = (~fileIdx + 1) % ~files.size;
				path = ~files[~fileIdx];
				sf = SoundFile.openRead(path);
				if(sf.notNil, {
					barS = ~dt * 16;
					bars = (sf.duration / barS).round.clip(1, 4).asInteger;
					nf = (bars * barS * sf.sampleRate).min(sf.numFrames).min(~neb.maxSeconds * sf.sampleRate).asInteger;
					ch = if(sf.numChannels == 1, { [0, 0] }, { [0, 1] });
					sf.close;
					Buffer.readChannel(s, path, 0, nf, ch, action: { |nb|
						var old = ~fileBuf;
						~fileBuf = nb;
						~loop = (buf: nb, frames: nf, sr: nb.sampleRate, bars: bars);
						("sc_cmdloop file " ++ (~fileIdx + 1) ++ " " ++ path.basename ++ " (" ++ bars ++ " bar"
							++ (if(bars > 1, "s", "")) ++ ")").postln;
						if(old.notNil, { SystemClock.sched(2, { old.free; nil }) });
					});
				});
			}, { "sc_cmdloop no files in records/ (firmware uf2_12)".postln });
		};
		OSCdef(\cl_rec, { |msg|
			var n = msg[3].asInteger, g = ~grabbing;
			~grabbing = nil;
			~recSynth = nil;
			if(g.notNil and: { n > (0.1 * s.sampleRate) }, {
				~loop = (buf: g[\buf], frames: n, sr: s.sampleRate, bars: g[\bars]);
				~lastGrab = ~loop;
				~grabNext = 1 - ~grabNext;
				("sc_cmdloop grabbed (" ++ g[\bars] ++ " bar" ++ (if(g[\bars] > 1, "s", "")) ++ ", "
					++ (n / s.sampleRate).round(0.01) ++ " s)").postln;
			});
		}, '/cl_rec');

		[\pitch, \speed, \start, \size, \density, \overlap, \window, \freeze, \source, \start_alt, \size_alt,
			\density_alt, \overlap_alt, \blend_alt].do { |n|
			OSCdef(("neb_" ++ n).asSymbol, { |msg| ~ctl[n] = msg[1] }, ("/neb/" ++ n).asSymbol, recvPort: 3000);
		};
		~neb.controls.do { |n|
			OSCdef(("neb_" ++ n).asSymbol, { |msg| ~ctl[n] = msg[1]; ~nebSynth.set(n, msg[1]) },
				("/neb/" ++ n).asSymbol, recvPort: 3000);
		};
		~lastRec = nil;
		OSCdef(\neb_record, { |msg|
			var v = msg[1] > 0.5;
			if(~lastRec.notNil and: { v != ~lastRec } and: { ~settled.() } and: { ~grabbing.isNil }, {
				~grabPending = true;
				"sc_cmdloop grab at the next bar".postln;
			});
			~lastRec = v;
		}, '/neb/record', recvPort: 3000);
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
						if(~lastGrab.notNil, { ~loop = ~lastGrab; "sc_cmdloop back to the last grab".postln },
							{ "sc_cmdloop no grab yet".postln });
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
		~lastReset = 0;
		OSCdef(\neb_reset, { |msg|
			if(msg[1] > 0.5 and: { ~lastReset < 0.5 }, { ~onPulse.() });
			~lastReset = msg[1];
		}, '/neb/reset', recvPort: 3000);
		~loadNext.();
		"18_sc_cmdloop running".postln;
	});
});
