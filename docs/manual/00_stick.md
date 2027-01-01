# Nebulae instruments: how to choose, and what's in this manual

This manual covers every instrument on the stick:
- Qu-Bit's five built in (the factory bank);
- the Pure Data, Csound and SuperCollider instruments we made;
- the community instruments you added.

Each has a guide in the same shape: what it is, a panel map, the controls, the buttons, the alt layer and a quick
start.

## Choosing an instrument (custom firmware uf2)
1. **Hold Speed for 1.5 s**: the selector opens.
2. **Turn Speed** to pick the bank: anticlockwise = **Csound user** (left light), middle = **factory** (both
   lights), clockwise = **Pd** (right light green), clockwise again = **SuperCollider** (right light **blue**).
3. **Turn Pitch** to pick the page of five. The Pitch light shows the page: white = 1–5, orange = 6–10, yellow =
   11–15, blue = 16–20, green = 21–25, purple = 26–30. After that the six colours come round again with the
   lights **blinking slowly** (31–60), then **blinking fast** (61 on). There's no limit per bank (firmware uf2_5).
4. **Lit buttons** have an instrument; the bright one is running. **Press one** and it loads straight away.
5. Pitch or Speed **click** leaves without loading.

With the **companion display** (its own section below), a screen shows the whole bank while you choose.

The five buttons, left to right, are **Record, File, Source, Reset, Freeze**: positions 1–5 of each page.

**Which button is which instrument:** the instruments sit in name order (digits before letters), so adding one
moves the others along. The current map is **`nebulae_banks.txt`** on the stick, regenerated whenever the stick
changes. This manual doesn't list positions, so it stays right however the stick is arranged.

Instruments made after another instrument say so in the index below and in an **Inspired by** line at the
top of their guide.

**The alt layer:** on every instrument, hold **Source** and turn a knob (or press a button) to reach its second
function. With the custom firmware (uf2_2 or later) every knob picks up: when you hold or let go of Source, a
knob keeps its value until you turn it to that value or through it, then carries on from there, so nothing jumps.
With uf2_3 or later the buttons show the way while you turn a held knob, reading left to right like a meter:
**Record** blinks = its value is much lower than the knob, **File** = a little lower, **Reset** = a little
higher, **Freeze** = much higher. All four flash once when it picks up.

## In this manual
| Instrument | Bank | What it is |
|---|---|---|
| **a_granularlooper** | factory | Qu-Bit's granular looper: files from the stick or live recording, cut into grains |
| **b_oneshot** | factory | Qu-Bit's four-voice sample player: four buttons trigger four stick files |
| **c_synth** | factory | Qu-Bit's simple synth voice: two oscillators, a sub and a ladder filter |
| **d_effects** | factory | Qu-Bit's delay into reverb |
| **e_testio** | factory | Qu-Bit's input-to-output test |
| **gloop** (on the stick as Echo) | Pd | A 4-head looper (after the Cutlasses Gloop) |
| **glitch** | Pd | A clocked beat-repeater and breakbeat slicer (after your Workshop Computer Glitch) |
| **spectral** | Pd | Spectral Clouds+: a frozen, gathered, playable spectrum (after Spectral Clouds / your WorkshopSpectral). Retired from the stick: it clicks on the module; **sc_spectral** replaces it |
| **topo** | Pd | A drum-pattern map and drum synth (after Mutable Instruments Grids) |
| **shimmer** | Pd | A shimmer reverb |
| **resonator** | Pd | Exciter → resonator → delay (after the Morphor ECHON) |
| **chop** | Pd | A slice sequencer |
| **vocoder** | Pd | A 20-band vocoder |
| **topo kits** | Pd | Topo playing your sample kits (after Grids, through topo) |
| **shift** | Pd | A frequency shifter in a feedback delay |
| **partials** | Pd | An additive drone organ |
| **bounce** | Pd | Bouncing-ball echoes of the input |
| **Durm** | Pd | Eli Pechman's four-voice drum machine |
| **Plasma Membrane** | Pd | Eli Pechman's phase-modulation voice |
| **ReconetC!** | Pd | Radek Rudnicki's generative dual sample slicer |
| **Rhythmic Chords** | Pd | Qu-Bit's example: chords with a rhythm |
| **stretch** | Csound | Extreme time-stretch and freeze |
| **morph** | Csound | Spectral morphing / cross-synthesis |
| **scan** | Csound | Scanned synthesis |
| **pulsar** | Csound | Pulsar synthesis |
| **tanpura** | Csound | A self-playing tanpura drone (after the Indian tanpura) |
| **chorale** | Csound | A choir drone |
| **radiate** | Csound | A stereo filter of four resonant peaks (after the Make Noise QPAS) |
| **gurdy** | Csound | A hurdy-gurdy (after the medieval instrument) |
| **plates** | Csound | An eight-voice drone you touch into life (after the SOMA Lyra-8) |
| **veil** | Csound | A drone voice with fourteen algorithms in two banks (after the Forge TME Vhikk X) |
| **register** | Csound | Shift-register noise (after the Hikari Monos) |
| **hex** | Csound | A tonic spilled into a time/filter experiment (after the Make Noise Strega) |
| **cauldron** | Csound | Your sound poured into a time/filter experiment (after the Make Noise Bruxa) |
| **quartet** | Csound | Four wavetable voices, eleven programs, a runaway delay (after the Neutral Labs Elmyra 2) |
| **somnus** | Csound | Oscillators and a looper through filter, resonator, echo, ambience (after the Befaco Oneiroi) |
| **avalanche** | Csound | Four oscillators that charge, fire and kick each other into rhythms (after the Jolin Lab Tabor) |
| **lattice** | Csound | A network of delays, from reverb to multi-tap echo (after the Make Noise Soundhack Plexiphon) |
| **horizon** | Csound | A feedback loop you play into: drive, boost, scream (after the Bastl Dark Matter) |
| **prism** | Csound | Six resonant filters on a scale, rotating (after the 4ms Spectral Multiband Resonator) |
| **tangle** | Csound | Two oscillators tangled through a shift register: chaos, patterns, a gate out (after the Benjolin) |
| **expanse** | Csound | A reverb from a coffin to the heavens: decay past infinity, chorus to shimmer, reverse, clock sync (after the Make Noise Erbe-Verb) |
| **drip** | Csound | An organic percussive ecosystem: rain, taps, bounces, cascades, frog choruses and weather on water, wood, stone, glass and metal; Order draws it into rhythm (after BioMimicry) |
| **contour** | Csound | Melodic contours from correlation and deviation, captured, steered, varied and re-harmonised; three tracks, six voices, a waveform at the top (after the Stochastic Instruments Strange-R) |
| **flutter** | Csound | Two resonant filters that ping each other: rhythm, melody and timbre from the same coupled resonators (after Meng Qi's Wing Pinger) |
| **mimic** | Csound | Records a phrase from Pitch, loops or retriggers it, and reshapes it with contour's tools (after the Stochastic Instruments Strange-R, through contour) |
| **tabla** | Csound | A tabla that keeps taal: six taals, fills and tihais, tuned to your Sa |
| **mutual** | Csound | Two delay lines that feed, colour and bend each other at audio rate: tape echoes, unstable chorus, plucks, metallic rings, drones that sustain and go wild; strike it, breathe into it or play through it (after the SOMA Lyra-8 FX) |
| **observatory** | Csound | Two no-input-mixer feedback loops that ring, sing, chase each other and pump; your input excites, ducks, recolours and jolts them; strike it, breathe into it, or put another module in its loop (after the Bastl Dark Matter and no-input mixing) |
| **tetrad** | Csound | Four oscillators tuned as ratios of one fundamental and linked by eleven algorithms (free, FM pairs, cascade, mutual and circular FM, ring, sync, a phase-locking swarm, predator-prey, logic, birdlike chirps); from slow related rhythms to complex pitched tones |
| **granular_plus** | Csound | Qu-Bit's granular looper with a fixed loop time (Start scans the file, the EOL pulse never moves), files chosen with the Window knob or CV, and a clock on Reset that locks the loop to beats and, with File lit, the grains too; works on stock firmware, Pi 3 and Pi 4 |
| **granular_alpha_plus** | Csound | Granular Looper Plus with Size as a share of the file (full = all of it, noon = half): Start scans a piece of fixed length through the file, Speed plays it faster or slower at the same pitch, a clock stretches it to whole beats; works on stock firmware, Pi 3 and Pi 4 |
| **ricochet** | Csound | Four bounds/bounce oscillators whose bounds are their neighbours: collisions, beating, grains, paradox waves, a Pulse out from the network (after Peter Blasser's Fourses) |
| **murmur** | Csound | A voice that speaks a word per gate, each linked to the last, sweet to dark; its vowels on your beat, sung onto your note (after daylight noise's sweet nothings; needs firmware uf2_10 and the words folder) |
| **Pearls** | Csound | Mutable Instruments Beads, ported |
| **bt_storyteller** | Csound | The granular looper, narrating to your PC over Bluetooth (parked in `parked/` to make room for tangle) |
| **AVALON** | Csound | Ian Hoogeboom's wavetable morph oscillator (after the Synthesis Technology E350 / E352) |
| **Bowed Drone** | Csound | Collin Russell's bowed-string drone |
| **Mars Affects** | Csound | Ian Hoogeboom's filter, VCA, delay and shimmer reverb |
| **Realms** | Csound | Robert Pabst and Ian Hoogeboom's ambient rooms |
| **sc_drift** | SuperCollider | A drone / pad |
| **sc_strike** | SuperCollider | A plucked string |
| **sc_cloud** | SuperCollider | Granular clouds from the input |
| **sc_pattern** | SuperCollider | A generative sequencer |
| **sc_follow** | SuperCollider | Listens and plays a harmony along |
| **sc_mosaic** | SuperCollider | Rebuilds the input from pieces of a stick file |
| **sc_space** | SuperCollider | Diffuse delays into a long reverb |
| **sc_swarm** | SuperCollider | A drone of drifting oscillators |
| **sc_snap** | SuperCollider | Pulls any sound onto a scale or chord (needs the new `sc_runtime.tgz`) |
| **sc_radio** | SuperCollider | A radio whose stations are your files (a `radio` folder on the stick; firmware uf2_4) |
| **sc_series** | SuperCollider | The infinity series: a canon that never ends |
| **sc_west** | SuperCollider | A west-coast voice: folds, FM and a low-pass gate |
| **sc_acid** | SuperCollider | A generative acid bassline: you play the squelch |
| **sc_turntable** | SuperCollider | A deck to scratch: your records (a `records` folder on the stick; firmware uf2_12) |
| **sc_tapedeck** | SuperCollider | A tape machine for your input, with a loop that wears away |
| **sc_cmdloop** | SuperCollider | A looper played by a sequence of commands |
| **sc_multisample** | SuperCollider | Your sample sets played on V/oct: velocity layers, round robins (a `samples` folder on the stick; firmware uf2_15) |
| **sc_spectral** | SuperCollider | Spectral Clouds+ (the Pd spectral) rebuilt without the clicks (needs the new `sc_runtime.tgz`) |
| **sc_mainspring** | SuperCollider | A clockwork music box for your MIDI files: wind it, crank it, rake it, wear it out (a `midi` folder on the stick; firmware uf2_17) |
| **sc_clockwork** | SuperCollider | Two clockwork mechanisms you wind by hand, coupled or apart, that run down on their own (firmware uf2_18) |
| **sc_hindsight** | SuperCollider | The last 30 minutes of your input, always recorded: travel back, play over your past, loop it, save it (firmware uf2_18 and the runtime with Hindsight) |
| **sc_steamworks** | SuperCollider | A steampunk clockwork machine: clunks, scrapes, ticks and cranks, metal but nothing tuned |
| **sc_harmonium** | SuperCollider | A reed organ: drones on the buttons, a solo melody on Pitch, bellows that breathe on Speed or a gate (the drone jacks: firmware uf2_18) |
| **sc_interferometer** | SuperCollider | A spectral interferometer: stereo ring modulation, frequency shifting, a lock-in that finds a tone in noise, pings, and a loop that grows them into swirling drones |
| **sc_friction** | SuperCollider | Two bodies played with the encoders: clockwise bows, anticlockwise chokes, still lets them ring; strings, bowls, glass, plate, wood, coupled or apart; the Speed jack bows and chokes both (firmware uf2_20; uf2_18 without the jack) |
| **sc_vessel** | SuperCollider | Pressure Vessel: two air chambers you pump and vent with the encoders, feeding a reed, a flue, a free reed, a whistle and a squealer on valves that steal air from each other; the Speed jack pumps and vents both (Vessel runtime, firmware uf2_20; uf2_18 without the jack) |
| **sc_billow** | SuperCollider | A reverb whose space swells with what you play: an envelope from your dynamics grows the room, darkens or tightens the tail, throws the mix wet; six spaces, freeze, reverse pre-delay, bursts of noise (Billow runtime) |
| **sc_helix** | SuperCollider | Endless pitch on two wheels: a chord that glides up or down for ever on Speed and walks the circle of fifths on Pitch (firmware uf2_18) |
| **sc_weather** | SuperCollider | Weather from noise: wind, rain, sea and thunder in four scenes on File, intensity on Speed, near / far, the space, the surface the rain falls on, a howl in tune, your sound out in it, indoors on Source (firmware uf2_17; uf2_20 for the Speed jack) |
| **999_fw_backup** | Csound | Utility: firmware backup and inventory (parked in `parked/`, see Utilities) |

## Also on the stick
These are files the firmware or the instruments need:
- `sc_runtime.tgz` (SuperCollider);
- `csound_plugins/` (Pearls);
- `bt_keyboard/` (the storyteller);
- `radio/` (sc_radio's stations: any WAV, AIFF or FLAC files);
- `records/` (sc_turntable's records and sc_cmdloop's files: any WAV, AIFF or FLAC files; firmware uf2_12);
- `samples/` (sc_multisample's instruments, one folder each, files named by note; firmware uf2_15);
- `midi/` (sc_mainspring's MIDI files, `.mid` / `.midi`, subfolders too; firmware uf2_17);
- `neb_fwbackup/` (the firmware backup: **keep it**, the revert to stock uses it);
- the `.wav` and `.flac` sounds (the loopers, Realms and ReconetC play them);
- the community instruments' own manuals (`avalon.pdf`, `mars_affects.pdf`, `realms.pdf` and others).
