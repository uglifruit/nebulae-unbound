# sc_drift
A drone pad: five detuned voices on a morphing oscillator, through a resonant filter that drifts on its own.

set: speed=10 start=min size=10 density=noon pitch=click overlap=10 blend=2 window=10

## Patch
| Jack | Patch |
|---|---|
| Out L / R | Your mixer |
| Pitch (1 V/oct) | Optional: the note (C4 at the click) |

## First moves
1. Load it and wait for SuperCollider to start (5 to 10 s): a pad at once.
2. **Start** goes from saw through pulse to sine; **Density** opens the filter, **Window** adds resonance.
3. **Overlap** deepens the drift, **Speed** makes it faster.
4. Light **Source** for a chord, **Freeze** for a sub octave; **Reset** swells it.

## What to expect
A warm, slowly moving saw pad on C4. Start fully clockwise, Density low and Freeze lit give a deep sine drone.
