# Nebulae Unbound

**More instruments, custom firmware and a companion screen for the Qu-Bit Nebulae V2.**
(This repository used to be called NebulaePD.)

The Nebulae V2 is a Eurorack module built around a Raspberry Pi that runs instruments written in Csound or Pure
Data. This project began as a few Pure Data patches. It now includes:
- over 45 new instruments in Pure Data, Csound and **SuperCollider**;
- custom firmware with a paged instrument selector, SuperCollider support and knob pickup;
- an **HDMI companion display**, which shows what every knob and button does as you play;
- an illustrated manual covering all of it.

**On stock firmware?** [Why switch](docs/WHY_SWITCH.md) shows, with pictures, what changes: faster V/oct, page-by-page
instrument choice, knobs that pick up after the ALT layer, and the optional screen.

![The Nebulae in a rack, with a small HDMI screen above it showing the companion display for tangle](docs/img/nebulae_display.jpg)

*The companion display on a small HDMI screen above the rack, playing tangle. The title, [BENJOLIN], is what tangle
is modelled on. Every knob shows its function on this instrument, its value, any CV, and its alt function underneath.*

| Holding Source: the alt layer | The same page as a screenshot |
|---|---|
| ![A hand holding Source on the Nebulae while the screen shows tangle's alt functions](docs/img/nebulae_display_alt.jpg) | ![The companion display showing tangle: each knob's name, value, CV and alt function, and the five buttons](docs/img/display_tangle.png) |
| **The knob page while playing gloop** | **The quick-reference card (hold Source for 2 s)** |
| ![Companion display: gloop's knob page](docs/img/display_gloop.png) | ![Companion display: tangle's quick-reference card](docs/img/display_quickref_tangle.png) |

## Instruments
Every instrument has a guide with a panel map, the controls, the buttons, the alt layer (hold Source) and a quick
start. "After …" means the instrument was inspired by that module or instrument. It is not a copy.

### Pure Data
| Instrument | What it is |
|---|---|
| drone | A demo drone that uses every main control |
| echo | A stereo tape echo with freeze |
| [gloop](patches/03_gloop_README.md) | A 4-head looper (after the Cutlasses Gloop) |
| [glitch](patches/04_glitch_README.md) | A clocked beat-repeater and breakbeat slicer (after the author's Workshop Computer Glitch) |
| [spectral](patches/05_spectral_README.md) | Spectral Clouds+: a frozen, gathered, playable spectrum (after Spectral Clouds / WorkshopSpectral). Retired: it clicks on the module; use sc_spectral |
| [topo](patches/06_topo_README.md) | A drum-pattern map and drum synth (after Mutable Instruments Grids) |
| [topo kits](patches/11_topokits_README.md) | Topo playing your own sample kits |
| [shimmer](patches/07_shimmer_README.md) | A shimmer reverb |
| [resonator](patches/08_resonator_README.md) | Four voices: exciter → resonator → delay (after the Morphor ECHON) |
| [chop](patches/09_chop_README.md) | A tape chopper: a WAV or a grab chopped in time with your clock, 1 to 32 slices a bar |
| [vocoder](patches/10_vocoder_README.md) | A 20-band vocoder with its own chord carrier |
| [shift](patches/12_shift_README.md) | A frequency shifter in a feedback delay |
| [partials](patches/13_partials_README.md) | An additive drone organ |
| [bounce](patches/14_bounce_README.md) | Bouncing-ball echoes of the input |

### Csound
| Instrument | What it is |
|---|---|
| [stretch](docs/manual/15_stretch.md) | Extreme time-stretch and freeze |
| [morph](docs/manual/16_morph.md) | Spectral morphing and cross-synthesis |
| [scan](docs/manual/17_scan.md) | Scanned synthesis |
| [pulsar](docs/manual/17b_pulsar.md) | Pulsar synthesis |
| [tanpura](docs/manual/17c_tanpura.md) | A self-playing tanpura drone |
| [chorale](docs/manual/17d_chorale.md) | A choir drone |
| [radiate](docs/manual/17e_radiate.md) | A stereo filter of four resonant peaks (after the Make Noise QPAS) |
| [gurdy](docs/manual/17f_gurdy.md) | A hurdy-gurdy |
| [plates](docs/manual/17g_plates.md) | An eight-voice drone you touch into life (after the SOMA Lyra-8) |
| [veil](docs/manual/17h_veil.md) | A drone voice with 14 algorithms in two banks (after the Forge TME Vhikk X) |
| [register](docs/manual/17i_register.md) | Shift-register noise (after the Hikari Monos) |
| [hex](docs/manual/17ia_hex.md) | A tonic spilled into a time/filter experiment (after the Make Noise Strega) |
| [cauldron](docs/manual/17ib_cauldron.md) | Your sound poured into a time/filter experiment (after the Make Noise Bruxa) |
| [quartet](docs/manual/17ic_quartet.md) | Four wavetable voices, eleven programs, a runaway delay (after the Neutral Labs Elmyra 2) |
| [somnus](docs/manual/17id_somnus.md) | Oscillators and a looper through filter, resonator, echo and ambience (after the Befaco Oneiroi) |
| [avalanche](docs/manual/17ie_avalanche.md) | Four oscillators that charge, fire and kick each other into rhythms (after the Jolin Lab Tabor) |
| [lattice](docs/manual/17if_lattice.md) | A network of delays, from reverb to multi-tap echo (after the Make Noise Soundhack Plexiphon) |
| [horizon](docs/manual/17ig_horizon.md) | A feedback loop you play into: drive, boost, scream (after the Bastl Dark Matter) |
| [prism](docs/manual/17ih_prism.md) | Six resonant filters on a scale, rotating (after the 4ms Spectral Multiband Resonator) |
| [tangle](docs/manual/17ii_tangle.md) | Two oscillators tangled through a shift register, with chaos, patterns and a gate out (after the Benjolin) |
| [expanse](docs/manual/17ij_expanse.md) | A reverb from a coffin to the heavens (after the Make Noise Erbe-Verb) |
| [drip](docs/manual/17ik_drip.md) | An organic percussive ecosystem |
| [contour](docs/manual/17il_contour.md) | A melodic contour engine |
| [flutter](docs/manual/17im_flutter.md) | Two filters that ping each other (after Meng Qi's Wing Pinger) |
| [ricochet](docs/manual/17in_ricochet.md) | Four horses that bound each other (after Peter Blasser's Fourses) |
| [murmur](docs/manual/17io_murmur.md) | A voice that speaks a word per gate (after daylight noise's sweet nothings) |
| [mimic](docs/manual/17ip_mimic.md) | Record a phrase, then reshape it |
| [tabla](docs/manual/17iq_tabla.md) | A tabla that keeps taal |
| [mutual](docs/manual/17ir_mutual.md) | Two delay lines that resonate with each other |
| [observatory](docs/manual/17is_observatory.md) | Two feedback loops you can watch, disturb and steer |
| [tetrad](docs/manual/17it_tetrad.md) | Four linked oscillators |
| [granular_plus](docs/manual/17iu_granular_plus.md) | Qu-Bit's granular looper with a steady loop and EOL pulse, files on the Window knob, clock sync on Reset (works on a Pi 3) |
| [granular_alpha_plus](docs/manual/17iv_granular_alpha_plus.md) | Granular Looper Plus with Size as a share of the file: Start scans the piece through it |
| [Pearls](docs/manual/17j_pearls.md) | Mutable Instruments Beads, in XponentOneAudio's port (needs the custom firmware) |

### SuperCollider (needs the custom firmware)
| Instrument | What it is |
|---|---|
| [sc_drift](docs/manual/18a_sc_drift.md) | A drone / pad |
| [sc_strike](docs/manual/18b_sc_strike.md) | A plucked string |
| [sc_cloud](docs/manual/18c_sc_cloud.md) | Granular clouds from the input |
| [sc_pattern](docs/manual/18d_sc_pattern.md) | A generative sequencer on Euclidean patterns |
| [sc_follow](docs/manual/19_sc_follow.md) | Listens to a melody and plays a harmony along |
| [sc_mosaic](docs/manual/19_sc_mosaic.md) | Rebuilds the input from pieces of a stick file |
| [sc_space](docs/manual/19_sc_space.md) | Diffuse delays into a long reverb |
| [sc_swarm](docs/manual/19_sc_swarm.md) | A drone of 32 drifting oscillators |
| [sc_snap](docs/manual/19b_sc_snap.md) | Pulls any sound onto a scale or chord (our own SpecSnap UGen) |
| [sc_radio](docs/manual/19c_sc_radio.md) | A radio whose stations are your own recordings |
| [sc_series](docs/manual/19d_sc_series.md) | The infinity series: a canon that never ends |
| [sc_west](docs/manual/19e_sc_west.md) | A west-coast voice: folds, FM and a low-pass gate |
| [sc_acid](docs/manual/19f_sc_acid.md) | A generative acid bassline |
| [sc_turntable](docs/manual/19g_sc_turntable.md) | A deck to scratch |
| [sc_tapedeck](docs/manual/19h_sc_tapedeck.md) | A tape machine with a wearing loop |
| [sc_cmdloop](docs/manual/19i_sc_cmdloop.md) | A looper played by commands |
| [sc_multisample](docs/manual/19j_sc_multisample.md) | Your sample sets, played |
| [sc_spectral](docs/manual/19k_sc_spectral.md) | Spectral Clouds+, without the clicks |
| [sc_mainspring](docs/manual/19l_sc_mainspring.md) | A clockwork music box for your MIDI files |
| [sc_clockwork](docs/manual/19m_sc_clockwork.md) | Two clockwork mechanisms you wind by hand |
| [sc_hindsight](docs/manual/19n_sc_hindsight.md) | The last 30 minutes of your input, always recorded: travel back, loop it, save it |
| [sc_steamworks](docs/manual/19o_sc_steamworks.md) | A steampunk clockwork machine: clunks, scrapes, ticks and cranks, metal but nothing tuned |
| [sc_harmonium](docs/manual/19p_sc_harmonium.md) | A reed organ: drones on the buttons, a solo melody, bellows that breathe |
| [sc_interferometer](docs/manual/19q_sc_interferometer.md) | A spectral interferometer: quadrature ring modulation, true frequency shifting, a lock-in, a pingable resonator and a loop that shifts and filters on every pass |
| [sc_friction](docs/manual/19r_sc_friction.md) | Two bodies you bow and choke with the encoders: clockwise bows, anticlockwise chokes |
| [sc_vessel](docs/manual/19s_sc_vessel.md) | Two air chambers you pump with the encoders, feeding reeds, pipes and whistles |
| [sc_billow](docs/manual/19t_sc_billow.md) | A reverb whose space swells with what you play |
| [sc_helix](docs/manual/19u_sc_helix.md) | Endless pitch on two wheels: Shepard tones that glide up or down for ever on Speed, a chord that walks the circle of fifths on Pitch |
| [sc_weather](docs/manual/19v_sc_weather.md) | Weather from noise: wind, rain, sea and thunder, near or far, outside or in |

The manual also has guides for Qu-Bit's five factory instruments and for community instruments that aren't in this
repository: Durm, Plasma Membrane, ReconetC!, Rhythmic Chords, Avalon, Bowed Drone, Mars Affects and Realms. Get
those from their authors.

## Getting started
**Download:** the [Releases](https://github.com/uglifruit/nebulae-unbound/releases) page has everything in one zip:
- the firmware (**Raspberry Pi 4 units only**);
- the SuperCollider runtime, the instruments and the display;
- the manual, a backup instrument and Qu-Bit's stock firmware to go back.

Read its `READ_ME_FIRST.txt` before installing.

Copy instrument files to the root of the Nebulae's USB stick, then choose them in the instrument selector.
[`docs/DEPLOY.md`](docs/DEPLOY.md) has the steps for stock and custom firmware.
- **Pure Data and Csound** instruments run on Qu-Bit's stock firmware v2.1.2.
- **SuperCollider, Pearls** and the display's live values need the custom firmware.

## Custom firmware
An unofficial update to the Nebulae's firmware. The current release is **uf2_20**. It builds on uf2_16, which has
been working on the author's module since 19 December 2026. It adds:
- **A paged instrument selector.** Speed picks one of four banks (Csound user, factory, Pure Data, SuperCollider),
  Pitch picks a page of five, and a lit button loads straight away. There is no limit on the number of instruments
  in a bank.
- **SuperCollider** as a third engine, installed once from the stick (SC 3.10.4 + sc3-plugins).
- **Knob pickup.** After you use the alt layer, a knob keeps its value until you turn it back to that value, so
  nothing jumps. The button LEDs show which way to turn.
- **Faster Pitch CV** (less glide on big V/oct jumps).
- **Safer loading.** An instrument that fails to load falls back to the granular looper, and a boot guard stops boot
  loops. A crash or freeze is written to `neb_crash.txt` on the stick, and a frozen module restarts by itself.
- **Stick folders** for audio that only some instruments use (`radio/`, `words/`, `records/`, `samples/`), and
  `midi/` for sc_mainspring's tunes, copied to the module so the Csound instruments don't load them all.
- **Encoders as wheels** for SuperCollider instruments: the Speed and Pitch encoders' raw steps, the jacks' gate
  levels and the Speed jack as a push either way (the wound, bowed and pumped instruments use them).
- **A private Csound plugin folder**, which Pearls uses.
- **A stick `radio/` folder** for sc_radio's stations.
- **Live values for the companion display.**

[Why switch from stock](docs/WHY_SWITCH.md) explains each of these with diagrams and the measured numbers.

**Read before installing:**
- The firmware is built from the module's own Pi 4 firmware tree (`firmware/base`), not from GitHub's v2.1.2.
  Qu-Bit's Pi 4 units carry changes that GitHub's tree lacks.
- It has been run on one unit only: a Pi 4 Nebulae V2.
- **Pi 4 units only.** Look at the Pi on the back of the module: a Pi 4 has a USB-C power socket and two micro-HDMI
  sockets. A Pi 3 has micro-USB power and one full-size HDMI socket, and must not install it.
- Download it from [Releases](https://github.com/uglifruit/nebulae-unbound/releases), or build it with
  `tools/fwbuild.py` (`tools/release.py` assembles a release).
- Stock firmware is always one update away.

[`docs/FIRMWARE.md`](docs/FIRMWARE.md) covers the backup, the install, the revert and the full history.

## Companion display
An HDMI screen (a TV works) beside the case shows what the panel is doing on whatever instrument is loaded. It never
changes an instrument, and the module works exactly as before without it.
- What each knob and button does on this instrument: a short name, and the alt function underneath.
- Live knob positions, with each CV shown as an arc on the knob.
- The pickup ball, when a knob is waiting to pick up its held value.
- The alt layer while Source is held, and the button lights.
- The whole bank, with one-line descriptions, while you choose an instrument.
- A quick-reference card: hold Source still for 2 s.
- Titles that say what each instrument is modelled on (you can edit them in `display/nicknames.txt`).

It needs firmware uf2_8 for live values. With older firmware it shows the labels and the help only.

Guides:
- the owner's guide: [`docs/manual/00_u_display.md`](docs/manual/00_u_display.md);
- the program: [`display/README.md`](display/README.md);
- the design: [`docs/DISPLAY.md`](docs/DISPLAY.md).

### Every instrument on the display
For each instrument: what its display files say, and the knob page and quick-reference card they make. Click a
name to open it.

<!-- display-gallery:start (generated by tools/display_gallery.py: edit that, not this) -->

**You can change what the screen says.** It reads two plain-text files per instrument, in the `display/info/`
folder (on the stick and in this repository):
- `<name>.map.txt`: the title, each knob's and button's name and description, the alt layer, and the modes listed
  on the quick-reference card. One `control = NAME | description` line each; extras such as `file.values` (the
  modes, in order) and `start.default` go on their own lines. Format: [`display/README.md`](display/README.md);
- `<name>.help.txt`: the guide as plain text.

Edit them on the stick (in `display/info/`) and the module picks them up at the next power-on (it copies the
folder at the first instrument load). Keep a copy: copying a newer `display/` folder from this repository over the
stick replaces them. In this repository they're made from the guides by `tools/nebinfo.py`, together with
[`display/nicknames.txt`](display/nicknames.txt) (the titles) and [`display/modelists.txt`](display/modelists.txt)
(mode lists the guides don't give in a form it finds): edit those and run it again, so your change survives. An
instrument without a map file still works: the screen shows the panel's own names.

The pictures show every knob at a fixed place (the screen follows your knobs live).

#### The factory instruments (Csound)

<details>
<summary><b>a_granularlooper</b> · GRANULAR LOOPER — Qu-Bit's granular looper</summary>

Guide: [`00_t1_granularlooper.md`](docs/manual/00_t1_granularlooper.md) · display files: [`a_granularlooper.map.txt`](display/info/a_granularlooper.map.txt), [`a_granularlooper.help.txt`](display/info/a_granularlooper.help.txt)

**about** (top of the card): Qu-Bit's own instrument, built into the firmware. It plays audio files from the stick, or loops what you record from the inputs, either cleanly or cut into grains (short overlapping fragments) that you can scatter, stretch, pitch and freeze.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **PITCH, 1V/oct** | Pitch of the playback and grains: the click = the original pitch, ±2 octaves and more |  |
| main | Speed | **PLAYBACK SPEED** | Playback speed and direction. Noon = stopped; the right click = normal speed forwards, the left click = backwards; up to 4× at the ends |  |
| main | Start | **LOOP START** | Where the loop starts in the file or recording |  |
| main | Size | **LOOP SIZE** | How long the loop is (fully clockwise = to the end) |  |
| main | Density | **GRAIN RATE** | Grain rate: from a grain every few seconds to thousands a second |  |
| main | Overlap | **GRAIN SIZE** | Grain size: short clicks → long, overlapping grains |  |
| main | Window | **GRAIN SHAPE** | Grain shape: soft (Gaussian) → … → square-edged, morphing through seven shapes |  |
| main | Blend | **CLEAN &lt;-&gt; GRAINS** | Files: clean playback ↔ grains. Live input (Source on): clean loop → dry input (noon) → grains |  |
| main | Record | **RECORD** | Live: record the input into the loop. Record again to overdub | LED: on = recording |
| main | File | **NEXT FILE** | Next file on the stick (files mode). On live input it's ignored | LED: flashes |
| main | Source | **LIVE IN** | Live input instead of the stick files / File +: Reload the instrument (rescans the stick's files) | LED: on = live |
| main | Reset | **RESTART** | Restart the loop from Start. The light flashes at the end of every loop (with the EOL gate) / File +: Clear the recorded loop | LED: end of loop |
| main | Freeze | **FREEZE** | Freeze: playback stops where it is and the grains keep playing that moment / File +: Save the loop to the stick as neb_buffer_N.wav (the Freeze and Record lights blink while it writes) | LED: on = frozen |
| alt | Pitch | **Random grain pitch** | Random grain pitch |  |
| alt | Speed | **Input gain** | The Nebulae's input gain |  |
| alt | Start | **Random grain position** | Random grain position (scatter) |  |
| alt | Size | **Stereo spread of the grains** | Stereo spread of the grains |  |
| alt | Density | **Grain timing** | Grain timing: regular → random |  |
| alt | Overlap | **Random grain size** | Random grain size |  |
| alt | Window | **Random grain drop-outs** | Random grain drop-outs |  |
| alt | Blend | **The input...** | The input frequency-modulates the grains |  |
| alt | Record | **Overdub keeps the loop's...** | Overdub keeps the loop's length (layers into it rather than extending it) |  |
| alt | File | **File order** | File order: forwards → backwards → random (the File light fades up, down, or flickers) | **modes:** forwards · backwards · random |
| alt | Freeze | **Grain sync** | Grain sync: with Density fully anticlockwise, every gate into the Source jack fires a grain |  |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![a_granularlooper: the knob page](docs/img/display/a_granularlooper_knobs.png) | ![a_granularlooper: the quick-reference card](docs/img/display/a_granularlooper_card.png) |

</details>

<details>
<summary><b>b_oneshot</b> · SAMPLE PLAYER — Qu-Bit's four-voice sample player</summary>

Guide: [`00_t2_oneshot.md`](docs/manual/00_t2_oneshot.md) · display files: [`b_oneshot.map.txt`](display/info/b_oneshot.map.txt), [`b_oneshot.help.txt`](display/info/b_oneshot.help.txt)

**about** (top of the card): Qu-Bit's built-in one-shot player. Four buttons (or gates) each fire a file from the stick, once, at its own pitch. Good for drums and hits from a sequencer.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **PITCH OF ALL, 1V/oct** | Pitch of every voice: the click = the files' own pitch |  |
| main | Speed | **not used** |  |  |
| main | Start | **TUNE VOICE 1** | Each voice's own tuning (voices 1 / 2 / 3 / 4): noon = no change, ±3 octaves |  |
| main | Size | **TUNE VOICE 3** |  |  |
| main | Density | **TUNE VOICE 2** |  |  |
| main | Overlap | **TUNE VOICE 4** |  |  |
| main | Window | **not used** |  |  |
| main | Blend | **WHICH FOUR FILES** | Which four files: the voices play four files in a row, and Blend slides that window along the stick's files |  |
| main | Record | **VOICE 1** | Fire voice 1 (the first of the four files) | LED: flash |
| main | File | **VOICE 2** | Fire voice 2 | LED: flash |
| main | Source | **STOP ALL** | Stop every voice | LED: flash |
| main | Reset | **VOICE 3** | Fire voice 3 | LED: flash |
| main | Freeze | **VOICE 4** | Fire voice 4 | LED: flash |
| alt | Speed | **Input gain** | The Nebulae's input gain |  |
| alt | Start | **How much of each file plays** | How much of each file plays (voices 1–4): fully clockwise = all of it | default: all |
| alt | Window | **Sample-rate reduction** | Sample-rate reduction (lo-fi) | default: off |
| alt | Record | **Stop that voice** | Stop that voice |  |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![b_oneshot: the knob page](docs/img/display/b_oneshot_knobs.png) | ![b_oneshot: the quick-reference card](docs/img/display/b_oneshot_card.png) |

</details>

<details>
<summary><b>c_synth</b> · SYNTH VOICE — Qu-Bit's simple synth voice</summary>

Guide: [`00_t3_synth.md`](docs/manual/00_t3_synth.md) · display files: [`c_synth.map.txt`](display/info/c_synth.map.txt), [`c_synth.help.txt`](display/info/c_synth.help.txt)

**about** (top of the card): Qu-Bit's built-in synth: a saw-like and a square oscillator, a sine sub an octave down, and a Moog-style ladder filter. Qu-Bit marks it as a work in progress, so several controls do nothing.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **PITCH, 1V/oct** | The note: 80 Hz fully anticlockwise to 2.5 kHz, 1 V/oct (the click is about 640 Hz) |  |
| main | Speed | **not used** |  |  |
| main | Start | **not used** |  |  |
| main | Size | **not used** |  |  |
| main | Density | **FILTER CUTOFF** | Filter cutoff (0 – 6 kHz) |  |
| main | Overlap | **RESONANCE** | Filter resonance |  |
| main | Window | **SUB LEVEL** | Sub oscillator (a sine an octave down) level |  |
| main | Blend | **WAVE** | Waveform: square ↔ saw |  |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![c_synth: the knob page](docs/img/display/c_synth_knobs.png) | ![c_synth: the quick-reference card](docs/img/display/c_synth_card.png) |

</details>

<details>
<summary><b>d_effects</b> · DELAY + REVERB — Qu-Bit's delay into reverb</summary>

Guide: [`00_t4_effects.md`](docs/manual/00_t4_effects.md) · display files: [`d_effects.map.txt`](display/info/d_effects.map.txt), [`d_effects.help.txt`](display/info/d_effects.help.txt)

**about** (top of the card): Qu-Bit's built-in effect: a stereo delay into a reverb. Qu-Bit marks it as a work in progress, so some controls do nothing (and its own comments name a few controls wrongly; this page follows the code).

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **not used** |  |  |
| main | Speed | **not used** |  |  |
| main | Start | **DELAY TIME** | Delay time: 10 ms – 2 s (it glides when you turn it) |  |
| main | Size | **DELAY FEEDBACK** | Delay feedback |  |
| main | Density | **REVERB TIME** | Reverb time |  |
| main | Overlap | **REVERB BRIGHTNESS** | Reverb brightness (damping 800 Hz – 15 kHz) |  |
| main | Window | **REVERB SEND** | How much goes into the reverb |  |
| main | Blend | **DRY &lt;-&gt; DELAY** | Dry ↔ delay |  |
| main | Source | **MUTE IN** | Mute the input (the delay and reverb ring out) | LED: on = muted |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![d_effects: the knob page](docs/img/display/d_effects_knobs.png) | ![d_effects: the quick-reference card](docs/img/display/d_effects_card.png) |

</details>

<details>
<summary><b>e_testio</b> · TEST I/O — Qu-Bit's input-to-output test</summary>

Guide: [`00_t5_testio.md`](docs/manual/00_t5_testio.md) · display files: [`e_testio.map.txt`](display/info/e_testio.map.txt), [`e_testio.help.txt`](display/info/e_testio.help.txt)

**about** (top of the card): Qu-Bit's built-in test: the inputs go straight to the outputs, unchanged. Use it to check cables, levels and the input gain.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Source | **Mute the inputs** | Mute the inputs |  |
| alt | Speed | **Input gain** | The Nebulae's input gain |  |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![e_testio: the knob page](docs/img/display/e_testio_knobs.png) | ![e_testio: the quick-reference card](docs/img/display/e_testio_card.png) |

</details>

#### Pure Data

<details>
<summary><b>gloop</b> · GLOOP — A 4-head looper</summary>

Guide: [`03_gloop_README.md`](patches/03_gloop_README.md) · display files: [`gloop.map.txt`](display/info/gloop.map.txt), [`gloop.help.txt`](display/info/gloop.help.txt)

**about** (top of the card): A Pure Data take on the Cutlasses Gloop looper. Record a loop (up to 2 minutes, stereo), then play it back with four play heads at once. Each head can play a different part of the loop, at its own speed, direction, pitch, volume and pan. That makes it good for layered loops, phasing, canons and granular-style textures.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **TRANSPOSE ALL heads, 1V/oct** | transpose all heads together, in semitones; Notes: click = original pitch. Heads keep their intervals, so a V/oct sequence plays the whole chord of heads in tune |  |
| main | Speed | **RATE of selected head** | playback rate and direction; Notes: centre = stopped. Click = 1× forward, click again = 1× reverse. Turn out to 4× either way |  |
| main | Start | **POSITION of selected head** | where the head's sub-loop sits in the main loop |  |
| main | Size | **SIZE of selected head** | length of the head's sub-loop; Notes: from the whole loop down to tiny grain-sized slices |  |
| main | Density | **JITTER of selected head** | jitter: how far the sub-loop jumps randomly on each repeat; Notes: 0 = steady |  |
| main | Overlap | **PAN of selected head** | pan; Notes: CCW = left, centre = both, CW = right |  |
| main | Window | **CROSSFADE at loop edges** | crossfade at the sub-loop edges (all heads); Notes: CCW = 5 ms (tight) … CW = 1 s (soft, swelling) |  |
| main | Blend | **input &lt;-&gt; loop mix** | dry input ↔ loop playback; Notes: CW = loops only |  |
| main | Record | **REC/OVD** | 1st press: start recording. 2nd press: close the loop and start playing. Later presses: overdub on/off |  |
| main | File | **PAUSE** | pause the selected head (it fades and winds down like tape). Press again: it restarts from the top |  |
| main | Source | **HEAD bit1** | select the head | **modes:** head 1: both lights off · 2: Source lit · 3: Freeze lit · 4: both lit |
| main | Reset | **RESTART** | restart all heads from the start of their sub-loops |  |
| main | Freeze | **HEAD bit2** |  |  |
| alt | Pitch | **INTERVAL of selected head** | interval of the selected head: semitones above/below the global pitch, ±2 octaves. The Pitch LEDs show the amount. Set it per head (select the head, hold Source, turn) |  |
| alt | Start | **VOLUME head 1** | volume of heads 1 / 2 / 3 / 4 (Gloop's four volume pots) |  |
| alt | Size | **VOLUME head 2** |  |  |
| alt | Density | **VOLUME head 3** |  |  |
| alt | Overlap | **VOLUME head 4** |  |  |
| alt | Window | **TAPE WOBBLE** | tape wobble (wow and flutter) on all heads |  |
| alt | Blend | **DEGRADE** | degrade: each pass gets quieter and duller (sound-on-sound fade) |  |
| alt | Record | **CLEAR** | clear the loop |  |
| alt | File | **GRID** | grid: off → 4 → 8 → 16 → off. Positions and sizes snap to 1/4, 1/8 or 1/16 of the loop | **modes:** off · 4 · 8 · 16 |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![gloop: the knob page](docs/img/display/gloop_knobs.png) | ![gloop: the quick-reference card](docs/img/display/gloop_card.png) |

</details>

<details>
<summary><b>glitch</b> · WORKSHOP GLITCH — A clocked beat-repeater and breakbeat slicer</summary>

Guide: [`04_glitch_README.md`](patches/04_glitch_README.md) · display files: [`glitch.map.txt`](display/info/glitch.map.txt), [`glitch.help.txt`](display/info/glitch.help.txt)

**about** (top of the card): A Pure Data port of Glitch (Music Thing Workshop Computer program 57). The Nebulae is always recording into a 43-second circular buffer. Each clock pulse marks one beat, and the patch plays that beat back in one of two modes: Glitch — ratchets the start of the last beat (÷1 to ÷6). Each repeat may be reversed, and may be degraded with sample-rate reduction and bitcrushing; Stutter — a live breakbeat slicer. It cuts the beat into 1–8 slices and plays them in a shuffled order. Slices may repeat, and they may come from earlier beats.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **TRANSPOSE the glitches...** | Transpose in semitones. Click = original pitch; the range is −3 to +2 octaves. Live, so a sequencer into the 1V/oct jack plays the repeats as a melody. Glitched slices go up or down. Pass-through goes down only |  |
| main | Speed | **RAMP** | Ramp across the repeats of each beat: every slice after the first steps by N semitones. Left of centre = falling (a tape-slowing feel): left click = −3 semitones per repeat, left end = −12. Centre to the right click = flat. Past the right click = rising, up to +12 at the right end |  |
| main | Start | **GATE** |  |  |
| main | Size | **DIVISION** | ratchet division: ÷1 (repeat the whole beat), ÷2, ÷3, ÷4, ÷6 — five equal zones / slices per beat: 1, 2, 3, 4, 8 | **modes:** ÷1 · ÷2 · ÷3 · ÷4 · ÷6 · in Stutter: 1 / 2 / 3 / 4 / 8 slices |
| main | Density | **PROBABILITY** | glitch probability (switch-Up behaviour) and reverse probability, rolled per slice / drift probability: how often the beat is taken from an earlier beat (up to 12 beats back) instead of the last one. The slice grid stays locked to real beats |  |
| main | Overlap | **Y** | degrade probability per slice. CCW = never, CW = always / repeat probability: how often a slice plays again before moving on. CW = one slice stutters for the whole beat |  |
| main | Window | **X** | degrade amount. CCW = clean. First half: sample-rate reduction up to 16×. Second half: 16× plus bitcrush, up to 7 bits removed / shuffle probability per slice (else live pass-through) |  |
| main | Blend | **dry &lt;-&gt; glitched** |  |  |
| main | Record | **FORCE** | Force: glitch / shuffle every slice (the WC switch held Down). A gate into the Record jack toggles it | LED: on = forced |
| main | Source | **MODE** | Mode: off = Glitch, on = Stutter. Takes effect at the next clock | LED: on = Stutter |
| main | Reset | **CLOCK** | Clock in. Each pulse = one beat; the time between pulses sets the beat length (up to 10 s). Tap the button twice to set a tempo by hand | LED: flashes on each pulse |
| main | Freeze | **FREEZE** | Freeze the buffer: recording stops, playback keeps glitching the frozen material. A gate into the Freeze jack toggles it | LED: on = frozen |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![glitch: the knob page](docs/img/display/glitch_knobs.png) | ![glitch: the quick-reference card](docs/img/display/glitch_card.png) |

</details>

<details>
<summary><b>spectral</b> · SPECTRAL CLOUDS — Spectral Clouds+</summary>

Guide: [`05_spectral_README.md`](patches/05_spectral_README.md) · display files: [`spectral.map.txt`](display/info/spectral.map.txt), [`spectral.help.txt`](display/info/spectral.help.txt)

**about** (top of the card): RETIRED (2026-12-26): it clicks on the module. Use sc_spectral (SuperCollider bank, 20_sc_spectral.scd), the same instrument and panel rebuilt without the clicks: on the module this Pd version runs late on CPU once every 10.7 ms.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **SPECTRAL PITCH, 1V/oct** |  |  |
| main | Speed | **DRIFT** |  |  |
| main | Start | **RE-ROLL RATE** |  |  |
| main | Size | **BANDS** | low (4–8 bands): broad, obvious sweeps, close to a random multi-band gate / high (64–128): fine comb-like textures |  |
| main | Density | **PROBABILITY** | low: sparse, isolated resonant bands: pitched, gated, hollow / noon: the source clearly present, with moving holes punched through it / high: nearly the full spectrum, with a subtle shimmer |  |
| main | Overlap | **TEXTURE** | phase scramble: transients smear into a diffuse wash; independent per side, so it also widens the image |  |
| main | Window | **SMOOTHING** | CCW: gains snap: with a fast re-roll rate this is a stuttering spectral gate / CW: bands drift open and shut over seconds |  |
| main | Blend | **dry &lt;-&gt; wet** |  |  |
| main | Record | **GATHER RE-CAPTURE** | Gather: the spectrum keeps the loudest of what it holds and what comes in, decaying slowly. A gate into the Record jack toggles it | LED: on = gathering |
| main | File | **Re-capture** | Re-capture: take the current input as the new held spectrum, without unfreezing |  |
| main | Source | **SEALED** | Sealed: a frozen sound keeps its own phases, so nothing of the live input gets through. (Gathered sound always does this.) Hold Source for the alt layer | LED: on = sealed |
| main | Reset | **RE-ROLL** | Re-roll every band gain now. Clock it for rhythmic spectral patterns (start fully CCW so re-rolls only come from the clock) | LED: flashes |
| main | Freeze | **FREEZE** | Freeze the spectrum: hold the magnitudes. A gate into the Freeze jack toggles it | LED: on = frozen |
| alt | Start | **Stereo spread** | Stereo spread |  |
| alt | Size | **Gather decay** | Gather decay (CCW ≈ 1 s, CW ≈ 60 s to silence) |  |
| alt | Density | **Tape wow** | Tape wow |  |
| alt | Overlap | **Tape feedback** | Tape feedback |  |
| alt | Window | **Tape time** | Tape time (25 ms – 2 s) |  |
| alt | Blend | **Tape mix** | Tape mix (CCW = off) |  |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![spectral: the knob page](docs/img/display/spectral_knobs.png) | ![spectral: the quick-reference card](docs/img/display/spectral_card.png) |

</details>

<details>
<summary><b>topo</b> · GRIDS — A drum-pattern map and drum synth</summary>

Guide: [`06_topo_README.md`](patches/06_topo_README.md) · display files: [`topo.map.txt`](display/info/topo.map.txt), [`topo.help.txt`](display/info/topo.help.txt)

**about** (top of the card): A clocked drum machine that writes its own patterns and plays them on its own analog-style drum synth. Send it a clock and it plays. The patterns come from a map of drum styles that you move through with two knobs (the idea of Mutable Instruments' Grids, with our own map). They can mutate, by hand or on their own, and you can always go back home.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **TUNE** |  |  |
| main | Speed | **DRIFT** |  |  |
| main | Start | **MAP X** |  | **modes:** four-on-floor · electro/funk · hip-hop · breaks · broken |
| main | Size | **MAP Y** |  |  |
| main | Density | **FILL** |  |  |
| main | Overlap | **CHAOS** |  |  |
| main | Window | **MUTATE** |  |  |
| main | Blend | **SOUND** |  | **modes:** 808 · 909 · crunch |
| main | Record | **MUTATE** | Mutate now: re-draws a burst of steps (4, up to 16 with Window turned up). Every gate edge mutates once. The LED just toggles; ignore it |  |
| main | File | **HOME** | Short press: go home. Brings back the home pattern. Hold 1 s: store the current pattern as home. Double-tap: vanilla, the plain map with no mutations and no drift (your home is kept). Home at load = the plain map |  |
| main | Source | **Back to step 1** | gate jack: Back to step 1: the next clock plays the pattern's first step (send it once per bar or phrase) / Hold for the alt layer. Its latch does nothing here (the Source gate jack also toggles it) |  |
| main | Reset | **CLOCK** | Clock in: one pulse = one 16th step. The button is a manual step (tap through the pattern) | LED: flashes |
| main | Freeze | **LOCK** | Lock: no automatic mutation, no drift. Record still mutates | LED: on = locked |
| alt | Speed | **Swing** | Swing: click = straight; 8 detents either way = full 12/8 (triplet); in between = in between | default: straight |
| alt | Start | **Kick fill** | Kick fill offset (± around the main Fill) | default: centre = none |
| alt | Size | **Snare + clap fill** | Snare + clap fill offset | default: centre |
| alt | Density | **Hats fill** | Hats fill offset | default: centre |
| alt | Overlap | **Perc fill** | Perc fill offset | default: centre |
| alt | Window | **Length** | Length 4 / 8 / 16 / 32 steps (four zones; always 4/4) | **modes:** 4 · 8 · 16 · 32 steps<br>default: 32 (top quarter) |
| alt | Blend | **Decay** | Decay: the whole kit ×0.25 (tight) – ×4 (boomy) | default: ×1 at centre |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![topo: the knob page](docs/img/display/topo_knobs.png) | ![topo: the quick-reference card](docs/img/display/topo_card.png) |

</details>

<details>
<summary><b>shimmer</b> · SHIMMER REVERB — A shimmer reverb</summary>

Guide: [`07_shimmer_README.md`](patches/07_shimmer_README.md) · display files: [`shimmer.map.txt`](display/info/shimmer.map.txt), [`shimmer.help.txt`](display/info/shimmer.help.txt)

**about** (top of the card): A Strymon/Valhalla-style shimmer reverb. A lush 8-line reverb has a pitch shifter in its feedback, so every pass climbs another interval and the tail blooms into an octave-up halo. Two pitch voices are available, and there's an option for the SoS-style "pre" shimmer: one layer, no climb. There's also tank modulation into ensemble chorus, freeze, swell, ducking and clear.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **Voice A interval** | Voice A interval in semitones. The click = +12 (octave up). Turn to change the interval (−24 … +36), and use V/oct to sequence it |  |
| main | Speed | **Voice B interval** | Voice B interval. Between the two clicks = off. Past the right click: +5, +7, +12, +19, +24. Past the left click: −5, −12, −24 (sub-octaves). Speed carries over from the last instrument, so check it after loading | **modes:** between the clicks: off · right: +5 / +7 / +12 / +19 / +24 · left: −5 / −12 / −24 |
| main | Start | **Pre-delay 0 → 1 s** | Pre-delay 0 → 1 s (squared curve: noon = 250 ms) |  |
| main | Size | **Decay time** | Decay time: 0.4 s → 60 s (noon ≈ 5 s) |  |
| main | Density | **Shimmer amount** | Shimmer amount. 0 = plain reverb. Noon = classic halo. CW = dense, fast-climbing shimmer |  |
| main | Overlap | **Mod** | Mod. CCW → noon: slow modulation inside the reverb (lush, no metallic ring). Noon → CW: also fades in a 3-voice ensemble chorus (Dimension-D / string-machine feel) |  |
| main | Window | **Tone** | Tone: high-frequency damping in the reverb. CCW = dark, fully CW = no damping |  |
| main | Record | **Swell** | Swell: each new note fades into the reverb over about 1 s, for bowed, volume-pedal entries. A note counts as new after about 150 ms of silence |  |
| main | File | **Momentary freeze while held** | Momentary freeze while held |  |
| main | Source | **Off = Loop shimmer** | Off = Loop shimmer (cascading, the Strymon sound). On = Pre shimmer: the input is pitch-shifted once before the reverb, giving one octave-up layer and no climb |  |
| main | Reset | **Clear** | Clear: the tail is cut and the reverb is empty about 0.4 s later. From a gate it chops the tails rhythmically |  |
| main | Freeze | **Infinite hold** | Infinite hold. New input is shut out, the tail sustains forever, and the shimmer pauses so the held sound doesn't drift away |  |
| alt | Pitch | **Detune** | Detune: spreads the shimmer voices up to ±25 cents (L/R and A/B), which makes it cloudier and wider. The alt-reset click sets it back to 0 | default: 0 |
| alt | Speed | **Not used** | Not used (it's the Nebulae's input gain) |  |
| alt | Start | **Low cut** | Low cut, 20 Hz → 1 kHz, on the reverb input and the shimmer loop | default: 80 Hz |
| alt | Size | **Room size** | Room size, 0.5× (small, plate-like) → 2× (cathedral). Changing it bends the pitch briefly, like tape | default: 1× (noon) |
| alt | Density | **Shimmer tone** | Shimmer tone: a lowpass on the shifted signal, 1 → 16 kHz. Lower = smoother and darker, CW = glassy | default: 6 kHz |
| alt | Overlap | **Mod / chorus rate** | Mod / chorus rate, 0.05 → 5 Hz. Depth backs off automatically above 1 Hz | default: 0.4 Hz |
| alt | Window | **Voice A / B balance** | Voice A / B balance: CCW = A only, noon = equal, CW = B only. This only matters when Voice B is on | default: noon |
| alt | Blend | **Ducking** | Ducking: the wet signal dips under your playing (up to −24 dB) and blooms back when you stop | default: off |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![shimmer: the knob page](docs/img/display/shimmer_knobs.png) | ![shimmer: the quick-reference card](docs/img/display/shimmer_card.png) |

</details>

<details>
<summary><b>resonator</b> · ECHON — Exciter → resonator → delay</summary>

Guide: [`08_resonator_README.md`](patches/08_resonator_README.md) · display files: [`resonator.map.txt`](display/info/resonator.map.txt), [`resonator.help.txt`](display/info/resonator.help.txt)

**about** (top of the card): A 4-voice resonator synth/effect after the Morphor ECHON. Each note has its own exciter (a VCO shape, noise or crackle, shaped by an envelope, or your audio input) feeding its own pitched delay-line resonator, which rings like a string, a tube or a metal bar. Notes keep the pitch they were struck at, and a fifth note takes over the oldest one. The result then goes through a dark, wobbly BBD-style stereo delay. Strike it with Reset, play it with V/oct, or run any audio through it as a tuned resonator.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **Note of the next strike** | Note of the next strike, continuous 1V/oct. The click = C4 (261.6 Hz). The knob spans C1 … C6, and CV goes further, up to 2.6 kHz (1.3 kHz inverted). A ringing note keeps its pitch: only new strikes hear Pitch. What it sets depends on the V/oct mode (File) |  |
| main | Speed | **Delay time** | Delay time, 20 ms → 2 s. Turning it while echoes play bends their pitch, like a BBD. Speed carries over from the last instrument, so check it after loading |  |
| main | Start | **Exciter material** | Exciter material. CCW → CW: sine → triangle → saw → square → noise → sample-and-hold crackle, crossfading between neighbours | **modes:** sine · triangle · saw · square · noise · sample-and-hold crackle |
| main | Size | **Decay** | Decay: 0.05 s → 30 s (noon ≈ 1.2 s), the same at every pitch |  |
| main | Density | **Exciter envelope** | Exciter envelope. CCW = a short pluck/strike. Noon = a softer hit (≈ 30 ms attack). CW = a slow bowed swell (1.5 s in, 3 s out) |  |
| main | Overlap | **Delay feedback** | Delay feedback. Past about 3 o'clock it runs away into BBD-style self-oscillation, which soft clipping keeps in check |  |
| main | Window | **Damping inside the resonator** | Damping inside the resonator, which follows the note. CCW = muted, woody, short; noon = a natural string; CW = bright and metallic, ringing for the full Size |  |
| main | Blend | **Delay mix** | Delay mix (equal-power). CCW = no delay; CW = delay only |  |
| main | Record | **Invert** | Invert the feedback. The tone becomes hollow and clarinet-like (odd harmonics only), and it stays on the same note |  |
| main | File | **V/oct mode** | short press: V/oct mode: Coupled → Res only → Exc only → Coupled. It starts on Coupled at load. There's no LED for it, so count your presses / held (≥ 0.3 s): Delay hold while held: the echoes repeat forever and the delay input is shut | **modes:** Coupled · Res only · Exc only |
| main | Source | **Audio in** | Audio in: your input becomes the exciter of all 4 voices instead of the internal one. Drums, voice and synths ring through a 4-note chord. Reset + V/oct retunes the oldest note, so you build the chord with strikes |  |
| main | Reset | **Strike** | Strike a new note on the next of 4 voices, which is always the one holding the oldest note. That note stops cleanly; the other three ring on. The note sounds about 4 ms after the gate and takes Pitch from the gate and the next 10 ms, so a CV that lands just after the gate still counts |  |
| main | Freeze | **Hold** | Hold: every ringing note rings forever at its current tone, and new strikes are shut out |  |
| alt | Pitch | **Delay ping-pong** | Delay ping-pong: 0 = straight stereo, up = echoes bounce L ↔ R. The Nebulae's alt-reset click sets it to 0 | default: 0 |
| alt | Speed | **Not used** | Not used (it's the Nebulae's input gain, which matters with Source on) |  |
| alt | Start | **Exciter lowpass** | Exciter lowpass (12 dB), 150 Hz → open. Softens the strike: felt hammer instead of pick | default: open |
| alt | Size | **Stereo width** | Stereo width: CCW = every note in the centre; CW = notes alternate hard left, hard right, near left, near right | default: about 2 o'clock |
| alt | Density | **Auto-repeat** | Auto-repeat: CCW = off, then 0.25 → 16 Hz self-strikes (the ECHON's looping envelope). Fast rates with a long Density bow continuously | default: off |
| alt | Overlap | **Delay tone** | Delay tone: CCW = murky BBD (1.5 kHz, more wobble), CW = clean (16 kHz, no wobble) | default: ≈ 10 o'clock |
| alt | Window | **Offset** | Offset, ±36 semitones in steps, with a wide 0 around noon | default: 0 |
| alt | Blend | **Exciter dry ↔ resonator** | Exciter dry ↔ resonator. CW = resonator only. Turn it back to hear the raw strike or input as well | default: CW |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![resonator: the knob page](docs/img/display/resonator_knobs.png) | ![resonator: the quick-reference card](docs/img/display/resonator_card.png) |

</details>

<details>
<summary><b>chop</b> · SLICER — A slice sequencer</summary>

Guide: [`09_chop_README.md`](patches/09_chop_README.md) · display files: [`chop.map.txt`](display/info/chop.map.txt), [`chop.help.txt`](display/info/chop.help.txt)

**about** (top of the card): A Pure Data instrument that plays a loop like a tape and chops it in time with your clock. The tape is either something you grab from the inputs (Record grabs exactly 1, 2 or 4 bars, starting on a bar line) or a WAV from the stick (File). Speed sets how finely it chops: 1 to 32 slices a bar. Turned all the way down, chop plays the tape straight. Turning the knobs up mangles it: slices jump away from where the tape is, drop out, repeat as ratchets, play backwards and jump in pitch, each slice rolling its own dice. Wherever chop isn't playing a slice, the original comes through, even with Blend fully clockwise: the WAV, or the live input when no WAV is playing.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **TRANSPOSE, 1V/oct** | Transpose every slice, in semitones; the click = original. Like a sampler: higher is also shorter. The straight WAV on Blend isn't transposed |  |
| main | Speed | **DIVISIONS** | Divisions: how many slices a bar is chopped into (a bar = 4 beats). Nine zones, anticlockwise to clockwise: 1, 2, 3, 4, 6, 8, 12, 16, 32. 16 (sixteenths) is at 3 o'clock; 3, 6 and 12 are triplet chunks. A change starts on the next beat | **modes:** 1 · 2 · 3 · 4 · 6 · 8 · 12 · 16 · 32 |
| main | Start | **MANGLE** | Mangle: how often a slice jumps away from the part of the tape it should play, and how far. Fully anticlockwise = the tape straight. A little = now and then a slice plays its neighbour; more = more slices, further away; fully clockwise = every slice plays from anywhere on the tape |  |
| main | Size | **GATE** | Gate: how much of each slice plays. Fully clockwise = the whole slice (a straight replay); anticlockwise = short stabs (down to 12 ms), the original filling the rest of the step (silence instead with alt Pitch) |  |
| main | Density | **HITS** | Hits: the chance that a slice gets chopped at all. Fully clockwise = every slice; turning down drops slices out, and the original plays in their place (silence instead with alt Pitch) |  |
| main | Overlap | **RATCHET** | Ratchet: the chance that a slice repeats 2, 3, 4 or 6 times within its step (the counts are set on alt Overlap). The last repeat plays on |  |
| main | Window | **REVERSE** | Reverse: the chance that a slice plays backwards (from its end) |  |
| main | Blend | **WAV or input &lt;-&gt; chop** | The straight sound ↔ chop (equal power). While a WAV plays, the straight side is the WAV itself, running as the tape (so Blend fades from the WAV to its chopped version); with a grab, or nothing loaded, it's the live input. Fully clockwise = only chop, but the straight sound still fills the gaps chop leaves (nothing loaded yet, dropped slices, the rest of a short stab), so with nothing chopping you hear the original |  |
| main | Record | **GRAB** | Grab: the next 1, 2 or 4 bars of the input (alt Start), starting at the next bar line. When the grab ends, at a bar line, it plays at once and loops. A press during a grab is ignored | LED: toggles (no meaning) |
| main | File | **WAV** | Short press: the next .wav / .aif on the stick (FLAC can't be read by Pd). It plays from the next bar line, from its start. Held ½ s: back to the last grab. On a Pi 3, see "Files on a Pi 3" below |  |
| main | Source | **STEP 1** | Step 1: the next beat becomes step 1, and the tape goes back to its start there. Otherwise the tape plays to its end and loops. A gate up to 30 ms after a beat re-plays that beat as step 1, so a gate sent together with the clock is never a beat late. Holding Source still opens the alt layer | LED: toggles (no meaning) |
| main | Reset | **CLOCK** | Clock in: one pulse = one beat (a quarter note). Tap the button twice for a tempo by hand. With a clock, the WAV's length doesn't matter: the tape runs at its own speed and the clock chops it. With no clock, a WAV counts as 16 beats (4 bars), so chop's tempo comes from the WAV's length; a grab (or nothing loaded) runs at the last tempo (120 BPM from load). If the clock stops for over 2 s, a WAV goes back to its own tempo, and the next pulse is step 1 (so starting your sequencer starts chop's bar) |  |
| main | Freeze | **HOLD DICE** | Hold the dice. Off: new dice for every slice at the start of every pattern (4 bars for a WAV, the grab's length for a grab). On: the same choices repeat. The knobs still work while it's held: turning Mangle up adds jumps (the same ones each time), and turning it back takes them away again | LED: on = held |
| alt | Pitch | **Gaps** | Gaps: anticlockwise = the original fills the gaps chop leaves (dropped slices, stab tails); clockwise = the gaps are silent (drop-outs and dry stabs) | default: original |
| alt | Speed | **Not used** | Not used (it's the Nebulae's input gain) |  |
| alt | Start | **Grab length** | Grab length: 1 / 2 / 4 bars (three zones) | **modes:** 1 · 2 · 4 bars<br>default: 1 bar |
| alt | Size | **Pitch jumps** | Pitch jumps: the chance that a slice jumps up (+5, +7 or +12) or down (−12 or −24, a tape drop) | default: off |
| alt | Density | **Swing** | Swing: straight → heavy (the odd steps up to half a step late). With 4, 8, 16 or 32 divisions only | default: straight |
| alt | Overlap | **Ratchet counts** | Ratchet counts: anticlockwise 2× only → 2–3× → 2–4× → clockwise 2, 3, 4 or 6× | **modes:** 2× · 2–3× · 2–4× · 2 / 3 / 4 / 6×<br>default: 2–4× |
| alt | Window | **Slice edges** | Slice edges: tight 1 ms fades → soft 20 ms fades | default: 1.5 ms |
| alt | Blend | **Stutter** | Stutter: the chance that a slice repeats the slice before it (beat-repeat) | default: off |
| alt | Record | **Every alt setting back to...** | Every alt setting back to their defaults |  |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![chop: the knob page](docs/img/display/chop_knobs.png) | ![chop: the quick-reference card](docs/img/display/chop_card.png) |

</details>

<details>
<summary><b>vocoder</b> · VOCODER — A 20-band vocoder</summary>

Guide: [`10_vocoder_README.md`](patches/10_vocoder_README.md) · display files: [`vocoder.map.txt`](display/info/vocoder.map.txt), [`vocoder.help.txt`](display/info/vocoder.help.txt)

**about** (top of the card): A Pure Data instrument that puts the spectrum of one sound onto another, the classic robot-voice and talking-synth effect. The left input is the modulator: a voice, drums, anything with a shape. The carrier is either an internal synth chord (a supersaw on V/oct) or whatever you patch into the right input. Freeze holds a vowel so you can play it as a chord, Speed shifts the formants up or down, and Track makes the internal chord follow the pitch of the voice.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **CHORD ROOT, 1V/oct** | Root of the internal chord. The click = C3. With Track on, it transposes the tracked pitch in semitones instead |  |
| main | Speed | **FORMANT SHIFT** | Formant shift. Between the two clicks: none (a load on a click is safe). Clockwise: formants up, to 6 bands (two octaves) at the end, the chipmunk side. Anticlockwise: down, the giant side |  |
| main | Start | **CHORD** | Chord shape of the internal carrier, in 8 zones: unison, octaves, fifth, major, minor, sus4, maj7, min7 | **modes:** unison · octaves · fifth · major · minor · sus4 · maj7 · min7 |
| main | Size | **BANDS** | Band sharpness: anticlockwise = smooth, wide bands; clockwise = narrow, ringing, more "robot" |  |
| main | Density | **DETUNE** | Detune: three saws per chord note, spread from none (clean) to a wide supersaw |  |
| main | Overlap | **SIBILANCE** | Sibilance: adds noise wherever the voice has "s" and "t" sounds (above 5 kHz), so consonants stay clear |  |
| main | Window | **ENVELOPE** | Envelope speed: anticlockwise = snappy (follows every syllable); clockwise = slow, smeared |  |
| main | Blend | **voice &lt;-&gt; vocoder** | Dry modulator (left input) ↔ vocoder (equal power) |  |
| main | Record | **TRACK** | Track: the internal chord's root follows the pitch of the voice on the left input, rounded to the nearest semitone (a robot choir). Pitch then transposes it | LED: on = tracking |
| main | File | **HOLD** | Momentary freeze, for as long as you hold it |  |
| main | Source | **EXT CAR** | Carrier: off = the internal chord; on = the right input (any synth, pad or noise you patch in) | LED: on = external |
| main | Reset | **NEXT CHD** | Next chord shape (one step past what Start says; eight steps go round). A sequencer gate steps through the chords |  |
| main | Freeze | **FREEZE** | Hold the spectral envelope: the vowel or sound at that moment stays, and the carrier keeps playing through it, so you can change chords and notes on a frozen vowel | LED: on = frozen |
| alt | Pitch | **Not used** | Not used (alt Speed is the Nebulae's input gain) |  |
| alt | Speed | **Not used** | Not used (alt Speed is the Nebulae's input gain) |  |
| alt | Start | **Stereo width** | Stereo width: even bands to the left, odd bands to the right | default: half |
| alt | Size | **Presence** | Presence: lifts the voice's top end before the bands, for clearer words | default: a little |
| alt | Density | **Whisper** | Whisper: blends the internal saws into noise | default: off |
| alt | Overlap | **Carrier leak** | Carrier leak: some of the unvocoded carrier underneath | default: off |
| alt | Window | **Track glide** | Track glide: how smoothly the tracked chord moves (0–500 ms) | default: 30 ms |
| alt | Blend | **Noise gate threshold** | Noise gate threshold (−80 … −20 dB): below it the bands close, so hiss doesn't play the carrier | default: −60 dB |
| alt | Record | **Every alt setting back to...** | Every alt setting back to their defaults |  |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![vocoder: the knob page](docs/img/display/vocoder_knobs.png) | ![vocoder: the quick-reference card](docs/img/display/vocoder_card.png) |

</details>

<details>
<summary><b>topokits</b> · GRIDS KITS — Topo playing your sample kits</summary>

Guide: [`11_topokits_README.md`](patches/11_topokits_README.md) · display files: [`topokits.map.txt`](display/info/topokits.map.txt), [`topokits.help.txt`](display/info/topokits.help.txt)

**about** (top of the card): topo's drum patterns playing your own samples from the stick. Everything else is topo: the same map, mutation, Freeze, File, clock and knobs (see the topo guide). What's new is that each of the six drum sounds can be a sample, chosen kit by kit.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **Sample pitch and speed** | Sample pitch and speed, like a sampler (higher = shorter) |  |
| main | Start | **MAP X** |  | **modes:** four-on-floor · electro/funk · hip-hop · breaks · broken |
| main | Blend | **Only the synth voices** | Only the synth voices; the crunch past noon is on everything |  |
| alt | Pitch | **Kit** |  | **modes:** kit 0 (synth only) · kits 1 to 8 (about 12 clicks each) |
| alt | Blend | **Below noon it shortens each...** | Below noon it shortens each sample (with a 5 ms fade); at noon and above the whole sample plays |  |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![topokits: the knob page](docs/img/display/topokits_knobs.png) | ![topokits: the quick-reference card](docs/img/display/topokits_card.png) |

</details>

<details>
<summary><b>shift</b> · FREQ SHIFTER — A frequency shifter in a feedback delay</summary>

Guide: [`12_shift_README.md`](patches/12_shift_README.md) · display files: [`shift.map.txt`](display/info/shift.map.txt), [`shift.help.txt`](display/info/shift.help.txt)

**about** (top of the card): A Pure Data effect. A frequency shifter moves every partial by the same number of Hz, so it doesn't transpose: small shifts phase and swirl, big ones turn anything into bells and clangs. Here the shifter sits inside a tape-style feedback delay, so each echo is shifted again. The echoes climb, or fall, step by step forever: barber-pole echoes. Ring mode turns it into a ring modulator, and Barber mode fades the echoes out at the top of a band, so the climb seems endless.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **SHIFT** | Shift amount. The click = no shift. Clockwise shifts up, anticlockwise down: just past the click it's 0.1 Hz (slow phasing), at the end of the turn 1 kHz (clang). Pitch CV sweeps it too, up to 2 kHz, but it isn't 1 V/oct |  |
| main | Speed | **TIME** | Delay time, 2 ms to 2 s. With a clock on the Reset jack, Speed picks a division of the beat in 7 zones instead: 1/16, 1/8, dotted 1/8, 1/4, 1/2, 1 bar, 2 bars. Time changes glide, like tape | **modes:** with a clock: 1/16 · 1/8 · dotted 1/8 · 1/4 · 1/2 · 1 bar · 2 bars |
| main | Start | **PING-PONG** | Ping-pong: anticlockwise = two separate loops; clockwise = each echo crosses to the other side |  |
| main | Size | **STEREO** | Stereo. Anticlockwise: both sides shift the same. Noon: the right side isn't shifted. Clockwise: the right side shifts the opposite way (left climbs, right falls) |  |
| main | Density | **FEEDBACK** | Feedback, 0 to 110 %. Above about 90 % the loop saturates softly instead of running away |  |
| main | Overlap | **DIRECT** | Direct: the shifted input heard straight away, with no delay. Turn it up for a plain frequency shifter or ring modulator in front of the echoes |  |
| main | Window | **TONE** | Tone of the loop. Noon = flat; anticlockwise = darker each pass; clockwise = thinner each pass. In Barber mode it moves the band instead (200 Hz to 4 kHz) |  |
| main | Blend | **dry &lt;-&gt; wet** | Dry ↔ wet (equal power) |  |
| main | Record | **FLIP** | Flip: the shift goes the other way, instantly | LED: on = flipped |
| main | File | **BARBER** | Barber: the loop becomes a band (Window moves it). Echoes climb out of the band and fade, while new ones come in at the bottom: an endless climb. Press again for the tone filter |  |
| main | Source | **RING** | Ring: both sidebands at once (a ring modulator: up and down together) | LED: on = Ring |
| main | Reset | **CLOCK** | Clock. Pulses 30 ms to 4 s apart set the beat, and Speed then picks the division. With no pulse for 2 s (or 2.5 beats, if that's longer) it goes back to free time |  |
| main | Freeze | **HOLD** | Hold: the feedback goes to 100 % and the input is shut out. The loop keeps going round, still shifting and climbing | LED: on = held |
| alt | Start | **Wow depth** | Wow depth: the tape's slow pitch wobble (0 to 4 ms of delay swing) | default: a little (0.6 ms) |
| alt | Size | **Drive into the loop's soft...** | Drive into the loop's soft clip (×1 to ×6): more = warmer, denser long tails | default: ×2 |
| alt | Density | **Low cut in the loop** | Low cut in the loop (20 to 500 Hz): keeps down-shifted echoes from piling up as rumble | default: 27 Hz |
| alt | Overlap | **Wow rate** | Wow rate (0.1 to 5 Hz) | default: about 0.5 Hz |
| alt | Record | **Every alt setting back to...** | Every alt setting back to their defaults |  |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![shift: the knob page](docs/img/display/shift_knobs.png) | ![shift: the quick-reference card](docs/img/display/shift_card.png) |

</details>

<details>
<summary><b>partials</b> · ADDITIVE ORGAN — An additive drone organ</summary>

Guide: [`13_partials_README.md`](patches/13_partials_README.md) · display files: [`partials.map.txt`](display/info/partials.map.txt), [`partials.help.txt`](display/info/partials.help.txt)

**about** (top of the card): A Pure Data drone made of 16 sine waves, the partials of one note. You sculpt which partials sound and how bright they are, stretch them from an organ into bells and metal, and let each one's level drift on its own, so the tone keeps slowly changing colour. Reset deals a new random mix of partial levels and glides to it.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **NOTE, 1V/oct** | The note: the click = C2 |  |
| main | Speed | **DRIFT SPEED** | Drift speed. Between the two clicks: none (the tone holds). Past either click: the levels wander, faster towards the ends |  |
| main | Start | **WHICH PARTIALS** | Which partials sound, morphing through four sets: all → odd only (hollow, clarinet-like) → even only, with half the fundamental (an octave up, airy) → primes only (1, 2, 3, 5, 7, 11, 13: sparse and strange) | **modes:** all · odd only · even only · primes only |
| main | Size | **STRETCH** | Stretch: anticlockwise = harmonic (an organ); turning up spreads the partials apart, into bells and then metal (partial n at n^1.4 at the end) |  |
| main | Density | **HOW MANY** | How many partials: 1 (a pure sine) to 16, the top ones fading in one by one |  |
| main | Overlap | **DRIFT DEPTH** | Drift depth: how far each partial's level wanders (none → all the way down and back) |  |
| main | Window | **TILT** | Tilt: anticlockwise = dark (high partials far down); noon = like a saw; clockwise = all equally loud (bright, buzzy) |  |
| main | Blend | **dry &lt;-&gt; organ** | Dry input ↔ organ (equal power). It loads fully clockwise |  |
| main | Record | **SUB** | Sub: a sine an octave below the note | LED: on = sub |
| main | File | **EVEN** | Even: all the dealt levels back to equal (gliding) |  |
| main | Source | **TWINS** | Twins: every partial gets a twin a few cents up, so each one beats slowly (a celeste) | LED: on = twins |
| main | Reset | **DEAL** | Deal: every partial gets a new random level, gliding there over 2 s (alt Density). A clock on Reset deals on the beat |  |
| main | Freeze | **HOLD** | Hold: the drift stops where it is | LED: on = held |
| alt | Start | **Stereo width** | Stereo width: odd partials to the left, even to the right | default: half |
| alt | Size | **Twin detune** | Twin detune: 0 to 20 cents (how fast the twins beat) | default: 6 cents |
| alt | Density | **Deal glide** | Deal glide: 0.1 to 10 s | default: 2 s |
| alt | Record | **Every alt setting back to...** | Every alt setting back to their defaults |  |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![partials: the knob page](docs/img/display/partials_knobs.png) | ![partials: the quick-reference card](docs/img/display/partials_card.png) |

</details>

<details>
<summary><b>bounce</b> · BOUNCING BALL — Bouncing-ball echoes of the input</summary>

Guide: [`14_bounce_README.md`](patches/14_bounce_README.md) · display files: [`bounce.map.txt`](display/info/bounce.map.txt), [`bounce.help.txt`](display/info/bounce.help.txt)

**about** (top of the card): A Pure Data effect. Press Reset (or send it a gate) and a ball drops: it bounces back sooner and sooner, like a real ball settling on a table, until it rests. Every bounce replays a slice of your input from the moment of the drop, so the sound comes back in faster and faster repeats, rolling across the stereo field if you like. Or every bounce can ping a pitched tone instead. Up to four balls bounce at once.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **PITCH, 1V/oct** | Pitch of the slices (two octaves up or down; the click = as played), and of the ping |  |
| main | Speed | **ROLL** | Roll: at the centre the ball stays where it is; turn either way and each bounce lands further left or right, so it rolls off to one side as it settles |  |
| main | Start | **HEIGHT** | Height: how long until the first bounce, 30 ms to 2 s |  |
| main | Size | **SLICE** | Slice: how much of the input each bounce plays, 10 to 500 ms |  |
| main | Density | **BOUNCE** | Bounce (elasticity): anticlockwise = a dead ball, a few quick bounces; clockwise = a lively one that bounces many times, slowly speeding up |  |
| main | Overlap | **FADE per bounce** | Fade: how much quieter each bounce is than the last. Anticlockwise = every bounce at full level |  |
| main | Window | **TONE** | Tone of the bounces: anticlockwise = darker (a low-pass), noon = open, clockwise = thinner (a high-pass) |  |
| main | Blend | **dry &lt;-&gt; bounces** | Dry input ↔ bounces (equal power) |  |
| main | Record | **JUGGLE** | Juggle: a ball now, and every ball is dropped again 50 ms after it rests: endless bouncing | LED: on = juggling |
| main | File | **CATCH** | Catch: every ball stops at once |  |
| main | Source | **PING** | Ping: each bounce plays a short pitched tone (C4 at the Pitch click) instead of the input | LED: on = ping |
| main | Reset | **DROP** | Drop a ball. Each drop takes the next of four balls, so drops can overlap; a clock into Reset keeps them coming |  |
| main | Freeze | **HOLD** | Hold: the 10 s buffer stops taking in new sound and loops what it holds; balls dropped now bounce that | LED: on = held |
| alt | Start | **Scatter** | Scatter: an uneven floor, each bounce up to 30 % early or late | default: none |
| alt | Size | **Rise** | Rise: each bounce up to a semitone higher than the last | default: none |
| alt | Density | **Shortest bounce** | Shortest bounce: where the ball comes to rest, 5 to 100 ms | default: 5 ms |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![bounce: the knob page](docs/img/display/bounce_knobs.png) | ![bounce: the quick-reference card](docs/img/display/bounce_card.png) |

</details>

<details>
<summary><b>durm</b> · DURM — Eli Pechman's four-voice drum machine</summary>

Guide: [`14d_durm.md`](docs/manual/14d_durm.md) · display files: [`durm.map.txt`](display/info/durm.map.txt), [`durm.help.txt`](display/info/durm.help.txt)

**about** (top of the card): Eli Pechman's Pd drum machine ("DUUUUUUUURRRM"): a bass drum, snare, closed and open hi-hat, and a percussion voice, each fired by a gate. All voices share the front-panel settings, but each voice takes them only when it's triggered, and you can lock a voice's settings so the knobs stop affecting it. Speed runs one of four shared effects. The inputs go through that effect, ducked by the drums.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **Bass drum: pitch** | Bass drum: pitch; Snare: pitch; Hi-hats: pitch; Percussion: base pitch |  |
| main | Speed | **the shared effect** | the shared effect: left of noon one thing, right of noon another |  |
| main | Start | **Bass drum: pitch envelope...** | Bass drum: pitch envelope decay; Snare: pitch envelope decay; Hi-hats: envelope → pitch amount; Percussion: harmonic ratio numerator |  |
| main | Size | **Bass drum: amplitude decay** | Bass drum: amplitude decay; Snare: amplitude decay; Hi-hats: decay (closed = 1/10 of open); Percussion: amplitude decay |  |
| main | Density | **Bass drum: pitch envelope...** | Bass drum: pitch envelope amount; Snare: pitch envelope amount; Hi-hats: oscillator spread; Percussion: harmonic ratio denominator |  |
| main | Overlap | **Bass drum: brightness** | Bass drum: brightness; Snare: brightness; Hi-hats: noise low-pass; Percussion: brightness |  |
| main | Window | **Bass drum: distortion** | Bass drum: distortion; Snare: white noise mix; Hi-hats: noise high-pass; Percussion: waveform: sine ↔ tangent (saw-like) |  |
| main | Blend | **Bass drum: non-linearity...** | Bass drum: non-linearity (detune + filter overdrive); Snare: noise feedback; Hi-hats: wave: sine ↔ square; Percussion: phase-modulation amount |  |
| main | Record | **Bass drum** | Bass drum (always on the left output) |  |
| main | File | **Snare** | Snare |  |
| main | Source | **Closed hi-hat** | Closed hi-hat |  |
| main | Reset | **Open hi-hat** | Open hi-hat |  |
| main | Freeze | **Percussion** | Percussion (four-operator phase modulation) |  |
| alt | Pitch | **Bass drum's pitch range** | Bass drum's pitch range (keeps it low) |  |
| alt | Speed | **Input gain** | Audio input gain |  |
| alt | Start | **How much that setting is...** | How much that setting is randomised on each hit (unlocked drums only) |  |
| alt | Window | **Choose the shared effect** | Choose the shared effect | **modes:** Trigger randomiser · Compand / distort · DJ-style filter · DJ-style downsampler |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![durm: the knob page](docs/img/display/durm_knobs.png) | ![durm: the quick-reference card](docs/img/display/durm_card.png) |

</details>

<details>
<summary><b>plasma_membrane</b> · PLASMA MEMBRANE — Eli Pechman's phase-modulation voice</summary>

Guide: [`14e_plasma.md`](docs/manual/14e_plasma.md) · display files: [`plasma_membrane.map.txt`](display/info/plasma_membrane.map.txt), [`plasma_membrane.help.txt`](display/info/plasma_membrane.help.txt)

**about** (top of the card): Eli Pechman's Pd voice. Two banks of four harmonics, each tied to the fundamental by a numerator/denominator ratio, phase-modulate the fundamental. Speed scans through the harmonics. Its left half uses the left-hand (blue) controls and its right half the right-hand (green) ones, as the two Speed lights show. Out L is the fundamental, out R the harmonics mix.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **PITCH** | The fundamental |  |
| main | Speed | **HARMONIC SELECTION** | Scans the harmonics: left half through bank 1, right half through bank 2 |  |
| main | Start | **bank 1 RATIO num / den** | Bank 1's harmonic ratio: numerator / denominator |  |
| main | Size | **bank 2 RATIO num / den** | Bank 2's harmonic ratio: numerator / denominator |  |
| main | Density | **bank 1 RATIO num / den** |  |  |
| main | Overlap | **bank 2 RATIO num / den** |  |  |
| main | Window | **bank 2 MODULATION** | Bank 2's modulation amount |  |
| main | Blend | **bank 1 MODULATION** | Bank 1's modulation amount |  |
| main | Record | **B1 RANGE** | Harmonic ratio range, bank 1 / bank 2 |  |
| main | File | **B1 ROTATE** | Rotate the harmonics, bank 1 / bank 2 |  |
| main | Source | **WAVE** | Wave select |  |
| main | Reset | **B2 ROTATE** | Rotate the harmonics, bank 1 / bank 2 |  |
| main | Freeze | **B2 RANGE** | Harmonic ratio range, bank 1 / bank 2 |  |
| alt | Pitch | **Pitch offset** | Pitch offset (both outputs) |  |
| alt | Speed | **Phase modulation amount...** | Phase modulation amount from in L (both outputs) |  |
| alt | Start | **Mix harmonics 1 & 2** | Mix harmonics 1 & 2 (bank 1 / bank 2), harmonics output only |  |
| alt | Density | **Mix harmonics 3 & 4** | Mix harmonics 3 & 4 (bank 1 / bank 2) |  |
| alt | Blend | **Left of noon** | Left of noon: phase-modulate the main out; right: mix with it. Noon = off |  |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![plasma_membrane: the knob page](docs/img/display/plasma_membrane_knobs.png) | ![plasma_membrane: the quick-reference card](docs/img/display/plasma_membrane_card.png) |

</details>

<details>
<summary><b>reconetc</b> · RECONETC! — Radek Rudnicki's generative dual sample slicer</summary>

Guide: [`14f_reconetc.md`](docs/manual/14f_reconetc.md) · display files: [`reconetc.map.txt`](display/info/reconetc.map.txt), [`reconetc.help.txt`](display/info/reconetc.help.txt)

**about** (top of the card): Radek Rudnicki's Pd instrument. Two slicers cut up samples according to four small algorithms (chosen in zones), with a probability for each step and repeats, through two stereo reverbs. It reads six specific samples from the stick: Atmos, Kick, Piano1, Piano2, SnareCrickets and Stabs (.wav). Keep those names to use your own material.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **SLICER 2 SPEED / PITCH** | Slicer 2's speed / pitch |  |
| main | Speed | **SLICER 1 SPEED / PITCH** | Slicer 1's speed / pitch |  |
| main | Start | **ALGORITHM** | Algorithm: four zones, each a different slicing algorithm; the fifth (fully clockwise) is free-running loops | **modes:** algorithms 1 to 4 · free-running loops |
| main | Size | **SLICER 1 VOLUME** | Slicer 1's volume |  |
| main | Density | **TEMPO** | Tempo: the internal clock's rate |  |
| main | Overlap | **SLICER 2 VOLUME** | Slicer 2's volume |  |
| main | Window | **REPEATS** | How often steps repeat |  |
| main | Blend | **PROBABILITY** | Probability that each clock step slices |  |
| main | File | **SAMPLE 1** | Next sample for slicer 1 (if a sample doesn't load, press again) |  |
| main | Reset | **RESTART** | Restart the sequence from the first slice |  |
| alt | Size | **Level of the left input** | Level of the left input, sent through the reverb |  |
| alt | Window | **Reverb on slicer 2** | Reverb on slicer 2 |  |
| alt | Blend | **Reverb on slicer 1** | Reverb on slicer 1 |  |
| alt | Record | **External clock on** | External clock on: then gates into Freeze clock it |  |
| alt | File | **Next sample for slicer 2** | Next sample for slicer 2 |  |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![reconetc: the knob page](docs/img/display/reconetc_knobs.png) | ![reconetc: the quick-reference card](docs/img/display/reconetc_card.png) |

</details>

<details>
<summary><b>rhythmic_chords</b> · RHYTHMIC CHORDS — Qu-Bit's example: chords with a rhythm</summary>

Guide: [`14g_rhythmic.md`](docs/manual/14g_rhythmic.md) · display files: [`rhythmic_chords.map.txt`](display/info/rhythmic_chords.map.txt), [`rhythmic_chords.help.txt`](display/info/rhythmic_chords.help.txt)

**about** (top of the card): Qu-Bit's Pd example (by Stephen Hensley, also in the firmware): chords on V/oct, played as a rhythm, a pad, or a mix of both, with a clock you can divide or multiply.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **ROOT, 1V/oct** | The chord's root |  |
| main | Speed | **CLOCK DIVIDE / MULTIPLY** | Clock division / multiplication (nine steps) |  |
| main | Start | **ATTACK** | Attack |  |
| main | Size | **RELEASE** | Release |  |
| main | Density | **WAVE TYPE** | Wave type; it also sets the random trigger rate |  |
| main | Overlap | **CHORD TYPE** | Chord type |  |
| main | Window | **GLIDE** | Glide between chords |  |
| main | Blend | **RHYTHM &lt;-&gt; PAD** | Rhythmic ↔ pad mix |  |
| main | Record | **RANDOM CLOCK** | A pseudo-random internal clock on/off (starts at 250 ms) |  |
| main | Reset | **CLOCK IN** | Clock input: the chords follow your clock |  |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![rhythmic_chords: the knob page](docs/img/display/rhythmic_chords_knobs.png) | ![rhythmic_chords: the quick-reference card](docs/img/display/rhythmic_chords_card.png) |

</details>

#### Csound

<details>
<summary><b>stretch</b> · TIME STRETCH — Extreme time-stretch and freeze</summary>

Guide: [`15_stretch.md`](docs/manual/15_stretch.md) · display files: [`stretch.map.txt`](display/info/stretch.map.txt), [`stretch.help.txt`](display/info/stretch.help.txt)

**about** (top of the card): A Csound instrument that slows sound right down, up to 1000× slower, without changing its pitch. It can also freeze a moment and hold it, play backwards, or scrub through a sound by hand. The sound is either a file from the stick, or what you just played into the inputs: Record grabs the last few seconds, so you never miss the moment. Layers, smear, blur and a reverb turn a few seconds of anything into a slowly breathing landscape.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **TRANSPOSE, 1V/oct** | Transpose, ±3 octaves; the click = original pitch. Independent of Speed: a frozen sound can be played as a note |  |
| main | Speed | **STRETCH** | Centre = frozen in place. Turn clockwise to move forward: glacial at first, reaching the original speed at the click. Past the click it goes faster, up to 4×. Anticlockwise does the same backwards. The rate curve is logarithmic, so most of the knob is the slow end. A gentle forward crawl is set when it loads |  |
| main | Start | **POSITION** | Where in the sound the playhead is. Turning it scrubs the playhead through the sound, like moving a tape by hand |  |
| main | Size | **REGION the playhead loops in** | The region the playhead travels in, starting at Start. It wraps round at the end. Small = a short loop of one moment; fully clockwise = from Start to the end of the sound |  |
| main | Density | **LAYERS 1-4, offset in time** | Layers: fully anticlockwise = one reader. Turning up fades in three more, each reading a little earlier or later in the sound and placed across the stereo field. Gives a thick, chorus-like cloud of the same moment |  |
| main | Overlap | **BLUR** | Blur. The spectrum is smoothed over time, from none up to 2 s: changes melt into each other and sounds hang on |  |
| main | Window | **SMEAR** | Smear. Anticlockwise = clear and precise. Turning up reads each analysis frame from a slightly different place, so the sound turns washy and diffuse (paulstretch-like). Past 70 % the phase locking is also released, for the full wash |  |
| main | Blend | **dry &lt;-&gt; stretched** | Dry input ↔ stretched sound (equal power). Fully clockwise = only the stretch |  |
| main | Record | **GRAB** | Grab the last N seconds of the input (N = alt Size, default 5 s). It is always listening, so press it after something good happened. The grab plays when Source is on |  |
| main | File | **NEXT** | Next file from the stick |  |
| main | Source | **FILE/LIVE** | Off = stick files. On = the grabbed input. With nothing grabbed yet, the first 5 s you play are grabbed by themselves | LED: on = live |
| main | Reset | **TO START** | Jump back to Start, with a short soft dip. Clock it to re-strike in time |  |
| main | Freeze | **PAUSE** | Pause: holds the current moment, whatever Speed says. Press again to carry on. A gate toggles it | LED: on = paused |
| alt | Pitch | **Layer detune** | Layer detune: up to ±30 cents between the layers (turn it past noon) | default: none |
| alt | Speed | **Not used** | Not used (it's the Nebulae's input gain) |  |
| alt | Start | **Layer spread** | Layer spread: how far apart the layers sit in the stereo field | default: half |
| alt | Size | **Grab length N** | Grab length N: 5 – 87 s | default: 5 s |
| alt | Density | **How far apart in time the...** | How far apart in time the layers read: 0.02 – 4 s | default: ≈ 0.4 s |
| alt | Overlap | **Reverb size** | Reverb size | default: medium |
| alt | Window | **Tone** | Tone: dark (−18 dB treble) ↔ bright (+6 dB); noon = flat | default: flat |
| alt | Blend | **Reverb amount** | Reverb amount | default: a little |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![stretch: the knob page](docs/img/display/stretch_knobs.png) | ![stretch: the quick-reference card](docs/img/display/stretch_card.png) |

</details>

<details>
<summary><b>morph</b> · CROSS-SYNTH — Spectral morphing / cross-synthesis</summary>

Guide: [`16_morph.md`](docs/manual/16_morph.md) · display files: [`morph.map.txt`](display/info/morph.map.txt), [`morph.help.txt`](display/info/morph.help.txt)

**about** (top of the card): A Csound instrument that melts one sound into another. A is what you play into the left input. B is a file from the stick (or the right input, or a few seconds of A you just grabbed). Blend morphs between their spectra: not a crossfade, but the partials of one sliding into the partials of the other. Overlap turns it into cross-synthesis: the notes of A sung with the colour of B. Freeze holds a moment of A while B moves on.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **TRANSPOSE, 1V/oct** | Transpose the morph, ±3 octaves; the click = none |  |
| main | Speed | **B SPEED** | B's speed through its file: centre = frozen in place, the clicks = 1× (anticlockwise = backwards), the ends = 4×. Between the centre and a click = slower, down to 1000× slower. It loads on the forward click |  |
| main | Start | **B POSITION** | Where B plays from (turning it scrubs) |  |
| main | Size | **B REGION it loops in** | The region B loops in, from Start; fully clockwise = to the end |  |
| main | Density | **MIX** | Mix: dry input ↔ morph (equal power). It loads fully clockwise |  |
| main | Overlap | **CROSS** | Cross: anticlockwise = the plain morph. Turning up crossfades to cross-synthesis: A's partials (its notes and rhythm) under B's spectral envelope (its colour). Talk into A with a pad as B for a vocoder-like effect. A makeup gain rises with it (cross-synthesis is quiet) |  |
| main | Window | **BLUR** | Blur: the morphed spectrum smoothed over time, none to 2 s. Changes melt into each other |  |
| main | Blend | **MORPH** | Morph: fully anticlockwise = A, fully clockwise = B, between = their spectra interpolated (partials glide from one to the other) |  |
| main | Record | **B = the last few seconds of...** | B = the last few seconds of A (alt Size sets how many). It's always listening, so press it after something good. Lasts until File is pressed |  |
| main | File | **Next stick file for B** | Next stick file for B (and back to files after a Record) |  |
| main | Source | **B = the right input** | B = the right input, live (overrides the file or grab while it's on) | LED: on = right input |
| main | Reset | **B back to Start** | B back to Start (a short soft dip) |  |
| main | Freeze | **Hold A's spectrum** | Hold A's spectrum: the moment of the input at the press stays, B keeps moving | LED: on = frozen |
| alt | Speed | **Not used** | Not used (it's the Nebulae's input gain) |  |
| alt | Size | **Grab length** | Grab length: 2 – 30 s | default: ≈ 10 s |
| alt | Overlap | **Reverb size** | Reverb size | default: medium |
| alt | Window | **Tone** | Tone: dark (−18 dB treble) ↔ bright (+6 dB); noon = flat | default: flat |
| alt | Blend | **Reverb amount** | Reverb amount | default: a little |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![morph: the knob page](docs/img/display/morph_knobs.png) | ![morph: the quick-reference card](docs/img/display/morph_card.png) |

</details>

<details>
<summary><b>scan</b> · SCANNED SYNTH — Scanned synthesis</summary>

Guide: [`17_scan.md`](docs/manual/17_scan.md) · display files: [`scan.map.txt`](display/info/scan.map.txt), [`scan.help.txt`](display/info/scan.help.txt)

**about** (top of the card): A Csound instrument built on a vibrating string you can't hear directly: 64 masses on a ring, tied together by springs. An oscillator reads the string's shape as its waveform. Strike the string and the wave runs round the ring and dies away: the timbre moves, not just the level, like a struck object whose tone keeps changing. Bow it to keep it moving, or feed it audio from the inputs.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **PITCH, 1V/oct** | The note: the click = C3 |  |
| main | Speed | **2ND VOICE** | A second voice. Between the two clicks: none. Clockwise: a slightly detuned copy (chorus, spread in stereo by alt Size). Anticlockwise: the same shape an octave below |  |
| main | Start | **STRIKE POSITION** | Where a strike hits the ring (it changes which harmonics ring out) |  |
| main | Size | **MASS** | Mass: light = the tone changes faster; heavy = slower |  |
| main | Density | **STIFFNESS loose -&gt; tight** | Stiffness: loose = the wave crawls round the ring (a tone that evolves over many seconds); tight = it moves faster (a livelier tone with a slight chorus) |  |
| main | Overlap | **CENTRING** | Centring: how hard the masses are pulled back to rest; turned up, the tone swells and fades in a springy wobble (slow to a few times a second) |  |
| main | Window | **DAMPING** | Damping: anticlockwise rings for up to a minute, clockwise is a short pluck |  |
| main | Blend | **dry &lt;-&gt; string** | Dry input ↔ string (equal power). It loads fully clockwise |  |
| main | Record | **BOW** | Bow: a gentle, wandering push travels round the string and keeps it sounding (latching) | LED: on = bowing |
| main | File | **SHAPE** | Next strike shape: narrow bump (bright), wide bump (soft), square (hollow), noise (rough) | **modes:** narrow bump · wide bump · square · noise |
| main | Source | **AUDIO IN** | The audio input pushes the string at Start: play into it and the string sounds at Pitch, following your playing (accents push harder). Blend brings in your dry input | LED: on = input |
| main | Reset | **STRIKE** | Strike the string at Start. Clock it for rhythmic strikes |  |
| main | Freeze | **HOLD WAVE** | Hold the waveform as it is at the press; the string carries on underneath, and you hear it again when you release | LED: on = frozen |
| alt | Pitch | **Not used** | Not used (alt Speed is the Nebulae's input gain) |  |
| alt | Speed | **Not used** | Not used (alt Speed is the Nebulae's input gain) |  |
| alt | Start | **Strike strength** | Strike strength | default: half |
| alt | Size | **Stereo width of the second...** | Stereo width of the second voice | default: half |
| alt | Density | **Bow pressure** | Bow pressure | default: a little |
| alt | Overlap | **Reverb size** | Reverb size | default: medium |
| alt | Window | **Tone** | Tone: dark (−18 dB treble) ↔ bright (+6 dB); noon = flat | default: flat |
| alt | Blend | **Reverb amount** | Reverb amount | default: a little |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![scan: the knob page](docs/img/display/scan_knobs.png) | ![scan: the quick-reference card](docs/img/display/scan_card.png) |

</details>

<details>
<summary><b>pulsar</b> · PULSAR SYNTH — Pulsar synthesis</summary>

Guide: [`17b_pulsar.md`](docs/manual/17b_pulsar.md) · display files: [`pulsar.map.txt`](display/info/pulsar.map.txt), [`pulsar.help.txt`](display/info/pulsar.help.txt)

**about** (top of the card): A Csound voice built on pulsar synthesis. The sound is a train of tiny grains (pulsarets), one per period of the pitch, each followed by a gap. The grain's own frequency is a formant: it stays where it is while you play notes, the way a vowel does, so the voice sounds like a resonant buzz or a sung "ah" rather than a plain oscillator. Shorten the grains for a thin, bright buzz; drop pulses at random for a broken, crackling tone; take the pitch far down and the pulses become a rhythm.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **PITCH, 1V/oct** | The note (the pulse rate): the click = C3 |  |
| main | Speed | **CHIRP** | Chirp. Between the two clicks: none. Clockwise: each grain sweeps up, to 2 octaves at the end; anticlockwise: down. Clearest on long grains and at low pitches |  |
| main | Start | **FORMANT** | Formant: 100 Hz to 8 kHz, fixed while the pitch moves (vowel-like). With Freeze (Track) on, it's a multiple of the pitch instead (0.5× to 16×), so the timbre stays the same on every note |  |
| main | Size | **DUTY** | Duty cycle, the grain's share of each period: anticlockwise = short grains (thin, bright, buzzy); clockwise = grains filling the whole period (round, closer to a plain tone) |  |
| main | Density | **MASK** | Masking: fully clockwise = every pulse sounds; turning it down drops pulses at random, to silence fully anticlockwise |  |
| main | Overlap | **FM** | FM inside each grain, by a sine at the pitch: clean → brassy → noisy |  |
| main | Window | **GRAIN SHAPE** | Grain shape: anticlockwise = square-ish (hard-edged, brighter); noon = a smooth bell; clockwise = sharp attack, long tail (percussive) |  |
| main | Blend | **dry &lt;-&gt; pulsar** | Dry input ↔ pulsar (equal power). It loads fully clockwise |  |
| main | Record | **PLUCK** | Pluck: the voice is silent until Reset, and each Reset plays a note that dies away (alt Window sets how fast). Off = a drone | LED: on = pluck |
| main | File | **WAVE** | Next grain waveform: sine, saw, square, vowel, noise | **modes:** sine · saw · square · vowel · noise |
| main | Source | **AUDIO IN** | The grains are made of the live input instead of a waveform: whatever you play, chopped into grains at the pitch. Start then transposes it (±2 octaves, noon = as played) | LED: on = input |
| main | Reset | **SYNC/NOTE** | Sync: the pulse train restarts on the gate, so a clock locks it. With Pluck on, it also plays a note |  |
| main | Freeze | **TRACK** | Track: the formant follows the pitch (Start becomes a multiple of it) | LED: on = tracking |
| alt | Pitch | **Sub-octaves** | Sub-octaves: takes the pulse rate down by up to 8 octaves, from a tone into a rhythm (at C3, six octaves down is 2 pulses a second) | default: none |
| alt | Speed | **Input gain** | The Nebulae's input gain |  |
| alt | Start | **Formant 2** | Formant 2: its frequency, 0.5× to 4× formant 1 | default: about 1.2× |
| alt | Size | **Formant 2 level** | Formant 2 level (a second resonance, for vowels) | default: off |
| alt | Density | **Stereo scatter** | Stereo scatter: alternate grains go left and right | default: a little |
| alt | Overlap | **Reverb size** | Reverb size | default: half |
| alt | Window | **Pluck decay** | Pluck decay: 20 ms to 4 s | default: about 0.3 s |
| alt | Blend | **Reverb amount** | Reverb amount | default: a little |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![pulsar: the knob page](docs/img/display/pulsar_knobs.png) | ![pulsar: the quick-reference card](docs/img/display/pulsar_card.png) |

</details>

<details>
<summary><b>tanpura</b> · TANPURA — A self-playing tanpura drone</summary>

Guide: [`17c_tanpura.md`](docs/manual/17c_tanpura.md) · display files: [`tanpura.map.txt`](display/info/tanpura.map.txt), [`tanpura.help.txt`](display/info/tanpura.help.txt)

**about** (top of the card): A Csound drone after the Indian tanpura. Four strings are plucked in turn, over and over: the first string, two strings an octave up on the home note (Sa), then the low Sa. Each string buzzes against a curved bridge (the jawari), the bright, shimmering buzz that makes a tanpura sound alive. It plays by itself, or follows a clock.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **LOW SA, 1V/oct** | The low Sa (the lowest string): the click = C2. The two middle strings are an octave above |  |
| main | Speed | **CYCLE** | Cycle time, four plucks per cycle. Between the two clicks about 4 s (a pluck a second); clockwise faster, to 1 s; anticlockwise slower, to 8 s |  |
| main | Start | **1ST STRING** | The first string's note, in four zones: Pa (a fifth up), Ma (a fourth), Ni (a major seventh), Sa (all four on Sa). Tuned in just intervals, as a tanpura is | **modes:** Pa · Ma · Ni · Sa |
| main | Size | **TONE** | Tone: dark → bright |  |
| main | Density | **JAWARI** | Jawari: anticlockwise = a clean string; clockwise = the buzzing bridge (notes ring a little shorter, as the buzz takes energy) |  |
| main | Overlap | **LIFE** | Life: the plucks sway a little in time, and the two Sa strings drift apart by up to 6 cents, so they beat slowly |  |
| main | Window | **RING** | Ring time: 2 s to 30 s |  |
| main | Blend | **dry &lt;-&gt; tanpura** | Dry input ↔ tanpura (equal power). It loads fully clockwise |  |
| main | Record | **PAUSE** | Pause: no new plucks; the strings ring on and fade | LED: on = paused |
| main | File | **Not used** | Not used |  |
| main | Source | **OCTAVE** | Octave: the whole tanpura an octave up (a higher tanpura) | LED: on = up |
| main | Reset | **PLUCK** | Pluck the next string. A clock into Reset takes over the playing; 2 s after the last pulse it plays by itself again |  |
| main | Freeze | **SUSTAIN** | Sustain: the strings ring on for as long as it's held. The buzz fades out while frozen (it would drain the note) and comes back when you let go | LED: on = sustaining |
| alt | Speed | **Input gain** | The Nebulae's input gain |  |
| alt | Start | **Stereo width** | Stereo width: string 1 to the left, low Sa to the right | default: wide-ish |
| alt | Size | **Pluck hardness** | Pluck hardness: a soft finger → a hard pluck | default: medium |
| alt | Window | **Reverb size** | Reverb size | default: medium |
| alt | Blend | **Reverb amount** | Reverb amount | default: a little |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![tanpura: the knob page](docs/img/display/tanpura_knobs.png) | ![tanpura: the quick-reference card](docs/img/display/tanpura_card.png) |

</details>

<details>
<summary><b>chorale</b> · CHOIR — A choir drone</summary>

Guide: [`17d_chorale.md`](docs/manual/17d_chorale.md) · display files: [`chorale.map.txt`](display/info/chorale.map.txt), [`chorale.help.txt`](display/info/chorale.help.txt)

**about** (top of the card): A Csound drone of up to eight singing voices. Each voice has its own slight detune and vibrato; together they sing through one set of vowel formants, so the whole choir moves from "ah" through "eh", "ee", "oh" to "oo" as you turn Start. Press Source and the choir splits onto a chord; Reset steps through the chords.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **NOTE, 1V/oct** | The note: the click = C2 |  |
| main | Speed | **VOWEL DRIFT** | Vowel drift. Between the two clicks: none. Past either click the vowel wanders round Start, faster towards the ends |  |
| main | Start | **VOWEL** | The vowel, morphing smoothly: ah → eh → ee → oh → oo | **modes:** ah · eh · ee · oh · oo |
| main | Size | **VOICE SIZE** | Voice size (a formant shift): noon = natural; anticlockwise = bigger, darker voices; clockwise = smaller, brighter |  |
| main | Density | **VOICES** | Voices, 1 to 8: the second and fourth on the note, the third, fifth and seventh an octave up, the eighth an octave down (the level stays even) |  |
| main | Overlap | **BREATH** | Breath: air in the voices |  |
| main | Window | **ENSEMBLE** | Ensemble: how far the voices spread in pitch, from a tight choir to a loose crowd (each voice also wanders a little) |  |
| main | Blend | **dry &lt;-&gt; choir** | Dry input ↔ choir (equal power). It loads fully clockwise |  |
| main | Record | **BREATHE** | Breathe: every few seconds each voice drops out for a breath, at its own moment, so the choir sounds alive | LED: on = breathing |
| main | File | **REGISTER** | Register: bass → tenor → alto → soprano (each with its own formants; four presses go round) | **modes:** bass · tenor · alto · soprano |
| main | Source | **CHORDS** | Chords: the voices split onto a chord (voices 1–4 on its four notes, 5–8 an octave up) | LED: on = chords |
| main | Reset | **NEXT CHD** | Next chord shape: fifth, major, minor, sus4, maj7, min7, add9, fourths (eight steps go round). A sequencer gate steps through them | **modes:** fifth · major · minor · sus4 · maj7 · min7 · add9 · fourths |
| main | Freeze | **HOLD VOWEL** | Hold the vowel where it is: Start and the drift stop moving it | LED: on = held |
| alt | Speed | **Input gain** | The Nebulae's input gain |  |
| alt | Start | **Stereo width** | Stereo width: the voices spread across left and right | default: wide |
| alt | Size | **Vibrato depth** | Vibrato depth (0 to 50 cents) | default: gentle |
| alt | Window | **Reverb size** | Reverb size | default: medium |
| alt | Blend | **Reverb amount** | Reverb amount | default: a little |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![chorale: the knob page](docs/img/display/chorale_knobs.png) | ![chorale: the quick-reference card](docs/img/display/chorale_card.png) |

</details>

<details>
<summary><b>radiate</b> · QPAS — A stereo filter of four resonant peaks</summary>

Guide: [`17e_radiate.md`](docs/manual/17e_radiate.md) · display files: [`radiate.map.txt`](display/info/radiate.map.txt), [`radiate.help.txt`](display/info/radiate.help.txt)

**about** (top of the card): A Csound stereo filter with four resonant peaks. Pitch sets the lowest peak and Start (Radiate) spreads the others above it. File picks how they're spaced: evenly, as harmonics, in octaves or as a chord. Window morphs the output from low-pass through band-pass and high-pass to "smile". Turn Size up and the peaks ring, then sing on their own: a stereo chord you can play from a sequencer. A gate into Reset pings them like a struck bell or drum.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **CUTOFF, 1V/oct** | The cutoff: the lowest peak. The click = C6 (about 1 kHz); the whole range is about 46 Hz to 11.7 kHz. It tracks exactly, so when it self-oscillates you can play it |  |
| main | Speed | **ANIMATION** | Animation. Between the two clicks: none. Clockwise past the click the peaks circle (Radiate and cutoff move together, smoothly); anticlockwise they wander at random. Faster towards the ends |  |
| main | Start | **RADIATE** | Spreads the other peaks above the lowest. Noon (a flat zone) = exactly the File shape. Anticlockwise squeezes them together, all on one peak fully anticlockwise. Clockwise stretches them, to twice the shape |  |
| main | Size | **RESONANCE** | Resonance: gentle → sharp peaks. In the last part of the turn the peaks sing on their own (self-oscillation) |  |
| main | Density | **PEAKS** | Peaks: 1 to 4 (one plain resonant filter up to all four) |  |
| main | Overlap | **DRIVE** | Drive into the filter (unity at about a third) |  |
| main | Window | **OUTPUT** | The output, morphing smoothly: low-pass → band-pass → high-pass → smile. Smile passes lows and highs, with a resonant edge at each end and a dip between (it widens as you spread the peaks) | **modes:** low-pass · band-pass · high-pass · smile |
| main | Blend | **dry &lt;-&gt; filter** | Dry input ↔ filter (equal power). It loads fully clockwise |  |
| main | Record | **Dirty** | Dirty: saturation before and after the peaks, and the sound pulls the cutoff, so it growls | LED: on = dirty |
| main | File | **Peak shape** | Peak shape: even (evenly spaced) → harmonic (1 : 2 : 3 : 4) → octaves → chord (root, fifth, octave, tenth). Four presses go round | **modes:** even · harmonic · octaves · chord |
| main | Source | **The right input stops being...** | The right input stops being audio and modulates the cutoff at audio rate (FM: growls, metallic and bell tones). The left input then feeds both channels. alt Start = depth | LED: on = FM |
| main | Reset | **Ping** | Ping: every peak rings at its frequency (alt Density sets how long). Patch a sequencer gate in for drums and plucks, even with no input |  |
| main | Freeze | **Hold the animation exactly...** | Hold the animation exactly where it is. Press again and it carries on | LED: on = held |
| alt | Speed | **Input gain** | The Nebulae's input gain |  |
| alt | Start | **FM depth** | FM depth (with Source on) | default: a little |
| alt | Size | **Animation depth** | Animation depth | default: half |
| alt | Density | **Ping ring time** | Ping ring time (20 ms to 3 s) | default: about 0.15 s |
| alt | Overlap | **Stereo width** | Stereo width: the high peaks go wide left and right | default: wide-ish |
| alt | Window | **Animation target** | Animation target: Radiate only ↔ both ↔ cutoff only | default: both |
| alt | Blend | **Output level** | Output level (±12 dB) | default: 0 dB |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![radiate: the knob page](docs/img/display/radiate_knobs.png) | ![radiate: the quick-reference card](docs/img/display/radiate_card.png) |

</details>

<details>
<summary><b>gurdy</b> · HURDY-GURDY — A hurdy-gurdy</summary>

Guide: [`17f_gurdy.md`](docs/manual/17f_gurdy.md) · display files: [`gurdy.map.txt`](display/info/gurdy.map.txt), [`gurdy.help.txt`](display/info/gurdy.help.txt)

**about** (top of the card): A Csound hurdy-gurdy. The drone synth's mechanical ancestor: a rosined wheel bows the drone strings continuously while you play a melody on top. Speed is the crank: stop it, turn it steadily, or speed it up. Bursts on the crank, or gates into Reset, make the trompette's buzzing bridge (the "dog") bark in rhythm.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **THE KEY, 1V/oct** | The key: the bourdon. The click = C2. The mouche sits a fifth up (an octave in minor), the trompette an octave up |  |
| main | Speed | **THE CRANK** | The crank. Fully anticlockwise: stopped (silent). Noon: a steady turn. Clockwise: faster, louder, brighter. The wheel has a little inertia, and a quick turn up makes the dog bark |  |
| main | Start | **MELODY NOTE** | + CV: The melody note: two octaves of the mode's scale, from an octave above the key. Patch a sequencer into Start's jack to play tunes |  |
| main | Size | **BOW PRESSURE** | Bow pressure (rosin): smooth → scratchy |  |
| main | Density | **DRONES** | Drones: melody alone → the full drone |  |
| main | Overlap | **SYMPATHETIC STRINGS** | Sympathetic strings: a halo that rings along, and on after the wheel stops |  |
| main | Window | **BODY** | The body: small and bright → large and warm |  |
| main | Blend | **dry &lt;-&gt; gurdy** | Dry input ↔ gurdy (it loads fully clockwise) |  |
| main | Record | **DOG ON** | The dog buzzes all the time | LED: on = buzzing |
| main | File | **MODE** | Mode: major → mixolydian → dorian (fifth drones) → minor (octave drones). The scale and the drones change together | **modes:** major · mixolydian · dorian · minor |
| main | Source | **MELODY** | The melody string on. At load: the drones alone | LED: on = melody |
| main | Reset | **STROKE** | A crank stroke: the dog barks. Patch a clock for a rhythm |  |
| main | Freeze | **HOLD NOTE** | Hold the melody note: Start and its CV are ignored until released | LED: on = held |
| alt | Speed | **Input gain** | The Nebulae's input gain |  |
| alt | Start | **Stereo width** | Stereo width (bourdon left, mouche right, melody centre) | default: wide-ish |
| alt | Size | **Wheel irregularity** | Wheel irregularity: a once-per-turn wobble | default: a little |
| alt | Density | **Melody glide** | Melody glide (none → slides) | default: a little |
| alt | Overlap | **How hard a crank surge must...** | How hard a crank surge must be to make the dog bark | default: middle |
| alt | Window | **Reverb size** | Reverb size | default: medium |
| alt | Blend | **Reverb amount** | Reverb amount | default: a little |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![gurdy: the knob page](docs/img/display/gurdy_knobs.png) | ![gurdy: the quick-reference card](docs/img/display/gurdy_card.png) |

</details>

<details>
<summary><b>plates</b> · LYRA-8 — An eight-voice drone you touch into life</summary>

Guide: [`17g_plates.md`](docs/manual/17g_plates.md) · display files: [`plates.map.txt`](display/info/plates.map.txt), [`plates.help.txt`](display/info/plates.help.txt)

**about** (top of the card): A Csound drone of eight voices in four pairs. Three buttons are touch plates: hold one (or send it a gate) and its pair swells in, let go and it fades. Density (Hold) keeps every voice droning on its own. The pairs modulate each other (FM) on Window, a "hyper LFO" of two square waves shakes them on Speed, and there's a delay that can run away and a distortion on Blend.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **NOTE, 1V/oct** | The lowest pair's note (click = C2) |  |
| main | Speed | **HYPER LFO** | Hyper LFO. Between the clicks: none. Past them two square LFOs gate the FM and shake the pitch, faster towards the ends. Anticlockwise their edges are rounded |  |
| main | Start | **PAIR TUNING** | The pairs' tuning: all on the note fully anticlockwise, fifths apart a little past noon (0.58), octaves fully clockwise |  |
| main | Size | **SHARP** | Sharp: sine → square-ish (more overtones) |  |
| main | Density | **HOLD** | Hold: the level every voice drones at without being touched. Fully anticlockwise: silent until you touch |  |
| main | Overlap | **DELAY** | Delay: echoes, then feedback; near the top it runs away into self-oscillation |  |
| main | Window | **FM** | FM: each pair modulates the next (the fourth modulates the first). Growl → splinter → chaos |  |
| main | Blend | **DISTORTION** | Distortion: clean → driven |  |
| main | Record | **PAIR 1** | Touch pair 1: it sounds while held, or while a gate is high | LED: on while touched<br>small print: hold |
| main | File | **LFO LOGIC** | The LFO logic: A OR B → A AND B → A + B | **modes:** A OR B · A AND B · A + B |
| main | Source | **PAIR 4** | Pair 4 on/off: a pair that drones by itself | LED: on = on<br>small print: on/off |
| main | Reset | **PAIR 2** | Touch pair 2 | LED: on while touched<br>small print: hold |
| main | Freeze | **PAIR 3** | Touch pair 3 | LED: on while touched<br>small print: hold |
| alt | Speed | **Input gain** | The Nebulae's input gain |  |
| alt | Start | **Delay time** | Delay time (30 ms .. 1.2 s; right = 1.5 × left) | default: ~0.2 s |
| alt | Size | **Detune within each pair** | Detune within each pair (beating, up to 40 cents) | default: 10 cents |
| alt | Density | **Swell time** | Swell time (30 ms .. 2.5 s in, twice that out) | default: ~0.3 s |
| alt | Overlap | **The LFO on the delay time** | The LFO on the delay time (wobbling echoes) | default: a little |
| alt | Window | **LFO B's speed against A** | LFO B's speed against A (0.5× .. 4×) | default: ~1.5× |
| alt | Blend | **The input** | The input, into the delay and distortion | default: off |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![plates: the knob page](docs/img/display/plates_knobs.png) | ![plates: the quick-reference card](docs/img/display/plates_card.png) |

</details>

<details>
<summary><b>veil</b> · VHIKK X — A drone voice with fourteen algorithms in two banks</summary>

Guide: [`17h_veil.md`](docs/manual/17h_veil.md) · display files: [`veil.map.txt`](display/info/veil.map.txt), [`veil.help.txt`](display/info/veil.help.txt)

**about** (top of the card): A Csound drone voice and effect. Fourteen algorithms in two banks (on File) share the same four timbre knobs: Start = overtones; Size = formant; Density = spread; Window = cross-mod.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **NOTE, 1V/oct** | The note (click = C2) |  |
| main | Speed | **MOTION** | Motion. Between the two clicks: none. Past either click the four timbre knobs drift on their own, faster towards the ends |  |
| main | Start | **OVERTONES** | Overtones: the timbre scan |  |
| main | Size | **FORMANT** | Formant: dark/large → bright/small |  |
| main | Density | **SPREAD** | Spread: a single line → a wide, beating swarm |  |
| main | Overlap | **SPACE** | Space: a diffuse stereo reverb that blurs into the drone |  |
| main | Window | **CROSS-MOD** | Cross-mod |  |
| main | Blend | **dry &lt;-&gt; veil** | Dry input ↔ veil (it loads fully clockwise) |  |
| main | Record | **SHIMMER** | Shimmer: the space feeds back an octave up | LED: on = shimmer |
| main | File | **ALGORITHM** | A tap: the next algorithm in this bank (bank 1 has six, bank 2 eight); the old one fades out / held: 1 second: the other bank, on the algorithm you left it on | **modes:** Swarm · Choir · Overtone stack · FM pair · Ring · Resonant noise · Chord · Partials · Phase scan · Drive · Comb swarm · Grains · Dispersor · Metal<br>small print: hold: BANK |
| main | Source | **INPUT** | Process the input instead of the oscillators: waveshaping, formant, chorus and ring modulation on the same four knobs, then the space | LED: on = input |
| main | Reset | **RANDOMISE** | Randomise: the four timbre settings jump to somewhere nearby, gliding there over a second or two |  |
| main | Freeze | **HOLD** | Hold: the motion and the glide stop exactly where they are | LED: on = held |
| alt | Speed | **Input gain** | The Nebulae's input gain |  |
| alt | Start | **Stereo width** | Stereo width | default: medium |
| alt | Size | **Motion depth** | Motion depth | default: medium |
| alt | Density | **Randomise range** | Randomise range (small nudges → big jumps) | default: medium |
| alt | Overlap | **Shimmer amount** | Shimmer amount | default: medium |
| alt | Window | **Space size** | Space size | default: large-ish |
| alt | Blend | **Output level** | Output level (±12 dB) | default: 0 dB |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![veil: the knob page](docs/img/display/veil_knobs.png) | ![veil: the quick-reference card](docs/img/display/veil_card.png) |

</details>

<details>
<summary><b>register</b> · MONOS — Shift-register noise</summary>

Guide: [`17i_register.md`](docs/manual/17i_register.md) · display files: [`register.map.txt`](display/info/register.map.txt), [`register.help.txt`](display/info/register.help.txt)

**about** (top of the card): A Csound noise instrument: a shift register (a row of bits that shifts along at every clock tick, feeding back on itself) clocked by Pitch, through a resonant low-pass filter. Fast, it's hiss or a pitched buzz. Slowed down, it steps out rhythms and almost-melodies. Freeze locks whatever pattern it's playing into a loop. Let the register move the filter (Source) and the noise turns into sequenced sweeps.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **CLOCK, 1V/oct** | The clock. Its range is on File: noise (the click = 4186 Hz), tone (÷16, the click = 262 Hz), pattern (÷256, the click = 16 Hz) |  |
| main | Speed | **MOTION** | Motion. Between the two clicks: none. Clockwise past the click the clock and cutoff wander smoothly; anticlockwise they jump in steps. Faster towards the ends |  |
| main | Start | **LENGTH** | Length: 2 to 24 bits. Short registers repeat quickly (a pitched buzz in the noise and tone ranges); long ones are noise |  |
| main | Size | **CUTOFF** | Filter cutoff: 40 Hz to 16 kHz |  |
| main | Density | **DIVIDE** | Divide: the raw bits → ÷2 → ÷4 → ÷8 (lower, chunkier, more rhythmic) | **modes:** raw bits · ÷2 · ÷4 · ÷8 |
| main | Overlap | **CHANCE** | Chance: fully anticlockwise the register plays its own repeating sequence; clockwise, bits flip at random until it's fully random |  |
| main | Window | **RESONANCE** | Resonance, up to a whistle |  |
| main | Blend | **dry &lt;-&gt; register** | Dry input ↔ register (it loads fully clockwise) |  |
| main | Record | **STEREO** | Stereo: the right channel gets its own register | LED: on = stereo |
| main | File | **RANGE** | Clock range: noise → tone → pattern (three go round) | **modes:** noise · tone · pattern |
| main | Source | **STEP FILTER** | The register steps the filter cutoff too: sequenced sweeps. alt Start = how far | LED: on = stepping |
| main | Reset | **EXT CLOCK** | External clock: each gate steps the register once. Pitch's clock takes over 2 s after the last gate |  |
| main | Freeze | **LOCK** | Lock: no new bits; the register just turns, so its current pattern loops (Start sets the loop's length) | LED: on = locked |
| alt | Speed | **Input gain** | The Nebulae's input gain |  |
| alt | Start | **How far Source steps the...** | How far Source steps the cutoff (up to ±2 octaves) | default: ±1 octave |
| alt | Size | **Drive into the filter** | Drive into the filter | default: a little |
| alt | Window | **Motion depth** | Motion depth | default: medium |
| alt | Blend | **Output level** | Output level (±12 dB) | default: 0 dB |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![register: the knob page](docs/img/display/register_knobs.png) | ![register: the quick-reference card](docs/img/display/register_card.png) |

</details>

<details>
<summary><b>hex</b> · STREGA — A tonic spilled into a time/filter experiment</summary>

Guide: [`17ia_hex.md`](docs/manual/17ia_hex.md) · display files: [`hex.map.txt`](display/info/hex.map.txt), [`hex.help.txt`](display/info/hex.help.txt)

**about** (top of the card): A Csound drone instrument. A triangle "tonic" and its subharmonics (the tones) pour into a time/filter experiment: a clocked delay that grows grainy and noisy as it slows, with a filter and an absorber in its loop. An agitation wave shakes the filter, and touches route the experiment back into itself.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **TONIC, 1V/oct** | The tonic: the tones' pitch (the click = C3) |  |
| main | Speed | **AGITATION** | Agitation. Between the clicks: none. Past them a rise-and-fall wave, from one a minute up to audio rate, moving the Filter. Clockwise it rises slowly and falls fast; anticlockwise the opposite |  |
| main | Start | **TONES** | Tones: triangle → + a subharmonic an octave down → + another (a twelfth down) → folded → sharp | **modes:** triangle · + an octave sub · + a twelfth sub · folded · sharp |
| main | Size | **TIME** | Time: the rate the tones drip into the filter. Clockwise = short and clean (a pitched comb); anticlockwise = long, slow and grainy, with an avalanche of noise round 9 o'clock |  |
| main | Density | **DECAY** | Decay: the experiment's iterations, from a handful to infinity |  |
| main | Overlap | **ABSORB** | Absorb: a high-pass on every pass |  |
| main | Window | **FILTER** | Filter: a low-pass on every pass of the experiment |  |
| main | Blend | **TONES &lt;-&gt; EXPERIMENT** | The tones as they are ↔ the experiment |  |
| main | Record | **INTERFERENCE** | Interference: while held, the experiment bends the tonic's pitch | LED: on while held<br>small print: hold |
| main | File | **HOLD** | Hold: the experiment rings for ever and takes nothing new; press again to release |  |
| main | Source | **INPUT IN** | Your input pours into the experiment too | LED: on = input |
| main | Reset | **RESTART AGIT.** | Restart the agitation wave |  |
| main | Freeze | **ACTIVATE** | Activate: while held (or while a gate is high) the tones pour into the experiment | LED: on while held<br>small print: hold |
| alt | Pitch | **Time modulation** | Time modulation: the subharmonics wobble Time | default: a little |
| alt | Speed | **Input gain** | The Nebulae's input gain |  |
| alt | Start | **Activation constant** | Activation constant: how much the tones always pour in, untouched | default: half |
| alt | Size | **Activation interference** | Activation interference: the experiment's own level lets more in (it plays itself) | default: off |
| alt | Density | **Tonic interference** | Tonic interference: the experiment always bends the tonic | default: off |
| alt | Overlap | **How far the agitation moves...** | How far the agitation moves the Filter | default: some |
| alt | Window | **Reverb size** | Reverb size | default: medium |
| alt | Blend | **Reverb amount** | Reverb amount (a stereo reverb after) | default: a little |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![hex: the knob page](docs/img/display/hex_knobs.png) | ![hex: the quick-reference card](docs/img/display/hex_card.png) |

</details>

<details>
<summary><b>cauldron</b> · BRUXA — Your sound poured into a time/filter experiment</summary>

Guide: [`17ib_cauldron.md`](docs/manual/17ib_cauldron.md) · display files: [`cauldron.map.txt`](display/info/cauldron.map.txt), [`cauldron.help.txt`](display/info/cauldron.help.txt)

**about** (top of the card): A Csound effect. Your input drips into the same time/filter experiment as hex: a clocked delay that grows grainy and noisy as it slows, with a filter and an absorber in its loop. Its own activity can be patched back into it, on the buttons, for wow and flutter, noise, and wind.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **TIME, 1V/oct** | Time. 20 ms at the click; with Decay up the experiment rings at 1 / Time, so you can play it from a sequencer (50 Hz at the click, tested to 0.4 %). Slower = longer, grainier, noisier |  |
| main | Speed | **TIME MODULATION** | Time modulation. Between the clicks: none. Clockwise a smooth wow; anticlockwise a random flutter |  |
| main | Start | **INPUT LEVEL** | Input level into the experiment (×0.25 to ×4, unity at noon; it saturates) |  |
| main | Size | **SELF-PATCH DEPTH** | How deep the self-patches on Record, Source and Reset go |  |
| main | Density | **DECAY** | Decay: a handful of repeats to infinity |  |
| main | Overlap | **ABSORB** | Absorb: a high-pass on every pass |  |
| main | Window | **FILTER** | Filter: a low-pass on every pass |  |
| main | Blend | **DRY &lt;-&gt; EXPERIMENT** | Dry ↔ the experiment |  |
| main | Record | **WOW&FLUTTER** | Wow & Flutter: the experiment's activity stretches Time | LED: on = on |
| main | File | **TIME RANGE** | Time range: short (0.9 ms to 0.45 s) ↔ long (×8, to 3.6 s) |  |
| main | Source | **NOISE** | Noise: its interference shakes Absorb | LED: on = on |
| main | Reset | **WIND & WAVE** | Wind & Wave: its interference pours back into the input, and its activity opens the Filter | LED: on = on |
| main | Freeze | **HOLD** | Hold: it rings for ever and takes nothing new | LED: on = held |
| alt | Speed | **Input gain** | The Nebulae's input gain |  |
| alt | Window | **Reverb size** | Reverb size | default: medium |
| alt | Blend | **Reverb amount** | Reverb amount (a stereo reverb after) | default: a little |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![cauldron: the knob page](docs/img/display/cauldron_knobs.png) | ![cauldron: the quick-reference card](docs/img/display/cauldron_card.png) |

</details>

<details>
<summary><b>quartet</b> · ELMYRA 2 — Four wavetable voices, eleven programs, a runaway delay</summary>

Guide: [`17ic_quartet.md`](docs/manual/17ic_quartet.md) · display files: [`quartet.map.txt`](display/info/quartet.map.txt), [`quartet.help.txt`](display/info/quartet.help.txt)

**about** (top of the card): A Csound drone of four wavetable voices. Three buttons play voices like touch pads, and the fourth voice drones on Source. Each voice is reshaped by one of eleven programs on File. Then the mix is saturated, filtered by a ladder filter, sent through a delay whose feedback goes past 100 %, and bitten by a destructive distortion.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **NOTE, 1V/oct** | The lowest voice (the click = C2) |  |
| main | Speed | **LFO on CUTOFF** | LFO on the cutoff. Between the clicks: none. Clockwise a sine, anticlockwise sample & hold, faster towards the ends |  |
| main | Start | **TUNING** | Tuning: how far apart the four voices sit (voice n is n × Start × 12 semitones up), unquantised, so microtonal. alt Start past noon rounds to semitones |  |
| main | Size | **WAVE** | Wave: the position in the wavetable (sine → triangle → saw → square → pulse → formant → bell → buzz) | **modes:** sine · triangle · saw · square · pulse · formant · bell · buzz |
| main | Density | **MOD** | Mod: the amount of the program on File |  |
| main | Overlap | **FEEDBACK** | Delay feedback: 100 % at noon, more beyond (it runs away, held by a soft limiter) |  |
| main | Window | **CUTOFF** | Cutoff of the ladder low-pass (alt Pitch = resonance) |  |
| main | Blend | **BITE** | Bite: drive that grows over the whole turn, a fold joining past 2 o'clock, and a filter that closes as it bites harder. The loudness stays put and the deep bass stays clean (fully anticlockwise = clean) |  |
| main | Record | **VOICE 1** | Touch voice 1: it sounds while held or while a gate is high | LED: on while touched<br>small print: hold |
| main | File | **PROGRAM** | The program: a press steps on to the next (eleven go round); hold 1 s = back to the first (unison) | **modes:** Unison · Sub-oscillators · Chord · Waveshaper · Saturation · Bitmangler · Sample-rate reduction · Noise · DJ filter · Dual wave · Hard sync |
| main | Source | **VOICE 4** | Voice 4 drones | LED: on = droning<br>small print: drone |
| main | Reset | **VOICE 2** | Touch voice 2 | LED: on while touched<br>small print: hold |
| main | Freeze | **VOICE 3** | Touch voice 3 | LED: on while touched<br>small print: hold |
| alt | Pitch | **Filter resonance** | Filter resonance | default: a little |
| alt | Speed | **Input gain** | The Nebulae's input gain |  |
| alt | Start | **Past noon** | Past noon: the tuning rounds to semitones | default: off (microtonal) |
| alt | Size | **Delay mix** | Delay mix | default: about a third |
| alt | Density | **Envelope** | Envelope: attack and release, short → long | default: short |
| alt | Overlap | **Delay time** | Delay time (10 ms to 1.6 s) | default: ~0.25 s |
| alt | Window | **Reverb size** | Reverb size | default: medium |
| alt | Blend | **Reverb amount** | Reverb amount (a stereo reverb after) | default: a little |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![quartet: the knob page](docs/img/display/quartet_knobs.png) | ![quartet: the quick-reference card](docs/img/display/quartet_card.png) |

</details>

<details>
<summary><b>somnus</b> · ONEIROI — Oscillators and a looper through filter, resonator, echo, ambience</summary>

Guide: [`17id_somnus.md`](docs/manual/17id_somnus.md) · display files: [`somnus.map.txt`](display/info/somnus.map.txt), [`somnus.help.txt`](display/info/somnus.help.txt)

**about** (top of the card): A stereo Csound ambient machine. Four sources (a sine, a supersaw, a wavetable read from the loop, and a 5-second looper) run through four effects in a row: filter, resonator, echo and ambience. A randomiser throws the settings somewhere new, and you can undo it.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **OSCILLATORS, 1V/oct** | The oscillators (the click = C3) |  |
| main | Speed | **LOOP VARISPEED** | The loop's varispeed: stopped at noon; the clicks = normal speed backwards / forwards; the ends = 2× |  |
| main | Start | **LOOP START** | Where the loop starts in the 5 s buffer |  |
| main | Size | **LOOP LENGTH** | The loop's length: from 7.6 ms (a tiny loop is an oscillator, C3 at 1×) to the whole 5 s |  |
| main | Density | **FILTER** | Filter cutoff (File = mode; alt Density = resonance) |  |
| main | Overlap | **ECHO** | Echo: two taps (left at T, right at 1.5 T); more = wetter with more repeats (alt Overlap = time) |  |
| main | Window | **RESONATOR** | Resonator: three tuned resonances (root, fifth, octave; alt Pitch = tune); more = wetter and longer |  |
| main | Blend | **SOURCE** | Source: sine → supersaw → wavetable read from the loop → the loop itself | **modes:** sine · supersaw · wavetable · the loop itself |
| main | Record | **RECORD** | Record into the loop: your input, layered over what's there (alt Size = how much of the old stays). With alt Record on, it records the output instead | LED: on = recording |
| main | File | **FILTER MODE** | Filter mode: low-pass → band-pass → high-pass → comb | **modes:** low-pass · band-pass · high-pass · comb |
| main | Source | **INPUT IN** | Your input straight into the effects too | LED: on = input |
| main | Reset | **RANDOMISE** | Randomise: the source, loop start and length, filter, resonator, echo and detune jump somewhere new, gliding there |  |
| main | Freeze | **UNDO** | Undo the last randomise (it glides back exactly) |  |
| alt | Pitch | **Resonator tune** | Resonator tune (40 to 700 Hz) | default: ~125 Hz |
| alt | Speed | **Input gain** | The Nebulae's input gain |  |
| alt | Start | **Supersaw detune / the...** | Supersaw detune / the wavetable's place in the loop | default: some |
| alt | Size | **Sound on sound** | Sound on sound: how much of the old loop stays when you record | default: most |
| alt | Density | **Filter resonance** | Filter resonance | default: a little |
| alt | Overlap | **Echo time** | Echo time (50 ms to 1.5 s) | default: ~0.28 s |
| alt | Window | **Ambience spacetime** | Ambience spacetime: small and dark → vast and bright | default: large-ish |
| alt | Blend | **Ambience amount** | Ambience amount | default: some |
| alt | Record | **Record the output instead...** | Record the output instead of the input | default: off |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![somnus: the knob page](docs/img/display/somnus_knobs.png) | ![somnus: the quick-reference card](docs/img/display/somnus_card.png) |

</details>

<details>
<summary><b>avalanche</b> · TABOR — Four oscillators that charge, fire and kick each other into rhythms</summary>

Guide: [`17ie_avalanche.md`](docs/manual/17ie_avalanche.md) · display files: [`avalanche.map.txt`](display/info/avalanche.map.txt), [`avalanche.help.txt`](display/info/avalanche.help.txt)

**about** (top of the card): A Csound rhythm-and-tone generator. Four relaxation oscillators each charge towards their supply and fire, with a sharp discharge, when they cross a threshold. Each firing kicks the others it's tied to, so the rhythms push and pull, lock and slip. The fourth oscillator is a slow shutter that interrupts (or filters) the other three. Starve the supply and they stutter, then stop. Close to firing they crackle and sizzle, as real avalanche circuits do. A fuzz smooths it all into tone, and a stereo reverb follows.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **OSC1's RATE, 1V/oct** | OSC1's rate, the fundamental: the click = 4 Hz in the rhythm range, C3 in the tone range (File) |  |
| main | Speed | **STARVE** | Starve: full power at noon. Turning either way lowers the supply towards the threshold, so the oscillators slow, stutter, then fall silent |  |
| main | Start | **OSC1's CROSS-MOD** | OSC1's cross-mod: how hard OSC2 and OSC3 kick it back when they fire |  |
| main | Size | **OSC2's CROSS-MOD** | OSC2's cross-mod: how hard OSC1 kicks it |  |
| main | Density | **OSC2's RATE** | OSC2's rate, from a quarter to four times OSC1's |  |
| main | Overlap | **SHUTTER depth** | The shutter's depth: how much it interrupts the sound (or, with Record, how far it closes the filter) |  |
| main | Window | **SHUTTER rate** | OSC4's rate, the shutter: 0.2 to 20 Hz |  |
| main | Blend | **NM** | NM, the raw oscillators (ramps and spikes) ↔ ZZ, fuzzed and smoothed |  |
| main | Record | **SHUTTER FILTERS** | The shutter filters instead of interrupting (latching) | LED: on = filtering |
| main | File | **RANGE** | Range: rhythm ↔ tone | small print: rhy/tone |
| main | Source | **INPUT STARVES** | Your input starves it (latching): the louder you play, the less power it has | LED: on = your input starves it |
| main | Reset | **KICK** | Kick: every oscillator fires at once | LED: flashes |
| main | Freeze | **STEADY** | Steady (latching): the components' jitter stops, so the pattern settles into a repeating cycle | LED: on = steady |
| alt | Speed | **Input gain** | The Nebulae's input gain |  |
| alt | Start | **OSC3's rate** | OSC3's rate (a multiple of OSC1's) | default: a little faster than OSC1 |
| alt | Size | **OSC3's cross-mod** | OSC3's cross-mod: how hard OSC1 and OSC2 kick it | default: some |
| alt | Overlap | **Hash** | Hash: the crackle and sizzle as each oscillator nears firing, how sharp each firing is, and a hiss after it. Barely starved (Speed just off noon), the oscillators hover there, crackling and firing erratically | default: a little |
| alt | Window | **Reverb size** | Reverb size | default: medium |
| alt | Blend | **Reverb amount** | Reverb amount (a stereo reverb after) | default: a little |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![avalanche: the knob page](docs/img/display/avalanche_knobs.png) | ![avalanche: the quick-reference card](docs/img/display/avalanche_card.png) |

</details>

<details>
<summary><b>lattice</b> · PLEXIPHON — A network of delays, from reverb to multi-tap echo</summary>

Guide: [`17if_lattice.md`](docs/manual/17if_lattice.md) · display files: [`lattice.map.txt`](display/info/lattice.map.txt), [`lattice.help.txt`](display/info/lattice.help.txt)

**about** (top of the card): A Csound stereo effect. Eight delay paths are tied together into a network. With Plexus low, all eight are entangled and you hear a dense reverb; turned up, they come apart into two separate paths with extra taps, a multi-tap echo. Between the two lie rooms, combs, smeared echoes and metallic resonances. There are no modes: every control moves smoothly through the whole range.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **SIZE** | Size: the time between paths, 5 ms to 1.4 s (120 ms at the click). A room's size with Plexus low, an echo's repeat with it high. It glides |  |
| main | Speed | **COUPLE** | Couple: left and right apart (dual mono) → fully interlaced |  |
| main | Start | **PLEXUS** | Plexus: all eight paths entangled (reverb) → two apart, with taps (multi-tap echo) |  |
| main | Size | **not used** | Not used |  |
| main | Density | **DIFFUSE** | Diffuse: sharp ↔ softened (the input blurred into early reflections before the network) |  |
| main | Overlap | **DECAY** | Decay: the feedback, up to super-infinite at the top (it grows, held by a soft limiter) |  |
| main | Window | **COLOR** | Color: darker below 1 o'clock, brighter above, more with every pass |  |
| main | Blend | **MIX** | Mix: live ↔ the network |  |
| main | Record | **Not used** | Not used |  |
| main | File | **SKEW** | Skew, three settings in turn: off → inverse (Plexus, Size and Color pushed apart, left against right) → tandem (pushed the same way) | **modes:** off · inverse · tandem<br>small print: off/inv/ tandem |
| main | Source | **HOLD** | Hold (latching): the Decay goes to infinity and nothing new goes in | LED: on = holding |
| main | Reset | **CLEAR** | Clear: the network empties | LED: flashes<br>small print: empty |
| main | Freeze | **SEND** | Send (momentary): while held, or while a gate is high, nothing new goes in; the network rings on | LED: on while held<br>small print: held: nothing new goes in |
| alt | Speed | **Input gain** | The Nebulae's input gain |  |
| alt | Start | **Input level into the network** | Input level into the network (unity at three quarters) | default: unity |
| alt | Size | **Skew amount** | Skew amount (how far File's skew pushes the sides apart) | default: a little |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![lattice: the knob page](docs/img/display/lattice_knobs.png) | ![lattice: the quick-reference card](docs/img/display/lattice_card.png) |

</details>

<details>
<summary><b>horizon</b> · DARK MATTER — A feedback loop you play into</summary>

Guide: [`17ig_horizon.md`](docs/manual/17ig_horizon.md) · display files: [`horizon.map.txt`](display/info/horizon.map.txt), [`horizon.help.txt`](display/info/horizon.help.txt)

**about** (top of the card): A Csound feedback effect. Your input is driven into a loop. The loop's own output comes round again through bass and treble boosts and an overdrive. Below about 2 o'clock on Feedback it colours and lengthens what you play; above, it rings by itself at the loop's pitch, and your playing pushes it about. Your input's dynamics can open the loop or duck it. A stereo reverb follows.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **the loop's PITCH** | The loop's pitch (its delay): C4 at the click, C1 to C6. Where it rings by itself, this is the note |  |
| main | Speed | **WOBBLE** | Wobble: the loop's pitch moves. None between the clicks; clockwise a smooth wow, anticlockwise random, faster further out |  |
| main | Start | **DRIVE** | Drive: your input's level into the loop, −6 to +30 dB, soft-clipped |  |
| main | Size | **BASS boost** | Bass boost in the loop (0 to +18 dB, below 180 Hz), with overdrive: it rumbles |  |
| main | Density | **TREBLE boost** | Treble boost in the loop (0 to +18 dB, above 3.5 kHz), with overdrive: it screams higher |  |
| main | Overlap | **DYNAMICS** | Dynamics, bipolar, off at noon. Clockwise, your playing opens the loop (silence shuts it). Anticlockwise, your playing ducks it, so it screams in the gaps |  |
| main | Window | **FEEDBACK** | Feedback: how much goes round again. It rings by itself from about 2 o'clock |  |
| main | Blend | **X-FADE** | X-fade: the clean signal ↔ the loop |  |
| main | Record | **CLEAN** | The clean signal (latching): before the drive (off) or after it (on) | LED: on = after<br>small print: pre/post |
| main | File | **VCA** | The VCA: in the loop (Dynamics works the feedback), or out (Dynamics works the output level instead) | small print: in/out |
| main | Source | **POLARITY** | Polarity (latching): the loop's feedback inverted, so it rings an octave down, hollow (odd harmonics) | LED: on = inverted<br>small print: inverted |
| main | Reset | **ENVELOPE** | The envelope's decay (latching): slow (off) or fast (on) | LED: on = fast<br>small print: slow/fast |
| main | Freeze | **HYPER** | Hyper (latching): +12 dB more drive and a second, harder clip | LED: on = hyper<br>small print: drive |
| alt | Speed | **Input gain** | The Nebulae's input gain |  |
| alt | Window | **Reverb size** | Reverb size | default: medium |
| alt | Blend | **Reverb amount** | Reverb amount (a stereo reverb after) | default: a little |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![horizon: the knob page](docs/img/display/horizon_knobs.png) | ![horizon: the quick-reference card](docs/img/display/horizon_card.png) |

</details>

<details>
<summary><b>prism</b> · SMR — Six resonant filters on a scale, rotating</summary>

Guide: [`17ih_prism.md`](docs/manual/17ih_prism.md) · display files: [`prism.map.txt`](display/info/prism.map.txt), [`prism.help.txt`](display/info/prism.help.txt)

**about** (top of the card): A Csound stereo resonator. Your input rings six resonant filters, each tuned to a note of a scale. The odd bands go left, the even ones right. Rotate them and the notes move round the filters, crossing from side to side. Each filter morphs to its new note by crossfading to a twin already tuned there, quickly or slowly. There are 11 scales, from chromatic to slendro and a drum's inharmonic modes.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **TRANSPOSE** | Transpose: the scale's root (C3 at the click) |  |
| main | Speed | **AUTO-ROTATE** | Auto-rotate: none between the clicks; clockwise rotates up, anticlockwise down, faster further out |  |
| main | Start | **SPREAD** | Spread: how many scale steps apart the bands are, 1 to 4 |  |
| main | Size | **Q** | Q: wide and breathy → narrow, ringing, singing |  |
| main | Density | **MORPH** | Morph: how long a filter takes to move to its new note, 5 ms to 4 s |  |
| main | Overlap | **TILT** | Tilt: louder lows (anticlockwise) ↔ louder highs (clockwise), flat at noon |  |
| main | Window | **FREQ NUDGE** | Freq nudge: the odd bands go up and the even bands down, to 5 semitones (none at noon) |  |
| main | Blend | **MIX** | Mix: dry ↔ the filters |  |
| main | Record | **SCALE ROTATION** | Scale rotation (latching). Off: the six notes rotate round the bands, so the chord stays and its notes swap sides. On: every band steps along the scale, so the chord climbs, wrapping at the top | LED: on = scale rotation |
| main | File | **SCALE** | Scale, eleven in turn: chromatic, major, minor, pentatonic, whole tone, harmonic series, raga Bhairav, 17-TET, slendro, Bohlen-Pierce, membrane (a drum's modes), then round again | **modes:** chromatic · major · minor · pentatonic · whole tone · harmonic series · raga Bhairav · 17-TET · slendro · Bohlen-Pierce · membrane<br>small print: 11 |
| main | Source | **LOCK** | Lock (latching): the odd bands (left) hold their notes while the even ones rotate on | LED: on = locked<br>small print: odds |
| main | Reset | **ROTATE UP** | Rotate up one step | LED: flashes |
| main | Freeze | **ROTATE DOWN** | Rotate down one step | LED: flashes |
| alt | Speed | **Input gain** | The Nebulae's input gain |  |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![prism: the knob page](docs/img/display/prism_knobs.png) | ![prism: the quick-reference card](docs/img/display/prism_card.png) |

</details>

<details>
<summary><b>tangle</b> · BENJOLIN — Two oscillators tangled through a shift register</summary>

Guide: [`17ii_tangle.md`](docs/manual/17ii_tangle.md) · display files: [`tangle.map.txt`](display/info/tangle.map.txt), [`tangle.help.txt`](display/info/tangle.help.txt)

**about** (top of the card): A Csound chaos synth. Two triangle oscillators are compared to make a pulse wave (PWM). The second oscillator clocks a shift register that samples the first. Three of the register's bits make a stepped voltage that pushes both oscillators and the filter around. That loop is what makes it wander between tones, rhythms and chaos. Freeze locks the register into a repeating pattern. Size sets how many steps the pattern has. The gate output plays the register's bits as a rhythm.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **OSC1, 1V/oct** | OSC1, the tone (the click = C3, 130.8 Hz) |  |
| main | Speed | **OSC2** | OSC2, the register's clock: 0.1 Hz (slow rhythms) to 4 kHz (buzzing chaos) |  |
| main | Start | **REG -&gt; OSC1** | How far the register's stepped voltage moves OSC1 (up to ±2.5 octaves round its note) |  |
| main | Size | **LENGTH** | Register length: 3 to 16 steps. With Freeze on it's the length of the loop |  |
| main | Density | **REG -&gt; OSC2** | How far the register moves OSC2, its own clock: the more, the more chaotic |  |
| main | Overlap | **RESONANCE** | Resonance. It self-oscillates (a sine at the cutoff) near the top |  |
| main | Window | **CUTOFF** | Filter cutoff: 30 Hz to 16 kHz |  |
| main | Blend | **REG -&gt; FILTER** | How far the register steps the filter cutoff (up to ±3 octaves): sequenced filter sweeps |  |
| main | Record | **INPUT** | Your input feeds the register: the left input's polarity replaces OSC1 as the bit it samples. The register then turns your audio into patterns | LED: on = input |
| main | File | **MODE** | Output mode: a press = the next one; held 1 s = back to Classic. It starts in Classic every time | **modes:** Classic · Stereo · Dual · Digital · External |
| main | Source | **XOR** | XOR feedback: each new bit is OSC1's bit XOR the bit leaving the register (on), or OSC1's bit alone (off). Off follows OSC1 more plainly; on tangles it more | LED: on = XOR |
| main | Reset | **EXT CLOCK** | External clock: each gate steps the register instead of OSC2. OSC2 takes over again 2 s after the last gate |  |
| main | Freeze | **LOCK** | Loop lock: the register feeds its own bits back in, so the current pattern repeats every Size steps | LED: on = locked |
| alt | Pitch | **OSC1 fine tune** | OSC1 fine tune, up to +1 semitone | default: in tune |
| alt | Speed | **Input gain** | The Nebulae's input gain |  |
| alt | Start | **Filter response** | Filter response: low-pass → band-pass → high-pass (Classic and External) | **modes:** low-pass · band-pass · high-pass<br>default: low-pass |
| alt | Size | **Stereo spread** | Stereo spread: the right filter's cutoff ±1 octave | default: none (middle) |
| alt | Density | **Drive into the filter** | Drive into the filter | default: a little |
| alt | Overlap | **Chaos** | Chaos: random flipped bits (ignored while locked) | default: none |
| alt | Window | **OSC2 moves the cutoff** | OSC2 moves the cutoff (filter FM) | default: none |
| alt | Blend | **Output level** | Output level (±12 dB) | default: 0 dB |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![tangle: the knob page](docs/img/display/tangle_knobs.png) | ![tangle: the quick-reference card](docs/img/display/tangle_card.png) |

</details>

<details>
<summary><b>expanse</b> · ERBE-VERB — A reverb from a coffin to the heavens</summary>

Guide: [`17ij_expanse.md`](docs/manual/17ij_expanse.md) · display files: [`expanse.map.txt`](display/info/expanse.map.txt), [`expanse.help.txt`](display/info/expanse.help.txt)

**about** (top of the card): A Csound stereo reverb. One knob takes the space from a tiny box to an impossibly large hall, and moving it bends what's already ringing. Decay goes past infinity. The modulation moves from chorus through randomly shifting walls to shimmer. The reverb can also play backwards, follow a clock, and rein itself in.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **TILT** | Tilt, the last stage. At the click it's flat. Left: lows up to +12 dB, highs down to −24 dB (thick, thunderous). Right: lows down, highs up to +24 dB (thin, bright) |  |
| main | Speed | **SPEED of the modulation** | Speed of that modulation, 0.01 to 256 Hz. The left click is about 0.5 Hz, the right about 6 Hz. At the top it reaches audio rate: metallic tones |  |
| main | Start | **PRE-DELAY 7 .. 500 ms** | Pre-delay: 7 to 500 ms before the reverb starts, separate from Size. Sweeping it bends the pitch. In reverse, it sets the length of each reversed piece |  |
| main | Size | **SIZE** | The space: a coffin at the left, a room at noon, a plate past 1 o'clock, a hall around 3, the heavens at the right. It glides: turning it while the reverb rings bends the pitch of what's in it | **modes:** coffin · room · plate · hall · heavens |
| main | Density | **DECAY** | Decay: how much each reflection gives back, 0 to 120 %. Around five-sixths it rings on; above that it grows until a soft limiter holds it |  |
| main | Overlap | **DEPTH** | Depth of the modulation. Noon: none. Left: a multiphase chorus, from a gentle shimmer of detune to doppler swirls. Right: the walls move at random, grainy near the top. The last tenth: shimmer (pitch-shifted reflections, an octave up unless you change it) |  |
| main | Window | **ABSORB** | Absorb. The first third adds diffusion: separate echoes blur into a smooth wash. Past that it adds damping: darker and shorter, like rugs and people in the room |  |
| main | Blend | **MIX** | Mix: dry ↔ wet |  |
| main | Record | **REVERSE** | Reverse on/off: the reverb is fed from the pre-delay played backwards, in pieces as long as the pre-delay | LED: on = reverse<br>small print: on/off |
| main | File | **CLEAR** | Clear: the reverb empties at once |  |
| main | Source | **REIN** | Rein on/off: when the reverb gets loud, its own level pulls Decay down and darkens it. Useful at high Decay | LED: on = rein<br>small print: on/off |
| main | Reset | **TEMPO** | Tempo. Send a clock (or tap twice): Start then picks ratios of the beat (×12 at the left, one beat at noon, ÷12 at the right) and Speed picks multiples of it. With no pulse for 2.5 beats it's free again | LED: flashes<br>small print: clock |
| main | Freeze | **INFINITE** | Infinite (momentary): while held, or while a gate is high, nothing is lost and the sound keeps coming in. Let go and it wanes back to the Decay setting | LED: on while held<br>small print: held |
| alt | Start | **Input level** | Input level (unity at three quarters, drive above) | default: unity |
| alt | Size | **Stereo width** | Stereo width: mono at the left, normal at noon, extra wide at the right | default: normal |
| alt | Density | **Rein strength** | Rein strength | default: half |
| alt | Overlap | **Shimmer interval** | Shimmer interval, six steps: −12, +5, +7, +12, +19, +24 semitones | **modes:** −12 · +5 · +7 · +12 · +19 · +24 semitones<br>default: +12 |
| alt | Window | **Low cut inside the reverb** | Low cut inside the reverb (stops a long or infinite tail from booming) | default: off |
| alt | Blend | **Pulse threshold** | Pulse threshold, −60 to −10 dB | default: −30 dB |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![expanse: the knob page](docs/img/display/expanse_knobs.png) | ![expanse: the quick-reference card](docs/img/display/expanse_card.png) |

</details>

<details>
<summary><b>drip</b> · BIOMIMICRY — An organic percussive ecosystem</summary>

Guide: [`17ik_drip.md`](docs/manual/17ik_drip.md) · display files: [`drip.map.txt`](display/info/drip.map.txt), [`drip.help.txt`](display/info/drip.help.txt)

**about** (top of the card): A Csound generative percussion instrument. Eight small objects live together, each with its own size, place, pace and temper. An ecosystem decides when they sound: rain filling buckets, leaking taps, bouncing stones, a contagious flock, a chorus of frogs, passing weather. A material decides what they sound like: water, wood, stone, glass or metal, made from resonant modes struck by contact pulses, noise and real recorded drips. Order draws the whole ecosystem towards a rhythm, from independent and irregular, through rhythms that form and dissolve, to a repeating pattern locked to a clock. You set the conditions; the rhythm grows on its own.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **ROOT** | The root: C4 at the click. Every object is tuned from it |  |
| main | Speed | **RATE** | The pace of the ecosystem, and the tempo of its rhythmic reference (100 BPM at noon, 12.5 to 800 across the knob). With a clock on Reset it picks a ratio of the clock instead: ÷8, ÷6, ÷4, ÷3, ÷2, ×2/3, ×3/4, ×1 at noon, ×4/3, ×3/2, ×2, ×3, ×4, ×6, ×8 (the right-hand click = ×3/2, the left = ×2/3) |  |
| main | Start | **SPREAD** | Spread: how far apart the objects are tuned, up the scale chosen with alt Start. Fully left = all on the root; right = across three octaves |  |
| main | Size | **DECAY** | How long things ring (about ×0.2 to ×6 of the material's own decay) |  |
| main | Density | **POPULATION** | Population: 1 to 8 objects, joining from the centre of the stereo field outwards, fading in and out |  |
| main | Overlap | **ORDER** | Order. Left: each object goes its own way, irregularly. Towards noon: coincidences, then rhythms that emerge and dissolve. Towards the right: strong rhythm with a little life left. Fully right: a repeating, clock-related pattern (not everyone on the beat: each object has its own place in the bar) |  |
| main | Window | **MATERIAL** | Material: water, wood, stone, glass, metal, morphing between them. It changes the resonances themselves (how many, where, how long, how hard the strike), not a tone control | **modes:** Water · Wood · Stone / ceramic · Glass · Metal |
| main | Blend | **SPACE** | The space: dry on the left, a room around noon, a hall on the right |  |
| main | Record | **SPOOK** | Spook: a disturbance, different for each ecosystem. Keep holding it (or a long gate) and it keeps going; let go and the ecosystem recovers on its own. While looping, a spook re-rolls part of the loop | LED: on while held<br>small print: held |
| main | File | **ECOSYSTEM** | Next ecosystem. Hold 1 s = back to Rain | **modes:** Rain · Tap · Bounce · Contagion · Chorus · Weather<br>small print: 6 |
| main | Source | **EARS** | Ears on/off: the input stirs or hushes the ecosystem. Off at load. The Nebulae's input gain (alt Speed) is the sensitivity | LED: on = ears<br>small print: on/off |
| main | Reset | **CLOCK** | A clock: the rhythmic reference follows it (Speed picks the ratio). Two taps set a tempo; a single tap puts the beat where you tapped. When the clock stops, the tempo glides back to Speed's and the rhythm loosens, then re-forms | LED: flashes<br>small print: or tap |
| main | Freeze | **LOOP** | Loop: the last bar of events (with a clock: one bar of the clock; free: about two seconds) repeats through the live synth, so Material, Size, Pitch and Space still play it. Press again and the ecosystem carries on from where it was, with no rush of catching up | LED: on = looping<br>small print: on/off |
| alt | Pitch | **Fine tune** | Fine tune, up to +1 semitone | default: in tune |
| alt | Start | **Scale for the spread** | Scale for the spread, eight zones: pentatonic, octaves + fifths, major, minor, harmonic series, just intonation, membrane (a drum's own modes), free (unquantised) | **modes:** pentatonic · octaves + fifths · major · minor · harmonic series · just intonation · membrane · free<br>default: pentatonic |
| alt | Size | **Damping** | Damping: the high resonances shorter and quieter, like a hand on the object | default: off |
| alt | Density | **Variation from strike to...** | Variation from strike to strike (loudness, a little pitch, place). Zero = every object exactly in tune | default: a little |
| alt | Overlap | **Coupling between the objects** | Coupling between the objects (splashes, knocks, contagion, the chorus's pull), separate from Order | default: about a third |
| alt | Window | **Pulse mode** | Pulse mode | **modes:** every event · the first object · loud impacts only · coincidences · thinned · the reference beat itself<br>default: every event |
| alt | Blend | **Stereo width** | Stereo width (never mono) | default: wide |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![drip: the knob page](docs/img/display/drip_knobs.png) | ![drip: the quick-reference card](docs/img/display/drip_card.png) |

</details>

<details>
<summary><b>contour</b> · STRANGE-R — Melodic contours from correlation and deviation, captured, steered, varied and re-harmonised; three tracks, six voices, a waveform at the top</summary>

Guide: [`17il_contour.md`](docs/manual/17il_contour.md) · display files: [`contour.map.txt`](display/info/contour.map.txt), [`contour.help.txt`](display/info/contour.help.txt)

**about** (top of the card): A Csound generative melody instrument. Instead of notes, you set the character of the melodic movement: how much one step follows the last (Rho) and how far it goes (Delta). The instrument draws a contour from that, and only then fits it to a scale. Because the movement is remembered before it becomes notes, a phrase you capture keeps its shape through any scale, root, range or harmony. You can loop it, steer it, let it vary, write the variations in, and always go back to the original. Three tracks can play at once, on six voices, and at the top of Speed the contour stops being a melody and becomes a waveform.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **ROOT** | The root: C4 at the click for track A (B an octave below, C an octave above). Everything is tuned from it |  |
| main | Speed | **TEMPO / clock ratio** | Tempo: eighths at 100 BPM at noon, from about one step every two seconds (left) to 16 a second. Fully left stops it: then each Reset press is one step. With a clock on Reset it picks a ratio instead: ÷8, ÷6, ÷4, ÷3, ÷2, ×2/3, ×3/4, one step per pulse at noon, ×4/3, ×3/2, ×2, ×3, ×4, ×6, ×8. The top end (the last tenth) is the oscillator |  |
| main | Start | **RHO** | Rho, correlation: how much each movement follows the one before. Left: the line zigzags, every step turning back. Noon: each step goes its own way. Right: runs that keep going up or down, longer and longer. It doesn't change how big the steps are / Do nothing until you move them (about 3 % of their travel). Then they steer the loop's playhead with the same kind of walk: Start = direction (left: back and forth; right: straight on), Size = jumps (left: step by step; right: skipping about). Unlock and they're Rho and Delta again |  |
| main | Size | **DELTA** | Delta, deviation: how far each step moves. Fully left: one note, still. Then neighbouring notes, expressive intervals, big leaps, and fully right sample-and-hold: any note in the range, anywhere |  |
| main | Density | **NOTES** | How many steps sound: none on the left, every one at 6/7 of the way. Each step keeps its own dice, so turning Density reveals or hides the same steps; a rest still moves the phrase on. The last part adds ratchets (quick repeats) |  |
| main | Overlap | **EVOLUTION** | Evolution. Playing free: a slow chaotic drift (tens of seconds) nudges Rho, Delta, Density and the timbre, so the music moves between calm and restless on its own. Locked: how much the loop varies |  |
| main | Window | **VOICE** | The voice, six zones: Pluck (a plucked string), Mallet (marimba to wooden bar), Bell (glass to metal), Reed (a held, breathy reed), West (FM through a wavefolder and a low-pass gate), Wave (each note's waveform is the phrase itself). Inside each zone: darker on the left, brighter or harder on the right. A ringing note keeps its voice | **modes:** Pluck · Mallet · Bell · Reed · West · Wave |
| main | Blend | **ENSEMBLE** | Ensemble. Left: track A alone. Turning right fades in B (an octave down, half speed: a counter-line), then C (an octave up, quarter speed, sparse, on the next voice along). Tracks that are faded out keep walking, so they come in mid-phrase |  |
| main | Record | **WRITE** | Write. Off: Overlap's variations are only played: the loop itself never changes. On: they're written into the loop, so it evolves pass by pass | LED: on = writing<br>small print: on/off |
| main | File | **RESTORE** | Press: restore every track's loop to exactly what was captured. Hold 1 s: every playhead back to step 1 (tracks realign) | small print: hold:1 |
| main | Source | **INPUT** | Input on/off: the audio input, sampled at each step, becomes the contour (slow signals, LFOs, envelopes and swells work best). Rho then offsets it and Delta adds wander. Freeze captures it like any other phrase | LED: on = input<br>small print: on/off |
| main | Reset | **CLOCK** | A clock: the steps follow it (Speed picks the ratio). Two taps set a tempo; one tap puts the step where you tapped. When the clock stops, the tempo glides back to Speed's. Speed fully left: each press is one step | LED: flashes<br>small print: or tap |
| main | Freeze | **LOCK** | Lock. Every track captures what it just played (its last phrase, of the length on alt Overlap) and loops it, exactly. Press again and the tracks walk on from where their loops were, with no jump | LED: on = locked<br>small print: on/off |
| alt | Pitch | **Fine tune** | Fine tune, up to +1 semitone | default: in tune |
| alt | Start | **Scale** | Scale, 13 zones: major, minor, dorian, mixolydian, lydian, phrygian, harmonic minor, major pentatonic, minor pentatonic, whole tone, diminished, chromatic, unquantised (microtonal) | **modes:** major · minor · dorian · mixolydian · lydian · phrygian · harmonic minor · major pentatonic · minor pentatonic · whole tone · diminished · chromatic · unquantised<br>default: major |
| alt | Size | **Range** | Range: how wide the contour can go, 6 to 48 semitones. On a locked loop it widens or narrows the intervals | default: two octaves |
| alt | Density | **Note length** | Note length, from staccato to two steps. Above about 4/5: legato, so Reed, West and Wave tie and glide from note to note | default: half a step |
| alt | Overlap | **Phrase length** | Phrase length, 9 zones. Track A: 4, 5, 7, 8, 12, 16, 24, 32, 64 steps; B and C have their own lengths alongside (7 / 5 / 16 by default), so the loops cross over each other | **modes:** 4 · 5 · 7 · 8 · 12 · 16 · 24 · 32 · 64 steps<br>default: 7 |
| alt | Window | **Harmony** | Harmony | **modes:** Weighting · Modal · Fifths · Neo-Riemannian<br>default: a little weighting |
| alt | Blend | **Space** | Space: dry to a room, and the tracks spread wider | default: a small room |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![contour: the knob page](docs/img/display/contour_knobs.png) | ![contour: the quick-reference card](docs/img/display/contour_card.png) |

</details>

<details>
<summary><b>flutter</b> · WING PINGER — Two resonant filters that ping each other</summary>

Guide: [`17im_flutter.md`](docs/manual/17im_flutter.md) · display files: [`flutter.map.txt`](display/info/flutter.map.txt), [`flutter.help.txt`](display/info/flutter.help.txt)

**about** (top of the card): A Csound instrument with no oscillator. Its two voices are resonant filters, set ringing by narrow pulses ("pings"), like struck bells or plucked strings. Each filter's ringing is counted by a comparator, and every so many cycles it sends out a new ping: to itself, to the other filter, or to both. That ping makes another ring, which is counted in turn. Rhythm, melody and timbre all come out of the two coupled resonators: a small turn of a ring time or a pitch changes the pattern. Left hand = filter A, right hand = filter B.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **ROOT** | The root: C4 at the click. Both filters are tuned from it |  |
| main | Speed | **DIVISION** | Division: how many cycles of a filter's own ringing it counts before it pings. Left: 1024 cycles (slow, sparse); noon: 32; right: every cycle (a buzzing drone). So a higher filter pings faster, and the two filters' rates keep their pitch ratio |  |
| main | Start | **A RING** | A ring: how long filter A rings after a ping, from a short tick (0.04 s) to a long bell (20 s) over most of the knob; the last part makes it sing on its own (self-oscillation). The ring lasts the same time at any pitch |  |
| main | Size | **B RING** | B ring (as Start, for filter B) |  |
| main | Density | **A PITCH** | A pitch: ±3 octaves round the root, on the scale's notes (alt Blend) unless the scale is raw |  |
| main | Overlap | **B PITCH** | B pitch (as Density, for filter B) |  |
| main | Window | **CROSS-FM** | Cross-FM: each filter's output bends the other's pitch, from a slight wobble to chirps, metallic sidebands and noise. The mode sets how far it can go |  |
| main | Blend | **STEP** | Step: how far each filter's register pattern moves its pitch, up to two octaves (on the scale's notes) |  |
| main | Record | **LOCK** | Lock: both registers turn as 8-step loops, so the pitch pattern repeats while everything else still plays | LED: on = locked<br>small print: on/off |
| main | File | **MODE** | Next mode. Held 1 s: hush: both filters stop at once and everything stays quiet until the next ping | **modes:** PING · DUET · PATTERN · SWARM<br>small print: hold: hush |
| main | Source | **INPUT** | Input: the left input feeds filter A, the right feeds B. Anything you send in pings them, trips their comparators and drives the whole system | LED: on = input<br>small print: on/off |
| main | Reset | **PING A** | Ping filter A | LED: flashes<br>small print: or gate |
| main | Freeze | **PING B** | Ping filter B | LED: flashes<br>small print: or gate |
| alt | Pitch | **Fine tune** | Fine tune, up to +1 semitone | default: in tune |
| alt | Speed | **The Nebulae's own input gain** | The Nebulae's own input gain (for Source) |  |
| alt | Start | **Ping strength out of A** | Ping strength out of A: light (a ping can cancel a ring as easily as feed it) to heavy (every ping restarts the ring, and it saturates) | default: light-medium |
| alt | Size | **Ping strength out of B** | Ping strength out of B | default: light-medium |
| alt | Density | **Comparator sensitivity** | Comparator sensitivity: left = deaf (only loud rings count), right = it hears the faintest ring (longer counting) | default: a little past noon |
| alt | Overlap | **Pulse source** | Pulse source, six zones: A's pings, B's pings, both, coincidences (A and B within 10 ms), register (a new 1 in A's register), A's pings ÷ 4 | **modes:** A's pings · B's pings · both · coincidences · register · A's pings ÷ 4<br>default: A's pings |
| alt | Window | **Cross-FM balance** | Cross-FM balance: left = only B bends A, noon = both, right = only A bends B | default: both |
| alt | Blend | **Scale** | Scale, six zones: raw (free), chromatic, pentatonic, major, minor, just | **modes:** raw · chromatic · pentatonic · major · minor · just<br>default: pentatonic |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![flutter: the knob page](docs/img/display/flutter_knobs.png) | ![flutter: the quick-reference card](docs/img/display/flutter_card.png) |

</details>

<details>
<summary><b>mimic</b> · PHRASE RECORDER — Records a phrase from Pitch, loops or retriggers it, and reshapes it with contour's tools</summary>

Guide: [`17ip_mimic.md`](docs/manual/17ip_mimic.md) · display files: [`mimic.map.txt`](display/info/mimic.map.txt), [`mimic.help.txt`](display/info/mimic.help.txt)

**about** (top of the card): A Csound phrase recorder. Press Record, play a line on the Pitch jack (a sequencer, an LFO, a keyboard's CV) or turn the Pitch encoder, and press Record again: what you played, as long as you played it, becomes a phrase. mimic cuts it into notes where the pitch comes to rest, keeps each note's own timing, and plays it back on contour's voices: looping, or once per trigger. Then the same controls as contour reshape it: the playhead walks it, passes vary, a scale or harmony re-reads it, its intervals stretch, Pitch transposes it. The take itself is never changed, and the previous take is always one press away.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **INPUT, then TRANSPOSE** | While Record is lit: the input (the jack and the encoder together). Afterwards: transposes the phrase, from where Pitch was when the take ended (a sequencer still patched in keeps transposing it) |  |
| main | Speed | **RATE** | Playback rate: half speed on the left, as played at noon, double on the right. With a clock on Reset the take is locked to it, and Speed picks a ratio instead (÷8 … ×8, ×1 at noon). It is also the walker's tempo (Source) |  |
| main | Start | **RHO** | Rho: the playhead's direction. It does nothing until you move it (about 3 % of its travel) after a take; then left = back and forth, right = straight on |  |
| main | Size | **DELTA** | Delta: the playhead's jumps (also only once moved): left = note by note, right = skipping about |  |
| main | Density | **NOTES** | Which notes sound. Each note keeps its own die, so the same notes drop out as you turn it down; the top adds quick repeats |  |
| main | Overlap | **VARY** | Variation, pass by pass: some passes play reversed, rotated or upside down, some notes move. It never changes the take: turn it back and the phrase is exactly as you played it |  |
| main | Window | **VOICE** | The voice: Pluck, Mallet, Bell, Reed, West, Wave (contour's), darker to brighter inside each | **modes:** Pluck · Mallet · Bell · Reed · West · Wave |
| main | Blend | **SPACE** | The space: dry to a room |  |
| main | Record | **REC** | Press to start recording, press again to stop. With a clock on Reset both snap to the nearest pulse, so the take is a whole number of beats. If a take is looping, the new one starts at its next top (play along, then let go). A recording stops itself at 60 s | LED: on = recording<br>small print: on/off |
| main | File | **UNDO** | Press: undo: swap to the previous take (and back). Hold 1 s: clear: silence (and a press brings the cleared take back) | small print: hold: clear |
| main | Source | **WALKER** | Walker: lit = Record captures contour's walker instead of Pitch, a note per beat of Speed's tempo (or of the clock); while it records, Start and Size are its Rho and Delta | LED: on = walker<br>small print: on/off |
| main | Reset | **RESTART** | Restart from the top. A steady clock (three pulses in step) locks the take: it restarts every N pulses, N = its length in beats, and stretches with the tempo. Any other pulse (a lone trigger, a pause first) restarts it at once | LED: flashes<br>small print: or clock |
| main | Freeze | **LOOP** | Loop: lit = the take loops; off = it plays once per Reset (or once per its length of a clock), then waits | LED: on = looping<br>small print: on/off |
| alt | Pitch | **Fine tune** | Fine tune, up to +1 semitone | default: in tune |
| alt | Start | **Scale** | Scale, 13 zones: major, minor, dorian, mixolydian, lydian, phrygian, harmonic minor, major pentatonic, minor pentatonic, whole tone, diminished, chromatic, unquantised (exactly as played) | **modes:** major · minor · dorian · mixolydian · lydian · phrygian · harmonic minor · major pentatonic · minor pentatonic · whole tone · diminished · chromatic · unquantised<br>default: unquantised |
| alt | Size | **Interval stretch** | Interval stretch: ½× (left) to 2× (right) round the first note | default: as played |
| alt | Density | **Note length** | Note length, as a share of each note's own length (legato above about 4/5: Reed, West and Wave tie) | default: about half |
| alt | Overlap | **Trim** | Trim: play only the first part of the take, down to one note (the take is kept whole) | default: all of it |
| alt | Window | **Harmony** | Harmony (as contour: weighting, then modal / fifths / Neo-Riemannian moves at each top) | default: a little weighting |
| alt | Blend | **Pulse** | Pulse: notes / the take's top / both | default: notes |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![mimic: the knob page](docs/img/display/mimic_knobs.png) | ![mimic: the quick-reference card](docs/img/display/mimic_card.png) |

</details>

<details>
<summary><b>tabla</b> · TABLA — A tabla that keeps taal</summary>

Guide: [`17iq_tabla.md`](docs/manual/17iq_tabla.md) · display files: [`tabla.map.txt`](display/info/tabla.map.txt), [`tabla.help.txt`](display/info/tabla.help.txt)

**about** (top of the card): A Csound tabla player. It plays the theka (the standard pattern) of six taals, clocked by your rack or on its own tempo, and improvises around it: fills at two, three or four strokes a beat, and a tihai, a phrase played three times whose last stroke lands exactly on sam (beat 1). The drums are synthesised: a dayan (the right, tuned drum) whose harmonic overtones come from its black syahi, and a bayan (the left, bass drum) that swoops when the heel presses it. Tune the dayan to your Sa and it sits with tanpura.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **SA, 1V/oct** | The dayan's Sa (the click = C#3). The bayan follows at half the interval. Patch the same CV as tanpura to keep them together |  |
| main | Speed | **TEMPO** | Tempo when nothing is patched into Reset: 40 to 240 beats a minute (about 98 at the centre) |  |
| main | Start | **VARIATION** | Variation: anticlockwise the plain theka; clockwise fills on more and more beats (sam and the beat before it are never filled) |  |
| main | Size | **BAYAN BEND** | Bayan bend (gamak): the bass swoops up and back after its open strokes, none → deep |  |
| main | Density | **LAYA of fills** | Laya of the fills: 2 strokes a beat (dugun) → 3 (tigun) → 4 (chaugun) | **modes:** dugun · tigun · chaugun |
| main | Overlap | **RING** | Ring: open and ringing → dry and choked |  |
| main | Window | **STROKE** | Stroke: soft fingertips → hard, bright strokes |  |
| main | Blend | **ROOM** | Room: dry → a hall |  |
| main | Record | **TIHAI** | Tihai: a phrase three times, its last stroke on the next sam. Pressed too late in the cycle, it lands on the sam after |  |
| main | File | **TAAL** | The next taal, from the next sam: teental (16), jhaptaal (10), rupak (7), ektaal (12), keherwa (8), dadra (6), then round | **modes:** teental (16) · jhaptaal (10) · rupak (7) · ektaal (12) · keherwa (8) · dadra (6) |
| main | Source | **TO SAM** | To sam: free-running, the cycle starts again now; with a clock, the next pulse is sam |  |
| main | Reset | **CLOCK** | Clock: one pulse = one beat (matra). The tabla subdivides inside the beat. No clock = its own tempo; a pause, then a clock = it starts at sam |  |
| main | Freeze | **HOLD** | Hold: the same cycle repeats exactly, fills and all. Unlit, it improvises new fills every cycle | LED: on = held |
| alt | Start | **Sam accent** | Sam accent: how much beat 1 stands out | default: a little |
| alt | Size | **Bayan level** | Bayan level | default: normal |
| alt | Density | **Swing** | Swing: the off-beats lag, lilting | default: straight |
| alt | Overlap | **Humanise** | Humanise: looser timing and touch | default: tight |
| alt | Window | **Stereo** | Stereo: dayan right, bayan left → mono | default: spread |
| alt | Blend | **Your input mixed in** | Your input mixed in (a tanpura, a drone, a voice) | default: none |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![tabla: the knob page](docs/img/display/tabla_knobs.png) | ![tabla: the quick-reference card](docs/img/display/tabla_card.png) |

</details>

<details>
<summary><b>mutual</b> · LYRA-8 FX — Two delay lines that feed, colour and bend each other at audio rate</summary>

Guide: [`17ir_mutual.md`](docs/manual/17ir_mutual.md) · display files: [`mutual.map.txt`](display/info/mutual.map.txt), [`mutual.help.txt`](display/info/mutual.help.txt)

**about** (top of the card): A Csound instrument that is both an effect and a sound source. Two delay lines, A (left) and B (right), feed back into themselves and into each other. Their own sound bends their delay times at audio rate, so they wobble, sing, tear and lock together like a physical system rather than an echo unit. Play an input into it, or strike it, breathe noise into it, and let the network ring on its own. Short times give plucked and struck strings, metallic resonances and hollow tubes; long times give degraded tape echoes and unstable chorus; past unity it sustains, evolves and goes wild.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **TUNE** | Tune: both times together. An octave up halves both, so a ringing line plays the note. The click = the times as Start and Size set them |  |
| main | Speed | **COUPLING** | Coupling between the lines. Off between the clicks (each line on its own). Clockwise, in phase: more of each goes into the other, and fully clockwise the two become one loop through both lines. Anticlockwise, the same with one direction inverted: hollow, an octave down, odd harmonics. Coupling only moves energy between the lines: it never adds any |  |
| main | Start | **TIME A** | Time A, the left line: 1 ms to 2 s. Moving it glides like tape, so the echoes and rings bend |  |
| main | Size | **TIME B** | Time B, the right line: 1 ms to 2 s. Two different times give two different resonances, one per side |  |
| main | Density | **FEEDBACK** | Feedback: echoes that die away; then (past about 1 o'clock) long, slowly decaying resonances; past about 3 o'clock the network sustains by itself, quietly at first and louder as you turn; at the top it is driven hard into its own saturation: nonlinear and unstable |  |
| main | Overlap | **INSTABILITY** | Instability: how far each line's own sound bends the delay times, from a slight shimmer of pitch to chaos. Which sound bends which time is set by Record and Source |  |
| main | Window | **TEXTURE** | Texture of the loop. Noon = clean. Anticlockwise the band narrows each pass (tape, bucket-brigade: darker, thinner); clockwise digital grit (the sample rate falls, then the bits) |  |
| main | Blend | **DRIVE** | Drive: a distortion in parallel after the network, blended in over the first quarter, then harder. Its level is matched, so it adds harmonics, not loudness |  |
| main | Record | **SELF** | Self: each line's sound bends its own time | **modes:** Wander: neither lit · Self: Record lit · Cross: Source lit · Mutual: both lit<br>LED: on = self |
| main | File | **CLEAR** | A tap = Clear: silent at once, the lines start afresh (a strike right after rings normally). Held = Damp: the rings die away while you hold it, like a hand on strings; let go and they carry on |  |
| main | Source | **CROSS** | Cross: each line's sound bends the other's time. With Record lit too = Mutual (both). With neither lit, Instability is a slow random drift instead (Wander: tape wow, chorus) | LED: on = cross |
| main | Reset | **EXCITE** | Excite: a strike into both lines, an impulse or a noise burst (alt Start chooses) |  |
| main | Freeze | **BREATH** | Breath: a continuous low noise feeds both lines (alt Density sets its level), so the network never quite rests | LED: on = breath |
| alt | Speed | **Input gain** | The Nebulae's input gain |  |
| alt | Start | **Strike** | Strike: at the bottom a one-sample impulse (a pluck, a struck bar); turning up, noise bursts that last longer (1 to 300 ms) and get darker | default: a short burst |
| alt | Size | **Stereo** | Stereo: A left and B right, kept apart (an input on the left stays on the left) → blended to the middle. Works on the inputs and the outputs | default: mostly apart |
| alt | Density | **Breath level** | Breath level (−80 to −20 dB) | default: about −60 dB |
| alt | Overlap | **Mod tone** | Mod tone: how fast a bend may move. Low = a smooth sway; high = raw audio rate (sidebands, tearing) | default: middle |
| alt | Window | **Drive shape** | Drive shape: soft → hard clip → asymmetric (adds even harmonics) | default: soft |
| alt | Blend | **Mix** | Mix: dry ↔ wet, equal power | default: half |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![mutual: the knob page](docs/img/display/mutual_knobs.png) | ![mutual: the quick-reference card](docs/img/display/mutual_card.png) |

</details>

<details>
<summary><b>observatory</b> · NO-INPUT MIXER — Two no-input-mixer feedback loops that ring, sing, chase each other and pump; your input excites, ducks, recolours and jolts them; strike it, breathe into it, or put another module in its loop</summary>

Guide: [`17is_observatory.md`](docs/manual/17is_observatory.md) · display files: [`observatory.map.txt`](display/info/observatory.map.txt), [`observatory.help.txt`](display/info/observatory.help.txt)

**about** (top of the card): A Csound instrument where feedback is the sound. Two loops, A (left) and B (right), are built like the channels of a no-input mixer: a gain, three resonant EQ peaks and a saturation, each one fed back into itself and into the other. Below the threshold they ring when something hits them: plinks, metallic rings, long whistles. Past it they sing by themselves, and coupled together they chase each other, swell and trade places. Your input can excite them, duck them, bend their colour or knock them into a new state; a compressor inside each loop can make them pump and stutter. Use it as an effect, or as a sound source with nothing patched.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **COLOUR** | Colour: the frequency of both loops' main EQ peak (loop B sits an interval above, alt Size). A loop that sings sings at this note: in tune with 1 V/oct while Tension is fully anticlockwise and Coupling is off. Click = C5 |  |
| main | Speed | **COUPLING** | Coupling. Off between the clicks: two independent loops. Turned either way, each loop sends to the other (as a mixer's aux sends), their sounds cross-modulate (sum and difference tones, radio-like interference), and their levels push each other: one leads and the other lives off it, so the pair swells, chases and trades places by itself. Clockwise A leads; anticlockwise B leads and the cross-feed is inverted (it partly cancels, so near the threshold it can calm them) |  |
| main | Start | **TENSION** | Tension: the delay inside each loop, from a couple of samples to 25 ms. A little bends the note down; more splits it into comb modes, and the loop hops between them (and its two side peaks) suddenly rather than gliding |  |
| main | Size | **RESONANCE** | Resonance: how sharp the peaks are. Anticlockwise the loops are broad (your input comes through wide and hissy, and a singing loop picks its own frequency); clockwise they are narrow: clean whistles, plinks and long rings at Colour |  |
| main | Density | **ENERGY** | Energy: the feedback. A strike gives a short plink at the bottom, rings longer and longer up to about 2 o'clock, then the loops sustain by themselves, louder and harder as you turn; at the top they are driven wild |  |
| main | Overlap | **DYNAMICS** | Dynamics, bipolar, off at noon. Clockwise your input feeds the loops (playing pushes them over the edge, silence lets them die); anticlockwise it suppresses them (they sing in the gaps). What else your input does is set by Response (alt Overlap) |  |
| main | Window | **DRIVE** | Drive: the channel's gain into its saturation (0 to +24 dB). More Drive also brings the self-oscillation in earlier (as a mixer's gain does), so Energy's "2 o'clock" is with Drive low |  |
| main | Blend | **MIX** | Mix: your input ↔ the loops, equal power |  |
| main | Record | **LOCK** | Lock: the input follower, the compressors and Coupling's level-pushing all hold where they are, so a pocket you found stays put while you play | LED: on = locked |
| main | File | **CLEAR** | A tap = Clear: silent at once, the loops start afresh. Held = Damp: the rings die away while you hold it; let go and they come back |  |
| main | Source | **INSERT** | Insert: Out R becomes a send from loop B and In R its return, replacing B's own feedback, so another module becomes part of loop B (Energy sets how hard it is driven). In L still feeds both loops; Out L carries the mix, mono. Hold Source = the alt layer (holding doesn't toggle) | LED: on = insert |
| main | Reset | **EXCITE** | Excite: a strike into both loops. alt Start chooses it: a click (a plink) or a longer, darker noise burst. With Energy low it rings and dies; near or past the threshold it can start a sustained, evolving state |  |
| main | Freeze | **BREATH** | Breath: a continuous low noise feeds both loops (alt Density sets its level), so with Energy past the threshold it plays with nothing patched | LED: on = breath |
| alt | Pitch | **Detune** | Detune: loop B up to 100 cents above its interval: slow beating → roughness | default: 0 |
| alt | Speed | **Input gain** | The Nebulae's input gain |  |
| alt | Start | **Strike** | Strike: at the bottom a click (a plink); turning up, noise bursts that last longer (1 to 300 ms) and get darker (a thump, a swell) | default: a short burst |
| alt | Size | **Spread** | Spread: loop B's interval above A. Unison, fifth, octave, octave + fifth, two octaves (a plateau on each), sliding between them; B's delay follows | default: fifth |
| alt | Density | **Breath level** | Breath level (−80 to −20 dB) | default: about −60 dB |
| alt | Overlap | **Response** | Response: what Dynamics does with your input. Anticlockwise gain only; to noon also the colour (playing bends the rings' pitch, up when Dynamics is clockwise, down anticlockwise); clockwise also jolts: each hit knocks the delay, the colour and the gain, so drums throw the loops into new states | default: noon |
| alt | Window | **Pump** | Pump: the compressor inside each loop. Off at the bottom; low = gentle breathing (a strong loop sits lower); higher, it clamps a loud loop hard and holds until it has died, then lets go: bursts and stutters, at a rate that comes from the loop itself (Energy, Drive, Resonance, Colour) | default: off |
| alt | Blend | **Drive shape** | Drive shape: soft → hard clip → asymmetric (even harmonics) | default: soft |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![observatory: the knob page](docs/img/display/observatory_knobs.png) | ![observatory: the quick-reference card](docs/img/display/observatory_card.png) |

</details>

<details>
<summary><b>tetrad</b> · OSC NETWORK — Four oscillators tuned as ratios of one fundamental and linked by eleven algorithms; from slow related rhythms to complex pitched tones</summary>

Guide: [`17it_tetrad.md`](docs/manual/17it_tetrad.md) · display files: [`tetrad.map.txt`](display/info/tetrad.map.txt), [`tetrad.help.txt`](display/info/tetrad.help.txt)

**about** (top of the card): A Csound instrument: four oscillators, A, B, C and D, each tuned as a ratio of one fundamental and linked by one of eleven algorithms. They can play side by side or modulate one another (FM, ring, sync), pull each other's phases into step, compete for space like animals, be combined as logic, or chatter like birds. Window moves the whole network from a 20-second cycle to a pitched note and keeps its ratios, so the same patch works as a set of related slow rhythms, a fluttering texture, a drone or a complex oscillator. Changing how the oscillators relate matters as much as changing their pitches.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **TRANSPOSE all, 1 V/oct** | Transposes the whole network (the click = no change). An octave up doubles all four, so the ratios stay exact and a sequence plays in tune |  |
| main | Speed | **DRIFT SPEED** | Drift speed: how fast each oscillator's slow random wander moves, from 0.01 to 10 Hz. Nothing drifts until alt Blend is up |  |
| main | Start | **RATIO A** | Ratio A: 1/5 of the fundamental fully anticlockwise, 1:1 at noon (a small rest makes it easy to find), 5x fully clockwise. Logarithmic, so both halves sound alike. Record's mode can snap it to a set of ratios |  |
| main | Size | **RATIO B** | Ratio B, the same way |  |
| main | Density | **RATIO C** | Ratio C, the same way |  |
| main | Overlap | **RATIO D** | Ratio D, the same way |  |
| main | Window | **FUNDAMENTAL 0.05 Hz..1 kHz** | The fundamental, the whole network's speed: 0.05 Hz (one cycle in 20 s) fully anticlockwise to 1 kHz. Below 20 Hz it moves smoothly; above 20 Hz it steps in semitones from C, so the network sits on a note. Moving it never restarts the oscillators |  |
| main | Blend | **COUPLING** | Coupling: how strongly the oscillators act on each other. At the left they are independent; noon is an audible, controlled interaction; the right is strong, feedback and chaos. What it does depends on the algorithm |  |
| main | Record | **MODE** | The next ratio mode, for all four ratios: Free, Harmonic, Rational, Chromatic, then Free again. Loads in Free | **modes:** Free · Harmonic · Rational · Chromatic<br>LED: flashes |
| main | File | **ALGORITHM** | A tap = the next algorithm (a 25 ms dip; the oscillators run on, so their phases carry over). Held 1 s = back to Free, the first one | **modes:** Free · Parallel FM · Cascade · Mutual · Circular · Ring · Sync · Swarm · Predator-prey · Logic · Chirp |
| main | Source | **SCATTER** | Each press scatters the four phases to new random places (Reset's opposite). Its light just changes with each press |  |
| main | Reset | **PHASES** | All four phases to 0: every oscillator starts its cycle together. Clock it for patterns that restart on the beat |  |
| main | Freeze | **HOLD** | The drift holds where it is (the oscillators keep running, slightly detuned as the drift left them). Off: it moves on from there | LED: on = held |
| alt | Speed | **Input gain** | The Nebulae's input gain (no input is used here) |  |
| alt | Start | **Shape of A** | Shape of A: off → sine → triangle → saw → square → narrow pulse, morphing smoothly. Fully anticlockwise A is off: silent, and it no longer acts on the others (only Sync and Pulse still follow its timing). The shape counts when A modulates too | default: sine (9 o'clock) |
| alt | Size | **Shape of B** | Shape of B | default: sine (9 o'clock) |
| alt | Density | **Shape of C** | Shape of C | default: sine (9 o'clock) |
| alt | Overlap | **Shape of D** | Shape of D | default: sine (9 o'clock) |
| alt | Window | **Stereo width** | Stereo width: mono fully anticlockwise → each algorithm's full left/right split | default: wide |
| alt | Blend | **Drift depth** | Drift depth: none (exact ratios) → each oscillator wandering up to about a semitone and a half on its own: beating, instability, organic movement | default: none |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![tetrad: the knob page](docs/img/display/tetrad_knobs.png) | ![tetrad: the quick-reference card](docs/img/display/tetrad_card.png) |

</details>

<details>
<summary><b>granular_plus</b> · GRANULAR LOOPER+ — Qu-Bit's granular looper with a fixed loop time, files chosen with the Window knob or CV, and a clock on Reset that locks the loop to beats and, with File lit, the grains too; works on stock firmware, Pi 3 and Pi 4</summary>

Guide: [`17iu_granular_plus.md`](docs/manual/17iu_granular_plus.md) · display files: [`granular_plus.map.txt`](display/info/granular_plus.map.txt), [`granular_plus.help.txt`](display/info/granular_plus.help.txt)

**about** (top of the card): Qu-Bit's granular looper with three changes. Size is a fixed loop time, so Start scans through the file without changing the loop's length or the pulse out. Window picks the file, from the first to the last, with a knob or CV. A clock into Reset locks the loop to beats, and File puts the grains on the beat. Everything else (the grains, clean playback, recording, Freeze, the alt layer) is the factory instrument's own engine.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **PITCH, 1V/oct** | Pitch of the playback and the grains (the click = original), independent of the speed |  |
| main | Speed | **PLAYHEAD SPEED** | How fast the playhead moves through the file inside each loop. The window is the loop time × the speed: at 2× a 1 s loop reads 2 s of the file. Noon = still: the playhead stays put and it keeps looping and pulsing. The clicks = 1× forwards / backwards, the ends 4×, as on the factory looper |  |
| main | Start | **SCAN** | Where the loop's window sits in the file, from the beginning to the end. The window keeps its length, so turning Start scans through the file. Fully clockwise plays the file's last stretch |  |
| main | Size | **LOOP TIME** | The loop time, from 10 ms to 10 s (curved: noon is about 0.3 s). With a clock on Reset it counts beats instead: 1/16, 1/8, 1/4, 1/2, 1, 2, 3, 4, 6, 8, 12, 16. The loop, and the pulse out, depend on Size and the clock only |  |
| main | Density | **GRAIN RATE** | Grain rate. With File lit, the grains fire on divisions of the beat instead: 1/4, 1/2, 1, 2, 3, 4, 6, 8, 12, 16, 24, 32 per beat (per loop with no clock) |  |
| main | Overlap | **GRAIN SIZE** | Grain size. With File lit, the size follows the grain spacing |  |
| main | Window | **FILE** | The file: the knob (or CV) sweeps from the first file on the stick to the last, in the order they load. A change dips the sound for 8 ms. A slot has a little margin at its edges, so a noisy CV doesn't flicker between two files |  |
| main | Blend | **CLEAN &lt;-&gt; GRAINS** | Files: clean playback ↔ grains. Live input (Source on): clean loop → dry input (noon) → grains |  |
| main | Record | **RECORD** | Live: record the input into the buffer, as on the factory looper (Blend near noon records the input; overdub with Record again) | LED: on = recording |
| main | File | **SYNC** | Sync: lit = the grains fire on divisions of the beat (Density picks the division); with no clock, on divisions of the loop. Unlit = Density is free. A gate into the File jack toggles it too | LED: on = sync<br>small print: lit |
| main | Source | **LIVE IN** | Live input instead of the stick files / File +: Reload the instrument (rescans the stick's files) | LED: on = live |
| main | Reset | **CLOCK / RESTART** | Clock or restart. Two equal intervals in a row (30 ms to 4 s apart) lock the clock: Size then counts beats and the loop starts on the beat. A pulse well off the beat restarts the loop there, and the next clock pulse puts the downbeat back on the clock. With no clock, every Reset restarts the loop, as on the factory looper. If the clock stops, the loop keeps the last tempo / File +: Forget the clock (back to free loop times) and clear the recorded buffer | LED: flashes on each pulse |
| main | Freeze | **FREEZE** | The playhead stops where it is; the loop keeps pulsing and Start still moves the window / File +: Save the buffer to the stick as neb_buffer_N.wav | LED: on = frozen |
| main | Eol | **A pulse** | A pulse (about 27 ms) at every loop start and every restart. Loops shorter than 40 ms hold it low instead |  |
| alt | Pitch | **Random grain pitch** | Random grain pitch |  |
| alt | Speed | **Input gain** | The Nebulae's input gain |  |
| alt | Start | **Random grain position** | Random grain position (scatter, up to the whole file) |  |
| alt | Size | **Stereo spread of the grains** | Stereo spread of the grains |  |
| alt | Density | **Grain timing** | Grain timing: regular → random |  |
| alt | Overlap | **Random grain size** | Random grain size |  |
| alt | Window | **Grain shape** | Grain shape: soft (Gaussian) → … → square-edged, morphing through seven shapes (the factory Window) |  |
| alt | Blend | **Random grain drop-outs** | Random grain drop-outs (the factory alt Window) |  |
| alt | Record | **Overdub keeps the loop's...** | Overdub keeps the loop's length |  |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![granular_plus: the knob page](docs/img/display/granular_plus_knobs.png) | ![granular_plus: the quick-reference card](docs/img/display/granular_plus_card.png) |

</details>

<details>
<summary><b>granular_alpha_plus</b> · GRANULAR LOOPER A+ — Granular Looper Plus with Size as a share of the file</summary>

Guide: [`17iv_granular_alpha_plus.md`](docs/manual/17iv_granular_alpha_plus.md) · display files: [`granular_alpha_plus.map.txt`](display/info/granular_alpha_plus.map.txt), [`granular_alpha_plus.help.txt`](display/info/granular_alpha_plus.help.txt)

**about** (top of the card): Granular Looper Plus, made for the Nebulae user who asked for it, with one idea changed. Size picks a share of the file (fully clockwise = all of it, noon = half) and that piece keeps its length while Start scans it through the file. Speed plays the piece faster or slower without changing its pitch, and the pulse out follows the piece, never Start. Everything else is Plus: Window picks the file, a clock into Reset locks the loop to beats (stretching the piece to fit), File puts the grains on the beat, and the grains, recording, Freeze and the alt layer are the factory instrument's own engine.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **PITCH, 1V/oct** | Pitch of the playback and the grains (the click = original), independent of the speed |  |
| main | Speed | **PIECE SPEED** | How fast the piece plays, pitch unchanged. The clicks = 1×: the loop lasts as long as the piece. 2× plays the same piece in half the time (the pulse twice as fast), ½× in twice the time; anticlockwise of noon plays it backwards; the ends 4×. Noon = still: the playhead stays put and the loop restarts every 16 piece lengths |  |
| main | Start | **SCAN** | Where the piece sits in the file. Fully anticlockwise = the beginning; fully clockwise = the piece ends where the file ends. In between, Start scans the piece through the file. At full Size the piece is the whole file and Start does nothing |  |
| main | Size | **PIECE** | The piece: a share of the file (or of the recorded take). Fully clockwise = the whole file, noon = half, 9 o'clock about a quarter; fully anticlockwise = 10 ms. A 2 s file at noon gives a 1 s piece. The piece keeps that length whatever Start does |  |
| main | Density | **GRAIN RATE** | Grain rate. With File lit, the grains fire on divisions of the beat instead: 1/4, 1/2, 1, 2, 3, 4, 6, 8, 12, 16, 24, 32 per beat (per loop with no clock) |  |
| main | Overlap | **GRAIN SIZE** | Grain size. With File lit, the size follows the grain spacing |  |
| main | Window | **FILE** | The file: the knob (or CV) sweeps from the first file on the stick to the last, in the order they load. A change dips the sound for 8 ms. A slot has a little margin at its edges, so a noisy CV doesn't flicker between two files. A new file brings its own length, so the piece (and the pulse) follow it |  |
| main | Blend | **CLEAN &lt;-&gt; GRAINS** | Files: clean playback ↔ grains. Live input (Source on): clean loop → dry input (noon) → grains |  |
| main | Record | **RECORD** | Live: record the input into the buffer, as on the factory looper (Blend near noon records the input; overdub with Record again). Size is a share of the take | LED: on = recording |
| main | File | **SYNC** | Sync: lit = the grains fire on divisions of the beat (Density picks the division); with no clock, on divisions of the loop. Unlit = Density is free. A gate into the File jack toggles it too | LED: on = sync<br>small print: lit |
| main | Source | **LIVE IN** | Live input instead of the stick files / File +: Reload the instrument (rescans the stick's files) | LED: on = live |
| main | Reset | **CLOCK / RESTART** | Clock or restart. Two equal intervals in a row (30 ms to 4 s apart) lock the clock: the piece then plays over the nearest power-of-two number of beats (1/16, 1/8, 1/4, 1/2, 1, 2, 4, 8 or 16), time-stretched to fit without changing pitch, and the loop starts on the beat. The piece is still exactly what Size and Start chose; Speed and Size only change how many beats it takes. A pulse well off the beat restarts the loop there. With no clock, every Reset restarts the loop. If the clock stops, the loop keeps the last tempo / File +: Forget the clock (back to the piece's own time) and clear the recorded buffer | LED: flashes on each pulse |
| main | Freeze | **FREEZE** | The playhead stops where it is; the loop keeps pulsing and Start still moves the piece / File +: Save the buffer to the stick as neb_buffer_N.wav | LED: on = frozen |
| main | Eol | **A pulse** | A pulse (about 27 ms) at every loop start and every restart. Loops shorter than 40 ms hold it low instead |  |
| alt | Pitch | **Random grain pitch** | Random grain pitch |  |
| alt | Speed | **Input gain** | The Nebulae's input gain |  |
| alt | Start | **Random grain position** | Random grain position (scatter, up to the whole file) |  |
| alt | Size | **Stereo spread of the grains** | Stereo spread of the grains |  |
| alt | Density | **Grain timing** | Grain timing: regular → random |  |
| alt | Overlap | **Random grain size** | Random grain size |  |
| alt | Window | **Grain shape** | Grain shape: soft (Gaussian) → … → square-edged, morphing through seven shapes (the factory Window) |  |
| alt | Blend | **Random grain drop-outs** | Random grain drop-outs (the factory alt Window) |  |
| alt | Record | **Overdub keeps the loop's...** | Overdub keeps the loop's length |  |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![granular_alpha_plus: the knob page](docs/img/display/granular_alpha_plus_knobs.png) | ![granular_alpha_plus: the quick-reference card](docs/img/display/granular_alpha_plus_card.png) |

</details>

<details>
<summary><b>ricochet</b> · FOURSES — Four bounds/bounce oscillators whose bounds are their neighbours</summary>

Guide: [`17in_ricochet.md`](docs/manual/17in_ricochet.md) · display files: [`ricochet.map.txt`](display/info/ricochet.map.txt), [`ricochet.help.txt`](display/info/ricochet.help.txt)

**about** (top of the card): A Csound instrument built from four horses: slopes that rise at one speed and fall at another, turning round whenever they meet a bound. The bounds aren't fixed. Each inner horse bounces between its two neighbours, so the four lean on each other, collide, trap and release one another. Nothing is quantised and nothing is random: the sound is the four of them negotiating. A horse in a narrow room plays higher and quieter, one in a wide room lower and louder. When a horse's lower bound passes above its upper one it has nowhere to be: the paradox wave, a fizzing hyperoscillation.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **ALL RATES 1V/oct** | All four rates together. With the coupling at zero each horse is a triangle that tracks 1 V/oct exactly; coupled, the network moves up and down as a whole but doesn't track |  |
| main | Speed | **COUPLING** | Coupling. Left: each horse runs between its own rails, four free triangles. Turning right, the neighbours take over as bounds: beating, interference, then collisions; at about 2 o'clock they are fully the bounds (the Fourses). Past that, the bounds lean towards where each neighbour is heading, so two neighbours disagree about the line between them: rooms close up and invert, and paradox waves break out (more and more towards the right) |  |
| main | Start | **H1 RATE** | H1's rate (the top horse). Noon = the root of its range; a flat stretch round noon for close ratios and slow beating, then ±3 octaves (±5 for a slow horse) |  |
| main | Size | **H3 RATE** | H3's rate |  |
| main | Density | **H2 RATE** | H2's rate |  |
| main | Overlap | **H4 RATE** | H4's rate (the bottom horse) |  |
| main | Window | **SYMMETRY** | Symmetry, for all four. Noon = even slopes (triangles). Right = fast rise, slow fall; left = slow rise, fast fall: towards saws, then a horse that creeps and snaps (it lingers up to 100 times longer on one side). Either way it slows the horse down |  |
| main | Blend | **OBSERVE** | Observe: how you listen to the same four horses. Left = their positions; noon = their direction (comparator) signals, square and buzzy; right = each horse times its neighbour (ring-modulation-like) |  |
| main | Record | **S&H** | Intersexon: each horse's top turn samples another horse's position (H1 samples H3, H2 H4, H3 H1, H4 H2) and holds it; each horse's speed is then bent by its sample times its neighbour's, up and down by most of an octave. Stepped, tangled, still deterministic | LED: on = on<br>small print: on/off |
| main | File | **SET** | Next range set. Held 1 s: the start state (ORGANIC, the horses placed where they start at load) | **modes:** CLUSTER · GRAIN · ORGANIC · SWARM · RHYTHM · EXTREME<br>small print: hold: start |
| main | Source | **EARS** | Ears: the left input moves every upper bound, the right input every lower bound (depth on alt Window). Something patched in joins the network; a steady voltage narrows or widens every room | LED: on = ears<br>small print: on/off |
| main | Reset | **KICK** | Kick: a physical shove to the network, enough to break a pattern and let a new one form. Each kick is the next of four kinds, on the next horse: displace a horse, reverse two horses, part the two closest, a burst of speed. The same kicks in the same order always do the same thing; a clock into Reset becomes a rhythm of shoves | **modes:** displace a horse · reverse two horses · part the two closest · a burst of speed<br>LED: flashes<br>small print: or gate |
| main | Freeze | **HOLD BOUNDS** | Hold bounds: every bound stands still where it is while the horses keep running, so each settles into a steady cycle in its room. Off: the bounds come back to life over 80 ms | LED: on = held<br>small print: on/off |
| alt | Pitch | **Fine tune** | Fine tune, up to +1 semitone | default: in tune |
| alt | Speed | **The Nebulae's own input gain** | The Nebulae's own input gain (for Ears) |  |
| alt | Start | **H1's own symmetry** | H1's own symmetry, added to Window (noon = none) | default: noon |
| alt | Size | **H3's own symmetry** | H3's own symmetry | default: noon |
| alt | Density | **H2's own symmetry** | H2's own symmetry | default: noon |
| alt | Overlap | **H4's own symmetry** | H4's own symmetry | default: noon |
| alt | Window | **Ears depth** | Ears depth (with Source on): left = none, right = the inputs move the bounds by 1.5x their level | default: noon |
| alt | Blend | **Routing** | Routing, six zones: PAIRS (1+2 left, 3+4 right), ALTERNATE (1+3 / 2+4), EXTREMES (1 / 4), INTERIOR (2 / 3), DIFFERENCE (1-2 / 3-4), LOGIC (the four comparators' parity / all four) | **modes:** PAIRS · ALTERNATE · EXTREMES · INTERIOR · DIFFERENCE · LOGIC<br>default: PAIRS |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![ricochet: the knob page](docs/img/display/ricochet_knobs.png) | ![ricochet: the quick-reference card](docs/img/display/ricochet_card.png) |

</details>

<details>
<summary><b>murmur</b> · SWEET NOTHINGS — A voice that speaks a word per gate, each linked to the last, sweet to dark; its vowels on your beat, sung onto your note</summary>

Guide: [`17io_murmur.md`](docs/manual/17io_murmur.md) · display files: [`murmur.map.txt`](display/info/murmur.map.txt), [`murmur.help.txt`](display/info/murmur.help.txt)

**about** (top of the card): A Csound instrument that talks. Every rise at Reset is a word she picks herself from her word bank (the 1,123 words in 40 topics, from sweet to dark), each one linked to the last by a rhyme or by its topic. Once she has your beat she starts each word early, so its vowel lands on the gate. Blend moves her words onto the note at Pitch while keeping a little of her own rise and fall, so a sequence of gates and notes becomes a spoken melody. Left alone she talks at her own pace.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **THE NOTE 1V/oct** | The note her words move onto (C3 at the click), as far as Blend says: with Blend fully left Pitch does nothing (her own voice, untouched); it takes over as Blend comes up. It's folded by octaves into her range (within 7 semitones of her own note), so any octave of a sequence works |  |
| main | Speed | **HER PACE** | Her pace when no gates come: the click = a natural pace, further either way faster (words tumbling out at the ends), towards the centre slower with long pauses, and at the centre she waits for gates |  |
| main | Start | **TEMPER** | Temper: her home topic, 40 steps from sweet (left: honey, kisses, flowers, velvet, lullabies ...) through the everyday (snow, rain, clocks, cities, machines ...) to dark (right: venom, hunger, knives, war, ruin, rot, bone, blood, graves, dread, void) |  |
| main | Size | **DRIFT** | Drift: how far she strays from home. Left: a chant, a circle of a few home words (fully left, even the same word again). Then words of the last one's topic, its rhymes and home. Right: anywhere, on a looser and looser tether |  |
| main | Density | **HOLD** | Hold: she stretches each word's main vowel, walking its steady middle back and forth: left as spoken, right up to 1.6 s more (with gates, never longer than most of a beat) |  |
| main | Overlap | **SPACE** | Space: left dry, in the centre. Noon: sweet words come from all around you, dark ones from one place at a time (in front, off to one side, at your ear) for a few words, then another. Right: a room around her as well |  |
| main | Window | **THROAT** | Throat: noon her own voice; left smaller and brighter, right larger and darker (the formants move, the pitch doesn't) |  |
| main | Blend | **TUNE** | Tune: how much Pitch counts. Left: her own melody, as she said each word, and Pitch is ignored. Towards noon her words move onto the note; at noon they're on it with half her own rise and fall left in, and the sentence drifts down a little with the last word falling, as speech does. Right: on the note with only a trace of her contour, sung more than spoken |  |
| main | Record | **CURSE** | Curse: a new line, picked at the temper and drift of that moment (they don't change it afterwards). If she's on her line, the new one starts from its top at her next word. Each load casts a line of its own | LED: toggles<br>small print: new line |
| main | File | **BANK** | The next word bank (if there's more than one in the words folder). Held 1 s: the first | small print: hold: first |
| main | Source | **EARS** | Ears: the audio input's onsets say words too (a drum loop or a voice into the input makes her talk along); the input itself isn't heard | LED: on = ears<br>small print: on/off |
| main | Reset | **SAY** | Say: a word a rise. After four rises she learns your beat (a steady pulse, or a repeating rhythm) and starts each word early so its vowel lands on the gate; if a gate she expected doesn't come, that word's beginning fades and it's said at the next gate. A pause much longer than the beat ends a sentence, and the number of words between pauses becomes her sentence length. When the gates stop for about two seconds (or four beats) she goes on at her own pace (unless Speed is at the centre) | LED: flashes<br>small print: or gate |
| main | Freeze | **CHARM** | Charm: she says her line, 64 words, from the top, round and round, each at its own place in its sentence. Off: back to her own talk where she left it. On again: from the top again | LED: on = her line<br>small print: on/off |
| alt | Start | **Sentence length** | Sentence length: learned from your rests (left), or fixed at 1 to 8 words | default: learned |
| alt | Overlap | **Pulse mode** | Pulse mode: talking (left) / talking for dark words only (the darker half of Temper) / a 10 ms pulse at each sentence's last word | **modes:** talking · talking for dark words only · a pulse at each sentence's last word<br>default: talking |
| alt | Window | **Scale** | Scale for the note: free (left), chromatic, major, minor, pentatonic, whole tone | **modes:** free · chromatic · major · minor · pentatonic · whole tone<br>default: free |
| alt | Blend | **Output level** | Output level | default: 3 o'clock |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![murmur: the knob page](docs/img/display/murmur_knobs.png) | ![murmur: the quick-reference card](docs/img/display/murmur_card.png) |

</details>

<details>
<summary><b>pearls</b> · BEADS — Mutable Instruments Beads, ported</summary>

Guide: [`17j_pearls.md`](docs/manual/17j_pearls.md) · display files: [`pearls.map.txt`](display/info/pearls.map.txt), [`pearls.help.txt`](display/info/pearls.help.txt)

**about** (top of the card): Pearls is Mutable Instruments Beads, ported to the Nebulae by XponentOneAudio (MIT), with the original Beads DSP and a few extras. It is a granular processor: it records the input into a buffer all the time and plays grains (short snippets) from it. Density decides how many and how regularly, Time how far back they read, Size how long they are, Shape their envelope, and Pitch their pitch. Fully clockwise, Size turns it into a delay. Feedback, dry/wet and reverb come after the grains. Freeze stops the recording. With no input, Source turns it into a wavetable synth.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **PITCH** | PITCH, ±48 semitones. Click = unison |  |
| main | Speed | **REVERB amount** | REVERB amount: turn clockwise from 0. Click toggles a light reverb on/off |  |
| main | Start | **TIME** | TIME: how far back in the buffer the grains read |  |
| main | Size | **SIZE** | SIZE: grain length. Left of about 11 o'clock, grains play backwards. Fully clockwise = delay mode |  |
| main | Density | **DENSITY** | DENSITY. 12 o'clock = no grains. Clockwise = more, at random times. Anticlockwise = more, regularly |  |
| main | Overlap | **FEEDBACK** | FEEDBACK |  |
| main | Window | **SHAPE** | SHAPE: grain envelope, from sharp to smooth |  |
| main | Blend | **DRY/WET** | DRY/WET |  |
| main | Record | **TAP TEMPO new** | TAP TEMPO new: tap 2+ times to clock the grains; later taps re-align; hold 1 s to stop |  |
| main | File | **QUALITY** | QUALITY, on release: hi-fi → cold digital → sunny tape → scorched cassette → hi-fi. Hold 1.5 s: restart the automatic input gain | **modes:** hi-fi · cold digital · sunny tape · scorched cassette |
| main | Source | **Wavetable synth mode on/off** | Wavetable synth mode on/off |  |
| main | Reset | **SEED** | SEED: a tap plays one grain (in delay mode, tap tempo). Re-lock the grain generator: hold 4 s and release, or press Freeze while holding / gate: SEED input: each trigger plays a grain; a clock plays grains in time (counts as patched while edges arrive, 4 s timeout) |  |
| main | Freeze | **FREEZE** | FREEZE: stops recording, the grains keep playing the buffer (the gate holds it while high) |  |
| main | Eol | **A gate per grain** | A gate per grain (in delay mode, per delay tap) |  |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![pearls: the knob page](docs/img/display/pearls_knobs.png) | ![pearls: the quick-reference card](docs/img/display/pearls_card.png) |

</details>

<details>
<summary><b>bt_storyteller</b> · STORYTELLER — The granular looper, narrating to your PC over Bluetooth</summary>

Guide: [`STORYTELLER.md`](docs/STORYTELLER.md) · display files: [`bt_storyteller.map.txt`](display/info/bt_storyteller.map.txt), [`bt_storyteller.help.txt`](display/info/bt_storyteller.help.txt)

**about** (top of the card): A proof of concept. The sound is the factory granular looper, unchanged. Behind it, the Nebulae's Pi 4 switches on its own Bluetooth radio, pairs with your PC as a Bluetooth keyboard, and types what is happening to it: knob moves, CV, buttons, pulses, sound and silence. Each observation comes as a line of raw data, then a line of poetry. It proves the Nebulae can talk Bluetooth with nothing installed on the SD card, while an instrument runs at full quality. Everything it needs comes from the USB stick and runs from RAM. Bluetooth is only on while this instrument is loaded. The engineering is in docs/BLUETOOTH.md.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![bt_storyteller: the knob page](docs/img/display/bt_storyteller_knobs.png) | ![bt_storyteller: the quick-reference card](docs/img/display/bt_storyteller_card.png) |

</details>

<details>
<summary><b>avalon</b> · TERRARIUM — Ian Hoogeboom's wavetable morph oscillator</summary>

Guide: [`17l_avalon.md`](docs/manual/17l_avalon.md) · display files: [`avalon.map.txt`](display/info/avalon.map.txt), [`avalon.help.txt`](display/info/avalon.help.txt)

**about** (top of the card): Ian Hoogeboom's "Morphing Nebulaeum" (v1.5). It's a wavetable oscillator in the style of the Synthesis Technology E350 Morphing Terrarium. A bank of 64 waves sits on an 8 × 8 grid: Start and Density morph across it (X and Y), while Speed and Size run through all 64 in a line (Z). Out L plays the XY wave, out R the Z wave, and Blend mixes them in five modes. An octave up and down, plus detune, thicken it.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **PITCH, 1V/oct** | Pitch |  |
| main | Speed | **MORPH Z** | Morph Z through all 64 waves (coarse: it steps a little) |  |
| main | Start | **MORPH X** | Morph X across the grid |  |
| main | Size | **MORPH Z FINE** | Fine Z morph around Speed (noon = none); alt Size sets its range (1 to 8 waves) |  |
| main | Density | **MORPH Y** | Morph Y across the grid |  |
| main | Overlap | **OCTAVE UP/DOWN LEVEL** | Level of the octave-up and octave-down oscillators |  |
| main | Window | **DETUNE** | Detune those oscillators, from none to an octave |  |
| main | Blend | **BLEND XY &lt;-&gt; Z** | Blend between the XY and Z waves; the five modes are on alt Blend |  |
| main | Record | **NO MORPH Y** | No morphing on Y: Density picks clean waves (alt Record: the same for X) |  |
| main | File | **NEXT BANK** | Next wavetable bank on the stick |  |
| main | Source | **NO MORPH Z** | No morphing on Z: Speed/Size pick clean waves |  |
| main | Freeze | **INSTANT DETUNE** | Instant detune |  |
| alt | Pitch | **fine** | Fine tune |  |
| alt | Speed | **Input gain** | The Nebulae's input gain |  |
| alt | Size | **range** | Range of the fine Z morph |  |
| alt | Overlap | **mode** | Octave levels: more up (anticlockwise), even (noon), more down (clockwise) |  |
| alt | Window | **range** | Instant-detune range |  |
| alt | Blend | **mode** | Blend mode | **modes:** left: XY kept · Z→XYZ→XY · 9 o'clock: XY→XYZ→Z · Z kept · noon: both to XYZ · 3 o'clock: XY→XYZ→Z · Z→XYZ→XY · right: XY→XYZ→Z both ways |
| alt | Record | **X** | No morphing on X |  |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![avalon: the knob page](docs/img/display/avalon_knobs.png) | ![avalon: the quick-reference card](docs/img/display/avalon_card.png) |

</details>

<details>
<summary><b>bowed_drone</b> · BOWED DRONE — Collin Russell's bowed-string drone</summary>

Guide: [`17m_bowed.md`](docs/manual/17m_bowed.md) · display files: [`bowed_drone.map.txt`](display/info/bowed_drone.map.txt), [`bowed_drone.help.txt`](display/info/bowed_drone.help.txt)

**about** (top of the card): Collin Russell's Csound drone (v1.1, ported from the Nebulae V1 by Chris Erin). A bowed-string model through a Moog-style ladder filter, with vibrato and glide.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **PITCH, 1V/oct** | Pitch: 64 Hz to 2 kHz across the knob (the click is about 512 Hz) |  |
| main | Speed | **FILTER RESONANCE** | Filter resonance |  |
| main | Start | **VIBRATO RATE** | Vibrato rate (0 – 10 Hz) |  |
| main | Size | **VIBRATO DEPTH** | Vibrato depth |  |
| main | Density | **BOW PRESSURE** | Bow pressure (smooth → scratchy) |  |
| main | Overlap | **BOW POSITION** | Bow position on the string |  |
| main | Window | **GLIDE** | Glide between pitches |  |
| main | Blend | **FILTER CUTOFF** | Filter cutoff (20 Hz – 6 kHz) |  |
| main | Record | **The bow** | The bow: on = sounding, off = silent | LED: on = bowing |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![bowed_drone: the knob page](docs/img/display/bowed_drone_knobs.png) | ![bowed_drone: the quick-reference card](docs/img/display/bowed_drone_card.png) |

</details>

<details>
<summary><b>mars_affects</b> · MARS AFFECTS — Ian Hoogeboom's filter, VCA, delay and shimmer reverb</summary>

Guide: [`17n_mars.md`](docs/manual/17n_mars.md) · display files: [`mars_affects.map.txt`](display/info/mars_affects.map.txt), [`mars_affects.help.txt`](display/info/mars_affects.help.txt)

**about** (top of the card): Ian Hoogeboom's effect chain (v1.5.1): a DJ-style filter (Korg 35), a VCA, a stereo delay (free-running or clocked, with skew between left and right) and a reverb with an "alien shimmer" (an LFO or random chorus/flanger in the tail), plus ducking.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **SHIMMER** | Shimmer amount: noon = plain reverb, anticlockwise = random, clockwise = LFO |  |
| main | Speed | **DJ FILTER** | DJ filter: low-pass anticlockwise, high-pass clockwise |  |
| main | Start | **DELAY TIME / CLOCK DIVISION** | Clocked: a division of the clock. Free-running: the delay time (very short, Karplus-like, to 3 s) |  |
| main | Size | **REVERB SIZE** | Reverb size (it also sets the pre-delay's length) |  |
| main | Density | **DELAY AMOUNT** | Delay level |  |
| main | Overlap | **REVERB AMOUNT** | Reverb level; past noon the dry is taken out of the reverb, fully clockwise = 100 % wet |  |
| main | Window | **VCA / OUTPUT GAIN** | VCA / output gain. With nothing in its CV jack, set it fully clockwise |  |
| main | Blend | **INPUT PANNING / BALANCE** | Input panning (2× mono mode: the left/right input balance) |  |
| main | Record | **MUTE INPUT** | Mute the input: the effects ring out |  |
| main | File | **DUCK** | Duck the effects (and partly the dry) |  |
| main | Source | **PRE-DELAY** | Reverb pre-delay on/off (0 – 200 ms, with Size) |  |
| main | Reset | **CLOCK IN / TAP** | Clock in, or tap the tempo (clocked mode) |  |
| main | Freeze | **MAX WET** | Maximum wet: the most delay into reverb, the most reverb, 100 % wet |  |
| alt | Pitch | **Shimmer depth** | Shimmer depth |  |
| alt | Speed | **Input gain** | Input gain |  |
| alt | Start | **Delay skew between left and...** | Delay skew between left and right (anticlockwise = none) |  |
| alt | Size | **Dry into the reverb** | Dry into the reverb |  |
| alt | Density | **Delay feedback** | Delay feedback |  |
| alt | Overlap | **Delay into the reverb** | Delay into the reverb |  |
| alt | Window | **Ducking release time** | Ducking release time (0 – 2 s) |  |
| alt | Blend | **Shimmer LFO / random speed** | Shimmer LFO / random speed |  |
| alt | Record | **Stereo / 2× mono input** | Stereo / 2× mono input (2× mono: the filter and VCA act on the left only) |  |
| alt | File | **Ducking VCA** | Ducking VCA |  |
| alt | Reset | **Clocked / free-running delay** | Clocked / free-running delay |  |
| alt | Freeze | **100 % wet** | 100 % wet (no dry at the output) |  |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![mars_affects: the knob page](docs/img/display/mars_affects_knobs.png) | ![mars_affects: the quick-reference card](docs/img/display/mars_affects_card.png) |

</details>

<details>
<summary><b>realms</b> · REALMS — Robert Pabst and Ian Hoogeboom's ambient rooms</summary>

Guide: [`17o_realms.md`](docs/manual/17o_realms.md) · display files: [`realms.map.txt`](display/info/realms.map.txt), [`realms.help.txt`](display/info/realms.help.txt)

**about** (top of the card): Robert Pabst (Cinematic Laboratory) and Ian Hoogeboom's ambient instrument (v1.0). Up to seven "rooms", each a pair of looping ambient recordings, which you move through with Speed, like walking from a forest to a city. Sounds sit near (dry) or far (filtered, reverberant), and you can rotate the room around you. Your input can be placed in the room too.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **PITCH OF ALL, 1V/oct** | Pitch of all the rooms |  |
| main | Speed | **ROOM** | Room: anticlockwise = the first, clockwise = the last; the rooms crossfade |  |
| main | Start | **INPUT NEAR &lt;-&gt; FAR** | The input: near ↔ far |  |
| main | Size | **SWAP FIRST / SECOND near-far** | Which file is near: anticlockwise = the first near, the second far; clockwise swaps them |  |
| main | Density | **INPUT PANNING** | Input panning |  |
| main | Overlap | **ROOM ROTATION** | Room rotation: turns near/far into left/right (like turning your head) |  |
| main | Window | **FIRST &lt;-&gt; SECOND** | First ↔ second file (a crossfade: both full at noon) |  |
| main | Blend | **INPUT &lt;-&gt; ROOMS** | Input ↔ rooms (a crossfade: both full at noon) |  |
| main | Source | **CLOCK/RANDOM** | Pulse mode: off = a clock from the shortest loop; on = random pulses at loop restarts |  |
| main | Reset | **REVERB TYPE** | Reverb type: Freeverb / a feedback delay network |  |
| main | Freeze | **NO ROTATION** | Rotation off (as Overlap at noon) |  |
| alt | Pitch | **Output gain** | Output gain (×0 – ×4; noon = ×1) |  |
| alt | Speed | **Input gain** | Input gain |  |
| alt | Start | **Near ↔ far balance** | Near ↔ far balance |  |
| alt | Size | **Reverb tail** | Reverb tail (none → very long; also the pre-delay) |  |
| alt | Density | **The far sound's filter...** | The far sound's filter cutoff |  |
| alt | Overlap | **Reverb damping** | Reverb damping |  |
| alt | Window | **The far reverb's dry/wet** | The far reverb's dry/wet |  |
| alt | Blend | **Pulses per loop** | Pulses per loop (clock mode) or pulse length (random mode) |  |
| alt | Record | **Stereo / 2× mono input** | Stereo / 2× mono input |  |
| alt | File | **Gate / two triggers on the...** | Gate / two triggers on the pulse out |  |
| alt | Reset | **Reverb pre-delay on/off** | Reverb pre-delay on/off |  |
| alt | Freeze | **Continuous rotation past...** | Continuous rotation past the ends of Overlap |  |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![realms: the knob page](docs/img/display/realms_knobs.png) | ![realms: the quick-reference card](docs/img/display/realms_card.png) |

</details>

#### SuperCollider

<details>
<summary><b>sc_drift</b> · DRONE PAD — A drone / pad</summary>

Guide: [`18a_sc_drift.md`](docs/manual/18a_sc_drift.md) · display files: [`sc_drift.map.txt`](display/info/sc_drift.map.txt), [`sc_drift.help.txt`](display/info/sc_drift.help.txt)

**about** (top of the card): A SuperCollider drone. Five detuned voices on a morphing oscillator (saw → pulse → sine), through a resonant filter that drifts on its own. It sounds as soon as it loads.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **PITCH, 1V/oct** | Pitch (click = C4) |  |
| main | Speed | **DRIFT RATE** | Drift rate (slow ↔ fast) |  |
| main | Start | **OSCILLATOR** | Oscillator: saw → pulse → sine | **modes:** saw · pulse · sine |
| main | Size | **DETUNE SPREAD** | Detune spread: unison → wide |  |
| main | Density | **FILTER CUTOFF** | Filter cutoff (80 Hz – 12 kHz) |  |
| main | Overlap | **DRIFT DEPTH** | Drift depth: the filter and pulse width move |  |
| main | Window | **RESONANCE** | Filter resonance |  |
| main | Blend | **LEVEL** | Level |  |
| main | Source | **CHORD** | Chord: adds a fifth and an octave | LED: on = chord |
| main | Reset | **SWELL** | Swell: the sound dips and blooms back |  |
| main | Freeze | **SUB OCTAVE** | Sub-octave on/off | LED: on = sub |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![sc_drift: the knob page](docs/img/display/sc_drift_knobs.png) | ![sc_drift: the quick-reference card](docs/img/display/sc_drift_card.png) |

</details>

<details>
<summary><b>sc_strike</b> · PLUCKED STRING — A plucked string</summary>

Guide: [`18b_sc_strike.md`](docs/manual/18b_sc_strike.md) · display files: [`sc_strike.map.txt`](display/info/sc_strike.map.txt), [`sc_strike.help.txt`](display/info/sc_strike.help.txt)

**about** (top of the card): A SuperCollider plucked string (Karplus-Strong), with a pluck-position comb and a wooden body. Pluck it from Reset, or let it pluck itself.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **PITCH, 1V/oct** | Pitch (click = C4). A sequencer into Pitch + a gate into Reset = a melody |  |
| main | Speed | **AUTO-PLUCK RATE** | Auto-pluck rate (0.5 – 16 a second) |  |
| main | Start | **PLUCK POSITION** | Pluck position: thin (near the bridge) → round (middle) |  |
| main | Size | **DECAY** | Decay (0.3 – 20 s) |  |
| main | Density | **BRIGHTNESS** | Brightness of the pluck |  |
| main | Overlap | **SECOND STRING** | Second string: detune and stereo width |  |
| main | Window | **BODY** | Body: dry string → resonant wooden body |  |
| main | Blend | **LEVEL** | Level |  |
| main | Record | **AUTO-PLUCK** | Auto-pluck on/off (its own clock) | LED: on = auto |
| main | Source | **CHORD** | Chord: adds a fifth | LED: on = chord |
| main | Reset | **PLUCK** | Pluck. A clock or trigger sequence plays it |  |
| main | Freeze | **SUSTAIN** | Sustain: the string rings on | LED: on = sustain |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![sc_strike: the knob page](docs/img/display/sc_strike_knobs.png) | ![sc_strike: the quick-reference card](docs/img/display/sc_strike_card.png) |

</details>

<details>
<summary><b>sc_cloud</b> · GRAIN CLOUD — Granular clouds from the input</summary>

Guide: [`18c_sc_cloud.md`](docs/manual/18c_sc_cloud.md) · display files: [`sc_cloud.map.txt`](display/info/sc_cloud.map.txt), [`sc_cloud.help.txt`](display/info/sc_cloud.help.txt)

**about** (top of the card): A SuperCollider granulator. A 4-second buffer records the input all the time, and grains read it back pitched and scattered.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **GRAIN PITCH, 1V/oct** | Grain pitch (click = the original pitch) |  |
| main | Speed | **PITCH SCATTER** | Pitch scatter: centre = none; either way = more random detune |  |
| main | Start | **HOW FAR BACK** | How far back the grains read (just recorded → 4 s ago) |  |
| main | Size | **GRAIN LENGTH** | Grain length (20 – 500 ms) |  |
| main | Density | **GRAINS PER SECOND** | Grains per second (1 – 80); the last tenth gives random, dense grains instead of regular ones |  |
| main | Overlap | **STEREO SPREAD** | Stereo spread of the grains |  |
| main | Window | **POSITION SCATTER** | Position scatter around Start |  |
| main | Blend | **DRY &lt;-&gt; WET** | Dry ↔ wet |  |
| main | Source | **REVERSE** | Reverse: grains play backwards | LED: on = reverse |
| main | Reset | **BURST** | A burst of grains |  |
| main | Freeze | **HOLD BUFFER** | Stop recording: the buffer holds what it has | LED: on = held |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![sc_cloud: the knob page](docs/img/display/sc_cloud_knobs.png) | ![sc_cloud: the quick-reference card](docs/img/display/sc_cloud_card.png) |

</details>

<details>
<summary><b>sc_pattern</b> · GENERATIVE SEQ — A generative sequencer</summary>

Guide: [`18d_sc_pattern.md`](docs/manual/18d_sc_pattern.md) · display files: [`sc_pattern.map.txt`](display/info/sc_pattern.map.txt), [`sc_pattern.help.txt`](display/info/sc_pattern.help.txt)

**about** (top of the card): A SuperCollider instrument that writes and plays its own music: four voices (a plucked lead, an FM bell, a bass and a noise hat), each with its own rhythm, the pitched ones walking a scale. Clock it from Reset and it plays in time; leave it alone and it runs at its own tempo. Patterns slowly mutate, can be locked, and come back home.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **ROOT, 1V/oct** | Root of the scale; the click = C3. Every voice follows |  |
| main | Speed | **TEMPO** | Free running: tempo, 60–240 BPM (120 between the clicks). With a clock: swing, right of the right click |  |
| main | Start | **SCALE** | Scale: major, minor, dorian, phrygian, lydian, mixolydian, major pentatonic, minor pentatonic | **modes:** major · minor · dorian · phrygian · lydian · mixolydian · major pentatonic · minor pentatonic |
| main | Size | **LENGTH** | Pattern length: 4 to 32 steps (16 at about a third) |  |
| main | Density | **HITS** | How many hits each voice spreads over the pattern (evenly: Euclidean rhythms); the hat plays most, the bell least |  |
| main | Overlap | **MUTATION** | Mutation: at the end of every cycle some notes change (a step from their neighbour) and some rhythms shift. Anticlockwise = it repeats |  |
| main | Window | **TONE** | Tone: bright ↔ dark (filters, FM depth, hat colour) |  |
| main | Blend | **SPACE** | Space: dry ↔ a big reverb |  |
| main | Record | **MUTATE** | Mutate now: a burst of changes | LED: toggles (no meaning) |
| main | File | **HOME** | Short press: back to home. Held 1 s: this pattern becomes home (at load, home is the first pattern) |  |
| main | Source | **SET B** | Voice set B: square lead, glassy bell, sub bass, shaker | LED: on = set B |
| main | Reset | **CLOCK** | Clock: one pulse = one 16th (as topo). SuperCollider measures the clock and sends each step ahead of time, so the notes land on the pulses despite its 32 ms of latency. If the clock stops it carries on at the same tempo; after a gap of 2 s the next pulse is step 1 |  |
| main | Freeze | **LOCK** | Lock: nothing changes, not even which hits sound | LED: on = locked |
| alt | Start | **Lead** | Lead (pluck) level | default: 0.7 |
| alt | Size | **Bell level** | Bell level | default: 0.6 |
| alt | Density | **Bass level** | Bass level | default: 0.75 |
| alt | Overlap | **Hat level** | Hat level | default: 0.6 |
| alt | Window | **Octave spread** | Octave spread: lifts the lead and the bell an octave or two | default: none |
| alt | Blend | **Decay of every voice** | Decay of every voice: short ↔ long | default: noon |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![sc_pattern: the knob page](docs/img/display/sc_pattern_knobs.png) | ![sc_pattern: the quick-reference card](docs/img/display/sc_pattern_card.png) |

</details>

<details>
<summary><b>sc_follow</b> · HARMONISER — Listens and plays a harmony along</summary>

Guide: [`19_sc_follow.md`](docs/manual/19_sc_follow.md) · display files: [`sc_follow.map.txt`](display/info/sc_follow.map.txt), [`sc_follow.help.txt`](display/info/sc_follow.help.txt)

**about** (top of the card): A SuperCollider instrument that listens to what you play into it, a voice, a bass line, a lead, and plays along. It tracks the pitch, works out the key, and adds a harmony in that key: a third above, a sixth below, whatever you set. Held under your notes, or arpeggiated in time with the beat it hears (or with your clock).

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **INTERVAL** | The harmony interval, in steps of the scale: the click = a third above. Turning it moves a step at a time; one octave of V/oct = seven steps (an octave), so a sequencer into V/oct plays the harmony line |  |
| main | Speed | **EXTRA** | Extra: between the clicks none; right of the right click a sub-octave under your note; left of the left click an octave above |  |
| main | Start | **VOICE** | Voice: FM bell, soft square, supersaw pad (three zones) | **modes:** FM bell · soft square · supersaw pad |
| main | Size | **GLIDE / note length** | Sustained: how fast the harmony glides to a new note. Arpeggio: how long each note rings |  |
| main | Density | **ARPEGGIO** | Arpeggio. The first quarter = off: the harmony is held under your notes, following your level. Then on the beat, 8ths, 16ths of the beat it hears (or of the clock on Reset) |  |
| main | Overlap | **VOICES** | Voices: one harmony; past a third a second one (a further third up); past two thirds also your note an octave up |  |
| main | Window | **TONE** | Tone: dark ↔ bright |  |
| main | Blend | **dry &lt;-&gt; harmony** | Dry ↔ harmony (equal power) |  |
| main | Record | **BELOW** | Below: the harmony goes under your note instead of over it | LED: on = below |
| main | File | **ARP ORD** | Next arpeggio order: up, down, up-down, random | **modes:** up · down · up-down · random |
| main | Source | **CHROMATIC** | Chromatic: no key, every note gets the same interval (parallel major thirds at the click) | LED: on = chromatic |
| main | Reset | **ARP CLK** | Clock for the arpeggio: one pulse = one note. When no pulse has come for 2 s it follows the beat it hears |  |
| main | Freeze | **HOLD** | Hold: the last note and key carry on as a drone after you stop | LED: on = held |
| alt | Start | **How fast the key follows you** | How fast the key follows you (slow = steady, fast = changes key quickly) | default: medium |
| alt | Size | **Stereo width of the voices** | Stereo width of the voices | default: half |
| alt | Density | **Input gate** | Input gate: below this level it doesn't follow (keeps noise out) | default: low |
| alt | Overlap | **Detune of the voices** | Detune of the voices | default: a little |
| alt | Window | **Reverb size** | Reverb size | default: medium |
| alt | Blend | **Reverb amount** | Reverb amount | default: a little |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![sc_follow: the knob page](docs/img/display/sc_follow_knobs.png) | ![sc_follow: the quick-reference card](docs/img/display/sc_follow_card.png) |

</details>

<details>
<summary><b>sc_mosaic</b> · MOSAIC — Rebuilds the input from pieces of a stick file</summary>

Guide: [`19_sc_mosaic.md`](docs/manual/19_sc_mosaic.md) · display files: [`sc_mosaic.map.txt`](display/info/sc_mosaic.map.txt), [`sc_mosaic.help.txt`](display/info/sc_mosaic.help.txt)

**about** (top of the card): A SuperCollider instrument that rebuilds what you play out of another sound. Every few milliseconds it looks through a recording (the corpus) for the piece that best matches the input right now, in loudness, noisiness and brightness, and plays that piece instead. Play a drum loop and it answers with matching bits of a choir; talk and a piano talks; play anything into it with its own past as the corpus and it stutters and echoes itself.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **TRANSPOSE, 1V/oct** | Transpose the output, ±3 octaves; the click = none |  |
| main | Speed | **CORPUS SPEED centre stop** | The corpus file's speed as it feeds the store: centre = stopped (the store keeps what it has), the clicks = 1× (left = backwards), the ends = 4×. It loads on the forward click |  |
| main | Start | **LOOK BACK** | How far back in the corpus store it looks, 0.2 to 10 s |  |
| main | Size | **GRAIN** | Grain: how long each matched piece is, 10 ms (a fine, buzzy mosaic) to 250 ms (recognisable phrases) |  |
| main | Density | **MATCH** | Match: anticlockwise = loose (pieces nearly at random), clockwise = strict (the best match every time) |  |
| main | Overlap | **MATCH ON loud/noisy -&gt;** | What counts as a match: anticlockwise = loudness and noisiness (rhythm), clockwise = brightness and tilt (timbre) |  |
| main | Window | **SEARCH WIDTH** | How wide the search is: a narrow slice of the store, or all of it |  |
| main | Blend | **dry &lt;-&gt; mosaic** | Dry ↔ mosaic (equal power). It loads mostly wet |  |
| main | Record | **HEAR CORP** | Also hear the corpus itself (its level on alt Start) | LED: on = hearing it |
| main | File | **NEXT FILE** | Next stick file as the corpus (wav, aif and flac all work here) |  |
| main | Source | **SELF** | The corpus is the input's own past instead of the file | LED: on = self |
| main | Reset | **FILE START** | The file back to its start |  |
| main | Freeze | **FREEZE CORPUS** | Freeze the corpus: the store stops taking in new sound | LED: on = frozen |
| alt | Start | **Corpus level when Record is...** | Corpus level when Record is on | default: half |
| alt | Size | **Stereo width** | Stereo width | default: a little |
| alt | Window | **Reverb size** | Reverb size | default: medium |
| alt | Blend | **Reverb amount** | Reverb amount | default: a little |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![sc_mosaic: the knob page](docs/img/display/sc_mosaic_knobs.png) | ![sc_mosaic: the quick-reference card](docs/img/display/sc_mosaic_card.png) |

</details>

<details>
<summary><b>sc_space</b> · DELAY REVERB — Diffuse delays into a long reverb</summary>

Guide: [`19_sc_space.md`](docs/manual/19_sc_space.md) · display files: [`sc_space.map.txt`](display/info/sc_space.map.txt), [`sc_space.help.txt`](display/info/sc_space.help.txt)

**about** (top of the card): A SuperCollider effect for big spaces. What you play goes through diffuse delays (echoes that smear into a wash), then into a long, lush reverb, from a small room to a minute of tail. Freeze holds the space for as long as you like, Duck makes it dip while you play and swell in the gaps, Shimmer adds an octave above, and Reset clears the tails in a moment.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **TONE** | Tone: the click = neutral; clockwise = brighter, anticlockwise = darker (more damping) |  |
| main | Speed | **MOVEMENT** | Movement: between the two clicks the space moves gently; towards either end the modulation gets deeper and faster (chorus, then warble) |  |
| main | Start | **DELAY TIME** | Delay time of the diffuse echoes: 20 ms to 1.4 s (Size adds a little: up to about 0.3 s at the largest) |  |
| main | Size | **SIZE** | Room size, for the delays and the reverb together: small and close → huge |  |
| main | Density | **DIFFUSION** | Diffusion: anticlockwise = distinct echoes; clockwise = they smear into a wash |  |
| main | Overlap | **DELAY FEEDBACK** | Delay feedback: one echo → many → nearly endless |  |
| main | Window | **DECAY** | Reverb decay: 0.3 s to 60 s |  |
| main | Blend | **dry &lt;-&gt; space** | Dry ↔ space (equal power). Fully clockwise = the space only, for a send/return |  |
| main | Record | **DUCK** | Duck: the space dips while you play and swells back in the gaps (alt Density = how much, alt Window = how fast it comes back) | LED: on = ducking |
| main | File | **HOLD** | Momentary freeze, for as long as you hold it |  |
| main | Source | **SHIMMER** | Shimmer: an octave above goes round the reverb, so the tail rises and sparkles (alt Blend = how much) | LED: on = shimmer |
| main | Reset | **CLEAR** | Clear: the tails drain away in a moment (also a frozen hold), and new sound goes in again after about 0.7 s |  |
| main | Freeze | **FREEZE** | Hold the space as it is: nothing new goes in, and the sound you hear is held for as long as Freeze is on. Play over it | LED: on = frozen |
| alt | Start | **Delays ↔ reverb** | Delays ↔ reverb: anticlockwise = only the diffuse delays; clockwise = only the reverb | default: half and half |
| alt | Size | **Stereo width** | Stereo width: mono → full | default: full |
| alt | Density | **Duck depth** | Duck depth (up to −30 dB) | default: 70 % |
| alt | Overlap | **Bass decay** | Bass decay: the low end rings shorter (anticlockwise) or longer (clockwise) than the rest | default: the same |
| alt | Window | **Duck release** | Duck release: 50 ms to 2 s | default: about 0.2 s |
| alt | Blend | **Shimmer amount** | Shimmer amount | default: 40 % |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![sc_space: the knob page](docs/img/display/sc_space_knobs.png) | ![sc_space: the quick-reference card](docs/img/display/sc_space_card.png) |

</details>

<details>
<summary><b>sc_swarm</b> · OSC SWARM — A drone of drifting oscillators</summary>

Guide: [`19_sc_swarm.md`](docs/manual/19_sc_swarm.md) · display files: [`sc_swarm.map.txt`](display/info/sc_swarm.map.txt), [`sc_swarm.help.txt`](display/info/sc_swarm.help.txt)

**about** (top of the card): A SuperCollider drone. 32 oscillators sit around one note, each wandering on its own slow path. Close together they beat and shimmer; spread out they become a cluster; press Source and they gather onto a chord. Nothing repeats, so it can run for hours.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **NOTE, 1V/oct** | The note: the click = C2 |  |
| main | Speed | **BREATHING** | Breathing: each oscillator's level swells on its own. Between the two clicks a gentle shimmer; towards either end deeper, slower swells |  |
| main | Start | **CHORD** | The chord the swarm gathers onto when Source is on: fifth, major, minor, sus4, maj7, min7, add9, fourths | **modes:** fifth · major · minor · sus4 · maj7 · min7 · add9 · fourths |
| main | Size | **SPREAD** | Spread: anticlockwise = all on the note (a slow chorus); noon = beating; clockwise = a cluster up to an octave either side |  |
| main | Density | **VOICES** | How many oscillators play, 1 to 32 (the level stays even) |  |
| main | Overlap | **WAVE** | Waveform: triangle (soft, organ-like) → saw (bright, buzzy) |  |
| main | Window | **WANDER** | How fast each one wanders: from barely moving to restless |  |
| main | Blend | **dry &lt;-&gt; swarm** | Dry input ↔ swarm (equal power). It loads fully clockwise |  |
| main | Record | **HUSH** | Hush: the swarm fades out over a few seconds; press again and it swells back | LED: on = hushed |
| main | File | **Not used** | Not used |  |
| main | Source | **GATHER** | Gather: the swarm splits onto the chord's notes, gliding there (alt Density sets how slowly). Off = one cloud round the note again | LED: on = chord |
| main | Reset | **SHAKE** | Shake: every oscillator jumps to a new place in the spread (a 0.3 s glide) |  |
| main | Freeze | **HOLD** | Hold: the wandering and breathing stop where they are | LED: on = held |
| alt | Start | **Stereo width** | Stereo width: mono → wide | default: wide |
| alt | Size | **Sub** | Sub: a sine an octave below the note | default: off |
| alt | Density | **Gather time** | Gather time: how slowly the swarm moves onto the chord (0.3 to 20 s) | default: about 2 s |
| alt | Overlap | **Tone** | Tone: a low-pass from 300 Hz to fully open | default: open |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![sc_swarm: the knob page](docs/img/display/sc_swarm_knobs.png) | ![sc_swarm: the quick-reference card](docs/img/display/sc_swarm_card.png) |

</details>

<details>
<summary><b>sc_snap</b> · SCALE SNAP — Pulls any sound onto a scale or chord</summary>

Guide: [`19b_sc_snap.md`](docs/manual/19b_sc_snap.md) · display files: [`sc_snap.map.txt`](display/info/sc_snap.map.txt), [`sc_snap.help.txt`](display/info/sc_snap.help.txt)

**about** (top of the card): A SuperCollider effect for audio in. Every pitched partial of the input (a melody, a chord, a pad, a whole mix) is pulled onto the notes of a scale or chord, polyphonically, while drums and noise pass as they are. Turn it up gently for tuning, fully for a hard quantise, or switch scales live and let a sequencer move the key. Our own SpecSnap UGen does the work: it needs the sc_runtime.tgz on the stick that carries it.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **ROOT, V/oct** | The root: the click = C, one semitone per step. A sequencer into V/oct changes the key or the chord live |  |
| main | Speed | **MODE** | Mode: the scale's step pattern turned round the root: C major → C dorian → C phrygian … (on a chord: its other shapes). Each click = the scale as listed | **modes:** the scale's modes in turn (C major → C dorian → C phrygian …) |
| main | Start | **SCALE** | The scale or chord, thirteen zones: chromatic, major, minor, harmonic minor, dorian, major pentatonic, minor pentatonic, whole tone, major chord, minor chord, sus4, 7th, fifths | **modes:** chromatic · major · minor · harmonic minor · dorian · major pentatonic · minor pentatonic · whole tone · major chord · minor chord · sus4 · 7th · fifths |
| main | Size | **GLIDE** | Glide: how fast a note slides to its target when the target changes. Anticlockwise = at once (a hard step); clockwise = up to 2 s (a slow bend) |  |
| main | Density | **SNAP amount** | Snap amount: anticlockwise = none (the input as it is); clockwise = every partial exactly on its note; in between, each is pulled part of the way |  |
| main | Overlap | **TRANSIENTS pass** | Transients: how much of the drums, clicks and attacks bypass the shifter. Clockwise keeps hits sharp |  |
| main | Window | **BASS split** | Bass split: below this frequency the sound is left as played. Anticlockwise = everything snaps; turning up raises the split from 30 Hz to 2 kHz, so a bass line or a kick stays natural while the melody and chords snap |  |
| main | Blend | **dry &lt;-&gt; snapped** | Dry ↔ snapped (both delayed the same, so any mix is clean) |  |
| main | Record | **RAW** | Raw: every partial snaps on its own, so harmonics bend off their notes (metallic, bell-like). Off = natural: harmonics follow their note | LED: on = raw |
| main | File | **BYPASS** | Bypass while held: the plain input, with the same delay, to compare | small print: held |
| main | Source | **LOW LAT** | Low latency: FFT 2048, about 55 ms instead of 95 ms; bass is blurrier. It crossfades when you switch | LED: on = 2048 |
| main | Reset | **SAMPLE ROOT** | Sample the root: once pulses arrive here, V/oct is read only at each pulse, so key changes land on the beat. No pulse for 2 s = V/oct moves the root at once again |  |
| main | Freeze | **HOLD** | Hold: the snapped sound rings on as it is (the input is ignored) until you press again; fades in and out | LED: on = held |
| alt | Window | **Fine tune** | Fine tune: ±50 cents (noon = A4 at 440 Hz), to match a slightly detuned source | default: 440 Hz |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![sc_snap: the knob page](docs/img/display/sc_snap_knobs.png) | ![sc_snap: the quick-reference card](docs/img/display/sc_snap_card.png) |

</details>

<details>
<summary><b>sc_radio</b> · RADIO — A radio whose stations are your files</summary>

Guide: [`19c_sc_radio.md`](docs/manual/19c_sc_radio.md) · display files: [`sc_radio.map.txt`](display/info/sc_radio.map.txt), [`sc_radio.help.txt`](display/info/sc_radio.help.txt)

**about** (top of the card): A SuperCollider instrument. Every audio file in the stick's radio folder is a station on a dial. Each one keeps playing whether you're tuned to it or not, like a broadcast. Between stations there is static, with the nearest ones fading in and out of it, whistling and warbling as you get close. Your live input can be a station too, and anything you hear can be recorded into a new one.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **VARISPEED, 1V/oct** | Varispeed every station, like tape (pitch and speed together; the click = normal). The live input isn't changed |  |
| main | Speed | **SCAN** | Scan: between the two clicks (and on them) the dial stays still; turn past a click and it sweeps by itself, faster further out |  |
| main | Start | **DIAL** | The dial: sweep across the stations and the static between them |  |
| main | Size | **FINE TUNE** | Fine tune, half a station either way: the whistle and warble right next to a station. While frozen: the length of the stuck loop (40 ms to 1.5 s) |  |
| main | Density | **SIGNAL** | Signal strength: anticlockwise the static swamps everything, even on a station; clockwise stations come in clean |  |
| main | Overlap | **FADING** | Fading: how much the reception swells and drops by itself |  |
| main | Window | **BAND** | The band. AM (anticlockwise): mono, narrow, mains hum, crackle; off tune it muffles and whistles. FM (noon): wide stereo, bright hiss; off tune it distorts, and a weak station goes mono. Shortwave (clockwise): mono, thin, whistles and phasing; off tune the voice shifts up or down | **modes:** AM · FM · Shortwave |
| main | Blend | **STATIC level** | The static's level, against the stations (fully anticlockwise = no static, only the stations) |  |
| main | Record | **RECORD** | Press to start, press to stop: what you hear (up to 60 s) becomes a new station. There are four recording slots at the far right of the dial; a fifth recording replaces the oldest. Recordings last until the next instrument load | LED: on = recording |
| main | File | **SEEK** | Seek: jump to the next station up the dial (round to the first after the last), through a soft swish of static |  |
| main | Source | **LIVE IN** | Your live input on the dial (the first slot, far left) or off it. Off, its slot is static | LED: on = on the dial |
| main | Reset | **RANDOM** | Jump to a random station, through the same swish. A clock into Reset channel-hops in time |  |
| main | Freeze | **STUCK** | Stuck signal: a short loop of what you're hearing, static and all, as if the broadcast had caught on a skip. Size sets the loop's length. Press again to let go | LED: on = stuck |
| alt | Start | **Dial drift** | Dial drift: the tuning wanders by itself, like an old set warming up | default: none |
| alt | Size | **Crackle** | Crackle: more clicks and lightning crashes in the static | default: the band's own |
| alt | Density | **Speaker** | Speaker: line out → a small transistor speaker (boxy, narrow, a little overdriven) | default: line out |
| alt | Overlap | **Fading speed** | Fading speed: slow swells → fast flutter | default: slow |
| alt | Window | **Interference** | Interference: drifting carrier whistles on every band | default: none |
| alt | Blend | **Room** | Room: the radio heard in a room | default: dry |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![sc_radio: the knob page](docs/img/display/sc_radio_knobs.png) | ![sc_radio: the quick-reference card](docs/img/display/sc_radio_card.png) |

</details>

<details>
<summary><b>sc_series</b> · INFINITY SERIES — The infinity series: a canon that never ends</summary>

Guide: [`19d_sc_series.md`](docs/manual/19d_sc_series.md) · display files: [`sc_series.map.txt`](display/info/sc_series.map.txt), [`sc_series.help.txt`](display/info/sc_series.help.txt)

**about** (top of the card): A SuperCollider sequencer with its own voices, playing Per Nørgård's infinity series: a melody that contains itself. Every second note of it is the same melody upside down, and every fourth note is the melody again. So voices that play it at half, a quarter and an eighth of the speed always fit together: a canon that never ends and never quite repeats.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **ROOT, 1V/oct** | The root: the click = C3. The fastest voice plays an octave above it |  |
| main | Speed | **TEMPO** | Free running: the tempo, from a note a second to 16 a second (4 a second at the centre). With a clock in Reset: swing, right of the right click |  |
| main | Start | **WHERE in the series** | Where in the series to begin: 4096 places, each a different melody of the same family |  |
| main | Size | **LOOP** | The loop: 2 to 64 notes of the fastest voice, then back to the start. Fully clockwise = endless |  |
| main | Density | **VOICES 1..4** | Voices, 1 to 4. Each new voice plays half as fast as the one before, lower down (alt Window) |  |
| main | Overlap | **INTERVAL** | The interval: one step of the series = 1, 2, 3 or 4 steps of the scale. Small = stepwise and close; large = leaping |  |
| main | Window | **TIMBRE mallet/bell/reed** | Timbre: a soft mallet → an FM bell → a reed | **modes:** mallet · FM bell · reed |
| main | Blend | **SPACE** | Space: a reverb |  |
| main | Record | **BACKWARDS** | Backwards: the series runs in reverse (retrograde) from where it is | LED: on = backwards |
| main | File | **HOME** | Home: back to the start of the loop |  |
| main | Source | **INVERT** | Invert: the melody upside down | LED: on = inverted |
| main | Reset | **CLOCK** | Clock: one pulse = one note of the fastest voice. The patch measures the clock and sends each note ahead, so notes land on the pulses despite SuperCollider's latency. No clock = it runs at its own tempo; a clock after a pause restarts the loop |  |
| main | Freeze | **HOLD** | Hold: the series stops where it is and the voices repeat their notes, in rhythm | LED: on = held |
| alt | Start | **Scale** | Scale: major, minor, dorian, phrygian, lydian, mixolydian, major pentatonic, minor pentatonic, chromatic | **modes:** major · minor · dorian · phrygian · lydian · mixolydian · major pentatonic · minor pentatonic · chromatic<br>default: major |
| alt | Size | **Note length** | Note length: short → long and ringing | default: short |
| alt | Window | **Voice spacing** | Voice spacing: an octave lower each → a fifth lower each → all in unison | **modes:** octaves apart · fifths apart · unison<br>default: octaves |
| alt | Blend | **Stereo** | Stereo: wide → mono | default: wide |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![sc_series: the knob page](docs/img/display/sc_series_knobs.png) | ![sc_series: the quick-reference card](docs/img/display/sc_series_card.png) |

</details>

<details>
<summary><b>sc_west</b> · WEST COAST — A west-coast voice</summary>

Guide: [`19e_sc_west.md`](docs/manual/19e_sc_west.md) · display files: [`sc_west.map.txt`](display/info/sc_west.map.txt), [`sc_west.help.txt`](display/info/sc_west.help.txt)

**about** (top of the card): A SuperCollider voice in the west-coast style: a complex oscillator, a wavefolder and a low-pass gate. Strike it from Reset and it rings like a struck bar: bright at first, darkening and dying away, the folds and the FM closing with it. Hold the gate open with Freeze for a drone, or run your own sound through the folder and the gate.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **NOTE, 1V/oct** | The note: the click = C3 |  |
| main | Speed | **DRIFT &lt;- -&gt; GLIDE** | Left of the centre: drift, the pitch wanders like an old oscillator (up to 25 cents). Right of it: glide between notes (up to 2 s). The centre: neither |  |
| main | Start | **FM RATIO** | FM ratio, stepped: 1/4, 1/2, 3/4, 1, 5/4, 3/2, 2, 5/2, 3, 7/2, 4, 5, 6, 7, 8 times the note. Whole numbers stay harmonic; the halves and quarters give bell-like and sub tones | **modes:** 1/4 · 1/2 · 3/4 · 1 · 5/4 · 3/2 · 2 · 5/2 · 3 · 7/2 · 4 · 5 · 6 · 7 · 8 |
| main | Size | **FM INDEX** | FM index: none → deep. The strike opens it a little more |  |
| main | Density | **FOLDS** | Folds: none → many. The folder adds harmonics, and turning it sweeps them; the strike opens it a little more |  |
| main | Overlap | **DECAY 30 ms .. 4 s** | Decay of the gate: 30 ms (a click, a pluck) → 4 s (a long ring) |  |
| main | Window | **SHAPE sine/tri/saw** | The shape before the folder: sine → triangle → saw | **modes:** sine · triangle · saw |
| main | Blend | **PEAK** | Peak: how bright the gate opens on a strike (400 Hz → 18 kHz) |  |
| main | Record | **AUTO** | Auto-strike: the gate is struck by an internal clock (alt Start = its rate) | LED: on = auto |
| main | File | **Not used** | Not used |  |
| main | Source | **INPUT** | Input: your sound (both inputs, levelled) instead of the oscillator, through the folder and the gate | LED: on = input |
| main | Reset | **STRIKE** | Strike: ping the low-pass gate. A sequencer into Pitch and a gate into Reset play it |  |
| main | Freeze | **HOLD** | Hold: the gate stays open, a drone. The knobs shape it live | LED: on = held |
| alt | Start | **Auto-strike rate** | Auto-strike rate: 1 to 16 a second | default: 1 a second |
| alt | Size | **Fold symmetry** | Fold symmetry: odd harmonics only → even ones too (a hollower → a fuller sound) | default: symmetric |
| alt | Density | **Modulator detune** | Modulator detune: up to 3 % sharp, so the FM beats and shimmers | default: exact |
| alt | Overlap | **Attack** | Attack: a ping → a slow swell (up to 0.5 s) | default: a ping |
| alt | Window | **Stereo width** | Stereo width: mono → a wide chorus | default: mono |
| alt | Blend | **Reverb** | Reverb | default: dry |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![sc_west: the knob page](docs/img/display/sc_west_knobs.png) | ![sc_west: the quick-reference card](docs/img/display/sc_west_card.png) |

</details>

<details>
<summary><b>sc_acid</b> · ACID LINE — A generative acid bassline: you play the squelch</summary>

Guide: [`19f_sc_acid.md`](docs/manual/19f_sc_acid.md) · display files: [`sc_acid.map.txt`](display/info/sc_acid.map.txt), [`sc_acid.help.txt`](display/info/sc_acid.help.txt)

**about** (top of the card): A SuperCollider bass synth that writes its own lines, in the manner of the classic silver box: 16 steps of notes, rests, accents and slides, played by one voice through a squelchy 3-pole filter. You play the filter; the line looks after itself, slowly changing until you lock it. Clock it from your rack or let it run on its own tempo.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **TRANSPOSE, 1V/oct** | Transposes the whole line (the click = C2) |  |
| main | Speed | **TEMPO** | Tempo when nothing is patched into Reset: 60 BPM at the bottom of its range, 120 at the centre, 180 at the top (16th notes); the clicks are about 101 and 133. With a clock in Reset it does nothing |  |
| main | Start | **CUTOFF** | Cutoff: dark and round anticlockwise, open and bright clockwise |  |
| main | Size | **RESONANCE** | Resonance: the squelch. Clockwise the filter rings and whistles on every note |  |
| main | Density | **ENV MOD** | Env mod: how far each note opens the filter (anticlockwise = no movement) |  |
| main | Overlap | **DECAY** | Decay: how long each note's filter sweep lasts, from a short blip to a slow wah |  |
| main | Window | **ACCENT** | Accent: how hard the accented notes hit (louder, a sharper, higher sweep). Accents close together build up, as on the original |  |
| main | Blend | **DRIVE** | Drive: clean → a distortion pedal after the filter |  |
| main | Record | **PREVIOUS** | Back to the previous line. Press again for the other one (a swap between the two) | LED: changes on each swap |
| main | File | **NEW/SCALE** | tap (button or gate): A brand-new line, in the scale you're on. The old one is kept for Record / held 1 s: The same line in the next scale: the notes keep their places, so the shape stays and the flavour changes. 17 scales in turn, then round to the first; hold again for the next | **modes:** acid minor · natural minor · phrygian · harmonic minor · phrygian dominant · hungarian minor · double harmonic · dorian · minor pentatonic · blues · in-sen · mixolydian · major pentatonic · locrian · whole tone · diminished · chromatic |
| main | Source | **INPUT** | Your input through the filter instead of the oscillator: the line's gate, envelopes and accents squelch whatever you patch in | LED: on = input |
| main | Reset | **CLOCK** | Clock: one pulse = one step (a 16th). The patch measures the clock and sends each step ahead, so steps land on the pulses despite SuperCollider's latency. No clock = its own tempo; a clock after a pause starts the line from step 1 |  |
| main | Freeze | **LOCK** | Lock the line. Unlit, the line slowly changes by itself: about one small change a bar (a note, a rest, an accent, a slide, an octave). The first step always stays the root | LED: on = locked |
| alt | Start | **Groove** | Groove: straight 16ths (every step a note) → syncopated. Turning it up adds rests, on the beats first and then the 8ths, so the notes push onto the off-beats. The first step always plays | default: straight 16ths |
| alt | Size | **Slides** | Slides: more notes glide into the next | default: as generated |
| alt | Density | **Accents** | Accents: more accented notes | default: as generated |
| alt | Overlap | **Octave jumps** | Octave jumps: more of them, and past halfway some leap two octaves | default: as generated |
| alt | Window | **Length** | Length: 16 steps → 1 | default: 16 |
| alt | Blend | **Waveform** | Waveform: saw → square | default: saw |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![sc_acid: the knob page](docs/img/display/sc_acid_knobs.png) | ![sc_acid: the quick-reference card](docs/img/display/sc_acid_card.png) |

</details>

<details>
<summary><b>sc_turntable</b> · TURNTABLE — A deck to scratch: your records</summary>

Guide: [`19g_sc_turntable.md`](docs/manual/19g_sc_turntable.md) · display files: [`sc_turntable.map.txt`](display/info/sc_turntable.map.txt), [`sc_turntable.help.txt`](display/info/sc_turntable.help.txt)

**about** (top of the card): A SuperCollider turntable. The record is one of your files or a dubplate cut from your input; the platter has a motor that takes time to spin up and slow down; Start is your hand on the record, and Reset plays scratch patterns in time. Lock a short groove, drop the needle, run it through the mixer's filter and crossfader.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **PITCH, 1V/oct** | The deck's pitch: the motor's speed (the click = normal; up an octave = twice as fast). The hand and the patterns aren't changed by it |  |
| main | Speed | **PATTERN for Reset** | Which scratch Reset plays, from the bottom of its range: baby, forward, chirp, tear, scribble, transformer, flare, crab, and random at the top | **modes:** baby · forward · chirp · tear · scribble · transformer · flare · crab · random |
| main | Start | **THE HAND** | Your hand on the record. Turn it and the record follows, at the speed and in the direction you turn (a whole turn = 1 s of record). Stop turning and after a moment the hand lets go: the platter drifts back up to motor speed, or stays still with the motor off. An LFO or envelope into Start scratches by itself |  |
| main | Size | **MOTOR** | Motor torque: anticlockwise a snappy direct drive (spins up in 0.1 s, stops in 0.3 s); clockwise a slow belt drive (2.5 s up, 4 s down) |  |
| main | Density | **LOOP** | Loop: anticlockwise the whole record plays through and round; turn it and it locks a groove starting where the needle was, shorter as you go (20 s down to 0.08 s) |  |
| main | Overlap | **WEAR** | Wear: crackle, hiss, a little wow and worn highs. The crackle and hiss move with the record, so they stop when it stops |  |
| main | Window | **FILTER** | The mixer's filter: low-pass left of centre (down to 80 Hz), off at the centre, high-pass right (up to 8 kHz) |  |
| main | Blend | **CROSSFADER** | The crossfader: the record's level, with a sharp scratch curve. The patterns cut it for chirps, flares and transforms |  |
| main | Record | **DUBPLATE** | Cut a dubplate: press, play into the input (you hear it while it cuts), press again. Up to 45 s; it goes straight onto the platter. It lasts until the next instrument load | LED: on = cutting |
| main | File | **RECORD** | tap (button or gate): The next record from the records folder onto the platter (round to the first after the last). The needle lifts and drops at the top / held 1 s: Back to your last dubplate |  |
| main | Source | **NEEDLE** | Needle drop: back to the top of the record, or of the locked groove |  |
| main | Reset | **SCRATCH** | One scratch pattern (Speed chooses it), one beat long. The beat is the time between Reset gates, so a clock into Reset scratches in time; a single press uses the last beat (half a second to start with) |  |
| main | Freeze | **MOTOR** | The motor: on, the platter spins up (Size = how fast); off, it slows to a halt like a deck switched off | LED: on = running |
| alt | Start | **Hand range** | Hand range: how much record a whole turn moves, 1 s → 4 s | default: 1 s |
| alt | Size | **Warp** | Warp: a bent record, wowing once a turn | default: flat |
| alt | Density | **Pattern length** | Pattern length: 1, 2, 3 or 4 beats. A longer pattern ignores the gates that arrive while it plays | **modes:** 1 · 2 · 3 · 4 beats<br>default: 1 beat |
| alt | Overlap | **Rumble and mains hum** | Rumble and mains hum | default: none |
| alt | Window | **Filter resonance** | Filter resonance | default: gentle |
| alt | Blend | **Your input under the record** | Your input under the record | default: none |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![sc_turntable: the knob page](docs/img/display/sc_turntable_knobs.png) | ![sc_turntable: the quick-reference card](docs/img/display/sc_turntable_card.png) |

</details>

<details>
<summary><b>sc_tapedeck</b> · TAPE DECK — A tape machine for your input, with a loop that wears away</summary>

Guide: [`19h_sc_tapedeck.md`](docs/manual/19h_sc_tapedeck.md) · display files: [`sc_tapedeck.map.txt`](display/info/sc_tapedeck.map.txt), [`sc_tapedeck.help.txt`](display/info/sc_tapedeck.help.txt)

**about** (top of the card): A SuperCollider tape machine for your input. Everything you play runs through the tape: drive, wow, flutter, age, hiss and dropouts, in the character of five machines. Stop the tape and the sound winds down; start it and it winds back up. Record makes a tape loop that plays round and round and wears a little more on every pass, until it crumbles away.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **LOOP SPEED, 1V/oct** | The loop's tape speed: pitch and speed together, like a varispeed (the click = normal) |  |
| main | Speed | **MOTOR** | The motor: how fast the tape stops and starts, snappy (0.15 s) → slow (3 s) |  |
| main | Start | **DRIVE** | Drive: clean → hot, saturated tape (the type sets how easily it breaks up) |  |
| main | Size | **WOW** | Wow: the slow pitch drift of a stretched tape or an uneven capstan |  |
| main | Density | **FLUTTER** | Flutter: the fast shimmer of a worn mechanism |  |
| main | Overlap | **WEAR** | Wear: how fast the loop decays on each pass (highs fade, it saturates, holes appear and grow). Fully anticlockwise it never wears |  |
| main | Window | **AGE** | Age: bright new tape → dull and worn; a little more hiss with it |  |
| main | Blend | **MIX** | Mix: your input through the tape ↔ the loop |  |
| main | Record | **LOOP** | The loop: press to start recording, press again to close it. It plays round and round and wears (Overlap). Up to 60 s (alt Overlap shortens the limit). A new recording replaces the loop |  |
| main | File | **TAPE** | Tape type, in turn: reel-to-reel (clean, wide), cassette (the one it loads with), VHS (dull, wobbly), dictaphone (thin, hissy, mono), wire recorder (ancient, distorted, mono) | **modes:** reel-to-reel · cassette · VHS · dictaphone · wire recorder |
| main | Source | **OVERDUB** | Overdub: your input is recorded onto the loop as it goes round, wearing with it | LED: on = overdubbing |
| main | Reset | **GLITCH** | A glitch: a dropout, a crinkle or a skip, chosen at random. A clock into Reset = rhythmic tape damage |  |
| main | Freeze | **RUN/STOP** | The transport. On, the tape runs (the deck loads stopped: press it to start). Off, the sound winds down to a halt; on again, it winds back up and catches up with your input | LED: on = running |
| alt | Start | **Hiss** | Hiss | default: the type's own |
| alt | Size | **Dropouts** | Dropouts: crinkled tape, the sound dipping out now and then | default: none |
| alt | Density | **Compression** | Compression: the glue of tape | default: none |
| alt | Overlap | **Loop length limit** | Loop length limit: 60 s → 2 s (a recording closes by itself at the limit) | default: 60 s |
| alt | Window | **Stereo** | Stereo: the type's width → mono, like one head | default: the type's |
| alt | Blend | **Echo** | Echo: a tape delay on your input | default: none |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![sc_tapedeck: the knob page](docs/img/display/sc_tapedeck_knobs.png) | ![sc_tapedeck: the quick-reference card](docs/img/display/sc_tapedeck_card.png) |

</details>

<details>
<summary><b>sc_cmdloop</b> · COMMAND LOOPER — A looper played by a sequence of commands</summary>

Guide: [`19i_sc_cmdloop.md`](docs/manual/19i_sc_cmdloop.md) · display files: [`sc_cmdloop.map.txt`](display/info/sc_cmdloop.map.txt), [`sc_cmdloop.help.txt`](display/info/sc_cmdloop.help.txt)

**about** (top of the card): A SuperCollider looper that plays itself. The loop, a grab of your input or a file from the stick, is cut into 16 slices a bar, and on every step of the clock a command tells the play head what to do with its slice: play it, reverse it, half or double its speed, skip ahead, stutter, go back to the start, hold, or mute. Sixteen programs from gentle to wild, mutation on top, and every step starts on the grid, so it never drifts out of time.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **TRANSPOSE, 1V/oct** | Transpose (the click = normal). Each step starts on the grid, so the loop stays in time |  |
| main | Speed | **TEMPO** | Tempo when nothing is patched into Reset: 60 BPM at the bottom, 120 at the centre, 180 at the top |  |
| main | Start | **PROGRAM** | Program 1 to 16, gentle → wild: 1 plays plainly; 2 reverses every fourth step; then half-speed drops, stutters, jumps back, double-time flurries, a reversed beat, stutters and skips, gating, speed games, skips, heavy stutter, holds and reverses, everything in pairs, cycling chaos; 16 = new random commands every bar | **modes:** 1 plain · 2 every 4th step reversed · half-speed drops · stutters · jumps back · double-time flurries · a reversed beat · stutters and skips · gating · speed games · skips · heavy stutter · holds and reverses · everything in pairs · cycling chaos · 16 new random commands every bar |
| main | Size | **STEP** | Step: how long each command lasts: a 16th, an 8th, a quarter or a half note | **modes:** a 16th · an 8th · a quarter · a half note |
| main | Density | **MUTATION** | Mutation: random commands replace steps of the program. Fully anticlockwise = the program as it is |  |
| main | Overlap | **REPEAT size** | Repeat size: the slice a "repeat" step stutters, from a 32nd to a quarter note |  |
| main | Window | **TRANSITIONS** | Transitions: instant jumps between speeds ↔ tape-like ramps; and the edges from sharp to soft |  |
| main | Blend | **MIX** | Mix: your input ↔ the looper |  |
| main | Record | **GRAB** | Grab 1, 2 or 4 bars of your input (alt Start), starting at the next bar line. It becomes the loop when it ends |  |
| main | File | **FILE** | tap (button or gate): The next file from the records folder / held 1 s: Back to your last grab |  |
| main | Source | **BYPASS** | Bypass: the plain loop in time, no commands | LED: on = bypass |
| main | Reset | **CLOCK** | Clock: one pulse = a 16th. No clock = its own tempo; a clock after a pause starts again from step 1 |  |
| main | Freeze | **LOCK** | Lock the sequence: the mutations stop changing (Density still adds or removes them) | LED: on = locked |
| alt | Start | **Grab length** | Grab length: 1, 2 or 4 bars | **modes:** 1 · 2 · 4 bars<br>default: 1 bar |
| alt | Size | **Swing** | Swing | default: straight |
| alt | Density | **Which commands mutation uses** | Which commands mutation uses: all → speed only (play, reverse, half, double) | default: all |
| alt | Overlap | **Loop length** | Loop length: the whole loop → its first beat | default: whole |
| alt | Window | **Filter** | Filter: low-pass left of centre, off at the centre, high-pass right | default: off |
| alt | Blend | **How quiet a "mute" is** | How quiet a "mute" is: silence → half level | default: silence |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![sc_cmdloop: the knob page](docs/img/display/sc_cmdloop_knobs.png) | ![sc_cmdloop: the quick-reference card](docs/img/display/sc_cmdloop_card.png) |

</details>

<details>
<summary><b>sc_multisample</b> · SAMPLE PLAYER — Your sample sets played on V/oct</summary>

Guide: [`19j_sc_multisample.md`](docs/manual/19j_sc_multisample.md) · display files: [`sc_multisample.map.txt`](display/info/sc_multisample.map.txt), [`sc_multisample.help.txt`](display/info/sc_multisample.help.txt)

**about** (top of the card): A SuperCollider multisample player. Each instrument is a folder of samples on the stick, one file per note (and per loudness, and per take); a gate on Reset plays a note at Pitch, 1V/oct, up to eight at once. Velocity picks the take and the tone, notes without a sample are pitched from the nearest one, and Record turns your input into an instrument on the spot.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **NOTE, 1V/oct** | The note, in semitones (the click = C3). It's read 12 ms after the gate, so a sequencer's pitch that changes with its gate is the one that plays |  |
| main | Speed | **OCTAVE** | Octave: none between the clicks; one and two octaves down anticlockwise, up clockwise |  |
| main | Start | **SAMPLE START** | Where in the sample each note starts: the beginning, up to 90 % of the way in |  |
| main | Size | **RELEASE** | Release: 20 ms to 5 s, also for notes already sounding |  |
| main | Density | **VELOCITY** | Velocity, read at each note: which loudness layer plays, how loud (30 dB from softest to loudest) and how bright. A CV into Density gives per-note dynamics |  |
| main | Overlap | **ATTACK** | Attack: 1 ms to 2 s |  |
| main | Window | **TONE** | Tone: a low-pass filter, dark to fully open; softer notes are darker (two octaves at velocity 0). It follows the knob in sounding notes too |  |
| main | Blend | **SPACE** | Space: dry to a big room |  |
| main | Record | **SAMPLE** | Sample your input: press, play (you hear it), press again. Up to 20 s; it becomes an instrument tuned to Pitch's note, so play the note Pitch shows. It lasts until the next instrument load; File moves on from it. If nothing reached the input (nothing patched), the sample is dropped and the instrument stays | LED: on = sampling |
| main | File | **NEXT INSTR** | tap (button or gate): The next instrument in samples (round to the first after the last). The old one plays on until the new one has loaded (a big set takes a few seconds); taps meanwhile count, so three taps go three sets on / held 1 s: The previous instrument |  |
| main | Source | **ROUND ROBIN** | Round robin: on, each repeat of a note takes the next _rr take; off, always the first | LED: on = round robin |
| main | Reset | **NOTE** | Plays a note at Pitch. Held, it sustains; released, it fades with Size (firmware uf2_16; on older firmware each gate plays the whole sample). Eight voices: a ninth note takes the oldest | small print: gate |
| main | Freeze | **SUSTAIN PEDAL** | The sustain pedal: while it's on, notes ring on after their gates; off, they fade | LED: on = pedal down |
| alt | Start | **Loop sustain** | Loop sustain: off, then held notes loop the end of the sample, a long loop (60 %) down to a short one (5 %) | default: off |
| alt | Size | **Voices** | Voices: 8 down to 1 (one voice = each note cuts the last) | default: 8 |
| alt | Density | **Velocity curve** | Velocity curve: even, to steep (soft notes much softer) | default: even |
| alt | Overlap | **Detune and spread** | Detune and spread: each note a little off pitch (up to 30 cents) and placed across the stereo field | default: none |
| alt | Window | **Filter resonance** | Filter resonance | default: none |
| alt | Blend | **Your input mixed in** | Your input mixed in | default: none |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![sc_multisample: the knob page](docs/img/display/sc_multisample_knobs.png) | ![sc_multisample: the quick-reference card](docs/img/display/sc_multisample_card.png) |

</details>

<details>
<summary><b>sc_spectral</b> · SPECTRAL CLOUDS — Spectral Clouds+ rebuilt without the clicks</summary>

Guide: [`19k_sc_spectral.md`](docs/manual/19k_sc_spectral.md) · display files: [`sc_spectral.map.txt`](display/info/sc_spectral.map.txt), [`sc_spectral.help.txt`](display/info/sc_spectral.help.txt)

**about** (top of the card): The same instrument as the Pd spectral (Spectral Clouds+, after Spectral Clouds / your WorkshopSpectral), with the same panel and the same sound, rebuilt in SuperCollider on our own SpecBands UGen. The Pd version did all its spectral work in one burst every 10.7 ms and clicked on the module; this one spreads the work evenly. Your input is split into log-spaced bands, each with a random gain, and a probability threshold shuts the quiet ones: moving holes carved through the spectrum. Freeze, sealed freeze, gather, re-capture, spectral pitch on V/oct, band drift, stereo spread and a tape delay. It needs the sc_runtime.tgz on the stick that carries SpecBands.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **SPECTRAL PITCH** | Spectral pitch, −36 to +24 semitones (click = no shift). On a sealed freeze, a playable chord |  |
| main | Speed | **DRIFT** | Drift: the hole pattern climbs (right) or falls (left) through the spectrum and wraps round; centre = still, further = faster |  |
| main | Start | **RE-ROLL RATE** | Re-roll rate: anticlockwise = only on Reset; turning up = new gains on their own, from about every 3 s to every frame |  |
| main | Size | **BANDS 4..128** | Bands: 4 (broad sweeps, like a random multiband gate) to 128 (fine, comb-like shimmer) |  |
| main | Density | **PROBABILITY** | Probability: how many bands are open. Low = sparse ringing bands; noon = your sound with holes; high = nearly the full sound |  |
| main | Overlap | **TEXTURE** | Texture: phase scramble. Transients smear into a wash and the image widens |  |
| main | Window | **SMOOTHING** | Smoothing: anticlockwise = the gains snap; then 50 ms to 3 s morphs between gain patterns |  |
| main | Blend | **dry &lt;-&gt; wet** | Dry ↔ wet (both delayed the same, so any mix is clean) |  |
| main | Record | **GATHER** | Gather: keep the loudest of what is held and what comes in, fading slowly. With Freeze on, new sound adds to the hold | LED: on = gathering |
| main | File | **RECAPTURE** | Re-capture: the current input becomes the held spectrum, without unfreezing |  |
| main | Source | **SEALED** | Sealed: a frozen sound keeps its own phases and rings on by itself. Hold Source for the alt layer | LED: on = sealed |
| main | Reset | **RE-ROLL** | Re-roll every band gain now. Clock it (Start anticlockwise) for rhythmic patterns |  |
| main | Freeze | **FREEZE** | Freeze the spectrum: the magnitudes hold, the phase comes from the live input | LED: on = frozen |
| alt | Start | **Stereo spread** | Stereo spread: the left and right band patterns drift apart | default: linked |
| alt | Size | **Gather decay** | Gather decay: about 1 s (anticlockwise) to 60 s (clockwise) to silence | default: ~8 s |
| alt | Density | **Tape wow** | Tape wow | default: light |
| alt | Overlap | **Tape feedback** | Tape feedback | default: about 0.4 |
| alt | Window | **Tape time** | Tape time, 25 ms to 2 s | default: 224 ms |
| alt | Blend | **Tape mix** | Tape mix (anticlockwise = off) | default: off |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![sc_spectral: the knob page](docs/img/display/sc_spectral_knobs.png) | ![sc_spectral: the quick-reference card](docs/img/display/sc_spectral_card.png) |

</details>

<details>
<summary><b>sc_mainspring</b> · MUSIC BOX — A clockwork music box for your MIDI files</summary>

Guide: [`19l_sc_mainspring.md`](docs/manual/19l_sc_mainspring.md) · display files: [`sc_mainspring.map.txt`](display/info/sc_mainspring.map.txt), [`sc_mainspring.help.txt`](display/info/sc_mainspring.help.txt)

**about** (top of the card): A SuperCollider music box. A MIDI file is the pattern of pins on its cylinder; you drive the mechanism (wind the spring, turn the crank, or let a motor run it) and shape the tines it plucks. Every note is a strike on a tine that rings until its energy is gone, from soft wood to glass, bells and heavy metal. Rake the chords into strums, let the mechanism wobble and hesitate like an old box, or let the spring run down mid-tune.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **TUNING, 1V/oct** | Tuning, in semitones (the click = as written). Playback speed never changes it |  |
| main | Speed | **WIND the spring / CRANK** | Clockwise winds the mainspring (ratchet clicks; past full the clutch slips), anticlockwise lets it down. In Crank, it is the crank: the faster you turn, the faster it plays, backwards too |  |
| main | Start | **SPEED 0.1x .. 1x .. 4x** | Playback speed: 0.1x (fully anticlockwise), 1x the file's own tempo at noon (a small dead zone), 4x (fully clockwise). The file's tempo changes are kept |  |
| main | Size | **RAKE** | Rake: chords become strums. Noon: notes together (a small dead zone). Anticlockwise: high notes first, down to the low ones; clockwise: low to high. Up to 250 ms across a chord; single notes are never moved |  |
| main | Density | **INSTABILITY** | Mechanical instability: the cylinder's speed wanders and flutters, it hesitates now and then (a small knock), strikes drift in strength and bent pins land a little early or late. Fully anticlockwise: exactly the file |  |
| main | Overlap | **RING** | How long the tines ring: short muted plinks to several seconds |  |
| main | Window | **MATERIAL** | Material, a smooth sweep through six: wood, kalimba, music box (11 o'clock), glass, bell, heavy metal | **modes:** wood · kalimba · music box · glass · bell · heavy metal |
| main | Blend | **MECHANISM noises** | The mechanism's noises: the ratchet, gear ticks, the governor's fan, the spring creaking, scraping when it is unstable, the pins, the last click when the spring runs out. Fully anticlockwise: none |  |
| main | Record | **DRIVE** | The next transport: Governed, Ungoverned, Crank, Motor, round again. It loads in Governed | **modes:** Governed · Ungoverned · Crank · Motor<br>LED: flips with each press (it doesn't show which) |
| main | File | **NEXT FILE** | tap: The next MIDI file (from the start; the spring keeps its energy) / held 1 s: The previous file |  |
| main | Source | **LOOP** | tap (button or gate): Loop: lit = the file goes round again, unlit = it plays once and stops at the end | LED: lit = loop<br>small print: lit |
| main | Reset | **TO THE START** | Back to the start of the file. The spring keeps its energy |  |
| main | Freeze | **PAUSE** | Pause: the cylinder stops where it is, the tines ring out, the spring keeps its energy | LED: lit = paused |
| alt | Pitch | **Tine tuning imperfection** | Tine tuning imperfection: each tine its own error (up to 35 cents), the same every time, plus a very slow drift | default: in tune |
| alt | Speed | **The module's input gain** | The module's input gain, as always |  |
| alt | Start | **Inertia** | Inertia: light (speed changes at once) to heavy (it takes seconds to speed up and slow down; the crank feels like a flywheel) | default: light |
| alt | Size | **Rake irregularity** | Rake irregularity: each pin early or late and each tine stiffer or softer, the same on every pass; chords spread raggedly even with no rake | default: regular |
| alt | Density | **Drift speed** | Drift speed: how fast the instability moves, slow drifts to quick flutter | default: slow |
| alt | Overlap | **Sympathetic resonance** | Sympathetic resonance: a strike sets related tines ringing softly (octaves, fifths, fourths, thirds, neighbours) | default: none |
| alt | Window | **Inharmonicity** | Inharmonicity: the overtones pulled away from their usual places (the pitch stays) | default: none |
| alt | Blend | **Spring capacity** | Spring capacity: a full wind lasts 60 s to 10 min of music at 1x | default: 60 s |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![sc_mainspring: the knob page](docs/img/display/sc_mainspring_knobs.png) | ![sc_mainspring: the quick-reference card](docs/img/display/sc_mainspring_card.png) |

</details>

<details>
<summary><b>sc_clockwork</b> · WIND-UP MACHINE — Two clockwork mechanisms you wind by hand, coupled or apart, that run down on their own</summary>

Guide: [`19m_sc_clockwork.md`](docs/manual/19m_sc_clockwork.md) · display files: [`sc_clockwork.map.txt`](display/info/sc_clockwork.map.txt), [`sc_clockwork.help.txt`](display/info/sc_clockwork.help.txt)

**about** (top of the card): A SuperCollider instrument with two clockwork mechanisms: A on the left, B on the right. You give it energy, not notes. Wind A with Speed and B with Pitch. Each spring turns a pinned cylinder against friction and a governor or escapement, and the pins strike, blow or rub whatever the machine is made of. Couple the two and they pull on each other: they fall into step, knock against each other or one winds the other. Left alone, both run down, slow, stumble and stop with a last click.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **WIND B** | Winds B, the same way. The knob doesn't transpose (uf2_18 holds it at the click) / 1 V/oct jack: Transposes every pitched machine (the encoder doesn't) |  |
| main | Speed | **WIND A** | Winds A: clockwise winds its mainspring (ratchet clicks; past full the clutch slips), anticlockwise lets it down. About 300 steps from empty to full |  |
| main | Start | **RATE A** | A's escapement rate: how fast its governor lets the cylinder turn, from a slow crawl (fully anticlockwise) to about six times noon's speed. For machines without a governor (the tin automaton) it sets how freely the cylinder spins |  |
| main | Size | **RATE B** | B's escapement rate, the same. Set it apart from Start and the two cylinders drift against each other |  |
| main | Density | **PINS on the cylinders** | Pins on the cylinders: one (fully anticlockwise) to 32 on A, B three quarters of that. Turning it up adds pins and keeps the ones you already have where they are |  |
| main | Overlap | **COUPLING** | Coupling between A and B: off at 0 (they run on their own), up to locked together. Coupling only moves energy between the springs or loses it; it never adds any. It draws the two sides of the stereo in a little too |  |
| main | Window | **MATERIAL** | The material, a smooth sweep through each machine's own range |  |
| main | Blend | **FRICTION** | Friction: low = the cylinders run freely and the mechanism is quiet; high = they drag, the spring runs down sooner, and the mechanism's noises (gears, scraping, the escapement) come up. It also sets how loud the winding is (the ratchet, the clutch slipping, letting down): silent fully anticlockwise, loud fully clockwise |  |
| main | Record | **NEW PINS** | New pin patterns: new notes and rhythms on both cylinders (the same machine and note set) / A gate in the jack winds A (a dose of 24 steps, about 8 %); the jack doesn't make new patterns | LED: flips with each press |
| main | File | **NEXT MACHINE** | tap: The next machine, round again. The springs keep their energy / held 1 s: The next note set / A gate in the jack winds B (24 steps, about 8 %) | **modes:** music box · clock tower · broken clock · mechanical birds · tin automaton · flywheel · clocks · clatter |
| main | Source | **INPUT RINGS** | tap: Input: lit = the audio input rings the machine's resonators, tuned to the pins' notes | LED: lit = input on |
| main | Reset | **TO THE START** | Both cylinders back to their starting positions. The springs keep their energy |  |
| main | Freeze | **STOP** | Stops the escapements: the cylinders hold where they are, the springs keep their energy, the resonances ring out | LED: lit = stopped |
| alt | Pitch | **Common tuning** | Common tuning: the key of both cylinders, 0 to 12 semitones up | default: C |
| alt | Speed | **The module's input gain** | The module's input gain, as always |  |
| alt | Start | **A's gear ratio** | A's gear ratio, 1:1 to 1:6: higher = each wind lasts up to six times longer, but the torque is weaker (a weak spring can't turn it at all) | default: 1:1 |
| alt | Size | **B's gear ratio** | B's gear ratio, the same | default: 1:1 |
| alt | Density | **Pin distribution** | Pin distribution, a morph: even, repeating, clustered, irregular | **modes:** even · repeating · clustered · irregular<br>default: even |
| alt | Overlap | **Coupling character** | Coupling character, a morph: elastic (pulls them into step, slips if forced), gear with backlash (engages, knocks, skips teeth), friction clutch (drags), counter-rotating (each pushes the other backwards: the stronger spring winds the weaker) | **modes:** elastic · gear with backlash · friction clutch · counter-rotating<br>default: elastic |
| alt | Window | **Resonator damping** | Resonator damping: long rings to short, muted strikes | default: long |
| alt | Blend | **Spring capacity** | Spring capacity: a full wind lasts 40 to 400 turns of the cylinder | default: 40 turns |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![sc_clockwork: the knob page](docs/img/display/sc_clockwork_knobs.png) | ![sc_clockwork: the quick-reference card](docs/img/display/sc_clockwork_card.png) |

</details>

<details>
<summary><b>sc_hindsight</b> · TIME MACHINE — The last 30 minutes of your input, always recorded</summary>

Guide: [`19n_sc_hindsight.md`](docs/manual/19n_sc_hindsight.md) · display files: [`sc_hindsight.map.txt`](display/info/sc_hindsight.map.txt), [`sc_hindsight.help.txt`](display/info/sc_hindsight.help.txt)

**about** (top of the card): A SuperCollider instrument that always records the last 30 minutes of the stereo input, in RAM. The input passes through live; a playhead travels back into the past and plays on from there, and Blend mixes the two, so you can play over your own past. Jog the playhead with the Pitch encoder, loop a moment with Record, and save it to the stick with File.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **JOG, jack = transpose 1V/oct** | Jog: clockwise moves the playhead later (towards now), anticlockwise earlier. You hear it scrub, like a tape reel under your hand, and it settles where you stop. Spin it fast and each step goes further. A long jog jumps most of the way and scrubs the rest / 1 V/oct jack: Transposes the past without changing its speed (a pitch shifter), so the playhead stays where it is in time. Nothing patched = no change |  |
| main | Speed | **TAPE SPEED** | Tape speed: 1x anywhere between the clicks. Clockwise of them, up to 2x (pitch rises with speed, as on tape): it catches up with now and becomes live. Anticlockwise, it slows to a stop, then plays backwards, down to -2x at the end |  |
| main | Start | **HOW FAR BACK** | How far back the playhead is: now (fully anticlockwise), about 5 seconds at 9 o'clock, a minute at noon, about 7 minutes at 3 o'clock, 30 minutes fully clockwise (most of the travel is the recent past). Turning it jumps there with a short crossfade; then the past plays on from that moment. A CV in Start scans the past. Small wobbles are ignored |  |
| main | Size | **LOOP SIZE** | Loop size: the marked loop shrunk from its in point to 1/2, 1/4, 1/8 or 1/16 for stutters. Fully clockwise = the whole loop as marked |  |
| main | Density | **GHOSTS** | Ghosts: faint echoes from further back join the playhead, four of them, each quieter and darker (memories bleeding in). Off fully anticlockwise. Their spacing is alt Density |  |
| main | Overlap | **AGE** | Age: the further back the playhead is, the more worn the past sounds: duller, with wow. Fully anticlockwise = perfect recall. Hiss is alt Overlap |  |
| main | Window | **TONE** | Tone of the past: dark (anticlockwise), flat at noon, bright (clockwise) |  |
| main | Blend | **LIVE / PAST** | Live / past: fully anticlockwise = only the live input, fully clockwise = only the playhead |  |
| main | Record | **IN/OUT** | First press: marks the in point. Second press: marks the out point, and the span between loops. Third press: loop off, the playhead plays on from where it is | LED: flips with each press |
| main | File | **SAVE** | Save: the loop if there is one, otherwise the last minute up to the playhead, to hindsight/hs_001.wav, hs_002.wav, ... on the stick (stereo, 24-bit, at most 10 minutes). A short high tick when it's written, two low ticks if there was nothing to save or it failed / A gate saves too, at most once every 30 seconds |  |
| main | Source | **PROTECT** | tap: Protect: lit = recording stops, so the tape you have is kept (it won't be overwritten while you look for the good bit). The input still passes through live / Protect while the gate is high | LED: lit = protected |
| main | Reset | **NOW** | Back to now (live). While looping: back to the loop's start, so a clock into Reset keeps a loop in time |  |
| main | Freeze | **PAUSE** | Pause the playhead: a short tape stop, then silence. Press again and the past plays on from where it stopped (now further behind) / Paused while the gate is high | LED: lit = paused |
| alt | Pitch | **Fine tune of the transpose** | Fine tune of the transpose, ±1 semitone (in tune at its centre) | default: in tune |
| alt | Speed | **The module's input gain** | The module's input gain, as always |  |
| alt | Start | **Start's range** | Start's range: its full travel covers 30 minutes (anticlockwise third), 5 minutes (middle) or 1 minute (clockwise third): zoom in for precise cueing | default: 30 min |
| alt | Size | **Loop seam** | Loop seam: the crossfade where the loop goes round, 10 to 200 ms | default: 17 ms |
| alt | Density | **Ghost spacing** | Ghost spacing: close (0.15 s, a slapback) to minutes apart (3 min) | default: 1.8 s |
| alt | Overlap | **Hiss** | Hiss: how much tape hiss the age adds (more, the further back) | default: none |
| alt | Window | **Jog sensitivity** | Jog sensitivity: how far one step of the Pitch encoder moves, fine (25 ms) to coarse (2 s) | default: 42 ms |
| alt | Blend | **The past's level** | The past's level, up to +6 dB | default: 0 dB |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![sc_hindsight: the knob page](docs/img/display/sc_hindsight_knobs.png) | ![sc_hindsight: the quick-reference card](docs/img/display/sc_hindsight_card.png) |

</details>

<details>
<summary><b>sc_steamworks</b> · STEAMPUNK MACHINE — A steampunk clockwork machine</summary>

Guide: [`19o_sc_steamworks.md`](docs/manual/19o_sc_steamworks.md) · display files: [`sc_steamworks.map.txt`](display/info/sc_steamworks.map.txt), [`sc_steamworks.help.txt`](display/info/sc_steamworks.help.txt)

**about** (top of the card): A SuperCollider instrument that is all machine: clunks, scrapes, ticks, cranks, ratchets, chains and hammers, and nothing tuned. Twelve kinds of metal part (escapement pallets, gear teeth, pawls, an iron crank, levers, cam followers, an anvil hammer, chains, valve tappets, latches, loose bolts) hang off one shaft through gears, so the machine's rhythm repeats every few turns the way a real one does. Every hit is one of eight versions of its part, a little faster or slower, softer or harder, so it never sounds like a sample on repeat. Speed drives the engine, Blend brings in the scraping, Source opens the steam valve, and File swaps the whole machine.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **PART SIZE** | The size of the parts, not a note: anticlockwise = big, heavy parts (darker, slower rings), clockwise = small ones (brighter, quicker). The click = as built. The jack follows 1 V/oct (an octave up = half the size) |  |
| main | Speed | **ENGINE SPEED** | The engine's speed. The flywheel takes a moment to follow, so it winds up and runs down like a heavy machine. Fully anticlockwise = stopped. Noon is a steady working pace, fully clockwise is flat out |  |
| main | Start | **GEARBOX** | The gearbox, three gears with a clunk as they change: even (every gear ratio a power of two: a square, marching rhythm) / as built (noon: the machine as designed) / odd (ratios of 3, 5 and 7: polyrhythms that take longer to come round) | **modes:** even · as built · odd |
| main | Size | **HOUSING** | The housing: fully anticlockwise = close up and dry, fully clockwise = a great iron engine house with its own boom and echo |  |
| main | Density | **MECHANISMS** | How many of the machine's ten mechanisms are engaged: two (the main ones) to all ten. Each machine adds them in order of importance |  |
| main | Overlap | **WEAR** | Wear: 0 = precise; up = sloppy timing, missed teeth, parts bouncing, and loose bolts and chains rattling while it runs |  |
| main | Window | **METAL** | The metal: brass (warm, fully anticlockwise), steel (bright, noon), cast iron (dark, heavy, dead, fully clockwise) | **modes:** brass · steel · cast iron |
| main | Blend | **FRICTION** | Friction: fully anticlockwise = well oiled (only the hits); up = slides scraping on every stroke, the gears grinding, and the brake scraping when you stop it |  |
| main | Record | **NEW CAMS** | New cam patterns: the same machine, new rhythms on its mechanisms (with a lever's clack) | LED: flips with each press |
| main | File | **NEXT MACHINE** | tap: The next machine, round again / held 1 s: The previous machine | **modes:** clockwork · steam engine · trip hammer · loom · difference engine · automaton |
| main | Source | **STEAM** | tap: The steam valve: lit = a chuff on every piston stroke, leaks hissing, and the engine runs a little faster and hits harder | LED: lit = steam on |
| main | Reset | **CLUTCH** | The clutch: every wheel back in step, with a slam. A clock into the jack keeps the machine in step with it |  |
| main | Freeze | **BRAKE** | The brake: it scrapes to a stop in about half a second (louder with Blend up). Off again: it spins back up | LED: lit = braking |
| alt | Speed | **The module's input gain** | The module's input gain, as always (Steamworks doesn't use the input) |  |
| alt | Start | **Cam slip** | Cam slip: the patterns drift, a step coming or going now and then (0 = fixed) | default: fixed |
| alt | Blend | **Steam pressure** | Steam pressure: how loud the steam is and how hard it drives the engine | default: normal |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![sc_steamworks: the knob page](docs/img/display/sc_steamworks_knobs.png) | ![sc_steamworks: the quick-reference card](docs/img/display/sc_steamworks_card.png) |

</details>

<details>
<summary><b>sc_harmonium</b> · HARMONIUM — A reed organ</summary>

Guide: [`19p_sc_harmonium.md`](docs/manual/19p_sc_harmonium.md) · display files: [`sc_harmonium.map.txt`](display/info/sc_harmonium.map.txt), [`sc_harmonium.help.txt`](display/info/sc_harmonium.help.txt)

**about** (top of the card): A SuperCollider harmonium. The buttons hold drone notes (a pedal, a tonic, a fifth ...), Pitch plays a solo melody over them, as on a hurdy-gurdy, and the bellows breathe: steady wind, pumping at a speed, or a push for every gate in Reset. The wind is what you hear in the reeds: pump harder and they get louder and buzzier, let it sag and they soften, and below a certain pressure they stop speaking at all.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **MELODY** | 1 V/oct jack: The melody (solo): one note at a time, in semitone keys. It sounds all the time; each new note is a key change (the old reed stops as the new one speaks, with a soft key knock). 0 V = the key's tonic at middle C / Transposes the melody, as on every instrument; the click puts it back on the tonic |  |
| main | Speed | **PUMPING** | Pumping. Between the two clicks: steady wind, as from an electric blower. Anticlockwise of them: one hand on a bellows, deep swells with a breath at each refill. Clockwise of them: two foot pedals into a reservoir, smooth with a gentle pulse. The further out, the faster (a slow stroke every 4 s just past a click, about one a second a third of the way, a 7 Hz bellows shake at the end) |  |
| main | Start | **MELODY IN THE SCALE** | The melody walked through the drone set's scale, two octaves up from the tonic (CV too, so any CV plays in the scale). Leave it fully anticlockwise when a sequencer plays Pitch |  |
| main | Size | **DRONE SET** | Drone set: which notes the four drone buttons give, and the scale Start walks | **modes:** Sa Pa · Sa Ma · Sa Ni · major · minor · open fifths · Bhairav · quartal |
| main | Density | **STOPS** | Stops: which reeds sound for every key. More stops = fuller and louder | **modes:** 8' · 8' + celeste · 16' + 8' · 8' + 4' · 16' + 8' + 4' · full |
| main | Overlap | **PUMP DEPTH** | Pump depth: how much of the wind comes from the pumping. Fully anticlockwise = steady wind whatever you do; fully clockwise = all of it, so when the pumping stops the harmonium runs out of air |  |
| main | Window | **SWELL** | The swell shutter: closed (anticlockwise: dark, distant, quieter) to open (bright, close) |  |
| main | Blend | **DRONES / MELODY** | Balance: drones only (fully anticlockwise), both full at noon, the melody only (fully clockwise) |  |
| main | Record | **PEDAL** | Drone 1, the pedal: an octave below the others / That drone sounds while the gate is high (as well as the button: a lit drone stays on). A sequencer can play the drones as chords | LED: lit = sounding |
| main | File | **DRONE 2** | Drone 2 | LED: lit = sounding |
| main | Source | **DRONE 3** | tap: Drone 3 (hold Source for the alt layer: that doesn't change it) | LED: lit = sounding |
| main | Reset | **BELLOWS** | A bellows stroke: it pushes for as long as the gate is high (or the button is held), at least 0.12 s. While gates keep coming they pump the bellows instead of Speed; 4 seconds after the last one, Speed takes over again |  |
| main | Freeze | **DRONE 4** | Drone 4 | LED: lit = sounding |
| alt | Pitch | **Tune** | Tune: up to a semitone sharp (to tune flat, set the key a semitone down and tune up) | default: in tune |
| alt | Speed | **The module's input gain** | The module's input gain, as always (no input is used) |  |
| alt | Start | **Width** | Width: the drones and the celeste spread across the stereo field (0 = mono) | default: half |
| alt | Size | **Key** | Key, 12 zones: C, C#, D, D#, E, F, F#, G, G#, A, A#, B. The drones and the melody move together | **modes:** C · C# · D · D# · E · F · F# · G · G# · A · A# · B<br>default: C |
| alt | Density | **Celeste** | Celeste: how sharp the celeste reed is, 2 to 30 cents (slow to fast beating) | default: 7 cents |
| alt | Overlap | **Reed breath** | Reed breath: air noise in the reeds and the chiff as each one starts to speak | default: a little |
| alt | Window | **Room** | Room | default: a little |
| alt | Blend | **Key and bellows noises** | Key and bellows noises: key knocks, stop knobs, the valves and the air while pumping | default: a little |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![sc_harmonium: the knob page](docs/img/display/sc_harmonium_knobs.png) | ![sc_harmonium: the quick-reference card](docs/img/display/sc_harmonium_card.png) |

</details>

<details>
<summary><b>sc_interferometer</b> · LOCK-IN AMP — A spectral interferometer</summary>

Guide: [`19q_sc_interferometer.md`](docs/manual/19q_sc_interferometer.md) · display files: [`sc_interferometer.map.txt`](display/info/sc_interferometer.map.txt), [`sc_interferometer.help.txt`](display/info/sc_interferometer.help.txt)

**about** (top of the card): A SuperCollider instrument built on the ideas behind a lock-in amplifier: a reference oscillator in quadrature (a cosine and a sine from one phase) multiplies the sound, shifts it, listens for one frequency in it, and a resonant band-pass picks out a band. A feedback loop sends the result back through the filter and the shifter, so every pass shifts and filters it again. Five modes on Window: stereo ring modulation, true frequency shifting, recursion, lock-in detection and a pingable resonator. With no input, Reset pings it and Blend lets the ping grow into a sustained sound.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **FINE** | 1 V/oct jack + the encoder: Fine tuning and 1 V/oct on the reference: +1 V doubles it, −1 V halves it, whichever direction. The click = no change. At 0 Hz Pitch does nothing |  |
| main | Speed | **REFERENCE** | The reference frequency, with a sign. The centre is exactly 0 Hz: no shift, no ring modulation (the sound passes unchanged). Clockwise shifts up, anticlockwise shifts down. A slow curve: ±5 Hz at the clicks, ±141 Hz halfway out, ±1 kHz three quarters out, ±4 kHz at the ends. The click flips the direction (from +5 Hz to −5 Hz and back). Speed is remembered from the last instrument, so it may load already shifting |  |
| main | Start | **LOOP TIME** | Loop time: how long one pass of the feedback loop takes, 2 ms to 1 s. Changes crossfade between two read heads (no pitch bend). In Recursion it sets how fast the spectrum steps |  |
| main | Size | **FILTER** | Filter centre: 20 Hz to 12 kHz. In Resonance, the pitch of the ring |  |
| main | Density | **Q** | Filter Q, 0.5 (wide) to 25 (narrow). Fully anticlockwise = no filter at all (the whole sound). In Resonance: the ring time, 5 ms to 4 s, the same at every pitch |  |
| main | Overlap | **BANDWIDTH** | Bandwidth: a low-pass after the multipliers, 20 Hz to fully open (the last bit of travel). In Detection: the lock-in's bandwidth. In Recursion: split / anchor |  |
| main | Window | **MODE** | Mode, five zones. Changes crossfade | **modes:** Interference · Translation · Recursion · Detection · Resonance |
| main | Blend | **FEEDBACK** | Feedback: how much of each pass comes back. 0.8 at noon, unity at about 2 o'clock, 1.5 at the top (it grows by itself; a governor holds the level). After loading, feedback stays at 0 until you move Blend |  |
| main | Record | **SYNC** | Sync: the reference's phase snaps back to 0 (with a 4 ms dip). A clock into Record hard-syncs the beating | LED: alternates (no meaning) |
| main | File | **CLEAR** | tap: Clear: the loop is emptied (muted for one loop time). The way back from a runaway sound: the knobs stay where they are / held: Hush: the loop is muted for as long as you hold |  |
| main | Source | **NOISE** | tap: Source: internal noise instead of the live input (hold Source for the alt layer: that doesn't change it) | LED: lit = noise |
| main | Reset | **PING** | Ping: an impulse (or a short noise burst: alt Overlap) into the filter, separate from the input. A trigger sequence into Reset plays it as percussion |  |
| main | Freeze | **HOLD** | Hold: the input is shut out and the loop keeps itself at its level (up to three times the gain it needs). A shifting loop keeps moving but doesn't die. In Detection it also holds the detected tone | LED: lit = held |
| alt | Pitch | **Not used** | Not used |  |
| alt | Speed | **The module's input gain** | The module's input gain, as always |  |
| alt | Start | **Input drive** | Input drive: quieter (anticlockwise), clean at noon, into soft saturation (clockwise). The loop passes through it too | default: noon |
| alt | Size | **Filter tracking** | Filter tracking: fully anticlockwise = off. Turning it up glides the filter onto the reference frequency; Size then sets the offset (±2 octaves, noon = on the reference) | default: off |
| alt | Density | **Loop damping** | Loop damping: a low-pass in the loop, 18 kHz to 360 Hz. Each pass darker | default: a little |
| alt | Overlap | **Ping colour** | Ping colour: an impulse (anticlockwise) to a 12 ms noise burst (clockwise) | default: mostly impulse |
| alt | Window | **Stereo routing** | Stereo routing: A on both sides (anticlockwise), A left and B right (noon), B on both sides (clockwise) | default: noon |
| alt | Blend | **Dry / wet** | Dry / wet: the input as it is (anticlockwise) to the processed sound (clockwise) | default: wet |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![sc_interferometer: the knob page](docs/img/display/sc_interferometer_knobs.png) | ![sc_interferometer: the quick-reference card](docs/img/display/sc_interferometer_card.png) |

</details>

<details>
<summary><b>sc_friction</b> · BOWED BODIES — Two bodies played with the encoders</summary>

Guide: [`19r_sc_friction.md`](docs/manual/19r_sc_friction.md) · display files: [`sc_friction.map.txt`](display/info/sc_friction.map.txt), [`sc_friction.help.txt`](display/info/sc_friction.help.txt)

**about** (top of the card): A SuperCollider instrument played with the two encoders as a bow and a damper. Turn Speed clockwise and you bow body A: energy goes in, and the faster you turn the harder you bow. Stop and it rings on by itself. Turn it anticlockwise and you choke it: the energy is taken out of the body, slowly (the top dies first) or at once. The Pitch encoder does the same to body B. The two bodies can pass energy to each other, so bowing one makes the other sing. Six materials: string, singing bowl, glass, plate, wood and an impossible one.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **BOW / CHOKE B; jack = 1V/oct** | Body B, the same way / 1 V/oct for both bodies. It tunes; it never bows or chokes |  |
| main | Speed | **BOW / CHOKE A** | Body A. Clockwise bows it: a single click is a light scrape, steady turning a full bowed tone, fast turning a hard bow. Anticlockwise chokes it: slowly = a gradual damping (the high partials die first, the sound darkens), fast = silence within a fraction of a second, with no click and nothing coming back. Still = it rings on by itself. Only the turning counts, never the position: turn as far as you like / Turns both bodies at once, as if you turned the encoders: positive voltage bows (more = harder), negative chokes, 0 V does nothing. Full strength at about ±2.5 V; an LFO or envelope bows and damps hands-free, and the encoders still play each body on top (needs firmware uf2_20) |  |
| main | Start | **TUNING** | Tuning: C1 to C6, both bodies (each material sits in its own octave above it) |  |
| main | Size | **BODY** | Body size: stretches the spacing of the partials (a string turns bell-like towards either end) and lengthens the ring clockwise. The fundamental stays put |  |
| main | Density | **RESONANCES** | How many resonances each body has: 3 to 16. Fewer = purer; turning it down lets the extra ones ring out |  |
| main | Overlap | **COUPLING** | Coupling: fully anticlockwise = two separate bodies. Turning it up, B rings when you bow A (and A when you bow B). B is tuned a hair above A, so they beat. Choking either one drains both |  |
| main | Window | **RING TIME** | Ring time: 0.15 s to 15 s at the String's fundamental, times the material's own |  |
| main | Blend | **BOW PRESSURE** | Bow pressure: light (the string jumps to an airy harmonic an octave up; glass doesn't speak yet), noon = a full tone, heavy (crunchy past 3 o'clock, raucous at the top; bowls chatter) |  |
| main | Record | **SNAP B** | Snap B's interval to unison, a near unison, minor / major third, fourth, fifth or octave (up or down: the nearest to alt Start) / Bow A while the gate is high (a steady medium bow) | LED: lit = snapped<br>small print: jack: bow A |
| main | File | **MATERIAL** | tap: The next material: String, Bowl, Glass, Plate, Wood, Impossible (round again). The bodies glide into the new one / held 1 s: The previous material / Bow B while high | **modes:** String · Bowl · Glass · Plate · Wood · Impossible<br>small print: jack: bow B |
| main | Source | **INPUT** | tap: Input: the audio input excites both bodies (a drum loop or a contact mic rings them; a matching note makes them sing). Hold Source for the alt layer, as always / Damp B while high | LED: lit = input on<br>small print: jack: damp B |
| main | Reset | **STRIKE** | Strike both bodies, like a soft mallet: about as loud as a steady bow, on every material |  |
| main | Freeze | **SUSTAIN** | Sustain: the bodies hardly lose any energy (ring times x 10), so they sing until you choke them / Damp A while high | LED: lit = sustain<br>small print: jack: damp A |
| alt | Pitch | **Gesture sensitivity** | Gesture sensitivity: x0.25 to x4 (how hard a given speed of turning bows and chokes) | default: x1 |
| alt | Speed | **The module's input gain** | The module's input gain, as always (Friction never uses it) |  |
| alt | Start | **B's interval** | B's interval: ±12 semitones from A (Record lit snaps it) | default: 8 cents above A |
| alt | Size | **Bow position** | Bow position: at the bridge (anticlockwise, bright) to the middle (clockwise, round) | default: near the bridge |
| alt | Density | **Inharmonicity and detune** | Inharmonicity and detune: a stiffer string, the bowl's pairs further apart, the bodies less alike | default: a little |
| alt | Overlap | **Stereo** | Stereo: both bodies in the middle (anticlockwise) to A left, B right (clockwise) | default: apart |
| alt | Window | **Choke character** | Choke character: soft (anticlockwise: the top dies first, the low partials last) to abrupt (everything at once). Fully clockwise = no choke: turning anticlockwise and the Speed jack's negative half do nothing, so the bodies only ring down by themselves (the Freeze and Source jacks still damp) | default: in between |
| alt | Blend | **Input level** | Input level (Source lit) | default: noon |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![sc_friction: the knob page](docs/img/display/sc_friction_knobs.png) | ![sc_friction: the quick-reference card](docs/img/display/sc_friction_card.png) |

</details>

<details>
<summary><b>sc_vessel</b> · AIR DRONES — Pressure Vessel</summary>

Guide: [`19s_sc_vessel.md`](docs/manual/19s_sc_vessel.md) · display files: [`sc_vessel.map.txt`](display/info/sc_vessel.map.txt), [`sc_vessel.help.txt`](display/info/sc_vessel.help.txt)

**about** (top of the card): A SuperCollider drone machine made of air. Two chambers, A and B, fill with air as you turn the encoders clockwise and empty when you turn them back. Five voices sit on valves: a reed, a flue pipe, a free reed, a whistle and a squealer. Each one speaks only once its chamber's pressure is high enough, overblows or chokes when it gets too high, and takes air the others were using, so opening another valve can make the first voice sag, stutter or fall silent. A safety valve on each chamber chatters when the pressure runs away.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **PUMP / VENT B; jack = 1V/oct** | Chamber B, the same way / 1 V/oct for every voice. It tunes; it never pumps or vents |  |
| main | Speed | **PUMP / VENT A** | Chamber A. Clockwise pumps air in: the faster you turn, the more air (a chuff with every stroke). Anticlockwise opens the vent: the faster, the wider (a hiss); a flick lets it all out. Still = the vent shuts and the pressure holds, except for what the open voices use and a little leak. Only the turning counts, never the position / Works both chambers at once, as if you turned the encoders: positive voltage pumps (more = faster), negative opens the vents, 0 V does nothing. Full strength at about ±2.5 V; the encoders still work each chamber on top (needs firmware uf2_20) |  |
| main | Start | **ROOT** | The root: C1 to C5 |  |
| main | Size | **CHORD SET** | Chord set: the five voices' pitches. Eight steps: octaves, fifths, sus4, minor 7, harmonics, cluster, Bhairav, quartal | **modes:** octaves · fifths · sus4 · minor 7 · harmonics · cluster · Bhairav · quartal |
| main | Density | **CHAMBER SIZE** | Chamber size: small (anticlockwise) = quick and jumpy, every turn and every valve heard at once, the safety valve buzzing; large = a slow reservoir that swells and fades over seconds |  |
| main | Overlap | **A &lt;-&gt; B VALVE** | The valve between the chambers: fully anticlockwise = two separate machines. Turning it up, air flows from the fuller chamber to the emptier one, so pumping A feeds B's voices too, and a big difference whistles through the gap |  |
| main | Window | **SAFETY VALVE** | The safety valves: low = they lift early and burp, keeping things polite; high = the pressure climbs into overblowing, squeals and reeds beating shut before they let go |  |
| main | Blend | **AIR AND MACHINE** | Air and machine: clean pipes (anticlockwise) to breathy voices plus the machine itself: pump chuffs, vent hiss, safety-valve clatter (clockwise) |  |
| main | Record | **REED** | The reed's valve (chamber A): each press opens or closes it. Open when the instrument loads / The reed open while the gate is high | LED: flips each press<br>small print: (A) jack: each |
| main | File | **FLUE** | The flue pipe's valve (chamber A): each press opens or closes it / The flue open while high | small print: (A) valve open |
| main | Source | **WHISTLE** | tap: The whistle's valve (chamber B). Hold Source for the alt layer, as always / The whistle open while high | LED: flips each press<br>small print: (B) while |
| main | Reset | **SQUEALER** | The squealer's valve: a tap opens or closes it; held, it is open while you hold it. The squealer sits on whichever chamber is fuller / The squealer open while high (a short trigger opens or closes it, like a tap) | small print: (fuller) the gate is |
| main | Freeze | **FREE REED** | The free reed's valve (chamber B): each press opens or closes it. Open when the instrument loads / The free reed open while high | LED: flips each press<br>small print: (B) high |
| alt | Pitch | **Sensitivity** | Sensitivity: x0.25 to x4 (how much a given speed of turning pumps and vents) | default: x1 |
| alt | Speed | **The module's input gain** | The module's input gain, as always (Vessel never uses it) |  |
| alt | Start | **B's transposition** | B's transposition: ±12 semitones for chamber B's voices (free reed, whistle) | default: none |
| alt | Size | **Tension** | Tension: the voices' thresholds. Soft (anticlockwise) = they speak at a breath and overblow easily; stiff = they need real pumping | default: in between |
| alt | Density | **Leak** | Leak: airtight (anticlockwise) to a steady hiss away (you must keep pumping) | default: a little |
| alt | Overlap | **Stereo** | Stereo: everything in the middle (anticlockwise) to A's voices left, B's right (clockwise) | default: apart |
| alt | Window | **Vent size** | Vent size: small = turning back bleeds the air gently; large = a flick dumps it at once. Fully clockwise = no vent: turning anticlockwise and the Speed jack's negative half do nothing, so the air only goes through the voices, the leak and the safety valves | default: fairly large |
| alt | Blend | **Input level** | Input level: the audio input rings the open reed, flue and whistle at their pitches, even with nothing pumped. Off fully anticlockwise | default: low |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![sc_vessel: the knob page](docs/img/display/sc_vessel_knobs.png) | ![sc_vessel: the quick-reference card](docs/img/display/sc_vessel_card.png) |

</details>

<details>
<summary><b>sc_billow</b> · ENVELOPE REVERB — A reverb whose space swells with what you play</summary>

Guide: [`19t_sc_billow.md`](docs/manual/19t_sc_billow.md) · display files: [`sc_billow.map.txt`](display/info/sc_billow.map.txt), [`sc_billow.help.txt`](display/info/sc_billow.help.txt)

**about** (top of the card): A SuperCollider reverb whose space moves with the sound. An envelope (the input's level, the reverb's own level, a triggered rise and fall, or one that cycles) pushes six of the reverb's settings by amounts you choose on the alt layer: a hit can make the room grow, darken the tail, shorten the decay or throw the mix wet, and the space settles back as the envelope falls. Six spaces, from an enormous cavern to one that collapses under its own weight, plus freeze, reverse pre-delay and bursts of noise into the tank.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **SWELL FALL** | Swell fall: how fast it sinks back, 10 ms to 30 s (the click = 1.2 s). The Pitch jack moves it |  |
| main | Speed | **SWELL RISE** | Swell rise: how fast the envelope climbs, 2 ms to 10 s. The click toggles between a quick 49 ms and a slow 0.41 s |  |
| main | Start | **PRE-DELAY** | Pre-delay: 0 to 1 s before the reverb starts (curved: a quarter of a second at noon) |  |
| main | Size | **ROOM SIZE** | Room size. The delay lines glide to a new size instead of jumping, so a big change bends the tail's pitch a little, like a tape speeding up or slowing down, and never clicks |  |
| main | Density | **DIFFUSION** | Diffusion: anticlockwise = a tight, grainy onset, clockwise = a soft wash that blooms in slowly |  |
| main | Overlap | **DECAY** | Decay: 0.2 to 60 s. In Collapse, past about 4 o'clock the space feeds itself and never quite dies |  |
| main | Window | **DAMPING** | Damping: bright (anticlockwise) to dark: how fast the high frequencies die away in the tail |  |
| main | Blend | **DRY / WET** | Dry / wet: fully anticlockwise = the input untouched, fully clockwise = only the reverb |  |
| main | Record | **REVERSE** | Reverse pre-delay: the pre-delay plays its window backwards (Start sets the window, at least 40 ms), so every sound swells in reversed before the reverb takes it / A gate turns reverse on or off, as the button does | LED: lit = on<br>small print: lit |
| main | File | **tap SPACE** | tap: The next space / held (1 s): The next envelope mode | **modes:** Cavern · Mist · Chamber · Labyrinth · Erosion · Collapse · held: Input / Wet / Triggered / Cycling<br>small print: hold MODE |
| main | Source | **SWELL** | tap: A swell: one rise and fall of the envelope, in every mode. Hold Source for the alt layer, as always / A gate = a swell | LED: flips each tap<br>small print: hold ALT |
| main | Reset | **BURST** | A burst: a short blast of noise straight into the tank (Window colours it), so the space blooms even with no input / held (1 s): Clear: the tank empties at once / A trigger = a burst (a gate held over a second clears the tank, as the button does) | small print: hold CLEAR |
| main | Freeze | **FREEZE** | The tank holds forever and the input stays out, but the envelope still moves the space: a frozen chord that warps, darkens and breathes with what you play / A gate turns freeze on or off, as the button does | LED: lit = on<br>small print: lit |
| alt | Pitch | **Swell threshold** | Swell threshold: -54 dB (fully anticlockwise, the default) to -6 dB. Quieter sounds than this don't move the envelope | default: -54 dB |
| alt | Speed | **Input gain** | Input gain: the module's own, as always |  |
| alt | Start | **Pre-delay amount** | Pre-delay amount: how far the envelope moves the pre-delay (clockwise = longer as it rises, anticlockwise = shorter) | default: noon = none |
| alt | Size | **Size amount** | Size amount: how far the envelope moves the room size | default: noon = none |
| alt | Density | **Diffusion amount** | Diffusion amount: how far the envelope moves the diffusion | default: noon = none |
| alt | Overlap | **Decay amount** | Decay amount: how far the envelope moves the decay | default: noon = none |
| alt | Window | **Damping amount** | Damping amount: how far the envelope moves the damping | default: noon = none |
| alt | Blend | **Mix amount** | Mix amount: how far the envelope moves the dry / wet mix | default: noon = none |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![sc_billow: the knob page](docs/img/display/sc_billow_knobs.png) | ![sc_billow: the quick-reference card](docs/img/display/sc_billow_card.png) |

</details>

<details>
<summary><b>sc_helix</b> · SHEPARD TONES — Endless pitch on two wheels</summary>

Guide: [`19u_sc_helix.md`](docs/manual/19u_sc_helix.md) · display files: [`sc_helix.map.txt`](display/info/sc_helix.map.txt), [`sc_helix.help.txt`](display/info/sc_helix.help.txt)

**about** (top of the card): A SuperCollider instrument for the encoders as they really are: wheels with no end. Every voice is a Shepard-Risset tone, a stack of partials an octave apart under a fixed bell-shaped loudness curve, so the sound can rise or fall for ever: after an octave of climbing it is back where it started, yet it seems to go on climbing. Speed turns the chroma wheel (a glide), Pitch turns the wheel of keys (the chord moves round the circle of fifths, re-voiced with the smallest moves). The input can join the helix and climb with it.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **KEY WHEEL** | The wheel of keys: each detent moves the chord one step round the wheel File chooses (fifths by default: C, G, D, A ...), each voice moving to the nearest note of the new chord. Twelve fifths bring the chord home. The click does nothing / 1 V/oct jack: Transposes everything, 1 V/oct (on the helix, so an octave sounds the same) |  |
| main | Speed | **CHROMA WHEEL** | The chroma wheel: the whole sound glides. About 10 cents a detent turned slowly; spun fast it accelerates to about an octave a turn. Clockwise rises, anticlockwise falls, for as long as you turn. The click does nothing / A glide (firmware uf2_20): positive rises, negative falls, up to 2 octaves a second at ±5 V; a small deadband round 0 V. An LFO = rising and falling |  |
| main | Start | **BRIGHTNESS** | Brightness: where the bell sits, dark (80 Hz) to bright (2.5 kHz) |  |
| main | Size | **WIDTH** | Width of the bell: narrow (anticlockwise) = one octave dominates, a real pitch you can place; wide (clockwise) = the pure endless illusion, no octave stands out |  |
| main | Density | **CHORD** | Chord | **modes:** unison · fifth · major · minor · seventh · cluster |
| main | Overlap | **FLYWHEEL** | Flywheel: fully anticlockwise = the glide stops dead when your hand stops; turned up = a flick coasts on and slows down (up to 10 s) |  |
| main | Window | **PARTIALS** | Partials: sine (anticlockwise), a reedy tone (noon), an inharmonic bell (clockwise) |  |
| main | Blend | **CHORD / INPUT** | The chord (anticlockwise) to the input through the helix (clockwise): the input is copied an octave apart under the same kind of curve, so it climbs endlessly with the wheel |  |
| main | Record | **CRUISE** | Cruise: the helix keeps gliding at the speed it had when you pressed it (turning, or coasting), hands off. While cruising, Speed sets the cruise speed (clockwise faster up, anticlockwise slows, stops and goes down). Press again to stop | LED: lit = cruising |
| main | File | **WHEEL** | tap: The next wheel of keys | **modes:** fifths · diatonic · whole tone · minor thirds · chromatic |
| main | Source | **HARMONISE** | tap: Harmonise: the input is copied onto every chord tone, not just the root (hold Source for the alt layer: that doesn't change it) | LED: lit = harmonised |
| main | Reset | **STRIKE** | Strike: a brighter, louder swell that fades back to the drone. A clock gives it a pulse |  |
| main | Freeze | **BRAKE** | Brake: the glide stops (turning, coasting and cruise wait) and the chord holds (key and chord changes wait for the release). The Pitch jack still transposes. With uf2_18 the jack brakes while high | LED: lit = braked |
| alt | Pitch | **Tune** | Tune: up to a semitone sharp | default: in tune |
| alt | Speed | **The module's input gain** | The module's input gain, as always |  |
| alt | Start | **Stereo width** | Stereo width: the voices spread left and right | default: half |
| alt | Size | **Strike depth** | Strike depth: how much brighter and louder a strike is | default: half |
| alt | Density | **Voice-leading glide** | Voice-leading glide: how long the voices take to move to a new chord, 20 ms to 2 s | default: 0.2 s |
| alt | Overlap | **Speed sensitivity** | Speed sensitivity: ×0.25 to ×4 the cents a detent | default: ×1 |
| alt | Window | **Room** | Room | default: a little |
| alt | Blend | **Input level into the helix** | Input level into the helix: ×0.25 to ×4 | default: ×1 |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![sc_helix: the knob page](docs/img/display/sc_helix_knobs.png) | ![sc_helix: the quick-reference card](docs/img/display/sc_helix_card.png) |

</details>

<details>
<summary><b>sc_weather</b> · ATMOSPHERICS — Weather from noise</summary>

Guide: [`19v_sc_weather.md`](docs/manual/19v_sc_weather.md) · display files: [`sc_weather.map.txt`](display/info/sc_weather.map.txt), [`sc_weather.help.txt`](display/info/sc_weather.help.txt)

**about** (top of the card): A SuperCollider instrument that makes weather out of noise: four layers (wind, rain, sea, thunder) in four scenes, with the same knob roles in every scene. Speed says how hard it blows, rains or breaks; Start puts it near or far; Size sets the space around you; Window is what the rain falls on. The wind's openings howl in tune, so the weather can sit in the key of your patch. Your own sound can be put out in it, and Source takes you indoors to hear it all through a window.

| Layer | Control | Name on screen | Description (on the card for buttons) | Modes, default, LED |
|---|---|---|---|---|
| main | Pitch | **TUNING** | (the encoder) and 1 V/oct jack: The howl's tuning, in semitones: the openings the wind blows across sound the root, fifth, octave and twelfth, and the whistles in the gaps the same series higher. The click is C |  |
| main | Speed | **INTENSITY** | Intensity: calm to gale, drizzle to downpour, ripples to a heavy swell. About 40 detents from calm to full (faster when spun); it stops at both ends. The click does nothing / Gusts (firmware uf2_20): positive blows harder, negative calms it. An LFO or an envelope here makes the weather breathe |  |
| main | Start | **NEAR / FAR** | Near (close and bright) to far (distant, the highs gone, more of the space) |  |
| main | Size | **SPACE** | The space: open ground (almost dry), among trees and walls, then a valley with echoes (thunder rolls round it) |  |
| main | Density | **DETAIL** | Detail. Wind: slow broad gusts to fast turbulence. Rain: big separate drops to fine dense rain. Sea: a long swell (a wave every 14 s) to a short chop (every 3.5 s) |  |
| main | Overlap | **GUSTINESS** | Gustiness: steady to wild. The wind gusts, the rain comes in squalls, the waves come unevenly |  |
| main | Window | **SURFACE** | Surface: the rain on leaves, a roof, a tent, then water; the beach from sand (a soft hiss as the wave draws back) to shingle (the pebbles rattle) |  |
| main | Blend | **YOUR SOUND** | Your sound out in the weather: it wavers in the wind and moves back with Start. Fully anticlockwise = the weather only |  |
| main | Record | **CHANGE** | Change: the weather moves on its own. Intensity wanders, the layers come and go a little, and every few minutes a front passes (a swell lasting a minute or so). Off: it settles back to your settings in a few seconds | LED: lit = changing |
| main | File | **SCENE** | tap: The next scene, crossfading over 5 s | **modes:** WIND · RAIN · SEA · STORM |
| main | Source | **INDOORS** | tap: Indoors: the weather through a window. Muffled, with rain tapping on the glass, the wind whistling in the frame and rattling it in the strong gusts, and a room around you. Your sound (Blend) is indoors with you (hold Source for the alt layer: that doesn't change it) | LED: lit = indoors |
| main | Reset | **EVENT** | The scene's event: WIND a blast, RAIN a cloudburst, SEA a big wave, STORM thunder close by. A clock makes waves or thunder in time |  |
| main | Freeze | **HOLD** | Hold: the weather stops changing where it is. The gusts and Record's wander stop; drops still fall and waves still break, at the size they had | LED: lit = held |
| alt | Pitch | **Fine tune** | Fine tune: up to a semitone sharp | default: in tune |
| alt | Speed | **The module's input gain** | The module's input gain, as always |  |
| alt | Start | **Wind level** | Wind level | default: the scene's |
| alt | Size | **Rain level** | Rain level | default: the scene's |
| alt | Density | **Sea level** | Sea level | default: the scene's |
| alt | Overlap | **Thunder level** | Thunder level (how often it comes) | default: the scene's |
| alt | Window | **Howl** | Howl: how much the wind sings | default: a little |
| alt | Blend | **Stereo width** | Stereo width: mono (anticlockwise), as recorded (noon), wider | default: noon |

| Knob page | Quick-reference card (hold Source still 2 s) |
|---|---|
| ![sc_weather: the knob page](docs/img/display/sc_weather_knobs.png) | ![sc_weather: the quick-reference card](docs/img/display/sc_weather_card.png) |

</details>

<!-- display-gallery:end -->

## Experimental
- **Storyteller.** A proof of concept: the Nebulae pairs with a PC as a Bluetooth keyboard and types what is
  happening to it, as raw data and then as poetry. The sound is the factory granular looper.
  See [`docs/STORYTELLER.md`](docs/STORYTELLER.md) and [`docs/BLUETOOTH.md`](docs/BLUETOOTH.md).
- **Pearls.** XponentOneAudio's port of Mutable Instruments Beads, running on the custom firmware. The plugin was
  rebuilt from their source and is byte-identical to their release.
  See [`docs/PEARLS.md`](docs/PEARLS.md) and [`pearls/`](pearls/).
- **SpecSnap.** A custom SuperCollider UGen in C++ that quantises pitch polyphonically in the spectrum. It drives
  sc_snap. See [`docs/SC_SNAP.md`](docs/SC_SNAP.md).

## Documentation
- [The complete manual (PDF)](docs/manual/Nebulae%20instruments.pdf), and its sources in [`docs/manual/`](docs/manual/)
- [The instrument guides (PDF)](docs/manual/Nebulae%20instrument%20guides.pdf): every instrument's guide, each ending with
  its two display screens (inverted for print), printable ([ODT](docs/manual/Nebulae%20instrument%20guides.odt))
- [Every instrument on the companion display](#every-instrument-on-the-display): what its display files say and the
  screens they make
- [`docs/DEPLOY.md`](docs/DEPLOY.md): getting instruments onto the module, and testing on a PC
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md): hardware and software architecture
- [`docs/PROTOCOL.md`](docs/PROTOCOL.md): the control messages an instrument receives
- [`docs/FIRMWARE.md`](docs/FIRMWARE.md): the custom firmware
- [`docs/DISPLAY.md`](docs/DISPLAY.md): the companion display
- [`docs/INSTR.md`](docs/INSTR.md): Csound notes
- [`docs/INSTRUMENT_IDEAS.md`](docs/INSTRUMENT_IDEAS.md): ideas not yet built
- [`HANDOFF.md`](HANDOFF.md): the developer's handbook, covering the platform facts, test recipes and workflow
- one design document per instrument in [`docs/`](docs/), giving the decisions and how it was tested

## How it's made
- The Pure Data patches are generated by Python builders in `tools/`, so the `.pd` files are never edited by hand.
- Every instrument is tested offline before it goes near the module:
  - Pd in batch mode;
  - Csound in 6.18 and the module's older 6.09;
  - SuperCollider 3.10.4 in NRT and live.

  The checks look at the rendered audio: tuning, clicks, NaNs, levels and CPU.
- Then it is played on the hardware.

[`HANDOFF.md`](HANDOFF.md) explains the workflow.

## Repository layout
| Folder | Contents |
|---|---|
| `patches/` | Pure Data instruments and their guides |
| `instr/` | Csound instruments, utilities and demos ([`instr/README.md`](instr/README.md)) |
| `sc/` | SuperCollider instruments ([`sc/README.md`](sc/README.md)) and the SpecSnap UGen (`sc/ugens/`) |
| `firmware/` | Custom firmware: the unit's base tree, the modified source and tests |
| `display/` | The companion display program, fonts and per-instrument help files |
| `bt/` | The Bluetooth keyboard and the Storyteller |
| `pearls/` | Pearls' instrument and Csound plugin |
| `docs/` | The manual, instrument guides and technical documents |
| `tools/` | Instrument builders, simulators, tests, and the firmware and stick tools |
| `sim/` | Desktop Pure Data test harness |
| `lib/` | The shared Pure Data control receiver |
| `reference/`, `upstream/` | Qu-Bit's development reference and files from their repository |

`SDImage/`, `external/` and `firmware/dist/` hold local build material and are not in the repository.

## Status
- Every instrument here has been played on the author's module: a Pi 4 Nebulae V2 with firmware v2.1.2 and then
  uf2_8 to uf2_16.
- Other units are untested.
- The Pd spectral clicks on the module, so it is retired; **sc_spectral** (SuperCollider) is the same instrument without the clicks.

This is an ongoing personal project. Read the backup and revert instructions before installing the custom firmware.

## Licence
[MIT](LICENSE). Third-party material keeps its own licence:
- Qu-Bit Electronix's code in `upstream/` and `firmware/base/`: MIT
  (see [`upstream/UPSTREAM_LICENSE`](upstream/UPSTREAM_LICENSE));
- Pearls: [`pearls/LICENSE.txt`](pearls/LICENSE.txt);
- PFFFT: [`sc/ugens/specsnap/vendor/pffft/LICENSE.txt`](sc/ugens/specsnap/vendor/pffft/LICENSE.txt);
- the DejaVu fonts: [`display/fonts/LICENSE.txt`](display/fonts/LICENSE.txt).

The release download also contains the SuperCollider runtime, which is GPL software:
- SuperCollider 3.10.4: GPL 3;
- sc3-plugins 3.10.0: GPL 2;
- avahi: LGPL 2.1.

Its corresponding source is attached to each release, and the bundle's `LICENSES/NOTICE.txt` lists every part.

This is an independent project, not affiliated with or endorsed by Qu-Bit Electronix. Module and instrument names
belong to their makers and are used only to say what inspired an instrument.
