# resonator
Exciter → resonator → delay: four struck notes ring like strings, tubes or bars, into a dark stereo echo.

set: speed=11 start=10 size=noon density=min pitch=click overlap=10 blend=min window=noon
labels: speed=DELAY TIME start=EXCITER size=DECAY density=ENVELOPE pitch=NEXT NOTE overlap=FEEDBACK blend=DELAY MIX window=DAMPING record=INVERT file=V/OCT MODE source=AUDIO IN reset=STRIKE freeze=HOLD

## Patch
| Jack | Patch |
|---|---|
| Reset | Gates or triggers (each strikes a note) |
| Pitch (1 V/oct) | Optional: a sequencer's CV (the note of the next strike) |
| In L / R | Optional: drums or any sound, with Source lit, to ring through the notes |
| Out L / R | Your mixer |

## First moves
1. Load it, set the knobs as drawn and press **Reset**: a plucked string at C4.
2. Sweep **Window** (muted → bright) and **Start** (hammered → noisy breath).
3. Turn **Density** clockwise and strike again: a bowed swell.
4. Patch a sequencer (CV → Pitch, gate → Reset); bring in **Blend** and **Overlap** for the delay, **Speed** for its
   time. Up to four notes ring together.
5. Light **Source** and feed it drums: every hit rings through the last four notes you struck.

## What to expect
Silence until you strike. Each note keeps the pitch it was struck at and rings for about a second at these settings;
a fifth strike replaces the oldest. Record inverts the tone (hollow, clarinet-like); Freeze holds the chord.
