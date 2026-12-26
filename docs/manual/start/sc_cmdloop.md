# sc_cmdloop
A looper played by commands: 16 slices a bar, each step told to play, reverse, stutter, skip, hold or mute.

set: speed=noon start=min size=min density=min pitch=click overlap=10 blend=max window=min

## Patch
| Jack | Patch |
|---|---|
| Out L / R | Your mixer |
| In L / R | Optional: a sound to grab as the loop (Record) |
| Reset | Optional: a clock, to play in time with your rack |

## First moves
1. Put a drum loop or two in the stick's `records` folder (firmware uf2_12 or later), or patch something in.
2. Load it and wait for SuperCollider (5 to 10 s): the first file loops at 120 BPM.
3. Turn **Start** slowly: program by program, the loop gets busier. **Density** adds mutations.
4. Press **Record**: at the next bar line it grabs a bar of your input, and that becomes the loop.
5. **Freeze** locks a sequence; **Source** bypasses to the plain loop; **Window** up for tape-like speed changes.

## What to expect
Program 1 is the gentlest; every step starts on the grid, so it never drifts out of time.
