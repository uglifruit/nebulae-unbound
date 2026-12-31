# sc_helix: design notes

Built 2026-12-31. The owner asked for "another idea to use the rotary encoders (as fully rotary)"; Helix was the pick
("Make it! Helix is a great name"). Patch `sc/30_sc_helix.scd`, tests `tools/sc_helix_tests.py`, guide
`docs/manual/19u_sc_helix.md`, start card `docs/manual/start/sc_helix.md`.

The point: a pot has end stops, an encoder doesn't. Shepard-Risset tones are the one sound that can use a wheel with
no end, so both encoders are used as true rotations, never as positions.

## Walk-through (2026-12-31: the pitch, then one round, all recommended)
| # | Question | The owner's answer |
|---|---|---|
| 0 | The pitch: Speed = the chroma wheel (endless glide), Pitch = the circle of fifths, the panel sketched | "Make it!" |
| 1 | One Speed detent | **10 cents, accelerating** (to about an octave a turn) |
| 2 | Voice | **A drone; Reset accents** (a strike) |
| 3 | Record | **Cruise**: keeps gliding at the speed it had; Speed then sets the cruise speed |
| 4 | Input | **Through the helix**: octave copies that climb with the wheel |

## Decisions made while building (for review)
| # | Decided | Why / alternatives |
|---|---|---|
| 1 | **Each voice = 10 octave components from C0 (16.35 Hz) to 16.7 kHz**, amplitude = a Gaussian bell on log frequency (Start = centre 80 Hz – 2.5 kHz, Size = width σ 0.35 – 3 octaves) × a one-octave sin² taper at each end of the stack | The taper makes each oscillator silent where it wraps from the top to the bottom, so the endless glide is seamless whatever the bell. Position 0 = C, so the tuning is exact |
| 2 | **Each oscillator keeps its own phase**: its frequency is fLow · 2^wrap(k + p); the wrap happens at zero amplitude | No swapping of oscillators, no phase jumps |
| 3 | **sclang keeps the helix position in cents (a double), unbounded; the synth gets each voice's position mod 10 octaves and smooths it as cos / sin (Lag 30 ms) → atan2** | A position that only grows would lose float32 precision in the synth; a wrapped value smoothed by Lag would glide back through 10 octaves at each wrap. On a circle it does neither (tested after a million octaves) |
| 4 | **The chroma wheel: 10 cents a detent, × (1 + 5 · clip((rate − 8) / 20)) → 60 cents a detent at 28 detents a second** | The owner's pick. The acceleration starts at 8 because the gesture estimator can read a slow turn at up to twice its speed (a slow turn measured 462 cents for 300 with the onset at 4) |
| 5 | **Steps read by sc_friction's gesture estimator** (copied, with one added line: the accepted steps' signed count) | It fills the counts uf2_17/18's sender drops (uf2_19 sends them all) and rejects detent chatter; "turning" = the estimator still has a rate (it holds between a slow turn's steps) |
| 6 | **Flywheel (Overlap): coasting from the speed of the last step, decaying with τ 0.1 – 10 s, at rest below 0.5 cents/s**; fully anticlockwise = no coast | The speed is taken on a step: the estimator's rate fades out after the last one |
| 7 | **Cruise (Record)**: the speed at the press (turning or coasting); while cruising each detent changes the cruise speed by the wheel's cents a detent (per second); off = stop | Hands-off endless rise; Speed stays the one control |
| 8 | **Speed jack (uf2_20 `speedcv`) = a glide, ±2400 cents/s at ±5 V, deadband 0.03** | With `speedsteps,hold` the Speed position stays put, so the jack arrives alone |
| 9 | **The key wheel: 4 raw steps = a detent = one step; File = fifths / diatonic (degrees of C major, diatonic chords) / whole tone / minor thirds / chromatic** | The sketch had File = scale; a "wheel" of steps reads better on a wheel |
| 10 | **Voice leading: the permutation of the new chord's notes onto the voices with the least total movement; a tritone goes the way the wheel turned**; glide alt Density (0.2 s default) | With Shepard voices only the pitch class matters, so every move is at most a tritone |
| 11 | **Chords (Density): unison, fifth, major, minor, seventh, cluster**; diatonic wheel builds them from the scale | — |
| 12 | **Brake (Freeze): the glide, coast and cruise wait; key and chord changes wait for the release; the Pitch jack still transposes; turning while braked is discarded** | "Holds the chord" (the sketch) |
| 13 | **Partials (Window): `SinOscFB` (feedback to 1.2 at noon, reduced above 2 kHz against aliasing), then an inharmonic partial at ×2.756 to the bell** | A second bell partial (×5.4) was cut for CPU (10.7 → 9.2 % of the PC) |
| 14 | **The input helix: per voice two `PitchShift` copies an octave apart on a two-octave window, weights sin²(π p / 2)**, each wrapping at weight 0 | Two copies per voice are the minimum for a seamless endless shift. Source = copies on every chord tone (8 shifters), unlit = the root only (2) |
| 15 | **Four synths: hx_core (voices; positions and levels to control buses) → hx_in / hx_harm (the input copies, paused 0.25 s after they fall silent: Blend fully anticlockwise / Source unlit) → hx_out (Blend, room, soft clip)** | The shifters cost about as much as the voices |
| 16 | **Strike (Reset): +1.5× level and the bell 1.2 octaves brighter, decaying 0.9 s** (alt Size = depth) | The owner's "drone; Reset accents" |
| 17 | **Without uf2_17: Speed's position differences turned back into raw steps (0.001 · n³ a pass); without uf2_18: Pitch only transposes** | Logged at 4 s |
| 18 | **Stick name `30_sc_helix.scd`** (SC bank, after billow); nickname SHEPARD TONES | — |

## Tests (`python tools/sc_helix_tests.py`, 2026-12-31: all pass)
| Part | Result |
|---|---|
| logic | 10 slow detents = 100 cents; 40 fast = ~2360; there and back = 0; uf2_18's dropped counts give the same climb as uf2_19's; flywheel off stops dead, on coasts then rests; cruise from a turn, from rest (0), set by Speed (12 detents = 120 cents/s, an octave in 10 s), off stops; the jack; the brake (turning and the key wheel ignored, a cruise paused by the jack); a fifth = G major, voice leading C E G → B D G; twelve fifths home; diatonic ii / V7 / vii°; whole tone / minor thirds / chromatic; File; tritone ties; chords; changes wait while braked; the Pitch jack; alt pickup; exact after a million octaves; the messages |
| seam | the Speed jack climbing 9 octaves: level swing 0.24 dB, no clicks at the wraps (second difference as standing), the spectrum one octave on = the same (correlation 1.000; half an octave on 0.67), rising at the jack's rate (1.0341 / 1.0342 in 50 ms) |
| pitch | C4 −0.0 cents, +30 slow detents = Eb4, the jack +7 = Bb4 (each within 3 cents); a narrow bell: one octave 35 dB over its neighbours |
| chord | C major = C E G, one detent = G major = G B D (≥ 99 % of the energy), no clicks in the voice leading |
| strike | +3.2 dB, back to the drone by 1.2 s |
| input | at the start the input as it is; half an octave on two copies (311 / 622 Hz within 4 dB: PitchShift spreads its up-shifted copy of a pure tone a little more), the original 46 dB down |
| motion | a flick coasts, cruise keeps moving, brake and cruise off stand still, no clicks |
| levels | every chord and timbre at rms 0.125 – 0.157, peak 0.56 |
| stress | 30 s of every control, spins, the jack, the key wheel and buttons at random: finite, peak 0.62 |
| module | seam and stress through **the module's own scsynth under qemu**: the same checks pass, the seam within 3e-4 of the PC's render |
| live | boots (server muted, maxLogins 4), every control over the firmware's OSC encoder, the log in order, **CPU 9.2 % of the PC** with four voices and the harmonised input (the shifters pause when unused) |

## Not done / to hear on hardware
- CPU on the Pi 4 with everything on (9.2 % of the PC is above harmonium's 8.3 %); if it struggles, N = 9 octaves
  or three voices.
- Whether 10 cents a slow detent and the acceleration feel right; the flywheel's range.
- The canon-per-tonos illusion (twelve fifths sounding higher, not home) depends on the voice leading; with the
  shortest moves it doesn't climb on its own.
- The gate out (an SC patch can't drive it): a pulse per octave climbed would be a natural extension.
