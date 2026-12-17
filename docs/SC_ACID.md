# sc_acid (SuperCollider): design and decisions

Built 2026-12-16. From the second norns round: the owner picked six ideas (docs/INSTRUMENT_IDEAS.md, "norns,
round 2") and said of the acid line "I like". After the norns script acid-test: **ideas only**, no code. Guide:
`docs/manual/19f_sc_acid.md`. Patch: `sc/15_sc_acid.scd`. Tests: `tools/sc_acid_tests.py`.

## Decided with the owner (walk-through, 2026-12-16)
| Step | Decision |
|---|---|
| Order | Acid first, then turntable, tape deck, command looper, tabla, multisample |
| Notes | Generated: the patch writes its own 16-step line (notes, rests, accents, slides); Pitch / 1V/oct transposes it |
| Clock | Reset clock (one step per pulse) + its own tempo when nothing is patched (sc_pattern's clock) |
| Knobs | The squelch on the main knobs: Start cutoff, Size resonance, Density env mod, Overlap decay, Window accent, Blend drive, Speed tempo. The line's shape on alt, each 0 = as generated: rests, slides, accents, octave jumps, length |
| Buttons | Freeze lit = locked, unlit = slowly mutates; Record = back to the previous line (a swap); Source = the input through the filter |
| Waveform | alt Blend: saw (0) → square; mutation at a fixed rate (about one change per bar) |
| Scales | **The owner's:** File cycles scales, many flavours. Then: **File tap = the same line in the next scale, File held 1 s = a new line** (as veil's bank switch). 17 scales: acid minor, natural minor, phrygian, harmonic minor, phrygian dominant, hungarian minor, double harmonic, dorian, minor pentatonic, blues, in-sen, mixolydian, major pentatonic, locrian, whole tone, diminished, chromatic |

## Decided while building (to review)
| # | Decision | Alternatives |
|---|---|---|
| 1 | **Engine SC**, with `RLPFD` (sc3-plugins BhobFilt, on the module and the PC): a port of Csound's lpf18, the 3-pole TB-303-style low-pass. Resonance to 0.92 of its range (stays below a howl) | MoogFF (4-pole, smoother), DFM1 |
| 2 | **One persistent voice**, set per step by timed bundles: a new note sends `t_trig` (attack, filter envelope); a slid-into note sends `t_ext` (gate extended, pitch glides over 0.16 s, no attack). The gate is a timer in the synth (`Sweep < gdur`), so every step is one message and a cancelled step is one message too | a Synth per note (no real slides) |
| 3 | **The line**: 16 steps, each a degree (in 7 degrees per octave, weighted: root 30 %, 5th 13 %, 7th 12 %, octave 10 %, 3rd 10 %, the rest less) and five dice (rest, slide, accent, octave, colour). The knobs only move thresholds, so turning an alt knob back restores the line. The first step is always the root, never a rest, never an octave jump | stored notes (an alt change would be permanent) |
| 4 | **Rates** (alt at 0 → 1): rests 22 → 75 %, slides 18 → 75 %, accents 28 → 85 %, octave jumps 20 → 80 % (60 % up), and past halfway up to 40 % of the jumps are two octaves | — |
| 5 | **Scale mapping**: seven-note scales take the degree's place (so a tap keeps the shape exactly); other sizes take the scale note nearest natural minor's (ties down); chromatic moves a quarter of the notes a semitone down and a quarter up, by each step's colour die. Acid minor = natural minor whose 2nd is flat or natural by the colour die | proportional index mapping (put blues' 5th on its ♭5) |
| 6 | **Gate** 50 % of a step; a slide holds it 1.3 steps (the next step's message restarts it); a slide into a rest is an ordinary note | — |
| 7 | **Accent**: louder (up to ×2), a higher sweep, a forced short decay (≤ 0.22 s), and the accent sweep: a smoothed accent signal (attack 12 ms, release 0.35 s), so accents close together build up, as on the original | — |
| 8 | **Ranges**: cutoff 45 Hz – 5 kHz (exponential), env mod up to 5 octaves, decay 0.06 – 2.5 s, root C2 at the Pitch click. Speed: 60 BPM at the left end, 120 at the centre, 180 at the right (the clicks: about 101 and 133) | — |
| 9 | **Drive**: a distortion pedal after the filter (gain up to ×41, tanh, a 4–7 kHz tone), its level held close to the clean sound (rms ×2.6 on a dark line, ×0.7 on a bright resonant one; the first draft was ×6) | before the filter |
| 10 | **Source** = the input levelled (a slow AGC) through the filter, with the line's gate and envelopes, so any source squelches alike | — |
| 11 | **Mutation** (Freeze unlit): each step, a 1/16 chance of one change: a step's note, or one of its dice. Step 1 is never touched | — |
| 12 | **Record** swaps on every change of its latch (the LED just alternates); edges in the first second after load are ignored, as in Radio | — |
| 13 | **Clock**: sc_pattern's PLL with the second-pulse fix, unchanged; a clock start after a gap undoes a free-running step not yet sounding (a bundle with the same time stamp) | — |

## Tests
`python tools/sc_acid_tests.py` (syntax, logic, nrt, live, liveq, buttons):
- **logic (25):** the line, every note in its scale for all 17 scales, a tap keeps the line, Pitch, length, the
  four alt rates at 0 and 1, turning back restores the line, Freeze, mutation (38 changes in 640 steps; step 1
  untouched), slides, new line and swap.
- **nrt (13):** bounded at the loudest settings, cutoff, square has no 2nd harmonic (−33 dB against the saw's −6), accents
  2.5× harder, a slide holds the note, drive (more harmonics, no level jump), Source chops the input.
- **live:** sc_pattern's clock test. On 2026-12-16 the PC was busy (VS Code, VLC) and its sender scattered pulses
  by 17–80 ms, so neither this patch nor sc_series (known good) was judged; one forced run passed every order
  check (one step per pulse, carries on, restart, no flam) and timed the steps at p95 6.9 ms (limit 6) against
  a sender off by up to 27 ms.
- **buttons:** File tap / hold, Record swaps, the first-second guard, through the firmware's OSC sender.
- `python tools/sc_osc_tests.py sc/15_sc_acid.scd`: all 8 voice controls reach the synth.
- CPU on the PC: 1.2 % (scsynth average).

## Changed after the owner's first play (2026-12-17)
- **File swapped round:** tap = a new line, held 1 s = the next scale (the owner: a new line is the move you make
  most).
- **GROOVE replaces "rests" on alt Start** (the owner asked for "how straight 16th note vs syncopated rests it is";
  picked from three options): 0 (where it loads) = straight 16ths, no rests; up = a step rests when its die is under
  groove x 1.2 x its place's weight (beats 1.0, 8ths 0.6, off-16ths 0.15; at most 0.92), so the rests fall on the
  beats first and the notes push onto the off-beats. At 1/3: beats 44 %, 8ths 24 %, off-16ths 6 %; at full: 91 /
  71 / 19 %. The first step never rests. Tests: four GROOVE checks in `[logic]` (29 checks), the buttons test for
  the new File.
