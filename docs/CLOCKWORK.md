# CLOCKWORK (sc/22_sc_clockwork.scd): design

The owner's brief (2026-12-27, "CLOCKWORK: a virtual mechanical musical instrument for Nebulae"): two hand-wound
mechanisms, each a mainspring, an escapement, a shaft with inertia, a pinned cylinder, a sound generator, friction
and a clutch; the performer supplies energy, not notes; coupling redistributes energy and never creates it; left
alone it must return to silence. Owner guide: `docs/manual/19m_sc_clockwork.md`. Tests:
`python tools/sc_clockwork_tests.py`.

## Decisions
Two walk-through rounds (all recommended options except the display, where the owner kept the rule):
- **Engine: a new SuperCollider instrument** on Mainspring's code (tines, mechanism noises, the timestamped-strike
  scheme). Pi 4 only, like every SC instrument.
- **Winding B with the Pitch encoder: firmware uf2_18.** Speed's raw steps already come from uf2_17 (`speedsteps`).
  uf2_18 adds `pitchsteps <n>` and, when the patch asks, holds Pitch's position at the click (0.6) so the value the
  patch receives is the 1V/oct jack alone (below).
- **Display: patch-agnostic** (the owner's rule). The brief's HDMI visualisation (spring gauges, cylinders, coupling)
  waits until the rule is relaxed.
- **Everything in one build:** all six machines, coupling, the alt layer, gates, Source (a seventh, clocks, came
  after the first hardware try).
- **Gates:** the Record jack winds A and the File jack winds B (a 24-step dose a rising edge). Record's button keeps
  its job (new patterns), so uf2_18 is told to ignore Record's jack as a button (`ignoregate,record`) and to send the
  two jacks' levels (`gatelevels,record,file`). File needs no `ignoregate`: the patch reads File's tap / hold from
  `filestate`, whose jack the stock firmware already ignores (controlhandler), so a gate there winds B and only
  moves the `file` index, which this patch doesn't read.
- **File held 1 s = the next note set**; a tap = the next machine. **Source** = the audio input excites the
  resonators (eight `Ringz` a side on the pins' notes, quiet by design).
- ALT+Speed stays the module's input gain, as the brief required.

## Firmware uf2_18 (docs/FIRMWARE.md)
- `nebulae/scconfig.py`: an SC patch may declare a config chunk in its first 120 lines, as comment lines
  `// nebconfigbegin` … `// nebconfigend`, parsed into instrparser's shape `{key: [values]}`. No chunk = None, no
  change; it never raises. `start_supercollider` passes it to `ControlHandler` as `configData`, so the Csound/Pd keys
  (`ignoregate,<chan>`) work for SC patches too.
- `pitchsteps,hold`: `ui.set_pitch_amount` passes the raw delta to `add_pitch_steps` (SC bank only; not while the
  click is down) and, with `pitch_hold`, resets Pitch to its click and returns. Alt Pitch (`set_alt_pitch_amount`)
  is untouched, so the patch's alt Pitch still works.
- `gatelevels,<names>`: after `speedsteps` the bundle carries `pitchsteps N` (then zeroed) and `<name>gate 0/1` for
  each named jack, read with `skip_update=not inp.ignore_gate` so an ignored jack is still read.
- Tests: `TestScPitchStepsGates` (pitchsteps, no chunk no change, gatelevels, scconfig, clockwork declares it),
  `TestPitchHold`; TestScResetGate's bundle indices moved for the new tail.

## The mechanism (sclang, 100 Hz tick, 2 physics steps)
- **Spring:** wind φ 0..1. The cylinder turning dθ unwinds it by dθ/(N·g) (N = capacity × cap, g = gear ratio);
  turning backwards winds it back. Torque at the cylinder φ^σ / g (σ < 1 = flatter, like a fusee). Winding: 300 raw
  steps empty to full, a ratchet click every 2; at φ ≥ 0.999 the clutch slips (rate-limited sound); anticlockwise
  lets it down.
- **Shaft:** inertia I, Coulomb friction with stiction (cs = 1.4·cc), viscous friction, and fan drag cf = drag/w² (so
  a weakening spring slows gently over its last turns instead of stopping dead). Semi-implicit integration; friction
  never reverses the motion.
- **Governor:** one-sided and implicit, G = gov·40/w above the escapement rate w (Start / Size, linexp 0.04–1.6
  turns a second × the machine's rate). gov 0 (tin automaton) = no governor, the viscous term scaled by 1/w instead
  (an air brake that Start / Size loosen).
- **States:** running; frozen (Freeze: the escapement locked, the shaft braked, φ kept); stalled (still with
  strength left: a worn tooth, the coupling, a heavy gear ratio); exhausted (still and σ/g ≤ 1.4·cc: the last click
  fires once on entering it).
- **Strikes** take load from ω (a heavier pin slows the cylinder); amplitude follows speed and the spring's
  strength, so a running-down machine plays softer.
- **Coupling** (Overlap = strength k, alt Overlap = character c): four torque laws crossfaded, each equal and
  opposite with damping and slipping: an elastic link that slips past ts = 0.1 + 1.2k (synchronises), a gear with
  backlash (gap 0.03·(1.2 − k): engages, knocks, skips teeth past the limit), a friction clutch (drags), a
  counter-rotating gear (the stronger spring winds the weaker). Stiffness bounded for the integrator's stability.
  Energy test: springs + motion + link energy never rises under any character.
- **Patterns** (`~ckPattern`): 32 candidate pins a cylinder for a seed and note set, nested (van der Corput), so
  Density adds pins without moving the others (A: 1 + 31·d^1.3, B three quarters). Each pin has four positions
  (even, repeating, clustered, irregular) morphed the short way round by alt Density. A's notes walk the scale
  degrees; B's pin sits an octave, fifth, third or twelfth (in scale steps) below A's for the same motif step.
  Record = a new seed. Eight note sets (cents), File held steps them.
- **Pins crossed** between two angles are found in order, either direction; a jump of more than 4 turns strikes
  nothing (a fault, not a turn).

## The machines
| Machine | Mechanics | Sound |
|---|---|---|
| music box | fan governor, light | tines, Window wood → heavy metal |
| clock tower | heavy (I 0.3), half rate, 8 beats a turn, three wheels 1 : 1/4 : 1/6, the slowest strikes only when the middle wheel is at a pin | low bells, long rings, wooden tick-tock |
| broken clock | 12-tooth escape wheel, 3–4 badly worn teeth per seed: extra friction near them (hesitates, jams with a weak spring), double ticks and bounced double strikes | detuned tines (imperf 0.8, inh 0.25) |
| mechanical birds | bellows pumped two strokes a turn, leaking, emptied through the whistle valves, pressure pushing back on the shaft | `ck_bird`: syllables (up-chirp, down-chirp, trill, warble) gliding f0 → f1, louder with pressure; wing flutter in the mechanism |
| tin automaton | no governor, small spring (cap 0.4), fast when wound and slowing as it unwinds | four objects a side (root, fifth, octave, tenth); two loose ones rattle when struck hard |
| flywheel | heavy (I 0.8), soft governor (0.08), 4× rate, the wheel 10× the drive shaft | `ck_wheel`: a siren whose holes are the pins' positions (a buffer profile), a body (wood → metal), six singing `Ringz` on the pins' notes, friction squeal, bearing rumble |
| clocks (added 2026-12-28, the owner: "one to sound just like clock mechanisms") | governed, A 4 beats a turn (a pendulum clock, ~1 a second at noon), B 20 (a watch, ~5 a second), light load; pins = mechanism noises (`~ckClockEv`): kinds 0-2 a gear click, a lever drop, the click spring's double click; pin 0 the striking train (warning click, 0.22 s later the train runs 0.45-1 s, the hammer drops) | `ck_clock` (one a side, `big` 1 / 0): a beat = three impacts (unlock, impulse, drop; spacing grows with size) through escapement metal (four `Ringz`), a low-passed click and a case body (six `Ringz`), the tock 9 % lower and later; the escapement's ticks go to it instead of `ck_mech`; Window = size (watch → grandfather), alt Window = damping; soft-saturated (tanh) so the sharpest clicks don't slam the limiter |
| clatter (added 2026-12-28, the owner: "JUST clockwork sounds, no chimes, lots of clatter and crank"; an eighth machine, clocks kept) | soft governor (0.4), I 0.12, A 6 beats / crank 3 a turn, B 10 / 5, load 0.6; the crank's dead centres (2 a crank turn) sent as `\crank` events (tdc 1 = top) | `ck_clatter` (one a side, `heavy` 1 / 0): **no resonators**, every hit a noise burst through a broad BPF whose centre is drawn fresh (`TRand`): gear clatter (Dust r·80 + a mesh at r·36 with 40 % of teeth skipped, so no buzz), pawls (r·16 + their drop), backlash knocks from the deceleration (`Slope`), the crank (thump + clunk at the top, clank at the bottom, the rod's slack 6-18 ms later), a three-impact tick, pins = lever / cam / pawl / chain (`~ckClatterEv`); Window = light brass → heavy iron; tanh. NRT: every part sounds, nothing rings past 0.2 s, no pitch while running (the strongest 20 Hz band < 2 % of 0.2-10 kHz energy: 0.9 %). CPU: two voices 3.6 % of the PC, two ck_clock 2.4 % |

Levels balanced per machine: the machines test compares the 99th percentile of 10 ms frames' rms (fair to sparse
clicks as well as ringing tines): music box 0.24, clock tower 0.21, broken clock 0.23, birds 0.17, tin automaton
0.18, flywheel 0.43 (a steady siren; its rms 0.154 = the music box's after its level went 0.35 → 0.22), clocks 0.18,
clatter 0.15.

## The sound (scsynth)
- `ck_tine`: Mainspring's six-mode `Ringz` tine, the strike's weights worked out in sclang; at most 14 awake (the
  longest-silent fades out early). Window = the machine's slice of Mainspring's six materials; alt Window = damping
  (ring-time scale 1 → 0.07). Sympathetic partners ring a little with each strike (more with coupling).
- `ck_mech` (one a side): gears, fan, ratchet, clutch slip, letting down, creak, friction scrape, tick-tock, the last
  click, the pins; one noise source shared and one tick resonator whose modes follow `kind`. The winding noises
  (ratchet, slip, letting down) are scaled by 6·Blend^1.5 / (0.6 + 0.8·Blend), which cancels `ck_out`'s own Blend
  scaling: silent at 0, about 6x Blend 0.3's level at 1 (the owner, 2026-12-28: "to silence at one end, louder at the
  other").
- `ck_link`: the coupling's gear knocks and slip squeal, centred.
- `ck_out`: the voices, a small wooden case, the mechanism × 0.25·(0.6 + 0.8·Blend), a limiter at 0.95.
- A left, B right (by pitch within each side); coupling draws them in a little.

## CPU
PC bench (`firmware/dist/sc_clockwork/cpu_parts.scd`, 2026-12-28, after trimming `ck_mech` from 3.5 % to 2.5 %):
idle 0.25 %, ck_out 0.88, two ck_mech 2.53, ck_link 0.46, ten tines 3.11, two birds 1.16, two wheels 1.58, inres
0.86. The live test with everything: **8.6 %** of the PC. The module runs several times the PC's figure; not
measured on the module yet.

## Tests (`tools/sc_clockwork_tests.py`: syntax, logic 66, nrt 15, machines 31, buttons 10)
- `logic`: governed at the rate (and the same at 0.9 and 0.15 wound), ungoverned slows, the run-down (exhausted with
  one last click, slowing first, weaker last strikes), winding (clicks, slip, letting down, a gate's dose), Freeze,
  Reset, gear ratio and capacity, a weak spring stalls at 1:6, the elastic link synchronises, energy never rises
  under any coupling character, broken clock jams and restarts, bird pressure, tin rattles, flywheel coasts,
  patterns (nested, morph, harmony).
- `nrt`: tine tuning ±0.00 c, bird glide, siren pitch, inres tuning, the limiter.
- `machines`: each machine run offline into an NRT score, A alone and both: levels and run-down.
- `buttons` (live, muted, maxLogins 4): Speed and Pitch steps wind, the gates wind, V/oct winds nothing, Freeze is
  silent, File cycles all eight, File held changes the note set, Source switches the input, CPU.

## Hardware questions
- Winding feel: 300 raw steps empty to full (`~ckWindSteps`), 2 a click (`~ckClickSteps`).
- CPU on the module (8.6 % of the PC), especially clock tower and flywheel.
- Levels between the eight machines, and the input's level (Source).
- 2026-12-28, first hardware report: "pressing Source or Freeze, I can't get it playing again without reloading".
  Not reproduced on the PC (both toggle; it plays again after each, also with every alt value sent at 0.5 and 1, as
  holding Source does). Likeliest: the springs ran down (a minute from the load's 0.4) and winding didn't restart
  them (firmware not yet uf2_17+: no Speed winding at all then, now a fallback from Speed's position; or the quiet
  ratchet). Each bout of winding is now logged ("sc_clockwork A wound N steps, now 0.62"): load `zz_sc_log` after
  it happens and read `neb_sclog.txt`.
