# vocoder
A 20-band vocoder: your voice (or drums) shapes an internal supersaw chord, or a synth on the right input.

set: speed=between start=min size=noon density=10 pitch=click overlap=10 blend=max window=10

## Patch
| Jack | Patch |
|---|---|
| In L | A voice, a mic preamp or a drum loop (the modulator) |
| In R | Optional: a synth as the carrier (light Source) |
| Pitch (1 V/oct) | Optional: a sequencer, to play the chord |
| Out L / R | Your mixer |

## First moves
1. Patch a voice into the **left** input, load it, set the knobs as drawn.
2. Talk or sing: the internal chord speaks. **Start** picks the chord shape, **Pitch** plays it, **Density** widens
   the supersaw.
3. Press **Freeze** on a vowel and play chords on it.
4. Turn **Speed** past a click to shift the formants; **Size** fully clockwise for a sharper robot.
5. Press **Record** (Track) and sing: the chord follows your pitch. Or light **Source** and patch a synth into the
   right input.

## What to expect
Silence while there's no sound on the left input: the chord only speaks when the modulator does. Blend back
towards anticlockwise mixes your dry voice in.
