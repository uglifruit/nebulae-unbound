// Hindsight: a 30-minute tape that always records, with a playhead that travels into the past
// (sc/ugens/specsnap, sc/23_sc_hindsight.scd, docs/HINDSIGHT.md).
//   Hindsight.ar(firstBuf, numBufs, inL, inR, start, range, jog, rate, pause, protect, mark, reset, save,
//                loopFrac, seam, ghosts, spacing, age) -> 13 channels:
//     [pastL, pastR, ghostL, ghostR, delay, flags, saveSerial, saveStartHi, saveStartLo, saveLenHi, saveLenLo,
//      filled, length]
// The tape = numBufs consecutive stereo buffers of one power-of-two frame count (Buffer.allocConsecutive).
// start: Start knob 0..1 (curved inside: range x (e^(a k) - 1) / (e^a - 1), a = ln 1050); range: seconds at
// fully clockwise; jog: cumulative seconds (+ = towards now); rate: tape speed; pause / protect: 0 or 1; mark /
// reset / save: triggers (t_ controls); loopFrac: the loop's fraction; seam, spacing: seconds; ghosts, age: 0..1.
// Outputs 4..12 hold one value a block: delay = seconds behind now (0 = live), flags = 1 live, 2 looping,
// 4 in marked, 8 protected, 16 paused; the save span in ring frames, each number as hi * 65536 + lo (exact in
// float); filled and length in seconds.
Hindsight : MultiOutUGen {
	*ar { |firstBuf, numBufs, inL, inR, start = 0, range = 1800, jog = 0, rate = 1, pause = 0, protect = 0, mark = 0,
		reset = 0, save = 0, loopFrac = 1, seam = 0.02, ghosts = 0, spacing = 1, age = 0|
		^this.multiNew('audio', firstBuf, numBufs, inL, inR, start, range, jog, rate, pause, protect, mark, reset,
			save, loopFrac, seam, ghosts, spacing, age)
	}
	init { |... theInputs|
		inputs = theInputs;
		^this.initOutputs(13, rate)
	}
	checkInputs {
		if(inputs[2].rate != 'audio' or: { inputs[3].rate != 'audio' }, {
			^"Hindsight: inL and inR must be audio rate (use DC.ar(0) for silence)"
		});
		^this.checkValidInputs
	}
}
