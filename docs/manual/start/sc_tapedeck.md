# sc_tapedeck
A tape machine for your input: drive, wow, flutter, age, stop and start, and a tape loop that wears away.

set: speed=10 start=10 size=10 density=10 pitch=click overlap=min blend=min window=10
lit: freeze

## Patch
| Jack | Patch |
|---|---|
| In L / R | The sound to put on tape |
| Out L / R | Your mixer |
| Reset | Optional: a clock, for glitches in time |

## First moves
1. Load it, wait for SuperCollider (5 to 10 s), press **Freeze**: the tape runs.
2. Play into it. Turn **Start**, **Size**, **Density** and **Window**; **File** picks another machine.
3. Press **Freeze**: the sound winds down; again, it winds back up. **Speed** sets how slowly.
4. Press **Record**, play a phrase, press **Record** again: a tape loop. Turn **Blend** towards the loop.
5. Turn **Overlap** up and the loop wears away pass by pass; **Pitch** slows or speeds it.

## What to expect
Your input with a gentle tape character. Freeze is the motor: if it's silent, check Freeze is lit.
