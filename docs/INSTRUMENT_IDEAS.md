# Instrument ideas: Pd, Csound, SuperCollider and the platform

Proposed 2026-11-13. Each idea plays to what its engine, or this module, does best. **★ = on the owner's
shortlist.** **First build: stretch.** SC detail is in `docs/SC_IDEAS.md`, and screen/keyboard ideas are in
`docs/HDMI_KEYBOARD.md`.

Already built (so these don't repeat them):
- Pd: gloop (Echo on the stick), glitch, spectral, topo, shimmer, resonator;
- SC: drift, strike, cloud;
- Csound: Pearls, storyteller.

## What each engine is good at here
| Engine | Strengths | Weaknesses |
|---|---|---|
| **Pd 0.52** (vanilla) | ~5 ms control response, sample-accurate logic and tables: the best engine for clocked, in-time things. `sigmund~` (pitch, partials), `bonk~` (onsets), `bob~` (Moog ladder), `hilbert~`. Our Python builders. uf2 loads `.pd_linux` externals from the stick | a thin DSP library; everything is hand-built |
| **Csound 6.11** | The deepest built-in library: `partikkel`, `paulstretch`, `mincer`/`temposcal`, the `pvs` streaming phase vocoder (`pvscross`, `pvsmorph`, `pvsarp`, `pvsbufread`), `tradsyn`/`sinsyn`, scanned synthesis (`scanu`/`scans`), `prepiano`, `barmodel`, `wgbow`, `reverbsc`, `zdf_ladder`, `diode_ladder`, `vosim`. **Native C++ plugins** through uf2's private plugin folder (proven by Pearls) | control logic is clumsier than Pd's |
| **SC 3.10.4** + sc3-plugins | patterns, polyphony, live code, `FM7`, waveguide/STK/piano models, `JPverb`/`Greyhole`, pitch/beat/key tracking, `Concat` | 32 ms latency, 5–10 s start |
| **The platform** | 4 GB RAM (minutes to hours of audio, where Eurorack MCUs have seconds), 4 cores, a proven Bluetooth stack, the stick, our own firmware, one unused EOL gate out | one engine at a time; no CV out |

Effort: S = a few sessions, M = like topo or resonator, L = bigger. CPU is against one audio core.

## Pure Data
| | Idea | What it is | Effort / CPU |
|---|---|---|---|
| ★ | **chop**: slice sequencer: **built 2026-11-14**, awaiting hardware (`patches/09_chop.pd`, guide `patches/09_chop_README.md`, design `docs/CHOP.md`; our own onset detector instead of `bonk~`, Freeze holds the dice, Source = step 1) | Record a loop or load a stick WAV. It is auto-sliced at its onsets (`bonk~`), and a step sequencer clocked by Reset replays the slices in a new order, with per-step probability, ratchets, reverse and pitch. Freeze locks the pattern, Record re-rolls it, File loads the next WAV. In time, with zero added latency | M / low |
| ★ | **vocoder**: **built 2026-11-14** without a walk-through (the owner was away; decisions to review in `docs/VOCODER.md`), awaiting hardware (`patches/10_vocoder.pd`, guide `patches/10_vocoder_README.md`) | A 20-band channel vocoder. Left in = modulator (voice, drums). The carrier is the right input, or an internal supersaw/noise chord on V/oct. Formant shift, freeze of the spectral envelope, unvoiced-noise detection | S–M / low |
| ★ | **shift**: frequency shifter + barber-pole: **built 2026-11-14** (4 questions, then auto; `patches/12_shift.pd`, design `docs/SHIFT.md`), awaiting hardware | A single-sideband shifter (`hilbert~`) with V/oct-able shift, inside a feedback delay: endlessly rising or falling echoes. Ring-mod mode; opposite shift per side | S / low |
| ★ | **topo kits**: **built 2026-11-14** as a sibling patch without a walk-through (decisions to review in `docs/TOPOKITS.md`), awaiting hardware (`patches/11_topokits.pd`) | topo's patterns playing sample kits from the stick, with kit choice on the alt layer (the Source gate jack stays step-1 reset) | S–M / low |

## Csound
| | Idea | What it is | Effort / CPU |
|---|---|---|---|
| ★ | **stretch**: **built 2026-11-13**, awaiting hardware (`instr/stretch.instr`, guide `docs/manual/15_stretch.md`) | Extreme time-stretch and freeze of stick files or a captured input (`mincer`, phase-locked vocoder): 10×–1000× slower with the pitch unchanged. Start scrubs, Speed = stretch, Pitch = transpose (V/oct), layers, blur and a reverb tail. Measured at 1.2–1.5× the factory looper's CPU | S / medium |
| ★ | **morph**: cross-synthesis: **built 2026-11-14** without a walk-through (decisions in `docs/MORPH.md`), awaiting hardware (`instr/morph.instr`, guide `docs/manual/16_morph.md`) | `pvscross` / `pvsmorph` / `pvsvoc`: one source's spectral envelope on the other (L↔R, or input ↔ stick file). Blend morphs between them, with freeze per side and a spectral arpeggiator (`pvsarp`) on V/oct | M / medium |
| ★ | **scan**: scanned synthesis: **built 2026-11-14** without a walk-through (decisions in `docs/SCAN.md`; `scanu` is missing from the module's Csound, so the string is written out), awaiting hardware (`instr/scan.instr`, guide `docs/manual/17_scan.md`) | A mass-spring string whose shape is the waveform. Knobs = mass, stiffness, damping, centring; Reset strikes it; audio input can excite it | M / low–medium |
| ★ | **pulsar**: a granular oscillator: **built 2026-11-14** without a walk-through (`instr/pulsar.instr`, design `docs/PULSAR.md`), awaiting hardware | `partikkel` as a playable V/oct voice: pulsar/trainlet synthesis, formant grains, per-grain FM, grain masks | M / medium |
| | **plugin ports** | Mutable Instruments' MIT DSP as Csound plugins (the Pearls route), e.g. a Plaits-style macro oscillator or an Elements-style modal voice, renamed | M each |

## SuperCollider (detail in `docs/SC_IDEAS.md`)
| | Idea | What it is | Effort / CPU |
|---|---|---|---|
| ★ | **sc_pattern** (**built 2026-11-14**, `sc/05_sc_pattern.scd`, docs/SC_PATTERN.md) | A generative sequencer with its own 4 voices: Euclidean/probability patterns quantised to a scale; mutate, lock, home | M / low |
| ★ | **sc_follow** (**built 2026-11-14**, auto-designed: docs/SC_FOLLOW.md) | Tracks the input's pitch and beat; adds a harmony in the detected key, a sub-octave, or arpeggios in time | M / medium |
| ★ | **sc_mosaic** (**built 2026-11-14**, auto-designed: docs/SC_MOSAIC.md) | Concatenative resynthesis: the input answered with matching fragments of a stick file | M / medium |
| ★ | **sc_space** (**built 2026-11-14**, auto-designed: `sc/08_sc_space.scd`, docs/SC_SPACE.md) | `Greyhole` diffuse delays into `JPverb`, with freeze and ducking | S / low–medium |

## Drones and listening
Brainstormed 2026-11-14. The owner: "I quite like the idea of drone synths" and "something that detects/interacts
with incoming audio". They picked the first four.

| | Idea | What it is | Engine / effort |
|---|---|---|---|
| ★ | **tanpura**: **built 2026-11-15** (`instr/tanpura.instr`, docs/TANPURA.md) | Four plucked strings with a buzzing (jawari) bridge, cycling by themselves; a clock on Reset takes over | Csound / M |
| ★ | **partials**: **built 2026-11-14** (`patches/13_partials.pd`, docs/PARTIALS.md) | 16 sine partials: masks, stretch, tilt, drift, random deals | Pd / S-M |
| ★ | **chorale**: **built 2026-11-15** (`instr/chorale.instr`, docs/CHORALE.md) | A choir drone singing vowels; chords on Source | Csound / M |
| ★ | **swarm**: **built 2026-11-14** (`sc/09_sc_swarm.scd`, docs/SC_SWARM.md) | 32 drifting detuned oscillators; gathers onto chords | SC / S |
| ★ | **radiate**: **built 2026-11-15** (`instr/radiate.instr`, docs/RADIATE.md; the owner's own idea, after QPAS) | A stereo filter of four resonant peaks: Radiate, shapes, smile, self-oscillation, pings, FM from the right input | Csound / M |
| ★ | **gurdy**: **built 2026-11-15** (`instr/gurdy.instr`, docs/GURDY.md; the owner's idea) | A hurdy-gurdy: bowed drones, crank on Speed, melody on Start, the buzzing dog | Csound / M |
| ★ | **plates**: **built 2026-11-15** (`instr/plates.instr`, docs/PLATES.md; after the Lyra-8) | Eight voices in pairs, touched in on buttons/gates, neighbour FM, hyper LFO, delay, distortion | Csound / M |
| ★ | **veil**: **built 2026-11-15** (`instr/veil.instr`, docs/VEIL.md; after the Vhikk X) | Fourteen drone algorithms in two banks (bank 2 added 2026-12-15 from the Vhikk X's second bank) on the same overtone/formant/spread/cross-mod knobs, drift, randomise, space, shimmer | Csound / M-L |
| ★ | **register**: **built 2026-11-15** (`instr/register.instr`, docs/REGISTER.md; after the Hikari Monos) | Shift-register noise clocked by Pitch, locked loops, dividers, a Korg 35 filter the register can step | Csound / M |
| ★ | **hex**: **built 2026-11-15** (`instr/hex.instr`; after the Make Noise Strega) | Tones poured into a clocked time/filter experiment, agitated | Csound / M |
| ★ | **cauldron**: **built 2026-11-15** (`instr/cauldron.instr`; after the Make Noise Bruxa) | The same experiment as an input effect, Time on 1V/oct, self-patches | Csound / M |
| ★ | **quartet**: **built 2026-11-15** (`instr/quartet.instr`; after the Neutral Labs Elmyra 2) | Four touch wavetable voices, 11 programs, ladder, runaway delay, bite | Csound / M |
| ★ | **somnus**: **built 2026-11-15** (`instr/somnus.instr`; after the Befaco Oneiroi) | Stereo oscillators + 5 s looper through filter, resonator, echo, ambience; randomise/undo | Csound / M-L |
| ★ | **avalanche**: **built 2026-11-15** (`instr/avalanche.instr`; after the Jolin Lab Tabor) | Four relaxation oscillators kicking each other into rhythms or tones, a shutter, starve, fuzz | Csound / M |
| ★ | **lattice**: **built 2026-11-15** (`instr/lattice.instr`; after the Make Noise Soundhack Plexiphon) | A stereo delay network, modeless from reverb to multi-tap echo, super-infinite | Csound / M |
| ★ | **horizon**: **built 2026-11-15** (`instr/horizon.instr`; after the Bastl Dark Matter) | A feedback loop you play into: drive, boosts, overdrive, dynamics open or duck it | Csound / S-M |
| ★ | **prism**: **built 2026-11-15** (`instr/prism.instr`; after the 4ms SMR) | Six resonant filters on 11 scales, rotating and morphing, odds left / evens right | Csound / M |
| ★ | **tangle**: **built 2026-12-05** (`instr/tangle.instr`, docs/TANGLE.md; the owner's idea, after the Benjolin; four walk-through rounds) | Two triangle oscillators, soft-comparator PWM, a 3-16 step register (XOR, lock, chaos, external clock, input as data), a nonlinear stereo SVF, five output modes, the gate out | Csound / M |
| ★ | **expanse**: **built 2026-12-11** (`instr/expanse.instr`, docs/EXPANSE.md; the owner's request, after the Make Noise Erbe-Verb; engine and panel left to Claude) | An 8-line reverb from coffin to heaven (Size glides with doppler), decay to 120 %, cyclic/ergodic/shimmer modulation to audio rate, reverse, tilt, clock sync, rein, Freeze = infinite | Csound / M |
| ★ | **drip**: **built 2026-12-12** (`instr/drip.instr`, docs/DRIP.md; the owner's brief, adapting their BioMimicry card) | Eight objects in six ecosystems (rain, taps, bounces, contagion, frog chorus, weather) struck as water, wood, stone, glass or metal; Order draws the ecosystem into clock-related rhythm; freeze loop, spook, ears, routable Pulse | Csound / L |
| ★ | **contour**: **built 2026-12-12** (`instr/contour.instr`, docs/CONTOUR.md; the owner's brief, after the Stochastic Instruments Strange-R; two walk-through rounds) | Three correlated random walks (Rho, Delta) stored as contour before quantising; Freeze captures and loops them, Start/Size steer the playhead once touched, Overlap varies, Record writes, File restores; 13 scales, weighting, modal / fifths / Neo-Riemannian harmony, chaos; six voices; Input as contour; an oscillator zone | Csound / L |
| ★ | **flutter**: **built 2026-12-12** (`instr/flutter.instr`, docs/FLUTTER.md; the owner's brief, after Meng Qi's Wing Pinger; one walk-through round) | Two ZDF 4-pole ladders with ring-time resonance (the same decay at every pitch), comparators, counters (Speed), self / cross pings by mode, cross-FM, cross-fed shift registers stepping the pitch on a scale, lock, hush, input, six Pulse sources; no oscillator, no random numbers | Csound / M-L |
| ★ | **mimic**: **built 2026-12-14** (`instr/mimic.instr`, docs/MIMIC.md; the owner's idea from the contour discussion; two walk-through rounds) | Records Pitch movement (jack + encoder) as notes with their timing, any length to 60 s, clock-snapped; loops (Freeze) or plays once per Reset (a steady clock locks it); Pitch then transposes; contour's playhead walk, variation, scale, harmony, stretch, trim, voices; Source records the walker; File undo / clear | Csound / M |
| ★ | **ricochet**: **built 2026-12-12** (`instr/ricochet.instr`, docs/RICOCHET.md; the owner's brief, after Peter Blasser's Fourses; two walk-through rounds) | Four bounds/bounce horses whose bounds are their neighbours: rise/fall slopes with exact in-sample turns, coupling to the Fourses topology, a lean into paradox waves, six range sets, kicks, held bounds, an Intersexon S&H, the inputs as bounds, six routings, a Pulse out from the network; no random numbers | Csound / M-L |
| ★ | **mutual** (Mutual Resonance): **built 2026-12-26** (`instr/mutual.instr`, docs/MUTUAL.md; the owner's brief, after the SOMA Lyra-8 FX; two walk-through rounds) | Two delay lines (1 ms - 2 s) in one per-sample loop: feedback from echoes to self-oscillation, coupling that keeps the energy (in phase / inverted), audio-rate self / cross / mutual bending of the times, texture (band / grit), strikes, breath, clear / damp, level-matched parallel drive, stereo A/B | Csound / M |
| ★ | **observatory** (Feedback Observatory): **built 2026-12-26** (`instr/observatory.instr`, docs/OBSERVATORY.md; the owner's brief, after the Bastl Dark Matter and no-input mixing; four walk-through rounds) | Two no-input-mixer loops in one per-sample opcode: three resonant EQ peaks (Colour in tune, 1 V/oct), Tension delay (bends, then mode hops), drive into saturation, an in-loop compressor with hysteresis (Pump: bursts), coupling with cross-modulation and leader / follower levels (the loops chase), input dynamics (feed / duck, colour, jolts), lock, strikes, breath, clear / damp, a right-channel send/return insert; no random numbers | Csound / M-L |
| ★ | **tetrad** (the owner's Quartat, renamed: 019 is quartet): **built 2026-12-26** (`instr/tetrad.instr`, docs/TETRAD.md; the owner's brief; three walk-through rounds) | Four oscillators as ratios (1/5..5, Free / Harmonic / Rational / Chromatic on Record) of one fundamental (Window 0.05 Hz - 1 kHz, semitones above 20 Hz; Pitch 1 V/oct), shapes off..narrow pulse (alt), eleven algorithms on File (free, parallel / cascade / mutual / circular FM, ring, sync, Kuramoto-style swarm, predator-prey ecology, logic, chirp: added after hardware round 2), Blend = coupling, drift (Speed / alt Blend, Freeze holds), Reset / Source = phases to 0 / scatter, Pulse = A's cycle divided | Csound / M-L |
| ★ | **murmur**: **built 2026-12-13** (`instr/murmur.instr`, docs/MURMUR.md; the owner asked whether daylight noise's sweet nothings could be rebuilt; four walk-through rounds) | A voice that speaks a word per gate from 1,123 words in 40 topics (sweet to dark), each linked to the last by rhyme or topic; TD-PSOLA onto the 1 V/oct note, her own contour partly kept; vowels landed on a predicted beat; a 64-word line (charm), new lines (curse); hold, throat, space; ears; our own words, a TTS voice (Kokoro bf_emma) | Csound / L |
| | **spiral** | An endless rising/falling Shepard–Risset drone | Pd / S |
| | **accrete** | Each note you play is caught as a frozen spectrum and layered in: a drone that builds from your playing (recommended next) | SC or Pd / M |
| | **memory** | Tracks the pitches you play; the most-played become a slowly gathering drone chord | SC / M |
| | **sympathetic** | 24 resonators tuned to the input's key, rung by your sound (sympathetic strings) | Csound or Pd / M |
| | **breathe** | A drone that ducks and darkens while you play and swells in the gaps | Pd / S |
| | **answer** | Call and response: hears a phrase, plays back a variation of its rhythm and contour in the gap | Pd / M-L |

## From norns (2026-11-29)
The owner asked which monome norns scripts (norns.community, monome/we) offer something new here. Ideas only: norns
code is mostly GPL. monome/we (PolyPerc, PolySub, KarplusRings) adds nothing new. Grid/screen/MIDI/crow scripts,
loopers, granular, reverbs and drones are covered already or don't fit a panel without a screen. **★ = picked by the
owner (radio, infinity series, west-coast voice, bounce).**

| | Idea (after) | What it is | Engine / effort |
|---|---|---|---|
| ★ | **radio** (ortf, pirate-radio, uhf): **built 2026-11-29** (`sc/11_sc_radio.scd`, docs/SC_RADIO.md; firmware uf2_4 for the `radio/` folder), awaiting hardware | Stick files as stations on a dial, playing all the time; static and bleed between; AM/FM/shortwave; scan, seek, live input, recorded stations | SC / M |
| ★ | **infinity series** (nørgård): **built 2026-11-29** (`sc/12_sc_series.scd`, docs/SC_SERIES.md, auto-designed), awaiting hardware | Per Nørgård's self-similar melody; layers at ½×, 2×, 4× make canons; interval, offset, scale, voices; clock on Reset | SC / S-M |
| ★ | **west-coast voice** (passersby): **built 2026-11-29** (`sc/13_sc_west.scd`, docs/SC_WEST.md, auto-designed), awaiting hardware | Complex oscillator, wavefolder, FM, a low-pass gate pinged by Reset, glide on V/oct | SC / S-M |
| ★ | **bounce** (boingg, rebound): **built 2026-11-29** (`patches/14_bounce.pd`, docs/BOUNCE.md, auto-designed), awaiting hardware | Balls dropped by a gate bounce faster as they settle (gravity, elasticity); ping a voice or echo the input in accelerating repeats | Pd / S-M |
| | **cellular automaton** (less concepts) | An elementary CA rule on one knob; its cells pick notes for two voices; gate reseeds, Freeze holds | Pd or SC / S |
| | **rungler** (benjolis, blippoo) | Two oscillators, a shift register feeding their pitch, a twin-peak filter | SC / S-M |
| | **turntable** (turntable, rpmate) | Platter inertia, brake/spin-up, scratching from CV on Start | Pd / S-M |
| | **tape wear** (tapedeck) | Saturation, wow and flutter, hiss, dropouts, age | SC or Pd / S-M |
| | **acid line** (acid-test): **built 2026-12-16** (`sc/15_sc_acid.scd`, docs/SC_ACID.md), awaiting hardware | A generative bassline with accents and slides into a diode ladder, clocked by Reset | SC / M |
| | **rotary speaker** (leslie) | Doppler and tremolo with rotor inertia | SC or Pd / S |

### norns, round 2 (2026-12-16): the owner's shortlist
The owner asked for more norns ideas and picked these six (ideas only, no norns code). Not wanted: anything that
relies on the companion display (orbits/euclidigons, the cellular automaton's drawn generations). Dropped as
covered: rungler (tangle), chaotic melody (contour), speech (murmur), chords (veil bank 2), breaks (chop), drums
(topokits); rotary speaker not picked. Each gets a step-by-step design walk-through before it is built.

| Idea (after) | What it is | Engine / effort |
|---|---|---|
| **acid line** (acid-test) | A generative bassline with accents and slides into a squelchy ladder filter, clocked by Reset | SC or Csound / M |
| **turntable** (turntable, rpmate): **built 2026-12-16** (`sc/16_sc_turntable.scd`, docs/SC_TURNTABLE.md; SC, not Pd; records in a stick `records/` folder, fw uf2_12), awaiting hardware | Platter inertia, brake and spin-up, scratching from CV on Start | Pd / S–M |
| **tape deck** (tapedeck): **built 2026-12-16** (`sc/17_sc_tapedeck.scd`, docs/SC_TAPEDECK.md; SC), awaiting hardware | Saturation, wow and flutter, hiss, dropouts, age (more than cauldron's wow & flutter button) | SC or Pd / S–M |
| **command looper** (the softcut sequencers): **built 2026-12-16** (`sc/18_sc_cmdloop.scd`, docs/SC_CMDLOOP.md; SC), awaiting hardware | A looper played by a clocked sequence of commands: reverse, half, double, skip, repeat, restart; Start picks the program, Density mutates it | Pd / S–M |
| **tabla** (tambla): **built 2026-12-16** (`instr/tabla.instr`, docs/TABLA.md; Csound), awaiting hardware | A modelled tabla in proper cycles (teental 16, rupak 7, jhaptaal 10); Reset = a tihai landing on sam; the bayan bends | Csound / M |
| **multisample player** (timber, mx.samples): **built 2026-12-19** (`sc/19_sc_multisample.scd`, docs/SC_MULTISAMPLE.md; SC; a `samples/` folder, fw uf2_15; demo: Philharmonia clarinet), awaiting hardware | A stick folder of instrument samples played chromatically on V/oct, round robin, velocity from a knob or CV (firmware stickfolders already mirrors folders) | Pd or Csound / M (+ firmware folder entry) |

**Multisample player, designed with the owner 2026-12-16 (4 steps, built after the tabla):** SuperCollider. Samples in `samples/<instrument>/` on the stick, named by note (`C3.wav`, `F#2.wav`, `Bb4.wav`; `_v1`.. velocity layers, `_rr1`.. round robins), missing notes pitched from the nearest; firmware uf2_13 (the folder copier with subfolders, as `display/`). The owner records their own sets. Played by gates on Reset at 1V/oct, 8 voices (oldest stolen). Layout A: Density = velocity (knob + CV), Size = release, Overlap = attack, Window = tone (opens with velocity), Start = sample start, Blend = space, Pitch = note, Speed = octave transpose (none between the clicks); File = next instrument (held 1 s = previous), Freeze = sustain pedal, Record = sample your input as a new instrument tuned to Pitch's note (RAM only), Source = round robin on/off. Alt: detune spread, voices 8 -> 1, velocity curve, loop sustain, filter resonance, input mix.

## With the firmware extensions (2026-12-28)
The owner asked for instruments that use the newer firmware (stick folders `samples/` `midi/` `words/` `radio/`
`records/`; SC's raw encoder steps `speedsteps` / `pitchsteps`, all five jack levels `gatelevels`, `scconfig`; the
Csound gate out; 1500 MHz; our own UGens and Csound plugins) and haven't been tried. They picked the **time machine**
(above, built as sc_hindsight). Not built yet:

| Idea | What it is | Engine | Uses | Effort |
|---|---|---|---|---|
| **autoharp** | Five chord bars on the five gate jacks / buttons (held = that chord's strings open), Start sweeps across the strings (CV strums), Reset strums the chord, Pitch transposes (recommended next) | SC (`DWGPlucked`) | `gatelevels`, `resetgate` | M |
| **groove library** | Drum MIDI files from `midi/` played through `samples/` kits, clocked by Reset; File = next groove, Density thins, Overlap = humanise / swing, Freeze = fill | Pd (tight timing) | `midi/` + `samples/` | M |
| **change ringing** | Church bells ringing real methods (Plain Bob, Grandsire, Stedman) on 5-12 bells; Reset = next row, File = method, Pitch = tenor; gate out on the treble | Csound | gate out | M |
| **gamelan** | Interlocking polos / sangsih over a gong cycle, pelog / slendro with paired beating (ombak); File = irama (half tempo, double density) | Csound or SC | gate out (Csound) | M |
| **convolver** | The input convolved with any stick WAV (rooms, or voices / drums for cross-synthesis); Freeze captures the live input as the impulse | Csound `ftconv` / SC `PartConv` | 1500 MHz | M |
| **harmonium** | **Built 2026-12-28 as sc_harmonium (SC 25, docs/HARMONIUM.md)**: drones on the buttons (their jacks while held), Size = drone sets, Pitch = the solo melody, Speed or Reset gates pump the bellows (Speed's position, not its steps: steady between the clicks) | SC | `gatelevels`, `resetgate` | M |
| **friction** | **Built 2026-12-30 as sc_friction (SC 27, docs/FRICTION.md)**, from the owner's brief (not on this list before): the encoders' raw steps as a bow (clockwise) and a damper (anticlockwise) on two coupled modal bodies, six materials; a reusable gesture estimator | SC | `speedsteps` + `pitchsteps,hold` + `gatelevels` (uf2_18) | M |
| **pressure vessel** | **Built 2026-12-30 as sc_vessel (SC 28, docs/VESSEL.md)**, from a list of "turn both ways" follow-ups the owner passed on (with Bellows & Valve folded in): two air chambers pumped and vented by the encoders, five voices on valves that steal air from each other, chattering safety valves; our Vessel UGen. Still on that list, recommended: Seismograph (stress stored by turning, released as quakes), Polisher (persistent spectral smoothing / roughening, per-band state in SpecBands) |
| **billow** | **Built 2026-12-30 as sc_billow (SC 29, docs/BILLOW.md)**, from the owner's brief (not on this list before): an envelope-driven reverb where the input reshapes its own space (an envelope with signed amounts on pre-delay, size, diffusion, decay, mix, damping; input / wet / triggered / cycling), six original spaces, freeze, reverse pre-delay, noise bursts; on our Billow UGen (an 8-line FDN) | SC + UGen | | M |
| **helix** | **Built 2026-12-31 as sc_helix (SC 30, docs/HELIX.md)**, the owner's pick from "another idea for the encoders as fully rotary": Shepard-Risset tones that glide up or down for ever on Speed, a chord walking the circle of fifths on Pitch, flywheel, cruise, the input through the helix | SC | `speedsteps` + `pitchsteps,hold` (uf2_18), `speedcv` (uf2_20) | M |
| **weather** | **Built 2027-01-01 as sc_weather (SC 31, docs/WEATHER.md)**, from the owner's "something that creates wind/pink noise/atmospherics": wind, rain, sea and thunder in four scenes, intensity on Speed, a howl in tune, indoors on Source, the weather changing on its own on Record. Not built from that list (still open): Tint (a coloured-noise instrument), Whistler (natural VLF radio), Far (an outdoors effect) | SC | `speedsteps,hold` (uf2_17), `speedcv` (uf2_20) | M |
| **aviary** | Synthesised birdsong: species with call grammars, calling and answering; Speed = time of day, Density = flock, input jolts startle them | Csound | | M |
| **bytebeat** | One-line 8-bit formulas: File = formula, knobs = constants, Pitch = sample rate | Pd or Csound | | S |
| **trigger extractor** | Drums in -> gate out on kicks / snares, plus a resynthesised layer | Csound | gate out | S-M |

## The platform (not this round)
| Idea | What it is | Effort |
|---|---|---|
| **BLE-MIDI** | The Nebulae as a Bluetooth MIDI device, on the storyteller's radio stack: knobs/CV/gates out as MIDI, and MIDI in to play any instrument | M–L |
| **time machine**: **built 2026-12-28 as sc_hindsight** (`sc/23_sc_hindsight.scd`, docs/HINDSIGHT.md; our Hindsight UGen, uf2_18's Pitch steps as the jog), awaiting hardware | Always records the last 30–60 min in RAM: scrub back in time, replay what happened 10 minutes ago, save a span to the stick | M |
| **gate out (uf1b)** | Lets Pd/SC drive the EOL jack: gate-out sequencers, drums in / trigger out, clock divide | S–M (firmware) |

## How each one gets built
A design walk-through with the owner comes first (panel, buttons, alt layer), one step at a time. Then:
- **Pd:** a builder in `tools/` called from `tools/gen.py`, with offline batch tests and `wavcheck`;
- **Csound:** an `.instr`, with every opcode checked against the 6.11 source, rendered offline, and CPU measured;
- **SC:** `sc/NN_*.scd` with `tools/sctest.py`, `sc_nrt_tests.py` and `sc_osc_tests.py`.

Each build ends with a manual section in `docs/manual/`, the stick map, and the owner's hardware test.
