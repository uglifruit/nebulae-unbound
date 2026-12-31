# sc_helix: endless pitch on two wheels

A SuperCollider instrument for the encoders as they really are: wheels with no end. Every voice is a Shepard-Risset
tone, a stack of partials an octave apart under a fixed bell-shaped loudness curve, so the sound can rise or fall
for ever: after an octave of climbing it is back where it started, yet it seems to go on climbing. Speed turns the
chroma wheel (a glide), Pitch turns the wheel of keys (the chord moves round the circle of fifths, re-voiced with the
smallest moves). The input can join the helix and climb with it.

**Bank:** SuperCollider (the page and button are in `nebulae_banks.txt` on the stick).

**Firmware:** uf2_18 gives Pitch's raw steps (the key wheel; its jack is then clean 1 V/oct) and holds the Freeze
jack; uf2_17 gives Speed's raw steps (uf2_19 counts every one; older firmware is filled in); uf2_20 makes the Speed
jack a glide. With older firmware the chroma wheel follows Speed roughly and Pitch only transposes.

## Panel map
```
            [ speed ]            speed   = CHROMA WHEEL  turn for ever: up or down
 start                  size     start   = BRIGHTNESS  where the bell sits
                                 size    = WIDTH  a real pitch .. the endless illusion
 density    [ pitch ]  overlap   density = CHORD
                                 overlap = FLYWHEEL  a flick coasts on
       blend     window          window  = PARTIALS  sine .. reed .. bell
                                 blend   = CHORD / INPUT
                                 pitch   = KEY WHEEL  a step per detent

 [record]  [file]   [source]  [reset]   [freeze]
  CRUISE    WHEEL    HARMONISE STRIKE    BRAKE
```

## Controls
| Control | Does |
|---|---|
| **Speed** (the encoder) | The chroma wheel: the whole sound glides. About 10 cents a detent turned slowly; spun fast it accelerates to about an octave a turn. Clockwise rises, anticlockwise falls, for as long as you turn. The click does nothing |
| **Speed** jack | A glide (firmware uf2_20): positive rises, negative falls, up to 2 octaves a second at ±5 V; a small deadband round 0 V. An LFO = rising and falling |
| **Pitch** (the encoder) | The wheel of keys: each detent moves the chord one step round the wheel File chooses (fifths by default: C, G, D, A ...), each voice moving to the nearest note of the new chord. Twelve fifths bring the chord home. The click does nothing |
| **Pitch** 1 V/oct jack | Transposes everything, 1 V/oct (on the helix, so an octave sounds the same) |
| **Start** | Brightness: where the bell sits, dark (80 Hz) to bright (2.5 kHz) |
| **Size** | Width of the bell: narrow (anticlockwise) = one octave dominates, a real pitch you can place; wide (clockwise) = the pure endless illusion, no octave stands out |
| **Density** | Chord (table below) |
| **Overlap** | Flywheel: fully anticlockwise = the glide stops dead when your hand stops; turned up = a flick coasts on and slows down (up to 10 s) |
| **Window** | Partials: sine (anticlockwise), a reedy tone (noon), an inharmonic bell (clockwise) |
| **Blend** | The chord (anticlockwise) to the input through the helix (clockwise): the input is copied an octave apart under the same kind of curve, so it climbs endlessly with the wheel |

| Button / jack | Does | LED |
|---|---|---|
| **Record** | Cruise: the helix keeps gliding at the speed it had when you pressed it (turning, or coasting), hands off. While cruising, Speed sets the cruise speed (clockwise faster up, anticlockwise slows, stops and goes down). Press again to stop | lit = cruising |
| **File** tap | The next wheel of keys (table below) | — |
| **Source** tap | Harmonise: the input is copied onto every chord tone, not just the root (hold Source for the alt layer: that doesn't change it) | lit = harmonised |
| **Reset** (button or gate) | Strike: a brighter, louder swell that fades back to the drone. A clock gives it a pulse | — |
| **Freeze** (button or gate) | Brake: the glide stops (turning, coasting and cruise wait) and the chord holds (key and chord changes wait for the release). The Pitch jack still transposes. With uf2_18 the jack brakes while high | lit = braked |

## Chords (Density)
| Chord | Notes |
|---|---|
| **unison** | one voice |
| **fifth** | root and fifth |
| **major** | major triad |
| **minor** | minor triad |
| **seventh** | dominant seventh (four voices) |
| **cluster** | root, second, minor third, fifth |

## Wheels (File)
What one Pitch detent does.

| Wheel | A detent |
|---|---|
| **fifths** | the chord's root up a fifth (C, G, D, A, E ... twelve detents round) |
| **diatonic** | the next degree of C major, the chord built from the scale (C, Dm, Em, F, G, Am, Bdim with the triads) |
| **whole tone** | up a whole tone (six detents round) |
| **minor thirds** | up a minor third (four detents round) |
| **chromatic** | up a semitone |

## Alt layer (hold Source)
| Control | Does | Default |
|---|---|---|
| alt **Start** | Stereo width: the voices spread left and right | half |
| alt **Size** | Strike depth: how much brighter and louder a strike is | half |
| alt **Density** | Voice-leading glide: how long the voices take to move to a new chord, 20 ms to 2 s | 0.2 s |
| alt **Overlap** | Speed sensitivity: ×0.25 to ×4 the cents a detent | ×1 |
| alt **Window** | Room | a little |
| alt **Blend** | Input level into the helix: ×0.25 to ×4 | ×1 |
| alt **Pitch** (encoder) | Tune: up to a semitone sharp | in tune |
| alt **Speed** | The module's input gain, as always | — |

Alt values only count once you move the knob. Clicking Pitch while holding Source puts them all back to their
defaults.

## Quick start
1. Load `30_sc_helix` and wait for SuperCollider (5 to 10 s): a C major chord. Size at 3 o'clock, Start at noon.
2. Turn **Speed** slowly clockwise and keep turning: it rises and never arrives. Anticlockwise: it falls for ever.
   Spin it fast for a sweep.
3. Turn **Pitch** one detent at a time: the chord walks round the circle of fifths.
4. Turn **Overlap** up, flick Speed and let go: it coasts. Press **Record** while it moves: it keeps going on its
   own.
5. Turn **Size** anticlockwise: the illusion breaks into a real chord you can place. Clockwise again: endless.
6. Patch a sound in and turn **Blend** up: the input climbs with the wheel. Light **Source** to harmonise it.

## Notes
- Nothing builds up: turning for an hour leaves the sound as precise as at the start, and the glide never reaches
  an end.
- A real pitch (Size anticlockwise) still wraps: as the bell's octave fades, the next one takes over, so a long
  climb drifts back down an octave.
- The voice leading moves each voice the shortest way; a tritone goes the way the wheel turned.
- The input copies come from a pitch shifter: a pure tone grows grain sidebands as it shifts, any richer sound
  hides them. Turning Blend fully anticlockwise (or Source unlit) pauses the shifters: less CPU.
- The SC log (`zz_sc_log.txt`) prints the wheel, each chord, cruise, brake and the CPU after 20 s, and says which
  firmware feature is missing if any is.
