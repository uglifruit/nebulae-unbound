# scan
Scanned synthesis: a struck string of 64 masses read as a waveform, so the tone changes as it rings.

set: speed=between start=10 size=11 density=noon pitch=click overlap=10 blend=max window=11
labels: density=STIFFNESS

## Patch
| Jack | Patch |
|---|---|
| Reset | Optional: gates or a clock (each strikes the string) |
| Pitch (1 V/oct) | Optional: a sequencer's CV |
| In L / R | Optional: audio to drive the string (light Source) |
| Out L / R | Your mixer |

## First moves
1. Load it and press **Reset**: a note at C3 that changes colour as it dies away.
2. Turn **Window** anticlockwise for a long ring and strike again. **Density** and **Size** change the material,
   **Start** where you hit.
3. Patch a clock into Reset and a sequence into Pitch. **File** picks another strike shape.
4. Press **Record** to bow: a sustained, slowly shifting drone.
5. Press **Freeze** on a moment you like: that waveform stays as a steady tone.

## What to expect
Silence until a strike (or Record's bow). Each strike rings and dies away, its tone moving as it
goes; Speed past a click adds a second voice.
