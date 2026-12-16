# sc_turntable (SuperCollider): design and decisions

Built 2026-12-16, the second of the owner's norns round 2 shortlist (docs/INSTRUMENT_IDEAS.md). After the norns
scripts turntable and rpmate: **ideas only**, no code. Guide: `docs/manual/19g_sc_turntable.md`. Patch:
`sc/16_sc_turntable.scd`. Tests: `tools/sc_turntable_tests.py`. Firmware: uf2_12 (the `records/` folder).

## Decided with the owner (walk-through, 2026-12-16)
| Step | Decision |
|---|---|
| Record | Stick files + your input: File = the next file, Record = cut a dubplate, File held = back to the dubplate; the record loops at its end |
| **Files** | **The owner, while it was being built:** "files in own folder on stick, rather than mandatory preload": a `records/` folder (firmware uf2_12), not the stick's root, which every Csound instrument loads whole |
| Scratch | The hand on Start (knob or CV; it lets go when it rests) + scratch patterns on Reset, one beat each, chosen by Speed |
| Knobs | Layout A: Pitch = the deck's pitch, Size = motor torque, Density = loop, Overlap = wear, Window = the mixer's filter, Blend = crossfader. Alt: hand range, warp, pattern length, rumble/hum, filter resonance, your input |
| Buttons | Freeze = motor, File = next / held = dubplate, Record = cut a dubplate, Source = needle drop, Reset = a pattern |
| Patterns | baby, forward, chirp, tear, scribble, transformer, flare, crab, random (Speed, bottom to top) |
| Length | Up to the first 3 minutes of a file |

## Decided while building (to review)
| # | Decision | Alternatives |
|---|---|---|
| 1 | **SuperCollider, not Pd** (the shortlist said Pd). Pd's `soundfiler` stops the audio while a file loads, and its float32 table index loses sub-sample precision past ~2^22 samples (a 3-minute record is 8.6 M). SC loads in the background (`Buffer.readChannel`), and `PlayBuf` keeps a double-precision phase | Pd with 45 s records |
| 2 | **Everything is a rate**: motor, hand and patterns all set the platter's speed, `PlayBuf` integrates it. A `Phasor.kr` (double state) tracks the needle block by block for the loop and the wraps; at a wrap or a drop one of two `PlayBuf`s jumps there and they crossfade (4 ms) | `BufRd` on an integrated phase (float32: too coarse past 2^22) |
| 3 | **The motor**: a linear ramp to its speed (constant torque, as a real deck), start 0.08–2.5 s and stop 0.3–4 s from Size; Pitch scales the motor only, by 2^((pitch − 0.6) × 5) (1V/oct) | an exponential approach |
| 4 | **The hand**: sclang decides when it holds the record: Start moving more than 0.006 from where it was last seen grabs it, 0.15 s of rest lets go, so knob and CV noise never hold the platter. While held, the platter's speed = the hand's speed × the range (1 s a turn; alt Start up to 4 s). On release it ramps from the hand's speed back to the motor's | absolute position following (a jump when grabbing) |
| 5 | **Smoothing the hand**: the knob arrives in steps (5.3 ms on the module); a one-pole lag left the speed pulsing at the step rate, an FM buzz that pulled the tone's peak 100 Hz off in the test. Now `Lag2` (two poles of 7 ms): sidebands −36 dB in 5.3 ms steps, 14 ms behind the hand | — |
| 6 | **Patterns** are a hand path (record seconds, sine segments) and a fader (0/1, 3 ms edges) over the pattern, sent as two 48-segment envelopes; the platter's speed = the path's slope. Every path ends where it began. Clicks are 25 ms. The beat = the time since the last Reset gate (under 2 s), else the last one (0.5 s at load); a gate while a longer pattern runs is ignored unless it is in its last 15 % | patterns that follow the knob hand |
| 7 | **Loop**: Density above 0.02 latches the needle's place; the groove runs from there for 20 s → 0.08 s (exponential), never past the record's end | a groove centred on the needle |
| 8 | **Wear**: crackle (dust clicks through 1.2 kHz high-pass) and hiss whose amount follows the platter's speed, wow at the platter's turning rate (0.556 Hz × speed), a low-pass 20 → 7 kHz. Warp (alt Size) is a bigger wow; rumble (35 Hz brown noise, with the motor) and 50/100 Hz hum on alt Overlap | static noise |
| 9 | **Filter**: RLPF 15 kHz → 80 Hz left of centre, RHPF 20 Hz → 8 kHz right, resonance on alt Window. RLPF/RHPF blow up when freq × rq nears Nyquist (the first draft, 20 kHz at rq 1.4, produced 10^22), so rq is held under 19 kHz / freq | — |
| 10 | **Crossfader**: `lincurve(−4)`, a fast cut-in (a third of full level at 0.1) | linear |
| 11 | **Dubplate**: a 45 s stereo buffer, cut from the input while you hear it; under 0.25 s is dropped; it lasts until the next load | saving to the stick |
| 12 | **File**: needle lifts (30 ms fade), the record changes, the needle drops at the top; mono files play on both sides; a file's buffer is freed a second after the next replaces it; the first record goes on at load | an empty platter at load |
| 13 | Edges in the first second after load are ignored, as in Radio and the acid line | — |

## Firmware uf2_12
uf2_11 + one entry in `stickfolders.FOLDERS`: `("records", "records")`. The stick's `records/` is mirrored to
`/home/alarm/records/` at each instrument load, like `radio/` and `words/`. Files changed: `stickfolders.py` and the
VERSION line (compared file by file with uf2_11's archive). Tests: 129 logic (1 new:
`test_records_folder_mirrored_too`), 15 build, `tools/py2check.sh` (Python 2.7.18) 43 files clean, crashwatch 20/20.

## Tests
`python tools/sc_turntable_tests.py` (syntax, logic, nrt, buttons):
- **logic (11):** every pattern's path from 0 back to 0 within 0.35 s in 48 segments, lasting the pattern; the
  fader's cuts per pattern; Speed's zones and random; pattern length; the records folder.
- **nrt (23):** the motor to speed, Pitch, spin-up and stop at both torques, the hand forward and backwards, letting
  go (motor off: stops; on: back to speed), the hand in 5.3 ms steps without buzz, patterns only while they run,
  forward's cuts, transformer's stutter, the locked groove, needle drop, a new record, the filter, wear that stops
  with the record, everything moving bounded.
- **buttons:** load, File tap/hold, a dubplate, Freeze, Source, Reset, the hand grabbing and letting go, the
  first-second guard, through the firmware's OSC sender. CPU on the PC 2.4 %.
- `python tools/sc_osc_tests.py sc/16_sc_turntable.scd`: all 10 controls reach the synth.
