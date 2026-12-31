# Billow (sc/29_sc_billow.scd): design

An envelope-driven reverb for the SuperCollider bank, on our own Billow UGen (`sc/ugens/specsnap/src/core/billow.*`).
Owner-facing guide: `docs/manual/19t_sc_billow.md`; start card: `docs/manual/start/sc_billow.md`; tests:
`tools/sc_billow_tests.py` (patch) and `tests/test_billow.cpp` (engine, run by `tools/specsnap_build.sh`).

## Origin (2026-12-30)
The owner's brief: an instrument "based on" an envelope-driven Eurorack reverb, where the interesting part is not
the algorithms themselves but the input reshaping the space it sits in, through an envelope follower with
independent modulation amounts; plus freeze, reverse, bursts of energy and lo-fi. They proposed the knob map (the
envelope's rise / fall on Speed / Pitch, the six knobs as the reverb with their alt twins as attenuverters, noon =
zero), the buttons, six original spaces (Cavern, Mist, Chamber, Labyrinth, Erosion, Collapse; no shimmer), four
envelope modes and an 8-line FDN. Then: "Lets brainstorm this, then make it!"

The name is ours (we never use another product's name). Everything here is an original design.

## Walk-through (three rounds, every pick the recommended one)
| Question | Options | Picked |
|---|---|---|
| Engine | **SC + our own FDN UGen** / stock SC (LocalIn loop, a block's floor, coarse modulation) / Csound | ours |
| Buttons (Reset's LED only flashes; Record / Freeze stay lit) | **A: Record = reverse (lit), Reset = burst / hold clear, lo-fi inside the spaces** / B: Record = global lo-fi, reverse on Start's left half / C: as the brief (Record = burst, Reset = reverse with no light) | A |
| Name | **Billow** / Undertow / Breathing Room | Billow |
| Stability | **Wild but bounded** (may howl; a saturator in the loop + an output limiter) / always self-regulating / wild only in Collapse | wild but bounded |
| Size moves | **Glide, speed-limited** (a little pitch bend) / crossfade (no bend, smears, more CPU) / glide only in Collapse | glide |
| Burst | **Noise burst** / recent input replayed / impulse thump | noise |
| Freeze | **Hold; the space still moves** / hold and keep adding / hold, everything still | hold, still moves |
| Source tap in the follower modes | **Adds a swell on top** / only Triggered and Cycling | adds |
| The summary panel | Build it like this | yes |

Why the button change from the brief: Reset's LED can't latch, so a reverse toggle there is invisible; Record's
latch LED can show it, and Reset's jack is the trigger input (burst), with its hold readable through uf2_16's
`resetgate` (clear). There are no free alt slots left for lo-fi, envelope mode and clear (six attenuverters + input
gain + threshold), so they moved to button holds (File held = mode, Reset held = clear) and lo-fi lives in Erosion.

## The panel (as built)
- Speed = rise 2 ms .. 10 s (`0.002 * 5000^x`; the clicks 0.375 / 0.625 = 49 ms / 0.41 s). Speed keeps its value
  from the last instrument, so the rise loads wherever the encoder was.
- Pitch = fall 10 ms .. 30 s (`0.01 * 3000^x`; the click 0.6 = 1.22 s). The Pitch jack (slewed by the firmware)
  moves it.
- Start = pre-delay `x^2` s (0 .. 1 s). Size = room (per-space scale range, log). Density = diffusion. Overlap =
  RT60 `0.2 * 300^x` s. Blend = equal-power dry / wet (in the UGen, so the envelope can move it). Window = damping
  (one-pole low-pass in each line, 18 kHz .. ~630 Hz x the space's factor).
- alt Start..Window = the envelope's amount per destination: `(alt - 0.5)` with a +-0.04 dead zone, scaled to +-1.
  The effective value is `clip(knob + amount x envelope, 0, 1)`, so a full amount sweeps the whole range. alt Pitch
  (the encoder's 0..1 accumulator, default 0) = threshold -54 .. -6 dB. alt Speed = the module's input gain.
- Alt pickup as 26_sc_interferometer (a value acts once its knob moves 0.02 within a stream; a jump > 0.2 within a
  stream = the alt reset = noon).
- Record latch = reverse; Freeze latch = freeze (the latches themselves, so the LEDs are right even when a stored
  state arrives at load). Source: each flip of its latch (primed after 1 s) or a `sourcegate` rising edge = a swell,
  the two from one gate merged within 50 ms. Reset: each `reset` rising edge = a burst; `resetgate` high for 1 s =
  clear (once per hold). File (`filestate`): released within 1 s = next space; held 1 s = next envelope mode at
  once (released after that: nothing).
- No nebconfig chunk: the stock latches and `resetgate` (sent in the SC bank by uf2_16+) are all it needs.

## The engine (Billow UGen)
`Billow.ar(inL, inR, space, knobs[6], amounts[6], rise, fall, threshold, mode, swell, burst, clear, freeze,
reverse) -> [L, R, envelope]`. Events are counters (a change = one event: robust to block timing, no `t_` race).
One RTAlloc'd block (`Engine::bytes`, 4.2 MB at 48 kHz: pre-delay 2 x 2^17, lines 8 x 2^16, allpasses 8 x 1024,
the diffuser 32 x 8192),
cleared once in the constructor; out of memory = pass-through and a message (3.10's RTAlloc throws: the adapter
alone is built with exceptions, as SpecSnap's).

Per block (64 samples) the envelope advances (levels measured in the last block), the six effective values are
computed, and every coefficient is interpolated across the block (loop gains, the diffuser's span, the in-loop
diffusion, damping, the mix's two gains, the matrix blend, Erosion's amount, the LFO depth, the wet gain), so
nothing steps.

Per sample: DC block and peak level of the input; pre-delay (forward: a delay gliding at most 0.25 samples a sample;
reverse: two heads whose delay grows 2 samples a sample over a window of the pre-delay's length, Hann-crossfaded,
each latching a new window length at its wrap); the diffuser (below); the burst (3 ms attack, 70 ms decay, noise through a one-pole coloured by Window); then the 8
lines:
- read at `D[i] + LFO` with 4-point Hermite; `D[i]` glides towards its target with a smoothed rate capped per space
  (Cavern 0.08 .. Collapse 0.3, i.e. at most ~1.4 .. 5 semitones of bend; 0.35 for 0.6 s after a change of space).
  The target = the space's length x the Size scale (+ jitter, + Collapse's warp). The LFO's depth follows the
  current (gliding) length, not the target: an earlier version jumped with Size (found by the click test);
- Erosion (blended in by the space): a sample-and-hold at 16 kHz x 0.3^window, wandering +-25 %, truncation towards
  zero at 1/384 (energy only ever lost: no limit cycles), drive `sat(3x)/3`;
- an in-loop allpass (4.1 .. 15.6 ms, fixed for every space so a change never jumps; gain = `(0.3 + 0.7 density)
  x loopDiff`, alternating signs);
- damping low-pass, then the loop gain `10^(-3 (D + allpass) / (RT60 sr))` (exact RT60 at DC from each line's own
  loop length); frozen: lossless (gain 1, no damping; the damping moves to a tone filter on the wet);
- the matrix: a rotation of pairs (i, i+4) (Labyrinth, 0.07 Hz), then Hadamard (scaled 1/sqrt 8) blended with
  Householder (I - 2/8 11^T) by the space (both orthogonal; a blend only in a transition);
- + the diffuser's channel i (x0.5) and the burst; the saturator (linear to 1, a smooth knee
  towards 2): the only nonlinearity in a plain space, and the bound for the wild ones.
Wet = every line's output plus the diffuser's channels (x0.5: the early sound) in both sides, with orthogonal
sign patterns (each side hears every line; the sides differ), x the space's level x `(1 + RT/1.5)^-0.25` (long
decays build up less), through a smooth limiter that holds loud steady sound at 0.7 (2 ms attack, 150 ms release)
and a tanh knee from 0.6 that never passes 0.95 (no curvature at the knee: a first version limited at 0.9 with an
instant attack, a second had a knee at 0.8 whose change of curvature still ticked on a loud pure tone).

The diffuser (since 2026-12-31): the stereo input on 8 channels (L even, R odd) through 4 stages; each stage delays
its channels by different amounts (fixed fractions of the stage's share of the span: 8 / 14 / 24 / 54 %, one
channel per stage undelayed so the early sound starts with the input), shuffles them, flips some polarities and
mixes them with an 8-point Hadamard: one click becomes thousands of echoes spread over the span. The span is
`shortest line x inDiff x (1.3 + 0.5 density)` (8 ms at least, ~190 ms at most), gliding at a capped rate (linear
reads), so the early sound runs into the tank's first return without a gap.

Why (the owner on hardware, 2026-12-31: "really hard to not have it sound like a slap delay ... plucks in are very
aggressive on their reverb, which sounds like a (almost machine gun) repeat at some settings"): the first version
had four 3.6 .. 13 ms allpasses per side whose gain followed Density (near 0 at Density 0), and took the wet from
four lines per side. An impulse at Size 1 in Cavern came out as silence until the shortest line's return (150 ms),
then bursts every ~150 ms; the normalized echo density (Abel and Huang) over the first 50 ms was 0.05 .. 0.3 at low
Density (1 = a dense, noise-like tail) and the crest factor 30 .. 96. Now: 0.6 .. 1.0 everywhere (Labyrinth and
Erosion at the low end), crest 9 .. 18, no silent gap. Also changed with it: Labyrinth's matrix from Householder
(each line keeps 75 % of itself: a comb, the flutter) to Hadamard with its rotation, Chamber's diffusion span, the
in-loop allpasses 3x longer with a floor on their gain. A non-finite value anywhere resets the engine
(never seen; counted for the tests).

The envelope: Input / Wet = `clip((level dB - threshold) / 36 dB)`, approached at rise / 2.2 or fall / 2.2 time
constants; Triggered = a linear rise then a linear fall, fired by `swell` or by the input crossing the threshold
(re-armed 6 dB below it); Cycling = rise, fall, repeat (`swell` restarts the rise). In Input / Wet a swell's rise
and fall is added on top.

Collapse: the tank's energy (40 ms mean square) warps its size by up to x1.6; past 0.06 (about -12 dB) it collapses
(RT60 0.15 s for at least 80 ms, until it is ~17 dB quieter), then blooms back; past 0.9 of Overlap the loop gain
rises to x1.04 (self-sustaining, bounded by the saturator and the collapses). Frozen, the collapse is off.

### The spaces (table in billow.cpp)
| Space | Lines (ms at scale 1) | Size scale | Character parameters |
|---|---|---|---|
| Cavern | 61 .. 191 | 0.4 .. 2.5 | heavy input diffusion, LFO 0.25 ms / 0.12 Hz, darker (x0.55), Hadamard, cap 0.08 |
| Mist | 23 .. 79 | 0.3 .. 2.2 | loop diffusion 0.72, LFO 0.9 ms / 0.9 Hz, jitter 1.2 ms / 3 Hz, cap 0.1 |
| Chamber | 3.1 .. 14.9 | 0.35 .. 3 | light diffusion, no movement, brighter (x1.2), Householder, cap 0.1 |
| Labyrinth | 17 .. 293 | 0.25 .. 1.8 | Hadamard + rotation 0.07 Hz, LFO 0.4 ms |
| Erosion | 31 .. 157 | 0.3 .. 2.5 | the lo-fi chain, wow 1.5 ms / 0.35 Hz, flutter 0.5 ms / 6 Hz, dark (x0.5), cap 0.2 |
| Collapse | 37 .. 163 | 0.3 .. 2.5 | the energy behaviour, LFO 0.6 ms, jitter 0.3 ms, cap 0.3 |

## Decisions made while building (for the owner to review)
1. **Glide caps** per space (above): the first version capped Cavern at 0.03 (half a semitone) and a full Size sweep
   took 13 s; now ~5 s with up to 1.4 semitones of bend. Changing space swoops the tail into the new room (~0.5 s at
   cap 0.35) rather than cutting it.
2. **Source fires on release** (the firmware toggles Source on the falling edge; a long hold is the alt layer).
3. **A Reset gate held over a second clears**, like the button (resetgate can't tell them apart).
4. **A burst while frozen** goes into the frozen tank (the saturator bounds repeated bursts).
   The burst's level was cut by 10 dB on 2026-12-31 (the owner: the hit felt loud): its wet now peaks ~0.15, about
   what a pluck's reverb does.
5. **Frozen Erosion erodes slowly** (the truncation only loses energy): about -8 dB over 5 s.
6. **Threshold default -54 dB** (alt Pitch's default 0), so the follower reacts to nearly everything; the 36 dB
   window above it means a hot modular signal sits near the top of the envelope.
7. **Wet level**: the wet stays within a few dB of the dry across spaces and decays (noise bursts and a steady tone,
   measured; raised x1.5 after the first measurement); long decays get `(1 + RT/1.5)^-0.25`. Hot modular inputs
   drive the wet into its limiter (0.7), so loud steady sounds come out a little compressed.
8. **Output safety**: a soft clip above 0.9 only (the dry below it untouched; the other SC effects clip from 0.7).
9. **Loads in Cavern, Input mode**; space and mode aren't remembered between loads.

## Tests
- Engine (`tests/test_billow.cpp`, native and the armhf build under qemu): silence; Blend 0 = the input exactly;
  RT60 per space within 1.3 .. 3 s of 2 s set (Erosion: dies away); RT range; damping; freeze holds within 3 dB
  (Erosion: erodes slowly); clear; burst; every envelope mode (rise / fall timing, threshold, retrigger, cycles,
  Source on top, wet follower); modulation (mix, size glide within the cap and arrival); pre-delay (first
  reflection, reverse click-free); Size jumps and space changes click-free; Collapse at full Overlap (bounded,
  collapses, sustains); the wet follower on the decay; 60 s of random everything (bounded, finite, no safety reset);
  CPU (PC: ~8.8 % of a core for Mist with reverse and size modulation; 7.9 % before the diffuser).
- Patch (`python tools/sc_billow_tests.py`): logic (File tap / hold, swells, bursts, clear, latches, alt pickup,
  curves), NRT through the module's own scsynth under qemu with Billow.so (silence, tails, dry path, every space
  with no clicks, Triggered swells on the probe, the room growing with hits, the breathing decay, freeze, clear,
  burst, reverse, Collapse sustaining and swinging, a 42 s stress score), live (the PC's sclang through the
  firmware's sender; the fallback without the UGen).

## Hardware checklist
- CPU in the log (`sc_billow cpu`) after 20 s, in Mist with Record lit: the PC figure suggests ~15-25 % of a Pi 4 core.
- Each space with drums; File held = the next mode (the log says which).
- alt Size clockwise with Size low: the room grows after hits and shrinks back over the fall time.
- Freeze, then play: the frozen chord moves; Reset held a second: silence.
- Collapse at full Overlap: it pumps on its own; Wet mode with alt Overlap clockwise: does it run away musically?
- Is the glide's pitch bend too much or too little? (the caps are one table row each)
