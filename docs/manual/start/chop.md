# chop
A slice sequencer: it cuts a loop at its hits and plays them back in a new order, in time with your clock.

set: speed=between start=min size=max density=max pitch=click overlap=min blend=max window=min

## Patch
| Jack | Patch |
|---|---|
| Reset | A clock, one pulse per beat |
| In L / R | A drum loop or drum machine (or press File for a WAV from the stick instead) |
| Out L / R | Your mixer |

## First moves
1. Patch the clock and the drums, load it, set the knobs as drawn.
2. Press **Record** just before a bar starts. One bar later chop plays the grab back: it sounds like the input.
3. Turn **Start** up: the hits swap around, a new pattern every cycle. Like one? Press **Freeze**.
4. Add **Overlap** for rolls, **Window** for reversed hits, **Speed** past a click for pitch jumps; pull **Density**
   and **Size** down for space.
5. No drums to hand? Press **File** to chop a loop from the stick (it runs at 120 BPM until a clock comes).

## What to expect
Turned all the way down, chop plays the loop exactly as it was. The rhythm of the loop always stays; only what
plays on each hit changes.
