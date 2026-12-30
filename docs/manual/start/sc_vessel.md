# sc_vessel
Two air chambers you pump with the encoders, feeding a reed, a flue pipe, a free reed, a whistle and a squealer.

set: speed=turn start=noon size=min density=noon pitch=turn overlap=min blend=10 window=noon
lit:

## Patch
| Jack | Patch |
|---|---|
| Out L / R | Your mixer |
| Speed | Optional: a CV works both chambers (+ pumps, - vents; firmware uf2_20) |
| Pitch | Optional: 1 V/oct (tunes every voice, never pumps) |
| Record / File / Freeze / Source / Reset | Optional: a valve open while the gate is high |

## First moves
1. Load it: silence until you pump. Turn **Speed** clockwise steadily: the reed speaks after a second or two. Stop:
   it holds, slowly sagging.
2. Turn **Pitch** clockwise: chamber B's free reed joins in. Pump harder and they push.
3. Tap **File** while pumping A: the flue opens on the same air and the reed gives way. Flick **Speed** back: empty.
4. **Window** down, **Density** down, pump hard: the safety valve chatters. Tap **Reset** for the squealer.

## What to expect
Reeds, pipes and whistles that speak, overblow, stutter and starve each other as you pump and let the air out.
