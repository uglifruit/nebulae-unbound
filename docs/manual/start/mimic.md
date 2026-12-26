# mimic
Record a phrase from Pitch, then loop it and reshape it.

set: speed=noon start=noon size=10 density=3:30 overlap=min window=8 blend=10 pitch=click
lit: freeze
labels: pitch=INPUT, then TRANSPOSE

## Patch
| Jack | Patch |
|---|---|
| Pitch (1 V/oct) | A sequencer's or keyboard's CV (or just turn the Pitch knob while recording) |
| Reset | Optional: a steady clock (locks the phrase to it) or triggers (restart it) |
| Out L / R | Your mixer |

## First moves
1. Load it: it's silent. Set the knobs as drawn and press **Freeze** (loop).
2. Start the sequencer, press **Record**, let it play a few bars, press **Record** again.
3. The phrase loops. Turn **Window** for the voice, **Blend** for the room, **Speed** for half or double time.
4. Nudge **Start** or **Size**: the playhead starts to wander. **Overlap** varies each pass.
5. Record a new take any time; **File** swaps back to the one before.

## What to expect
You hear the notes as you record them. Afterwards the line comes back exactly as played (its own timing, every note
where the pitch came to rest), as a plucked voice in a little room. With a clock on Reset the take starts and stops on
the beat and follows the tempo. Pitch now transposes the phrase; nothing you turn changes the take itself.
