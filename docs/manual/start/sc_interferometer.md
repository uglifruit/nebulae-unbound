# sc_interferometer
A quadrature ring modulator, frequency shifter, lock-in and resonator with a loop that shifts and filters on every pass.

set: speed=rclick start=noon size=noon density=min pitch=click overlap=max blend=min window=min
lit:

## Patch
| Jack | Patch |
|---|---|
| In L | An oscillator (a sine is clearest) or any sound |
| Out L / R | Your mixer |
| Reset | Optional: triggers (each one a ping) |

## First moves
1. Load it: the tone rotates slowly between left and right (+5 Hz ring modulation). Turn **Speed** clockwise:
   metallic sidebands. Its centre is the plain sound.
2. **Window** to the second zone: true frequency shifting, up on the left, down on the right.
3. **Window** fully clockwise (Resonance), **Density** at 2 o'clock: press **Reset** to ping; **Size** tunes it.
4. **Window** at noon (Recursion), **Density** and **Overlap** at 3 o'clock, Speed a little right of centre: ping,
   then turn **Blend** past 2 o'clock. **File** clears it.

## What to expect
Stereo ring modulation and shifting of your sound; pings that ring and, with feedback, grow into swirling drones.
