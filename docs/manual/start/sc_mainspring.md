# sc_mainspring
A clockwork music box: your MIDI files are the pins, you wind the spring (or turn the crank) and shape the tines.

set: speed=turn start=noon size=noon density=min pitch=click overlap=noon blend=9 window=11
lit: source
labels: speed=TURN: WIND / CRANK

## Patch
| Jack | Patch |
|---|---|
| Out L / R | Your mixer |
| Pitch (1 V/oct) | Optional: a CV to transpose the box |
| Reset | Optional: a trigger to send it back to the start |

## First moves
1. Copy the `midi` folder to the stick (firmware uf2_17), load it and wait for SuperCollider: the waltz plays,
   the spring fully wound.
2. Sweep **Window** (wood to metal) and **Overlap** (plinks to long rings).
3. **File** for the chorale; turn **Size** either way to rake the chords into strums.
4. **Density** up for an old, worn mechanism; **Blend** brings in its noises.
5. Wind the spring with **Speed** when it slows down. **Record** twice = Crank: turn **Speed** yourself.

## What to expect
A music box at once; it stumbles to a stop when the spring runs out (a minute at 1x) unless you wind it.
