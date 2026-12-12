# ricochet.instr: design notes

Built 2026-12-12. A Csound instrument after the owner's brief (RICOCHET), inspired by Peter Blasser's Fourses
(the wooden Ciat-Lonbarde instrument and the Ieaskul F. Mobenthey Eurorack module): four bounds/bounce oscillators
("horses") whose bounds are their neighbours.

Instrument `instr/ricochet.instr`, tests `tools/ricochet_sim.py`, guide `docs/manual/17in_ricochet.md`. Stick
`030_ricochet.instr` (Csound user).

## What the original does (sources read)
- **The IFM Fourses manual** (`pblasser.github.io/pdf/ifmFRS.pdf`): "The bounds of any operator are dictated by
  the ones immediately above and below, except for the very top and bottom operators; the top upper bound is set
  to eight volts, and the bottom lower bound to negative eight volts." One knob per horse sets rate and symmetry
  together: noon gives even slopes, either way slows one side. "Control of slope symmetry is just as important as,
  or perhaps more important than, control of frequency." The **paradox wave** "comes about when a lower bound is
  greater than an upper bound, causing the oscillator to go into hyper oscillation since it cannot rest in any
  stable zone." One position out per horse; a 3-way range switch (CV / low audio / audio).
- **The paper circuit** (`fourses.pdf`): op-amp integrators switched by CD4066s (ARP-style exponential current
  sources), and the **Intersexon**, "connecting tissue, that samples-and-holds one fourses module against another,
  and does current mirroring to create multiplicative, stepped vectors".
- **Volker Böhm's VBFourses** (SuperCollider, `v7b1/vb_UGens`) and **vb.fourses~** (Max, `v7b1/vb-objects`).
  **Neither repository has a licence** (all rights reserved), so no code was taken; they were read for ideas only.
  Their loop updates the horses in place from top to bottom (H2 sees H1's new value but H3's old one), checks a
  bound after stepping (up to one step of overshoot), doesn't oversample, and has no paradox handling: inverted
  bounds zigzag at the sample rate.
- Brewster (pugix.com): "bounds modulation is simultaneous frequency and amplitude modulation."

## Decisions
Two walk-through rounds on 2026-12-12; every answer was the recommended option. Rows marked *(mine)* were my calls.

| # | Decided | Alternatives offered |
|---|---|---|
| 1 | **Csound** (`setksmps 1` UDO), our own implementation | SuperCollider VBFourses: no licence, not part of sc3-plugins (so not in our runtime), no access to events or the Pulse jack |
| 2 | **Speed = coupling over 70 %, then paradox** (alt Speed never reaches an instrument: it's the Nebulae's input gain) | paradox on alt Overlap (no H4 symmetry); paradox on alt Pitch (no fine tune) |
| 3 | **alt Blend = six routings** (PAIRS, ALTERNATE, EXTREMES, INTERIOR, DIFFERENCE, LOGIC); no separate width | width on alt Blend, PAIRS only; routing tied to the range set |
| 4 | **Pulse automatic**: the slowest horse's top turns; all fast → H1 / H4 meeting. *(mine)* "Slowest" is measured (counted top turns over ~2 s, 40 % hysteresis), not the knob's rate: coupling sped GRAIN's "low" horses to ~200 turns / s and flooded the jack; a horse that hardly swings (under one in 10 s, e.g. shaken in place by the ears) is passed over | always H4; a source chosen with alt Freeze |
| 5 | **Record = Intersexon, Source = Ears**; the second network left for later | Ears only with Record = isolate H1; core only |
| 6 | **Rate knobs: noon = the class root, curved** (u (0.35 + 0.65 u²), flat near noon), ±3 octaves (±5 slow) | full class range evenly; ±1 octave |
| 7 | **Reset = rotating kicks** (displace, reverse two, part the closest pair, rate impulse; the target rotates too) | one kind (displace); kicks + a CV-jack gate |
| 8 | *(mine)* **The paradox push is a lean**: past 70 %, each bound leans by up to 0.9 towards where that neighbour is heading (squared on the knob) | see "Finding paradox" below: an even push can't make paradox at all, an upper-only push sinks the stack |
| 9 | *(mine)* **Ears move every bound** (left → all upper bounds, right → all lower, 1.5 × alt Window) | the plan's "inputs replace the outer rails": a much weaker effect; it would only reach H1 and H4 |
| 10 | *(mine)* **Freeze latches** (LED); the bounds glide back over 80 ms | momentary |
| 11 | *(mine)* **File held 1 s = the start state** (ORGANIC, the load positions); **ORGANIC at load** | CLUSTER at load (all audio at one rate: a fizz rather than a creature) |
| 12 | *(mine)* **Symmetry**: rise = base·e^(−K·max(0,−s)), fall = base·e^(−K·max(0,s)), K = ln 100 (1:100 at the ends); global + individual, clamped; a ±2 % rest at noon | |
| 13 | *(mine)* **Intersexon**: a horse's counted top turn samples the horse two below (1←3, 2←4, 3←1, 4←2); rates × 2^(0.8·S_k·S_k+1) | sampling into bounds or coupling |
| 14 | *(mine)* **No Python model**: the plan's reference model was replaced by Csound renders at 48 and 96 kHz. A per-sample Python loop is too slow for many seconds, and it would be a second engine to keep in step | |

## Engine notes
- **Instruments:** 1 launcher; 10 controls (range set and File hold, rates `RcRate`, symmetry `RcSym`, slopes
  `RcSlope`, coupling / lean, buttons, observation, routing zone, the Pulse source with hysteresis); 20 the engine
  (`Ricochet`, `setksmps 1`); 30 Pulse + out (observation mix, routing, `dcblock` 0.9995 on the outputs only,
  Flutter's gentle level control, tanh).
- **Units:** positions in rail units (rails ±1, the ±8 V of the original); a rate f gives rise = fall = 4f per
  second, so the free horse is a triangle at exactly f and tracks 1 V/oct.
- **One snapshot per sample (Jacobi):** every horse's bounds are computed from the previous sample's positions
  before any horse moves. The coupling therefore has a one-sample propagation delay, the same for every horse; no
  horse is updated ahead of the others (VBFourses' order gives H(k) its upper neighbour's new value).
- **Exact event-time turns instead of oversampling:** a horse that crosses its bound in a sample turns at the
  crossing's exact time; the overshoot runs back at the other slope. Its position and direction are averaged over
  the sample (a box filter: first-order anti-aliasing for the triangles and the squares). With the turn time exact,
  oversampling would only have refined the paradox delay, at 2-4× the CPU.
- **No teleports, no sorting:** a bound that jumps past a horse turns it where it is; the horse travels back at its
  own slope. Horses may pass each other; they are never reordered.
- **Ultrasonic rooms:** a room so narrow that the horse would zigzag in it above 20 kHz draws the horse to the room's
  centre at its own pace (that zigzag's average). The threshold is in Hz, not samples, so it's the same at any
  sample rate. (A first version jumped to the centre and flickered at the sample rate; a second version measured
  the room in samples and behaved differently at 96 kHz.)
- **The supply:** a horse reaching ±1.2 turns there, as the circuit's integrators saturate at their rails. Without
  it, a horse whose (leaning) bound lay below the supply was pinned there for good, a lockup the sweep found.
  Bounds are clamped to the supply when the ears or the lean can push them past it.
- **Counted turns:** a top turn counts (Pulse, Intersexon) once the horse has risen 0.1 above its lowest turn since
  the last counted top: real excursions, not jitter. (Measuring from the last bottom turn instead silenced the Pulse
  with the ears on: the input shakes a slow horse into many tiny reversals while it still climbs.)
- **Meetings:** H1 and H4 turning within 0.2 ms, counted only when H1's previous turn wasn't a meeting. A locked
  pair stays quiet; two free horses 60 cents apart tick exactly at their beat (4.61 / s measured, beat 4.61 Hz).
- **CPU:** a profile by removal showed the frame around the four horses (bounds, rate bends, bookkeeping) cost
  about the looper itself, more than the horses. Everything that only changes with the controls now runs once a
  block (a sample counter inside the UDO): edges of the buttons, kicks, Freeze, the rate bends (also recomputed at
  an Intersexon step), the bounds' constant parts. The bounds come from two macros (`BOUNDS`, `LEANS`) picked per
  sample by whether the lean is in use; the ears are read only when on; coincidences are timestamps. 1.69-2.02x →
  1.0-1.3x the looper.

### Finding paradox
The first push moved every bound inward by the same amount. That **can never produce paradox**: each horse turns
that far from its neighbour, so neighbours keep that gap between them, and every room stays at least zero by
construction. The survey showed paradox in 0-1 % of the time at the knob's top, while everything just got squeezed
higher. Pushing only the upper bounds produced paradox, but the whole stack sank to the bottom rail and every set
sounded alike at the top. The **lean** (each bound offset towards where that neighbour is heading, like the
original's hysteresis feedback into its neighbours) is symmetric on average, so nothing sinks, yet two neighbours
disagree at any moment about the line between them. Paradox now grows from none at 70 % through 10-20 % of the
time at 0.9 to 40-75 % at the top, and each set breaks up in its own way (RHYTHM stays rhythmic; EXTREME splits
into a half-paradox subharmonic state).

### The original's behaviour and our digital approximations
| Behaviour | In the circuit | Here |
|---|---|---|
| Moving bounds, collisions, trapping | integrator voltages compared against neighbours | the same, against the previous sample's positions (a 21 µs propagation delay at 48 kHz) |
| Turn | a comparator flips the current switch | at the exact crossing time inside the sample |
| Slope symmetry | separate up / down currents | separate rise / fall rates |
| Paradox (hyperoscillation) | the comparator flips as fast as it can: its delay and the switch set the speed | a comparator delay of 90 / 110 / 130 / 150 µs (H1..H4: ~5.6 / 4.5 / 3.8 / 3.3 kHz, so four paradox horses beat) and a fixed slew; hysteresis: in at a room < 0.004, out at > 0.03 |
| A room too narrow for the circuit to resolve | oscillates at the circuit's limit | above 20 kHz: drawn to the room's centre (an anti-aliasing choice) |
| Saturation | the op-amps' rails | ±1.2, where a horse turns |
| DC | carried everywhere | kept inside the network; blocked at the outputs only |
| Intersexon | S&H + current-mirror products between two Fourses | S&H between horses of one network; rates bent by products of the samples |

## Tests (2026-12-12)
`wsl -u andy -- python3 /mnt/c/Users/andyu/Documents/NebulaePD/tools/ricochet_sim.py` (renders in `~/ricochet_sim`)
and `python tools/ricochet_sim.py m609`. `survey` prints every set at several Speeds (not a test); `listen` renders
a listening set to `firmware/dist/ricochet_sim/listen/`.

**52/52 in 6.18 + the 6.09 check.** No seed: the instrument is deterministic.

| Scenario | Result |
|---|---|
| smoke | defaults: plays by itself, 5760 counted turns in 10 s, out peak 0.67, rms −12.9 dB, no NaN |
| single | coupling 0: H1 at the set rate C1 .. C5 within 0.02 cents; peaks ±0.999 .. ±0.989; a triangle (2nd −134 dB, 3rd −19.1, 5th −28.0) |
| symmetry | rising share and frequency exactly as D/rise + D/fall from −1 to +1 (e.g. +1: up 0.011 / 0.010, 2.59 / 2.59 Hz); a slow Window sweep is smooth |
| bounds | room 2 → 0.8 (the ears with a steady input): 130.81 → 326.99 Hz (× 2.5), excursion 1.995 → 0.795 (× 0.4) |
| independent | four horses at four rates, each within 0.007 cents |
| coupled | the order H1 ≥ H2 ≥ H3 ≥ H4 kept 98 % of the time without sorting; H2 turns where H1 meets it (98 % of 3278 turns); energy off H1's own harmonics 0.000 / 0.386 / 0.881 at coupling 0 / ½ / 1 |
| mixed | ORGANIC: H1's pitch moves 3.4 octaves with its knob still; period and swing correlate 1.00 |
| paradox | full push: in paradox 74 % of the time, positions ≤ 1.22, no NaN, centroid above 2 kHz 4.2 kHz; Speed back to 0: out at once, a clean 130.81 Hz triangle |
| rate | 48 vs 96 kHz: one horse 185.000 / 184.997 Hz; ORGANIC (ensembles of 3 nearby settings) turn rates and centroid within 25 % (H1 412 / 379 per s); CLUSTER paradox share 0.72 / 0.78, turn rate 1895 / 2022, centroid 5978 / 6119 Hz |
| sense | Start 0.50 → 0.52: no turn times of H2 in common; survey 66 complex / 6 periodic horses |
| determ | two renders identical |
| reset | each of the four kicks: identical before, different after (1.5-1.7), H2's later pattern changed (overlap ≤ 0.04) |
| freeze | bounds' sd 2e-16 while H2 moves (sd 0.25); all four periodic while held; released, they move (0.32); 0.12 in the first 40 ms |
| ears | Source off: nothing; on: a 220 / 330 Hz input bends the network (1.87) and carries only 12 % of the output; the Pulse keeps counting the shaken horses' real swings |
| intersexon | S1 takes 1118 stepped values, all 2189 changes at H1's counted top turns; turn counts change |
| pulse | ORGANIC: the source a slow horse (H2 / H4, as measured), every gate at a counted turn of the source of the moment, 10 ms high, ≥ 10 ms low; CLUSTER partly coupled: 10.8 / s irregular (spread 0.84); two free horses 60 cents apart: 4.61 / s for a 4.61 Hz beat; EXTREME near the top: clean |
| sets | File steps ORGANIC → SWARM → RHYTHM → EXTREME → CLUSTER → GRAIN → ORGANIC; held: the start state |
| routing | all six routings' weights exact; Blend's three observations correlate 1.00 with positions / directions / products |
| sweep | 60 s of extremes: out peak 0.91, positions ≤ 1.20, no NaN, no stuck gate, no horse ever still for 2 s; worst case rms −17.8 dB, defaults −12.9 dB |
| cpu | against a looper render either side, median of 5: **1.08x defaults, 1.12x coupled, 1.28x worst** (EXTREME, paradox zone, Record, Ears, kicks 4 / s) |
| 6.09.1 | compiles, plays, H1 at C4 +0.03 cents, no NaN |

## Not built (Phase 4)
A second four-horse network with a full Intersexon between the two; alternative topologies (a ring: H1's upper
bound = H4); inversion of selected bound signals.

## Hardware questions
- CPU on the Pi, especially the worst case.
- Whether the rate knobs' flat middle makes related pitches easy to find, and whether ±3 octaves is enough.
- Where the good zones are on Speed; whether the paradox zone past 2 o'clock is musical or just harsh.
- The range sets: are they distinct enough? Is ORGANIC a good place to start?
- Pulse into a drum module from each set; whether "the slowest horse" picks the source you'd want.
- Ears with an external oscillator, a drum, noise.
- Levels: the defaults sit at −13 dB rms, the worst case at −18 dB.
- Speed keeps its value from the previous instrument, so ricochet may load already coupled.
