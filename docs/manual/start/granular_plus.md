# granular_plus
The factory granular looper with a fixed loop time, files on the Window knob and clock sync on Reset.

set: speed=rclick start=min size=noon density=noon pitch=click overlap=noon blend=min window=min
labels: window=FILE size=LOOP

## Patch
| Jack | Patch |
|---|---|
| Out L / R | Your mixer |
| EOL | Optional: another module's clock or reset (one pulse per loop) |
| Reset | Optional: a steady clock (locks the loop to beats) |
| Window CV | Optional: a stepped CV to choose files |

## First moves
1. Put a few `.wav` files on the stick and load it. Turn **Window**: each part of its travel is a file.
2. Turn **Start**: the same loop length plays from different parts of the file; the EOL pulse doesn't move.
3. Turn **Speed** towards noon: the playhead slows inside the loop, the loop itself doesn't.
4. Patch a clock into **Reset**: after three pulses **Size** counts beats (1/16 to 16).
5. Light **File**, turn **Blend** up: the grains fall on the beat; **Density** = how many per beat.

## What to expect
The first file looping clean, about 0.3 s long. Hold File and press Reset to unlock from a clock.
