# sc_spectral: Spectral Clouds+, without the clicks

The same instrument as the Pd **spectral** (Spectral Clouds+, after Spectral Clouds / your WorkshopSpectral), with
the same panel and the same sound, rebuilt in SuperCollider on our own SpecBands UGen. The Pd version did all its
spectral work in one burst every 10.7 ms and clicked on the module; this one spreads the work evenly. Your input is
split into log-spaced bands, each with a random gain, and a probability threshold shuts the quiet ones: moving
holes carved through the spectrum. Freeze, sealed freeze, gather, re-capture, spectral pitch on V/oct, band drift,
stereo spread and a tape delay. It needs the `sc_runtime.tgz` on the stick that carries SpecBands.

**Bank:** SuperCollider (the page and button are in `nebulae_banks.txt` on the stick).

## Panel map
```
            [ speed ]            speed   = DRIFT (centre
 start                  size               = still)
                                 start   = RE-ROLL RATE
 density    [ pitch ]  overlap   size    = BANDS 4..128
                                 density = PROBABILITY
       blend     window          overlap = TEXTURE
                                 window  = SMOOTHING
                                 blend   = dry <-> wet
                                 pitch   = SPECTRAL PITCH,
                                           V/oct

 [record]  [file]    [source]  [reset]   [freeze]
  GATHER    RECAPTURE SEALED    RE-ROLL   FREEZE
```

## Controls
| Control | Does |
|---|---|
| **Density** | Probability: how many bands are open. Low = sparse ringing bands; noon = your sound with holes; high = nearly the full sound |
| **Size** | Bands: 4 (broad sweeps, like a random multiband gate) to 128 (fine, comb-like shimmer) |
| **Window** | Smoothing: anticlockwise = the gains snap; then 50 ms to 3 s morphs between gain patterns |
| **Overlap** | Texture: phase scramble. Transients smear into a wash and the image widens |
| **Start** | Re-roll rate: anticlockwise = only on Reset; turning up = new gains on their own, from about every 3 s to every frame |
| **Speed** | Drift: the hole pattern climbs (right) or falls (left) through the spectrum and wraps round; centre = still, further = faster |
| **Pitch** + 1 V/oct | Spectral pitch, −36 to +24 semitones (click = no shift). On a sealed freeze, a playable chord |
| **Blend** | Dry ↔ wet (both delayed the same, so any mix is clean) |

| Button / jack | Does | LED |
|---|---|---|
| **Reset** (button or gate) | Re-roll every band gain now. Clock it (Start anticlockwise) for rhythmic patterns | — |
| **Freeze** (button or gate) | Freeze the spectrum: the magnitudes hold, the phase comes from the live input | on = frozen |
| **Source** | Sealed: a frozen sound keeps its own phases and rings on by itself. Hold Source for the alt layer | on = sealed |
| **Record** (button or gate) | Gather: keep the loudest of what is held and what comes in, fading slowly. With Freeze on, new sound adds to the hold | on = gathering |
| **File** | Re-capture: the current input becomes the held spectrum, without unfreezing | — |

## Alt layer (hold Source)
| Control | Does | Default |
|---|---|---|
| alt **Start** | Stereo spread: the left and right band patterns drift apart | linked |
| alt **Size** | Gather decay: about 1 s (anticlockwise) to 60 s (clockwise) to silence | ~8 s |
| alt **Window** | Tape time, 25 ms to 2 s | 224 ms |
| alt **Overlap** | Tape feedback | about 0.4 |
| alt **Density** | Tape wow | light |
| alt **Blend** | Tape mix (anticlockwise = off) | off |

Alt values only count once you move the knob.

## Quick start
1. Patch a sustained sound into the input: a pad, a drone, a held chord, noise. Load `20_sc_spectral` and wait for
   SuperCollider (5 to 10 s). Check Record, Freeze and Source are off, Speed is centred, Pitch is on its click.
2. **Blend** fully clockwise, **Density** at noon, **Size** and **Window** about 2 o'clock, **Overlap** and
   **Start** anticlockwise: your sound with slowly shifting holes.
3. Press **Reset** for new gains; turn **Window** down for snapping, **Start** up for re-rolls on their own,
   **Speed** off centre for drift.
4. **Freeze**, then tap **Source** (sealed) and pull the input: the held sound rings on. Turn **Pitch**, or
   sequence V/oct, to play it. **File** re-captures what is playing now.
5. **Record** (gather) and play slowly changing chords: each hangs on and blurs into the next. Add **Freeze** to
   stack them into a cloud.

## Notes
- The output is about 53 ms late (FFT 2048, plus one hop so that no audio block carries a whole frame's work: the
  cause of the Pd version's clicks), dry and wet alike.
- Feed it sustained, rich sound. Drums and sparse plucks smear (a 2048-point window); single sine waves give one
  band all the work; quiet input gives a quiet effect.
- Everything below about 190 Hz moves as one band, so bass doesn't chatter at high band counts.
- With few bands and low Density, every band can shut: silence through the bottom of Density's travel (as the
  original).
- Gathered and sealed sounds can swell and fade a little over a second or so while held: each partial rings at its
  own measured frequency, and close ones beat (the Pd version does the same).
- The output goes through a soft clip (linear to 70 %), as the Pd version.
