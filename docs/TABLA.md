# tabla (Csound): design and decisions

Built 2026-12-16, the fifth of the owner's norns round 2 shortlist (docs/INSTRUMENT_IDEAS.md). After the norns
script tambla's tabla-inspired cycles: **ideas only**, no code. Guide: `docs/manual/17iq_tabla.md`. Instrument:
`instr/tabla.instr`. Tests: `tools/tabla_sim.py`.

## Decided with the owner (walk-through, 2026-12-16)
| Step | Decision |
|---|---|
| Role | Taal cycles that vary: the theka, with fills (dugun/chaugun), a tihai landing on sam, a stronger sam |
| Taals | Six on File, each from the next sam: teental 16, jhaptaal 10, rupak 7, ektaal 12, keherwa 8, dadra 6 |
| Tuning | Pitch / 1V/oct = the dayan's Sa (click C#3, the same CV as tanpura), a knob = bayan bend (gamak) |
| Engine | Csound, modal synthesis |
| Clock | One Reset pulse = one beat (matra); own tempo on Speed without one; a pause, then a clock = sam |
| Knobs | Layout A: Start variation, Density laya of the fills (2x → 3x → 4x), Size bayan bend, Overlap ring, Window stroke, Blend room, Pitch Sa, Speed tempo. Alt: sam accent, bayan level, swing, humanise, stereo, input |
| Buttons | Record tihai, Freeze hold (the same cycle), Source to sam, File next taal, Reset clock |

## Decided while building (to review)
| # | Decision | Alternatives |
|---|---|---|
| 1 | **Bols → strokes**: Dha = Na + Ge, Dhin = Tin + Ge, Dhi = Tun + Ge, Na/Ta = Na, Tin, Tun, Te/Ti and Re/Ra (closed dayan), Ge (open bayan), Ka/Ke/Kat (closed bayan). In khali beats a fill's open bayan becomes closed (Dha → Ta …) | — |
| 2 | **The dayan**: five harmonic modes (1, 2.003, 3.008, 4.015, 5.03 × Sa: the syahi's near-harmonic overtones) with per-stroke weights (Na bright at the 2nd, Tin and Tun strong in the fundamental) and ring times (0.35–1.6 s open, 25–70 ms closed), × the Ring knob (1 → 0.15). An impulse softened by a one-pole (1.2 → 12 kHz, Window) excites `mode` filters; closed strokes add a band-passed click | samples (fixed pitches) |
| 3 | **The bayan**: four membrane modes (1, 1.59, 2.14, 2.65 × 92 Hz, following Pitch at half the interval); Ge rings ~1.1 s and bends up 0–7 semitones (Size, a random depth 60–100 %) 30 ms after the stroke, then back; Ka is a short thud | a bayan tuned to Sa |
| 4 | **Choke**: a closed stroke damps the same drum's ringing (a counter per drum; older strokes fade over ~40 ms) | — |
| 5 | **Levels**: `mode`'s impulse response doesn't depend on Q, so each mode is scaled by 1/f only (the first draft also divided by the ring time: long rings came out quieter); × (f/f0)^0.4 so the level holds across Pitch; output clip by tanh above 0.95. Peaks 0.50–0.53 at the defaults, with any ring, touch, room or dense fills | — |
| 6 | **Fills** (Start, Density): at each sam a plan per beat (not sam or the beat before it): a fill with probability 0.85·Start², laya weights (1−D)², 1−(1−D)²−D², D² for 2/3/4 strokes; 8/6/8 phrases per laya. Freeze keeps the plan | per-beat chance live |
| 7 | **Tihais**: four shapes (TiRaKiTa Dha with 4-quarter gaps; DhaGe TiRaKiTa Dha; a slow Dha Ta Dha; Dha Ge Na Dha Te Dha), one at random; the last stroke of the third phrase is the sam (played by the theka's sam). Aimed at the next sam if it fits after the current beat, else the one after | chakradar |
| 8 | **Clock**: pulses 40 ms–4 s apart, averaged when steady (contour's); the beat fires on the pulse, its strokes at fractions of the measured period. Free-running: Speed 40–240 BPM (40·6^speed) | 16ths in |
| 9 | **To sam**: free-running = now; clocked = the next pulse. **File** and **Record** edges in the instrument's first second are ignored | — |
| 10 | **Swing** (alt Density) delays the half-beat strokes up to 16 % of a beat (quarter positions 8 %); **humanise** (alt Overlap) ±15 ms and ±30 % velocity at full | — |
| 11 | A line per beat (`giLog = 1`, off on the module) for the tests: abs beat, beat, taal, fill laya, tihai flag | — |

## Tests
`wsl python3 tools/tabla_sim.py` (Csound 6.18): theka (16 beats round, a stroke on each, on time; khali without
open bayan −25 dB; level), tuning (Na's partials on C#3's harmonics; Pitch +1 V an octave up), clock (a stroke on
each pulse, worst 2 ms; a pause, then pulses = sam), taals (the six in turn from their sams), fills (Start, Density
2/4, never on sam, Freeze repeats, unlit changes), tihai (lands on sam; its strokes just before; the theka goes on),
tosam, sound (Size bends Ge 92 → 132 Hz; Overlap chokes the ring), sweep (60 s, everything moving: bounded, no NaN).
`python tools/tabla_sim.py m609`: compiles and plays in 6.09.1. **The module's own Csound 6.11 under qemu**
(`firmware/dist/tabla611/`, `cs611_tabla.sh`): 60 s with everything moving, tihais and taal changes: clean exit (no
heap errors, the check that caught morph). CPU: 79 s of CPU for 60 s under qemu against morph's 413 s for 70 s, so
roughly 0.16x the factory looper (morph is 0.71x).
