# glitch
A clocked beat-repeater and breakbeat slicer: it ratchets, reverses and scrambles the beat you send it.

set: speed=between start=min size=min density=min pitch=click overlap=min blend=max window=min
labels: pitch=TRANSPOSE
lit: record

## Patch
| Jack | Patch |
|---|---|
| Reset | A clock, one pulse per beat |
| In L / R | Drums or a loop (mono into In L) |
| Pitch (1 V/oct) | Optional: a sequencer, to play the repeats as a melody |
| Out L / R | Your mixer |

## First moves
1. Patch the clock and the audio, load it, set the knobs as drawn, then press **Record** (Force): every beat
   repeats the one before.
2. Turn **Size** up through its zones for ÷2, ÷3, ÷4, ÷6 ratchets.
3. Press **Record** again (off) and raise **Density**: random glitches and reverses.
4. Bring up **Window** and **Overlap** for lo-fi crunch.
5. Tap **Source** for Stutter mode, Size fully clockwise, Record on: the beat is sliced and shuffled. **Freeze** holds
   a moment to keep chopping.

## What to expect
With Record on, a stuck, repeating beat locked to your clock. With Record off and Density low, the dry signal
passes and glitches drop in now and then. No clock? Tap Reset twice to set a tempo by hand.
