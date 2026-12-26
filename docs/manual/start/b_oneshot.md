# b_oneshot
Qu-Bit's four-voice sample player: four buttons or gates fire four files from the stick.

set: speed=- start=noon size=noon density=noon pitch=click overlap=noon blend=min window=-

## Patch
| Jack | Patch |
|---|---|
| Record, File, Reset, Freeze | Optional: four gates from a drum sequencer (one voice each) |
| Out L / R | Your mixer |

## First moves
1. Put four short sounds (kick, snare, hat, clap) first in name order on the stick, and load it.
2. Press **Record**, **File**, **Reset** and **Freeze**: one sound each.
3. Patch your sequencer's gates into those jacks.
4. Tune each voice with its knob (noon = as recorded, ±3 octaves); **Pitch** tunes them all.
5. **Blend** slides the four voices along the stick's files; **Source** stops everything.

## What to expect
Silence until a button or gate fires a voice; each plays its file once, and a new trigger restarts it. It doesn't
use the inputs.
