# sc_snap
Pull any sound onto a scale: every pitched partial of the input snaps to a scale or chord, drums pass as they are.

set: speed=noon start=min size=9 density=max pitch=click overlap=10 blend=max window=9

## Patch
| Jack | Patch |
|---|---|
| In L / R | A melody, a pad, a chord or a whole mix |
| Pitch (1 V/oct) | Optional: a sequencer, to move the key (C at the click) |
| Out L / R | Your mixer |

## First moves
1. Make sure the stick's `sc_runtime.tgz` is the one with SpecSnap. Patch a sound in, load it, wait for
   SuperCollider (5 to 10 s).
2. With **Density** fully clockwise and **Start** on major, everything lands on C major. Turn **Pitch** for another
   key.
3. Try a slow pitch sweep from a VCO: it becomes a staircase. **Start** for a pentatonic or a chord, **Speed** for
   the modes.
4. **Size** up for slides between notes; **Window** up to leave the bass alone; **Overlap** up on drums.
5. **Freeze** holds the chord; hold **File** to hear the dry input.

## What to expect
Your sound, fully wet, hard-quantised onto C major. Turn Density down for gentle tuning instead.
