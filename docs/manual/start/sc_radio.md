# sc_radio
A radio whose stations are your files: tune across a dial of static, fading and whistling stations.

set: speed=between start=min size=noon density=1 pitch=click overlap=10 blend=noon window=noon

## Patch
| Jack | Patch |
|---|---|
| Out L / R | Your mixer |
| Reset | Optional: a clock, to hop between stations in time |
| In L / R | Optional: live input as a station (light Source) |

## First moves
1. Put a few recordings in a `radio` folder on the stick (it needs firmware uf2_4 or later).
2. Load it and wait for SuperCollider (5 to 10 s); the stations join the dial as they load.
3. Turn **Start** slowly across the dial: static, a station swimming into tune, static again. **Size** fine-tunes.
4. **Window** changes the band (AM, FM, shortwave); **Density** down for a weak signal; **Overlap** for fading.
5. **File** seeks to the next station; **Freeze** on a good moment makes a stuck loop.

## What to expect
Static at the left end of the dial, then your files as stations, each still playing while you're tuned away.
