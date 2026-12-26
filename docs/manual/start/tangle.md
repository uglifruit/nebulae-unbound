# tangle
Two oscillators tangled through a shift register (a Benjolin-style chaos synth), wandering between tones, rhythms and chaos.

set: speed=noon start=10 size=11 density=9 pitch=click overlap=noon blend=10 window=noon

## Patch
| Jack | Patch |
|---|---|
| Out L / R | Your mixer |
| Pulse out | Optional: the register's bit as a gate, into a drum |
| Reset | Optional: a clock, to step the register in time |
| Pitch (1 V/oct) | Optional: OSC1's pitch |

## First moves
1. Load it: Classic mode, a mid cutoff, some resonance, a little register movement.
2. Turn **Speed** anticlockwise for slow stepped patterns, clockwise for buzzing chaos.
3. Raise **Start** and **Density**: the register moves the oscillators and the patterns evolve.
4. Hear a pattern you like? Press **Freeze** to lock it. **Size** sets its length; patch the Pulse out to a drum.
5. Raise **Blend** and **Overlap**: the register plays the filter as a sequence. **File** steps through the modes.

## What to expect
A buzzing, slowly shifting tone straight away. Small moves of Start and Density can tip it from a steady pattern
into chaos, which is the point.
