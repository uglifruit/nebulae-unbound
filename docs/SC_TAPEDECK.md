# sc_tapedeck (SuperCollider): design and decisions

Built 2026-12-16, the third of the owner's norns round 2 shortlist (docs/INSTRUMENT_IDEAS.md). After the norns
script tapedeck: **ideas only**, no code. Guide: `docs/manual/19h_sc_tapedeck.md`. Patch: `sc/17_sc_tapedeck.scd`.
Tests: `tools/sc_tapedeck_tests.py`.

## Decided with the owner (walk-through, 2026-12-16)
| Step | Decision |
|---|---|
| What | Effect + wearing loop: the input always runs through the tape; Record makes a loop that wears on every pass |
| Transport | Yes: tape stop/start on Freeze (lit = running), the motor's speed on a knob |
| Knobs | Layout A: Start drive, Size wow, Density flutter, Overlap wear, Window age, Blend mix (input ↔ loop), Pitch the loop's tape speed, Speed motor. Alt: hiss, dropouts, compression, loop length limit, stereo, echo |
| Buttons | Freeze transport, Record loop, File tape type (reel-to-reel, cassette, VHS, dictaphone, wire recorder), Reset glitch, Source overdub |

## Decided while building (to review)
| # | Decision | Alternatives |
|---|---|---|
| 1 | **SuperCollider** (the same motor and rate machinery as the turntable) | Pd, Csound |
| 2 | **Freeze follows its LED**: lit = running, so the deck loads stopped and silent until Freeze is pressed (as agreed; the turntable's motor works the same way) | unlit = running |
| 3 | **The tape stop is the studio kind**: the tape records at speed into a 12 s buffer, the play head runs at the motor's speed and falls behind; back at speed it reels back in with a 30 ms crossfade. While stopped the play head stays put, so a restart resumes where it stopped (up to 11 s) | a physical record/play head pair (a short gap stops almost nothing) |
| 4 | **Motor**: a linear ramp, start 0.08–2 s, stop 0.15–3 s (Speed) | — |
| 5 | **Tape types** set bandwidth, low cut, head bump, hiss, base wow and flutter, drive and width; the knobs add on top. Base flutter is realistic (0.05–0.7 % pitch swing); the first draft's was 0.7 % on a cassette before the knob and made sidebands as loud as the note | — |
| 6 | **Drive**: compression (alt Density) → gain 1–14 × the type's → tanh with a little bias (even harmonics) → level compensation | — |
| 7 | **Wow** 0.55 Hz sine + slow noise, up to 6 ms of delay swing (≈ 2 % pitch); **flutter** 7.3 Hz + noise, up to 0.1 ms more (≈ 0.5 %) | — |
| 8 | **Age** narrows the bandwidth to 15 % of the type's (two low-passes) and triples the hiss | — |
| 9 | **The loop**: up to 60 s stereo; recorded from the taped input; each pass the read sample is worn and written back at the same place: a saturation that fades in with Wear (so Wear 0 writes back exactly), a one-pole low-pass, −0.004 × wear in level, and holes (LFNoise-gated) that write themselves into the tape and so grow. The play head runs at motor × 2^((pitch − 0.6) × 5) | wear only on playback (no growing holes) |
| 10 | **Overdub** adds the taped input (× 0.7) into the write-back | — |
| 11 | **Glitches** (Reset, random): dropout (80 ms dip), crinkle (fast wobble + crackle, 150 ms), skip (a 60 ms stutter) | — |
| 12 | **Hiss and the tape noise stop with the tape**; hum and echo don't depend on it | — |
| 13 | Found: a SynthDef with both `rec` and `t_rec` controls breaks SynthDesc's message function ("argument 'rec' already declared"): the trigger is `t_newloop` | — |

## Tests
`python tools/sc_tapedeck_tests.py` (syntax, nrt, buttons): **nrt (21)**: loads silent, runs, stops (snappy and
slow), restarts and catches up with the input, drive (3rd harmonic +28 dB), wow, flutter (sidebands under the note),
age, the loop keeps its 440 Hz while the input has moved to 660, the loop's tape speed, wear on/off (on: rms
0.20 → 0.03 after 17 passes; off: unchanged), overdub, a dropout, hiss that stops with the tape, the dictaphone in
mono, everything moving bounded. **buttons**: Freeze, Record and the loop's length, the five types, a glitch, the
first-second guard. `python tools/sc_osc_tests.py sc/17_sc_tapedeck.scd`: 13 controls. CPU on the PC 3.5 %.
