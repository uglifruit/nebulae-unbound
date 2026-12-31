# granular_alpha_plus
Granular Looper Plus with Size as a share of the file: Start scans a piece of fixed length through it.

set: speed=rclick start=min size=noon density=noon pitch=click overlap=noon blend=min window=min
labels: window=FILE size=PIECE

## Patch
| Jack | Patch |
|---|---|
| Out L / R | Your mixer |
| EOL | Optional: another module's clock or reset (one pulse per loop) |
| Reset | Optional: a steady clock (the piece stretches to whole beats) |
| Window CV | Optional: a stepped CV to choose files |

## First moves
1. Put a few `.wav` files on the stick and load it. Turn **Window**: each part of its travel is a file.
2. Turn **Start**: half the file (Size at noon) slides from the first half to the second; the EOL pulse doesn't
   move.
3. Turn **Size**: fully clockwise = the whole file, lower = a shorter piece.
4. Turn **Speed** past the click: the same piece plays faster, at the same pitch.
5. Patch a clock into **Reset**: after three pulses the piece stretches to whole beats.

## What to expect
The first half of the first file looping clean. Hold File and press Reset to unlock from a clock.
