# ReconetC!
Radek Rudnicki's generative dual sample slicer: two slicers cut up six samples, through two reverbs.

set: speed=noon start=9 size=2 density=noon pitch=click overlap=2 blend=noon window=10
labels: speed=SLICER 1 PITCH pitch=SLICER 2 PITCH

## Patch
| Jack | Patch |
|---|---|
| Out L / R | Your mixer |
| Reset | Optional: restart (or an external clock, see the guide's alt Record) |

## First moves
1. Put the six samples on the stick first: `Atmos`, `Kick`, `Piano1`, `Piano2`, `SnareCrickets`, `Stabs` (.wav).
2. Load it: slices start playing on the internal clock.
3. Turn **Start** through its zones for the four algorithms (the last zone = free loops); **Density** for the tempo.
4. **Blend** sets how often it slices, **Window** how often it repeats.
5. **Speed** and **Pitch** re-pitch the two slicers; **Size** and **Overlap** are their volumes.

## What to expect
It plays by itself as soon as it loads: chopped piano, stabs and drums in a reverb, rearranged every bar. Without
the six samples it stays silent.
