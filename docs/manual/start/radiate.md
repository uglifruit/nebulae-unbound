# radiate
A stereo filter of four resonant peaks that can ring, sing a chord on their own, or be pinged like a bell.

set: speed=between start=noon size=noon density=max pitch=click overlap=10 blend=max window=min
labels: record=DIRTY file=SHAPE source=R IN = FM reset=PING freeze=HOLD ANIM

## Patch
| Jack | Patch |
|---|---|
| In L | The sound to filter (a synth, drums, noise) |
| In R | Optional: a second sound for FM (light Source) |
| Reset | Optional: gates, to ping the peaks |
| Pitch (1 V/oct) | Optional: a sequencer, to play the peaks as a chord |
| Out L / R | Your mixer (true stereo) |

## First moves
1. Load it with something in the left input: a stereo low-pass at about 1 kHz with four soft peaks.
2. Turn **Size** up for sharper peaks, **Start** to spread them, **Window** for band-pass, high-pass or "smile".
3. Press **File** for harmonic, octave or chord spacing; **Density** down for fewer peaks.
4. Turn **Speed** past a click to set it moving; **Freeze** holds the shape.
5. Turn **Size** fully up: a singing stereo chord on Pitch. Or gate **Reset** to ping it.

## What to expect
A filtered version of your input, resonant but not ringing yet. Near the top of Size the peaks ring by themselves
even with no input.
