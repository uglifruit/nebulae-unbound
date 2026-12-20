# sc_multisample: your sample sets, played

A SuperCollider multisample player. Each instrument is a folder of samples on the stick, one file per note (and
per loudness, and per take); a gate on Reset plays a note at Pitch, 1V/oct, up to eight at once. Velocity picks the
take and the tone, notes without a sample are pitched from the nearest one, and Record turns your input into an
instrument on the spot.

**Bank:** SuperCollider (the page and button are in `nebulae_banks.txt` on the stick).

**Samples:** a folder called `samples` on the stick (needs firmware uf2_15; uf2_16 for notes that sustain while the gate is held), with one folder per instrument inside:
`samples/clarinet/`, `samples/piano/` … Name each file by its note: `C4.wav`, `F#2.wav`, `Bb4.flac` (C4 = middle
C; `#` or `b`). Add `_v1`, `_v2` … for loudness layers (v1 the softest) and `_rr1`, `_rr2` … for round-robin
takes: `C4_v2_rr3.wav`. Other words in the name are ignored (`Piano_C4_v2.wav`). WAV, AIFF or FLAC, mono or
stereo; each file up to its first 30 s, each instrument up to 600 s of audio. Files without a note name are left
out.

**The demo:** `samples/clarinet` (1.5 s notes) and `samples/clarinet_short` (staccato), D3 to C7, four
loudness layers, made from the Philharmonia Orchestra's free clarinet samples (`tools/ms_convert.py` in the
repository converts any Philharmonia set). Then three percussion kits from Philharmonia's percussion, laid out
chromatically: one sound per semitone from C3 (Pitch's click), so a sequencer's notes pick the instrument.
`percussion` = 40 single hits (bass drums low, then skins, wood, shakers, metal, cymbals, horns and whistles, C3 to
D#6), `percussion_fx` = 36 long sounds (rolls, gongs, tam-tams, shakers, glissandos), `percussion_grooves` = 37 played
phrases. The note-by-note list is `samples/PERCUSSION_MAP.txt` on the stick (`tools/perc_convert.py`).

## Panel map
```
            [ speed ]            speed   = OCTAVE  -2 .. +2
 start                  size     start   = SAMPLE START
                                 size    = RELEASE
 density    [ pitch ]  overlap   density = VELOCITY (knob + CV)
                                 overlap = ATTACK
       blend     window          window  = TONE  opens with velocity
                                 blend   = SPACE  dry -> room
                                 pitch   = NOTE, 1V/oct (click C3)

 [record]  [file]   [source]  [reset]   [freeze]
  SAMPLE    NEXT     ROUND     NOTE      SUSTAIN
            INSTR    ROBIN     (gate)    PEDAL
```

## Controls
| Control | Does |
|---|---|
| **Pitch** + 1 V/oct | The note, in semitones (the click = C3). It's read 12 ms after the gate, so a sequencer's pitch that changes with its gate is the one that plays |
| **Speed** | Octave: none between the clicks; one and two octaves down anticlockwise, up clockwise |
| **Density** (+ CV) | Velocity, read at each note: which loudness layer plays, how loud (30 dB from softest to loudest) and how bright. A CV into Density gives per-note dynamics |
| **Size** | Release: 20 ms to 5 s, also for notes already sounding |
| **Overlap** | Attack: 1 ms to 2 s |
| **Window** | Tone: a low-pass filter, dark to fully open; softer notes are darker (two octaves at velocity 0). It follows the knob in sounding notes too |
| **Start** | Where in the sample each note starts: the beginning, up to 90 % of the way in |
| **Blend** | Space: dry to a big room |

| Button / jack | Does | LED |
|---|---|---|
| **Reset** (button or gate) | Plays a note at Pitch. Held, it sustains; released, it fades with Size (firmware uf2_16; on older firmware each gate plays the whole sample). Eight voices: a ninth note takes the oldest | — |
| **File** tap (button or gate) | The next instrument in `samples` (round to the first after the last). The old one plays on until the new one has loaded (a big set takes a few seconds); taps meanwhile count, so three taps go three sets on | — |
| **File** held 1 s | The previous instrument | — |
| **Freeze** (button or gate) | The sustain pedal: while it's on, notes ring on after their gates; off, they fade | on = pedal down |
| **Record** (button or gate) | Sample your input: press, play (you hear it), press again. Up to 20 s; it becomes an instrument tuned to Pitch's note, so play the note Pitch shows. It lasts until the next instrument load; File moves on from it. If nothing reached the input (nothing patched), the sample is dropped and the instrument stays | on = sampling |
| **Source** (button or gate) | Round robin: on, each repeat of a note takes the next `_rr` take; off, always the first | on = round robin |

## Alt layer (hold Source)
| Control | Does | Default |
|---|---|---|
| alt **Start** | Loop sustain: off, then held notes loop the end of the sample, a long loop (60 %) down to a short one (5 %) | off |
| alt **Size** | Voices: 8 down to 1 (one voice = each note cuts the last) | 8 |
| alt **Density** | Velocity curve: even, to steep (soft notes much softer) | even |
| alt **Overlap** | Detune and spread: each note a little off pitch (up to 30 cents) and placed across the stereo field | none |
| alt **Window** | Filter resonance | none |
| alt **Blend** | Your input mixed in | none |

Alt values only count once you move the knob.

## Quick start
1. Copy the `samples` folder to the stick (firmware uf2_15) and load `19_sc_multisample`; wait for SuperCollider to
   start (5 to 10 s, a little longer the first time while the samples copy to the module).
2. Press **Reset**: a clarinet C3. Patch a sequencer's V/oct into **Pitch** and its gate into **Reset**: a melody.
3. Turn **Density** down and up: soft, breathy notes to loud, bright ones. An envelope or random CV into Density
   gives every note its own dynamic.
4. **Size** for a longer release, **Blend** for a room, **Freeze** to hold everything you play.
5. **File**: the staccato clarinet (the difference shows with gates longer than a quarter second). File again: the
   percussion kit. Turn **Size** up so each hit rings out however short the gate, and sequence notes from C3 up.
   Hold **File** to go back.
6. Press **Record**, sing or play a note matching Pitch, press again: now you're playing your own sound.

## Making your own sets
- One folder per instrument in `samples`, the files named by note. You don't need every note: three or four per
  octave sound natural, one per octave works too (it gets stretchier further from each sample).
- Record each note the same length and trim the silence before it starts: the note sounds the moment Reset fires.
- Loudness layers: record the same note soft, medium and loud as `_v1`, `_v2`, `_v3`. Round robins (`_rr1`,
  `_rr2` …) are repeat takes; with Source on they alternate, so fast repeats don't sound like a machine gun.

## Notes
- No `samples` folder (or firmware before uf2_15)? It plays a built-in soft tone at C4, and Record still works.
- A new folder copies to the module at the next instrument load with the stick in, and then works without the
  stick. The card keeps 300 MB free: a set too big for that is left out (`neb_log.txt` says so).
- Notes sound about 40 ms after each Reset gate: 12 ms waiting for the pitch, the rest the module's output latency.
- Very short triggers (under about 5 ms) can be missed: the firmware checks the gate jack once per pass. Gates or
  triggers of 10 ms and more are safe.
- The output goes through a limiter at −0.5 dB. CPU on the PC: about 1.5 % with the clarinet. Not measured on the
  module yet.
