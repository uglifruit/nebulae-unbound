# sc_interferometer: a spectral interferometer

A SuperCollider instrument built on the ideas behind a lock-in amplifier: a reference oscillator in quadrature (a
cosine and a sine from one phase) multiplies the sound, shifts it, listens for one frequency in it, and a resonant
band-pass picks out a band. A feedback loop sends the result back through the filter and the shifter, so every pass
shifts and filters it again. Five modes on Window: stereo ring modulation, true frequency shifting, recursion,
lock-in detection and a pingable resonator. With no input, Reset pings it and Blend lets the ping grow into a
sustained sound.

**Bank:** SuperCollider (the page and button are in `nebulae_banks.txt` on the stick).

**Firmware:** uf2_18 makes the Freeze jack hold the loop while a gate is high (with older firmware a gate toggles
Freeze, as its button does). Everything else works on any SC firmware.

## Panel map
```
            [ speed ]            speed   = REFERENCE  0 Hz at the centre, up right, down left
 start                  size     start   = LOOP TIME
                                 size    = FILTER  centre frequency
 density    [ pitch ]  overlap   density = Q  (Resonance: ring time)
                                 overlap = BANDWIDTH  (Detection: lock-in, Recursion: split/anchor)
       blend     window          window  = MODE
                                 blend   = FEEDBACK
                                 pitch   = FINE  1V/oct on the reference

 [record]  [file]   [source]  [reset]   [freeze]
  SYNC      CLEAR    NOISE     PING      HOLD
```

## Controls
| Control | Does |
|---|---|
| **Speed** (the encoder) | The reference frequency, with a sign. The centre is exactly 0 Hz: no shift, no ring modulation (the sound passes unchanged). Clockwise shifts up, anticlockwise shifts down. A slow curve: ±5 Hz at the clicks, ±141 Hz halfway out, ±1 kHz three quarters out, ±4 kHz at the ends. The click flips the direction (from +5 Hz to −5 Hz and back). Speed is remembered from the last instrument, so it may load already shifting |
| **Pitch** 1 V/oct jack + the encoder | Fine tuning and 1 V/oct on the reference: +1 V doubles it, −1 V halves it, whichever direction. The click = no change. At 0 Hz Pitch does nothing |
| **Start** | Loop time: how long one pass of the feedback loop takes, 2 ms to 1 s. Changes crossfade between two read heads (no pitch bend). In Recursion it sets how fast the spectrum steps |
| **Size** | Filter centre: 20 Hz to 12 kHz. In Resonance, the pitch of the ring |
| **Density** | Filter Q, 0.5 (wide) to 25 (narrow). Fully anticlockwise = no filter at all (the whole sound). In Resonance: the ring time, 5 ms to 4 s, the same at every pitch |
| **Overlap** | Bandwidth: a low-pass after the multipliers, 20 Hz to fully open (the last bit of travel). In Detection: the lock-in's bandwidth. In Recursion: split / anchor (see the modes) |
| **Window** | Mode, five zones (table below). Changes crossfade |
| **Blend** | Feedback: how much of each pass comes back. 0.8 at noon, unity at about 2 o'clock, 1.5 at the top (it grows by itself; a governor holds the level). **After loading, feedback stays at 0 until you move Blend** |

| Button / jack | Does | LED |
|---|---|---|
| **Reset** (button or gate) | Ping: an impulse (or a short noise burst: alt Overlap) into the filter, separate from the input. A trigger sequence into Reset plays it as percussion | — |
| **Record** (button or gate) | Sync: the reference's phase snaps back to 0 (with a 4 ms dip). A clock into Record hard-syncs the beating | alternates (no meaning) |
| **File** tap | Clear: the loop is emptied (muted for one loop time). The way back from a runaway sound: the knobs stay where they are | — |
| **File** held | Hush: the loop is muted for as long as you hold | — |
| **Freeze** (button or gate) | Hold: the input is shut out and the loop keeps itself at its level (up to three times the gain it needs). A shifting loop keeps moving but doesn't die. In Detection it also holds the detected tone | lit = held |
| **Source** tap | Source: internal noise instead of the live input (hold Source for the alt layer: that doesn't change it) | lit = noise |

## Modes (Window)
Each mode makes two branches, A and B. alt Window routes them: A left and B right by default.

| Mode | What you hear | A · B | Overlap | Feedback returns |
|---|---|---|---|---|
| **Interference** | Two ring modulators in quadrature: the sound times the reference's cosine and its sine. Metallic sidebands; at a few Hz a stereo rotation | sound × cos · sound × sin | bandwidth: narrow keeps only the slow difference tones (inaudible below about 20 Hz), open = every sideband | A |
| **Translation** | True frequency shifting (not pitch shifting): every partial moves by the same number of Hz, so harmonic sounds turn bell-like and inharmonic | shifted up · shifted down | bandwidth | A (up) |
| **Recursion** | The loop is the instrument: each pass is shifted and filtered again | shifted up · shifted down | split / anchor: anticlockwise = only the up branch returns (a ping climbs pass by pass out of the band: chirps); towards noon the down branch joins (it spreads both ways); past noon the band itself returns unshifted (the anchor: it rings on, the shifted copies swirl round it; fully clockwise = a steady drone with a gentle swirl) | up + down + anchor |
| **Detection** | A lock-in: finds the part of the sound at the reference frequency and plays it back as a clean tone that follows its level and phase. A tone buried in noise comes out | in phase · in quadrature | the lock-in's bandwidth 0.1 to 50 Hz: narrow = selective and slow (about a second to settle at 1 Hz), wide = quick and rough | A |
| **Resonance** | A resonator rung by pings (Reset) or by the input: Size = pitch, Density = ring time. Woody to metallic percussion | the ring · the ring shifted by the reference | bandwidth | A |

## Alt layer (hold Source)
| Control | Does | Default |
|---|---|---|
| alt **Start** | Input drive: quieter (anticlockwise), clean at noon, into soft saturation (clockwise). The loop passes through it too | noon |
| alt **Size** | Filter tracking: fully anticlockwise = off. Turning it up glides the filter onto the reference frequency; Size then sets the offset (±2 octaves, noon = on the reference) | off |
| alt **Density** | Loop damping: a low-pass in the loop, 18 kHz to 360 Hz. Each pass darker | a little |
| alt **Overlap** | Ping colour: an impulse (anticlockwise) to a 12 ms noise burst (clockwise) | mostly impulse |
| alt **Window** | Stereo routing: A on both sides (anticlockwise), A left and B right (noon), B on both sides (clockwise) | noon |
| alt **Blend** | Dry / wet: the input as it is (anticlockwise) to the processed sound (clockwise) | wet |
| alt **Pitch** (encoder) | Not used | — |
| alt **Speed** | The module's input gain, as always | — |

Alt values only count once you move the knob. Clicking Pitch while holding Source puts them all back to their
defaults.

## Quick start
1. Patch an oscillator (a sine is clearest) into **In L**, load `26_sc_interferometer` and wait for SuperCollider
   (5 to 10 s). Window fully anticlockwise (Interference), Density fully anticlockwise (no filter), Overlap fully
   clockwise (open), Blend fully anticlockwise.
2. Press Speed's click (+5 Hz): the tone rotates between left and right. Turn Speed clockwise: metallic ring
   modulation. Back to the centre: the dry tone.
3. Window to the second zone (Translation): left goes up, right goes down by Speed's amount. Near the centre, slow
   phasing; further out, bells.
4. Pings: Window fully clockwise (Resonance), Density at 2 o'clock, press **Reset**. Size tunes the ring.
5. A landscape: Window at noon (Recursion), Density at noon, Overlap at 3 o'clock (anchored), Speed a little right of
   centre (a few Hz). Press **Reset**, then turn **Blend** up past 2 o'clock: the ping grows into a swirling,
   sustained sound. Overlap anticlockwise = chirps that climb and vanish. **File** clears it.
6. Listening in: Source lit (noise) or a busy sound in, Window to the fourth zone (Detection), Density fully
   anticlockwise, Overlap at about 10 o'clock. Turn Speed slowly: where the sound has energy at the reference, a tone
   appears.

## Notes
- The way back from anything: tap **File** (clear), then turn Blend down. Speed's centre is always the plain sound.
- Feedback ignores Blend after a load until you move it, so a knob left near the top can't start a runaway.
- The outputs are AC coupled: in Interference with a narrow bandwidth, a reference close to the input's frequency
  gives difference tones below hearing (silence). Detection plays a tone instead, so it works at any setting.
- The shifter's two branches separate by 55 to 62 dB from 50 Hz to 8 kHz (48 dB at 12 kHz); towards 16 kHz they
  blur. Shifting a sound below 0 Hz folds it back up.
- In Recursion, which settings sustain depends on the shift, the Q and the loop time: the shifted copies walk out of
  the filter's band. With Overlap past about 2 o'clock and Blend past 2 o'clock most settings sustain.
- Freeze holds the loop's level, not a snapshot: a shifting loop keeps changing while held.
- The SC log (`zz_sc_log.txt`) prints each change (mode, source, freeze, feedback, clear) and the CPU after 20 s.
