# sc_acid
A generative acid bassline: 16 steps of notes, accents and slides through a squelchy filter, writing itself.

set: speed=noon start=10 size=1 density=noon pitch=click overlap=11 blend=min window=noon

## Patch
| Jack | Patch |
|---|---|
| Out L / R | Your mixer |
| Reset | Optional: a clock, to lock it to your rack |
| Pitch (1 V/oct) | Optional: transposes the line (C2 at the click) |

## First moves
1. Load it and wait for SuperCollider (5 to 10 s): a line is already playing at 120 BPM.
2. Turn **Start** (cutoff) and **Size** (resonance) together: that's the squelch. **Density** and **Overlap** shape
   each note's sweep; **Window** makes the accents bite.
3. Like the line? Press **Freeze** to lock it. Tap **File** for a new one; **Record** goes back.
4. Hold **File** a second for the same line in another scale.
5. **Blend** up for the distortion.

## What to expect
A rolling 16-step bassline that slowly changes until you lock it.
