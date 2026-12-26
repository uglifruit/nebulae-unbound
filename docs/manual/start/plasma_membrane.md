# Plasma Membrane
Eli Pechman's phase-modulation voice: two banks of harmonics modulate a fundamental, scanned by Speed.

set: speed=10 start=noon size=noon density=noon pitch=click overlap=noon blend=10 window=10
labels: start=BANK 1 RATIO num density=BANK 1 RATIO den size=BANK 2 RATIO num overlap=BANK 2 RATIO den

## Patch
| Jack | Patch |
|---|---|
| Out L | The fundamental |
| Out R | The harmonics mix |
| In L | Optional: a phase-modulation source |
| In R | Optional: a sync signal |
| Pitch (1 V/oct) | Optional: a sequencer's CV |

## First moves
1. Load it and listen to both outputs (it sounds at once; it has no envelope).
2. Turn **Speed** through its left half and play with **Start**, **Density** and **Blend** (bank 1).
3. Then the right half of Speed with **Size**, **Overlap** and **Window** (bank 2).
4. Press **File** or **Reset** to rotate the harmonics; **Source** changes the wave.
5. If it sounds odd, hold Source and set alt **Blend** and alt **Window** to noon (their effect off).

## What to expect
A steady, buzzing tone that follows Pitch, its colour moving as Speed scans the harmonics. The Speed lights show
which bank you're in.
