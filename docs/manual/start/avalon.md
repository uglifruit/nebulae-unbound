# AVALON
Ian Hoogeboom's morphing wavetable oscillator: 64 waves on an 8 × 8 grid, morphed in X, Y and a line Z.

set: speed=min start=min size=noon density=min pitch=click overlap=min blend=min window=min

## Patch
| Jack | Patch |
|---|---|
| Out L | The XY wave |
| Out R | The Z wave |
| Pitch (1 V/oct) | Optional: a sequencer's CV |
| Start, Density | Optional: slow LFOs, to morph across the grid |

## First moves
1. Put `avalon.wav` (and any WaveEdit banks) on the stick, load it, set the knobs as drawn: a sine on Out L.
2. Turn **Start** and **Density** to morph across the grid; **Speed** and **Size** for Out R.
3. Raise **Overlap** for the octaves, then **Window** (or press **Freeze**) to detune them.
4. **File** steps to the next bank; **Blend** mixes XY and Z.

## What to expect
A steady tone (it has no envelope: use a VCA to play notes). Morphing is smooth; patch slow CV into Start and
Density for a sound that never sits still.
