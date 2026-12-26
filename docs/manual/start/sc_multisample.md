# sc_multisample
Your sample sets, played: one folder per instrument, a gate on Reset plays a note at Pitch, up to eight at once.

set: speed=noon start=min size=10 density=2 pitch=click overlap=min blend=10 window=noon

## Patch
| Jack | Patch |
|---|---|
| Reset | Gates from a sequencer (each plays a note) |
| Pitch (1 V/oct) | A sequencer's CV (C3 at the click) |
| Density | Optional: an envelope or random CV, so every note has its own dynamic |
| Out L / R | Your mixer |

## First moves
1. Copy the `samples` folder to the stick (firmware uf2_15 or later, uf2_16 for held notes), load it and wait for
   SuperCollider (a little longer the first time, while the samples copy over).
2. Press **Reset**: a clarinet C3. Patch the sequencer's CV and gate: a melody.
3. Turn **Density** down and up: soft, breathy notes to loud, bright ones.
4. **Size** for a longer release, **Blend** for a room, **Freeze** holds everything you play.
5. **File** steps to the next instrument (hold it to go back). **Record** samples your own sound on the spot.

## What to expect
Silence until a gate; then real clarinet notes that follow Pitch.
