# chop
A tape chopper: it plays a WAV or a grab like a tape and chops it in time with your clock, 1 to 32 slices a bar.

set: speed=3 start=min size=max density=max pitch=click overlap=min blend=max window=min

## Patch
| Jack | Patch |
|---|---|
| Reset | A clock, one pulse per beat (or nothing: a WAV sets its own tempo) |
| In L / R | Drums to grab (or press File for a WAV from the stick instead) |
| Out L / R | Your mixer |

## First moves
1. Load it with a drum loop WAV on the stick, set the knobs as drawn, press **File**. From the next bar it plays
   the WAV straight, as 16 beats at its own tempo.
2. Turn **Start** up: slices jump around the loop, near ones first, then anywhere. Like a pattern? Press **Freeze**.
3. Turn **Speed** for bigger or smaller chunks (1 to 32 a bar). Add **Overlap** for rolls, **Window** for
   reversed slices; pull **Density** and **Size** down for space.
4. Patch a clock into **Reset**: the tape runs at its own speed and the clock chops it. **Source** sends the tape
   back to its start on the next beat.
5. Or patch drums into the inputs and press **Record** just before a bar to chop those instead.

## What to expect
Turned all the way down, chop plays the tape exactly as it is. Blend fades from the WAV itself to its chopped
version; dropped slices and stab tails let the original through (alt Pitch makes them silent). On a Pi 3, name
the WAVs 1.wav, 2.wav … 32.wav.
