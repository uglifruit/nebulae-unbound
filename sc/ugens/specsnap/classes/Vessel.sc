// Vessel: two air chambers feeding reeds, pipes and whistles through valves (sc/ugens/specsnap, docs/VESSEL.md).
//   Vessel.ar(pumpA, pumpB, ventA, ventB, connect, leak, volA, volB, relief, tension, air, in, voices)
//     -> 9 channels: [voice 0 .. 4, machine A, machine B, pressure A, pressure B]
// pump: air in (pressure x volume per second); vent / connect: 0..1; leak: 1/s; vol: the chambers' volumes
// (small = quick and jumpy); relief: the safety valves' set pressure (0 = none); tension: the voices' thresholds
// x this; air: breath noise 0..1; in: the audio input (rings the open reed, flue and whistle). voices: 5 x [freq, open (0..1), chamber (0 / 1), type (0 reed, 1 flue,
// 2 free reed, 3 whistle, 4 squealer)]. Pressure is normalised: a reed shuts near 1-2, voices speak from ~0.3.
Vessel : MultiOutUGen {
	*ar { |pumpA = 0, pumpB = 0, ventA = 0, ventB = 0, connect = 0, leak = 0.02, volA = 1, volB = 1, relief = 2,
		tension = 1, air = 0.3, in, voices|
		var vs = (voices ? []).collect { |v| (v.asArray ++ [220, 0, 0, 0]).keep(4) };
		vs = (vs ++ ([220, 0, 0, 0] ! 5)).keep(5);
		in = in ? 0;
		if(in.rate != 'audio', { in = K2A.ar(in) });
		^this.multiNewList(['audio', pumpA, pumpB, ventA, ventB, connect, leak, volA, volB, relief, tension, air, in]
			++ vs.flatten)
	}
	init { |... theInputs|
		inputs = theInputs;
		^this.initOutputs(9, rate)
	}
}
