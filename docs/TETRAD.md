# tetrad: four linked oscillators (design notes)

`instr/tetrad.instr`, Csound, stick `036_tetrad.instr`. Guide: `docs/manual/17it_tetrad.md`. Tests:
`tools/tetrad_sim.py`. Built 2026-12-26 from the owner's brief "Quartat": four independently tunable,
interconnected oscillators, somewhere between a complex oscillator, a four-operator FM synth, a drone instrument
and a chaotic modulation generator, movable between sub-audio and audio with its ratios kept.

## Walk-through (2026-12-26)
| Question | Owner's pick | Other options offered |
|---|---|---|
| Engine | **Csound** (recommended): one `setksmps 1` opcode, feedback one sample late | SC + a new C++ UGen; Pd (64-sample block feedback: no) |
| Scope before hardware | **All ten algorithms** (recommended) | the first five, the rest after a hardware round |
| Display | **Agnostic + mode lists** (recommended; the 2026-12-08 rule) | opt in (send algorithm/mode numbers); a full live page with a routing diagram |
| Name | **tetrad** (019 is already `quartet`) | keep Quartat; ecosystem |
| Source (unassigned in the brief) | **Scatter phases** | inputs join the network as a fifth modulator (recommended); an LFO/audio range latch; nothing |
| Pulse out | **A's cycle, divided by octaves above 40 Hz; Logic = its bit** (recommended) | logic output always; unused |
| File held 1 s | **Back to Free** (recommended, as tangle) | step back one; nothing |
| Window | **Semitone steps from C above 20 Hz** | continuous everywhere (recommended, as the brief) |
| Summary panel | **Built as shown** | — |

## Hardware round 1 (2026-12-27): a steady ~2 Hz pulse, whatever the settings
The first engine ran all four oscillators, every algorithm and the output stage in one `setksmps 1` opcode, with
polyBLEP shapes worked out per sample: about **2x the factory looper** (14 s of CPU for 20 s of audio on the PC),
more than anything else on the stick. The module's audio buffer ran dry and refilled at a steady rate: the pulse.
Never offline. Owner's pick: a quarter-CPU test build on the stick (`036_tetrad_cputest`, the engine every 4th
sample; `firmware/dist/stage_tetrad_cputest/`) to confirm it, and the lean engine at once:
- the four phases live at block rate; **Free, Parallel FM, Cascade, Ring and Predator-prey run as vectors** over
  the 32-sample block (phase = block phase + increment × the sample index from `tablera`), so their cost per
  sample is a fraction of an opcode call;
- **Mutual, Circular, Sync, Swarm and Logic** keep a per-sample opcode (`TdSamp`), which takes the phases in at the
  block's first sample and hands them back at its last, so phases carry across algorithm changes;
- every shape reads **band-limited wavetables** (11 octave bands × saw and triangle, 8192 points, GEN30 at load;
  square and pulse = two saw reads, DC-free by construction) instead of per-sample polyBLEP arithmetic;
- the dip, width, gain and limiter (`clip` method 0, linear below 0.6) are block / vector code outside the loop.

CPU now (PC, against the looper, each render between two looper renders): **Free 0.46x, Mutual 0.72x, Sync
0.74x** (was ~2x).

## Hardware round 2 (2026-12-27): the lean engine plays
The owner's report: **Mutual and Circular make the most interesting sounds**, with some oscillators set low and
others high; at low fundamentals there is a **bird-like cheeping**. (A slow oscillator sweeping a fast one's
phase through the feedback index makes chirps: each slow cycle is one up-and-down glide of the fast one.)

Rendered offline from the owner's knobs (photo of the display): every oscillator runs below 1 Hz (A 0.28, B 0.94,
C 0.42, D 0.63 Hz), so the cheeps are not FM. Mutual: bursts of 10-900 ms whose pitch rises in steps from about
2 to 6 kHz; Circular: 12 kHz and up. A saw / square edge flips its partner's read phase through the feedback
index; the partner's flip pushes the first back over its edge: a relaxation chatter whose period is the loop's
delay (two-sample average, one sample, the 4 kHz low-pass), stepping by whole samples as the slow phases move on.

## Walk-through, round 3 (2026-12-27)
| Question | Owner's pick | Other options offered |
|---|---|---|
| A bird recipe | **The owner's knobs** (the display photo) -> the guide's "Some settings" | — |
| Chirp (algorithm 11) | **Chatter, on purpose** (recommended): Mutual's loop, its low-pass on Pitch | a swept whistle (A / C sweep and gate B / D, folded up into the bird range); both as 11 and 12 |
| Shapes | **Off at 0**, then sine → … → narrow pulse; not all four off by default | — |
| An oscillator off | **Off is off** (recommended): silent and no influence; Sync and Pulse still follow its phase | a hidden modulator (unheard, still modulating as a sine) |

Chirp: the feedback low-pass at 4 kHz × 4^(Pitch's octaves), 300 Hz - 12 kHz. The loop's fixed few samples halve
the filter's effect, so two octaves of filter per octave give about an octave of cheep: 1.2 / 2.3 / 4.8 / 6.9 kHz
at -2 / -1 / 0 / +1 octave (at +1 the period is down to 7 samples). Index 3 rad × Blend (linear: Mutual's
Blend^1.5 leaves its first third almost silent); chattering frames at the owner's knobs 0 / 22 / 61 / 90 % at
Blend 0 / 0.3 / 0.63 / 1. Pitch also transposes the network, so lower birds are slower ones (as a tape).
Shapes: the knob's first fifth fades the oscillator in (silent below 0.02), sine at 0.2 (the new default), then
the old four segments over the remaining 0.8; the level multiplies the wave, so an oscillator turned off neither
sounds nor modulates, pulls or feeds the others.
CPU: the level multiply costs Mutual (and so Chirp) about 6 % (old against new in the same session: 1.16x ->
1.23x of the looper, a session whose looper ratios ran high: the same old engine measured 0.72x the day before);
the module's 6.11 under qemu, 20 s of every control at its extremes: 55.0 s CPU (47.6 s before; the engine that
pulsed: 133.6 s).

## Decisions made without the owner (alternatives in brackets)
| Decision | Why |
|---|---|
| Ratio knob: 5^v with v = the knob's travel either side of noon after a 4 % rest; quantisers pick the nearest set member in log2 with 0.02-octave hysteresis; a mode change snaps at once | symmetric halves, findable unity, no chatter between neighbours (wider rest; no hysteresis) |
| Rational set = every p/q with p, q ≤ 5 (19 ratios, includes all the brief's) | a rule the owner can remember (a hand-picked list) |
| Chromatic = semitones within ±27.9 (5x = 27.86 semitones) | the knob's own reach |
| Ratio and Window glides 15 / 10 ms, **snapped when within 1e-6 octave** | an exponential glide never arrives, and an unarrived ratio drifts phase against its neighbours at sub-audio (no glide) |
| Pitch: no extra slew (the firmware's is enough) | exact V/oct steps |
| Record in `triggered` mode (as stretch): its LED flashes per press, the gate jack steps too | a latch LED would mean nothing with four modes |
| Source stays `latching, falling` (every change = a press) | no instrument uses Source triggered; its long hold enters the alt layer |
| Waveshape morph: sine → triangle → saw → square → pulse (duty 0.5 → 0.08), phase-aligned, adjacent pairs crossfaded; the pulse's DC removed and its peak normalised | DC-free modulators; continuous morph (stepped tables) |
| Anti-aliasing: band-limited wavetables per octave band, chosen from each oscillator's own frequency (since 2026-12-27; the first engine used per-sample polyBLEP on the read phase, which cost too much); FM carriers read their own band, so heavy FM can alias | a mipmap is alias-free at the band's top and duller at its bottom (half the harmonics) (polyBLEP: brighter, 2x CPU on the module) |
| Unpredictable steps (sync restarts, logic flips) band-limited by a step correction on the output held back one sample | hard sync off-harmonic energy −44 dB |
| FM = phase modulation (DX-style), index in radians; Parallel/Cascade top index 2π (Blend^1.5), Mutual and Circular 3 rad; every index capped so carrier + (I+1)·modulator stays under 18 kHz | Blend's middle stays musical; Carson's rule keeps most sidebands below Nyquist |
| Feedback (Mutual, Circular's D → A): the last two samples averaged, then a 4 kHz one-pole | the two-sample average alone still hunted at Nyquist at the top (−9.5 dB in 23-24 kHz); now no peak there |
| Free's Blend = a shared soft clipper on each side's mix (linear at 0) | "minimum independent" holds; intermodulation is the interaction (Blend unused) |
| Cascade's stereo: the last stage at 0.8x the index on the left, 1.25x on the right | mono-safe (same carrier phase), width grows with Blend (a quarter-cycle copy cancelled harmonics in mono) |
| Sync: B pulled towards a restart at A's cycle by k = Blend^0.7 (k = 1 = hard), D likewise from C; C follows A with 2·Blend − 1 | soft phase correction → hard sync on one knob, and the two pairs join at the top |
| Swarm: increment × (1 + K·Z(phase)·mean of the others' outputs), Z = (cos + ½ cos 2θ)·⅔, K = 0.9·Blend^1.3 | cos against sine outputs averages to sin(phase difference): Kuramoto's pull. **The first try used −sin: its averaged pull is the same on both sides and cancels in their difference, so nothing locked.** Relative to each oscillator's own speed, so the same at 0.05 Hz and 1 kHz; increments stay positive |
| Predator-prey: 4 populations, dx_i = r_i x_i (1 − x_i − c(2 x_pred + 3 x_opposite) + 0.6 c x_prey) + 1e-4, r_i = 1, 0.83, 1.21, 0.94 × 6 × pace; pace = 0.05 × the network's mean rate, 0.02-2 Hz; levels = population shares at constant power; pitch bend ±0.2 octave by (prey share − own share) | a grid search (scratch `pp_grid.py`): steady below Blend 0.3, sustained bounded cycles above (peaks ≤ 1.07), the opposite species' competition is what makes them cycle; unequal rates break the ring's symmetry (Speed as the pace: but Speed is drift) |
| Logic: comparators at a threshold (0, then rising to 0.9 over Blend's second half); left = A⊕B⊕(C∧D), right = C⊕D⊕(A∧B); bits at ±0.5 | every side hears all four; Blend's first half crossfades from the oscillators so the knob's whole travel does something |
| Drift: one Catmull-Rom random walk per oscillator (rates ×0.83/0.94/1.07/1.19 of Speed's), depth 150 cents × alt Blend²; Freeze stops its clock | smooth, never stepped; frozen and released without a jump (`jspline`: can't be paused) |
| Reset/scatter: 1.5 ms dip, then phases to 0 / random; algorithm change: 12 ms down, 12 ms up, feedback memories cleared | no clicks; phases run on through an algorithm change |
| Levels matched per algorithm at Blend 0.5 (all within 1 dB of Free); a soft limiter above 0.8 (`clip` method 0; it was 0.6: Ring's products peaked at 0.75 and gained odd harmonics at −40 dB) | no DC blocker, no RMS level control (both would chase a 0.05 Hz wave) |
| Fixed random seed | deterministic tests; scatter still gives new phases each press |

## Tests (`tools/tetrad_sim.py`)
Ratios exact (0.00 cent), modes, V/oct, Window's grid, 0.05 Hz (zero crossings 10.000 s apart, no DC blocker),
Window swept without clicks, drift off/on/frozen, Reset vs scatter, File (dips, no clicks, hold = Free), each
algorithm's defining behaviour, Pulse (2 Hz; 200 Hz divided to 25 Hz), aliasing against an ideal polyBLEP,
level match, Chirp (cheeps grow with Blend, register follows Pitch, bounded at the top), shapes off (silent,
no modulation), 30 s of rough handling, 60 s of extremes + CPU; 6.09.1 (`m609`); the module's 6.11 under qemu
(`m611prep`, `firmware/dist/cs611_tetrad.sh`, `m611check`).

## Hardware questions
- Does the slowest end (Window fully left) reach the outputs, or do the Nebulae's output capacitors take it? The
  instrument adds no DC blocker; Pulse is the dependable slow output.
- Is the Pulse gate useful as a clock source at its divided rates?
- Mutual / Circular at the top: chaotic and noisy by design; too much?
- Predator-prey's pace (tied to the network's rate): too fast at audio, too slow at the bottom?
- Eleven algorithms and four modes counted blind: is File held = Free enough of an anchor?
- Chirp: is the register's reach (about 1-7 kHz on Pitch) right, and does it sound like the cheeping in Mutual?
