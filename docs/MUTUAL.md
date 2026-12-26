# mutual (Mutual Resonance): design notes

Built 2026-12-26 from the owner's brief ("Nebulae Unbound: Mutual Resonance", after the general principles of the
SOMA Lyra-8 FX, extended into a stereo experimental processor and self-generating instrument; "plan and adapt as
you see fit"). Csound, `instr/mutual.instr`; tests `tools/mutual_sim.py`; guide `docs/manual/17ir_mutual.md`;
stick `034_mutual.instr`.

## Walk-through (2026-12-26, the owner's answers)
| Question | Answer |
|---|---|
| Engine | **Csound** (offered: Pd recommended, with 16-sample blocks = a 0.33 ms shortest loop and a one-block lag in the self-modulation; Csound = sample by sample, no lag, more CPU). Built as one `setksmps 1` opcode for the whole network |
| Panel | **Blend = Drive** (recommended; as in plates), Mix on alt Blend; Speed = Coupling, bipolar; Pitch = Tune both times |
| Modulation configuration | **Two latches** (recommended): Record = Self, Source = Cross, both = Mutual, neither = Wander. Always visible on the LEDs and the display (Pd/Csound can't light File; the display is patch-agnostic) |
| Freeze / File | **Breath + Clear/Damp** (recommended): Freeze = continuous noise, File tap = clear, held = damp |
| Alt layer | **As proposed** (recommended): Start = Strike, Size = Stereo, Density = Breath level, Window = Drive shape, Overlap = Mod tone, Blend = Mix |

## Decisions made while building (for review)
| # | Decided | Why / alternatives |
|---|---|---|
| 1 | **The whole loop in one per-sample opcode** (`Mutual`, `setksmps 1`): both lines read, filtered, saturated, mixed and written, every sample. The rest (controls, strikes, drive, mix, output) at ksmps 32 | No block lag anywhere in the loop or the self-modulation (the reason Csound was chosen). Loops down to 3 samples |
| 2 | **Times 1 ms – 2 s** (exponential, 2000^knob), Pitch scales both (1 V/oct), result held to 3 samples .. 4 s; modulation can reach 4.15 s (buffers 4.2 s) | The brief's range; Pitch's 1 V/oct makes the ringing lines playable |
| 3 | **In tune: each line's loop filters' delay at its own pitch is taken out** (low-pass, DC block, half the grit's hold), faded in from 20 to 40 Hz | Measured 0.0 cents at 110/220/440 Hz, 1.3 c with grit. Below 20 Hz (lines over 50 ms) nothing is taken out, so echoes land exactly (the first version moved a 100 ms echo to 110.7 ms: the DC block's phase at 10 Hz) |
| 4 | **Saturation in the loop: cubic, x − 4x³/27 up to ±1.5** (unity slope at 0, flat ±1) | Its gain falls from the first sample, so past unity the self-oscillation's level *grows* with Feedback (~3·√(1 − 1/G)): no jump to full level at the threshold (the brief's "smooth transitions"). A clip with a linear region would jump to its knee |
| 5 | **Feedback map (Density):** 0–0.55 echoes (gain to 0.9), 0.55–0.75 long resonances (to 0.999, exponential in 1 − G), 0.75–0.85 self-oscillation grows (to 1.05), 0.85–1 driven into saturation (to 1.6). Eased in over 0.5 s at load | Each behaviour gets a usable stretch of the knob |
| 6 | **Coupling keeps the energy:** clockwise the matrix [[1−k, k], [k, 1−k]], anticlockwise a rotation by k·90° with B→A inverted; both scaled by Feedback. The largest loop gain is Feedback's at any coupling | Coupling redistributes, never runs away. Fully clockwise = one loop through both lines (1/(Ta+Tb)); fully anticlockwise = that loop inverted (an octave down, odd harmonics). Dead zone between Speed's clicks (house style) |
| 7 | **Instability = bend in octaves, 3·x^2.5** (0 .. 3 octaves), applied as T·2^(D·m) where m = the (mod-tone filtered) source; on lines over 5 ms the depth is scaled by 5 ms / T, so a long line swings like a 5 ms one | Short lines bend in pitch (musical); long lines wobble by milliseconds instead of tearing into noise at low settings. At the top everything goes chaotic, as asked |
| 8 | **Mutual = self and cross at 0.7 each**; **Wander = slow random (randi, 0.2–4.2 Hz, ±0.5)** with the same depth; latch changes crossfade over 30 ms | Wander gives Instability a use with no lights (tape wow, chorus) |
| 9 | **Texture:** anticlockwise of noon (0.45) the loop's low-pass falls 18 kHz → 500 Hz and its low cut rises 8 → 150 Hz; 0.45–0.55 clean; clockwise a sample-and-hold rate 48 kHz → 1.5 kHz and bits 16 → 3 | "Bandwidth and digital degradation" on one knob, noon clean (as shift's Tone) |
| 10 | **Clear:** the loop fades out over 5 ms, then a per-sample gate lets no read older than the clear through (gate = clamp((time since − read time) × 500)) and the filters restart | Silent at once, and a strike straight after rings normally (no dead time while old buffer contents flush) |
| 11 | **Damp:** each line's gain eased (30 ms) to a ring time of 0.4 s (60 dB), low-pass darkened; a tap under 0.3 s clears at its release | The first version multiplied the gain by 0.3: a 5 ms line died at ~2000 dB/s, not like a hand on strings |
| 12 | **Strikes:** a one-sample impulse (alt Start < 0.05) or a burst decaying 1–300 ms through two one-poles 12 kHz → 400 Hz; into both lines (different noise each), and heard directly too; at most 6 at once | Plucks and struck bars at short times; a strike is heard as it lands, not only after the line's delay |
| 13 | **Breath:** two independent noises (3 kHz one-pole) at −80 .. −20 dB, always plus a −90 dB whisper | The whisper lets a loop past unity start by itself |
| 14 | **Drive:** parallel, blended in over the first quarter of Blend, pre-gain ×1 → ×32; soft (tanh) → hard (clip) → asymmetric (tanh(x + 0.7) − tanh(0.7), DC-blocked) on alt Window; **level-matched** (rms ratio, 10 Hz) | "Character and harmonic complexity, not loudness": every setting measured within 0.1 dB of clean |
| 15 | **Stereo (alt Size):** inputs and outputs both: A = (L + s·R)/(1 + s), out L = (A + s·B)/(1 + s), the same for B / R; default 0.25 | A on the left and B on the right, cross-coupled by amount; no widening tricks |
| 16 | **Output:** equal-power Mix (alt Blend), a level control (5 ms up, 0.15 s down, 3:1 above 0.6), `clip` method 0 for the tips, DC block | The loop is bounded by its own saturation; this only keeps the jack sane (quartet's lesson: no instant cut) |
| 17 | **No Pulse output, no reverb** | Not in the brief; the brief asks not to use conventional effects as substitutes. Easy to add: a Pulse from the network's envelope or each strike |
| 18 | **Stick name `034_mutual.instr`** (Csound user, after tabla) | — |

## Engine
- `instr 10` (controls, ksmps 32) turns the knobs into globals: glided times (40 ms half-time) minus the loop
  compensation, the four feedback-matrix gains, filter coefficients, grit rate and bits, modulation depths and mod
  tone, the latch weights, wander values, Clear count, Breath level, the alt values. Reset starts an `instr 12`.
- `instr 12` (a strike) adds an impulse or a burst to `gaExA`/`gaExB`.
- `instr 20` sends input + strikes + Breath into the `Mutual` opcode, then the wet pair (A left, B right, stereo
  blend) through `Dist`, Mix and the output level, and clears the strike buses.
- `Mutual` (setksmps 1), per sample: Clear state; times smoothed (1 ms); modulation source m = Ss·own + Sc·other +
  Ww·wander, low-passed (mod tone); read times T·exp(D·ln2·m), held to 3 samples .. 4.15 s; read gates; two
  `delayr`/`deltap3` pairs, then the one-pole low-pass, the DC block, the grit (shared S&H phase, bits), the cubic;
  writes = input + matrix · outputs (two `delayw`s, matched in order with the `delayr`s).

## Tests (`tools/mutual_sim.py`, 2026-12-26: 35/35 in 6.18; `m609` 1/1; 6.11 under qemu clean)
| Scenario | Result |
|---|---|
| echo | Time A = 100 ms: first echo at 100.000 ms, then 100.000 ms apart; each echo 0.448-0.457 of the last (gain 0.491: a click loses its top to the loop's low-pass each pass) |
| ks | a struck 4.5 ms line: 219.99 Hz; Pitch ±1 octave 440.00 / 110.00 Hz (0.0 cents); with grit on 219.7 Hz (−2 c) |
| zones | Density 0.3: −70 dB within 0.5 s; 0.7: decays 7.7 dB/s; 0.8: starts from nothing, holds at −18.3 dB (±0.0); 0.98: −7.2 dB, centroid 1126 → 1459 Hz, peak 0.70 |
| growth | sustained level from 0.76 to 1.0: −26.9, −20.7, −17.8, −15.1, −10.7, −8.0, −7.4, −7.2 dB (no fall, largest step 6.2 dB) |
| coupling | off: 333.33 / 200.00 Hz; clockwise: lines at 126.8, 249.9, 373.8, 497.9 (harmonics of 125 Hz); anticlockwise: 188.2, 435.9, 560.0, 684.3 (odd harmonics of 62.5 Hz only) |
| dc | a 0.3 DC input: output mean 0.00002, the loop still rings |
| texture | anticlockwise: top band −18.7 dB vs −0.9 dB clean; clockwise: rate-reduction image at fd − 440 Hz, −12 dB |
| modes | input in A only, Instability 0.5: sidebands none −47.7, Self −7.4, Mutual −10.9, Cross −47.7 dB (B silent); Wander: echo pitch spread 0.87 Hz (none 0.00) |
| modtone | low mod tone −34.4 dB of sidebands, high −7.4 dB |
| excite | impulse: one sample, 0.315; burst at alt Start 0.6: 29 ms, centroid 1124 Hz |
| breath | off −108 dB; on −64 dB; alt Density +0.3 = +17.9 dB |
| clear | self-oscillating −14.7 dB → −86 dB, gone 4.4 ms after the release; a strike just after rings at −20.6 dB |
| damp | −14.7 → −33.1 (0.1-0.2 s) → −67.7 dB (0.3-0.4 s); released: −80 dB (not cleared), back to −15.2 dB |
| drive | THD −62 → −32 → −12 dB; level −22.6 dB at every setting; asymmetric: 2nd harmonic −16 dB (soft: −113) |
| stereo | apart: the left input −75 dB on the right; blended: correlation 1.000 |
| mix | dry correlation 1.00; wet 0.99 at the 100 ms lag |
| level | Density swept 0 → 1 with Breath, Self, coupling: largest 50 ms rise 2.7 dB, peak 0.76 |
| rough | every knob jumping every 150 ms for 30 s: peak 0.68, no NaN, no holes |
| sweep | 60 s of extremes: peak 0.85, no NaN; **CPU 0.60x the factory looper** (a later run said 0.20x with the looper reference three times slower: WSL drift, see INSTR.md) |
| m609 | Csound 6.09.1: compiles, rings, no NaN |
| 6.11 | the module's Csound under qemu (`firmware/dist/cs611_mutual.sh`): 20 s of the sweep, exit 0, 0 errors, peak 0.74, no NaN |

## Hardware questions
- CPU on the module (and on a Pi 3): the per-sample opcode is the heavy part.
- Instability's curve: is the middle of the knob the right amount of wobble on long lines, and on plucks?
- Breath's default level (about −60 dB): audible enough to feed a resonance, quiet enough on echoes?
- Damp's 0.4 s ring time and the 0.3 s tap/hold split.
