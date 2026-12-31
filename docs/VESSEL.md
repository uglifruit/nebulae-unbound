# Pressure Vessel (sc_vessel, SC 28): design and status

**Status (2026-12-30):** built: `sc/28_sc_vessel.scd` on the panel agreed with the owner (three walk-through rounds,
below), guide `docs/manual/19s_sc_vessel.md`, tests `tools/sc_vessel_tests.py`. Awaiting hardware. The engine is built and tested: the **Vessel** UGen in our plugin project
(`sc/ugens/specsnap/src/core/vessel.*`, `src/vessel_plugin.cpp`, `classes/Vessel.sc`, tests
`tests/test_vessel.cpp`: 27 checks, native and under qemu). The patch (`sc/28_sc_vessel.scd`):
its panel below was walked through with the owner first (three rounds).

Origin: a list of "turning both ways does two different things" ideas the owner passed on after Friction
(2026-12-30). The owner picked Pressure Vessel, with Bellows & Valve folded in, and chose (all recommended):
a **custom UGen** engine and an **unstable drone machine** (fixed, tunable pitches; pressure decides who speaks).

## The engine (what is built)
Pressure is normalised: a reed beats shut near 1 to 2, voices speak from about 0.3 (x tension). Every sample:

    V dP/dt = pump - vent - leak - the voices' draw - the safety valve -+ the connecting valve

- **Chambers.** Two, A and B. A chamber holds its pressure when nothing moves (only a slow leak). The vent drains
  as sqrt(P). The connecting valve passes air down the pressure difference, as sqrt(dP). Volume: small = quick and
  jumpy, large = a slow reservoir.
- **Voices.** Five valves, each on a chamber. A valve glides open over 30 ms, and an open voice draws air in
  proportion to sqrt(P) (0.6 .. 1.2 at P 1, per type: a steady turn feeds one or two voices). So opening a second
  voice on the same pump makes the pressure sag (test: to 19 %), and the first voice gives way. (At a third of
  that, found in the patch's renders, even gentle pumping sat at the safety valve and a second valve changed
  nothing.)
  - **Reed:** a beating reed on a cylindrical bore (the STK clarinet's reed table and waveguide). It speaks from
    about 0.4, with odd harmonics, and beats shut and goes silent past 2.5 x tension.
  - **Flue:** a jet on an open pipe. The returning wave deflects the jet, which reaches the edge a jet-delay later.
    That delay is half a period at the speaking pressure and shortens as the jet speeds up (~P^-0.9). It is silent
    below about 0.8, sounds its fundamental from 1 (drifting sharp as blown harder, as flutes do) and the octave
    from 2.5. The pipe's losses grow with frequency (a low-pass at 3 x its pitch), or the upper modes compete.
    (An STK-style jet table saturated at these pressures; a single inverting reflection made it a closed pipe,
    sounding odd multiples of half the pitch.)
  - **Free reed:** a van der Pol oscillator whose negative damping grows with the pressure over its threshold
    (0.3). Its nonlinearity is scaled by that excess, so the waveform keeps its shape, and its pitch is compensated
    to within 4 cents. It sounds through a gap-flow nonlinearity (buzz).
  - **Whistle:** a band-pass (Q 25) driven by jet noise and its own tanh-limited output. It speaks above about 0.3
    and jumps up an octave past 1.6 x tension, dropping back below 1.3 (hysteresis). It drifts sharp with pressure.
  - **Squealer:** a balloon neck. Its pitch climbs with the pressure (x1.4 from 0.5 to 1.5), it gets raspier as it
    is pushed, and its air draw follows its own motion, so it shakes its chamber's pressure.
- **Safety valve.** One per chamber: a spring-loaded poppet with a huddling chamber. Once lifted, the air meets
  more of its face, so it pops open, vents hard, and stays open until well below the set point (blowdown), then
  slams shut with a click into its ring (1.1 kHz). Measured chatter: 3 a second (big chamber, gentle pumping) to 73
  a second (small chamber, pumped hard). A big chamber pumped hard settles into a steady hiss. (Without the
  huddling chamber it found a steady lift and never chattered.)
- **Machine outputs.** Per chamber: the safety valve's clicks and hiss, vent hiss, pump chuff. The vent drains
  20 x opening x sqrt(P): wide open, a chamber dumps in a fraction of a second. A seated, pressed-shut safety valve
  is at rest (counting each sample's push into the seat as an impact fed its ring a DC offset: a burst at load).
- **Audio input** (rings the pipes): added into the reed's and flue's bores and the whistle's resonator, x the
  valve's opening; a shut flue makes no jet noise.
- **Radiation:** every voice through a 2-pole low-pass at 7.5 kHz (the reed table's and the squealer's corners are
  sharper than air makes them; the largest sample step halved).
- **Safety.** Every input is clipped; a non-finite state restarts silent. Fuzz: 40 random settings, finite, the
  mix at most 2.5.

## Proposed panel (to walk through before building the patch)
| Control | Proposal |
|---|---|
| **Speed** (encoder) | chamber A: clockwise pumps (the flow follows the turning speed, with pump chuff), anticlockwise opens the vent (the faster, the wider: a hiss); still = it holds (Friction's gesture estimator, both ways) |
| **Pitch** (encoder) | chamber B, the same (`pitchsteps,hold`); the Pitch jack = 1V/oct for every voice |
| Start | root: C1 .. C5 |
| Size | chord set: which pitches the five voices play (8 sets: unison + octaves, fifths, sus4, minor 7, harmonic series, cluster, Bhairav, quartal) |
| Density | chamber size: small = quick, jumpy, stutters; large = a slow, steady reservoir |
| Overlap | the valve between the chambers: 0 = independent; up = they share (and a pressure difference whistles through it) |
| Window | safety valve: where it lifts (low = burps early; high = lets the pressure climb into overblowing and squeals) |
| Blend | air and machine: clean pipes .. breath, hiss, valve clatter, pump noise |
| Record | valve 1, chamber A: the reed (lit = open) |
| File | valve 2, chamber A: the flue pipe |
| Freeze | valve 3, chamber B: the free reed |
| Source (tap) | valve 4, chamber B: the whistle (hold = the alt layer, as always) |
| Reset | valve 5: the squealer, on whichever chamber is higher (it moves when they swap) |
| jacks | Record / File / Freeze / Source / Reset (uf2_16 `resetgate`, uf2_18 `gatelevels`): a valve opens while high |
| alt Start | B's transposition against A (+-12 semitones) |
| alt Size | tension: the voices' thresholds (soft reeds speak early and overblow easily; stiff ones need more pressure) |
| alt Density | leak: from airtight to a slow hiss away |
| alt Overlap | stereo spread |
| alt Window | vent size: small = anticlockwise bleeds gently, large = a flick dumps it with a big hiss |
| alt Blend | input level: the audio input rings the open reed, flue and whistle pipes at their pitches |
| alt Pitch | pump sensitivity (x0.25 .. x4) |
| alt Speed | the module's input gain, untouched |

Defaults: Record and Freeze open (one voice per chamber), so the first pump on either encoder sounds; Overlap at
0; Window high enough that the reed overblows before the valve lifts.

## Walk-through, round 1 (2026-12-30, the owner)
1. Valves: **one voice per button** (recommended): Record = reed (A), File = flue (A), Freeze = free reed (B),
   Source tap = whistle (B).
2. Reset: **the squealer's valve** (recommended), on whichever chamber is higher.
3. Input: **rings the pipes** (recommended): fed into the open reed, flue and whistle as extra excitation, level on
   alt Blend.
4. Gesture: **the estimator both ways** (the owner's pick over the recommended strokes + rate vent): pumping flow
   follows the turning speed, venting too (Friction's gesture estimator block).

## Walk-through, rounds 2 and 3 (all recommended)
- Size = **chord sets** (8, stepped); Density = **chamber size**; Window = **the safety valve**; Blend = **air and
  machine**.
- Overlap = **the connecting valve**; alt Window = **vent size** (the strokes are gone with the estimator both ways);
  at load **Record (reed, A) and Freeze (free reed, B) open**.
The panel table above is now the spec (alt Window: vent size).

## Questions for the walk-through (as asked)
1. The valve buttons: one voice per button as above, or buttons that open *routes* (Bellows & Valve's idea: a
   valve feeds several voices)?
2. Reset as the squealer's valve (it is the wildest voice and Reset is easy to hit), or a strike-like action
   ("a burst": a sudden gulp of air into both chambers)?
3. The input as a sixth voice (alt Blend), or not at all?
4. Gesture: the gesture estimator from Friction (rate -> pump flow; reverse -> vent opening), or each detent a
   fixed stroke of air (more mechanical, a pump you can count)?

## The patch (how the panel is wired)
- **No vent** (2026-12-31, the owner, with Friction's no choke): alt Window's top (0.96 and up) = no vent, the
  encoders' anticlockwise turns and the Speed jack's negative half ignored; the vent size spans 0 .. 0.94
  (`~vsVentMax`), the default moved 0.6 -> 0.564 so it sounds as before.
- **Speed jack** (2026-12-30, the owner; firmware uf2_20 `speedcv`): works both chambers at once, positive = pump,
  negative = vent (Friction's `~cvTurn`: the gesture curves, a 0.02 deadband); the strongest of the encoder and the
  jack wins on each chamber.
- **Gesture:** Friction's estimator block (copied verbatim): clockwise = its bow amount -> pump flow (full pump
  3 x sqrt(volume): bigger chambers take more air), anticlockwise = its choke amount -> vent opening (x vent size,
  alt Window). Still = no flow (the voices' draw and the leak only).
- **Valves:** the SC button lights flip on every press (as Hindsight found), so each *change* of Record / Freeze /
  Source's latch after the first second toggles its valve (the values that arrive at load are where the lights
  were); File toggles on a press (its momentary state); Reset (uf2_16 `resetgate`) is open while high and a release
  within 0.25 s (a tap, or a short trigger) toggles it; before uf2_16 each Reset pulse toggles. Jacks (uf2_18
  `ignoregate` + `gatelevels`) open a valve while high; `sourcegate` counts as a level only once the others are seen.
- **The squealer's chamber:** whichever is fuller, chosen in the synth from the pressures a block ago with a 0.05
  hysteresis (`Schmitt` isn't in SC 3.10's core: the previous choice comes back through `LocalIn`).
- **The gap:** with Overlap open, band-passed noise at 2.2..4.9 kHz, as loud as sqrt of the pressure difference.
- **No Vessel UGen** (an older runtime): the SynthDef is a soft 880 Hz beep every 2 s and the log says what to copy.
- **CPU:** the engine measured 5 % of one PC core for five voices after moving the pressure-dependent pow / exp to
  once a block (7.5 % before).
