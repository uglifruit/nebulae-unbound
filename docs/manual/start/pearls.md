# pearls
Mutable Instruments Beads, ported by XponentOneAudio: a granular processor that's always recording its input.

set: speed=min start=10 size=noon density=1 pitch=click overlap=8 blend=noon window=noon
labels: speed=REVERB start=TIME size=SIZE density=DENSITY overlap=FEEDBACK blend=DRY/WET window=SHAPE pitch=PITCH record=TAP TEMPO file=QUALITY source=WAVETABLE reset=SEED freeze=FREEZE

## Patch
| Jack | Patch |
|---|---|
| In L / R | The sound to granulate |
| Out L / R | Your mixer |
| Reset | Optional: triggers or a clock (each plays a grain) |
| Pulse out | Optional: a gate per grain |

## First moves
1. Patch audio in and load it. The File light blinks slowly for a few seconds while it measures the input level.
2. **Density** a little clockwise: random grains. A little anticlockwise: a steady stream. Noon = no grains.
3. Turn **Start** (how far back), **Size** (short clicks to long smears; left of 11 o'clock = reversed), **Window**.
4. Press **Freeze**, then play with **Pitch** and **Start** on the frozen buffer.
5. **Size** fully clockwise for the delay; tap **Reset** to set its time.

## What to expect
Your sound half dry, with sparse random grains of the last few seconds scattered behind it. Speed adds reverb
clockwise from the left; **File** steps through four tape and digital qualities.
