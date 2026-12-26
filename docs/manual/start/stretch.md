# stretch
Extreme time-stretch and freeze: a file or what you just played, slowed up to 1000× without changing pitch.

set: speed=12:30 start=min size=noon density=min pitch=click overlap=min blend=max window=min
labels: size=REGION

## Patch
| Jack | Patch |
|---|---|
| In L / R | Optional: a sound to grab live (Record, then light Source) |
| Pitch (1 V/oct) | Optional: a sequencer, to play the frozen moment as notes |
| Out L / R | Your mixer |

## First moves
1. Put a few audio files on the stick (a voice, a chord, a field recording) and load it: it crawls through the
   first file.
2. Turn **Speed** towards noon: slower and slower until it freezes. **Start** scrubs to another moment.
3. Turn **Pitch**: the frozen moment becomes a note.
4. **Density** adds layers, **Window** smear, **Overlap** blur; hold Source and raise **Blend** for reverb.
5. Live: play into the inputs, press **Record**, light **Source**: what you just played is frozen in time.

## What to expect
A slow, breathing crawl through the file, a little right of noon on Speed. Exactly at noon it holds still; left of
noon it runs backwards. **File** steps to the next file.
