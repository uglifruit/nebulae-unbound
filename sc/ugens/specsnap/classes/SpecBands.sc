// SpecBands: "Spectral Clouds+" (05_spectral) as a compiled UGen (sc/ugens/specsnap, docs/SC_SPECTRAL.md).
//   SpecBands.ar(inL, inR, density, size, window, overlap, start, speed, semis, freeze, seal, gather, capture,
//                reroll, spread, decay, flat, seed) -> [left, right]  (wet only, SpecBands.latency = 2560 samples late)
// Knob values 0..1 as the panel sends them (the curves are inside): density = probability, size = bands 4..128,
// window = smoothing, overlap = texture, start = re-roll rate (CCW = Reset only), speed = drift (0.5 = still).
// semis: spectral pitch in semitones (|semis| < 0.05 = off). freeze / seal / gather: 0 or 1. capture and reroll:
// triggers (a rise above 0; use t_ controls). spread (alt Start) 0..1, decay (alt Size) 0..1 = -60 dB in 1..60 s.
// flat 1 = every band open (an exact passthrough, for tests). seed: the random generators' seed (fixed at start).
SpecBands : MultiOutUGen {
	*ar { |inL, inR, density = 0.5, size = 0.5, window = 0.5, overlap = 0, start = 0, speed = 0.5, semis = 0,
		freeze = 0, seal = 0, gather = 0, capture = 0, reroll = 0, spread = 0, decay = 0.5, flat = 0, seed = 1|
		^this.multiNew('audio', inL, inR, density, size, window, overlap, start, speed, semis, freeze, seal, gather,
			capture, reroll, spread, decay, flat, seed)
	}
	*latency { ^2560 }     // n + hop: each frame is computed over the next hop, so no block carries a whole frame
	init { |... theInputs|
		inputs = theInputs;
		^this.initOutputs(2, rate)
	}
	checkInputs {
		if(inputs[0].rate != 'audio' or: { inputs[1].rate != 'audio' }, {
			^"SpecBands: inL and inR must be audio rate (use DC.ar(0) for silence)"
		});
		^this.checkValidInputs
	}
}
