# FRICTION (sc/27_sc_friction.scd): design

The owner's brief (2026-12-30, "FRICTION: an expressive bowed-resonator instrument for the Qu-Bit Nebulae v2",
version 0.1): sound and silence virtual objects with the two endless encoders. Clockwise bows (energy goes in),
anticlockwise chokes (energy comes out), no turning lets the object ring. The central test is tactile: clockwise
should feel like making an object vibrate, reversing like stopping it, never like a volume knob. Owner guide:
`docs/manual/19r_sc_friction.md`. Tests: `python tools/sc_friction_tests.py`.

## Decisions
One walk-through round, all recommended:
- **Engine: stock SuperCollider first** (the brief's order). Modal `Ringz` banks whose decay times change in real
  time (true damping), a bow made of slip pulses + friction noise, coupling through a bounded cross-feed. No new
  `sc_runtime.tgz`. A custom UGen with a per-sample stick-slip bow stays the phase-2 path (below) if String doesn't
  convince on hardware: stock SC can't close a per-sample loop (`LocalIn` is a block late).
- **Scope: everything in one build, in the brief's order**, each milestone checked offline before the next (one
  hardware session instead of five): the gesture estimator, one body, two bodies, coupling, all six materials (String
  and Bowl tuned first), jacks, input excitation.
- **Buttons and jacks:** the brief's gate table. Jacks (uf2_18 `gatelevels`, held): Record = bow A, File = bow B,
  Freeze = damp A, Source = damp B; Reset = strike both. Buttons: File tap = next material / held 1 s = previous,
  Freeze = sustain, Source = input excites the bodies (hold = alt, as always), Reset = strike, Record = snap B's
  interval.
- **Speed's CV jack: unused.** The firmware sends Speed as knob + CV in one value; separating them needs a firmware
  change (a `speedsteps,hold` like uf2_18's Pitch hold). A's CV excitation comes from the Record / Freeze jacks.

## What the firmware gives (checked before designing)
- `speedsteps` (uf2_17) / `pitchsteps` (uf2_18): each encoder's raw signed steps since the last pass (~5.3 ms),
  emptied each pass: per-update increments, consumed once, no wrap-around. Not counted while the click is down, and
  **not while Source is held** (`ui.set_speed_amount` isn't called then: alt Speed is the input gain). So ALT+Speed is
  isolated by the firmware itself: nothing is stored and nothing replays afterwards; the patch never reads
  `speed_alt`.
- `pitchsteps,hold` holds Pitch at its click, so the patch's `pitch` is the 1V/oct jack alone: a Pitch CV can't
  masquerade as encoder motion.
- `gatelevels,record,file,freeze,source` + `ignoregate,record,freeze,source`: four jack levels, the buttons kept for
  their own jobs (File's jack is already ignored by the stock `filestate`). `sourcegate` is also the stock trigger
  channel (a 10 ms pulse), so it counts as a level only once the other levels are seen (as Harmonium).
- **Not known: raw steps per detent.** Mainspring assumed ~4; never measured. The estimator works in detents with
  `spd` = 4 and logs every bout of turning (messages, raw steps each way, duration, reversals, peak rate) to the
  SC log (`zz_sc_log` -> `neb_sclog.txt`): turn exactly one detent and the log gives the figure.
- **Found while testing (a firmware bug in uf2_17 / uf2_18):** the SC bundle goes through `scsender.select`, which
  passes a value only when it differs from the last pass's (resending everything once a second). Turning steadily
  at the same raw count every pass (1 step a pass ~ 190 raw steps/s) therefore reaches the patch once. This also
  under-counts fast winding in Mainspring / Clockwork and fast jogging in Hindsight. The estimator puts the passes
  back (`~gestIn` / `~gestFill`): stopping always sends a 0 (a change), so silence after a nonzero count means the
  same count every 5.3 ms; the passes between two messages are filled in when the second arrives; two equal
  counts within 20 ms mean a sender that passes every value, and the filling stops for good; it never runs more
  than 1.2 s past a message. Test: at exactly 1 raw step a pass the sender passes 2 of 190 messages and all 189
  steps are recovered (also 60 / 100 / -60 detents/s, bursty and smooth); live through the firmware's own
  `scsender`, both encoders at a steady count bow at 0.99 / 0.95. The clean fix is firmware **uf2_19** (built
  2026-12-30, the owner's yes): `scsender` passes every nonzero step count, so the estimator sees two equal counts
  5.3 ms apart, stops filling, and counts exactly what was sent (live through uf2_19's sender: A 760, B 380 then
  120 steps, as sent). The filling stays for uf2_17/18 (`python tools/sc_friction_tests.py live18`).
- Older firmware: without `speedsteps` / `pitchsteps` a rough fallback from the encoders' positions (Clockwork's:
  the stock acceleration undone), and no tuning from Pitch (its value includes the encoder then).

## The gesture estimator (reusable block in the patch)
`~gestNew`, `~gestSteps(g, n, now, cfg)`, `~gestOut(g, now, cfg, sens)` -> [bow, choke, signed rate],
`~gestBout` (the log line). Copy the delimited block into another patch.
- **Rate** (detents/s): the steps in the last `win` = 80 ms, or, while turning steadily, one detent over the time its
  `spd` raw steps took (measured `spd` steps back, so a detent's steps arriving as one burst don't read as a spike),
  held for 1.3x that gap, at most `idle` = 120 ms. Above ~10 detents a second the bow is continuous; below, each
  detent is its own scrape (the encoder's resolution and the brief's 50-120 ms idle return make that inevitable).
- **Direction:** the latest wins at once; against a motion still in progress (within `guard` = 150 ms) it takes
  `chatter` = 2 raw steps (a detent bouncing). After a rest a single reversed raw step counts (a tiny choke).
- **Bow** = `1 - exp(-1.3 x^0.8)`, x = rate x sensitivity / 16, times the contact engagement (0.2 + 0.8 eng; eng
  rises with a 150 ms time constant while bowing, falls over 250 ms): one detent from rest peaks ~0.35, a steady
  12 detents/s ~0.6, 40/s ~0.85. **Choke** = `1 - exp(-x^1.5)`, x = rate x sensitivity / 14, no build-up: one
  raw step back from rest 0.1 (negligible), one detent ~0.57 (the top partials down ~20 dB, the fundamental ~6),
  5 detents/s a gradual fade (-12 dB in 0.4 s, darker), 40/s > 0.9 (-40 dB in 0.15 s).
- Nothing accumulates: no position, no sums over time; history bounded (24 step times, 80 ms of messages).
- The synth smooths: bow LagUD 20 ms up / 50 ms down, choke 8 ms up / 80 ms down; a choke beats a bow on its body
  (bow x (1 - 4 x choke)), so they cross over without a gap or a fight.

## The bodies (fr_core, one synth)
- 16 `Ringz` modes a body. Each mode's loss (1/s): **natural** (6.91 / T60; ring times at most 30 s, 120 s with
  sustain) + **choke** (smax x choke^gamma x (0.25 + 0.75 rel^(tilt x (1 - choke))), rel = the mode's frequency /
  the highest sounding: a soft choke takes the top first, a hard one everything; the quarter floor makes a slow
  reverse fade the fundamental too: without it a slow reverse only darkened the sound; alt Window: gamma 2.2 -> 0.8,
  tilt 3.8 -> 0.3, smax 30 -> 80) + **bow contact** (sb x bow: a bow on a body damps it too, so the tone builds in ~1/sb and
  holds steady; lifting the bow leaves the natural ring). `Ringz`'s decay time = 6.91 / loss, set every block; its
  coefficients interpolate inside the stability triangle, so a changing loss is always stable, and the energy
  already in the resonator is what decays: the choke is never an output gain.
- **Bow input** scaled per mode by 2(1 - R) of the total loss: a coherent drive at a mode's centre holds it at the
  drive's level whatever the loss. The excitation: band-limited slip pulses (`Blip`) at the lock mode, through a
  low-pass on Blend (pressure), jittered in period and dropping periods when the bow is slow or pressed too hard,
  a subharmonic past 3/4 pressure; plus friction noise (a band-pass around the lock mode x colour), breathy at
  light pressure, scratchy when pressed hard and slow. Tone share grows with bow^1.4, noise with bow^0.7: a light
  bow whispers and scrapes, a full one sings.
- **Strike** (Reset): a 1 ms contact; a `Ringz` rings at an impulse's height, so the struck modes ring at about
  the strike's level times their weights.
- **Input** (Source lit): rings the modes like a strike (not normalised: transients ring the bodies), eased off by a
  governor as the body fills (a sine at a body's pitch can't run away).
- **Weights:** a mode's bow / strike weight = its radiation x |sin(pi r beta)| (beta = bow position, alt Size; r =
  the harmonic number for String, the mode ratio otherwise; the lock mode at least 0.6), Density's fade folded in.
  Folding the weights into the inputs means a mode faded out by Density stops being excited and rings out.
- **Pans:** each body's even and odd modes as two groups, A left of centre, B right (alt Overlap = separation);
  equal-power, nothing phase-tricked: fine in mono.
- Output: both bodies x level, `LeakDC`, a soft clip (linear to 0.7): a safety, not the choke.

## Coupling (bounded, passive in effect)
Each body's output (a block ago, `LocalIn`) feeds the other's modes through `g x cn_k`, cn_k = 2(1 - R_natural) x
the mode's weight: unity at a mode's centre for the natural loss, less when that body is choked or bowed (its
peaks widen and drop), so damping B drains the coupled system. The gain from a body's coupling input to its output
is at most M = max over f of sum_k w_k sigma_k / sqrt(sigma_k^2 + (2 pi (f - f_k))^2) (Lorentzian per mode, natural
loss = the worst case; worked out in sclang over every mode and midpoint whenever the bodies change). `g = kappa /
(1.1 sqrt(M_A M_B))`, kappa = 0.85 x Overlap^1.2 (0 below 3 %), so the loop gain is at most kappa^2 / 1.21 = 0.6.
The test `bound` checks the exact loop gain of the two Ringz banks (their own difference equation, a fine grid
round every mode) at 384 extreme settings: worst 0.573. No output limiting is involved. At 0 the bodies are
independent; at the top B rings when A is bowed (closely tuned modes beat: B defaults to 8 cents above A).

## Materials (File)
| Material | Modes | Ring | Bow |
|---|---|---|---|
| String | harmonic, slightly stiff (B = 0.00002 + 0.002 inh^2) | 1x, upper partials shorter | slip pulses on the fundamental (all harmonics), contact loss 20/s (fast onset) |
| Bowl | 8 singing-bowl modes (1, 2.76, 5.40, 8.93 ...) as doublets that beat (split 0.4 % rising) | 4x | near-sine on the fundamental, contact 2.5/s (a slow bloom) |
| Glass | 8 wine-glass modes as narrow doublets, uneven loss | 2.5x | near-sine, contact 5/s, delicate |
| Plate | 16 dense inharmonic modes | 1.6x | lock on mode 6, mostly scrape noise: scrape to cymbal |
| Wood | 16 uneven modes, dark | 0.22x (short) | contact 30/s |
| Impossible | golden / silver / pi / e^2 ratios | the top rings longer than the fundamental | lock on mode 3 |
Octaves above Start: Bowl and Wood +1, Glass +2. alt Density detunes (String: stiffness; others: a fixed per-mode
pattern, B's different from A's, and the doublets' split). A change glides the modes for 0.25 s and eases the
excitation settings over 0.1 s (no click). Levels balanced on a steady bow (99th percentile of 10 ms rms, 12
detents/s): String 1, Bowl 2.1, Glass 1.7, Plate 3.9, Wood 3.6, Impossible 3.1 -> all within 0.4 dB of -20 dBFS.

## Tests (`tools/sc_friction_tests.py`: logic, bound, nrt, module, live)
- `logic` (63): the estimator (still = nothing; one detent = a bow peaking 0.08-0.5 that ends within 150 ms; steady
  12 detents/s, bursty and smooth, continuous with cv < 0.25; slow turning = separate scrapes; faster = stronger,
  saturating; the contact build-up; a reverse chokes within 2 passes with the bow at 0; one raw step of chatter
  ignored; alternation takes turns; minutes of spinning leave no trace; the bout log), the curves, the bodies
  (tuning, stiffness, B's default and snapped intervals, Density, ring times, Freeze, every material sane, doublets,
  Size stretches), buttons and jacks (primed after 1 s, strikes, File tap / hold, latches, the jacks, gate levels),
  the alt pickup, the messages.
- `bound`: 384 extreme plans x the exact Ringz loop gain: worst 0.573 (the patch's bound 0.597).
- `nrt` (the PC's scsynth, the patch's own messages): boot silent; Pitch jack alone silent; steady bow -21 dBFS,
  in tune (+0.1 c), 12 Hz modulation 0.2 %, no clicks; one detent -14 dB against it with a natural ring; faster =
  +4.6 dB; slow reverse gradual and darker; fast reverse -40 dB in 0.15 s, no click (-118 dB above 12 kHz), no
  tail (-112 dB); alternation clean; coupling 0 = B silent, top = B at -8.7 dB against A; the coupled sustain
  only dies away; gate + choke -56 dB, the gate bows again after; Pitch +1 V = +-0.2 c; materials within 0.4 dB;
  material / Density / coupling / Size changes during sound -55 dB above 12 kHz; strikes; input bounded; a 50 s
  stress sweep finite and quiet after a hard choke.
- `module`: the module's armhf scsynth under qemu renders the steady bow, the fast reverse and the stress score.
- `live`: boots in the PC's sclang (muted), every control handled, the log, CPU.

## Hardware questions
- **Raw steps per detent** (assumed 4): turn exactly one click, then load `zz_sc_log` and read `neb_sclog.txt`
  ("A (Speed): 1 messages, 4 raw steps cw ..."). It sets how fast a turn counts as continuous.
- The feel: is one click a satisfying scrape, is a slow reverse gradual enough, does a fast flick kill it cleanly?
  (`~gestCfg`: vBow 16, vChoke 14, engUp 0.15 s, idle 0.12 s; alt Pitch scales both at once.)
- Does String read as bowed, or as a resonator buzzed? (If the latter: the phase-2 UGen.)
- CPU on the module.

## CPU
PC, live (`tools/sc_friction_tests.py live`, both bodies bowed hard, 16 modes each): **4.2 %** average, 4.5 % peak
(Clockwork 8.6 %, Harmonium 8.3 %, Interferometer 3.0 %). One synth, 32 `Ringz` with three inputs each, the rest
control rate. If the module struggles: fewer modes (`~frN`, the SynthDef's array size) is the first lever.

## The Speed jack and the strike (2026-12-30, after the owner's first hardware try)
- **Speed jack** (firmware uf2_20: `speedsteps,hold` in the config chunk, the jack alone as `speedcv`): it turns both
  bodies at once (the owner's pick of the splits): positive = a bow of `~gestBowCurve((cv - 0.02) x 5 x sens)`,
  negative = a choke likewise, a deadband of 0.02 (~0.1 V); the strongest of the encoder, the jack and the gate jacks
  wins on each body. `~cvTurn` is shared with Vessel. Before uf2_20 there is no `speedcv` and the jack does nothing
  (the brief's "Speed CV unused" until then).
- **Strike:** "far far far too loud next to bowing": it peaked at 0.98 (into the soft clip), 16 dB over a steady
  bow, and the per-material levels (which lift the weaker bowing of Bowl, Glass, Wood) lifted it up to 11 dB more.
  Now its height is `~frStrike` (0.03; 0.07 still measured +8 dB) divided by the material's level: about a steady bow's level everywhere.

## No choke (2026-12-31, the owner: "one of the choke behaviours (fully clockwise) should be no-choke")
- alt Window's top (0.96 and up) = no choke: the encoders' anticlockwise turns and the Speed jack's negative half are
  ignored (an LFO then only bows, on its positive half). The damp gate jacks (Freeze, Source) still damp: a gate is a
  deliberate damp. The character now spans 0 .. 0.94 (`~frCharMax`; 0.94 .. 0.96 = the most abrupt), the default
  moved 0.4 -> 0.376 so it sounds as before. Vessel's alt Window (vent size) got the same top: no vent.

## Rosin: real stick-slip (built 2026-12-30, the owner: "Roll rosin into friction")
The Rosin idea from the owner's list of follow-ups (stick-slip: creaks, squeaks, bowed metal) went into Friction
as its phase 2: the **Rosin** UGen (`sc/ugens/specsnap/src/core/rosin.*`, `src/rosin_plugin.cpp`,
`classes/Rosin.sc`; core tests `tests/test_rosin.cpp`, 17 checks). Owner's picks: the UGen for **all** materials
(recommended), and clockwise stays bow speed with Blend = pressure (recommended). With `Rosin.so` in the runtime
(`scbundle.py --specsnap`) the patch uses it; without it (`~frRosin` false: the class is looked up through a symbol,
so a missing class can't stop the file compiling) it plays the Ringz version above, unchanged.
- **The body:** the same 16 modes (frequencies, natural + choke loss from the same curves), as damped oscillators
  integrated with the trapezoidal rule (A-stable, prewarped): the state is displacement and velocity, so a change of
  loss takes energy out of what is ringing. External inputs (strike, input, coupling) are scaled by the sample rate,
  so an impulse rings a mode at its height and a sine at its centre holds it at sr / (2 sigma) times its height, as
  `Ringz` (tested): the levels, the coupling bound and the input governor carry over. The radiation (`o`) moved from
  the input weights to the output, the bow's weight (`ph`) is the mode's shape at the bow point.
- **The bow:** a contact at the bow point where the body's velocity is the phi-weighted sum of the modes'. Each
  sample the contact force is solved exactly against the body's instantaneous admittance: it sticks while the force
  needed is under mus x fn, else it slips at the single slip speed where the friction curve
  (mu = mud + (mus - mud) v0 / (v0 + slip)) and the body agree (a quadratic). Helmholtz motion, flautando octaves,
  raucous scrapes, and flattening under pressure all come from this.
- **Compliant contact** (bowls, glass, wood): the bow touches through a small mass on a spring, set by how far it
  winds before slipping (slack) and its ring (cf). On wood it creaks (slow and heavy: bursts, mostly stuck between
  slips); on bowls and glass, like a leather stick or a wet finger, it keeps the bow on the fundamental (a rigid
  contact clamps a near-single-mode body: it locked 11 % flat or onto the second mode).
- **Roughness:** the pressure wobbles with band-limited noise (rosin grain; Plate's scrape at 0.5).
- **Mapping** (in the synth, from the gesture's bow amount and Blend): bow speed = vmax x bow^1.4; pressure =
  fnk x 0.15 x 10^(pr x Blend) x speed^fe (x a constant so it's in step at a third of full speed). Both smoothed
  (60 ms up, ~10 ms down): a turn arrives as uneven steps a pass, and a bow whose speed jitters at 100 Hz goes
  raucous (fast turning measured *quieter* before this); quick down so a choke or a lift acts at once.
- **Tuning** (`~frRo`, on the patch's own mode sets dumped from sclang, rendered by the native core):
  | Material | Contact | Regimes (bow 0.15 .. 1, Blend 0 .. 1) |
  |---|---|---|
  | String | rigid, v0 0.005, fe 1.25, fnk 0.5 | tonal from a light bow to a full one; Blend low = airy octave (flautando), noon = tone, 3/4 = crunch, top = raucous. A sharper friction curve (v0 0.02 -> 0.005) took the default flattening from -14 to under 2 cents and cleaned slow bows |
  | Bowl | slack 1e-4, cf 2000, fnk 0.04, pr 1.5, pw 6 | the fundamental at every speed, within 0.3 % to noon (+2.6 % at the top), the top chatters into upper modes |
  | Glass | slack 5e-5, cf 4000, fnk 0.03, pr 1.3, pw 6 | a threshold: below a quarter of Blend it doesn't speak (a dry finger), then the fundamental within 1 % |
  | Plate | rigid, rough 0.5 | scrape and squeal |
  | Wood | slack 0.002, cf 150 | creaks and groans (10 ms envelope cv 0.3 .. 0.4) |
  | Impossible | rigid, mus 1, mud 0.2 | chaotic when slow, tonal at mid speed |
  Levels balanced on a steady bow (lv: String 1, Bowl 3.63, Glass 3.85, Plate 1.32, Wood 3.16, Impossible 0.84).
- **Clicks:** stick-slip has its own sizzle above 12 kHz (each slip through the modes' skirts, occasional double
  slips; Plate's scrape), so the tests judge a Rosin click against the material's own steady bowing (+3 dB), not the
  Ringz version's "nothing up there".
- **Tests:** `python tools/sc_friction_tests.py rosin` (the same scores, built by sclang with the class on its
  include path, rendered by the module's own scsynth under qemu with `Rosin.so`, the same analysis) and
  `rosin:<score,score>` for a subset. About a minute of qemu per 9 s score.
