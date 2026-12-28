# sc_hindsight
It always records the last 30 minutes of the input: Start (or the Pitch encoder) takes you back, Blend mixes past and present.

set: speed=between start=min size=max density=min pitch=turn overlap=min blend=noon window=noon

## Patch
| Jack | Patch |
|---|---|
| In L / R | What you play (a voice, a mixer send) |
| Out L / R | Your mixer |
| Reset | Optional: a clock (keeps a loop in time) |
| Pitch (1 V/oct) | Optional: a CV to transpose the past |

## First moves
1. Load it (firmware uf2_18, the runtime with Hindsight) and play: it passes through and the tape fills.
2. After a minute or two, turn **Start** to 10 o'clock: you hear yourself 12 seconds ago, with what you play now.
3. Turn **Pitch** to nudge the playhead (it scrubs); **Reset** = back to now.
4. **Record** at the start of a moment you like and again at its end: it loops. **Size** down for stutters.
5. **File** saves the loop to the stick (`hindsight/`); **Record** again lets it go.

## What to expect
Your own playing coming back to you from seconds or minutes ago, alongside what you play now.
