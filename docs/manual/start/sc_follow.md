# sc_follow
It listens and plays along: tracks your melody, finds the key and adds a harmony, held or arpeggiated.

set: speed=between start=min size=10 density=min pitch=click overlap=min blend=max window=noon

## Patch
| Jack | Patch |
|---|---|
| In L / R | A melody, one note at a time (a voice, a bass line, a lead) |
| Reset | Optional: a clock, for the arpeggio |
| Out L / R | Your mixer |

## First moves
1. Patch the melody in, load it, wait for SuperCollider to start (5 to 10 s).
2. Play for a few seconds: it finds the key and plays a third above each note. Blend back to noon to hear both.
3. Turn **Pitch** for other intervals, **Start** for another voice, **Overlap** for a chord.
4. Turn **Density** up for an arpeggio in time with your playing (or with a clock on Reset).
5. Press **Freeze** on a note and stop playing: the harmony stays.

## What to expect
At first, only the harmony (Blend fully clockwise): a bell a third above whatever you play, in key. Chords need a
clear single line in; it can't follow chords.
