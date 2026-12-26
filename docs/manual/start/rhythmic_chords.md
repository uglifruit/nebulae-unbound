# Rhythmic Chords
Qu-Bit's chord example: chords on V/oct, played as a rhythm, a pad, or both, on your clock.

set: speed=noon start=9 size=10 density=10 pitch=click overlap=10 blend=min window=min
labels: speed=CLOCK DIV / MULT

## Patch
| Jack | Patch |
|---|---|
| Reset | A clock |
| Pitch (1 V/oct) | Optional: a sequencer, for the root |
| Out L / R | Your mixer |

## First moves
1. Patch the clock into **Reset**, load it, set the knobs as drawn.
2. **Pitch** sets the root, **Overlap** the chord type.
3. **Blend** goes from rhythm to pad.
4. **Speed** divides or multiplies the clock; **Start** and **Size** shape each chord's attack and release.
5. **Record** swaps your clock for a random one.

## What to expect
A chord struck on every clock pulse. Turning Blend up blurs the rhythm into a held pad; **Window** adds glide
between chords as the root moves.
