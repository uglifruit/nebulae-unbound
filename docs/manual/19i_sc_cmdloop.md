# sc_cmdloop: a looper played by commands

A SuperCollider looper that plays itself. The loop, a grab of your input or a file from the stick, is cut into 16
slices a bar, and on every step of the clock a command tells the play head what to do with its slice: play it,
reverse it, half or double its speed, skip ahead, stutter, go back to the start, hold, or mute. Sixteen programs
from gentle to wild, mutation on top, and every step starts on the grid, so it never drifts out of time.

**Bank:** SuperCollider (the page and button are in `nebulae_banks.txt` on the stick).

**Files:** WAV, AIFF or FLAC files in the stick's `records` folder (firmware uf2_12; the same folder as the
turntable's). A file plays its first 1 to 4 bars at the tempo when it's loaded. The first one is loaded at start.

## Panel map
```
            [ speed ]            speed   = TEMPO  (no clock in Reset)
 start                  size     start   = PROGRAM  1..16
                                 size    = STEP  16th .. half note
 density    [ pitch ]  overlap   density = MUTATION
                                 overlap = REPEAT size
       blend     window          window  = TRANSITIONS  jump <-> ramp
                                 blend   = MIX  input <-> looper
                                 pitch   = TRANSPOSE, 1V/oct

 [record]  [file]   [source]  [reset]   [freeze]
  GRAB      FILE     BYPASS    CLOCK     LOCK
```

## Controls
| Control | Does |
|---|---|
| **Start** | Program 1 to 16, gentle → wild: 1 plays plainly; 2 reverses every fourth step; then half-speed drops, stutters, jumps back, double-time flurries, a reversed beat, stutters and skips, gating, speed games, skips, heavy stutter, holds and reverses, everything in pairs, cycling chaos; 16 = new random commands every bar |
| **Density** | Mutation: random commands replace steps of the program. Fully anticlockwise = the program as it is |
| **Size** | Step: how long each command lasts: a 16th, an 8th, a quarter or a half note |
| **Overlap** | Repeat size: the slice a "repeat" step stutters, from a 32nd to a quarter note |
| **Window** | Transitions: instant jumps between speeds ↔ tape-like ramps; and the edges from sharp to soft |
| **Blend** | Mix: your input ↔ the looper |
| **Pitch** + 1 V/oct | Transpose (the click = normal). Each step starts on the grid, so the loop stays in time |
| **Speed** | Tempo when nothing is patched into Reset: 60 BPM at the bottom, 120 at the centre, 180 at the top |

| Button / jack | Does | LED |
|---|---|---|
| **Reset** (button or gate) | Clock: one pulse = a 16th. No clock = its own tempo; a clock after a pause starts again from step 1 | — |
| **Record** (button or gate) | Grab 1, 2 or 4 bars of your input (alt Start), starting at the next bar line. It becomes the loop when it ends | — |
| **File** tap (button or gate) | The next file from the `records` folder | — |
| **File** held 1 s | Back to your last grab | — |
| **Freeze** (button or gate) | Lock the sequence: the mutations stop changing (Density still adds or removes them) | on = locked |
| **Source** (button or gate) | Bypass: the plain loop in time, no commands | on = bypass |

**The commands:** play (the slice), reverse (the slice backwards), half (half speed, an octave down), double (double
speed, an octave up), skip (the slice four steps ahead), repeat (stutters its start, Overlap = how much), back (the
loop's first slice), hold (carries on from the last step without jumping back to the grid), mute.

## Alt layer (hold Source)
| Control | Does | Default |
|---|---|---|
| alt **Start** | Grab length: 1, 2 or 4 bars | 1 bar |
| alt **Size** | Swing | straight |
| alt **Density** | Which commands mutation uses: all → speed only (play, reverse, half, double) | all |
| alt **Overlap** | Loop length: the whole loop → its first beat | whole |
| alt **Window** | Filter: low-pass left of centre, off at the centre, high-pass right | off |
| alt **Blend** | How quiet a "mute" is: silence → half level | silence |

Alt values only count once you move the knob.

## Quick start
1. Put a drum loop or two in the stick's `records` folder, or play something into the input.
2. Load `18_sc_cmdloop` and wait for SuperCollider to start (5 to 10 s): the first file loops at 120 BPM.
3. Turn **Start** slowly: program by program, the loop gets busier. Turn **Density** for mutations.
4. Press **Record**: at the next bar line it grabs a bar of your input, and that becomes the loop.
5. **Freeze** locks a sequence you like; **Source** bypasses to the plain loop. **Window** up for tape-like
   speed changes.
6. Patch a clock into **Reset** to play in time with your rack.

## Notes
- The loop is cut into 16 slices a bar (a 2-bar loop into 32), and each step plays its slice from the grid.
- The output goes through a limiter at −0.5 dB. CPU on the PC: about 1 %. Not measured on the module yet.
