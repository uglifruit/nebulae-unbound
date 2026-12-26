# sc_pattern
A generative sequencer: lead, bell, bass and hat write and play their own music, mutating slowly.

set: speed=noon start=min size=noon density=noon pitch=click overlap=min blend=10 window=noon

## Patch
| Jack | Patch |
|---|---|
| Out L / R | Your mixer |
| Reset | Optional: a clock, in 16ths |
| Pitch (1 V/oct) | Optional: the key |

## First moves
1. Load it: after SuperCollider starts (5 to 10 s) it plays at 120 BPM.
2. Turn **Start** for another scale, **Pitch** for another key, **Density** for more notes.
3. Turn **Overlap** up a little: the tune develops cycle by cycle. Like it? Hold **File** 1 s to make it home, or
   press **Freeze** to lock it.
4. Patch a clock into **Reset**: it follows. Speed past the right click adds swing.
5. **Record** shakes it up; **File** brings it back.

## What to expect
A small, tuneful four-voice loop in a light reverb, repeating until you raise Overlap or press Record.
