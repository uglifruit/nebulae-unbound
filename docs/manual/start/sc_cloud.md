# sc_cloud
Granular clouds from the input: a 4-second buffer always recording, read back as pitched, scattered grains.

set: speed=noon start=10 size=9 density=noon pitch=click overlap=1 blend=max window=10

## Patch
| Jack | Patch |
|---|---|
| In L / R | A melody, a voice, any sound |
| Pitch (1 V/oct) | Optional: transposes the grains |
| Out L / R | Your mixer |

## First moves
1. Patch a sound in, load it and wait for SuperCollider to start (5 to 10 s).
2. Play: a cloud of short grains from the last moments of your sound.
3. Press **Freeze** to hold the buffer, then play with **Start** and **Pitch**.
4. **Speed** off centre scatters the grain pitches; **Window** scatters their positions; **Source** reverses them.

## What to expect
A shimmering cloud trailing just behind what you play, fully wet. It needs input: silent without it unless Freeze
holds something.
