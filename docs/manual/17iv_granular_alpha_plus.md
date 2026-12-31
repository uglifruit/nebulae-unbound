# granular_alpha_plus: Granular Looper Plus with Size as a share of the file

Granular Looper Plus, made for the Nebulae user who asked for it, with one idea changed. **Size** picks a share of
the file (fully clockwise = all of it, noon = half) and that piece keeps its length while **Start** scans it through
the file. **Speed** plays the piece faster or slower without changing its pitch, and the pulse out follows the
piece, never Start. Everything else is Plus: **Window** picks the file, a clock into **Reset** locks the loop to
beats (stretching the piece to fit), **File** puts the grains on the beat, and the grains, recording, Freeze and the
alt layer are the factory instrument's own engine.

**Based on:** Qu-Bit Electronix's `a_granularlooper` (MIT licence), by way of `granular_plus`. Works on stock
firmware, on Pi 3 and Pi 4 modules.

**Bank:** Csound user (the page and button are in `nebulae_banks.txt` on the stick).

## Panel map
```
            [ speed ]            speed   = PIECE SPEED
 start                  size               noon = still, clicks =
                                           1x, ends 4x; pitch stays
 density    [ pitch ]  overlap   start   = SCAN
                                           the piece, inside the file
       blend     window          size    = PIECE
                                           share of the file: full =
                                           all, noon = half
                                 density = GRAIN RATE (sync: per beat)
                                 overlap = GRAIN SIZE
                                 window  = FILE  first .. last
                                 blend   = CLEAN <-> GRAINS
                                 pitch   = PITCH, 1V/oct

 [record]  [file]    [source]  [reset]   [freeze]
  RECORD    SYNC      LIVE IN   CLOCK /   FREEZE
            (lit)               RESTART
```

## Controls
| Control | Does |
|---|---|
| **Size** | The piece: a share of the file (or of the recorded take). Fully clockwise = the whole file, noon = half, 9 o'clock about a quarter; fully anticlockwise = 10 ms. A 2 s file at noon gives a 1 s piece. The piece keeps that length whatever Start does |
| **Start** | Where the piece sits in the file. Fully anticlockwise = the beginning; fully clockwise = the piece ends where the file ends. In between, Start scans the piece through the file. At full Size the piece is the whole file and Start does nothing |
| **Speed** | How fast the piece plays, pitch unchanged. The clicks = 1×: the loop lasts as long as the piece. 2× plays the same piece in half the time (the pulse twice as fast), ½× in twice the time; anticlockwise of noon plays it backwards; the ends 4×. Noon = still: the playhead stays put and the loop restarts every 16 piece lengths |
| **Window** | The file: the knob (or CV) sweeps from the first file on the stick to the last, in the order they load. A change dips the sound for 8 ms. A slot has a little margin at its edges, so a noisy CV doesn't flicker between two files. A new file brings its own length, so the piece (and the pulse) follow it |
| **Density** | Grain rate. With File lit, the grains fire on divisions of the beat instead: 1/4, 1/2, 1, 2, 3, 4, 6, 8, 12, 16, 24, 32 per beat (per loop with no clock) |
| **Overlap** | Grain size. With File lit, the size follows the grain spacing |
| **Blend** | Files: clean playback ↔ grains. Live input (Source on): clean loop → dry input (noon) → grains |
| **Pitch** + 1 V/oct | Pitch of the playback and the grains (the click = original), independent of the speed |

| Button / jack | Does | LED |
|---|---|---|
| **Reset** (button or gate) | **Clock or restart.** Two equal intervals in a row (30 ms to 4 s apart) lock the clock: the piece then plays over the nearest power-of-two number of beats (1/16, 1/8, 1/4, 1/2, 1, 2, 4, 8 or 16), time-stretched to fit without changing pitch, and the loop starts on the beat. The piece is still exactly what Size and Start chose; Speed and Size only change how many beats it takes. A pulse well off the beat restarts the loop there. With no clock, every Reset restarts the loop. If the clock stops, the loop keeps the last tempo | flashes on each pulse |
| **File** (button) | **Sync**: lit = the grains fire on divisions of the beat (Density picks the division); with no clock, on divisions of the loop. Unlit = Density is free. A gate into the File jack toggles it too | on = sync |
| **Source** (button or gate) | Live input instead of the stick files | on = live |
| **Record** (button or gate) | Live: record the input into the buffer, as on the factory looper (Blend near noon records the input; overdub with Record again). Size is a share of the take | on = recording |
| **Freeze** (button or gate) | The playhead stops where it is; the loop keeps pulsing and Start still moves the piece | on = frozen |
| **EOL** out | A pulse (about 27 ms) at every loop start and every restart. Loops shorter than 40 ms hold it low instead | — |

## Alt layer (hold Source)
| Control | Does |
|---|---|
| alt **Window** | Grain shape: soft (Gaussian) → … → square-edged, morphing through seven shapes (the factory Window) |
| alt **Blend** | Random grain drop-outs (the factory alt Window) |
| alt **Start** | Random grain position (scatter, up to the whole file) |
| alt **Size** | Stereo spread of the grains |
| alt **Density** | Grain timing: regular → random |
| alt **Overlap** | Random grain size |
| alt **Pitch** | Random grain pitch |
| alt **Speed** | The Nebulae's input gain |
| alt **Record** | Overdub keeps the loop's length |

## Hold File and press…
| Combination | Does |
|---|---|
| File + **Reset** | Forget the clock (back to the piece's own time) and clear the recorded buffer |
| File + **Freeze** | Save the buffer to the stick as `neb_buffer_N.wav` |
| File + **Source** | Reload the instrument (rescans the stick's files) |

## Quick start
1. Put a few `.wav` files on the stick and load `granular_alpha_plus`. Turn **Window**: each part of its travel
   is a file.
2. Set **Size** to noon: the loop is half the file. Turn **Start**: that half slides through the file, from the
   first half to the second, and the **EOL** pulse doesn't move.
3. Turn **Size** down for a shorter piece, up to fully clockwise for the whole file.
4. Turn **Speed** from the click towards the end: the same piece plays faster, at the same pitch.
5. Clock: patch a steady clock into **Reset**. After three pulses the piece stretches to whole beats.
6. Light **File** and turn **Blend** up: the grains fall on the beat. **Density** picks how many per beat.

## Differences from granular_plus
| | granular_plus | granular_alpha_plus |
|---|---|---|
| Size | a loop time, 10 ms .. 10 s (clocked: beats) | a share of the file: full = all of it, noon = half |
| Speed | reads more or less file in the same loop time | plays the same piece faster or slower (the loop follows) |
| Clock | Size counts beats | the piece is stretched over the nearest power-of-two beats |
| Pulse out | Size and the clock only | Size, Speed, the file's length and the clock; never Start |

## Notes
- The loop is timed inside the instrument, so the pulse out stays even while the clock coming in jitters by a few
  milliseconds (the firmware reads the jacks every 5 ms or so). The pulse out itself is read out at that rate, too.
- Clocked, the stretch can be large (a long piece over 16 beats, or a short one over 1/16); the clean playback
  stays in tune, as the factory looper's time-stretch does.
- The firmware saves File's state across instruments; coming from the factory looper (which stores a file number
  there), File may light up straight away; one or two presses set it.
- What the firmware keeps for the factory looper alone (it checks the name `a_granularlooper`): the Reset light
  flashing at each loop end, the alt File order and the alt Freeze Source-gate grain sync. Here the clock and File
  do that job.
- The record buffer holds 300 seconds, as on the factory looper; this version uses about a third of its memory.
