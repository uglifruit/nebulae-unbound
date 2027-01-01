# Handoff: building the rest of the instrument shortlist

Written 2026-11-14 for the next Claude instance. **Read `CLAUDE.md` and `HANDOFF.md` first.** HANDOFF.md holds the
platform facts, the test recipes and the Pd checklist (§8), but its §2 status table dates from 2026-10-22. This
file brings the status up to date and gives you the build queue.

## 1. Where things stand (2026-11-14)
- **Git (updated 2026-12-26):** `main` is pushed to GitHub (`uglifruit/nebulae-unbound`) up to and including mutual
  and observatory; nothing is waiting to be pushed. Push only when the owner says so; an unrequested push was
  blocked once.
  `.~lock.Nebulae PD instruments.odt#` is untracked because the owner has their ODT open. Never commit it.
- **Firmware:** uf2_1 is on the module: a paged selector with Csound user / factory / Pd / SC banks, failure fallback
  for every engine, and Pearls' plugin folder. Its history and to-do list are in `docs/FIRMWARE.md`. No firmware work
  is planned for this queue.
- **stretch** (Csound, `instr/stretch.instr`) was built on 2026-11-13. It passed its offline tests (13/13 on 6.18,
  2/2 on 6.09) and is **waiting for the owner's hardware test**. **2026-12-25:** a Pi 3 user reported it reloading
  after 2-3 minutes: Csound 6.11's `tablewa` overran its 120 s (non-power-of-two) buffers, as in morph. Fixed with
  2^22-sample buffers (grab N now 5-87 s); old crash reproduced and fix verified on 6.11 under qemu (docs/INSTR.md).
- **chop** (Pd, `patches/09_chop.pd`) was built on 2026-11-14 after a full design walk-through. **Reworked
  2026-12-30** to the owner's notes into a clocked tape chopper: Speed = 1/2/3/4/6/8/12/16/32 divisions a bar,
  Start = mangle (near -> far from the playhead), Blend = the WAV itself <-> chop, Source = tape back to the start,
  no clock = a WAV is 16 beats, no onset detection; on a Pi 3 (no `[file glob]`) File tries 1.wav .. 32.wav
  (docs/CHOP.md). Offline tests `python tools/chop_tests.py` (15 scenarios) pass; **awaiting hardware**.
  Stick file: `firmware/dist/stage_chop/K_chop.pd` (Pd yellow page, Record).
- **2026-11-14, the owner (away from the keyboard): "Make auto decisions and carry on to next instruments for me to
  check."** So the builds after chop were designed without a walk-through: each design doc lists its decisions
  and the alternatives, for the owner to review before (or after) a hardware test.
- **vocoder** (Pd, `patches/10_vocoder.pd`) built 2026-11-14 that way (`docs/VOCODER.md`: 15 decisions to
  review). Offline tests pass (`python tools/vocoder_tests.py`, 10 scenarios). Stick file:
  `firmware/dist/stage_vocoder/L_vocoder.pd` (Pd yellow page, File).
- **topo kits** (Pd, `patches/11_topokits.pd`, a sibling: `06_topo.pd` unchanged) built 2026-11-14 the same way
  (`docs/TOPOKITS.md`). Tests pass (`python tools/topokits_tests.py`). Stick file:
  `firmware/dist/stage_topokits/M_topokits.pd` (Pd yellow page, Source).
- **morph** (Csound, `instr/morph.instr`) built 2026-11-14 the same way (`docs/MORPH.md`). Tests: WSL
  `tools/morph_sim.py` 13/13 (6.18) + `python tools/morph_sim.py m609` (6.09.1). Stick file:
  `firmware/dist/stage_morph/007_morph.instr` (Csound user orange page, File).
- **scan** (Csound, `instr/scan.instr`) built 2026-11-14 the same way (`docs/SCAN.md`). `scanu`/`scans` are
  missing from the module's Csound 6.11 (checked in the SD image), so the string is written out. Tests: WSL
  `tools/scan_sim.py` 11/11 + `python tools/scan_sim.py m609`. Stick file:
  `firmware/dist/stage_scan/008_scan.instr` (Csound user orange page, Source).
- **radiate** (Csound, `instr/radiate.instr`, 2026-11-15): the owner asked "how plausible would be a version of
  QPAS?", then "Lets do it"; 7 design questions (all recommended). A stereo four-peak filter: tested 30/30 + 6.09,
  awaiting hardware; decisions in docs/RADIATE.md. On the stick as `012_radiate` (Csound user, yellow, Record).
- **Round 4 (2026-11-15, the owner: a hurdy-gurdy, "something that feels like the Lyra 8", "something that sounds
  like the droning Vhikk X" with "knobs to turn that change formants, overtones ... some degree of motion", and
  "something noise based, like the Hikari Monos"):** 15 design questions (all recommended), then built: **gurdy**
  (013), **plates** (014), **veil** (015), **register** (016), all Csound, all tested offline + 6.09, awaiting
  hardware; decisions in docs/GURDY.md, PLATES.md, VEIL.md, REGISTER.md.
  - Found on the way: `streson` goes NaN on some frequencies in 6.09 (delay-line resonators instead); `squinewave`
    isn't in 6.09; an i-rate `if` around audio code left it silent (use per-instance multipliers); a `turnoff` in a
    user opcode crashed 6.18; a-rate conditions can't go in `?:`; Csound's bit operations are 32-bit (`1 << 32`
    wraps); the module's opcode names carry type suffixes (`oscili.a`), so scan with them; `wgbow` runs ~0.84
    samples sharp.
- **Round 5 (2026-11-15, the owner: "mimic Strega, Elmyra 2, Befaco Oneiroi, Bruxa", a stereo reverb after the mono
  ones if CPU allows):** 11 questions (all recommended); built **hex** (017, Strega), **cauldron** (018, Bruxa),
  **quartet** (019, Elmyra 2), **somnus** (020, Oneiroi), all Csound, all tested + 6.09, reverbs kept (all under
  0.5x the looper). Decisions: docs/HEX_CAULDRON.md, docs/QUARTET_SOMNUS.md. Manuals were read from the makers'
  PDFs (saved by WebFetch, text extracted with pymupdf).
  - Found on the way: a feedback computed a block late adds ksmps to a delay loop; filter phase in a loop shifts its
    pitch (compensate the tap); `poscil` can't switch tables while playing (`tablekt`); an exponential glide never
    arrives (snap it) - it mattered where a tiny offset reads a different part of a noise buffer.
- **Round 6 (2026-11-15, the owner: "Jolin Tabor / Plexiphon / Dark Matter / 4MS SMR, can you have a go at these?",
  then "make decisions while I'm away"):** 7 questions (all recommended); built **avalanche** (021, Tabor), **lattice**
  (022, Plexiphon), **horizon** (023, Dark Matter), **prism** (024, SMR), all Csound, all tested + 6.09, reverbs on
  the two mono ones. Decisions: docs/AVALANCHE_LATTICE.md, docs/HORIZON_PRISM.md.
  - **The Csound user bank is full (25 of 25).** `999_fw_backup` was parked in the stick's `parked/` folder, which
    the selector doesn't scan, so Pearls stayed in reach. The next Csound build needs a decision: take something
    off, or give the firmware a sixth page. **Solved 2026-12-06 by firmware uf2_5:** no limit per bank
    (docs/FIRMWARE.md). Parked instruments can come back once it's installed.
  - Found on the way: a tap past the delay buffer segfaults 6.18 mid-render, yet leaves a valid, shorter WAV, so
    every sweep now checks its length. `alpass` takes a ring time, not a coefficient. `follow2`'s release is a
    60 dB time.
- **2026-11-15, after round 4:** `dcblock`'s default gain (0.99) is a 76 Hz high-pass, which thinned every drone's
  fundamental. Every instrument now uses 0.9995 (4 Hz): gurdy, plates, veil, register, radiate, tanpura, pulsar.
  All suites rerun and pass (7 x 6.18 + 6.09). **Recopy `009_pulsar`, `010_tanpura` and `012_radiate` to the stick**
  with the four new ones (`firmware/dist/stage_*`), then regenerate the manifest from D:.
- **The manual, 2026-11-15 (owner: no positions in it, same info for every instrument, printing it):** the stick
  map lost its position table (positions live only in `nebulae_banks.txt`); every guide says only its bank. New
  guides in the same shape for the factory five (`00_t*`, from their code), the community instruments (Durm, Plasma
  Membrane, ReconetC!, Rhythmic Chords, AVALON, Bowed Drone, Mars Affects, Realms: from their authors' manuals) and
  sc_drift/strike/cloud. Printed builds drop the owner ODT's old SC README tail (`tools/manual_odt.py`). 93 pages.
- **The stick, sorted 2026-11-15 (owner's picks):** every instrument built so far is on it, checked byte for byte
  against the repo. Positions: `nebulae_banks.txt` on the stick (the repo's old `manifest.txt` copy was removed
  2026-12-10). Taken off
  (copies in `firmware/dist/stick_removed_2026-11-15/`, sources in the repo): `001_a_granular_looper_Factory_Default`
  (Qu-Bit's older release, md5 c20d4f85…; see `docs/manual/00_t1_granularlooper.md`), `bt_test`, `01_sctest`,
  `ZZ_pitchlog`, `31-simple`, and the leftovers `neb_candidate.tgz` + manifest, `list.txt`, a Windows shortcut.
  Kept: `999_fw_backup`, `bt_storyteller` + `bt_keyboard/`, `sc_runtime.tgz`, `csound_plugins/`, `neb_fwbackup/`
  (the revert package). The newest manual PDF is on the stick. New builds from here: copy straight to D: when it
  is plugged in, regenerate the manifest from D:, and update the stick map.
- **For the owner to review:** the auto-designed builds' decision tables, `docs/VOCODER.md`, `docs/TOPOKITS.md`,
  `docs/MORPH.md`, `docs/SCAN.md`, `docs/SC_FOLLOW.md`, `docs/SC_MOSAIC.md`, `docs/SHIFT.md`, `docs/PULSAR.md`,
  `docs/SC_SPACE.md`, `docs/SC_SWARM.md`, `docs/PARTIALS.md`, `docs/TANPURA.md`, `docs/CHORALE.md`, `docs/RADIATE.md`, `docs/GURDY.md`, `docs/PLATES.md`, `docs/VEIL.md`, `docs/REGISTER.md` (each lists the
  alternatives). Their Python builders/instruments make changes
  cheap.
- **sc_pattern** (SC, `sc/05_sc_pattern.scd`) built 2026-11-14 after a 4-question walk-through, details auto
  (`docs/SC_PATTERN.md`). Tests: `python tools/sc_pattern_tests.py`. Stick: `sc/05_sc_pattern.scd` (SC white page,
  Freeze; `31-simple` moves to orange).
- **sc_follow** (SC, `sc/06_sc_follow.scd`) built 2026-11-14, auto (`docs/SC_FOLLOW.md`). Tests:
  `python tools/sc_follow_tests.py` + `python tools/sc_osc_tests.py sc/06_sc_follow.scd`. Stick: SC orange page,
  Record (`31-simple` moves to File).
- **sc_mosaic** (SC, `sc/07_sc_mosaic.scd`) built 2026-11-14, auto (`docs/SC_MOSAIC.md`). Tests:
  `python tools/sc_mosaic_tests.py`, `tools/sc_mosaic_files_test.py`, `tools/sc_osc_tests.py sc/07_sc_mosaic.scd`.
  Stick: SC orange page, File (`31-simple` moves to Source). **The whole shortlist is now built.**
- **2026-11-14, round 2 (the owner: "Pd Shift, Pulsar, And sc_Space. Lets make those"):**
  - **shift** (Pd, `patches/12_shift.pd`): 4 design questions answered (all recommended), then "afk - auto choose
    sensible options". Two walk-through promises couldn't be kept: Pd can't blink the Source LED (so Ring = Source,
    Barber = File), and 1 V/oct can't span 0.1 Hz - 1 kHz on one knob. Both are flagged in `docs/SHIFT.md`. Tests
    `python tools/shift_tests.py`.
  - **pulsar** (Csound, `instr/pulsar.instr`), auto (`docs/PULSAR.md`). `partikkel` is in the module's 6.11 (SD
    image). Tests: `wsl ... tools/pulsar_sim.py` 20/20, `python tools/pulsar_sim.py m609`.
  - **sc_space** (SC, `sc/08_sc_space.scd`), auto (`docs/SC_SPACE.md`). Tests `python tools/sc_space_tests.py`,
    `python tools/sc_osc_tests.py sc/08_sc_space.scd`.
  - **Round 3 (2026-11-14/15, the owner: "I quite like the idea of drone synths"; ten ideas brainstormed, listed in
    `docs/INSTRUMENT_IDEAS.md` under "Drones and listening"; "make the first 4, ask me any questions before I let
    you loose"):** 7 questions answered (all recommended), then built: **sc_swarm**, **partials** (Pd 13),
    **tanpura** (010), **chorale** (011). All tested offline, awaiting hardware; decisions in docs/SC_SWARM.md,
    PARTIALS.md, TANPURA.md, CHORALE.md. Not built yet: spiral, accrete, memory, sympathetic, breathe, answer.
  - Found on the way (round 3): a big SynthDef doesn't fit one OSC message in NRT (the tests `/d_load` it);
    `portk` starts at 0 (a pluck at load had no loop gain); `kr` is reserved in Csound; `vco2` takes only a k-rate
    frequency; LFNoise at rate 0 doesn't hold (use `Gate.kr`).
  - Found on the way: `[change]` starts at 0, so a knob reading exactly 0 at load keeps a patch's load default
    (shift now uses `[change -1]`; the older patches aren't changed). `dcblock2` delays ~3 ms (pulsar uses
    `dcblock`).
- **Then (owner: "move onto SC ones", then away again):** sc_follow and sc_mosaic, auto-designed (see their
  design docs). The sc_pattern test pattern (pure functions in sclang + an NRT Score + a live OSC run) is the
  template.
- **2026-11-29, norns round (the owner: which norns scripts offer something new? then picked radio, infinity series,
  west-coast voice, bounce; "make decisions for me", "carry on to the next ones"):** the ten ideas are in
  `docs/INSTRUMENT_IDEAS.md` under "From norns".
  - **sc_radio** (SC, `sc/11_sc_radio.scd`, docs/SC_RADIO.md): built after a 3-step walk-through, the alt layer and
    details auto. Needs **firmware uf2_4** (the stick's `radio/` folder -> `/home/alarm/radio`; falls back to root
    `radio_*` files without it). Tests: `tools/sc_radio_tests.py` 25/25, `tools/sc_radio_live_test.py` 9/9,
    `sc_osc_tests` 15/15; firmware 71 + 15. On the stick. **Works on hardware (2026-11-30)**; uf2_4 installed and working.
  - **sc_series** (SC, `sc/12_sc_series.scd`, docs/SC_SERIES.md): auto-designed. Tests `tools/sc_series_tests.py`.
    Its clock fix (the second pulse sets the tempo) went into `05_sc_pattern` too. Awaiting hardware.
  - **sc_west** (SC, `sc/13_sc_west.scd`, docs/SC_WEST.md): auto-designed. Tests `tools/sc_west_tests.py` 18/18,
    `sc_osc_tests` 17/17. Awaiting hardware.
  - **bounce** (Pd, `patches/14_bounce.pd`, docs/BOUNCE.md): auto-designed. Tests `tools/bounce_tests.py` (11
    scenarios, CPU 0.40x shimmer). Stick `P_bounce.pd`. Awaiting hardware. **All four norns picks are built.**
- **2026-11-30: the 1 GB stick loses data.** `12_sc_series.scd`, `13_sc_west.scd` and `sc_runtime.tgz` turned into
  random bytes of the right size (chkdsk clean), so both patches failed to start (sclang's log is block-buffered:
  the parse error never showed) and the SpecSnap runtime 2f4451c2 never installed. Re-copied; after copying, **eject
  and re-plug, then run `python tools/stick_verify.py D:/`** (reads every file back and compares it by content with
  the repo). The owner was advised to replace the stick.
- **2026-12-05: tangle** (Csound, `instr/tangle.instr`, docs/TANGLE.md): the owner asked for a Benjolin-style
  instrument with the gate out; four walk-through rounds. Tests `tools/tangle_sim.py` 26/26 + 6.09 (CPU 1.19x).
  The Csound bank was full: **bt_storyteller goes to the stick's `parked/`** and `025_tangle` takes green / Reset.
  **Done:** copied to the stick with the rebuilt manual PDF and `nebulae_banks.txt`; eject/re-plug, then
  `stick_verify` 0 bad; pushed. The owner called it done on 2026-12-05.
  - Found on the way: the stock firmware's EOL jack follows `gkeol` as a level (docs/INSTR.md); instr 1 starts at
    1 s in the module's score, so test button presses must come after it; the automation instrument can `fout`
    the pre-DC-blocker globals and `fprintks` the gate for exact checks.
- **2026-12-11: expanse** (Csound, `instr/expanse.instr`, docs/EXPANSE.md): the owner asked for a reverb close to the
  Make Noise Erbe-Verb and left the engine and knobs to Claude (plan approved, no walk-through). Tests
  `tools/expanse_sim.py` 28/28 + 6.09 (CPU 0.7x). Stick `026_expanse` (Csound user, after tangle; Pearls moves one
  place on). Awaiting hardware.
  - Found on the way: interleaved `delayr`/`delayw` pairs are matched in order, so a whole network can be read
    before it's written (no block lag, exact in 6.18 and 6.09). `portk`'s start value is ignored in 6.09, and `i()`
    of a k-rate expression is 0 at init, so glides start from zero after a load (expanse writes its own). i-rate
    `min`/`max` don't compile in 6.09. `tanh` as an in-loop limiter loses energy every pass; `clip` method 0 is
    linear below its knee. `deltapx` (sinc) gains slightly over 1 in places: never in a lossless loop.
- **2026-12-12: drip** (Csound, `instr/drip.instr`, docs/DRIP.md): the owner pasted a full brief (an organic
  percussive ecosystem adapting their BioMimicry Workshop Computer card) and pointed at its samples; 8 walk-through
  decisions (samples as reference + exciters, display stays agnostic, everything before hardware, Source = ears,
  Freeze = loop, Pulse mode on alt Window, root C4, Record = momentary spook). Tests `tools/drip_sim.py` (WSL;
  renders in `~/drip_sim`, the native disk) 70/70 + `m609`; CPU 0.7-0.9x, worst 1.2-1.4x. Stick `027_drip` (purple, Record;
  Pearls moves one place on). Awaiting hardware.
  - Found on the way: a scalar and an array with the same name parse-fail with a misleading line number; the block
    sample index from `tablera` on a 0..31 table is exact in both versions; skipping a `reson` once its mode has
    rung out (kgoto around it) cut the worst-case CPU from 1.91x to 1.38x; WSL renders to /mnt/c are slow enough to
    matter for 60 s float WAVs plus raw taps.
- **2026-12-12: contour** (Csound, `instr/contour.instr`, docs/CONTOUR.md): the owner pasted a full brief (CONTOUR,
  inspired by the Stochastic Instruments Strange-R, whose manual was read in full); two walk-through rounds (Csound;
  everything before hardware, Phase 4 included; Blend = ensemble; Freeze latches + touch to steer; Record = WRITE,
  File = RESTORE, Source = INPUT; alt Overlap = length, weighting inside the alt Window harmony; Wave voice +
  oscillator zone; Pulse = A's notes). `tools/contour_model.py` tuned the walk first (11/11); `tools/contour_sim.py`
  42/42 + `m609`; CPU 0.75x, worst 1.20x. Stick `028_contour` (purple, File; Pearls moves to Source). Awaiting
  hardware.
  - Found on the way: `speed_alt` never reaches an instrument (no clock division there: Speed is the ratio);
    `wguide1` adds one sample to its loop; a low-pass gate closing through the note drags it flat; `interp` ramps
    from the last value (a clamp must be applied directly); `kr` is reserved; restruck notes need per-strike pitch
    measurement; an evolving cycle needs an autocorrelation period; the module's libcsound is dumped in WSL
    `~/modlib` for opcode checks.
- **2026-12-12: flutter** (Csound, `instr/flutter.instr`, docs/FLUTTER.md): the owner pasted a full brief (FLUTTER,
  after Meng Qi's Wing Pinger); the manual is password-gated, but its signal-flow chart (via the VCV Rack thread)
  showed self-pinging filters coupled by cross-FM and cross-fed register data, not the brief's cross-pinging. One
  walk-through round (modes choose the routing: PING / DUET cross / PATTERN self / SWARM both; Source = input; File
  hold = hush; alt layer with scale and Pulse source). Tests `tools/flutter_sim.py` 32/32 + `m609`; CPU 1.3-1.6x.
  Stick `029_flutter` (purple, Source; Pearls moves to Reset). Awaiting hardware.
  - Found on the way: near the oscillation threshold a ladder's input saturation needs a lot of headroom (8·tanh(u/8))
    or rings decay twice as fast as set; pings need a width tied to the period; a comparator after a low-pass must
    be AC-coupled; a ping restarting the count on every arrival locks a filter out; strong pings make every routing
    sound alike (lighter pings interfere with the ring they meet); `ksmps` inside a `setksmps 1` UDO is 1.
- **2026-12-12: ricochet** (Csound, `instr/ricochet.instr`, docs/RICOCHET.md): the owner pasted a full brief
  (RICOCHET, after Peter Blasser's Fourses); the IFM manual and paper circuit were read, VBFourses (no licence) for
  ideas only. Two walk-through rounds (Speed past 70 % = paradox, as alt Speed never reaches an instrument; alt Blend
  = six routings; Pulse automatic; Record = Intersexon, Source = Ears; curved rate knobs; rotating kicks). Tests
  `tools/ricochet_sim.py` 52/52 + `m609`; CPU 1.1-1.3x. Stick `030_ricochet` (purple, Reset; Pearls moves to
  Freeze, which fills the purple page). Awaiting hardware.
  - Found on the way: an even inward push of the bounds can never make paradox (neighbours keep the gap); a lean
    towards each neighbour's heading does. A horse pinned at the supply by a bound below it is a lockup: turn at
    the supply. Anything measured in samples (an "ultrasonic room") made 48 and 96 kHz differ; measure it in Hz.
    In a `setksmps 1` UDO the frame cost more than the DSP: once-a-block work behind a sample counter halved it.
    WSL CPU timings drift: each render between two looper renders, median of rounds.
- **2026-12-13: murmur** (Csound, `instr/murmur.instr`, docs/MURMUR.md): the owner asked whether daylight noise's sweet
  nothings could be rebuilt. Their code is GPL (read for methods: `daylightnoise.com/vcv/source.git`), their words
  all rights reserved (declined for research too), so our own vocabulary and a TTS voice (Kokoro, the owner picked
  bf_emma). Four walk-through rounds (all recommended). Needs **firmware uf2_10** (the stick's `words/` folder).
  Tests `tools/murmur_sim.py` (the WSL murmur venv) + `m609`; CPU 0.45-0.85x. Stick `031_murmur` + `words/`.
  Awaiting hardware.
  - Found on the way: `date` isn't in 6.09/6.11 and `prints` won't take a string in 6.09; PSOLA vowels land a
    synthesis period late (start half a period early); float32 WAVs are exact data tables through GEN -1.
  - Hardware 2026-12-14: Pitch dead with Blend left (by design, as the original; guide made explicit); "metallic"
    = the wrap's tapped side part (a 32 dB comb per ear) -> allpass decorrelation; "a high pitched noise with a
    word" = the 24 kHz bank's sibilants mirrored to 12.5-14 kHz -> bank low-passed at 10.5 kHz + 8-pole output.
- **2026-12-14: mimic** (Csound, `instr/mimic.instr`, docs/MIMIC.md): the owner asked what contour's buffer holds
  before anything is written (zeros = the root), wanted a clean start and Record to capture Pitch's movement against
  the clock, a phrase that loops or retriggers, any length. Two walk-through rounds; a separate instrument; contour's
  parts assembled in verbatim. Tests `tools/mimic_sim.py` 25/25 + `m609`; CPU 0.7x. Stick `032_mimic` (after
  ricochet and murmur, built in another session meanwhile: page 7, white blinking slowly, Record; Pearls moves to File). Built while the owner was away; awaiting hardware.
  - Found on the way: the firmware's Pitch (jack + encoder summed, a 0.3-semitone settle gate, octave snaps, ~5 ms
    polling: see docs/MIMIC.md); an instrument can't light LEDs (only Qu-Bit's looper gets the end-of-loop on Reset);
    "a clock" must mean steady pulses or two hand presses lock it; a new take / an undo must take effect on the next
    block. contour's Neo-Riemannian step had loops inside an if/else: rewritten with labels, re-tested (6.18 + 6.09).
- **2026-12-15: veil bank 2** (Csound, `instr/veil.instr`, docs/VEIL.md "Bank 2"): the owner asked for more
  algorithms now that the Vhikk X has a second bank (firmware 0006). They picked seven of its nine (chord scan,
  in/harmonic partials, 0 Hz carrier, drive + notches, comb swarm, grains, dispersor) and two banks on File (a tap
  = next in the bank, held 1 s = the other bank, each bank keeps its place). "Any good ideas are worth adding":
  metal (a frequency-shifted feedback delay) is ours. Bank 1 unchanged. Tests `tools/veil_sim.py` 33/33 + m609 +
  m609b; CPU 0.59x. Same stick file (`015_veil`); awaiting hardware.
  - Found on the way: a Doppler shifter's output sits on a grid of twice its window rate (grains made
    pitch-synchronous); opposite modulation on L and R cancels in mono (both in docs/INSTR.md).
- **2026-12-26: mutual** (Csound, `instr/mutual.instr`, docs/MUTUAL.md): the owner pasted a brief (Mutual
  Resonance, after the SOMA Lyra-8 FX: two delay lines, audio-rate self/cross/mutual modulation of their times,
  feedback to self-oscillation, excitation, parallel distortion, stereo). Two walk-through rounds: Csound (the owner
  chose it over the recommended Pd for a lag-free loop), Blend = Drive, two latches for the modulation, Breath +
  Clear/Damp, alt layer as proposed. Tests `tools/mutual_sim.py` + `m609` + 6.11 under qemu. Stick `034_mutual`.
  Pushed 2026-12-26; awaiting hardware.
  - Found on the way: a tuning compensation for loop filters must stop where the line's "pitch" is sub-audio (the
    DC block's phase lead at 10 Hz moved a 100 ms echo to 110.7 ms); a cubic x − 4x³/27 in the loop makes
    self-oscillation grow smoothly from zero past unity, where a clip with a linear region jumps to its knee; a
    damp as a gain factor kills short lines in milliseconds, so set it as a ring time.
- **2026-12-26: observatory** (Csound, `instr/observatory.instr`, docs/OBSERVATORY.md): the owner pasted a brief
  (Feedback Observatory, after the Bastl Dark Matter and no-input mixing: two interacting nonlinear feedback loops,
  an envelope follower, internal excitation, an external insert). Four walk-through rounds, all recommended:
  no-input mixer core (distinct from horizon and mutual), Csound, right-channel insert, Pitch = Colour, mixer
  channel + compressor, Excite / Breath / Clear + Lock + Insert, Pulse = rings, alt as proposed. Tests
  `tools/observatory_sim.py` + `m609` + 6.11 under qemu. Stick `035_observatory`. Pushed 2026-12-26; awaiting
  hardware.
  - Found on the way: without input or Pump every setting settled into one steady tone, so Coupling also couples
    the loops' levels (leader / follower) and pushes their colours apart: they chase; a smooth over-compressor in
    a loop finds a steady level, a clamp with hysteresis pumps; injecting one loop's sound after the other's
    filters can cancel its own loop when inverted, cross-modulation can't; an `if` branch of flush opcodes flushes
    nothing (every opcode line is its own instance).
- **2026-12-26: tetrad** (Csound, `instr/tetrad.instr`, docs/TETRAD.md): the owner pasted a brief ("Quartat": four
  interconnected oscillators as ratios of one fundamental, ten interaction algorithms, sub-audio to audio). Three
  walk-through rounds: Csound, all ten before hardware, display kept agnostic (mode lists only), renamed tetrad
  (019 is quartet), Source = scatter, Pulse = A's cycle divided, File held = Free, Window in semitones above 20 Hz.
  Tests `tools/tetrad_sim.py` + `m609` + 6.11 under qemu. Stick `036_tetrad`. Hardware round 1: a ~2 Hz pulse (CPU) -> lean engine; round 2: plays, Mutual and
  Circular the most interesting (spread ratios: bird-like cheeping at low fundamentals) -> round 3: Chirp
  (algorithm 11, Mutual's loop chattering at the shapes' edges, register on Pitch) and shapes with off at 0.
  - Found on the way: the cheeping was not FM at all (every oscillator < 1 Hz): a square edge flips its partner
    through the feedback index, which flips it back, a relaxation chatter whose period is the loop's few samples
    plus its low-pass (integer-sample steps: 4000 / 4364 / 4800 / 5333 / 6000 Hz). Render the owner's settings
    before theorising about a sound.
  - Found on the way: `in` and `kr` are reserved names (opcode / rate token); a Kuramoto pull needs an
    antisymmetric average (cos phase response against sine outputs; -sin cancels in the phase difference); a
    two-sample average in an FM feedback path still hunted at Nyquist at high index (add a one-pole); a 2-point
    polyBLEP is worth ~15 dB at 3.5 kHz, ~26 dB at 880 Hz (judge aliasing against an ideal one, below 15 kHz);
    a 4-species predator-prey ring only cycles once the opposite species' competition passes ~1; nested macros
    work in 6.09 and 6.18.
  - Hardware 2026-12-27: a steady ~2 Hz pulse at every setting = CPU overload. The first engine (four
    oscillators with per-sample polyBLEP shapes, all ten algorithms and the output in one `setksmps 1`
    opcode) was ~2x the looper; rebuilt with block-rate phases, feed-forward algorithms as vectors, wavetables:
    0.46-0.74x. **Measure CPU early, and keep a setksmps 1 opcode to what truly needs each sample.**
  - **Firmware-extensions round (2026-12-28):** the owner asked for untried instruments that use the newer
    firmware; nine ideas (`docs/INSTRUMENT_IDEAS.md`, "With the firmware extensions") and the platform list's time
    machine. **"Time machine. Go!"**: five walk-through steps (30 min stereo, DVR + mix, mark in/out + save; Start =
    how far back + the Pitch encoder jogs; memory-character knobs; range/feel alt layer; jacks as buttons) ->
    **sc_hindsight** (SC 23, `sc/23_sc_hindsight.scd`, docs/HINDSIGHT.md; the name avoids Apple's "Time
    Machine"). Its tape is our third UGen, **Hindsight** (`sc/ugens/specsnap/src/core/tape.*`): SC's BufWr / BufRd
    / Phasor positions are float32, exact only to 2^24 frames (5.8 min), so the UGen chains 21 sclang-allocated
    buffers into one ring with an integer write head and keeps every head as a delay. Next suggested: autoharp.
  - **Then (2026-12-28, the owner: "a harmonium ... build it in my absence, make sensible choices!")**:
    **sc_harmonium** (SC 25, `sc/25_sc_harmonium.scd`, docs/HARMONIUM.md: 17 decisions to review). Drones on
    Record / File / Source / Freeze (lit = sounding, jacks while high), Size = eight drone sets, Pitch = the solo
    melody, Start = the melody in the set's scale, Density = stops, Speed / Reset gates = the bellows, Overlap =
    pump depth. Free reeds modelled as air through a slot, shaped by the wind. Found on the way: an audio-rate
    `sqrt` costs ~3x a `SinOsc` on the PC (a cubic knee instead); every audio-rate operator costs about the same,
    so count them; one synth per stop drawn; `~T` isn't an environment variable (capitals are class names: a
    parse error that hangs a batch sclang); `sourcegate` is both the stock trigger and uf2_18's level.
  - **Then (2026-12-29, the owner pasted a brief: "Spectral Interferometer")**: **sc_interferometer** (SC 26, `sc/26_sc_interferometer.scd`, docs/INTERFEROMETER.md). Three walk-through rounds (SC chosen over the recommended Csound; the rest recommended): Speed = a signed reference (0 Hz centre), Window = five modes, Start = loop time, Blend = feedback, Reset = ping, Record = sync, File = clear / hush, Freeze = hold, Source = noise. Found on the way: SC's `Hilbert` has the opposite sign to the textbook shifter (up = re cos + im sin) and 55-62 dB rejection 50 Hz - 8 kHz; a frequency-shifted return with a band-pass in the loop never sustains (the energy walks out of the band; the up/down paths don't add coherently through the filter's phase), so Recursion's Overlap ends in an unshifted anchor; a fixed-unity Freeze can't hold a shifting loop (a level hold instead); NRT scores for the module's scsynth need the /mnt path in `d_load`. Awaiting hardware.
  - **Then (2026-12-30, the owner pasted a brief: "FRICTION, an expressive bowed-resonator instrument")**: **sc_friction** (SC 27, `sc/27_sc_friction.scd`, docs/FRICTION.md). One walk-through round, all recommended (stock SC first, everything in one build, the brief's gates + sustain, Speed's CV unused). Clockwise bows, anticlockwise chokes, through a reusable gesture estimator block; two coupled modal bodies, six materials. Found on the way: firmware already isolates ALT+Speed (no `speedsteps` while Source is held); a `Ringz` rings at an impulse's height and peaks at 1 / 2(1 - R) for a sine, so a per-mode input scale of 2(1 - R) of the *total* loss makes a drive hold a mode at its level whatever the loss, and a bow's contact loss gives a fast, steady onset; a soft choke needs a floor on every mode or the fundamental never dies; a coupling gain from a Lorentzian bound per body (natural loss = worst case) keeps the exact loop gain under it; `x.isFunction.if(x, ...)` calls x (wrap first); `t_strike` + `strike` controls collide in SynthDesc (the `t_` stripped); a second difference flags brighter timbres as clicks: measure clicks above 12 kHz; **uf2_17/18's `scsender.select` passes a step count only when it changes**, so a steady fast turn arrives once (the gesture estimator refills it; the other encoder instruments under-count fast turns). **Firmware uf2_19** (the owner's yes): the sender passes every nonzero step count. Awaiting hardware.
  - **Then (2026-12-30, the owner passed on a list of follow-up ideas and asked which were good)**: recommended Pressure Vessel (+ Bellows & Valve), Seismograph, Polisher; Rosin into Friction. The owner: "Roll rosin into friction, then start on pressure vessel". **Rosin** = Friction's phase 2 (our Rosin UGen: real stick-slip on the same modes, tuned per material; docs/FRICTION.md "Rosin"). **Pressure Vessel**: the Vessel UGen built and tested (docs/VESSEL.md); the patch waits for the panel walk-through. Found on the way: a modal body bowed through a rigid contact clamps a near-single-mode body (bowls locked 11 % flat or onto mode 2): a compliant contact fixes it; a bow's speed must be smoothed (a jittering bow speed goes raucous); an STK-style flute jet table saturates above breath ~1.3, and one inverting reflection makes a closed pipe; a relief valve needs a huddling chamber (blowdown) or it finds a steady lift and never chatters; sclang rejects a missing class named in code at compile time (look it up through a symbol).
  - **Then (2026-12-30, the owner pasted a brief for an envelope-driven reverb, "Lets brainstorm this, then make it!")**: **sc_billow** (SC 29, `sc/29_sc_billow.scd`, docs/BILLOW.md) on our Billow UGen (an 8-line FDN, core/billow.*). Three walk-through rounds, all recommended: Record = reverse pre-delay (lit), Reset = burst / held 1 s = clear (Reset's LED can't latch, so the brief's reverse moved to Record), lo-fi inside Erosion, wild but bounded, Size glides at a capped rate (bends, never clicks), noise bursts, Freeze keeps moving. Found on the way: an instant-attack wet limiter clicks on loud tones (now 2 ms attack + a soft knee); an LFO depth taken from the target size jumps when Size jumps (now from the gliding length); Python text-mode writes on Windows give a .sh CRLF (`set: Illegal option`).
- **2026-12-28: granular_plus** (Csound, `instr/granular_plus.instr`, docs/GRANULAR_PLUS.md): another Nebulae user's request, relayed by the owner (Csound, Pi 3 if possible): the factory granular looper with an absolute Size (Start scans, the EOL pulse steady), files on a knob, and the freed File button for clock-synced grains. Two walk-through rounds, all recommended. Built on Qu-Bit's MIT `a_granularlooper`, stock firmware only. Tests `tools/granular_plus_sim.py` (6.18 28/28, m609, the module's 6.11 under qemu). Stick `037_granular_plus`. Awaiting hardware.
  - Found on the way: `ftgen` in a k-rate `if` runs at init regardless (the factory allocated six extra 300 s tables that way); a block counter + `phasor kr` ramp + `floor` differences gives sample-exact pulses without a per-sample opcode; mincer overshoots at a jump inside a steady tone (the factory too); a sim's output named like its input file overwrites it (live.wav).
  - **Then (2026-12-31, the requester's follow-up relayed by the owner: Size should be a share of the file, Start scanning a piece of fixed length)**: **granular_alpha_plus** (038, "Granular Looper Alpha Plus", for the requester, alongside Plus): generated from Plus by `tools/granular_alpha.py`; Start stays inside the file (the owner's pick), Speed plays the piece at the same pitch, a clock stretches it to power-of-two beats. Awaiting hardware. The requester is also testing Plus's Window file selector with more files (it was flawless with a few).
- **2026-12-31: helix** (SC 30, `sc/30_sc_helix.scd`, docs/HELIX.md): the owner asked for another idea using the encoders as fully rotary and picked Helix (Shepard-Risset tones on two endless wheels); one round, all recommended. Found on the way: an unbounded position must reach the synth wrapped and smoothed on a circle (cos/sin Lag + atan2), or a Lag glides back at each wrap; the gesture estimator reads a slow turn at up to 2x its speed, so acceleration starts at 8 detents/s; the speed to coast from is taken on a step (the rate fades after the last one); a pause and a run sent with the same timestamp lose their order in a sorted Score; PitchShift spreads a pure tone into grain sidebands by ratio (its peak varies 8 dB over 0.5x-2x, its level about +-1.2 dB). Awaiting hardware.
- **2027-01-01: weather** (SC 31, `sc/31_sc_weather.scd`, docs/WEATHER.md): the owner asked for something that makes wind / pink noise / atmospherics; of five ideas the recommendation folded wind, sea and rain into one Weather instrument and the owner picked it. Two rounds, all recommended; built while the owner was away. Found on the way: SC argument names can't start with a capital (`T0` is a class name: a syntax error far from the cause); four parallel drop models per voice cost 4.6 % of the PC, one model whose settings glide between the surfaces ~2 %; one noise source shared by many narrow filters is as good as one each and much cheaper; the sea's and thunder's rumble reads loud on plain rms, so levels were balanced A-weighted; a Python replace with `	_w0` in a normal string writes a tab. Awaiting hardware.
- **The shortlist** is in `docs/INSTRUMENT_IDEAS.md`. The owner picked it on 2026-11-13, and its catalogue
  explains why each idea fits its engine. BLE-MIDI and gate out for Pd/SC are still off the table; the time
  machine became sc_hindsight (2026-12-28).

## 2. How the owner works (don't skip)
- **Design comes before building, one step at a time.** For each instrument, walk the owner through it with
  AskUserQuestion: the engine and source first, then the panel, then the buttons, then the alt layer. Finish
  with a "build it like this" summary panel.
  - Offer options with a recommendation, the recommended one listed first. The owner often answers with a variant
    of their own.
  - They get confused by selector-style control flows, so walk them through modes and states step by step.
  - The stretch walk-through took about eight questions and is a good model.
- They test on real hardware. Hand them only what passed offline, with a short checklist of what to listen for.
- **Owner-facing text:**
  - the second button is **File**, never "Next";
  - the stick's `E_echo` is our gloop, renamed Echo on purpose. Don't call it a mix-up.
- **When a build is done:** commit (with the attribution trailer from the system prompt), update the docs, the
  manual and the stick map, and say what to copy to the stick. Then stop and wait for the hardware report.
- The owner wants a cheat sheet per instrument eventually. Each new manual section should work as one: a panel map,
  then control tables, then a quick start.

## 3. The build queue
In the suggested order. Each idea's one-line pitch is in `docs/INSTRUMENT_IDEAS.md`. Below, for each: where to
start, the questions to put to the owner, and the risks. **Nothing here is decided until the owner picks it.**

### 3.1 chop (Pd): slice sequencer — **built 2026-11-14**, reworked 2026-12-30 into a tape chopper (`docs/CHOP.md`)
`bonk~` and `sigmund~` do ship on the unit, and so does `[file glob]` (Pd 0.52.2, checked in the SD image). chop
still uses its own detector (see `docs/CHOP.md`). The notes below are what the build started from.
- **Pitch:** record a loop or load a stick WAV, slice it at its onsets, and let a step sequencer clocked by Reset
  replay the slices in a new order, with probability, ratchets, reverse and pitch.
- **Where to start:**
  - Reuse `tools/glitch.py`: `clock()` (beat-length measurement from Reset, hysteresis), `chain()`, `rnd()`, the
    `beat_source()` test source, and the `tabwrite~` + `soundfiler` recording in `glitch_patch`'s `if test:` block.
  - Recording and the buffer: `tools/gloop.py` (the writer, `press()` for primed button edges).
  - Control math: `program()`/`watched()` in `tools/resonator.py`.
- **Check first:** whether `bonk~` (and `sigmund~`) ship on the unit. **This isn't verified**: the plan assumed it.
  - Read `/usr/lib/pd/extra` (or wherever Pd 0.52.2 lives) in `SDImage/nebulae_stock_pi4.img` with WSL debugfs, as
    HANDOFF.md §4 was done.
  - If they're missing, detect onsets yourself (an `env~` rise ratio over a short window, done offline once at
    capture time), or use equal slices.
- **Loading stick WAVs is new ground for our Pd patches.** Audio files land in `/home/alarm/audio`. Vanilla 0.52 has
  `[file glob]` for listing a folder, but check that it exists in 0.52.2 before relying on it. The fallback is fixed
  file names, the way C_ReconetC on the stick does it.
- **Questions for the owner:**
  - Is the source a live grab (Record), a stick file, or both?
  - How many steps, and is the slice count fixed (8/16) or set by the onsets?
  - What sits on the knobs: per-step probability, ratchet, reverse and pitch amounts?
  - Freeze locks the pattern and Record re-rolls it, or does Record capture? There's a clash: the draft has Record
    doing both.
  - What does File do?
  - Swing on `speed_alt`, as topo does?
- **Risk:** the owner glitches drums and wants everything in time with zero added latency (see `docs/GLITCH.md`).
  Clock jitter is 1–3 ms, so keep glitch's 5 ms and 30 ms grace rules.
- **Output:** `patches/09_chop.pd` in the repo. On the stick the owner renames Pd patches to letters (`A_durm` …
  `J_resonator`), so suggest `K_chop.pd`: it's the first slot on the yellow page, ahead of `ZZ_pitchlog`.

### 3.2 vocoder (Pd) — **built 2026-11-14** (`docs/VOCODER.md`)
- **Pitch:** a 20-band channel vocoder. The left input is the modulator. The carrier is the right input, or an
  internal supersaw/noise chord on V/oct. Formant shift, envelope freeze, an unvoiced-noise band.
- **Where to start:** for bandpass banks, `bp~`/`vcf~` pairs in a `block~ 64` subpatch. Envelopes are `env~` at
  control rate, or a rectifier (`abs~` + `lop~`, with float cutoffs only, per HANDOFF.md §4).
  - Formant shift = the carrier band *k* is driven by modulator band *k + s*.
  - Freeze = sample-and-hold the band levels.
  - The CPU budget is roughly that of 07_shimmer.
- **Questions:**
  - Internal carrier types and chord shapes.
  - Band count: fixed at 20, or variable?
  - Is the formant shift on a knob or the alt layer?
  - Does Freeze hold the envelope, the carrier, or both?
  - What does Source pick: external or internal carrier?
- **Output:** `patches/10_vocoder.pd` (or the next free number). On the stick: `L_vocoder.pd`.

### 3.3 topo kits (Pd) — **built 2026-11-14** as the sibling `11_topokits.pd` (`docs/TOPOKITS.md`)
- **Pitch:** topo's patterns triggering sample kits from the stick instead of (or as well as) the synth voices.
- **The known clash:** the **Source gate jack is topo's step-1 reset, and it also toggles the Source latch**. That's
  why kit choice goes on the alt layer and not on Source. Read `docs/TOPO.md` and `tools/topo.py`: `KITS`, `voices`,
  and the `tp_snd` interpolation.
- **Questions:**
  - Should samples replace the synth voices or sit beside them (the Sound knob morphs synth → samples)?
  - The kit layout on the stick: one folder or file-name prefix per kit, with how many voices?
  - Kit select: an alt knob, or File?
  - Per-voice tune and decay for the samples?
- **Pd limits:** vanilla can't read folders unless `[file]` works on 0.52.2 (see 3.1). The fallback is fixed names
  (`kit1_kick.wav` …).
- **Output:** a new version of `patches/06_topo.pd`, or a sibling `06_topo_kits.pd` if the owner wants the original
  kept. Ask.

### 3.4 morph and scan (Csound) — both **built 2026-11-14** (`docs/MORPH.md`, `docs/SCAN.md`)
The owner wrote "morph / scan". **Ask whether they want one (which?) or both.**
- **morph:** cross-synthesis with `pvscross` / `pvsmorph` / `pvsvoc`: one source's spectral envelope on the other
  (L↔R, or input ↔ stick file). Blend morphs between them. Freeze per side with `pvsbufread` or a frozen `pvsfreeze`,
  and `pvsarp` on V/oct.
  - Stick files arrive as tables `400+n`; copy stretch's file handling: the right channel is built at `599+n`, plus
    `giRate[]` and the source selection in instr 1.
- **scan:** scanned synthesis (`scanu` + `scans`): a mass-spring string whose shape is the waveform. The knobs are
  mass, stiffness, damping and centring; Reset strikes; audio input can excite it; V/oct sets the scan rate.
  - **`scanu` needs several function tables** (initial shape, masses, the spring matrix, centring, damping,
    initial velocity). Build them with `ftgen` in the header, and check the 6.11 argument list in the source,
    because the manual's examples vary between versions.
- **Where to start:** `instr/stretch.instr` (the structure, the nebconfig block, the gk-state globals, the instr
  1 → layers → instr 90 mix) and `tools/stretch_sim.py` (render, CPU measurement and checks). Read the gotchas list in
  `docs/INSTR.md` before writing a line. Section 4 summarises it.
- **Output:** `instr/<name>.instr`, with stick name `007_<name>.instr` (Csound user bank, orange page; it pushes
  `999_fw_backup` and the rest one place to the right). The guide goes in `docs/manual/16_<name>.md`.

### 3.5 sc_pattern, sc_follow, sc_mosaic (SuperCollider)
Details and panel sketches are in `docs/SC_IDEAS.md` §4. The recommended order is sc_pattern, then sc_follow, then
sc_mosaic.
- **Where to start:** `sc/02_sc_drift.scd` … `04_sc_cloud.scd` (the patch structure, OSC handlers and the `~nrtTest`
  switch), `sc/README.md`, `tools/sctest.py`, `tools/sc_nrt_tests.py` and `tools/sc_osc_tests.py`.
  - **Store the synth as `~nebSynth`, never `~neb.synth`.** `synth` is a built-in method on Event, so `.set` fails
    silently ("Non Boolean in test"). That cost a hardware round on 2026-11-11.
- **The runtime has:** sc3-plugins (`Tartini`, `Qitch`, `AutoTrack`, `KeyMode`, `Concat`, `JPverb`, `Greyhole`,
  `FM7`, the STK models). It has **neither the BBCut2 classes nor the mi-UGens**. The list is in `docs/SC_IDEAS.md`
  §3.
- **Latency is 32 ms and start-up takes 5–10 s.** sc_pattern doesn't care, because it schedules everything.
  sc_follow's harmonies will lag the input by 32 ms plus the tracker's delay: say so in the design walk-through.
- **Don't copy Technobear's code** (GPL-3; this repo is MIT). Take ideas only.
- **Output:** `sc/05_sc_pattern.scd`, `06_sc_follow.scd`, `07_sc_mosaic.scd`. On the stick, `05_sc_pattern` takes
  Freeze on the SC white page and pushes `31-simple` to the orange page.

## 4. Engine recipes: the condensed hard-won rules
### Pd (full detail: HANDOFF.md §4–§8)
- **The target is Pd 0.52.2:**
  - no `expr`;
  - `[table]`, not `[array define]`;
  - `wrap~` only on positive input;
  - `\$1` in generated text;
  - floats into `lop~`'s cutoff, never a signal.
- **Controls:** values arrive once per 5.3 ms poll pass whether or not they changed. Use `[change]`, and ignore
  edges for about 1 s after load. The alt values arrive only while Source is held, and uf1+ resets them on every Pd
  load. Pd can't set LEDs or the EOL output.
- **Never hand-edit a `.pd`.** Write a builder in `tools/`, register it in `gen.py`, and run `python tools/gen.py`.
  Then check `git status` to make sure the other patches didn't change.
- **Test:** record with `tabwrite~` + `soundfiler`, never `writesf~`. Use `pd.com -nogui -batch -r 48000`, one run
  at a time, then `tools/wavcheck.py`.

### Csound (full detail: `docs/INSTR.md`, gotchas)
- **The module runs 6.11.0.** The PC's WSL Csound is 6.18, and `tools/run_csound609.js` runs 6.09.1, which behaves
  like 6.11. **Test both.** They differ in ways that make an instrument silent on the module:
  - **an array element inside an expression evaluates to 0 in 6.09/6.11.** Read it into a variable first
    (`kr = gisr[kidx]`, then `kr / sr`). This bug would have silenced stretch;
  - `mincer` (and probably other table readers) doesn't correct for the file's sample rate in 6.11. Scale by file sr
    / sr yourself, and test pitch in 6.09 with a 44.1 kHz file;
  - **held notes (`p3 < 0`) with the same p1 tie into one instance.** Use fractional instrument numbers;
  - `pvsblur`'s cost grows with its time; `pvsmooth` costs the same at any setting;
  - `run_csound609.js` options: `CS609_MEM=512` for big tables, `CS609_FILES=a.wav,…` for audio files. The wasm
    build has no live input, and it prints `printks` only once.
- **Check every opcode and its arguments against the 6.11 source.** The 6.11 source tree was in a previous
  session's scratchpad
  (`C:\Users\andyu\AppData\Local\Temp\claude\1db1c8d20b9ee60c\8b530b01-9280-4082-856d-77cf178c0c4e\scratchpad\cs611`)
  and may have been cleaned up. If it's gone, download the 6.11.0 tag from GitHub into your own scratchpad.
- **A bad `.instr` can boot-loop a stock module.** uf2 now falls back to the factory looper, but still keep
  init-time work small and bounded.
- **CPU:** measure with getrusage against the factory looper (`stretch_sim.py` does this). Stretch came in at
  1.2–1.5×; aim for under 2×.
- **Running the tests:**
  - WSL: `wsl -u andy -- python3 /mnt/c/Users/andyu/Documents/NebulaePD/tools/<name>_sim.py`;
  - 6.09: from Windows Python. That needs a lazy import of `resource`, which Windows lacks.

### SuperCollider (full detail: `sc/README.md`, `docs/FIRMWARE.md` Stage 2)
- The PC has SC 3.10.4 + sc3-plugins 3.10.0, the module's versions, and PC renders match the module's.
- **Test:**
  - `python tools/sctest.py check sc/x.scd` (syntax);
  - extend `tools/sc_nrt_tests.py` with offline renders and audio checks for the new patch;
  - extend `tools/sc_osc_tests.py` (live: every control read back from the synth).

### Environment
- **Bash tool:** it mangles heredocs and backslashes. Write scripts with the Write tool, then run them;
  `git commit -F - <<'EOF'` is fine.
- **PowerShell quoting is fragile:** use script files.
- **Paths and Python:** use `C:/Users/...` absolute paths for Pd. `python -I` hides pymupdf/pypdf, so drop the
  flag for your own scripts.
- **GitHub:** the GitHub MCP server fails to connect; use the `gh` CLI or `git push origin main`.

## 5. Definition of done, for each instrument
1. Design agreed with the owner, ending on a summary panel they approve.
2. Built and offline-tested in the right engine(s), with a scenario test script and a CPU figure. Csound runs in
   both 6.18 and 6.09.
3. **Docs:**
   - **Pd:** `patches/NN_<name>_README.md` + `docs/<NAME>.md`.
   - **SC:** a section in `sc/README.md`.
   - **Csound:** a design note in `docs/INSTR.md` if it taught you something.
4. **Manual:** add the section `docs/manual/NN_<name>.md`. Section numbers: 10 Pearls, 15 stretch, 20 storyteller,
   30 utilities, so slot new ones in between. Then:
   - add the instrument to the intro list and the stick table in `docs/manual/00_stick.md`;
   - rebuild with `python tools/manual_odt.py`, check the PDF pages render (pymupdf), and keep panel-map lines
     short, because long ones wrap in the PDF;
   - the owner's own `Nebulae PD instruments.odt`: on 2026-11-14 they asked for the guides to go **into it**.
     `python tools/manual_odt.py --into-owner` does that (a dated backup first; the generated parts sit between
     bookmarks, so running it again replaces them and never touches their own text). It refuses while
     LibreOffice has the file open. Never edit their text by hand.
   - the instruments-only guide: `python tools/instruments_odt.py --pdf` (every guide in nebinfo's list, in bank
     order, each ending on a page with its two display screens inverted for print ->
     `docs/manual/Nebulae instrument guides.odt` + PDF); after the display gallery below, as it uses its renders;
   - the start card: `docs/manual/start/<name>.md` (knob start positions, buttons to light, jacks to patch, first
     moves, what to expect; format in `tools/startcards.py`), then `python tools/startcards.py --pdf`
     (`docs/manual/Nebulae start cards.odt` + PDF; it checks every card fits one page);
   - the display: `python tools/nebinfo.py` (help/map files; a line in its INSTRUMENTS table first), then
     `python tools/display_gallery.py` (the README's per-instrument display section and its renders in
     `docs/img/display/`; `--check` says whether it's up to date).
5. **Bookkeeping:** mark the instrument built in `docs/INSTRUMENT_IDEAS.md`, then update the layout lines in
   HANDOFF.md §3, its status in §2, and this file.
6. **Stick:** stage the stick file in `firmware/dist/stage_<name>/`, or copy it to D: if the stick is plugged in.
   Then regenerate the stick's `nebulae_banks.txt` (`tools/stick_manifest.py D:\ --write D:\nebulae_banks.txt`)
   and tell the owner which button and page it lands on.
7. **Commit.** Hand over with a short hardware checklist, then wait for the report.

## 6. Don't
- Push, edit `Code/scripts/`, `Code/localfiles/` or the boot-path Python, or start firmware or platform work unasked.
- Build an instrument before its design walk-through.
- Copy GPL code (Technobear's) or another product's name or branding. Pearls and Echo are renamed on purpose.
- Trust the 6.18 render alone for a Csound instrument.
