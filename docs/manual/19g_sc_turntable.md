# sc_turntable: a deck to scratch

A SuperCollider turntable. The record is one of your files or a dubplate cut from your input; the platter has a
motor that takes time to spin up and slow down; Start is your hand on the record, and Reset plays scratch patterns
in time. Lock a short groove, drop the needle, run it through the mixer's filter and crossfader.

**Bank:** SuperCollider (the page and button are in `nebulae_banks.txt` on the stick).

**Records:** put WAV, AIFF or FLAC files in a folder called `records` on the stick (needs firmware uf2_12). They're
kept out of the stick's root on purpose: every Csound instrument loads all the root's audio files, and these don't
need to be there. Up to the first 3 minutes of each file go on the platter. The first record is put on at load.

## Panel map
```
            [ speed ]            speed   = PATTERN for Reset
 start                  size     start   = THE HAND  (knob or CV)
                                 size    = MOTOR  snappy -> slow belt
 density    [ pitch ]  overlap   density = LOOP  whole -> locked groove
                                 overlap = WEAR  crackle, hiss, wow
       blend     window          window  = FILTER  LP <- off -> HP
                                 blend   = CROSSFADER
                                 pitch   = PITCH, 1V/oct (click normal)

 [record]  [file]   [source]  [reset]   [freeze]
  DUBPLATE  RECORD   NEEDLE    SCRATCH   MOTOR
```

## Controls
| Control | Does |
|---|---|
| **Start** (+ CV) | Your hand on the record. Turn it and the record follows, at the speed and in the direction you turn (a whole turn = 1 s of record). Stop turning and after a moment the hand lets go: the platter drifts back up to motor speed, or stays still with the motor off. An LFO or envelope into Start scratches by itself |
| **Speed** | Which scratch Reset plays, from the bottom of its range: baby, forward, chirp, tear, scribble, transformer, flare, crab, and random at the top |
| **Pitch** + 1 V/oct | The deck's pitch: the motor's speed (the click = normal; up an octave = twice as fast). The hand and the patterns aren't changed by it |
| **Size** | Motor torque: anticlockwise a snappy direct drive (spins up in 0.1 s, stops in 0.3 s); clockwise a slow belt drive (2.5 s up, 4 s down) |
| **Density** | Loop: anticlockwise the whole record plays through and round; turn it and it locks a groove starting where the needle was, shorter as you go (20 s down to 0.08 s) |
| **Overlap** | Wear: crackle, hiss, a little wow and worn highs. The crackle and hiss move with the record, so they stop when it stops |
| **Window** | The mixer's filter: low-pass left of centre (down to 80 Hz), off at the centre, high-pass right (up to 8 kHz) |
| **Blend** | The crossfader: the record's level, with a sharp scratch curve. The patterns cut it for chirps, flares and transforms |

| Button / jack | Does | LED |
|---|---|---|
| **Freeze** (button or gate) | The motor: on, the platter spins up (Size = how fast); off, it slows to a halt like a deck switched off | on = running |
| **File** tap (button or gate) | The next record from the `records` folder onto the platter (round to the first after the last). The needle lifts and drops at the top | — |
| **File** held 1 s | Back to your last dubplate | — |
| **Record** (button or gate) | Cut a dubplate: press, play into the input (you hear it while it cuts), press again. Up to 45 s; it goes straight onto the platter. It lasts until the next instrument load | on = cutting |
| **Source** (button or gate) | Needle drop: back to the top of the record, or of the locked groove | — |
| **Reset** (button or gate) | One scratch pattern (Speed chooses it), one beat long. The beat is the time between Reset gates, so a clock into Reset scratches in time; a single press uses the last beat (half a second to start with) | — |

## Alt layer (hold Source)
| Control | Does | Default |
|---|---|---|
| alt **Start** | Hand range: how much record a whole turn moves, 1 s → 4 s | 1 s |
| alt **Size** | Warp: a bent record, wowing once a turn | flat |
| alt **Density** | Pattern length: 1, 2, 3 or 4 beats. A longer pattern ignores the gates that arrive while it plays | 1 beat |
| alt **Overlap** | Rumble and mains hum | none |
| alt **Window** | Filter resonance | gentle |
| alt **Blend** | Your input under the record | none |

Alt values only count once you move the knob.

## Quick start
1. Put a few tracks or breaks in a `records` folder on the stick (firmware uf2_12).
2. Load `16_sc_turntable` and wait for SuperCollider to start (5 to 10 s). Press **Freeze**: the deck spins up.
3. Turn **Start** back and forth: you're scratching. Stop, and the record runs on.
4. Patch a clock into **Reset** and turn **Speed** to pick a scratch: baby, chirp, transformer …
5. Turn **Density** to lock a short groove, **Source** to drop the needle back to its start.
6. Press **Freeze** again: the slowdown. Turn **Size** clockwise for a long, sagging one.
7. Press **Record**, play something in, press again: a dubplate to scratch. **File** held brings it back later.

## Notes
- No `records` folder (or firmware before uf2_12)? The deck starts empty: cut a dubplate with Record.
- The scratch patterns sound late by the module's output latency (about 30 ms) after each Reset gate.
- The output goes through a limiter at −0.5 dB. CPU on the PC: about 2 %. Not measured on the module yet.
