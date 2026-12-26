# shimmer
A shimmer reverb: a big hall with a pitch shifter in its feedback, so the tail blooms into an octave-up halo.

set: speed=between start=9 size=noon density=min pitch=click overlap=10 blend=2 window=2
labels: blend=MIX start=PRE-DELAY size=DECAY density=SHIMMER overlap=MOD window=TONE pitch=VOICE A +12 speed=VOICE B (off) record=SWELL file=HOLD (held) source=PRE reset=CLEAR freeze=FREEZE

## Patch
| Jack | Patch |
|---|---|
| In L / R | The sound to process |
| Out L / R | Your mixer |
| Reset | Optional: gates, to cut the tail rhythmically |

## First moves
1. Load it and set the knobs as drawn (Speed between its clicks = the second voice off).
2. Play: a plain hall. Bring **Density** up towards noon: the octave-up halo blooms in behind each note.
3. Push **Size** past 3 o'clock and Density higher for an endless rising pad.
4. Speed past its left click (−12): octave up plus sub-octave, organ-like. Past the right click: a fourth, a fifth.
5. **Freeze** holds a chord to play over; **Reset** clears it.

## What to expect
At first, a lush plain reverb about 5 s long. The shimmer appears only as Density comes up; Record makes each new
note swell in like a volume pedal.
