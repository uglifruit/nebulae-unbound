# sc_hindsight: the last 30 minutes, in hindsight

A SuperCollider instrument that always records the last 30 minutes of the stereo input, in RAM. The input passes
through live; a playhead travels back into the past and plays on from there, and Blend mixes the two, so you can
play over your own past. Jog the playhead with the Pitch encoder, loop a moment with Record, and save it to the
stick with File.

**Bank:** SuperCollider (the page and button are in `nebulae_banks.txt` on the stick).

**Firmware:** uf2_18 (the Pitch encoder jogs, and the Freeze and Source jacks act while held). With uf2_19 a fast
spin jogs much further (uf2_18 misses steps when you turn fast and steadily). It also needs the
`sc_runtime.tgz` that carries the Hindsight UGen: without it the instrument passes the input through and beeps
every 2 seconds.

## Panel map
```
            [ speed ]            speed   = TAPE SPEED  1x between the clicks
 start                  size     start   = HOW FAR BACK  now .. 30 min
                                 size    = LOOP SIZE
 density    [ pitch ]  overlap   density = GHOSTS  echoes from further back
                                 overlap = AGE  the further back, the more worn
       blend     window          window  = TONE  dark - flat - bright
                                 blend   = LIVE / PAST
                                 pitch   = JOG, jack = transpose 1V/oct

 [record]  [file]   [source]  [reset]   [freeze]
  IN/OUT    SAVE     PROTECT   NOW       PAUSE
  = LOOP
```

## Controls
| Control | Does |
|---|---|
| **Start** | How far back the playhead is: now (fully anticlockwise), about 5 seconds at 9 o'clock, a minute at noon, about 7 minutes at 3 o'clock, 30 minutes fully clockwise (most of the travel is the recent past). Turning it jumps there with a short crossfade; then the past plays on from that moment. A CV in Start scans the past. Small wobbles are ignored |
| **Pitch** (the encoder) | Jog: clockwise moves the playhead later (towards now), anticlockwise earlier. You hear it scrub, like a tape reel under your hand, and it settles where you stop. Spin it fast and each step goes further. A long jog jumps most of the way and scrubs the rest |
| **Pitch** 1 V/oct jack | Transposes the past without changing its speed (a pitch shifter), so the playhead stays where it is in time. Nothing patched = no change |
| **Speed** (the encoder) | Tape speed: 1x anywhere between the clicks. Clockwise of them, up to 2x (pitch rises with speed, as on tape): it catches up with now and becomes live. Anticlockwise, it slows to a stop, then plays backwards, down to -2x at the end |
| **Size** | Loop size: the marked loop shrunk from its in point to 1/2, 1/4, 1/8 or 1/16 for stutters. Fully clockwise = the whole loop as marked |
| **Density** | Ghosts: faint echoes from further back join the playhead, four of them, each quieter and darker (memories bleeding in). Off fully anticlockwise. Their spacing is alt Density |
| **Overlap** | Age: the further back the playhead is, the more worn the past sounds: duller, with wow. Fully anticlockwise = perfect recall. Hiss is alt Overlap |
| **Window** | Tone of the past: dark (anticlockwise), flat at noon, bright (clockwise) |
| **Blend** | Live / past: fully anticlockwise = only the live input, fully clockwise = only the playhead |

| Button / jack | Does | LED |
|---|---|---|
| **Record** (button or gate) | First press: marks the in point. Second press: marks the out point, and the span between loops. Third press: loop off, the playhead plays on from where it is | flips with each press |
| **File** (button) | Save: the loop if there is one, otherwise the last minute up to the playhead, to `hindsight/hs_001.wav`, `hs_002.wav`, ... on the stick (stereo, 24-bit, at most 10 minutes). A short high tick when it's written, two low ticks if there was nothing to save or it failed | — |
| **File** jack | A gate saves too, at most once every 30 seconds | — |
| **Source** tap | Protect: lit = recording stops, so the tape you have is kept (it won't be overwritten while you look for the good bit). The input still passes through live | lit = protected |
| **Source** jack | Protect while the gate is high | — |
| **Reset** (button or gate) | Back to now (live). While looping: back to the loop's start, so a clock into Reset keeps a loop in time | — |
| **Freeze** (button) | Pause the playhead: a short tape stop, then silence. Press again and the past plays on from where it stopped (now further behind) | lit = paused |
| **Freeze** jack | Paused while the gate is high | — |

## Alt layer (hold Source)
| Control | Does | Default |
|---|---|---|
| alt **Start** | Start's range: its full travel covers 30 minutes (anticlockwise third), 5 minutes (middle) or 1 minute (clockwise third): zoom in for precise cueing | 30 min |
| alt **Size** | Loop seam: the crossfade where the loop goes round, 10 to 200 ms | 17 ms |
| alt **Density** | Ghost spacing: close (0.15 s, a slapback) to minutes apart (3 min) | 1.8 s |
| alt **Overlap** | Hiss: how much tape hiss the age adds (more, the further back) | none |
| alt **Window** | Jog sensitivity: how far one step of the Pitch encoder moves, fine (25 ms) to coarse (2 s) | 42 ms |
| alt **Blend** | The past's level, up to +6 dB | 0 dB |
| alt **Pitch** (encoder) | Fine tune of the transpose, ±1 semitone (in tune at its centre) | in tune |
| alt **Speed** | The module's input gain, as always | — |

Alt values only count once you move the knob. Clicking Pitch while holding Source puts them all back to their
defaults.

## Quick start
1. Load `23_sc_hindsight` and wait for SuperCollider (5 to 10 s). Patch something into the inputs and play: it
   passes through, and the tape starts filling.
2. After a minute or two, set **Blend** to noon and turn **Start** to about 10 o'clock: you hear yourself from
   about 12 seconds ago, alongside what you play now.
3. Turn **Pitch** to nudge the playhead and hear it scrub. Press **Reset** to come back to now.
4. When you hear a moment you like, press **Record** at its start and again at its end: it loops. Turn **Size**
   down for stutters, and clock **Reset** to keep the loop in time.
5. Press **File** to save the loop to the stick. Press **Record** again to let the loop go.
6. Press **Source** to protect the tape while you hunt through the last half hour; press it again to keep
   recording.

## Notes
- The tape forgets everything when you load another instrument or power off. Save first.
- At load the playhead is at now; Start acts once you turn it. It can't go back further than the tape holds:
  after 5 minutes, fully clockwise is 5 minutes back. Once the tape is full, the oldest audio is overwritten as new
  audio comes in, and a playhead held at the far end is pushed along (a loop that old is let go).
- At 1x the past comes back bit-exact (no interpolation), unless age, Speed or a jog in progress moves it.
- The button lights only flip with each press (the firmware does that): Record's light doesn't show whether it's
  looping. The SC log (`zz_sc_log.txt`) does: it prints every change (live, looping, in marked, protected, paused).
- Saves go into a `hindsight` folder on the stick; copy them to the root, `radio/` or `records/` to use them in other
  instruments. A 10-minute save takes a while to write; File is ignored until it's done.
- The tape takes about 0.7 GB of the module's memory. CPU: not measured on the module yet.
