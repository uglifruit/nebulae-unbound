# mimic: record a phrase, then reshape it

A Csound phrase recorder. Press **Record**, play a line on the **Pitch** jack (a sequencer, an LFO, a keyboard's
CV) or turn the Pitch encoder, and press Record again: what you played, as long as you played it, becomes a
phrase. mimic cuts it into notes where the pitch comes to rest, keeps each note's own timing, and plays it back
on contour's voices: looping, or once per trigger. Then the same controls as contour reshape it: the playhead
walks it, passes vary, a scale or harmony re-reads it, its intervals stretch, Pitch transposes it. The take
itself is never changed, and the previous take is always one press away.

**Inspired by:** the Stochastic Instruments Strange-R (its phrase loops of contour, not notes), through our own
contour. Our own design.

**Bank:** Csound user (the page and button are in `nebulae_banks.txt` on the stick).

## Panel map
```
            [ speed ]            speed   = RATE  1/2x .. 2x
 start                  size               (a clock: ratios)
                                 start   = RHO  playhead turns
 density    [ pitch ]  overlap   size    = DELTA  playhead jumps
                                 density = NOTES  which sound
       blend     window          overlap = VARY  each pass
                                 window  = VOICE  pluck .. wave
                                 blend   = SPACE
                                 pitch   = INPUT, then TRANSPOSE

 [record]  [file]    [source]  [reset]   [freeze]
  REC       UNDO      WALKER    RESTART   LOOP
  (on/off)  (hold:    (on/off)  (or       (on/off)
            clear)              clock)
```

## Controls
| Control | Does |
|---|---|
| **Pitch** + 1 V/oct | While Record is lit: the **input** (the jack and the encoder together). Afterwards: **transposes** the phrase, from where Pitch was when the take ended (a sequencer still patched in keeps transposing it) |
| **Speed** | Playback rate: half speed on the left, as played at noon, double on the right. With a clock on Reset the take is locked to it, and Speed picks a ratio instead (÷8 … ×8, ×1 at noon). It is also the walker's tempo (Source) |
| **Start** | **Rho**: the playhead's direction. It does nothing until you move it (about 3 % of its travel) after a take; then left = back and forth, right = straight on |
| **Size** | **Delta**: the playhead's jumps (also only once moved): left = note by note, right = skipping about |
| **Density** | Which notes sound. Each note keeps its own die, so the same notes drop out as you turn it down; the top adds quick repeats |
| **Overlap** | **Variation**, pass by pass: some passes play reversed, rotated or upside down, some notes move. It never changes the take: turn it back and the phrase is exactly as you played it |
| **Window** | The voice: **Pluck**, **Mallet**, **Bell**, **Reed**, **West**, **Wave** (contour's), darker to brighter inside each |
| **Blend** | The space: dry to a room |

| Button / jack | Does | LED |
|---|---|---|
| **Record** (button or gate) | Press to start recording, press again to stop. With a clock on Reset both snap to the nearest pulse, so the take is a whole number of beats. If a take is looping, the new one starts at its next top (play along, then let go). A recording stops itself at 60 s | on = recording |
| **Freeze** (button or gate) | **Loop**: lit = the take loops; off = it plays once per Reset (or once per its length of a clock), then waits | on = looping |
| **Reset** (button or gate) | **Restart** from the top. A steady clock (three pulses in step) locks the take: it restarts every N pulses, N = its length in beats, and stretches with the tempo. Any other pulse (a lone trigger, a pause first) restarts it at once | flashes |
| **File** | Press: **undo**: swap to the previous take (and back). Hold 1 s: **clear**: silence (and a press brings the cleared take back) | — |
| **Source** | **Walker**: lit = Record captures contour's walker instead of Pitch, a note per beat of Speed's tempo (or of the clock); while it records, Start and Size are its Rho and Delta | on = walker |
| **Pulse** out | A 10 ms gate at each note, or at the take's top, or both (alt Blend) | — |

## How a take becomes notes
A new note starts wherever the pitch comes to rest (holds still about 25 ms) at least a quarter tone from the last
one, at the moment it arrived. So a stepped sequence records note for note, with its own timing; a glide records
the places it rests, not every step on the way; and a held note is one note however long it lasts. The take is as
long as you recorded (rests at the end included). The firmware ignores Pitch movements smaller than about a third
of a semitone once Pitch has settled, so very slow, shallow drifts come through as small steps.

## Alt layer (hold Source)
| Control | Does | Default |
|---|---|---|
| alt **Start** | Scale, 13 zones: major, minor, dorian, mixolydian, lydian, phrygian, harmonic minor, major pentatonic, minor pentatonic, whole tone, diminished, chromatic, **unquantised** (exactly as played) | unquantised |
| alt **Size** | Interval stretch: ½× (left) to 2× (right) round the first note | as played |
| alt **Density** | Note length, as a share of each note's own length (legato above about 4/5: Reed, West and Wave tie) | about half |
| alt **Overlap** | **Trim**: play only the first part of the take, down to one note (the take is kept whole) | all of it |
| alt **Window** | Harmony (as contour: weighting, then modal / fifths / Neo-Riemannian moves at each top) | a little weighting |
| alt **Blend** | Pulse: notes / the take's top / both | notes |
| alt **Pitch** | Fine tune, up to +1 semitone | in tune |

## Quick start
1. Load `mimic`. It's silent: nothing has been recorded.
2. Patch a sequencer's CV into **Pitch** (or turn the Pitch encoder). Press **Record**, play, press **Record**
   again.
3. Press **Freeze** so it loops (or leave it off and send triggers to **Reset**).
4. Change **Window** and **Blend**; turn **Speed** for half or double time.
5. Move **Start** or **Size** a little: the playhead starts to wander through the notes. Turn **Overlap** for
   passes that change.
6. Hold Source and choose a scale on **alt Start** to bend it into a mode; **alt Size** to stretch it.
7. Record another take; **File** swaps back to the one before.

## Some settings
| Scene | How |
|---|---|
| A sequencer line, rewritten | Record 8 steps of a sequencer, Freeze on, Start a hair left, Overlap 10 o'clock |
| Struck phrases | Freeze off, a slow trigger or a drum's gate into Reset, Bell |
| Half-time echo of your line | Speed at the left click, alt Density right (legato), Reed |
| A gesture into a melody | Record a slow LFO or a hand on the Pitch encoder, alt Start = minor pentatonic |
| A phrase without a sequencer | Source lit, Start right, Size 10 o'clock, Record for a few seconds |

## Notes
- The take is stored as notes with their own times, before any scale: changing the scale, the stretch, the voice or
  the transposition never changes it, and turning Overlap, Start and Size back gets the take exactly.
- Two takes are kept: the current one and the one before (or the one you cleared).
- Freeze off with a steady clock: the take plays once per N pulses, so it behaves like a loop.
