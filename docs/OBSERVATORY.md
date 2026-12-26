# observatory.instr: design notes

Built 2026-12-26 from the owner's brief, "Nebulae Unbound — Feedback Observatory": an experimental stereo
instrument in the spirit of the Bastl **Dark Matter** and **no-input mixing**, where feedback is the sound source,
not an effect. Our own design and name. Guide `docs/manual/17is_observatory.md`; tests `tools/observatory_sim.py`;
stick `035_observatory.instr` (Csound user bank).

## The walk-through (2026-12-26, all recommended options picked)
1. **Identity:** horizon (023) already covers Dark Matter as one pitched loop, and mutual (034, in progress) is two
   cross-coupled delay lines. So Observatory is a **no-input mixer core**: two loops built like mixer channels
   (resonant EQ, gain, saturation), short delays only (Tension 0-25 ms: phase and comb, not echo), spectral
   behaviour, with dynamics and percussion response as the main feature.
2. **Engine:** Csound, a per-sample loop in a `setksmps 1` UDO (as avalanche, ricochet, flutter, mutual).
3. **Insert:** the right channel as send/return, on a lit button.
4. **Panel:** Pitch = Colour (1 V/oct: the EQ sets the whistle's note, as on a mixer); Start = Tension, Size =
   Resonance, Density = Energy, Window = Drive, Overlap = Dynamics (as horizon), Blend = Mix, Speed = Coupling
   (as mutual).
5. **Loop:** mixer channel + compressor (each loop's own level drives a compressor inside it).
6. **Buttons:** Reset = Excite, Freeze = Breath, File = Clear / Damp (as mutual); Record = Lock; Source = Insert.
   **Pulse:** high while it rings.
7. **Alt:** Start = Strike, Size = Spread, Density = Breath level, Window = Pump, Overlap = Response, Blend = Drive
   shape, Pitch = Detune (loop B); Speed stays the Nebulae's input gain.

## The loop (per sample, both loops before either is written)
```
 in (+ strike, breath, whisper) --+
                                  v
   [ + own feedback (Energy) + the other loop (Coupling) ] -> delay (Tension, 2 samples .. 25 ms, jolts)
     -> EQ: mid peak at Colour (Q 0.7..60, Resonance) + low peak (x0.437) + high peak (x2.71) at 0.55
            + a broad path (60 Hz .. 5 kHz, fades out as Resonance rises)
     -> x Drive (0..+24 dB) x (1 + Coupling x the other loop's last sample)   (cross-modulation)
     -> saturation (soft cubic -> hard clip -> asymmetric tanh, alt Blend)
     -> compressor with hysteresis (Pump)
     -> DC block -> out (A left, B right)
```

## Decisions for review
| # | Decided | Alternatives / why |
|---|---|---|
| 1 | **Colour is in tune.** The mid peak is moved up (4 Newton steps on its exact phase, k-rate) until its phase cancels the loop's minimum 2-sample delay, and its gain is normalised to 1 at the note. Measured: C3 .. C7 within 2.1 cents (Energy just past unity, Tension minimum) | Uncorrected: the loop rings flat, 11 cents at C5, worse higher |
| 2 | **Tension is not corrected.** It bends the whistle down, then the loop hops between comb modes (and the side peaks): sudden transitions, as the brief asks | Correcting it too would make Tension inaudible until it wrapped |
| 3 | **Side peaks** at x0.437 and x2.71 (inharmonic), gain 0.55 (0.22 at the lowest Resonance), so they ring only when the loop gain is well past unity (Energy high, Drive, jolts, Tension): the loop can jump to them | Harmonic ratios (would just add harmonics) |
| 3b | **The whole EQ is normalised to 1 at Colour** (k-rate: the complex response of the three peaks and the broad path, weighted) and the **broad path crossfades** with the mid peak (0.7 (1 - Resonance)^2). Before this, the side peaks' and broad path's skirts added to the gain at Colour: a strike at "0.995" grew instead of dying, and at low Resonance the paths summed past 1 and howled on one tone instead of passing noise broadly | — |
| 4 | **Drive is the channel's gain trim** (it raises the small-signal loop gain, as on a mixer): more Drive = it sustains earlier and harder. The guide says Energy's "2 o'clock" is with Drive low | Drive with constant small-signal gain: a steady tone's shape then depends only on how far past unity it is, so Drive would only change the level |
| 5 | **Energy map** (as mutual's): 0-0.55 to 0.9, 0.55-0.72 to 0.999 (exponential: rings longer and longer), 0.72-0.88 to 1.7, 0.88-1 to 3 | — |
| 6 | **Pump = a compressor with hysteresis.** Past its threshold it clamps the loop's gain (2 ms) and holds until the loop is 26 dB below the threshold, then releases (30 ms .. 1.2 s). If the clamped loop still sustains it sits lower (breathing); if not it dies, regrows, clamps again: bursts whose rate comes from the loop's own growth (Energy, Drive, Resonance, Colour) | A smooth over-compressor (first try): it found a steady level and never pumped |
| 7 | **Coupling adds** cross-feed on top of each loop's own feedback (to 0.9 x Energy, as a mixer's aux sends add), plus **cross-modulation** (the other loop's sound moves this loop's drive gain at audio rate: sum and difference tones) | First try, mutual's redistribution matrix: strong coupling took each loop's own feedback away and the network died (the other loop's peak, a fifth away, passes too little). Second try, injecting the other loop's sound after the filters: anticlockwise the two cross paths cancelled B's own loop (silence at Energy 2) |
| 8 | **Coupling also couples the levels (leader / follower).** With the loops' rms slowed to 0.1 s: the follower's gain is 1 - 0.9c + 1.5c x the leader's level (it lives off the leader), the leader's is 1 - 0.8c x the follower's (pushed down by it); each loop's level pushes the other's colour away (A down, B up, to a quarter octave). Clockwise A leads, anticlockwise B leads. The pair chases, swells and trades places by itself (measured: level swings of 20-60 dB, periods ~0.5-2 s, changing with the settings) | Without it (first survey): every setting without input or Pump settled into one steady tone, even at maximum Energy, Drive, Coupling and Tension. Pushing the colours towards each other made the loops lock in unison (a steady pocket), so they push apart |
| 9 | **Dynamics:** the input's envelope (2 ms / 150 ms, x4, to 1) multiplies the gain: clockwise to x2, anticlockwise to 0 (5 % dead zone). **Response** (alt Overlap): below 0.15 gain only; to 0.5 + colour (up to an octave, up clockwise, down anticlockwise); past 0.55 + **jolts**: an onset (fast follower over 2x the slow + 0.02) knocks the delay (x 2^(2J), + up to 4 ms clockwise), the colour (half an octave) and the gain (+60 %), dying in 0.12 s | — |
| 10 | **Lock** holds the input follower, the compressors' state and the loops' levels for Coupling, so a pocket stays put; new jolts are ignored | — |
| 11 | **Insert:** Out R = loop B's output (x0.8, soft-clipped); In R replaces B's own feedback term (scaled by Energy, so Energy sets how hard the outside module is driven); In L feeds both loops; Out L = the mix, mono. Crossfaded over 30 ms | Return added to B's own feedback (doubles the gain) |
| 12 | **Clear:** fade 5 ms, then three samples with every biquad's coefficients at zero (flushes their memory), zero every k-rate state, read nothing written before the clear, reopen over 1 ms: -117 dB within 10 ms. **Lesson:** the first version flushed with separate `biquad` lines in an `if` branch, but in Csound every opcode line is its own instance with its own state, so the real filters rang on. **Damp:** gain eased to 0.3 while File is held past 0.3 s | — |
| 13 | **Bounded:** saturation in each loop, the side peaks' gain, a DC block in each loop, the output level eased above 0.6 (3:1) and soft-clipped. The high side peak fades out above 10 kHz (it would fold). DC is blocked on the dry input before the mix, not after it: an output DC blocker left a 40 ms tail after Clear (its learned offset) and pushed the clipped peak past 1 | — |
| 14 | Stereo: in L -> A (+0.35 R), in R -> B (+0.35 L), so a mono input reaches both; out L = A + 0.2 B, out R = B + 0.2 A | — |
| 15 | Defaults: Colour C5, Tension minimum, Resonance 0.6, Energy 0.62 (rings, doesn't sustain), Drive 0.1, Dynamics off, Mix 0.85; Spread a fifth, Response at noon, Pump off | Sustaining at load |

## Tests
`tools/observatory_sim.py` (WSL Csound 6.18; renders in `~/observatory_sim`), m609 from Windows, the module's 6.11
under qemu (`m611prep`, then `sh firmware/dist/cs611_observatory.sh`, then `m611check`).
- 6.18: 37/37 (smoke, tune, zones, tension, resonance, drive, coupling, spread, dc, duck, feed, colour, jolt, pump,
  lock, excite, breath, clear, damp, insert, mix, pulse, level, rough, sweep). Some figures: Colour C3..C7 within
  2.4 cents; Clear -117 dB within 10 ms; Dynamics duck -140 dB and back; coupled level swings 6-28 dB std; Pump 21
  bursts in 9 s; jolts move the whistle off Colour 59 % of the time under drums (gain only: 0 %).
- **CPU 1.36x** the factory granular looper (62 s of extremes, drums in).
- 6.09.1: compiles and sounds (no NaN). **6.11, the module's own build under qemu:** 20 s of every control at its
  extremes (drums in) ran to the end: peak 0.925, no NaN, 0 errors.

## Hardware questions
- Is "sustains at about 2 o'clock" right with real Drive settings? Is Drive's effect on the threshold confusing?
- Does Coupling's chasing feel organic or too regular? (Its periods come from the loops' growth and decay.)
- Insert: the module's round trip sets the outside loop's minimum time; does it pulse usefully?
- Percussion with Response clockwise: provoking or just chaotic?
