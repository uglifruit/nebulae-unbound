# veil.instr: design notes

**2026-12-15: a second bank of eight algorithms** (on a File hold), after the Vhikk X's firmware 0006: see
[Bank 2](#bank-2-2026-12-15) at the end. The sections before it describe bank 1, which is unchanged.

Built 2026-11-15: a drone voice and FX with six algorithms sharing the same four timbre knobs, in the spirit of
a multi-algorithm drone voice (our own design and name). The owner asked for "knobs to turn that change formants,
overtones, and so forth. Some degree of motion", and chose:
- **6 algorithms**;
- **Speed drifts, Reset randomises**, Freeze holds;
- **Source processes the input**;
- **Overlap = space, Record = shimmer**;
- Pitch click = C2.

The rest was mine. Instrument `instr/veil.instr`, tests `tools/veil_sim.py`, guide `docs/manual/17h_veil.md`.
Stick `015_veil.instr`.

## The four knobs, per algorithm
| Algorithm | Start = overtones | Size = formant | Density = spread | Window = cross-mod |
|---|---|---|---|---|
| 1 swarm | wavetable morph: sine > triangle > saw > square > bell | the common 3-peak formant | 6 voices detuned to ±35 cents (plus an octave below and above) | each voice FMs the next |
| 2 choir | the vowel: a > e > i > o > u | voice size (formants ×0.7–1.4) | 4 voices to ±30 cents | roughness (a shaking fundamental) |
| 3 overtone stack | which harmonics (a bump from the 1st to the 10th, set exactly by `chebyshevpoly`) | a peak at a fixed frequency (200 Hz – 6.4 kHz) the harmonics pass through | 3 stacks to ±25 cents | ring modulation between stacks |
| 4 FM pair | the ratio, 0.5 .. 7 (through inharmonic places) | the common formant | 4 pairs to ±30 cents | the FM index |
| 5 ring | group B's ratio to A, 1 .. 4 | the common formant | detune within each group | how much of A × B |
| 6 resonant noise | resonator spacing: harmonic > stretched (bell-like) | which resonators ring loudest | left/right detune (slow beating) | the noise turned to crackle |

## Decisions for the owner to review
| # | Decided | Alternatives |
|---|---|---|
| 1 | **Only the current algorithm runs:** File starts the next and the old one fades out over ~1 s, then stops (CPU stays at one algorithm's cost) | All six running, crossfaded (6× the CPU) |
| 2 | **The common formant:** three resonances (280 Hz .. 1.7 kHz, × 2.6, × 4.3) moving together, a little dry kept | A vowel bank on every algorithm |
| 3 | **Wavetables band-limited to 48 harmonics** (GEN30 from raw shapes): enough top at C2 for the formant to find, some aliasing above C5 | Per-octave tables (more memory, cleaner high up) |
| 4 | **Motion:** four smooth random drifts (overtones, formant, spread, cross-mod), ±0.1 .. ±0.7 by distance past the click × alt Size; none between the clicks | Regular LFOs |
| 5 | **Randomise (Reset):** new targets within ±(0.15 + 0.5 × alt Density), glided to (time constant 0.5 s) | A jump |
| 6 | **Freeze holds** the drift and the glide where they are (tested on the values themselves) | Freeze also holds the sound (spectral) |
| 7 | **Source:** the input through waveshaping (overtones), the formant, two chorus copies (spread) and ring modulation with a sine on the note (cross-mod), then the space | A vocoder (the oscillators carrying the input's shape) |
| 8 | **Space:** two allpasses per side into `reverbsc` (alt Window = size); Overlap = how much | — |
| 9 | **Shimmer:** the reverb's output an octave up (a Doppler shifter) fed back in, alt Overlap = how much | A fifth up |
| 10 | **alt:** Start = width, Size = motion depth, Density = randomise range, Window = space size, Overlap = shimmer, Blend = level | — |

## Engine notes
- A `turnoff` inside a user opcode crashed Csound 6.18, so each algorithm turns itself off (`$ALGEND`).
- `dust2` is k-rate only in the module's 6.11, so the crackle uses `dust` (a-rate there).
- The module's opcode list registers names with type suffixes (`oscili.a`): scan with them, or names look missing.

## Tests (2026-11-15)
`wsl … tools/veil_sim.py`: 17/17 on Csound 6.18. `python tools/veil_sim.py m609`: 1/1 on 6.09.1.

| Scenario | Result |
|---|---|
| pitch | the overtone stack's fundamental at 65.41 / 130.81 Hz |
| algos | all six sound (rms 0.06–0.18) and differ (the closest pair 1.2 decades apart) |
| overtones | centroid 103 → 638 Hz |
| formant | centroid 287 → 734 Hz |
| spread | the exact line loses 3 dB to its neighbourhood |
| crossmod | FM: energy over 1 kHz up 68 dB |
| vowel | "a" → "i": the 800 Hz / 2.3 kHz balance swings 38 dB |
| motion | still between the clicks (sd 0.02 octave), drifting past them (0.14); Freeze holds all four values exactly |
| reset | moves 2.4 octaves of centroid, 47 % of the way after 0.25 s |
| source | the input in (+57 dB), the oscillators out (−72 dB) |
| space | a tail 0.5–1 s after the input stops (−17 dB against none) |
| shimmer | octave-up energy in the tail +50 dB |
| shimmer at its most (added 2026-11-16) | with the drone, full Overlap, alt Window and alt Overlap, for 30 s: stays alive, peak 0.78 |
| sweep | 60 s of extremes through every algorithm: bounded, no NaN; CPU 0.43× the factory looper |

## Fixed after hardware (2026-11-16)
- **The owner: shimmer on "introduces shimmer, then crackles, and goes silent" until it's switched off.** The
  shimmer loop (reverb → octave up → back in) had a gain above unity and no limit. It ran away in about 4 s to a
  full-scale DC, which is silent. Now the feedback is scaled by the reverb's own gain (√(1 − fb²)), high-passed at
  200 Hz and soft-limited. The new test fails on the old code (pinned at 1.000) and passes now.
- **The owner: Space cranked "sounds like it's distorting".** It was overload, not the sound. The reverb came in
  at 1.4× and grew louder as its decay lengthened, so the louder algorithms drove the output limiter: 18–19 % of
  samples were squashed by more than 1 dB. Now the reverb comes in at 0.8×, evened out across sizes
  (((1 − fb²) / 0.208)^0.7: 1 at the default size, 0.31 at the longest). The overtone stack, which ran 7 dB hotter
  than the other algorithms, is trimmed by 4.4 dB. Worst case now about 1 %; test `spacelevel` (< 2 % on every
  algorithm at the longest size).
- **The owner: moving a knob after leaving the alt layer jumps; it should be a soft pickup.** Not Veil: the
  firmware held a knob's value after a layer change until it moved 0.1, then jumped to the knob, both ways (going
  in is rarely heard on Veil, whose alt knobs mostly act slowly or only on Reset). Fixed in the firmware for every
  instrument: uf2_2, docs/FIRMWARE.md (confirmed on hardware 2026-11-16). Veil is unchanged.

## Hardware questions
- Which algorithms earn their place? Any to swap for something else?
- Motion and randomise ranges: too much, too little?

## Bank 2 (2026-12-15)
The owner asked for more algorithms, now that the Vhikk X has new ones (firmware 0006, October 2026: a second bank
of nine). Forge TME's algorithm reference (forge-tme.com/vhikk-x/algos_06.html) gives one line per algorithm and
what each control does; the owner's video link wasn't watched. From the nine, the owner picked seven:
- chord scan;
- in/harmonic partials;
- the 0 Hz wavetable carrier;
- sine drive + notches;
- comb swarm;
- the granular cluster;
- the dispersor.

They left out the sine swarm and the "new cluster" (both too close to veil's swarm). They chose **two banks**,
like the Vhikk X itself, and said "any good ideas are worth adding, just make sure they are all documented
clearly". So I added **metal**, the Vhikk X's signature "metallic delay" (a frequency shifter in the feedback),
which veil didn't have.

### File
| # | Decided | Alternatives offered |
|---|---|---|
| 1 | **Two banks**: a tap = the next algorithm in this bank, held 1 s = the other bank (the owner's pick) | One long loop of 14; a separate instrument |
| 2 | **Each bank remembers its place**: a hold returns to the algorithm you left (mine) | Always the bank's first |
| 3 | **A tap acts on release** (so a hold isn't also a step); the hold fires at 1 s while still held, the same as every other File hold in the repo (mimic, drip, contour, ...) | — |
| 4 | Bank 1 is unchanged, and still the bank veil loads in | — |

The instrument can't light an LED for the algorithm, so the guide says to count from the start (both banks start on
1 at a load).

### The eight algorithms (instr 41 .. 48, gkAlg 6 .. 13)
Each one has the usual fade in and out. All but the dispersor end in the common formant, and all have alt Start =
width.

| # | Algorithm | Start = overtones | Size = formant | Density = spread | Window = cross-mod | After |
|---|---|---|---|---|---|---|
| 1 | **chord**: 4 voices on the diatonic chords of the note's major key (degree d = steps d, d+2, d+4, d+6; V .. vii an octave down, so each chord stays near the note) | the chord, I .. vii: each held over 70 % of its zone, smoothstep-crossfaded over the last 30 % (two sets of four oscillators) | formant | detune ±25 cents, voices fanned in stereo | the wave, sine → square (ftmorf) | chord scanning (16) |
| 2 | **partials**: 12 sine partials | a bump of loudness moving from partial 1 to 12 | formant | spacing: CCW inharmonic (stretched n^1.15 plus each partial's fixed offset; the fundamental stays) ← harmonic at noon → CW the even partials fade (odd only) | each partial phase-modulates the next (the 1st takes the 12th's last block) | in/harmonic oscillator (15); Reset re-rolls each partial's level, like its "individual partial volume randomisation" |
| 3 | **phase scan**: a wavetable carrier at 0 Hz, read at 0.5 + two sine modulators on the note | the carrier's wave (ftmorf, 5 shapes) | formant | the second modulator's interval, resting on 1, 5/4, 4/3, 3/2, 5/3, 2 (GEN 7 plateaus) | depth 0.03 → 1.23 cycles (small depths brought up, at most 6x, so the level holds) | 0 Hz wavetable carrier (12) |
| 4 | **drive**: a sine plus a twin detuned on each side, phase-modulated by it, overdriven (tanh), then 4 notches (butbr) | the notches, 2x the note up 4.5 octaves (ratios 1, 1.5, 2.25, 3.375) | formant | the twin's detune, up to ±50 cents | drive 1 → 25, PM 0 → 0.15, a half-wave rectifier crossfaded in over the last quarter | sine drive notch stack (14) |
| 5 | **comb swarm**: noise → 3-band filterbank → 6 `wguide1` combs at harmonics 1-6 | the filterbank, 2x up 5 octaves | formant | combs detuned up to ±40 cents | comb feedback 0.55 → 0.99 (input scaled by 1 − fb), tanh after | filterbank feedback + comb swarm (10) |
| 6 | **grains**: 4 voices (ftmorf) → a pitch-shifting grain delay, a fifth up (L, 150 ms) and an octave up (R, 210 ms), each side's grains fed into the other side's line (tone 5 kHz, tanh) | the wave | formant | detune ±30 cents | the grain delay: its level, feedback 0 → 0.7, jitter 0 → 1.5 ms | granular cluster + pitch-shifting grain delay (11) |
| 7 | **dispersor**: 4 sines in a ring, each phase-modulating the next (exponential FM too past 0.6) → `phaser1` (16 first-order allpasses, fb 0.6) + dry | the ratio set: harmonic → fifths → octaves → bell → square roots (glided) | **the dispersor's frequency**, 100 Hz → 6.4 kHz (instead of the formant) | L/R dispersors pulled apart by up to ±1 octave | the coupling | phase-coupled sine cluster + dispersor (13) |
| 8 | **metal**: 4 voices (ftmorf) → per side a 2-tap delay (23/38 ms L, 30/41 ms R) whose output goes through a Hilbert frequency shifter (up L, down R) and into the other side's line | the wave | formant | the shift, 0 → 40 Hz (squared: slow beating first) | the feedback 0 → 0.85, and the wet level | the Vhikk X's frequency-shifted "dungeon metallic" delay (bank 1's FEED) |

### Found on the way
- **A Doppler pitch shifter's output sits on a grid of twice its window rate.** The grains first used 80 ms
  windows, so the grid was 12.5 Hz. At 100 Hz the fifth (150 Hz) lands on that grid, but at C2 it came out at
  102.9 Hz instead of 98.1 (the nearest grid line to the target). The grains are now **pitch-synchronous**: a
  window is a whole number of groups of four periods of the note (about 100 ms, at most 0.6 s), so every shifted
  harmonic of the cluster lands exactly. The grain jitter was cut from 12 ms to 1.5 ms at 1.1-1.3 Hz too, because
  its slope bends the pitch (12 ms at 3 Hz was 6 %). In docs/INSTR.md. veil's shimmer OctUp has the same grid
  (50 ms windows, a 40 Hz grid), but it shifts a reverb tail, where the smear is part of the sound. Left as it is.
- **Opposite modulation on the two sides cancels in mono.** The phase scan first pushed the right side with
  −(second modulator), so its odd sidebands (the 3/2 line itself) flipped sign and vanished from L + R. Now the
  right side's second modulator is a quarter cycle apart instead.
- **Metal's first echo has to go through the shifter**, or the plain echoes dominate and Density barely shows. The
  test measured the lines on the harmonic grid at +58 dB against off it, and +57 dB with the shift fully up. Now
  the wet signal is the shifted signal: +55 → +14 dB.

### Levels
Each algorithm's gain is set so its rms at the default knobs is 0.06-0.12, like bank 1 (0.07-0.14). With all four
knobs wandering for 40 s, the medians are 0.09-0.20 (bank 1: 0.06-0.21); the loudest 10 % reach 0.39 on the phase
scan (bank 1's FM pair: 0.46). Survey: `veil_sim.py levels`.

### Tests (2026-12-15)
`wsl … tools/veil_sim.py`: 33/33 on Csound 6.18 (bank 1's 19 still pass). `python tools/veil_sim.py m609 m609b`:
2/2 on 6.09.1.

| Scenario | Result |
|---|---|
| banks | taps step on release, the hold switches at 1 s (not before), each bank keeps its place, bank 2 wraps after 8 |
| algos2 | all eight sound (rms 0.06-0.12), the closest pair 1.06 decades apart, 0.89 from the nearest bank 1 algorithm |
| knobs2 | every knob changes every algorithm: low against high, 0.33-3.8 decades rms (smallest: comb swarm Density) |
| chord | the first zone = C E G B, the fourth = F A C E on C2, each within 0.3 % |
| partials | odd only fully clockwise (even partials −120 dB against noon); fully counter-clockwise, energy between the harmonics overtakes the harmonics (+96 → −7 dB) |
| phase | Window 0 a near-sine (harmonics −50 dB), Window 1 rich; Density on the 3/2 plateau gives 98.14 Hz exactly |
| comb | Window: on the harmonics against between them +5 → +29 dB |
| grains | Window: the fifth-up copies from −50 to −1 dB against the note |
| metal | Density: on the harmonic grid against off it +55 → +14 dB |
| spacelevel | Space full at its longest, all 14: at most 0.1 % of samples squashed |
| sweep | 60 s of extremes through both banks: peak 0.99, no NaN; CPU 0.59x the factory looper |
| m609b | 6.09: compiles, all eight sound (rms 0.07-0.14), no NaN |
