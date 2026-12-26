# mutual: two delay lines that resonate with each other

A Csound instrument that is both an effect and a sound source. Two delay lines, A (left) and B (right), feed back
into themselves and into each other. Their own sound bends their delay times at audio rate, so they wobble, sing,
tear and lock together like a physical system rather than an echo unit. Play an input into it, or strike it,
breathe noise into it, and let the network ring on its own. Short times give plucked and struck strings, metallic
resonances and hollow tubes; long times give degraded tape echoes and unstable chorus; past unity it sustains,
evolves and goes wild.

**Inspired by:** the SOMA **Lyra-8 FX** (its delay and self-modulation ideas, extended). Our own design and name,
not a copy.

**Bank:** Csound user (the page and button are in `nebulae_banks.txt` on the stick).

## Panel map
```
            [ speed ]            speed   = COUPLING  off between the
 start                  size               clicks; CW in phase,
                                           CCW inverted (hollow)
 density    [ pitch ]  overlap   start   = TIME A (left)  1 ms .. 2 s
                                 size    = TIME B (right) 1 ms .. 2 s
       blend     window          density = FEEDBACK  echo -> ring ->
                                           self-osc -> wild
                                 overlap = INSTABILITY  audio-rate bend
                                 window  = TEXTURE  dark | clean | grit
                                 blend   = DRIVE  parallel distortion
                                 pitch   = TUNE  both times, 1 V/oct

 [record]  [file]    [source]  [reset]   [freeze]
  SELF      CLEAR     CROSS     EXCITE    BREATH
  (lit)     hold=DAMP (lit)               (lit)
```

## Controls
| Control | Does |
|---|---|
| **Start** | Time A, the left line: 1 ms to 2 s. Moving it glides like tape, so the echoes and rings bend |
| **Size** | Time B, the right line: 1 ms to 2 s. Two different times give two different resonances, one per side |
| **Pitch** + 1 V/oct | Tune: both times together. An octave up halves both, so a ringing line plays the note. The click = the times as Start and Size set them |
| **Density** | Feedback: echoes that die away; then (past about 1 o'clock) long, slowly decaying resonances; past about 3 o'clock the network sustains by itself, quietly at first and louder as you turn; at the top it is driven hard into its own saturation: nonlinear and unstable |
| **Speed** | Coupling between the lines. Off between the clicks (each line on its own). Clockwise, in phase: more of each goes into the other, and fully clockwise the two become one loop through both lines. Anticlockwise, the same with one direction inverted: hollow, an octave down, odd harmonics. Coupling only moves energy between the lines: it never adds any |
| **Overlap** | Instability: how far each line's own sound bends the delay times, from a slight shimmer of pitch to chaos. Which sound bends which time is set by Record and Source |
| **Window** | Texture of the loop. Noon = clean. Anticlockwise the band narrows each pass (tape, bucket-brigade: darker, thinner); clockwise digital grit (the sample rate falls, then the bits) |
| **Blend** | Drive: a distortion in parallel after the network, blended in over the first quarter, then harder. Its level is matched, so it adds harmonics, not loudness |

| Button / jack | Does | LED |
|---|---|---|
| **Record** (button or gate) | Self: each line's sound bends its own time | on = self |
| **Source** (button or gate) | Cross: each line's sound bends the other's time. With Record lit too = Mutual (both). With neither lit, Instability is a slow random drift instead (Wander: tape wow, chorus) | on = cross |
| **Reset** (button or trigger) | Excite: a strike into both lines, an impulse or a noise burst (alt Start chooses) | — |
| **Freeze** (button or gate) | Breath: a continuous low noise feeds both lines (alt Density sets its level), so the network never quite rests | on = breath |
| **File** | A tap = Clear: silent at once, the lines start afresh (a strike right after rings normally). Held = Damp: the rings die away while you hold it, like a hand on strings; let go and they carry on | — |

## Modulation (Record and Source)
| Record | Source | Instability bends |
|---|---|---|
| off | off | **Wander**: a slow random drift of both times |
| on | off | **Self**: each line by its own sound |
| off | on | **Cross**: each line by the other's sound |
| on | on | **Mutual**: each line by both |

## Alt layer (hold Source)
| Control | Does | Default |
|---|---|---|
| alt **Start** | Strike: at the bottom a one-sample impulse (a pluck, a struck bar); turning up, noise bursts that last longer (1 to 300 ms) and get darker | a short burst |
| alt **Size** | Stereo: A left and B right, kept apart (an input on the left stays on the left) → blended to the middle. Works on the inputs and the outputs | mostly apart |
| alt **Density** | Breath level (−80 to −20 dB) | about −60 dB |
| alt **Window** | Drive shape: soft → hard clip → asymmetric (adds even harmonics) | soft |
| alt **Overlap** | Mod tone: how fast a bend may move. Low = a smooth sway; high = raw audio rate (sidebands, tearing) | middle |
| alt **Blend** | Mix: dry ↔ wet, equal power | half |
| alt **Speed** | The Nebulae's input gain | — |

## Quick start
1. Load `mutual` with nothing plugged in. Start at 9 o'clock, Size a little further, Density at 1 o'clock,
   Window at 11, Overlap low. Press **Reset**: a pluck in each ear, on two notes.
2. Turn **Density** past 3 o'clock: it sustains by itself. Turn **Speed** off its click to couple the lines; turn
   **Overlap** up and light **Record** (Self), then **Source** too (Mutual): it starts to move, then to tear.
3. Tap **File** to clear it. Light **Freeze** to breathe noise into it and let it grow on its own.
4. With an input: Start and Size towards noon and beyond for echoes, Density at 11, alt **Blend** (Mix) to taste.
   Window anticlockwise for tape-like repeats; Overlap with Wander (no lights) for an unstable chorus.
5. **Blend** for drive; alt **Window** chooses its shape.

## Notes
- Plucks: short times (Start and Size below 10 o'clock) and Density between noon and 2 o'clock. Window darker =
  softer plucks that die sooner. A ringing line is in tune with Pitch's 1 V/oct when Coupling is off.
- Coupled lines ring at the combined loop's pitches, not at either line's own: that's the point.
- Instability bends short lines by a fraction of their time (pitch); long lines by up to a short line's swing, so
  echoes wobble rather than smear. The louder the network, the more its own sound bends it.
- A whisper of noise (−90 dB) lets the network start by itself once it is past unity.
- Everything inside the loop is saturated softly and DC-blocked, so it stays bounded at any setting; the output
  eases its level above about −4 dB.
- CPU, measured offline: about three fifths of the factory granular looper.
