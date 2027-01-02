// nebconfigbegin
// size_alt,0.5
// density_alt,0.3
// overlap_alt,0.5
// window_alt,0.5
// nebconfigend
/*
20_sc_spectral: Spectral Clouds+ in SuperCollider. The same instrument as the Pd 05_spectral (same panel, same
sound), on our own compiled SpecBands UGen: the Pd patch ran its whole spectral engine in one burst every 10.7 ms
and clicked on the module (docs/SC_SPECTRAL.md). Needs the sc_runtime.tgz that carries SpecBands.

  Density     probability: how many bands are open
  Size        bands: 4 .. 128 (log-spaced)
  Window      smoothing: CCW = snap, then 50 ms .. 3 s morphs
  Overlap     texture: phase scramble, smears into a wash
  Start       re-roll rate: CCW = only on Reset, then every ~3 s .. every frame
  Speed       drift: the band pattern rises (right) / falls (left), centre = still
  Pitch       spectral pitch, 1V/oct (click = original pitch)
  Blend       dry / wet (the dry is delayed to match)
  Reset       re-roll every band gain now (clock it for rhythmic patterns)
  Freeze      freeze the spectrum
  Source      sealed: a frozen sound keeps its own phases
  Record      gather: keep the loudest of what is held and what comes in, decaying slowly
  File        re-capture: the current input becomes the held spectrum, without unfreezing
  alt layer   Start = stereo spread, Size = gather decay, Window = tape time, Overlap = tape feedback,
              Density = tape wow, Blend = tape mix (each only once it moves)

How it is built: OSC /neb/<name> (port 3000) goes to ~specHandle, a function of the control state that returns the
synth settings to change; with ~nrtTest set, only the functions and the SynthDef are defined
(tools/sc_spectral_tests.py).
*/
~specCls = \SpecBands.asClass;
~specAltDefaults = (start_alt: 0, size_alt: 0.5, window_alt: 0.5, overlap_alt: 0.5, density_alt: 0.3, blend_alt: 0);
// alt knob -> synth setting (05_spectral's curves)
~specAltMap = (
	start_alt: [\spread, { |v| v.clip(0, 1) }],
	size_alt: [\decay, { |v| v.clip(0, 1) }],
	window_alt: [\ttime, { |v| 25 * (80 ** v.clip(0, 1)) }],          // tape time, ms
	overlap_alt: [\fb, { |v| 0.85 * v.clip(0, 1) }],                   // tape feedback
	density_alt: [\wow, { |v| v.clip(0, 1) * 10 / 3 }],                // tape wow depth, ms
	blend_alt: [\tmix, { |v| v.clip(0, 1) }]                           // tape mix
);
~specSemisOf = { |pitch| pitch * 60 - 36 };                        // click (0.6) = 0; the engine has the dead zone

~specReset = { |now = 0|
	~specState = (density: 0.5, size: 0.5, window: 0.5, overlap: 0, start: 0, speed: 0.5, semis: 0, blend: 1,
		freeze: 0, seal: 0, gather: 0, loaded: now, lastReset: 0, lastFile: 0);
	~specAltMap.keysValuesDo { |k, m| ~specState[m[0]] = m[1].(~specAltDefaults[k]) };
	~specPicks = ();
};
~specReset.value;

// pickup (as 05_spectral's): an alt value does nothing until the knob moves 0.02 from where its stream started.
// Alt values stream only while Source is held; a new stream (150 ms quiet) or a jump over 0.2 (the alt-layer reset
// click) starts over.
~specPick = { |name, v, now|
	var p = ~specPicks[name];
	if(p.isNil or: { now - p[\t] > 0.15 } or: { (v - p[\last]).abs > 0.2 }, { p = (base: v, live: false) });
	p[\t] = now;
	p[\last] = v;
	if(p[\live].not and: { (v - p[\base]).abs > 0.02 }, { p[\live] = true });
	~specPicks[name] = p;
	p[\live]
};

~specKeys = [\density, \size, \window, \overlap, \start, \speed, \semis, \blend, \freeze, \seal, \gather,
	\spread, \decay, \ttime, \fb, \wow, \tmix];
~specArgs = { ~specKeys.collect { |k| [k, ~specState[k]] }.flatten };

// one control value in; returns the synth settings that change, at time `now` (\t_reroll / \t_capture = triggers)
~specHandle = { |name, v, now|
	var st = ~specState, before = ~specArgs.value, after, out = [], primed = (now - st[\loaded]) > 1.0;
	switch(name,
		\density, { st[\density] = v },
		\size, { st[\size] = v },
		\window, { st[\window] = v },
		\overlap, { st[\overlap] = v },
		\start, { st[\start] = v },
		\speed, { st[\speed] = v },
		\pitch, { st[\semis] = ~specSemisOf.(v) },
		\blend, { st[\blend] = v.clip(0, 1) },
		\freeze, { st[\freeze] = if(v > 0.5, 1, 0) },
		\source, { st[\seal] = if(v > 0.5, 1, 0) },
		\record, { st[\gather] = if(v > 0.5, 1, 0) },
		// buttons: a rising edge, ignored for 1 s after load (stored states arrive straight away)
		\reset, { if(v > 0.5 and: { st[\lastReset] <= 0.5 } and: { primed }, { out = out ++ [\t_reroll, 1] });
			st[\lastReset] = v },
		\filestate, { if(v > 0.5 and: { st[\lastFile] <= 0.5 } and: { primed }, { out = out ++ [\t_capture, 1] });
			st[\lastFile] = v },
		{
			var m = ~specAltMap[name];
			if(m.notNil and: { ~specPick.(name, v, now) }, { st[m[0]] = m[1].(v) });
		}
	);
	after = ~specArgs.value;
	after.pairsDo { |k, val, i| if(val != before[i + 1], { out = out ++ [k, val] }) };
	out
};

~specDef = {
	SynthDef(\spectral, { |density = 0.5, size = 0.5, window = 0.5, overlap = 0, start = 0, speed = 0.5, semis = 0,
		blend = 1, freeze = 0, seal = 0, gather = 0, t_reroll = 0, t_capture = 0, spread = 0, decay = 0.5,
		ttime = 223.6, fb = 0.425, wow = 1, tmix = 0, flat = 0, seed = 1|
		var in = SoundIn.ar([0, 1]);
		var wet = ~specCls.ar(in[0], in[1], density, size, window, overlap, start, speed, semis, freeze, seal,
			gather, t_capture, t_reroll, spread, decay, flat, seed);
		var lat = ~specCls.latency / SampleRate.ir;
		var dry = DelayN.ar(in, 0.1, lat);
		// tape (05_spectral's tape.h): wow from two LFOs per side, damping + DC block + soft saturation in the loop
		var tt = ttime.lag(0.25) / 1000, fbIn = LocalIn.ar(2), echo, loop, sat, mix, out;
		var wows = [SinOsc.ar(0.31) + (0.5 * SinOsc.ar(0.87)), SinOsc.ar(0.29) + (0.5 * SinOsc.ar(0.93))] * wow / 1000;
		echo = DelayC.ar(wet + fbIn, 2.1, (tt + wows).clip(0.001, 2.1));
		loop = LeakDC.ar(OnePole.ar(echo, 1 - (2pi * 3000 / SampleRate.ir)), 1 - (2pi * 30 / SampleRate.ir));
		loop = (loop * 0.6667).clip(-1, 1);
		sat = (1.5 * loop) - (0.5 * loop.cubed);
		LocalOut.ar(sat * fb.lag(0.05));
		wet = wet + (echo * tmix.lag(0.02));
		mix = blend.lag(0.02);
		out = (wet * mix) + (dry * (1 - mix));
		// soft clip: linear to 0.7, then towards 1 without ever pinning
		out = out.clip(-0.7, 0.7) + ((out - out.clip(-0.7, 0.7)) * 0.3 / (0.3 + (out - out.clip(-0.7, 0.7)).abs));
		Out.ar(0, out);
	})
};

~specSynth = nil;
~specApply = { |changes| if(changes.notEmpty and: { ~specSynth.notNil }, { ~specSynth.set(*changes) }) };

if(~nrtTest.isNil, {
	s.waitForBoot({
		if(~specCls.isNil, {
			"SPECTRAL SpecBands class MISSING: put the sc_runtime.tgz that carries it on the stick".postln;
			{ Out.ar(0, SoundIn.ar([0, 1])) }.play;
			Routine({ loop { { Out.ar(0, (SinOsc.ar(110) * EnvGen.kr(Env.perc(0.005, 0.5), doneAction: 2) * 0.2) ! 2) }.play;
				2.wait } }).play;
		}, {
			~specDef.value.add;
			s.sync;
			~specReset.(Main.elapsedTime);
			~specSynth = Synth(\spectral, ~specArgs.value ++ [\seed, 1 + 1000000.rand]);
			[\density, \size, \window, \overlap, \start, \speed, \pitch, \blend, \freeze, \source, \record, \reset,
				\filestate, \start_alt, \size_alt, \window_alt, \overlap_alt, \density_alt, \blend_alt].do { |name|
				OSCdef(("spec_" ++ name).asSymbol, { |msg|
					~specApply.(~specHandle.(name, msg[1], Main.elapsedTime))
				}, ("/neb/" ++ name).asSymbol, recvPort: 3000);
			};
			"20_sc_spectral running".postln;
		});
	});
});
