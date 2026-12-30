// Rosin: a bowed modal body with real stick-slip friction (sc/ugens/specsnap, sc/27_sc_friction.scd,
// docs/FRICTION.md).
//   Rosin.ar(ext, coup, vb, fn, mus, mud, v0, rough, roughHz, cSlack, cFreq, cDamp, numModes,
//            freqs, sigmas, phis, outs, cns) -> 3 channels: [even modes, odd modes, slip share]
// ext: a strike / the input (audio), through phi; coup: the other body (audio), through cn. Both move a mode's
// velocity by their height x the weight, as a Ringz rings at an impulse's height.
// vb: bow speed; fn: bow pressure in velocity units (it holds the bow point against a slip of mus x fn); 0 = off.
// mus / mud / v0: static and dynamic friction, and the slip speed between them. rough / roughHz: the pressure's
// grain. cSlack / cFreq / cDamp: a compliant contact (0 = rigid): how far it winds before slipping, its ring.
// freqs (Hz), sigmas (1/s: 6.9078 / T60), phis (bow weight), outs (radiation), cns (coupling weight): 16 each.
Rosin : MultiOutUGen {
	*ar { |ext, coup, vb = 0, fn = 0, mus = 0.8, mud = 0.3, v0 = 0.02, rough = 0, roughHz = 2000, cSlack = 0,
		cFreq = 40, cDamp = 0.05, numModes = 16, freqs, sigmas, phis, outs, cns|
		var arr = { |a, def| var x = (a ? def).asArray; (x ++ (def ! 16)).keep(16) };
		if(ext.rate != 'audio', { ext = K2A.ar(ext) });
		if(coup.rate != 'audio', { coup = K2A.ar(coup) });
		^this.multiNewList(['audio', ext, coup, vb, fn, mus, mud, v0, rough, roughHz, cSlack, cFreq, cDamp, numModes]
			++ arr.(freqs, 440) ++ arr.(sigmas, 1) ++ arr.(phis, 0) ++ arr.(outs, 0) ++ arr.(cns, 0))
	}
	init { |... theInputs|
		inputs = theInputs;
		^this.initOutputs(3, rate)
	}
}
