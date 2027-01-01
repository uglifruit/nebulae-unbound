# SuperCollider instruments for the Nebulae (uf2)

These run in the **SC bank**: hold Speed, turn Speed clockwise **past Pd**, so the right Speed light turns **blue**.
Then press a lit button. Expect about 5–10 s of silence while SuperCollider starts.

| File | What it is | Needs |
|---|---|---|
| `01_sctest` | Test patch: a plucked saw for checking the controls | Reset to play |
| `02_sc_drift` | Evolving drone / pad | Nothing, it sounds at once |
| `03_sc_strike` | Plucked string with a resonant body | Reset (button or gate), or Record for auto-pluck |
| `04_sc_cloud` | Granular clouds from the audio input | Audio patched in |
| `05_sc_pattern` | Generative sequencer: lead, bell, bass, hat on Euclidean patterns in a scale | Nothing (its own tempo), or a 16th clock into Reset |
| `06_sc_follow` | Listens to a melody and plays a harmony in its key, held or arpeggiated | A melody patched in |
| `07_sc_mosaic` | Rebuilds the input from matching pieces of a stick file (concatenative) | Audio in, and recordings on the stick |
| `08_sc_space` | Diffuse delays into a long reverb, with freeze, duck and shimmer (guide `docs/manual/19_sc_space.md`, design `docs/SC_SPACE.md`) | Audio patched in |
| `09_sc_swarm` | A drone of 32 drifting oscillators that gather onto a chord (guide `docs/manual/19_sc_swarm.md`, design `docs/SC_SWARM.md`) | Nothing, it sounds at once |
| `10_sc_snap` | Polyphonic pitch quantiser: pulls every pitched partial of the input onto a scale or chord (our SpecSnap UGen; guide `docs/manual/19b_sc_snap.md`, design `docs/SC_SNAP.md`). Needs the runtime with SpecSnap: `python tools/scbundle.py --specsnap` builds that `sc_runtime.tgz` (after `tools/specsnap_build.sh`). Tests: `python tools/sc_snap_patch_tests.py` | Audio patched in |
| `10_sc_snapcheck` | Hardware check of our SpecSnap UGen (not an instrument): the input snapped to a scale (Window = strength, Overlap = transients bypass, Start = scale, Pitch = root), Record writes a CPU report to `snapcheck.txt` (docs/SC_SNAP.md). Needs the SpecSnap runtime, as `10_sc_snap` | Audio patched in |
| `11_sc_radio` | A radio whose stations are your files (the stick's `radio/` folder, firmware uf2_4; or root files named `radio_*`): a dial with static between, three bands, scan, seek, a live-input station, recorded stations (guide `docs/manual/19c_sc_radio.md`, design `docs/SC_RADIO.md`) | Files in `radio/` on the stick |
| `12_sc_series` | Per Nørgård's infinity series as a canon: up to 4 voices at 1, ½, ¼, ⅛ speed that always fit; loop, inversion, retrograde, its own voices (guide `docs/manual/19d_sc_series.md`, design `docs/SC_SERIES.md`). Tests: `python tools/sc_series_tests.py` | Nothing (its own tempo), or a clock into Reset |
| `13_sc_west` | A west-coast voice: FM oscillator, sine wavefolder, low-pass gate struck from Reset (guide `docs/manual/19e_sc_west.md`, design `docs/SC_WEST.md`). Tests: `python tools/sc_west_tests.py` | Reset (button or gate), or Freeze to hold it open |
| `15_sc_acid` | A generative acid bassline: 16 steps of notes, rests, accents and slides through a 3-pole 303-style filter; you play the squelch, the line mutates until locked; File tap = a new line, held = the next of 17 scales; alt Start = groove (straight 16ths -> syncopated) (guide `docs/manual/19f_sc_acid.md`, design `docs/SC_ACID.md`). Tests: `python tools/sc_acid_tests.py` | Nothing (its own tempo), or a clock into Reset |
| `16_sc_turntable` | A turntable to scratch: records from the stick's `records/` folder (firmware uf2_12) or a dubplate cut from your input; a motor with inertia, your hand on Start, scratch patterns on Reset, locked grooves, needle drop, filter and crossfader (guide `docs/manual/19g_sc_turntable.md`, design `docs/SC_TURNTABLE.md`). Tests: `python tools/sc_turntable_tests.py` | Files in `records/` on the stick, or Record |
| `17_sc_tapedeck` | A tape machine for your input (drive, wow, flutter, age, hiss, dropouts, five tape types), tape stop/start on Freeze, and a loop that wears on every pass (guide `docs/manual/19h_sc_tapedeck.md`, design `docs/SC_TAPEDECK.md`). Tests: `python tools/sc_tapedeck_tests.py` | Audio in; press Freeze to run |
| `18_sc_cmdloop` | A looper played by commands: 16 slices a bar, a command per step (play, reverse, half, double, skip, repeat, back, hold, mute) from 16 programs + mutation, always on the grid; grabs your input or plays files from `records/` (guide `docs/manual/19i_sc_cmdloop.md`, design `docs/SC_CMDLOOP.md`). Tests: `python tools/sc_cmdloop_tests.py` | Files in `records/`, or Record; a clock into Reset |
| `19_sc_multisample` | A multisample player: instruments from the stick's `samples/` folder (one subfolder each, files named by note with `_v` velocity layers and `_rr` round robins; firmware uf2_15), 8 voices on Reset gates at 1V/oct, velocity on Density, sustain pedal, sample your input; demo: a Philharmonia clarinet (guide `docs/manual/19j_sc_multisample.md`, design `docs/SC_MULTISAMPLE.md`) | Speed = octave, Density = velocity |
| `21_sc_mainspring` | A clockwork music box for MIDI files: the stick's `midi/` folder (firmware uf2_17) is the cylinder's pins; wind the spring with Speed (raw encoder steps, uf2_17), or crank it, or a motor; modal tines in six materials, rake, instability, sympathetic resonance, mechanism noises (guide `docs/manual/19l_sc_mainspring.md`, design `docs/MAINSPRING.md`). Tests: `python tools/sc_mainspring_tests.py` | MIDI files in `midi/`, or the built-in study |
| `22_sc_clockwork` | Two hand-wound clockwork mechanisms: Speed winds A (left), Pitch winds B (right; firmware uf2_18 sends its raw steps and holds Pitch at the click, so the jack is clean V/oct), the Record / File jacks wind them too; springs, escapements, friction, coupling that only moves energy; seven machines (music box, clock tower, broken clock, mechanical birds, tin automaton, flywheel, clocks: the works of a pendulum clock and a watch, no notes, clatter: crank, gear clatter, pawls, nothing that rings); it runs down to silence on its own (guide `docs/manual/19m_sc_clockwork.md`, design `docs/CLOCKWORK.md`). Tests: `python tools/sc_clockwork_tests.py` | Nothing: wind it |
| `23_sc_hindsight` | The last 30 minutes, in hindsight: always records the stereo input into a 30-minute tape in RAM (our Hindsight UGen: 21 SC buffers as one ring with exact positions, because BufWr/BufRd lose precision past 5.8 min); Start = how far back (curved, CV scans), the Pitch encoder jogs with audible scrubbing (uf2_18 `pitchsteps,hold`), Blend = live/past, Speed = tape speed, Record = in/out loop/off, File = save to `hindsight/hs_NNN.wav` on the stick, Source = protect, Reset = now / loop start, Freeze = pause; ghosts, age, tone, transpose (guide `docs/manual/19n_sc_hindsight.md`, design `docs/HINDSIGHT.md`). Needs the runtime with Hindsight (`python tools/scbundle.py --specsnap`) and uf2_18. Tests: `python tools/sc_hindsight_tests.py` | Audio in |
| `24_sc_steamworks` | A steampunk clockwork machine, nothing tuned: twelve metal parts (pallets, gear teeth, pawls, crank, levers, cams, an anvil hammer, chains, tappets, latches, loose bolts) rendered at load in eight variants each (a contact pulse into sixteen inharmonic, quickly damped modes), driven from one shaft with a flywheel through ten geared stations with 16-step patterns, so the rhythm repeats like a machine's; Speed = engine, Pitch = part size (V/oct), Start = gearbox (even / as built / odd), Size = housing, Density = mechanisms, Overlap = wear, Window = brass / steel / cast iron, Blend = friction (scrapes, grinding, the brake), File = six machines (clockwork, steam engine, trip hammer, loom, difference engine, automaton), Record = new cams, Freeze = brake, Reset = clutch, Source = steam (guide `docs/manual/19o_sc_steamworks.md`, design `docs/STEAMWORKS.md`). Tests: `python tools/sc_steamworks_tests.py` | Nothing |
| `25_sc_harmonium` | A harmonium: Record / File / Source / Freeze hold four drone notes (lit = sounding; their jacks while high, uf2_18 `gatelevels`), Size = eight drone sets (Sa Pa, Sa Ma, Sa Ni, major, minor, open fifths, Bhairav, quartal), Pitch = the solo melody (1V/oct, semitone keys), Start = the melody in the set's scale, Density = six stops (16' / 8' / 4' / celeste), Speed = pumping (steady between the clicks, hand left, foot right), Reset = a bellows stroke for as long as the gate is high (uf2_16 `resetgate`), Overlap = pump depth, Window = swell, Blend = drones / melody; free reeds modelled as air through a slot, shaped by the wind (guide `docs/manual/19p_sc_harmonium.md`, design `docs/HARMONIUM.md`). Tests: `python tools/sc_harmonium_tests.py` | Nothing; a sequencer into Pitch, gates into Reset |
| `26_sc_interferometer` | A spectral interferometer: a quadrature reference (Speed = signed, 0 Hz at the centre, the click flips; Pitch = fine + 1V/oct) multiplies, shifts and listens to the input; five modes on Window (Interference = stereo I/Q ring modulation, Translation = Hilbert frequency shifting up left / down right, Recursion = the loop shifts and filters every pass, Detection = a lock-in heard as resynthesis, Resonance = a pingable resonator); Size / Density = the band-pass (Density fully anticlockwise = none; Resonance: ring time), Overlap = bandwidth (Detection: lock-in; Recursion: split / anchor), Start = loop time, Blend = feedback (0 until moved after a load); Reset = ping, Record = sync, File tap = clear / held = hush, Freeze = hold the loop (uf2_18: the jack while high), Source = noise (guide `docs/manual/19q_sc_interferometer.md`, design `docs/INTERFEROMETER.md`). Tests: `python tools/sc_interferometer_tests.py` | Audio in, or Reset pings |
| `27_sc_friction` | Friction: two bodies played with the encoders as a bow and a damper. Speed clockwise bows body A, anticlockwise chokes it (energy taken out of the resonators, the top first when slow), still = it rings on; the Pitch encoder does the same to B (uf2_18 `pitchsteps,hold`: the Pitch jack = clean 1V/oct for both); Overlap = coupling (bounded: B sings when A is bowed); File = six materials (String, Bowl, Glass, Plate, Wood, Impossible), Start = tuning, Size = body, Density = resonances, Window = ring time, Blend = bow pressure; Freeze = sustain, Source = the input excites the bodies, Record = snap B's interval, Reset = strike; jacks (uf2_18 `gatelevels`): Record / File bow A / B, Freeze / Source damp A / B. The gesture estimator is a reusable block in the patch (guide `docs/manual/19r_sc_friction.md`, design `docs/FRICTION.md`). Tests: `python tools/sc_friction_tests.py` | Nothing: turn an encoder |
| `28_sc_vessel` | Pressure Vessel: two air chambers pumped (clockwise) and vented (anticlockwise) by the encoders, feeding five voices on valves (Record reed, File flue, Freeze free reed, Source whistle, Reset squealer) that draw air and steal it from each other; Size = chord sets, Density = chamber size, Overlap = the valve between them, Window = the safety valves (they chatter), Blend = air and machine. Needs the Vessel UGen (sc_runtime.tgz from 2026-12-30). docs/VESSEL.md, guide docs/manual/19s_sc_vessel.md, tests tools/sc_vessel_tests.py |
| `29_sc_billow` | Billow: a reverb whose space swells with what you play. An envelope (the input's level, the reverb's own level, a triggered or a cycling rise/fall; File held = the next mode) moves six settings by signed amounts on the alt layer (noon = none): pre-delay, size, diffusion, decay, mix, damping. Speed = rise, Pitch = fall, Start = pre-delay, Size = room (glides, never clicks), Density = diffusion, Overlap = decay 0.2-60 s, Blend = dry / wet, Window = damping; File tap = six spaces (Cavern, Mist, Chamber, Labyrinth, Erosion, Collapse), Record = reverse pre-delay, Source = a swell, Reset = a burst of noise (held 1 s = clear), Freeze = hold (the space still moves); alt Pitch = threshold. On our Billow UGen (an 8-line FDN; sc_runtime.tgz from 2026-12-30). docs/BILLOW.md, guide docs/manual/19t_sc_billow.md, tests tools/sc_billow_tests.py | Audio in |
| `30_sc_helix` | Helix: endless pitch on two wheels. Four Shepard-Risset voices (partials an octave apart under a bell curve, wrapping where silent); Speed's raw steps = the chroma wheel (10 cents a slow detent, accelerating to an octave a turn; uf2_20's Speed jack = a glide), Pitch's raw steps = the wheel of keys (File: fifths, diatonic, whole tone, minor thirds, chromatic; least-movement voice leading), Pitch jack = 1V/oct; Start / Size = the bell's centre / width, Density = chord, Overlap = flywheel, Window = sine / reed / bell, Blend = the input through the helix (paused when unused); Record = cruise, Source = harmonise, Reset = strike, Freeze = brake (guide `docs/manual/19u_sc_helix.md`, design `docs/HELIX.md`). Tests: `python tools/sc_helix_tests.py` | Nothing; turn the encoders |
| `31_sc_weather` | Weather: atmospherics from noise. Four layers (wind: rush, buffeting, tuned openings howling and whistles in the gaps, leaves; rain: drops on leaves / roof / tent / water and a wash; sea: waves that build, crash and draw back over sand or shingle; thunder: a crack when close and a rolling rumble) in four scenes on File (5 s crossfades; alt Start / Size / Density / Overlap = the layer levels). Speed's raw steps = intensity (uf2_20's jack = gusts), Start = near / far, Size = the space (up to a valley's echoes), Density = detail, Overlap = gustiness, Window = surface, Pitch = the howl's root; Record = the weather changes on its own (a wander, fronts), Source = indoors, Reset = the scene's event, Freeze = hold. Seven synths, the silent layers paused. Tests `tools/sc_weather_tests.py`, design `docs/WEATHER.md` |
| `14_display` | Utility, not an instrument (kept off the stick since 2026-12-17: uf2_11 starts the display by itself): starts (or restarts) the HDMI companion display from the stick's `display/` folder; audio passes through. Firmware uf2_8 starts the display by itself, so this is only for a restart (`docs/manual/00_u_display.md`, `display/README.md`) | The `display/` folder on the stick |
| `31-simple` | Technobear's example: a saw drone. **Loud: turn the output down first** | Nothing |

Each control's CV jack adds to its knob, as on every Nebulae instrument. Pitch follows 1 V/oct, and a Pitch click
returns it to the centre.

## 02_sc_drift: drone / pad
Five detuned voices, a morphing oscillator and a drifting resonant filter.

| Control | Does |
|---|---|
| Pitch + V/oct | Pitch, 1 V/oct (click = C4) |
| Start | Oscillator: saw → pulse → sine |
| Size | Detune spread: unison → wide |
| Density | Filter cutoff (80 Hz – 12 kHz) |
| Window | Filter resonance |
| Overlap | Drift depth: the filter and pulse width move |
| Speed (encoder) | Drift rate (slow ↔ fast) |
| Blend | Level |
| Freeze | Sub-octave on/off |
| Source | Chord: adds a fifth and an octave |
| Reset | Swell: the sound dips and blooms back |

Try: Start fully clockwise (sine), Density low, Freeze on for a deep sine drone. Start at noon (pulse), Window up,
Overlap up and Speed slow for a moving resonant pad.

## 03_sc_strike: plucked string
Karplus-Strong string with a pluck-position comb and a wooden body.

| Control | Does |
|---|---|
| Reset (button or gate) | Pluck. A clock or trigger sequence into Reset plays it |
| Pitch + V/oct | Pitch, 1 V/oct (click = C4). A sequencer into Pitch CV + a gate into Reset = a melody |
| Size | Decay (0.3 – 20 s) |
| Density | Brightness of the pluck |
| Window | Body: dry string → resonant wooden body |
| Start | Pluck position: thin (near the bridge) → round (middle) |
| Overlap | Second string: detune and stereo width |
| Record | Auto-pluck on/off (internal clock) |
| Speed (encoder) | Auto-pluck rate (0.5 – 16 per second) |
| Freeze | Sustain: the string rings on |
| Source | Chord: adds a fifth |
| Blend | Level |

## 04_sc_cloud: granular input
A 4-second buffer records the input all the time, and grains read it back pitched and scattered.

| Control | Does |
|---|---|
| Audio in | The source (stereo summed to mono) |
| Start | How far back the grains read (just recorded → 4 s ago) |
| Size | Grain length (20 – 500 ms) |
| Density | Grains per second (1 – 80). The last tenth gives random (dense) grains instead of regular |
| Window | Position scatter around Start |
| Pitch + V/oct | Grain pitch, 1 V/oct (click = original pitch) |
| Overlap | Stereo spread of the grains |
| Speed (encoder) | Pitch scatter: centre (1×) = none; either way = more random detune |
| Blend | Dry / wet |
| Freeze | Stop recording: the buffer holds what it has |
| Reset | A burst of grains |
| Source | Reverse: grains play backwards |

Try: patch a melody in, Blend fully wet, Density at noon, Size small, then Freeze and play with Start and Pitch.

## 05_sc_pattern: generative sequencer
The full guide is in the manual (`docs/manual/18d_sc_pattern.md`); the design and the clock in `docs/SC_PATTERN.md`.
Pitch = root, Start = scale, Size = length, Density = hits, Overlap = mutation, Window = tone, Blend = space,
Speed = tempo (free) / swing (clocked); Reset = 16th clock (scheduled ahead: on time despite the 32 ms latency),
Freeze = lock, Record = mutate, File = home (held: store), Source = voice set B. Tests:
`python tools/sc_pattern_tests.py` (logic in sclang, an NRT render, and the live clock with real OSC pulses).

## 06_sc_follow: it listens and plays along
The full guide is in the manual (`docs/manual/19_sc_follow.md`), the design in `docs/SC_FOLLOW.md`. Pitch = the
harmony interval in scale steps (click = a third), Start = voice, Density = arpeggio, Overlap = voices, Freeze =
hold, Record = below, Source = chromatic, Reset = arpeggio clock, File = arpeggio order. Tests:
`python tools/sc_follow_tests.py` (NRT) and `python tools/sc_osc_tests.py sc/06_sc_follow.scd`.

## 07_sc_mosaic: concatenative resynthesis
The full guide is in the manual (`docs/manual/19_sc_mosaic.md`), the design in `docs/SC_MOSAIC.md`. File = corpus,
Size = grain, Density = match strictness, Start = look-back, Window = search width, Overlap = match features,
Speed = corpus speed, Pitch = transpose; Source = the input's own past, Freeze = freeze the store. Tests:
`python tools/sc_mosaic_tests.py`, `python tools/sc_mosaic_files_test.py`, `python tools/sc_osc_tests.py sc/07_sc_mosaic.scd`.

## 08_sc_space: diffuse delays into a long reverb
The full guide is in the manual (`docs/manual/19_sc_space.md`), the design in `docs/SC_SPACE.md`. Start = delay
time, Size = room size, Density = diffusion, Overlap = delay feedback, Window = decay 0.3-60 s, Blend = dry/space,
Pitch = tone, Speed = movement; Freeze = hold the space (File held = momentary), Record = duck, Source = shimmer,
Reset = clear. Tests: `python tools/sc_space_tests.py` (NRT), `python tools/sc_osc_tests.py sc/08_sc_space.scd`.

## 09_sc_swarm: a drone of drifting oscillators
The full guide is in the manual (`docs/manual/19_sc_swarm.md`), the design in `docs/SC_SWARM.md`. Pitch = note
(click = C2), Size = spread, Density = voices 1-32, Window = wander, Overlap = wave, Speed = breathing, Start = the
chord the swarm gathers onto, Blend = dry/swarm; Source = gather, Reset = shake, Freeze = hold, Record = hush.
Tests: `python tools/sc_swarm_tests.py` (NRT), `python tools/sc_osc_tests.py sc/09_sc_swarm.scd`.

## 11_sc_radio: a radio of your files
The full guide is in the manual (`docs/manual/19c_sc_radio.md`), the design in `docs/SC_RADIO.md`. Start = dial,
Size = fine tune, Speed = scan, Pitch = varispeed, Density = signal, Overlap = fading, Window = band (AM/FM/SW),
Blend = static; File = seek, Reset = random station, Source = live input on the dial, Freeze = stuck signal, Record =
make a station. Tests: `python tools/sc_radio_tests.py` (NRT), `python tools/sc_radio_live_test.py` (the sclang
side, live), `python tools/sc_osc_tests.py sc/11_sc_radio.scd`.

## 12_sc_series: the infinity series as a canon
The full guide is in the manual (`docs/manual/19d_sc_series.md`), the design in `docs/SC_SERIES.md`. Start = where
in the series, Size = loop (fully clockwise = endless), Density = voices 1-4 (each half as fast), Overlap = interval,
Window = timbre, Blend = space, Speed = tempo (clocked: swing), Pitch = root; Reset = clock, Freeze = hold, Record =
retrograde, Source = inversion, File = home. Tests: `python tools/sc_series_tests.py` (logic in sclang, NRT, the
live clock).

## 13_sc_west: a west-coast voice
The full guide is in the manual (`docs/manual/19e_sc_west.md`), the design in `docs/SC_WEST.md`. Start = FM ratio,
Size = FM index, Density = folds, Overlap = decay, Window = shape, Blend = peak, Speed = drift/glide, Pitch = note;
Reset = strike, Freeze = hold open, Record = auto-strike, Source = the input through the folder and gate. Tests:
`python tools/sc_west_tests.py`, `python tools/sc_osc_tests.py sc/13_sc_west.scd`.

## 15_sc_acid: a generative acid bassline
The full guide is in the manual (`docs/manual/19f_sc_acid.md`), the design in `docs/SC_ACID.md`. Start = cutoff,
Size = resonance, Density = env mod, Overlap = decay, Window = accent, Blend = drive, Speed = tempo, Pitch = transpose;
Reset = clock, Freeze = lock (unlit: it mutates), File tap = new line / held = next scale, Record = previous line,
Source = the input through the filter; alt = groove (straight -> syncopated), slides, accents, octave jumps, length, saw/square. Tests:
`python tools/sc_acid_tests.py`, `python tools/sc_osc_tests.py sc/15_sc_acid.scd`.

## 16_sc_turntable: a deck to scratch
The full guide is in the manual (`docs/manual/19g_sc_turntable.md`), the design in `docs/SC_TURNTABLE.md`.
Start = the hand, Speed = scratch pattern, Pitch = pitch, Size = motor torque, Density = loop, Overlap = wear,
Window = filter, Blend = crossfader; Freeze = motor, File = next record / held = dubplate, Record = cut a dubplate,
Source = needle drop, Reset = a pattern. Records: the stick's `records/` folder (firmware uf2_12). Tests:
`python tools/sc_turntable_tests.py`, `python tools/sc_osc_tests.py sc/16_sc_turntable.scd`.

## 17_sc_tapedeck: a tape machine with a wearing loop
Guide `docs/manual/19h_sc_tapedeck.md`, design `docs/SC_TAPEDECK.md`. Start = drive, Size = wow, Density = flutter,
Overlap = wear, Window = age, Blend = input/loop, Pitch = loop speed, Speed = motor; Freeze = run/stop, Record = loop,
File = tape type, Reset = glitch, Source = overdub. Tests: `python tools/sc_tapedeck_tests.py`.

## 18_sc_cmdloop: a looper played by commands
Guide `docs/manual/19i_sc_cmdloop.md`, design `docs/SC_CMDLOOP.md`. Start = program, Density = mutation, Size = step,
Overlap = repeat size, Window = transitions, Blend = mix, Pitch = transpose, Speed = tempo; Reset = clock, Record =
grab, File = next file / held = last grab, Freeze = lock, Source = bypass. Tests: `python tools/sc_cmdloop_tests.py`.

## 19_sc_multisample: your sample sets, played
Guide `docs/manual/19j_sc_multisample.md`, design `docs/SC_MULTISAMPLE.md`. Pitch = note (click C3), Speed = octave,
Density = velocity, Size = release, Overlap = attack, Window = tone, Start = sample start, Blend = space; Reset =
a note (gate), File = next / held = previous instrument, Freeze = sustain, Record = sample your input, Source =
round robin. Samples: the stick's `samples/<instrument>/` (firmware uf2_15); `tools/ms_convert.py` turns a
Philharmonia set into one. Tests: `python tools/sc_multisample_tests.py`, `python tools/sc_osc_tests.py
sc/19_sc_multisample.scd`.

## 20_sc_spectral: Spectral Clouds+, without the clicks
Guide `docs/manual/19k_sc_spectral.md`, design `docs/SC_SPECTRAL.md`. The Pd `05_spectral` (same panel, same
algorithm) on our own C++ UGen **SpecBands** (`sc/ugens/specsnap/src/core/bands.*`, built with SpecSnap by
`tools/specsnap_build.sh`, shipped in `sc_runtime.tgz` by `tools/scbundle.py --specsnap`). A hop's work is spread
over 8 blocks (Pd ran it in one tick: the clicks), latency 2560 samples. Density = probability, Size = bands,
Window = smoothing, Overlap = texture, Start = re-roll rate, Speed = drift, Pitch = spectral pitch, Blend = dry/wet;
Reset = re-roll, Freeze, Source = sealed, Record = gather, File = re-capture; alt: spread, gather decay, tape.
Tests: `python tools/sc_spectral_tests.py` (+ `test_bands` in the UGen build).

## 21_sc_mainspring: a clockwork music box
Guide `docs/manual/19l_sc_mainspring.md`, design `docs/MAINSPRING.md`. Speed = wind / crank, Pitch = tuning,
Start = speed 0.1-4x, Size = rake, Density = instability, Overlap = ring, Window = material, Blend = mechanism noises;
Record = transport (Governed / Ungoverned / Crank / Motor), File = next / held = previous file, Source = loop, Reset =
start, Freeze = pause; alt: tine tuning, inertia, rake irregularity, drift speed, sympathy, inharmonicity, spring
capacity. MIDI files: the stick's `midi/` (firmware uf2_17, which also sends `speedsteps`). Demo files:
`python tools/mainspring_midi.py` -> `sc/midi/`. Tests: `python tools/sc_mainspring_tests.py` (logic, nrt, buttons).

## 22_sc_clockwork: two hand-wound clockwork mechanisms
Guide `docs/manual/19m_sc_clockwork.md`, design `docs/CLOCKWORK.md`. Speed = wind A, Pitch = wind B (jack = 1V/oct),
Start / Size = escapement rate A / B, Density = pins, Overlap = coupling, Window = material, Blend = friction (and the
winding noises' level);
Record = new patterns (its jack winds A), File = next machine / held = next note set (its jack winds B), Source = the
input rings the resonators, Reset = cylinders to the start, Freeze = stop the escapements; alt: common tuning, gear
ratio A / B, pin distribution, coupling character, damping, spring capacity. Needs firmware uf2_18 (`pitchsteps`,
`gatelevels`, read from the patch's `// nebconfig` chunk). Tests: `python tools/sc_clockwork_tests.py` (syntax,
logic, nrt, machines, buttons).

## How they were tested
`python tools/sc_nrt_tests.py` renders each patch in SuperCollider 3.10.4, the module's version, on the PC, with
scripted knob moves, and checks the audio:
- no NaN; peak under the limiter;
- drift: pitch at C4 and one octave up within 1.3 cents; the sub-octave; the swell;
- strike: each pluck in tune within 3 cents (C4, F#4, C3); the decay; auto-pluck rate; sustain;
- cloud: grains follow the input pitch; one octave up; no output once the input stops; Freeze holds the buffer.

`python tools/sc_osc_tests.py` runs each patch live in SC 3.10.4 on the PC. The firmware's own `scsender.py` drives
it, and the test reads every control back from the running synth. (This test found a bug in the first versions of
02–04: they stored the synth as `~neb.synth`, and every control was lost. Fixed 2026-11-11.)

PC and module renders matched exactly in the SC probe, so these results carry over. What only the module can tell:
CPU load, the 5 ms control timing, and how it feels.

## Writing your own
Copy `02_sc_drift.scd`. Every control arrives as OSC `/neb/<name> <value>` on port 3000 (Technobear-compatible).
The patch sends each one to the synth argument of the same name, so you only write the SynthDef and its mapping:
- `pitch` 0–1 with 0.6 = click: `60 + (pitch - 0.6) * 60` semitones = 1 V/oct;
- `speed` 0.625 = 1×, 0.5 = stop;
- the knobs 0–1;
- `freeze`, `record`, `source` are 0/1 latches;
- `reset` is a trigger, which the patch sends as `t_reset`.

`_`-prefixed `.scd` files are hidden from the selector (helpers). Check a new file with
`python tools/sctest.py check sc/x.scd`, then `python tools/sc_osc_tests.py sc/x.scd`.

Watch out with Events (`~neb = ()`): a key with the same name as an Event method calls the method instead. `synth`,
`set`, `play`, `stop`, `free`, `group` and `release` are all methods. Keep the Synth in a plain `~nebSynth`.
