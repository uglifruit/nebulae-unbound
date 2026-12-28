# sc_clockwork
Two clockwork mechanisms you wind by hand: Speed winds A (left), Pitch winds B (right), and they run down on their own.

set: speed=turn start=noon size=1 density=10 pitch=turn overlap=min blend=9 window=11

## Patch
| Jack | Patch |
|---|---|
| Out L / R | Your mixer |
| Record | Optional: a slow clock (each gate winds A) |
| File | Optional: a slow clock (each gate winds B) |
| Pitch (1 V/oct) | Optional: a CV to transpose it |

## First moves
1. Load it (firmware uf2_18) and wait for SuperCollider: the music box plays, a little wound.
2. Wind A with **Speed** and B with **Pitch**, clockwise, a couple of turns each.
3. **Density** for more pins; **Size** away from **Start** and the cylinders drift apart.
4. **Overlap** up couples them: they pull into step.
5. **File** for the next machine (clock tower, broken clock, birds, tin automaton, flywheel, clocks,
   clatter); hold it for another
   note set; **Record** for new patterns.

## What to expect
A music box that runs down within a minute or so, then waits for you to wind it.
