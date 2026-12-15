# veil: a drone voice with fourteen algorithms, formants, overtones and motion

A Csound drone voice and effect. Fourteen algorithms in two banks (on **File**) share the same four timbre knobs:
- **Start** = overtones;
- **Size** = formant;
- **Density** = spread;
- **Window** = cross-mod.

**Speed** sets them drifting on their own, **Reset** throws them somewhere new and glides there, and **Freeze**
holds everything still. **Overlap** blurs it into a diffuse space, **Record** adds shimmer, and **Source** runs
your input through the same chain instead.

**Inspired by:** Forge TME **Vhikk X**, the drone voice and FX module. Our own design and name, not a copy.

**Bank:** Csound user (the page and button are in `nebulae_banks.txt` on the stick).

## Panel map
```
            [ speed ]            speed   = MOTION  none between the
 start                  size               clicks, drift past them
                                 start   = OVERTONES  the timbre scan
 density    [ pitch ]  overlap   size    = FORMANT  dark .. bright
                                 density = SPREAD  one line .. a swarm
       blend     window          overlap = SPACE
                                 window  = CROSS-MOD
                                 blend   = dry <-> veil
                                 pitch   = NOTE, 1V/oct (click = C2)

 [record]  [file]    [source]  [reset]   [freeze]
  SHIMMER   ALGORITHM INPUT     RANDOMISE HOLD
            (hold:
             BANK)
```

## The algorithms (File)
A tap on **File** moves to the next algorithm in the bank you're in. Hold **File** for a second to switch to the
other bank. Each bank remembers where you left it, so a hold always takes you back to the algorithm you were
on. veil starts in bank 1 on the swarm. There is no light for the algorithm, so count from the start: after a
load, bank 1 is on 1 and bank 2 waits on 1.

### Bank 1
| # | Algorithm | Start (overtones) | Window (cross-mod) |
|---|---|---|---|
| 1 | **Swarm**: six voices on a morphing wavetable | sine → triangle → saw → square → bell | the voices FM each other |
| 2 | **Choir**: buzzing voices through vowel formants | the vowel: a → e → i → o → u | roughness |
| 3 | **Overtone stack**: exact harmonics | which harmonics, from the 1st to the 10th | ring modulation |
| 4 | **FM pair** | the ratio (through bell-like inharmonic places) | the FM index |
| 5 | **Ring**: two groups and their product | the second group's interval | how much ring |
| 6 | **Resonant noise**: tuned resonators rung by noise | harmonic → stretched (bell-like) | noise → crackle |

On every one, **Size** moves the formant (where the resonant peak sits) and **Density** spreads the voices.

### Bank 2
Seven of these are our own takes on the Vhikk X's second bank (firmware 0006). Metal is ours. Some algorithms
read a knob in their own way; the table gives all four knobs for every one.

| # | Algorithm | Start (overtones) | Size (formant) | Density (spread) | Window (cross-mod) |
|---|---|---|---|---|---|
| 1 | **Chord**: four voices on the chords of the note's major key | which chord: I → ii → iii → IV → V → vi → vii (each held across most of its stretch, crossfaded into the next) | the formant | detune, and the voices fanned out left and right | the wave: sine → triangle → saw → square |
| 2 | **Partials**: twelve sine partials | which partials are loudest, from the 1st to the 12th | the formant | the spacing: inharmonic (bell, metal) ← harmonic at noon → odd partials only (hollow) | each partial phase-modulates the next |
| 3 | **Phase scan**: a wavetable frozen at 0 Hz, read back and forth by two sines on the note | the wave: sine → triangle → saw → square → bell | the formant | the second sine's interval: unison, 5/4, 4/3, 3/2, 5/3, octave (it rests on each) | the depth: a near-sine → folding, glassy timbres |
| 4 | **Drive**: a sine and its twin, overdriven, through four notches | where the notches sit (they carve through the drive's harmonics) | the formant | the twin's detune: beating, then rough | the drive: clean → clipped; past three quarters a rectifier adds grit |
| 5 | **Comb swarm**: no oscillators; noise rings six combs tuned to the note's harmonics | which combs ring (a filter bank moving up) | the formant | the combs pulled off their harmonics | the combs' feedback: noisy resonance → a ringing, saturated drone |
| 6 | **Grains**: four voices through a pitch-shifting grain delay (a fifth up on one side, an octave up on the other, each fed into the other) | the wave: sine → triangle → saw → square → bell | the formant | detune | the grain delay: dry → a dense, climbing cloud |
| 7 | **Dispersor**: four sines coupled in a ring, through a chain of allpasses | the sines' ratios: harmonic → fifths → octaves → bell → square roots | where the dispersor sits (smeared notches, 100 Hz to 6.4 kHz) | the two sides' dispersors pulled apart | the coupling: gentle → chaotic |
| 8 | **Metal**: four voices into a short delay whose repeats go through a frequency shifter | the wave: sine → triangle → saw → square → bell | the formant | the shift: none (pitched echoes) → spiralling, beating → clangorous (up on one side, down on the other) | the feedback: dry → a dense metallic ring |

On **Partials**, **Reset** also gives each partial a new level of its own (as well as the usual new setting).

## Controls
| Control | Does |
|---|---|
| **Pitch** + 1 V/oct | The note (click = C2) |
| **Start** | Overtones: the timbre scan (see the table) |
| **Size** | Formant: dark/large → bright/small |
| **Density** | Spread: a single line → a wide, beating swarm |
| **Window** | Cross-mod (see the table) |
| **Overlap** | Space: a diffuse stereo reverb that blurs into the drone |
| **Speed** | Motion. Between the two clicks: none. Past either click the four timbre knobs drift on their own, faster towards the ends |
| **Blend** | Dry input ↔ veil (it loads fully clockwise) |

| Button / jack | Does | LED |
|---|---|---|
| **Reset** (button or gate) | Randomise: the four timbre settings jump to somewhere nearby, gliding there over a second or two | — |
| **Freeze** (button or gate) | Hold: the motion and the glide stop exactly where they are | on = held |
| **Source** (button or gate) | Process the input instead of the oscillators: waveshaping, formant, chorus and ring modulation on the same four knobs, then the space | on = input |
| **Record** (button or gate) | Shimmer: the space feeds back an octave up | on = shimmer |
| **File** | A tap: the next algorithm in this bank (bank 1 has six, bank 2 eight); the old one fades out | — |
| **File** held | 1 second: the other bank, on the algorithm you left it on | — |

## Alt layer (hold Source)
| Control | Does | Default |
|---|---|---|
| alt **Start** | Stereo width | medium |
| alt **Size** | Motion depth | medium |
| alt **Density** | Randomise range (small nudges → big jumps) | medium |
| alt **Window** | Space size | large-ish |
| alt **Overlap** | Shimmer amount | medium |
| alt **Blend** | Output level (±12 dB) | 0 dB |
| alt **Speed** | The Nebulae's input gain | — |

## Quick start
1. Load `015_veil`: the swarm on C2.
2. Turn **Start**, **Size**, **Density** and **Window** slowly; tap **File** for the next algorithm, hold it for
   a second for the other bank.
3. Turn **Speed** past a click and let it drift; press **Reset** for something new; **Freeze** to keep it.
4. Turn **Overlap** up for space, press **Record** for shimmer.
5. Press **Source** to run your input through the same chain.

## Notes
- CPU, measured offline: under half of the factory granular looper (only the current algorithm runs).
- **File** acts when you let go (that's how it tells a tap from a hold). A hold switches bank at one second,
  while you're still holding it.
- Bank 2 was added on 2026-12-15. Bank 1 is unchanged.
