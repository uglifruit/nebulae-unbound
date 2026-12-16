# sc_tapedeck: a tape machine with a wearing loop

A SuperCollider tape machine for your input. Everything you play runs through the tape: drive, wow, flutter, age,
hiss and dropouts, in the character of five machines. Stop the tape and the sound winds down; start it and it winds
back up. Record makes a tape loop that plays round and round and wears a little more on every pass, until it
crumbles away.

**Bank:** SuperCollider (the page and button are in `nebulae_banks.txt` on the stick).

## Panel map
```
            [ speed ]            speed   = MOTOR  snappy -> slow
 start                  size     start   = DRIVE
                                 size    = WOW
 density    [ pitch ]  overlap   density = FLUTTER
                                 overlap = WEAR  of the loop, per pass
       blend     window          window  = AGE  bright -> dull
                                 blend   = MIX  input <-> loop
                                 pitch   = LOOP SPEED, 1V/oct

 [record]  [file]   [source]  [reset]   [freeze]
  LOOP      TAPE     OVERDUB   GLITCH    RUN/STOP
```

## Controls
| Control | Does |
|---|---|
| **Start** | Drive: clean → hot, saturated tape (the type sets how easily it breaks up) |
| **Size** | Wow: the slow pitch drift of a stretched tape or an uneven capstan |
| **Density** | Flutter: the fast shimmer of a worn mechanism |
| **Overlap** | Wear: how fast the loop decays on each pass (highs fade, it saturates, holes appear and grow). Fully anticlockwise it never wears |
| **Window** | Age: bright new tape → dull and worn; a little more hiss with it |
| **Blend** | Mix: your input through the tape ↔ the loop |
| **Pitch** + 1 V/oct | The loop's tape speed: pitch and speed together, like a varispeed (the click = normal) |
| **Speed** | The motor: how fast the tape stops and starts, snappy (0.15 s) → slow (3 s) |

| Button / jack | Does | LED |
|---|---|---|
| **Freeze** (button or gate) | The transport. On, the tape runs (the deck loads stopped: press it to start). Off, the sound winds down to a halt; on again, it winds back up and catches up with your input | on = running |
| **Record** (button or gate) | The loop: press to start recording, press again to close it. It plays round and round and wears (Overlap). Up to 60 s (alt Overlap shortens the limit). A new recording replaces the loop | — |
| **File** (button or gate) | Tape type, in turn: reel-to-reel (clean, wide), cassette (the one it loads with), VHS (dull, wobbly), dictaphone (thin, hissy, mono), wire recorder (ancient, distorted, mono) | — |
| **Reset** (button or gate) | A glitch: a dropout, a crinkle or a skip, chosen at random. A clock into Reset = rhythmic tape damage | — |
| **Source** (button or gate) | Overdub: your input is recorded onto the loop as it goes round, wearing with it | on = overdubbing |

## Alt layer (hold Source)
| Control | Does | Default |
|---|---|---|
| alt **Start** | Hiss | the type's own |
| alt **Size** | Dropouts: crinkled tape, the sound dipping out now and then | none |
| alt **Density** | Compression: the glue of tape | none |
| alt **Overlap** | Loop length limit: 60 s → 2 s (a recording closes by itself at the limit) | 60 s |
| alt **Window** | Stereo: the type's width → mono, like one head | the type's |
| alt **Blend** | Echo: a tape delay on your input | none |

Alt values only count once you move the knob.

## Quick start
1. Load `17_sc_tapedeck` and wait for SuperCollider to start (5 to 10 s). Press **Freeze**: the tape runs.
2. Play something into the input. Turn **Start**, **Size**, **Density** and **Window**; press **File** for another
   machine.
3. Press **Freeze**: the sound winds down. Press it again: it winds back up. **Speed** sets how slowly.
4. Press **Record**, play a phrase, press **Record** again: a tape loop. Turn **Blend** towards the loop.
5. Turn **Overlap** up and listen to the loop wear away pass by pass. **Source** overdubs onto it; **Pitch** slows
   it down or speeds it up.
6. Patch a clock into **Reset** for glitches in time.

## Notes
- The tape stop is the studio kind: what's on the tape slows down and drops in pitch, then the deck catches up with
  your input again (a 30 ms crossfade) once it's back at speed. A stop longer than 11 s resumes from 11 s back.
- The output goes through a limiter at −0.5 dB. CPU on the PC: about 3.5 %. Not measured on the module yet.
