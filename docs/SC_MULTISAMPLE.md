# sc_multisample (SuperCollider): design and decisions

Built 2026-12-19, the last of the owner's norns round 2 shortlist (docs/INSTRUMENT_IDEAS.md). After the norns
scripts timber and mx.samples: **ideas only**, no code. Guide: `docs/manual/19j_sc_multisample.md`. Patch:
`sc/19_sc_multisample.scd`. Tests: `tools/sc_multisample_tests.py`. Firmware: uf2_15 (the `samples/` folder).
Demo set: the Philharmonia Orchestra's clarinet, converted by `tools/ms_convert.py` (the owner's download).
Gate length: firmware uf2_16 (`resetgate`).

## Decided with the owner (walk-through, 2026-12-16)
| Step | Decision |
|---|---|
| Engine | SuperCollider |
| Files | `samples/<instrument>/` on the stick, files named by note (`C3.wav`, `F#2.wav`, `Bb4.wav`; `_v1`.. velocity layers, `_rr1`.. round robins); missing notes pitched from the nearest; a firmware folder copier with subfolders, as `display/`. The owner records their own sets |
| Playing | Gates on Reset at 1V/oct, 8 voices, the oldest stolen |
| Knobs | Layout A: Density = velocity (knob + CV), Size = release, Overlap = attack, Window = tone (opens with velocity), Start = sample start, Blend = space, Pitch = note, Speed = octave transpose (none between the clicks) |
| Buttons | File = next instrument (held 1 s = previous), Freeze = sustain pedal, Record = sample your input as a new instrument tuned to Pitch's note (RAM only), Source = round robin on/off |
| Alt | detune spread, voices 8 -> 1, velocity curve, loop sustain, filter resonance, input mix |
| Demo | **2026-12-19, the owner:** "here is a folder of well labelled Clarinet samples (Philharmonia Orchestra). Can you convert/use those to make a demo instrument" |

## Decided while building (to review)
| # | Decision | Alternatives |
|---|---|---|
| 1 | **Which alt knob does what**: alt Start = loop sustain, alt Size = voices, alt Density = velocity curve, alt Overlap = detune and spread, alt Window = resonance, alt Blend = input; each next to the main control it bends | the listed order on Start..Blend |
| 2 | **Notes**: the click = C3 (as sc_pattern and sc_series), Pitch 0.2 = an octave, rounded to the semitone and read at the gate; C4 = middle C in file names | continuous pitch |
| 3 | **Speed**: none between the clicks (0.36-0.64: Speed's clicks are at 0.375 and 0.625), -1 below 0.36, -2 below 0.2, +1 above 0.64, +2 above 0.8 | — |
| 4 | **File names**: split at `_` and spaces; the note is the first part like `C4`, `F#2`, `Bb4`, `c-1` (E#4 = F4 allowed); `v2` / `rr3` parts anywhere; other words ignored; a file with no note is left out | a fixed pattern only |
| 5 | **The nearest sample**: by semitones; a tie takes the one below (pitched up). Velocity picks the layer by equal slices (2 layers: under 0.5 / over); each note's own layer count | velocity ranges in the name |
| 6 | **Level**: −30 dB at velocity 0 to 0 dB at 1 (in dB, so it feels even), raised to a power 1 -> 4 by alt Density; on top of the layer's own loudness | linear amplitude |
| 7 | **Tone**: an RLPF 150 Hz -> 19 kHz on Window, two octaves darker at velocity 0; resonance on alt Window (rq 1 -> 0.15, held under 19 kHz / freq: RLPF blows up near Nyquist, as found in sc_turntable). Window, its alt and Size reach sounding notes | latched per note |
| 8 | **Voices**: one synth per note, `BufRd` (cubic) on a `Sweep` from the start (exact to well past 30 s), then for loop sustain a `Phasor` (double) over the sample's end; a 5 ms fade at the sample's end when not looping, then the voice frees itself. A stolen voice is released in 10 ms (`gate -1.01`). Mono and stereo files each have their own SynthDef (mono loads half the memory) | `PlayBuf` (can't loop a region) |
| 9 | **Loop sustain** is a plain loop over the last 60 % -> 5 % of the sample (at least 2048 frames), no crossfade: smooth on steady sustains, a click on others | a crossfaded loop (two heads) |
| 10 | **Detune and spread**: each note ±30 cents × alt Overlap at random and panned ±0.7 × it | fixed spread |
| 11 | **Gates**: one gate line, so one note is held at a time; others ring in their release or on the pedal. Freeze up releases every pedal-held note. **Hardware 2026-12-19:** the firmware's `reset` is a 10 ms pulse per rising edge (`digitaldata.output_period`), so every note was released 10 ms in (both clarinets sounded alike, soft notes vanished) -> firmware uf2_16 sends `resetgate`, the real level (owner's pick); on older firmware each pulse plays the whole sample (no loop) | a one-shot player |
| 11b | **The pitch catch**: on the module the note was a step behind a sequencer (the pitch arrives with the gate's pass or the next). A note now starts 12 ms after its gate (2 poll passes); a gate that ends first still plays its note, released at once | start at once and retune for 12 ms (the wrong sample when the root changes) |
| 12 | **Loading**: a new instrument loads in the background (16 files, then a sync) while the old one plays; its buffers go 6 s later. File taps during a load used to be ignored (hardware 2026-12-20: "FILE doesn't seem to get to other sample sets"; the clarinet's 185 files take seconds on the card): now they move a target and the load goes on to it, skipping the sets between; each load logs `ms_timing loaded in N s`. **The real cause** (the module's log via `instr/diag_sclog.instr`): "No more buffer numbers" on the second set. The firmware's `maxLogins = 4` leaves a patch 256 of the 1024 buffer numbers; the clarinet (185) plus the next set (185) don't fit while the old one waits 6 s to be freed, the load threw and `~loading` stayed set. Fix: `s.options.numBuffers = 8192` before boot (2048 each), and a buffer that can't be had is counted ("N NOT loaded"), not thrown. The clarinet loads in 1.3 s on the module, so slow loading wasn't it. The live tests now boot with `maxLogins = 4`; the old patch fails them as on the module. Each file up to its first 30 s, each instrument up to 600 s of audio (115 MB as mono floats); files past the budget are counted in the log line | load everything |
| 13 | **Your sample**: 20 s stereo, tuned to the note Pitch and Speed show when Record goes off, under 0.1 s dropped, and (hardware 2026-12-20: "pressing SAMPLE stops any sound", a silent sample had become the instrument) one that never reached −60 dB dropped too; it's the instrument after the last stick one (File from it = the first). The input is heard while sampling | saving to the stick |
| 14 | **No samples**: a built-in soft FM tone at C4 (2.5 s), so the instrument works out of the box | silence |
| 15 | Notes aren't logged on the module (the journal; only with `~msLog` in the tests); instruments, sustain, round robin and sampling are | — |
| 16 | Edges in the first second after load are ignored, as in the turntable and the acid line | — |

## On hardware: what went wrong and what fixed it
**Works on hardware, 2026-12-20** (the owner: "Yep. That works"): gates sustain, each note at its own step's pitch,
File steps through all five sets. It took three rounds:

| Round | The owner heard | The cause | The fix |
|---|---|---|---|
| 1 (2026-12-19) | Notes cut short, a step behind the sequencer, some missed; File seemed dead | The firmware's `reset` is a 10 ms pulse per rising edge, so every note was released 10 ms in (both clarinets sounded alike); the pitch arrives with the gate's poll pass or the next | Firmware uf2_16 sends `resetgate`, the real gate level; notes start 12 ms after the gate (decisions 11, 11b) |
| 2 (2026-12-20) | "Pressing SAMPLE stops any sound, and pressing FILE doesn't seem to get to other sample sets" | Guessed: File taps lost during a slow load; a silent recording made the instrument | File taps queue to a target; a sample that never reached −60 dB is dropped. Both kept, but File was still dead |
| 3 (2026-12-20) | "File STILL didn't change things" | **Measured**: the module's `sclang.log` (`instr/diag_sclog.instr`) showed "No more buffer numbers". The firmware's `maxLogins = 4` leaves each patch 256 of the 1024 buffer numbers; the clarinet (185) plus the next set (185) didn't fit, the load died with `~loading` set, and File was ignored from then on | `s.options.numBuffers = 8192` before boot; a buffer that can't be had is counted, not thrown |

Lessons (also in HANDOFF §6):
- The PC tests passed every time because they booted with `maxLogins` 1 (all 1024 buffers). The live tests now use the
  module's server options, and the round-2 patch fails them exactly as on the module.
- Round 2 guessed without the module's log and cost the owner a test. A patch's own log is now one instrument away:
  load `zz_sc_log` (Csound bank) straight after the SuperCollider instrument; `neb_sclog.txt` on the stick.

## The demo set (`tools/ms_convert.py`)
The owner's Philharmonia clarinet folder: 846 MP3s, D3 to C7, four dynamics (pianissimo, piano, forte, fortissimo)
in four lengths (0.25, 0.5, 1, 1.5 s), plus long notes and phrases. Converted twice: `clarinet` (the 1.5 s notes)
and `clarinet_short` (0.25 s), each 47 notes × 3-4 layers (185 files; 37 MB and 7 MB as 16-bit 48 kHz mono).
- Decoded with `miniaudio` (no ffmpeg on the PC), mono, 48 kHz; trimmed to the attack (2 ms before the first sample
  within 40 dB of the peak, 1 ms fade-in), the tail cut 60 dB down (10 ms fade); the dynamics' level differences
  halved (the player's velocity does the rest).
- **The labels are wrong for the loud high notes:** every fortissimo from C#5 up plays a semitone below its name
  (D5 ff is a C#5: −85..−97 cents by FFT peak and by harmonic product spectrum; the forte files are right). The
  converter measures every file, files one 70-130 cents off under the note it plays (22 files), skips one 69 cents
  from any note (F6 ff), and resamples out the rest (161 files, median 11 cents, up to 59 at the top). Afterwards
  every file is within 2.9 cents of its name (measured independently).
- **Not in git**: the output is in `firmware/dist/samples_demo/` (gitignored) and on the stick. Philharmonia's
  samples are free to use in music, not to pass on as a library, and the repository is public.

## The percussion kits (`tools/perc_convert.py`)
**2026-12-20, the owner** (Philharmonia's percussion folder, 39 instruments, 149 MP3s): "could they be laid out
chromatically for me". Unpitched, so no tuning: one sound per semitone from C3 up, each note with its own sample, so
each plays at its natural pitch (notes past the top borrow the last sound, pitched). A hand-written map in the
script, three instruments (File order after the clarinets):
- `percussion`: 40 single hits C3..D#6, ordered bass drums, surdo, djundjun, djembe, tom, snare, whip, wood, bells,
  tambourine, scrapers, shakers, ratchet, vibraslap, flexatone, spring coil, bell tree, triangle, cymbals, motor horn,
  squeaker, whistles (52 files, 41 s).
- `percussion_fx`: 36 long sounds C3..B5 (43 files, 170 s); `percussion_grooves`: 37 phrases C3..C6 (42 files, 228 s).
- A sound in several dynamics = that note's velocity layers. Levels: each note's loudest layer peaks at −3 dB, the
  softer layers keep half their difference. Files capped at 30 s (the player's limit), with a 2 s fade.
- Gates: a short gate cuts a hit at its end, so the guide says to turn Size up for one-shots (a 5 s release outlasts
  every hit). A one-shot mode per instrument was not built (it needs a marker the firmware's audio-only copy keeps).
- The map (`samples/PERCUSSION_MAP.txt`) is a text file, which the player and the firmware's copy skip.
- realset test: File steps clarinet -> clarinet_short -> percussion -> percussion_fx -> percussion_grooves, and 39 of
  42 test notes play their own sample (the 3 above each set's top borrow the last). CPU on the PC 1.5 %.

## Firmware uf2_15
uf2_14 + `stickfolders.AUDIO_TREES = [("samples", "samples")]`: the stick's `samples/` is mirrored to
`/home/alarm/samples/` at each instrument load with `mirror_tree` (subfolders, one summary line, files and folders
gone from the stick removed) but only its audio files, and keeping the audio folders' 300 MB free (`MIN_FREE`), not
the display's 50 MB. Files changed: `stickfolders.py`, the VERSION line. Tests: 140 logic (1 new:
`test_samples_tree`), 15 build, `tools/py2check.sh` 44 files clean, crashwatch 20/20, bootclock 12/12.

## Tests
`python tools/sc_multisample_tests.py` (syntax, logic, nrt, buttons, realset):
- **logic (16):** 13 file names (layers, round robins, spaces, flats, E#, non-notes refused); the map's order; the
  layer from velocity; the nearest sample and the tie; round robin only when on; no samples; Pitch and Speed to
  notes; voices; the level curve; loop lengths; the folder's instruments (hidden, empty and note-less left out);
  note names.
- **nrt (15):** pitch from the rate (523.3 Hz for A4 -> C5) and a 44.1 kHz file at its own pitch; the sample's end
  (silent, no click); loop sustain (in tune through the loop); attack; short and long release; the steal; the tone
  opening with velocity (17 dB more above 1.5 kHz) and dark; the room's tail; a stereo sample; eight voices with
  resonance and room bounded.
- **buttons:** through the firmware's OSC sender: load, the first-second guard, layers, round robin, voices piling
  up and stealing, sustain, File tap / hold, sampling, your sample playing, File from it. CPU on the PC 1.1 %.
- **realset:** the converted clarinet loads (185 samples, 388 s) and plays C3 .. C7; CPU 1.4 %.
- `python tools/sc_osc_tests.py sc/19_sc_multisample.scd`: the 2 output controls reach the synth.
- On this PC (2026-12-19) opening the microphone sometimes hangs scsynth's boot, so the live test boots with no
  input (sampling records silence); a busy PC can take minutes to start sclang (the test waits 3).
