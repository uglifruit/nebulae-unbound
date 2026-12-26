# morph
Spectral morphing: your sound (A, left input) melts into a file from the stick (B), partial by partial.

set: speed=rclick start=min size=max density=max pitch=click overlap=min blend=min window=min
labels: record=GRAB A file=NEXT FILE source=B = RIGHT IN reset=B START freeze=HOLD A

## Patch
| Jack | Patch |
|---|---|
| In L | Sound A: a voice, a synth, anything you play |
| In R | Optional: sound B instead of a file (light Source) |
| Out L / R | Your mixer |

## First moves
1. Put a few pads, voices or textures on the stick, load it and play into the left input.
2. Turn **Blend** slowly clockwise: your sound turns into the file.
3. Bring **Overlap** up: your notes now play with the file's colour (a voice in A and a pad as B works well).
4. Press **Freeze** on a chord in A and sweep Blend: the frozen chord morphs against the moving file.
5. Press **Record** and play something else: the morph is now between you and your own past.

## What to expect
With Blend fully anticlockwise you hear only A; at noon, a blend of both spectra (not a crossfade); fully
clockwise, only B. **File** steps to the next file; **Speed** sets how fast B plays (noon = frozen).
