// Billow: an envelope-driven reverb, an 8-line feedback delay network (sc/ugens/specsnap, docs/BILLOW.md).
//   Billow.ar(inL, inR, space, knobs, amounts, rise, fall, threshold, mode, swell, burst, clear, freeze, reverse)
//     -> 3 channels: [left, right, the envelope 0..1]
// space: 0 Cavern, 1 Mist, 2 Chamber, 3 Labyrinth, 4 Erosion, 5 Collapse. knobs: 6 values 0..1 [start (pre-delay
// 0..1 s, curved), size, density, overlap (decay 0.2..60 s), blend (dry / wet), window (damping)]. amounts: the
// envelope's amount for each, -1..1. rise / fall: seconds. threshold: 0..1 (-54 .. -6 dB). mode: 0 input follower,
// 1 wet follower, 2 triggered, 3 cycling. swell / burst / clear: counters (each change = one event). freeze,
// reverse (the pre-delay): 0 / 1.
Billow : MultiOutUGen {
	*ar { |inL, inR, space = 0, knobs, amounts, rise = 0.05, fall = 1, threshold = 0, mode = 0, swell = 0, burst = 0,
		clear = 0, freeze = 0, reverse = 0|
		var k = ((knobs ? []).asArray ++ [0, 0.5, 0.5, 0.4, 0.5, 0.3]).keep(6);
		var a = ((amounts ? []).asArray ++ (0 ! 6)).keep(6);
		inL = inL ? 0;
		inR = inR ? inL;
		if(inL.rate != 'audio', { inL = K2A.ar(inL) });
		if(inR.rate != 'audio', { inR = K2A.ar(inR) });
		^this.multiNewList(['audio', inL, inR, space] ++ k ++ a ++ [rise, fall, threshold, mode, swell, burst, clear,
			freeze, reverse])
	}
	init { |... theInputs|
		inputs = theInputs;
		^this.initOutputs(3, rate)
	}
}
