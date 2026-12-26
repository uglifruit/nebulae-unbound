# sc_west
A west-coast voice: a complex oscillator, a wavefolder and a low-pass gate that rings like a struck bar.

set: speed=noon start=min size=10 density=10 pitch=click overlap=10 blend=noon window=min

## Patch
| Jack | Patch |
|---|---|
| Reset | Gates from a sequencer (each one strikes) |
| Pitch (1 V/oct) | Optional: a sequencer's CV (C3 at the click) |
| In L / R | Optional: a drum loop or any sound, through the folder and gate (light Source) |
| Out L / R | Your mixer |

## First moves
1. Load it and wait for SuperCollider (5 to 10 s). It's silent until struck.
2. Press **Reset**: a short, bright ping on C3. Turn **Overlap** up for a longer ring.
3. **Density** for folds, **Size** for FM; **Start** picks the FM ratio (try 3/2 or 7/2 for bells).
4. Patch a sequencer into **Pitch** and its gate into **Reset**. **Speed** right of centre for glide.
5. Press **Freeze** for a drone and sweep **Density** and **Window**.

## What to expect
Short, woody pings that darken as they die. Record lit makes it strike itself.
