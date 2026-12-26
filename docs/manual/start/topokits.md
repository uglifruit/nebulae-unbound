# topo kits
topo's self-writing drum patterns playing your own samples from the stick.

set: speed=between start=min size=noon density=noon pitch=click overlap=min blend=min window=min
labels: speed=DRIFT start=MAP X size=MAP Y density=FILL pitch=TUNE overlap=CHAOS blend=SOUND window=MUTATE record=MUTATE file=HOME source=(alt: kit) reset=CLOCK freeze=LOCK

## Patch
| Jack | Patch |
|---|---|
| Reset | A clock, one pulse per 16th note |
| Source | Optional: a once-per-bar trigger, so step 1 lands on your downbeat |
| Out L / R | Your mixer |

## First moves
1. Before loading, put WAVs on the stick named `kit1_kick.wav`, `kit1_snare.wav`, `kit1_clap.wav`, `kit1_hat.wav`,
   `kit1_open.wav`, `kit1_perc.wav` (any subset; up to 8 kits).
2. Load it, set the knobs as drawn, patch the clock: topo's own synth kit plays (kit 0).
3. **Hold Source and turn Pitch**: about every 12 clicks is the next kit. Your samples take over the hits.
4. Everything else is topo: **Density** fills, **Start** / **Size** walk the map, **Record** mutates, **File**
   goes home.
5. Pitch tunes the samples like a sampler; alt **Blend** below noon shortens them.

## What to expect
A house beat on the synth kit first; after choosing a kit, your samples on the same pattern. A voice with no file in
that kit stays on topo's synth sound.
