# d_effects
Qu-Bit's stereo delay into a reverb.

set: speed=- start=10 size=10 density=noon pitch=- overlap=noon blend=10 window=10

## Patch
| Jack | Patch |
|---|---|
| In L / R | The sound to process |
| Out L / R | Your mixer |

## First moves
1. Patch a sound into the inputs and load it.
2. **Start** sets the delay time (10 ms to 2 s; it glides as you turn it), **Size** the repeats, **Blend** brings
   them in.
3. **Window** sends more into the reverb; **Density** sets its length, **Overlap** its brightness.
4. **Source** mutes the input so the echoes and reverb ring out.

## What to expect
Your sound with a few echoes and a modest room. Turn Size up for longer trails of repeats. The output
clips gently above about −1 dB.
