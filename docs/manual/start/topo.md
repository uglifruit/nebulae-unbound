# topo
A clocked drum machine that writes its own patterns and plays them on its own drum synth.

set: speed=between start=min size=noon density=noon pitch=click overlap=min blend=min window=min

## Patch
| Jack | Patch |
|---|---|
| Reset | A clock, one pulse per 16th note (8 per second at 120 BPM) |
| Source | Optional: a once-per-bar trigger, so step 1 lands on your downbeat |
| Out L / R | Your mixer |

## First moves
1. Make sure **Freeze** is off and **Blend** fully anticlockwise (it remembers the last instrument's Blend).
2. Patch the clock: a four-on-the-floor house beat. (No clock? Tap **Reset** to step through it.)
3. **Density** strips the beat down or fills it in; **Start** walks the map from house to broken beats, **Size** from
   sparse to busy.
4. Press **Record** to mutate a few steps; a short **File** press goes back home. **Window** mutates by itself.
5. **Blend** goes from 808 through 909 to crunch.

## What to expect
An 808-style house beat (kick on every beat, clap and snare on 2 and 4, open hats off the beat) as soon as the clock
runs. Every knob position is a groove; Overlap adds random ghost notes that are never stored.
