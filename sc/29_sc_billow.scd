// nebconfigbegin
// start_alt,0.5
// size_alt,0.5
// density_alt,0.5
// overlap_alt,0.5
// window_alt,0.5
// blend_alt,0.5
// nebconfigend
/*
29_sc_billow: Billow, a reverb whose space swells with what you play. An envelope (the input's level, the reverb's
own level, a triggered or a cycling rise/fall) moves six parameters by amounts you set on the alt layer, so a loud
hit can grow the room, darken the tail, push it wet or shorten it. Six spaces, freeze, reverse pre-delay, bursts of
noise into the tank. After the owner's brief (2026-12-30, inspired by the idea of an envelope-driven reverb; an
original instrument with six original spaces); three walk-through rounds, all recommended (docs/BILLOW.md). MIT.
Needs the Billow UGen (sc_runtime.tgz from 2026-12-30 with Billow.so); without it the patch passes the input through,
beeps softly every 2 s and logs why. Firmware uf2_16 or later (Reset held = clear; resetgate).

  Speed (encoder) swell rise 2 ms .. 10 s (the click toggles 49 ms / 0.41 s)
  Pitch (encoder) swell fall 10 ms .. 30 s (click = 1.2 s; the Pitch jack moves it)
  Start           pre-delay 0 .. 1 s (curved: 0.25 s at noon)
  Size            room size (the lines glide: a change bends the tail a little, never clicks)
  Density         diffusion (low = separate echoes, high = a smooth wash)
  Overlap         decay 0.2 .. 60 s (Collapse: past 0.9 it sustains itself)
  Blend           dry / wet
  Window          damping: bright .. dark
  Record          reverse pre-delay (lit = on): windows of the pre-delay's length played backwards
  File            tap = the next space: Cavern, Mist, Chamber, Labyrinth, Erosion, Collapse
                  hold 1 s = the next envelope mode: Input, Wet, Triggered, Cycling
  Source          tap (or a gate into its jack) = a swell (in every mode); hold = the alt layer, as always
  Reset           press (or a trigger into its jack) = a burst of noise into the tank; held 1 s = clear the tank
  Freeze          lit = the tank holds forever, the input stays out, the envelope still moves the space
  alt (hold Source; noon = no modulation; each acts once its knob moves): Start / Size / Density / Overlap / Blend /
    Window = how far the envelope moves that knob's value, either way; Pitch = the swell threshold (-54 .. -6 dB);
    alt Speed = the module's input gain, untouched

The envelope modes: Input = follows the input's level above the threshold (rise and fall set how fast); Wet = the
same on the reverb's own output (it can steady itself or run away: the tank is bounded); Triggered = a rise/fall
each time the input crosses the threshold or Source fires; Cycling = rise, fall, again (Source restarts it).

How it is built: one synth (bl_core) holds the Billow UGen (sc/ugens/specsnap: an 8-line feedback delay network with
the envelope inside). OSC /neb/<name> (port 3000) goes to ~blHandle (the control state), ~blCommit turns the state
into synth settings sent through ~blSend, so tools/sc_billow_tests.py renders exactly what the module plays. With
~nrtTest set only the functions and the SynthDef are defined.
*/

// ---- curves --------------------------------------------------------------------------------------------------------
~blRise = { |v| 0.002 * (5000 ** v.clip(0, 1)) };            // 2 ms .. 10 s
~blFall = { |v| 0.01 * (3000 ** v.clip(0, 1)) };             // 10 ms .. 30 s
// an alt knob -> the envelope's amount: noon = 0 (a dead zone of +-0.04), the ends = +-1
~blAmt = { |v| var d = v.clip(0, 1) - 0.5; if(d.abs < 0.04, 0, { d.sign * ((d.abs - 0.04) / 0.46).clip(0, 1) }) };
~blSpaces = ["Cavern", "Mist", "Chamber", "Labyrinth", "Erosion", "Collapse"];
~blModes = ["Input", "Wet", "Triggered", "Cycling"];
~blKnobs = [\start, \size, \density, \overlap, \blend, \window];
~blAltKeys = [\start_alt, \size_alt, \density_alt, \overlap_alt, \blend_alt, \window_alt, \pitch_alt];
~blAltDefaults = (start_alt: 0.5, size_alt: 0.5, density_alt: 0.5, overlap_alt: 0.5, blend_alt: 0.5, window_alt: 0.5,
	pitch_alt: 0);
~blHoldFile = 1.0;      // s: File held this long = the next envelope mode
~blHoldReset = 1.0;     // s: Reset held this long = clear

~blReset = { |now = 0|
	~blState = (speed: 0.375, pitch: 0.6, start: 0.1, size: 0.5, density: 0.6, overlap: 0.5, blend: 0.4, window: 0.4,
		space: 0, mode: 0, rev: 0, frz: 0, srcLatch: nil, lastSrcGate: 0, lastSwellT: -100, swells: 0,
		lastReset: 0, resetDown: nil, cleared: false, bursts: 0, clears: 0,
		fileState: 0, filePress: nil, fileHeld: false, loaded: now);
	~blAltDefaults.keysValuesDo { |k, v| ~blState[k] = v };
	~blPicks = ();
};
~blReset.value;

// pickup (as 26_sc_interferometer): an alt value does nothing until its knob moves 0.02 from where its stream
// started; 150 ms quiet = a new stream (Source let go); a jump over 0.2 in a stream (the alt reset) = the default
~blPick = { |name, v, now|
	var p = ~blPicks[name], reset = false;
	if(p.notNil and: { now - p[\t] <= 0.15 } and: { (v - p[\last]).abs > 0.2 }, { reset = true });
	if(p.isNil or: { now - p[\t] > 0.15 } or: { reset }, { p = (base: v, live: false) });
	p[\t] = now;
	p[\last] = v;
	if(p[\live].not and: { (v - p[\base]).abs > 0.02 }, { p[\live] = true });
	~blPicks[name] = p;
	if(reset, { \reset }, { p[\live] })
};

// a swell: the Source latch flipping (a tap, or its jack) or a Source gate's rising edge; the two from one gate
// arrive together, so a second within 50 ms is the same swell
~blSwell = { |now|
	var st = ~blState;
	if(now - st[\lastSwellT] > 0.05, { st[\swells] = st[\swells] + 1 });
	st[\lastSwellT] = now;
};

// the time passing (File and Reset holds): called with every message and every commit
~blTick = { |now|
	var st = ~blState;
	if(st[\fileState] == 1 and: { st[\filePress].notNil } and: { st[\fileHeld].not } and: { now - st[\filePress] >= ~blHoldFile }, {
		st[\fileHeld] = true;
		st[\mode] = (st[\mode] + 1) % ~blModes.size });
	if(st[\resetDown].notNil and: { st[\cleared].not } and: { now - st[\resetDown] >= ~blHoldReset }, {
		st[\cleared] = true;
		st[\clears] = st[\clears] + 1 });
};

// one control value in: the state changes (the synth follows at the next ~blCommit)
~blHandle = { |name, v, now|
	var st = ~blState, primed = (now - st[\loaded]) > 1.0;
	~blTick.(now);
	switch(name,
		\speed, { st[\speed] = v },
		\pitch, { st[\pitch] = v },
		\start, { st[\start] = v },
		\size, { st[\size] = v },
		\density, { st[\density] = v },
		\overlap, { st[\overlap] = v },
		\blend, { st[\blend] = v },
		\window, { st[\window] = v },
		// Record's and Freeze's latches are the states themselves (their lights show them)
		\record, { st[\rev] = if(v > 0.5, 1, 0) },
		\freeze, { st[\frz] = if(v > 0.5, 1, 0) },
		\source, { var b = if(v > 0.5, 1, 0);
			if(st[\srcLatch].notNil and: { b != st[\srcLatch] } and: { primed }, { ~blSwell.(now) });
			st[\srcLatch] = b },
		\sourcegate, { if(v > 0.5 and: { st[\lastSrcGate] <= 0.5 } and: { primed }, { ~blSwell.(now) });
			st[\lastSrcGate] = v },
		// Reset: a burst per rising edge (the 10 ms pulse); resetgate (uf2_16) = the button or jack held
		\reset, { if(v > 0.5 and: { st[\lastReset] <= 0.5 } and: { primed }, { st[\bursts] = st[\bursts] + 1 });
			st[\lastReset] = v },
		\resetgate, {
			if(v > 0.5, { if(st[\resetDown].isNil and: { primed }, { st[\resetDown] = now; st[\cleared] = false }) },
				{ st[\resetDown] = nil });
			~blTick.(now) },
		// File: a tap (let go within a second) = the next space; held a second = the next envelope mode
		\filestate, { var b = if(v > 0.5, 1, 0);
			if(primed, {
				if(b == 1 and: { st[\fileState] == 0 }, { st[\filePress] = now; st[\fileHeld] = false });
				if(b == 0 and: { st[\fileState] == 1 } and: { st[\filePress].notNil }, {
					if(st[\fileHeld].not, { st[\space] = (st[\space] + 1) % ~blSpaces.size });
					st[\filePress] = nil });
			});
			st[\fileState] = b;
			~blTick.(now) },
		{
			if(~blAltDefaults[name].notNil, { var pk = ~blPick.(name, v, now);
				if(pk == \reset, { st[name] = ~blAltDefaults[name] }, { if(pk == true, { st[name] = v }) });
			});
		}
	);
	nil
};

// the state -> the synth's settings
~blPlan = { |now|
	var st = ~blState;
	(space: st[\space], knobs: ~blKnobs.collect { |k| st[k].clip(0, 1) },
		amts: ~blKnobs.collect { |k| ~blAmt.(st[(k ++ "_alt").asSymbol]) },
		rise: ~blRise.(st[\speed]), fall: ~blFall.(st[\pitch]), thr: st[\pitch_alt].clip(0, 1), mode: st[\mode],
		swell: st[\swells], burst: st[\bursts], clear: st[\clears], frz: st[\frz], rev: st[\rev])
};

// ---- the SynthDef --------------------------------------------------------------------------------------------------
// (the class through a symbol: a missing class named in the code would stop the whole file compiling)
~blCls = \Billow.asClass;
~blDefs = {
	[
		SynthDef(\bl_core, { |out = 0|
			var in = SoundIn.ar([0, 1]), o, cl, dd, e = DC.ar(0), pr = \probe.kr(0);
			if(~blCls.notNil, {
				var v = ~blCls.ar(in[0], in[1], \space.kr(0), Lag.kr(\knobs.kr([0.1, 0.5, 0.6, 0.5, 0.4, 0.4]), 0.03),
					Lag.kr(\amts.kr(0 ! 6), 0.03), \rise.kr(0.05), \fall.kr(1.2), \thr.kr(0), \mode.kr(0),
					\swell.kr(0), \burst.kr(0), \clear.kr(0), \frz.kr(0), \rev.kr(0));
				o = [v[0], v[1]];
				e = v[2];
			}, {
				// no Billow UGen in this runtime: the input through, a soft beep every 2 s (the log says why)
				o = in + (SinOsc.ar(880) * EnvGen.kr(Env.perc(0.005, 0.15), Impulse.kr(0.5)) * 0.05);
			});
			// out: a safety soft clip above 0.9 (the dry passes untouched below it)
			cl = o.clip(-0.9, 0.9);
			dd = o - cl;
			o = cl + (dd * 0.1 / (0.1 + dd.abs));
			// (probe: a test hook, the envelope on the right instead of the sound)
			Out.ar(out, [o[0], Select.ar(pr, [o[1], e])]);
		})
	]
};

// ---- the plan -> messages (~blSend: the server live, a score in the tests) ----------------------------------------
~blSent = ();
~blCtx = (core: 1000);
~blLog = { |text| if(~blQuiet != true, { ("sc_billow " ++ text).postln }) };
~blSetC = { |k, v| if(~blSent[k] != v, { ~blSent[k] = v; ~blSend.([\n_set, ~blCtx[\core], k, v]) }) };
~blSetN = { |k, arr| var r = arr.collect { |v| v.asFloat }; if(~blSent[k] != r, { ~blSent[k] = r; ~blSend.([\n_setn, ~blCtx[\core], k, r.size] ++ r) }) };
~blLast = ();
~blCommit = { |now|
	var st = ~blState, pl;
	~blTick.(now);
	pl = ~blPlan.(now);
	[\space, \mode, \swell, \burst, \clear, \frz, \rev].do { |k| ~blSetC.(k, pl[k]) };
	[\rise, \fall, \thr].do { |k| ~blSetC.(k, pl[k].round(0.0001)) };
	~blSetN.(\knobs, pl[\knobs].collect { |x| x.round(0.0001) });
	~blSetN.(\amts, pl[\amts].collect { |x| x.round(0.0001) });
	// the log (zz_sc_log): every change a player would want to know about
	[[\space, { "space " ++ (st[\space] + 1) ++ " " ++ ~blSpaces[st[\space]] }],
		[\mode, { "envelope " ++ ~blModes[st[\mode]] }],
		[\rev, { "reverse pre-delay " ++ ["off", "on"][st[\rev]] }],
		[\frz, { "freeze " ++ ["off", "on"][st[\frz]] }],
		[\clears, { if(st[\clears] > 0, { "clear" }, nil) }]
	].do { |x|
		var v = st[x[0]];
		if(~blLast[x[0]] != v, { var t = x[1].value; ~blLast[x[0]] = v; if(t.notNil, { ~blLog.(t) }) });
	};
};

// the start (ids from ~blCtx; the live start and the tests share it)
~blStart = {
	~blSent = ();
	~blLast = ();
	~blSend.([\s_new, \bl_core, ~blCtx[\core], 0, 1]);
};

if(~nrtTest.isNil, {
	s.waitForBoot({
		var names = [\start, \size, \density, \overlap, \window, \blend, \speed, \pitch, \record, \filestate, \source,
			\sourcegate, \freeze, \reset, \resetgate] ++ ~blAltKeys;
		var pending = false;
		~blDefs.value.do(_.add);
		s.sync;
		~blCtx = (core: s.nextNodeID);
		~blSend = { |msg| s.sendMsg(*msg) };
		~blReset.(Main.elapsedTime);
		~blStart.value;
		s.sync;
		if(~blCls.isNil, { ~blLog.("no Billow UGen: copy the sc_runtime.tgz from 2026-12-30 (with Billow) to the stick") });
		// every message changes the state; the synth follows once the pass's bundle is in (1 ms), and 50 times a
		// second anyway (the File and Reset holds)
		names.do { |name|
			OSCdef(("bl_" ++ name).asSymbol, { |msg|
				~blHandle.(name, msg[1], Main.elapsedTime);
				if(pending.not, { pending = true;
					SystemClock.sched(0.001, { pending = false; ~blCommit.(Main.elapsedTime); nil }) });
			}, ("/neb/" ++ name).asSymbol, recvPort: 3000);
		};
		SystemClock.sched(0.02, { ~blCommit.(Main.elapsedTime); 0.02 });
		// the CPU in the log (zz_sc_log): after 20 s, then whenever it passes 70 % (at most once every 10 s)
		SystemClock.sched(20, { var lastHigh = ~blCpuLogged ? -100;
			if(~blCpuFirst != true or: { s.peakCPU > 70 and: { Main.elapsedTime - lastHigh > 10 } }, {
				~blCpuFirst = true;
				~blCpuLogged = Main.elapsedTime;
				("sc_billow cpu " ++ s.avgCPU.round(0.1) ++ " % (peak " ++ s.peakCPU.round(0.1) ++ "), space "
					++ ~blSpaces[~blState[\space]]).postln });
			1 });
		"29_sc_billow running".postln;
	});
});
