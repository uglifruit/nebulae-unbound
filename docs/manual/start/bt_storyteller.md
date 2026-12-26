# bt_storyteller
The factory granular looper that pairs with your PC as a Bluetooth keyboard and types what's happening to it.

set: speed=rclick start=min size=max density=noon pitch=click overlap=noon blend=min window=10
labels: speed=PLAYBACK SPEED start=LOOP START size=LOOP SIZE density=GRAIN RATE pitch=PITCH overlap=GRAIN SIZE blend=CLEAN <-> GRAINS window=GRAIN SHAPE record=RECORD file=NEXT FILE source=LIVE IN reset=RESTART freeze=FREEZE

## Patch
| Jack | Patch |
|---|---|
| Out L / R | Your mixer |
| In L / R | Optional: sound to loop and for it to listen to |
| Reset | Optional: a clock, regular then irregular (it notices) |

## First moves
1. Copy `bt_storyteller.instr` and the `bt_keyboard/` folder to the stick, then load it: the looper plays.
2. A soft double blip every few seconds means it's waiting: on the PC, **Settings → Bluetooth & devices → Add
   device → Bluetooth → "Nebulae"**. A rising chime = connected.
3. Open **Notepad** and click in it (it types into whichever window has the focus).
4. Turn a knob slowly, then quickly, then back and forth. Patch an LFO, then a sequencer, into a CV jack.
5. Play into it, stop for a minute, then bring the first sound back.

## What to expect
The granular looper as usual (see its card); in Notepad, a line of raw data then a line of poetry for each thing it
notices. A low tone means pairing failed: `bt_keyboard/log.txt` says why. A proof of concept.
