# sc_acid: a generative acid bassline

A SuperCollider bass synth that writes its own lines, in the manner of the classic silver box: 16 steps of notes,
rests, accents and slides, played by one voice through a squelchy 3-pole filter. You play the filter; the line
looks after itself, slowly changing until you lock it. Clock it from your rack or let it run on its own tempo.

**Bank:** SuperCollider (the page and button are in `nebulae_banks.txt` on the stick).

## Panel map
```
            [ speed ]            speed   = TEMPO  (no clock in Reset)
 start                  size     start   = CUTOFF
                                 size    = RESONANCE
 density    [ pitch ]  overlap   density = ENV MOD  how far notes open
                                 overlap = DECAY
       blend     window          window  = ACCENT
                                 blend   = DRIVE
                                 pitch   = TRANSPOSE, 1V/oct (click C2)

 [record]  [file]   [source]  [reset]   [freeze]
  PREVIOUS  NEW/SCALE INPUT    CLOCK     LOCK
```

## Controls
| Control | Does |
|---|---|
| **Start** | Cutoff: dark and round anticlockwise, open and bright clockwise |
| **Size** | Resonance: the squelch. Clockwise the filter rings and whistles on every note |
| **Density** | Env mod: how far each note opens the filter (anticlockwise = no movement) |
| **Overlap** | Decay: how long each note's filter sweep lasts, from a short blip to a slow wah |
| **Window** | Accent: how hard the accented notes hit (louder, a sharper, higher sweep). Accents close together build up, as on the original |
| **Blend** | Drive: clean → a distortion pedal after the filter |
| **Pitch** + 1 V/oct | Transposes the whole line (the click = C2) |
| **Speed** | Tempo when nothing is patched into Reset: 60 BPM at the bottom of its range, 120 at the centre, 180 at the top (16th notes); the clicks are about 101 and 133. With a clock in Reset it does nothing |

| Button / jack | Does | LED |
|---|---|---|
| **Reset** (button or gate) | Clock: one pulse = one step (a 16th). The patch measures the clock and sends each step ahead, so steps land on the pulses despite SuperCollider's latency. No clock = its own tempo; a clock after a pause starts the line from step 1 | — |
| **Freeze** (button or gate) | Lock the line. Unlit, the line slowly changes by itself: about one small change a bar (a note, a rest, an accent, a slide, an octave). The first step always stays the root | on = locked |
| **File** tap (button or gate) | A brand-new line, in the scale you're on. The old one is kept for Record | — |
| **File** held 1 s | The same line in the next scale: the notes keep their places, so the shape stays and the flavour changes. 17 scales in turn (below), then round to the first; hold again for the next | — |
| **Record** (button or gate) | Back to the previous line. Press again for the other one (a swap between the two) | changes on each swap |
| **Source** (button or gate) | Your input through the filter instead of the oscillator: the line's gate, envelopes and accents squelch whatever you patch in | on = input |

**The scales, in File order:** acid minor (minor with the 2nd sometimes flat), natural minor, phrygian, harmonic minor,
phrygian dominant, hungarian minor, double harmonic, dorian, minor pentatonic, blues, in-sen (Japanese), mixolydian,
major pentatonic, locrian, whole tone, diminished, chromatic. Every load starts on acid minor.

## Alt layer (hold Source)
| Control | Does | Default |
|---|---|---|
| alt **Start** | Groove: straight 16ths (every step a note) → syncopated. Turning it up adds rests, on the beats first and then the 8ths, so the notes push onto the off-beats. The first step always plays | straight 16ths |
| alt **Size** | Slides: more notes glide into the next | as generated |
| alt **Density** | Accents: more accented notes | as generated |
| alt **Overlap** | Octave jumps: more of them, and past halfway some leap two octaves | as generated |
| alt **Window** | Length: 16 steps → 1 | 16 |
| alt **Blend** | Waveform: saw → square | saw |

Alt values only count once you move the knob. The line underneath doesn't change: turn an alt knob back down and
the same line returns.

## Quick start
1. Load `15_sc_acid` and wait for SuperCollider to start (5 to 10 s): a line is already playing at 120 BPM.
2. Turn **Start** (cutoff) and **Size** (resonance) together: that's the squelch. **Density** and **Overlap** shape
   each note's sweep; **Window** makes the accents bite.
3. Hear a line you like? Press **Freeze** to lock it. Tap **File** for a new one; **Record** takes you back.
4. Hold **File** for a second to hear the same line in phrygian, harmonic minor, blues …
5. Hold **Source** and turn alt **Size** up for more slides, alt **Start** for a syncopated groove.
6. Turn **Blend** up for the distortion pedal, and patch a clock into **Reset** to lock it to your rack.

## Notes
- A slide holds the note into the next step, which glides there without a new attack; a slide into a rest is an
  ordinary note.
- The filter is RLPFD, a 3-pole (18 dB) low-pass modelled on the TB-303's; an accent also forces a short decay, as
  on the original.
- The output is mono on both outputs, through a limiter at −0.5 dB. CPU on the PC: about 1 % (one voice). Not
  measured on the module yet.
