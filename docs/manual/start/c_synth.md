# c_synth
Qu-Bit's simple synth voice: two oscillators, a sub and a ladder filter (always sounding).

set: speed=- start=- size=- density=1 pitch=click overlap=10 blend=noon window=9

## Patch
| Jack | Patch |
|---|---|
| Pitch (1 V/oct) | Optional: a sequencer's or keyboard's CV |
| Out L / R | A VCA (it has no envelope), then your mixer |

## First moves
1. Load it: a tone straight away, about 640 Hz with Pitch at its click.
2. **Density** opens and closes the filter, **Overlap** adds resonance.
3. **Blend** goes from square to saw; **Window** adds a sine an octave down.
4. Patch the output through a VCA with an envelope to play notes.

## What to expect
A steady, mono drone that follows Pitch. The buttons and the alt layer do nothing (Qu-Bit marks it as a work in
progress).
