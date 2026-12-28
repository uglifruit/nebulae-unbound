# granular_plus: the factory granular looper with a steady loop, files on a knob and clock sync

Qu-Bit's granular looper with three changes. **Size** is a fixed loop time, so **Start** scans through the file
without changing the loop's length or the pulse out. **Window** picks the file, from the first to the last, with a
knob or CV. A clock into **Reset** locks the loop to beats, and **File** puts the grains on the beat. Everything
else (the grains, clean playback, recording, Freeze, the alt layer) is the factory instrument's own engine.

**Based on:** Qu-Bit Electronix's `a_granularlooper` (MIT licence). Works on stock firmware, on Pi 3 and Pi 4
modules.

**Bank:** Csound user (the page and button are in `nebulae_banks.txt` on the stick).

## Panel map
```
            [ speed ]            speed   = PLAYHEAD SPEED
 start                  size               inside the loop; noon =
                                           still, clicks = 1x, ends
 density    [ pitch ]  overlap             4x; never moves the pulse
                                 start   = SCAN
       blend     window                    where the window sits
                                 size    = LOOP TIME
                                           10 ms .. 10 s; clocked:
                                           1/16 .. 16 beats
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
| **Size** | The loop time, from 10 ms to 10 s (curved: noon is about 0.3 s). With a clock on Reset it counts beats instead: 1/16, 1/8, 1/4, 1/2, 1, 2, 3, 4, 6, 8, 12, 16. The loop, and the pulse out, depend on Size and the clock only |
| **Start** | Where the loop's window sits in the file, from the beginning to the end. The window keeps its length, so turning Start scans through the file. Fully clockwise plays the file's last stretch |
| **Speed** | How fast the playhead moves through the file inside each loop. The window is the loop time × the speed: at 2× a 1 s loop reads 2 s of the file. Noon = still: the playhead stays put and it keeps looping and pulsing. The clicks = 1× forwards / backwards, the ends 4×, as on the factory looper |
| **Window** | The file: the knob (or CV) sweeps from the first file on the stick to the last, in the order they load. A change dips the sound for 8 ms. A slot has a little margin at its edges, so a noisy CV doesn't flicker between two files |
| **Density** | Grain rate. With File lit, the grains fire on divisions of the beat instead: 1/4, 1/2, 1, 2, 3, 4, 6, 8, 12, 16, 24, 32 per beat (per loop with no clock) |
| **Overlap** | Grain size. With File lit, the size follows the grain spacing |
| **Blend** | Files: clean playback ↔ grains. Live input (Source on): clean loop → dry input (noon) → grains |
| **Pitch** + 1 V/oct | Pitch of the playback and the grains (the click = original), independent of the speed |

| Button / jack | Does | LED |
|---|---|---|
| **Reset** (button or gate) | **Clock or restart.** Two equal intervals in a row (30 ms to 4 s apart) lock the clock: Size then counts beats and the loop starts on the beat. A pulse well off the beat restarts the loop there, and the next clock pulse puts the downbeat back on the clock. With no clock, every Reset restarts the loop, as on the factory looper. If the clock stops, the loop keeps the last tempo | flashes on each pulse |
| **File** (button) | **Sync**: lit = the grains fire on divisions of the beat (Density picks the division); with no clock, on divisions of the loop. Unlit = Density is free. A gate into the File jack toggles it too | on = sync |
| **Source** (button or gate) | Live input instead of the stick files | on = live |
| **Record** (button or gate) | Live: record the input into the buffer, as on the factory looper (Blend near noon records the input; overdub with Record again) | on = recording |
| **Freeze** (button or gate) | The playhead stops where it is; the loop keeps pulsing and Start still moves the window | on = frozen |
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
| File + **Reset** | Forget the clock (back to free loop times) and clear the recorded buffer |
| File + **Freeze** | Save the buffer to the stick as `neb_buffer_N.wav` |
| File + **Source** | Reload the instrument (rescans the stick's files) |

## Quick start
1. Put a few `.wav` files on the stick and load `granular_plus`. Turn **Window**: each part of its travel is a file.
2. Set **Size** to about noon and turn **Start**: the same loop length plays from different parts of the file.
   Patch **EOL** to another module: its pulse doesn't move.
3. Turn **Speed** towards noon: the playhead slows inside the loop, the loop itself doesn't.
4. Clock: patch a steady clock into **Reset**. After three pulses Size counts beats; set it to 1 or 4 beats.
5. Light **File** and turn **Blend** up: the grains fall on the beat. **Density** picks how many per beat;
   **Overlap** how long they are.
6. To unlock from the clock, hold **File** and press **Reset**.

## Notes
- The loop is timed inside the instrument, so the pulse out stays even while the clock coming in jitters by a few
  milliseconds (the firmware reads the jacks every 5 ms or so). The pulse out itself is read out at that rate, too.
- The firmware saves File's state across instruments; coming from the factory looper (which stores a file number
  there), File may light up straight away; one or two presses set it.
- What the firmware keeps for the factory looper alone (it checks the name `a_granularlooper`): the Reset light
  flashing at each loop end, the alt File order and the alt Freeze Source-gate grain sync. Here the clock and File
  do that job.
- The record buffer holds 300 seconds, as on the factory looper; this version uses about a third of its memory.
- At a loop start inside one steady tone, the clean playback (Blend anticlockwise) can briefly overshoot, as on the
  factory looper.
