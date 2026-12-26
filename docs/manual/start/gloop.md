# gloop (Echo on the stick)
A four-head looper: record a loop, then play it with up to four heads at their own speeds, places and pitches.

set: speed=rclick start=min size=max density=min pitch=click overlap=noon blend=noon window=9
labels: speed=RATE start=POSITION size=SIZE density=JITTER window=CROSSFADE pitch=TRANSPOSE ALL

## Patch
| Jack | Patch |
|---|---|
| In L / R | The sound to loop (mono into In L) |
| Pitch (1 V/oct) | Optional: a sequencer, to transpose every head |
| Out L / R | Your mixer |

## First moves
1. Load it, set the knobs as drawn. Press **Record**, play, press **Record** again: the loop plays on head 1.
2. Turn **Blend** fully clockwise to hear only the loop.
3. Tap **Source** (head 2). Hold Source and raise **Size** (head 2's volume), let go, then turn **Speed** a little
   clockwise and **Size** down: a shorter, faster slice against head 1.
4. Tap **Freeze** too (both lit = head 4). Hold Source: **Overlap** up (its volume), **Pitch** down an octave.
5. **Reset** brings every head back into sync; hold Source + **Record** clears the loop.

## What to expect
At first, your loop on head 1 at normal speed, mixed with the input. Source and Freeze choose which
head the knobs move (none lit = head 1); each head keeps its settings when you move on, so the loop builds into
canons and phasing layers.
