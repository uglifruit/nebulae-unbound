# sc_turntable
A deck to scratch: your files (or a dubplate cut from your input) on a platter with a motor, a hand and a mixer.

set: speed=noon start=noon size=10 density=min pitch=click overlap=9 blend=max window=noon
lit: freeze

## Patch
| Jack | Patch |
|---|---|
| Out L / R | Your mixer |
| Reset | Optional: a clock, for scratch patterns in time |
| Start | Optional: CV as the hand on the record |
| In L / R | Optional: a sound to cut a dubplate from (Record) |

## First moves
1. Put a few tracks or breaks in a `records` folder on the stick (firmware uf2_12 or later).
2. Load it, wait for SuperCollider (5 to 10 s), press **Freeze**: the deck spins up.
3. Turn **Start** back and forth: you're scratching. Stop, and the record runs on.
4. Patch a clock into **Reset** and turn **Speed** to pick a scratch: baby, chirp, transformer.
5. **Density** locks a short groove; **Source** drops the needle back to its start; **Freeze** again = the slowdown.

## What to expect
The first record playing at normal speed once the motor is up; turn Size clockwise for a long, sagging belt.
