# sc_harmonium: a reed organ with drones, a solo melody and bellows

A SuperCollider harmonium. The buttons hold drone notes (a pedal, a tonic, a fifth ...), Pitch plays a solo melody
over them, as on a hurdy-gurdy, and the bellows breathe: steady wind, pumping at a speed, or a push for every gate in
Reset. The wind is what you hear in the reeds: pump harder and they get louder and buzzier, let it sag and they
soften, and below a certain pressure they stop speaking at all.

**Bank:** SuperCollider (the page and button are in `nebulae_banks.txt` on the stick).

**Firmware:** uf2_18 makes the four drone jacks hold their drones while a gate is high (with older firmware a gate
toggles the drone, as its button does). uf2_16 or later lets a Reset gate push for as long as it's high (before that,
each gate is a short push).

## Panel map
```
            [ speed ]            speed   = PUMPING  steady between the clicks
 start                  size     start   = MELODY IN THE SCALE
                                 size    = DRONE SET
 density    [ pitch ]  overlap   density = STOPS
                                 overlap = PUMP DEPTH
       blend     window          window  = SWELL  closed .. open
                                 blend   = DRONES / MELODY
                                 pitch   = MELODY  1V/oct

 [record]  [file]   [source]  [reset]   [freeze]
  PEDAL     DRONE 2  DRONE 3   BELLOWS   DRONE 4
```

## Controls
| Control | Does |
|---|---|
| **Pitch** 1 V/oct jack | The melody (solo): one note at a time, in semitone keys. It sounds all the time; each new note is a key change (the old reed stops as the new one speaks, with a soft key knock). 0 V = the key's tonic at middle C |
| **Pitch** (the encoder) | Transposes the melody, as on every instrument; the click puts it back on the tonic |
| **Start** | The melody walked through the drone set's scale, two octaves up from the tonic (CV too, so any CV plays in the scale). Leave it fully anticlockwise when a sequencer plays Pitch |
| **Size** | Drone set: which notes the four drone buttons give, and the scale Start walks (table below) |
| **Density** | Stops: which reeds sound for every key (table below). More stops = fuller and louder |
| **Overlap** | Pump depth: how much of the wind comes from the pumping. Fully anticlockwise = steady wind whatever you do; fully clockwise = all of it, so when the pumping stops the harmonium runs out of air |
| **Window** | The swell shutter: closed (anticlockwise: dark, distant, quieter) to open (bright, close) |
| **Blend** | Balance: drones only (fully anticlockwise), both full at noon, the melody only (fully clockwise) |
| **Speed** (the encoder) | Pumping. Between the two clicks: steady wind, as from an electric blower. Anticlockwise of them: one hand on a bellows, deep swells with a breath at each refill. Clockwise of them: two foot pedals into a reservoir, smooth with a gentle pulse. The further out, the faster (a slow stroke every 4 s just past a click, about one a second a third of the way, a 7 Hz bellows shake at the end) |

| Button / jack | Does | LED |
|---|---|---|
| **Record** | Drone 1, the pedal: an octave below the others | lit = sounding |
| **File** | Drone 2 | lit = sounding |
| **Source** tap | Drone 3 (hold Source for the alt layer: that doesn't change it) | lit = sounding |
| **Freeze** | Drone 4 | lit = sounding |
| **Record / File / Source / Freeze** jacks | That drone sounds while the gate is high (as well as the button: a lit drone stays on). A sequencer can play the drones as chords | — |
| **Reset** (button or gate) | A bellows stroke: it pushes for as long as the gate is high (or the button is held), at least 0.12 s. While gates keep coming they pump the bellows instead of Speed; 4 seconds after the last one, Speed takes over again | — |

## Drone sets (Size)
Notes from the key's tonic (C in the default key). Record's drone is the pedal, an octave down.

| Drone set | Record · File · Source · Freeze | Start's scale |
|---|---|---|
| **Sa Pa** | C2 · C3 · G3 · C4 | major |
| **Sa Ma** | C2 · C3 · F3 · C4 | Malkauns (C Eb F Ab Bb) |
| **Sa Ni** | C2 · C3 · B3 · C4 | Marwa (C Db E F# A B) |
| **major** | C2 · E3 · G3 · C4 | major |
| **minor** | C2 · Eb3 · G3 · C4 | natural minor |
| **open fifths** | C2 · G2 · C3 · G3 | dorian |
| **Bhairav** | C2 · C3 · Db3 · G3 | Bhairav (C Db E F G Ab B) |
| **quartal** | C2 · C3 · F3 · Bb3 | minor pentatonic |

## Stops (Density)
| Stops | Reeds |
|---|---|
| **8'** | one reed per key |
| **8' + celeste** | a second 8' reed tuned a little sharp: the two beat (how fast: alt Density) |
| **16' + 8'** | an octave below added: deep |
| **8' + 4'** | an octave above added: bright |
| **16' + 8' + 4'** | three reeds |
| **full** | all four |

## Alt layer (hold Source)
| Control | Does | Default |
|---|---|---|
| alt **Start** | Width: the drones and the celeste spread across the stereo field (0 = mono) | half |
| alt **Size** | Key, 12 zones: C, C#, D, D#, E, F, F#, G, G#, A, A#, B. The drones and the melody move together | C |
| alt **Density** | Celeste: how sharp the celeste reed is, 2 to 30 cents (slow to fast beating) | 7 cents |
| alt **Overlap** | Reed breath: air noise in the reeds and the chiff as each one starts to speak | a little |
| alt **Window** | Room | a little |
| alt **Blend** | Key and bellows noises: key knocks, stop knobs, the valves and the air while pumping | a little |
| alt **Pitch** (encoder) | Tune: up to a semitone sharp (to tune flat, set the key a semitone down and tune up) | in tune |
| alt **Speed** | The module's input gain, as always (no input is used) | — |

Alt values only count once you move the knob. Clicking Pitch while holding Source puts them all back to their
defaults.

## Quick start
1. Load `25_sc_harmonium` and wait for SuperCollider (5 to 10 s). Set **Blend** to noon, **Size** fully
   anticlockwise (Sa Pa), **Density** fully anticlockwise (8') and **Speed** on a click (steady wind).
2. Press **Record** and **Source**: the pedal and the fifth drone. Turn **Start** slowly: the melody walks up the
   scale over them.
3. Turn **Density** for more stops. Open and close the swell with **Window**.
4. Turn **Overlap** to about 1 o'clock and **Speed** anticlockwise past the click: the bellows start to breathe.
   Clockwise past the other click is foot pumping, smoother.
5. Patch a sequencer into **Pitch** (Start back fully anticlockwise) and a clock or gates into **Reset**: every gate
   is a push of the bellows.

## Notes
- A drone follows its button's light, including a light left on by the instrument you came from.
- The melody needs no gate: it changes when Pitch changes. A repeated note in a sequence runs on as one note
  (gates into Reset give it a pulse of breath instead).
- More keys use more air: with four drones and the melody, pumping gives a little less pressure (about 2 dB).
- With Overlap fully clockwise and hand pumping, the sound breathes right out between strokes. Turn Overlap down for
  a gentler swell.
- The SC log (`zz_sc_log.txt`) prints each change (drone set, stops, key, drones, wind) and the CPU after 20 seconds.
