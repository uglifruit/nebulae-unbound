# Durm
Eli Pechman's four-voice drum machine: kick, snare, two hats and a percussion voice, each fired by a gate.

set: speed=noon start=noon size=noon density=noon pitch=click overlap=noon blend=10 window=9
labels: speed=SHARED EFFECT start=PITCH ENV DECAY size=DECAY density=PITCH ENV AMOUNT overlap=BRIGHTNESS blend=CHARACTER window=GRIT / NOISE pitch=PITCH record=KICK file=SNARE source=CLOSED HAT reset=OPEN HAT freeze=PERC

## Patch
| Jack | Patch |
|---|---|
| Record, File, Source, Reset, Freeze | Gates from a drum sequencer: kick, snare, closed hat, open hat, percussion |
| In L / R | Optional: a sound to run through the shared effect (ducked by the drums) |
| Out L / R | The kick is on Out L, everything else on Out R |

## First moves
1. Patch the gates, load it, set the knobs as drawn (Speed at noon = the effect off).
2. Each voice takes the knobs only when it's hit: shape the kick with **Start**, **Density**, **Size**, **Pitch**.
3. Happy with a drum? Hold Source and press its button to lock it; the knobs move on to the others.
4. Turn **Speed** off noon for the shared effect (choose it with alt **Window**).
5. Raise alt **Start**, **Size** and friends for hits that vary.

## What to expect
Silence until a gate arrives. The same knobs mean something different for each drum (the guide has the table), so
small moves change every unlocked voice at its next hit.
