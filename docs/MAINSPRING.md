# MAINSPRING (sc/21_sc_mainspring.scd): design

The owner's brief (2026-12-27, "MAINSPRING: a programmable clockwork music box"): MIDI files as the pins on a
cylinder, the performer drives the mechanism and shapes the tines; delicate acoustic timbres through to worn,
unstable, implausible mechanics. Owner guide: `docs/manual/19l_sc_mainspring.md`. Tests:
`python tools/sc_mainspring_tests.py`.

## Decisions
One walk-through round (all recommended options):
- **Engine: SuperCollider.** sclang reads the MIDI file itself and runs the mechanism, sending strikes ahead with
  exact timestamps; scsynth's `Ringz` banks are the tines. (Csound has no runtime MIDI-file reader; Pd 0.52 parsing
  binary and running many resonators was the worst fit.) Pi 4 only, like every SC instrument.
- **Winding: raw Speed steps from firmware uf2_17.** The firmware hands patches Speed as a position: clamped to 0..1
  (about 375 detents from the 1x click to the top), accelerated (`0.001 x steps^3` per pass), small moves held back
  by the stability gate until ~5 detents add up, the click jumping to 0.375 / 0.625. So uf2_17 also sends
  `speedsteps <n>`: the encoder's raw steps since the last pass (`ui.set_speed_amount` -> `ControlHandler.
  add_speed_steps`, sent and emptied in the SC bank only, after `resetgate`; not while Source is held, nor while the
  click is down). The owner asked whether it would affect other patches or CPU: no (SC bank only, one number in a
  bundle sent anyway; `speed` itself unchanged). Older firmware: the patch follows the position's changes roughly.
- **Transports on Record:** a tap (any change of the latch) cycles Governed -> Ungoverned -> Crank -> Motor; the LED
  can't show four states (the quick-reference card lists them). Source = loop / once, File tap / hold = next /
  previous file, Reset = start, Freeze = pause.
- **Display stays patch-agnostic** (the owner's rule of 2026-12-08): the brief's piano roll, spring gauge and
  filename need data from the patch, so they wait until the owner relaxes the rule (prototype 4 at the earliest).
- Claude's calls: prototypes 1-3 in one build (4 = display, jams, missed strikes, later); sympathetic resonance
  feed-forward (stable by construction); repeated strikes add energy (linear resonators, never restarted).

## MIDI files
`~mspParse` (pure sclang, on the file's bytes): MThd, any chunks (unknown ones skipped), every MTrk merged (type 2
too), running status (meta / sysex don't cancel it: tolerant), note-on velocity 0 = note-off (ignored: only strikes
matter), channel 10 ignored, program changes and everything else skipped, tempo (FF 51) from any track into one
map, SMPTE division. Ticks -> seconds in floats (**ticks x microseconds overflow sclang's 32-bit integers past
~4,700 ticks**: the first version's times went negative). The same note at the same tick twice = one strike, the
louder. Length = the end of the last track (at most 4 s past the last note), else last note + 0.5 s. A data byte
without a status skips the rest of that track; truncated files don't throw. At most 20,000 notes.
`~mspSong`: chords = notes within 30 ms of a chord's first, each ranked by pitch; the tines = one per pitch; each
tine's sympathetic partners among the song's tines (octave 1.0, two octaves 0.55, a twelfth 0.6, fifth 0.5, fourth /
major tenth / eleventh 0.3, three octaves 0.35, a semitone / tone 0.12).
Files: the stick's `midi/` (subfolders too) mirrored to `/home/alarm/midi/` by uf2_17 (`stickfolders.MIDI_TREES`,
`.mid` / `.midi` only, keeping the 50 MB TREE reserve), sorted by path; a broken file is named and skipped. No files:
`~mspBuiltin`, 8 bars of 3/4. Demo files from `tools/mainspring_midi.py` (our own: a waltz with a ritardando in its
tempo track, type 1; a block-chord chorale, type 0) in `sc/midi/`.

## The mechanism (sclang, 200 Hz tick)
State in `~m*`: position (score seconds at 1x), rate, spring energy 0..1, transport, idx (events at or before the
position). Each tick: instability multiplier, steps (wind or crank), the wanted rate, a one-pole towards it (alt
Start = inertia: tau 0.03 + 4 a^2 s; Freeze brakes in 0.04 s), the energy, then `~mspCross` fires **every event
between the old and new position**, either way, with its exact time inside the tick (strike time = tick logical time
+ that + 50 ms latency + rake + pin error), wrapping (loop) or stopping (once) at the ends. Logic tests: no event
skipped or out of order at 4x, in a 100 s crank turn of a 10 s loop, or backwards.
- **Governed:** Start's rate x instability; below 6 % energy the governor gives up (`(e/0.06)^0.6`, stumbling), and
  below 0.4 % it stalls (friction): energy 0, the last click. (Without the stall the energy only approached zero.)
- **Ungoverned:** `(0.25 + 1.75 e^0.8)` x Start's rate (full = 2x), stuck below 5 % of it.
- **Crank:** each raw step moves a target by 0.0125 s x Start's rate; the cylinder follows it critically damped
  (tau_p = 4.2 tau_v: the first, under-damped follower overshot and struck the turning note twice).
- **Motor:** Start's rate x instability.
- Energy use = distance travelled / capacity (alt Blend: 60 s .. 10 min of music at 1x). Winding: 300 raw steps
  empty -> full, a ratchet click per 2 steps; past full the clutch slips (rate-limited); anticlockwise lets it
  down (a whirr).
- Instability (Density d, alt Density = rate 0.15-6 Hz): `1 + d (0.12 n1 + 0.05 n2)` from two smooth value noises,
  hesitations at `d^2 x 0.25/s` (a dip to 15-45 % for 60-250 ms, a knock), strike strength drifting `+-0.3 d`, and
  each event's own pin error (+-6 ms x d, repeatable).
- Rake (Size): the chord's rank / (size - 1) x 250 ms x amount, reversed anticlockwise, dead zone +-0.04; alt Size
  adds each pin's own repeatable early / late (45 % of a step), a ragged spread even with no rake, and +-35 % strength.

## The sound (scsynth)
- **Tine** (`\msp_tine`, one per pitch, created paused): six `Ringz`. A strike is six trigger values (`\str.tr`,
  `n_setn`) worked out in sclang by `~mspWeights`: amplitude x the mode's material amplitude / (1 + (f / bright)^2),
  bright = hardness x (0.15 + 0.85 v^2) (soft strikes darker), nothing above 21.6 kHz; each mode's T2A puts its
  value on one sample. Ring times `dks` (`~mspDks`: Overlap 0.06-8 s x the material's scale x (1/ratio)^alpha) are a
  group setting, scaled in the synth by the pitch ((523 / f1)^0.5, 0.3-3). Tuning: note + Pitch + (the tine's
  own repeatable error, up to 35 c, + a slow 6 c drift) x alt Pitch. `damp` shortens every mode (the cap's fade).
  - **Velocity lesson:** the first version multiplied an audio-rate impulse by control-rate weights. SC ramps a
    control input across the block from the previous block's value, so the impulse on the block's first sample got
    the weights of no strike: every strike the same, and (with a Latch for the velocity) the first one silent. Per-
    mode T2A of `velocity x weight` has no ramp at all.
  - **Denormals:** the upper modes decay into denormal floats within seconds and the PC's cost climbed as tines rang
    out (16 -> 32 % for 24 tines); 1e-15 DC on the inputs keeps the filters' state normal.
- **Materials** (Window, six anchors crossfaded: ratios in log, the rest linearly; amplitudes normalised): wood
  (free bar 1 / 3.99 / 9.2 .., fast upper decay, soft), kalimba (cantilever 1 / 6.27 / 17.6 ..), music box (weighted
  tine 1 / 4.95 / 13.6 .., at 0.4), glass (free bar 1 / 2.76 / 5.40 ..), bell (hum 0.5, tierce 1.2, quint 1.5,
  nominal 2 ..; the hum rings longest), heavy metal (plate 1 / 1.59 / 2.14 ..). alt Window: `r^(1 + 0.22 i)` x a fixed
  +-7 % per mode, the fundamental untouched.
- **Sympathy** (alt Overlap): a strike sends each partner two small pulses into its fundamental 8 and 17 ms later
  (+ up to 15 ms, repeatable), `amp x alt x weight x 0.28`: at full, an octave partner swells about -15 dB under a
  full strike. Feed-forward, so it can't run away; a quiet partner is only woken with room under the cap.
- **Mechanism** (`\msp_mech`, one synth, set every 20 ms): gear ticks at 16 x the rate (+ irregular ones with
  instability), the governor's fan (Governed), a motor hum (Motor), crank squeak (Crank), spring creak (tension,
  letting down), ratchet clicks (pitch rising with tension), clutch slip, release whirr, scraping (instability x
  rate), hesitation knocks, the last click, and the pins' ticks (each strike's, panned at its tine). Spread across
  the stereo field. Blend^2 x 2.5 into the output.
- **Output** (`\msp_out`): the tines + a small wooden case (8 broad body resonances, early reflections at 7-15 ms,
  cross-panned) + the mechanism, LeakDC, Limiter 0.95. Tines panned low left -> high right within +-0.55.

## CPU
Tines are paused when rung out (sclang knows each one's last strike and ring), and **at most 14 ring at once**:
waking a 15th fades out (damp 0.02) the one struck longest ago, paused 0.15 s later (checked every 50 ms). Bench
(PC, 24 tines awake, 2026-12-27): first version 16 % silent -> 32 % rung out; after the denormal fix, the sclang-side
weights and ring times, the pin moved to the mechanism and the swell as pulses: **7.0 %, flat** (six bare Ringz x 24
= 4.4 %). Live test (bells, long ring, sympathy, 2x): 16 awake, 7.7 % of the PC with everything. SpecSnap's figures
suggest the module runs 4-8x the PC's percentage: about 20-30 % expected. Not measured on the module yet.

## Tests (`tools/sc_mainspring_tests.py`: logic + nrt 76 checks, buttons 11)
- `logic`: the parser (type 0 / 1, tempo map, running status, note-offs, drums / program change / sysex /
  unknown chunk, SMPTE, duplicates, junk, truncated, the demo files incl. the waltz's ritardando at 20.70 s), speed
  and rake maps, chord ranks, sympathetic partners, materials (anchors, smooth sweep, inharmonicity), tine errors,
  pan; the mechanism in every transport (no skips, run-down with one last click, slowing, crank both ways and a huge
  turn, Freeze, winding / slip / letting down, once / loop, inertia, instability exact at 0 and wandering at 1); the
  folder scan; the built-in study.
- `nrt`: tuning 0.00 c, transposition, imperfection, T60 = decay x scale exactly, B = A + C for a second strike,
  each material's characteristic mode, inharmonicity, soft = darker, the swell's level and onset, the mechanism's
  noises (Blend, still = quiet, stereo), one strike's peak 0.31, 40 tines bounded, C8.
- `buttons` (live, muted): plays at load, winding, Crank silent when still / forwards / backwards in reverse, Motor,
  Freeze, the four transports, Reset, loop / once, File tap / hold (a broken file skipped), the cap, CPU.
- `python tools/sc_osc_tests.py sc/21_sc_mainspring.scd`: Blend reaches the output synth.

## Hardware questions
- Raw steps per detent and per turn on this encoder (`~mspWindSteps` 300, `~mspClickSteps` 2, `~mspCrankStep`
  0.0125 assume ~4 a detent): how many turns to wind fully, how the crank feels.
- CPU with 14 tines ringing (`~mspMaxAwake`); lower it if it crackles.
- Levels: the mechanism at Blend's default 0.25 (-50 dB-ish), the case, the swell; the materials by ear.
