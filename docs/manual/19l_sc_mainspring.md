# sc_mainspring: a clockwork music box for your MIDI files

A SuperCollider music box. A MIDI file is the pattern of pins on its cylinder; you drive the mechanism (wind the
spring, turn the crank, or let a motor run it) and shape the tines it plucks. Every note is a strike on a tine that
rings until its energy is gone, from soft wood to glass, bells and heavy metal. Rake the chords into strums, let the
mechanism wobble and hesitate like an old box, or let the spring run down mid-tune.

**Bank:** SuperCollider (the page and button are in `nebulae_banks.txt` on the stick).

**MIDI files:** a folder called `midi` on the stick (needs firmware uf2_17), subfolders allowed, `.mid` or `.midi`.
Type 0 and type 1 files; every track is played together, tempo changes are kept, the percussion channel (10) and
instrument changes are ignored. A note's length doesn't matter: each note is one strike. The files copy to the
module at the next instrument load with the stick in. Two demo files come with it: `01_waltz.mid` (a music-box
waltz that slows into its last bars) and `02_chorale.mid` (slow block chords, for the rake). No `midi` folder: a
built-in study plays.

## Panel map
```
            [ speed ]            speed   = WIND the spring / CRANK
 start                  size     start   = SPEED 0.1x .. 1x .. 4x
                                 size    = RAKE  hi>lo . lo>hi
 density    [ pitch ]  overlap   density = INSTABILITY
                                 overlap = RING  plink -> long
       blend     window          window  = MATERIAL
                                 blend   = MECHANISM noises
                                 pitch   = TUNING, 1V/oct

 [record]  [file]   [source]  [reset]   [freeze]
  DRIVE     NEXT     LOOP      TO THE    PAUSE
            FILE     (lit)     START
```

## Controls
| Control | Does |
|---|---|
| **Speed** (the encoder) | Clockwise winds the mainspring (ratchet clicks; past full the clutch slips), anticlockwise lets it down. In Crank, it is the crank: the faster you turn, the faster it plays, backwards too |
| **Pitch** + 1 V/oct | Tuning, in semitones (the click = as written). Playback speed never changes it |
| **Start** | Playback speed: 0.1x (fully anticlockwise), 1x the file's own tempo at noon (a small dead zone), 4x (fully clockwise). The file's tempo changes are kept |
| **Size** | Rake: chords become strums. Noon: notes together (a small dead zone). Anticlockwise: high notes first, down to the low ones; clockwise: low to high. Up to 250 ms across a chord; single notes are never moved |
| **Density** | Mechanical instability: the cylinder's speed wanders and flutters, it hesitates now and then (a small knock), strikes drift in strength and bent pins land a little early or late. Fully anticlockwise: exactly the file |
| **Overlap** | How long the tines ring: short muted plinks to several seconds |
| **Window** | Material, a smooth sweep through six: wood, kalimba, music box (11 o'clock), glass, bell, heavy metal |
| **Blend** | The mechanism's noises: the ratchet, gear ticks, the governor's fan, the spring creaking, scraping when it is unstable, the pins, the last click when the spring runs out. Fully anticlockwise: none |

| Button / jack | Does | LED |
|---|---|---|
| **Record** (button or gate) | The next transport (below): Governed, Ungoverned, Crank, Motor, round again. It loads in Governed | flips with each press (it doesn't show which) |
| **File** tap | The next MIDI file (from the start; the spring keeps its energy) | — |
| **File** held 1 s | The previous file | — |
| **Source** tap (button or gate) | Loop: lit = the file goes round again, unlit = it plays once and stops at the end | lit = loop |
| **Reset** (button or gate) | Back to the start of the file. The spring keeps its energy | — |
| **Freeze** (button or gate) | Pause: the cylinder stops where it is, the tines ring out, the spring keeps its energy | lit = paused |

## Transports (Record)
| Transport | What drives the cylinder |
|---|---|
| **Governed** | Clockwork with a governor: the spring drives it at Start's speed. As it nears empty the governor loses its grip: it slows and stumbles, then stops with a last click. Wind it (Speed clockwise) while it plays |
| **Ungoverned** | Clockwork without a governor: fully wound it runs at twice Start's speed and slows as the spring unwinds, until it can't turn any more |
| **Crank** | You turn it: each step of the Speed encoder moves the cylinder on (Start sets how far). Stop turning and it stops, the tines ringing out; turn back and it plays backwards. However fast you turn, no note is skipped |
| **Motor** | Runs on its own at Start's speed, no winding needed |

The spring loads fully wound. A full spring plays a minute of music at 1x (alt Blend makes it bigger); at 2x it
lasts half as long. Freeze and the end of the file (unlooped) cost it nothing.

## Alt layer (hold Source)
| Control | Does | Default |
|---|---|---|
| alt **Pitch** (encoder) | Tine tuning imperfection: each tine its own error (up to 35 cents), the same every time, plus a very slow drift | in tune |
| alt **Start** | Inertia: light (speed changes at once) to heavy (it takes seconds to speed up and slow down; the crank feels like a flywheel) | light |
| alt **Size** | Rake irregularity: each pin early or late and each tine stiffer or softer, the same on every pass; chords spread raggedly even with no rake | regular |
| alt **Density** | Drift speed: how fast the instability moves, slow drifts to quick flutter | slow |
| alt **Overlap** | Sympathetic resonance: a strike sets related tines ringing softly (octaves, fifths, fourths, thirds, neighbours) | none |
| alt **Window** | Inharmonicity: the overtones pulled away from their usual places (the pitch stays) | none |
| alt **Blend** | Spring capacity: a full wind lasts 60 s to 10 min of music at 1x | 60 s |
| alt **Speed** | The module's input gain, as always | — |

Alt values only count once you move the knob.

## Quick start
1. Copy the `midi` folder to the stick (firmware uf2_17), load `21_sc_mainspring` and wait for SuperCollider (5 to
   10 s). The waltz starts: Governed, fully wound.
2. Turn **Window** slowly: wood, kalimba, music box, glass, bell, metal. **Overlap** for plinks or long rings.
3. Press **File** for the chorale and turn **Size** either way: the chords become strums.
4. Turn **Density** up: an old, worn box. alt **Density** makes it wobble faster.
5. Let the spring run down (alt **Blend** fully anticlockwise, a minute), then wind it with **Speed**.
6. Press **Record** twice for Crank and turn **Speed** yourself, forwards and back.

## Notes
- Tines ringing at once are capped at 14 (CPU): past that, the tine struck longest ago fades out quickly. You may
  hear it with long rings (Overlap up, bell or metal) and busy files.
- Notes sound about 50 ms after the cylinder reaches them (they are sent ahead with exact timing).
- On firmware before uf2_17 there is no `midi` folder (the built-in study plays) and winding follows the Speed
  position roughly, stopping at its ends.
- A file that isn't a MIDI file (or has no notes) is skipped. Up to 20,000 notes per file.
- The output goes through a limiter at −0.5 dB. CPU on the PC: about 4 % with 14 tines ringing. Not measured on the
  module yet.
