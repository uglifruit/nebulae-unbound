# contour
A melodic contour engine: you set how the melody moves, it draws the line and fits it to a scale.

set: speed=noon start=1 size=10:30 density=2:30 pitch=click overlap=9 blend=min window=8

## Patch
| Jack | Patch |
|---|---|
| Out L / R | Your mixer |
| Reset | Optional: a clock (Speed then picks a ratio) |
| Pulse out | Optional: a gate per note of the main line |
| Pitch (1 V/oct) | Optional: transposes everything (C4 at the click) |

## First moves
1. Load it: a plucked melody wanders in C major.
2. Turn **Start** right for long runs, left for a zigzag; **Size** for bigger or smaller steps.
3. Hear something you like? Press **Freeze**: it loops. Other scales on alt **Start**, other voices on **Window**:
   still the same phrase.
4. Nudge **Start** or **Size** and the playhead wanders; **Overlap** adds variations, **Record** makes them stick,
   **File** brings the original back.
5. Turn **Blend** right for the counter-line and the bells.

## What to expect
A single plucked line in C major, never quite repeating until you press Freeze. Speed fully right turns it into an
oscillator.
