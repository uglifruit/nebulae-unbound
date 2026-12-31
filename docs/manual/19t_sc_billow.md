# sc_billow: a space that swells with what you play

A SuperCollider reverb whose space moves with the sound. An envelope (the input's level, the reverb's own level, a
triggered rise and fall, or one that cycles) pushes six of the reverb's settings by amounts you choose on the alt
layer: a hit can make the room grow, darken the tail, shorten the decay or throw the mix wet, and the space settles
back as the envelope falls. Six spaces, from an enormous cavern to one that collapses under its own weight, plus
freeze, reverse pre-delay and bursts of noise into the tank.

**Bank:** SuperCollider (the page and button are in `nebulae_banks.txt` on the stick).

**Firmware:** uf2_16 or later (Reset held clears the tank). Older firmware plays everything else.

**SuperCollider runtime:** the stick's `sc_runtime.tgz` with the Billow engine (from 2026-12-30). With an older one
the input passes straight through, a soft beep sounds every 2 seconds, and the SC log (`zz_sc_log`) says why.

## Panel map
```
            [ speed ]            speed   = SWELL RISE  2 ms .. 10 s
 start                  size     start   = PRE-DELAY  0 .. 1 s
                                 size    = ROOM SIZE
 density    [ pitch ]  overlap   density = DIFFUSION
                                 overlap = DECAY  0.2 .. 60 s
       blend     window          window  = DAMPING  bright .. dark
                                 blend   = DRY / WET
                                 pitch   = SWELL FALL  10 ms .. 30 s

 [record]  [file]     [source]  [reset]    [freeze]
  REVERSE   tap SPACE  SWELL     BURST      FREEZE
  (lit)     hold MODE  hold ALT  hold CLEAR (lit)
```

## Controls
| Control | Does |
|---|---|
| **Speed** (the encoder) | Swell rise: how fast the envelope climbs, 2 ms to 10 s. The click toggles between a quick 49 ms and a slow 0.41 s |
| **Pitch** (the encoder) | Swell fall: how fast it sinks back, 10 ms to 30 s (the click = 1.2 s). The Pitch jack moves it |
| **Start** | Pre-delay: 0 to 1 s before the reverb starts (curved: a quarter of a second at noon) |
| **Size** | Room size. The delay lines glide to a new size instead of jumping, so a big change bends the tail's pitch a little, like a tape speeding up or slowing down, and never clicks |
| **Density** | Diffusion: anticlockwise = a tight, grainy onset, clockwise = a soft wash that blooms in slowly |
| **Overlap** | Decay: 0.2 to 60 s. In Collapse, past about 4 o'clock the space feeds itself and never quite dies |
| **Blend** | Dry / wet: fully anticlockwise = the input untouched, fully clockwise = only the reverb |
| **Window** | Damping: bright (anticlockwise) to dark: how fast the high frequencies die away in the tail |

| Button / jack | Does | LED |
|---|---|---|
| **Record** | Reverse pre-delay: the pre-delay plays its window backwards (Start sets the window, at least 40 ms), so every sound swells in reversed before the reverb takes it | lit = on |
| **File** tap | The next space (see below) | — |
| **File** held (1 s) | The next envelope mode (see below) | — |
| **Source** tap | A swell: one rise and fall of the envelope, in every mode. Hold Source for the alt layer, as always | flips each tap |
| **Reset** | A burst: a short blast of noise straight into the tank (Window colours it), so the space blooms even with no input | — |
| **Reset** held (1 s) | Clear: the tank empties at once | — |
| **Freeze** | The tank holds forever and the input stays out, but the envelope still moves the space: a frozen chord that warps, darkens and breathes with what you play | lit = on |
| **Source** jack | A gate = a swell | — |
| **Reset** jack | A trigger = a burst (a gate held over a second clears the tank, as the button does) | — |
| **Record** jack | A gate turns reverse on or off, as the button does | — |
| **Freeze** jack | A gate turns freeze on or off, as the button does | — |

A Source tap fires when you let go of the button (the firmware toggles Source on the release).

## Spaces (File tap)
| Space | Character |
|---|---|
| **Cavern** | Enormous and dark, slowly dissipating: long lines, heavy diffusion, a slow gentle drift |
| **Mist** | Highly diffused and moving, almost granular: the lines wander and smear into a haze |
| **Chamber** | Short, dense and metallic: short lines that ring, bright and still. Long decays make it a resonator |
| **Labyrinth** | Paths from 17 ms to 0.3 s through a slowly turning network: a wide space whose colour keeps shifting |
| **Erosion** | Degraded and saturated: each line runs through a wandering sample-rate reducer, truncation and drive, with tape-like wow and flutter. Its tails crumble away (frozen, it slowly erodes too) |
| **Collapse** | Unstable: its own energy stretches the room, and once it gets loud it collapses to silence, then blooms again. With Overlap past 4 o'clock it feeds itself |

Changing space carries the tail over: it swoops into the new room in about half a second.

## Envelope modes (File held)
| Mode | The envelope follows |
|---|---|
| **Input** | The input's level above the threshold (alt Pitch): louder = higher. Rise and fall set how quickly it follows |
| **Wet** | The reverb's own level. With a positive amount on the decay or size it can feed itself into a runaway (the tank is bounded, so it never blows up); with a negative one it steadies itself |
| **Triggered** | One rise and fall each time the input crosses the threshold, or Source fires |
| **Cycling** | Rise, fall, again, at the rise + fall times: a slow LFO for the space. Source restarts it |

The instrument loads in Cavern with the Input mode.

## Alt layer (hold Source)
| Control | Does | Default |
|---|---|---|
| alt **Start** | Pre-delay amount: how far the envelope moves the pre-delay (clockwise = longer as it rises, anticlockwise = shorter) | noon = none |
| alt **Size** | Size amount: how far the envelope moves the room size | noon = none |
| alt **Density** | Diffusion amount: how far the envelope moves the diffusion | noon = none |
| alt **Overlap** | Decay amount: how far the envelope moves the decay | noon = none |
| alt **Blend** | Mix amount: how far the envelope moves the dry / wet mix | noon = none |
| alt **Window** | Damping amount: how far the envelope moves the damping | noon = none |
| alt **Pitch** (encoder) | Swell threshold: -54 dB (fully anticlockwise, the default) to -6 dB. Quieter sounds than this don't move the envelope | -54 dB |
| alt **Speed** | Input gain: the module's own, as always | — |

The six knobs are attenuverters: noon (with a little dead zone) = no modulation, clockwise = the envelope pushes the
setting up, anticlockwise = it pulls it down, the ends = across the whole range. Alt values only count once you
move the knob. Clicking Pitch while holding Source puts them all back to noon.

## Quick start
1. Patch a sound into the inputs (drums or plucks show it best). Load `29_sc_billow` and wait for SuperCollider (5 to
   10 s).
2. **Blend** at noon, **Overlap** at noon, **Size** at noon: a plain reverb. Tap **File** to hear each space.
3. Hold **Source** and turn **Size** fully anticlockwise, alt **Size** fully clockwise: now every hit makes the room
   grow, and it shrinks back over the fall time (**Pitch**).
4. Hold **Source**, turn alt **Overlap** anticlockwise, and turn **Overlap** up: loud passages get a short, tight
   reverb, quiet ones bloom into a long tail.
5. Press **Reset** with no input: a burst of noise blooms in the space. Hold **Reset** a second: silence.
6. Press **Freeze** after a chord, then keep playing: the frozen chord moves with your playing.
7. Hold **File** a second for the Cycling mode: the space breathes on its own at the Speed and Pitch rates.

## Some settings
| To get | Try |
|---|---|
| A room that expands after each hit | Size low, alt Size clockwise, a slow fall (Pitch up) |
| A breathing reverb (loud = short, quiet = long) | Overlap high, alt Overlap anticlockwise, Input mode |
| Melting percussion | alt Density clockwise, alt Window clockwise, Mist |
| Acoustic instability | Wet mode, alt Size clockwise, alt Overlap clockwise, Collapse |
| Reverb only after the note (a swell) | Blend low, alt Blend clockwise, a slow rise (Speed up) |
| A geophone (taps into a huge resonance) | Chamber or Cavern, Overlap high, Triggered, alt Size clockwise, a contact mic or taps into the input |

## Notes
- Every modulation is smoothed, and the room size glides at a capped rate, so even a fast envelope bends the space
  rather than stepping it. A full sweep of Size takes a few seconds in Cavern and is quicker in Collapse, which bends
  the most.
- Nothing in the tank can blow up: a soft limit inside the network and a limiter on the output keep the wildest
  settings (Wet mode feeding the decay, Collapse at full Overlap) loud but finite.
- The SC log (`neb_sclog.txt`, via `zz_sc_log`) records every change of space, envelope mode, reverse, freeze and each
  clear, and the CPU after 20 seconds.
