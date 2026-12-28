# HARMONIUM (sc/25_sc_harmonium.scd): design

A reed organ: drones on the buttons, a solo melody on Pitch, bellows on Speed or a gate. The owner's brief
(2026-12-28, after Hindsight): "a harmonium. The buttons add/remove pedal / drone notes. The knobs include something
that steps through scales / types of drone note. One gate / a knob will add pumping either as a speed, or triggered
if the gate is used. It'll be a bit like hurdy gurdy in that the melody instrument (solo). Build it in my absence,
make sensible choices!" So there was no walk-through: the decisions below are Claude's, each with its alternatives,
for the owner to review. Owner guide: `docs/manual/19o_sc_harmonium.md`. Tests: `python tools/sc_harmonium_tests.py`.

## Decisions for the owner to review
| # | Decided | Why / alternatives |
|---|---|---|
| 1 | **SuperCollider** (SC 25) | The ideas list had it as SC: the SC bank gets Reset's gate level (uf2_16, how long a stroke pushes) and the jacks' levels (uf2_18, drones held by gates). Csound (like gurdy) would have needed new firmware for both |
| 2 | **Drones on Record, File, Source, Freeze** (lit = sounding); Record = the pedal, an octave below | The four latching buttons, so their lights show which drones sound. A drone follows its light, including a light left on by the previous instrument |
| 3 | **The drone jacks sound their drone while high** (uf2_18 `ignoregate` + `gatelevels`), OR'd with the button | A sequencer can play the drones as chords. Alternative: a gate toggles, as the button does (what older firmware does anyway) |
| 4 | **Reset = a bellows stroke**: pushes while the gate is high (uf2_16 `resetgate`; a bare 10 ms pulse = a 0.12 s push); gates take over from Speed until 4 s after the last stroke | "Triggered if the gate is used". Alternative: gates and Speed both at once |
| 5 | **Speed = pumping**: steady wind between the clicks (a blower); left = one hand on a bellows (a push 60 % of each stroke, then the refill: deep swells), right = two foot pedals into a reservoir (smooth, a gentle pulse); further out = faster (0.25 to 7 Hz, 0.8 Hz a third of the way) | "As a speed". Steady at the clicks because Speed often loads there (it carries over) and the encoder's click jumps there. Alternative: one style, the other side a different range |
| 6 | **Overlap = pump depth**: wind = (1 - depth) + depth x the pumped pressure | At 0 the pumping never shows; fully clockwise all the wind comes from the pump, so stopping = running out of air. Default-ish 0.35: the swell is there, the sound never stops |
| 7 | **The wind shapes the reeds**: loudness, brightness (the reed swings wider past its slot), a speaking threshold (below 7 % of the normal pressure a reed is silent), a few cents flat when blown hard; more keys open = a little less pressure (they use the air) | What makes pumping sound like a harmonium rather than a tremolo. The air use is mild (four drones and the melody lose ~1.8 dB) so adding drones doesn't starve the tune |
| 8 | **Size = drone set**, eight steps: Sa Pa, Sa Ma, Sa Ni, major, minor, open fifths, Bhairav, quartal; each = the four drone notes and the melody's scale for Start | "Steps through scales / types of drone note". The Indian drone tunings first (Sa Pa, Sa Ma for ragas without Pa, Sa Ni for Marwa), then triads, an open-fifth stack, a clashing flat second (Bhairav), quartal |
| 9 | **The melody (solo) = Pitch**, 1 V/oct in semitone keys, the encoder transposing; it sounds all the time, a new note = a key change (the old reed stops as the new one speaks, a soft key knock) | "Like the hurdy-gurdy: the melody instrument". No melody gate: repeated notes run together. Alternative: a gate on a sixth input there isn't |
| 10 | **Start = the melody in the drone set's scale** (two octaves, 2n + 1 keys, CV too) | As gurdy's Start: a hand melody without a sequencer, or any CV quantised to the scale. Leave it anticlockwise when a sequencer plays Pitch |
| 11 | **Density = stops**, six: 8', 8' + celeste, 16' + 8', 8' + 4', 16' + 8' + 4', full (the celeste: a second 8' tuned sharp, so it beats; the Indian "bass / male / female" reeds, the reed organ's celeste) | More stops = louder, but not by the number of reeds (n^-0.3 each) |
| 12 | **Window = the swell shutter** (closed: dark and quiet, -10 dB, 700 Hz; open: 17 kHz) | The reed organ's knee swell. Alternative: a plain tone control |
| 13 | **Blend = balance**: drones only .. both full at noon .. melody only; a silent side runs no synths | The gurdy had Density = drone level; here the buttons already choose the drones |
| 14 | **The key on alt Size** (12 zones, C .. B), not the Pitch encoder | The plan was the Pitch encoder's raw steps (uf2_18 `pitchsteps`), one semitone a detent, but the steps per detent were never measured (mainspring assumed ~4), and a key that only shows by ear is easy to lose. An alt knob is absolute and shows on the display. The melody follows the key (a scale changer) |
| 15 | **alt**: Start = width, Size = key, Density = celeste beat (2 - 30 cents), Overlap = reed breath (air noise, the chiff as a reed speaks), Window = room, Blend = key and bellows noises, Pitch = tune up to +1 semitone | Tune goes only up: the firmware's alt Pitch default is 0 (the alt reset), so 0 must be in tune; with the key below, any tuning is reachable |
| 16 | **Registers**: the melody's tonic at middle C, the drones from the C below (the pedal C2; with 16' C1) | Harmonium range; the jack and the encoder move the melody |
| 17 | **The noises** (alt Blend, default 0.3): a key knock per new melody note, a stop knob's thunk and the air rushing in for each drone, the bellows' valve clack at each stroke and the air while pushing (only when the pump matters: x depth) | A real harmonium is never silent mechanically. 0 = none |

## The reed
A free reed swings through a slot; air passes when it is clear of the slot, so the flow through the reed is a train
of pulses, radiated as its rate of change. Modelled per reed: `u = sin(phase) - s`, air = a smooth ramp of `u`
(zero below the slot, linear above, a rounded knee of width `e`), output = its derivative (`HPZ1`), normalised by
frequency.
- **Pressure -> s** (0.2 soft .. 0.72 hard; wider swings past the slot = narrower, brighter pulses), **-> e** (the
  knee: rounded at low pressure, mellow; sharp at high pressure, buzzy). Centroid measured: 610 Hz soft, 1330 Hz hard.
- **Aliasing:** the knee never gets sharper than `0.000528 x f` (key-tracked), so the harmonics past 24 kHz stay
  under -55 dB to C7 (numpy prototype; renders: -78 dB off-harmonic energy at C6 with every stop, -81 at E7).
- **The fundamental:** a symmetric two-sided pulse (flow on both swings) made the octave 13 dB stronger than the
  note (it could sound an octave up); one-sided pulses keep h1 within ~4 dB of h2.
- **No audio-rate sqrt:** the first knee was `0.5 (u + sqrt(u^2 + e^2))`; `sqrt` at audio rate cost 3x a sine in
  SC. A cubic knee (C2, `2e (q^2 (q - q^2/2))` with `q = (u + e)/2e` clipped, plus the linear part) has the same
  spectrum at 2.4x the width. `q` comes straight from `SinOsc`'s mul/add, every block-constant factor is one
  control-rate gain.
- **One synth per stop drawn** (`hm_reed`; the 8', in every registration, is `hm_reedb` with the breath): a key
  on 8' alone costs a quarter of full. PC bench (60 s NRT, best of 3): bellows + case 3.5 s, five keys on 8' 7.9 s
  (was 15.6 with four reeds always running), five keys full 16.5 s; live `avgCPU` 8.3 % with five keys full and
  pumping. SpecSnap's hardware runs suggest the module shows 4-8x the PC's figure: about 10-25 % for typical
  settings, 33-66 % for everything at once. The patch logs its CPU after 20 s and above 70 % (`zz_sc_log`).
- Each reed is a cent or so off (the same for a note every time); 16' a little mellower, 4' a little brighter.

## The bellows (`hm_bellows`, control rate)
- Reservoir: `dP/dt = (Q - G P) / tau`, `G = 0.85 + 0.075 x keys open`; a one-pole at the right coefficient.
- Steady: `Q = G` (P -> 1 whatever is open: a blower with a regulator). Hand: `Q = sin(pi ph / 0.6)` for the first
  60 % of a stroke, then nothing (the refill), normalised to a mean of 1; `tau = 0.3 / rate` (0.03 .. 0.15 s).
  Foot: `Q = 0.2 + 0.8 |sin 2 pi ph|` (two pedals), `tau = 0.4 / rate` (0.05 .. 0.3 s). Gate: `Q = 2 x` an envelope
  that rises in 40 ms and sags over 1.6 s while held (the bellows closing), `tau` 0.18 s.
- The three modes crossfade (0.25 - 0.5 s), so a change never jumps.
- The wind is `(1 - depth) + depth x P`, with 1 % flutter while pumping.

## sclang
- `~hmHandle` (a control in -> the state), `~hmPlan(now)` (the state -> what should sound), `~hmCommit(now)` (the
  plan -> messages, only what changed) sent through `~hmSend`: live the server, in the tests a score. Live, a
  commit follows each pass's bundle by 1 ms (so `sourcegate`, sent twice in a pass under uf2_18, is read once) and
  runs 50 times a second anyway (a stroke's end, the gates' 4 s).
- `sourcegate` is also the stock trigger channel (a 10 ms pulse per gate): it counts as a level only once uf2_18's
  other gate levels have been seen, so older firmware doesn't blip drone 3.
- Stepped knobs have hysteresis (0.08 of a zone past the edge); Pitch has 0.65 semitone.
- The alt layer: pickup as 20_sc_spectral / 23_sc_hindsight.

## Tests (`tools/sc_harmonium_tests.py`)
- **logic** (sclang, no server): zones and hysteresis, Speed's curve, the drones (lit, jacks, File's parity, the
  stock `sourcegate` ignored), the eight sets, the melody (Pitch, hysteresis, Start's scales, the key), Blend, the
  stops' levels, the bellows modes (pulse 0.12 s, resetgate holds, 4 s back to Speed, primed after 1 s), the alt
  layer, the messages (nothing when nothing changed; a key change; drones on / off; stops start / stop reeds).
- **nrt** (the patch's own messages into the PC's scsynth 3.10.4): tuning within 1.1 cents (C4, Pitch +7, Start,
  the key D); the fundamental present; Sa Pa sounds C2 C3 G3 C4, minor Eb3; 16' / 4'; the celeste beating at its
  tuning (1.04 Hz); steady 0.3 dB, hand 35 dB at depth 1 at Speed's rate, foot 2.2 dB, gates 12 dB with a push per
  gate, back to steady 4 s after, depth 0 = 0.2 dB; harder wind brighter; the swell; aliasing; levels (melody
  alone rms 0.05, everything rms 0.10 peak 0.58); no clicks; silence after; the knocks.
- **live** (sclang + server muted, the firmware's OSC encoder, one bundle per pass): boots, the log follows every
  control in order, the end state exact, the CPU.

## Hardware questions
- CPU on the module with everything on (the log line `sc_harmonium cpu ...`), and does anything crackle?
- Does the reed sound like a harmonium? (Brightness range, the 16' and 4' balance, the celeste's beat.)
- The bellows: is hand pumping at depth 1 too deep (it goes silent in each refill)? Is foot pumping audible enough?
- Does a sequencer's melody articulate well enough without a gate?
- The drone jacks as held gates (uf2_18), and Reset as a push with resetgate.
