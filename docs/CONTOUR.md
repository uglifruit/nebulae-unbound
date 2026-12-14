# contour.instr: design notes

Built 2026-12-12. A Csound generative melody instrument after the owner's brief (CONTOUR), inspired by the Stochastic
Instruments Strange-R. **The contour is stored before it is quantised**: a captured phrase keeps its identity
through any scale, root, range or harmony, and the performer shapes melodic movement rather than notes.

Instrument `instr/contour.instr`, model `tools/contour_model.py`, tests `tools/contour_sim.py`, guide
`docs/manual/17il_contour.md`. Stick `028_contour.instr` (Csound user).

**Strange-R, read for this (its manual v1.21).** ρ is trend/correlation, ∆ deviation (−∆ alternation, the
maximum S&H). Three loops (X/Y/Z) hold contours, not notes, and the same joystick keeps moving them (the stick is
zeroed internally at capture: a documented gotcha). Quantiser last (36 preset scales, transpose / modal shift /
circle of fifths applied on release), per-note ρ/∆, a chaotic LFO pair moving the centre, TrEG envelopes with
probabilities, clock up to audio rate (a VCO mode), live input as the contour. It is a mono CV source with no
sound of its own; its algorithm is unpublished, so ours is original.

## Decisions
A two-round walk-through on 2026-12-12 settled the brief's conflicts; every answer was the recommended option,
except scope (the owner chose everything, Phase 4 included). Rows marked *(mine)* were my calls inside that frame.

| # | Decided | Alternatives offered |
|---|---|---|
| 1 | **Csound** (the Pulse out works there; drip's clock, voice pool and test harness) | SuperCollider (patterns are easier, but no Pulse out, 32 ms latency, 5-10 s start) |
| 2 | **Phases 1-4 before hardware** | Phase 1 first; Phases 1+2; Phases 1-3, then 4 |
| 3 | **Blend = Ensemble**: A alone → + B → + C; space on alt Blend | alt Blend = ensemble (Blend = space, as the brief); File steps 1/2/3 tracks (no LED) |
| 4 | **Freeze latches; touch to steer**: an exact loop until Start/Size move > 0.03, then they steer the playhead with the same walk | Strange-R's relative "zero at capture" (transpose / vary); momentary Freeze |
| 5 | **Record = WRITE, File press = RESTORE (held 1 s = step 1), Source = INPUT** | Restore on File hold; Source = legato instead of input |
| 6 | **alt Overlap = length; tonal weighting joins Harmony on alt Window** | fixed length sets on File hold; alt Size = length (range following Delta) |
| 7 | **Phase 4 = a Wave voice + an oscillator zone at Speed's top** | Wave voice only; oscillator zone only |
| 8 | **Pulse = track A's notes** | routable on File hold; all tracks' notes |
| 9 | *(mine)* **alt Speed can't carry clock division** (it is the Nebulae's input gain and never reaches an instrument): with a clock, **Speed is the ratio** (drip's 15 ratios, noon = one step per pulse) | — |
| 10 | *(mine)* **The walker**: v = ρv + √(1−ρ²)σn, x += v. The √(1−ρ²) keeps the step size the same at every ρ (measured: median step 1.31-1.49 st across Start 0.1-0.9 while the step correlation goes −0.77 → +0.60). ρ = sign(u)·\|u\|^0.85 (u = 2·Start − 1), capped at −0.95 / 0.97. σ = 0.45 · 2^(6.3 (Size − 0.03)/0.9) semitones, 0 below 0.03; a leap (±3σ) with p = 0.08·Size²; Size ≥ 0.95 = S&H | a plain random walk (ρ would change the interval size); Strange-R's −∆ as a separate alternation |
| 11 | *(mine)* **Bounds: reflection (a fold), with a weak pull off the last fifth of the range applied to the position** (on v, a negative ρ flipped it each step and a zigzag could stay at the edge) and a slow wandering centre. Wrap / attract / clamp have no free control: listed here for later | a boundary-mode selector |
| 12 | *(mine)* **Memory**: three 128-step rolling buffers of what was played (contour, rhythm die, accent die, ratchet die, note). Freeze copies each track's last 64 into a working memory and an untouched original; the loop is the last L of those 64, so the length can change while locked | capture exactly L steps |
| 13 | *(mine)* **The note depends only on the contour and the harmony**: the weighted quantiser takes the three steps before it *in the phrase* (memory order when locked) as its context, quantised plainly. A loop's notes repeat exactly, a reversed pass plays the same notes backwards, and a re-quantised phrase keeps its direction (measured: no reversals in 12 scales) | the last notes actually played (a loop's first pass would differ) |
| 14 | *(mine)* **Weighted quantiser**: candidates −7..+8 semitones; score = −d² + 2.2W·importance + 0.6W·ln(interval preference + 0.02)/4 − 0.5W·(recent repeats); a fixed tie-break. Importance: root 1, fifth .75, third .6, seventh .35, others .15 (a chord: its tones .8/1). Interval preferences from Workshop-Tonnetz `melody.cpp` | a probabilistic pick (a locked phrase would change) |
| 15 | *(mine)* **Harmony on alt Window**: below 0.5 the weight W = 2·value; three moving zones (modal / fifths / Neo-Riemannian), W = 1, a change with p = 0.1 + 0.9·(place in zone) at each of A's phrase boundaries, one step at a time, drawn home (the further away, the likelier back). NR moves P, L, R, LR, RL; then RLR, PL, LP, PR, RP, N; then S, H (Workshop-Tonnetz's set), weighted by 1/(1 + 0.6 max(0, fifths from home − 2)); the chord's own pentatonic / diatonic / chromatic scale gives the passing tones | per-note ρ/∆ (Strange-R's "eddies"); a gate to step the harmony |
| 16 | *(mine)* **Evolution (Overlap)**: a Lorenz system at one time unit per ~25 s, normalised; ρ += 0.35·d·x, Size × (1 + 0.35·d·y), Density × (1 + 0.3·d·z), timbre += 0.2·d·x (d = Overlap, half while locked). Size and Density are scaled, not offset, so 0 stays still / silent | additive (Size 0 wandered: a still line moved) |
| 17 | *(mine)* **Locked variation**: per step a replacement (p 0.2·Overlap², ±(0.1 + 0.25·Overlap)); per pass a transform (p 0.9·max(0, Overlap − 0.35): reverse / rotate / invert round the mean) and a quote of 2-4 steps from another track (p 0.8·max(0, Overlap − 0.75)). WRITE applies a pass's transform and quote to the memory at the pass start | — |
| 18 | *(mine)* **Tracks**: A ticks every step, B every 2nd, C every 4th of one master count (they can't drift); A at the root, B −12, C +12; note probability ×1 / ×0.85 / ×0.5; B on Window's voice, C on the next voice along; caps 6 / 3 / 3 of the 12 voices | independent clocks per track |
| 19 | *(mine)* **Lengths** (alt Overlap): A 4 5 7 8 12 16 24 32 64; B 3 4 5 5 9 12 20 24 48; C 16 12 16 12 16 24 32 48 64 | — |
| 20 | *(mine)* **Voices**: 12 always-on instances (drip's pool: same-track legato reuse, else the quietest under the track's cap, a 2.7 ms choke above −60 dB; an idle voice costs nothing). **Pluck** = `wguide1` (its loop is shortened by the one-pole's phase delay **plus one sample**, measured), T60 from Window and note length. **Mallet / Bell** = 6 `reson` modes (drip's exact-tuning scaling) between two anchors each (marimba ↔ wooden bar; glass ↔ metal). **Reed** = `vco2` pulse → tracking low-pass + a formant + breath, delayed vibrato. **West** = FM (ratio 1-4 on Window) → sine fold → low-pass gate whose cutoff never goes below 2.5·f0 (closing through the note dragged it ~5-10 cents flat). **Wave** = the track's phrase, centred and normalised (a still phrase → a triangle), stepped ↔ smoothstep with each edge at least two samples wide | `pluck` (i-rate pitch); `streson` (NaN in 6.09) |
| 21 | *(mine)* **Oscillator zone**: Speed ≥ 0.92 (out below 0.89); cycles per step 64 → 1 across the zone. **Position j of the cycle holds the newest step ≡ j (mod L)**, so each step replaces one segment in place (a scrolling window jumped the phase every step: 10-50 cents sharp). Levels quantised unless unquantised; dcblock, a key-tracked low-pass, an rms AGC to 0.2 (down in 10 ms, up over 0.6 s, at most ×4) plus a per-block peak clamp at 0.7, applied at once (a ramped clamp let one block through at the old gain: 4.5 into the limiter when the length jumped 64 → 4 while frozen) | a scrolling window |
| 22 | *(mine)* **Input**: L+R → 20 Hz low-pass → divided by a 3 s peak follower; sampled each step; + (Start − 0.5) and Delta's wander | pitch tracking of the input |
| 23 | *(mine)* **Defaults**: Start 0.6, Size 0.35, Density 0.75, Window Pluck, Overlap 0.2, Blend A alone; alt: major, two octaves, half-step notes, length 7, a little weighting, a small room | — |

## Engine notes
- **2026-12-14:** the Neo-Riemannian harmony step had its loops inside an `if/else` block (the 6.09 rule says no;
  the 6.09 check never reached that zone). Rewritten with labels; the harmony scenario is unchanged (90 / 96 / 96
  changes) and the zone runs clean in 6.09.
- **Instruments:** 1 launcher; 10 controls, clock (drip's: averaged period, PLL, single-tap re-align, glide back on
  loss; ticks only on a new whole step, so a phase pulled back never re-ticks), chaos, input; 20 the sequencer
  (harmony tables rebuilt only when their key changes, capture, restore, the tick loop over three tracks); 30
  dispatcher (ratchets per track, the voice pool, Wave cycles, Pulse, auto-gain); 40.01-40.12 voices; 45 the
  oscillator zone (skipped unless active or fading); 60 ER + `reverbsc` + dcblock + tanh.
- **6.09/6.11 rules**: array elements read into scalars before arithmetic (an audit found two in the ratchet code:
  a ratchet would have been silent on the module); no loop inside if/then; `kr` is reserved (a parse error).
- **Opcodes** checked in the module's own `libcsound64.so.6.0` (dumped from the SD image with debugfs into WSL
  `~/modlib`): wguide1, vco2, butlp, butbp, reson, rnd31, tablera, poscil3, tablekt, dcblock, reverbsc, tableikt,
  limit, downsamp, phasor, table, tablew, tone.

## Tests (2026-12-12)
`python tools/contour_model.py` (11/11: the walker, quantiser and playhead in Python, statistics);
`wsl -u andy -- python3 /mnt/c/Users/andyu/Documents/NebulaePD/tools/contour_sim.py` (renders in `~/contour_sim`)
and `python tools/contour_sim.py m609`. A listening set: `contour_sim.py listen` →
`firmware/dist/contour_sim/listen/`.

**42/42 in 6.18 + the 6.09 check; the model 11/11.** Key measurements (seed 7):

| Scenario | Result |
|---|---|
| rho | step correlation −0.77 / −0.06 / +0.60 at Start 0.1 / 0.5 / 0.9; median step 1.49 / 1.49 / 1.31 st (unchanged) |
| delta | mean contour step 0 / 0.81 / 2.05 / 4.73 / 7.83 / 7.96 st at Size 0 / .2 / .4 / .6 / .8 / .97; mean interval between notes the same order; Size 0 = one note |
| walk | 90 s × 6 extremes: \|x\| ≤ 1, longest stay beyond 0.9 = 14 steps, no NaN |
| capture | A 36 passes of 7, B 25 of 5, C 3 of 16: each the last L steps exactly, every pass identical (contour and notes); no step lost at the capture |
| requant | 12 passes through major, minor, major pentatonic, whole tone, chromatic: contour unchanged, no direction reversed, every note in its scale; Pitch +1 V = every note +1200.00 cents (worst 0.001) |
| steer | untouched (and moved 0.02): 199 steps straight on; Start → 0.1: direction flips 93 %; + Size 0.8: jumps 70 % (0 % before) |
| mutation | WRITE off: 11 steps varied, the memory never changed; on: 12 / 16 / 36 / 37 slots changed by 24 / 30 / 36 / 40 s; File: back to the capture exactly (difference 0); Overlap 0.4 vs 0.95: 23 < 36 slots |
| multi | 843 / 422 / 211 steps in 110 s, B and C on A's ticks; loop periods constant to a k-cycle (0.914 / 1.306 / 8.357 s) |
| clock | a 4 Hz clock: one step per pulse, within 1.3 ms; ratios 1, 2, ½, 4 exact; ±2 ms jitter → ±0.1 %; two taps → 2.5 steps/s; clock gone: no burst, back to Speed's tempo |
| manual | Speed fully left: 5 Reset presses = 5 steps, each within 1 ms |
| density | the share of steps sounding 0 / .34 / .72 / 1.00 at Density 0 / .3 / .6 / .85 (want 0 / .35 / .71 / 1); locked rests repeat; ratchets at the top (178 strikes for 101 steps) |
| voices | each strike measured alone: Pluck −0.00, Mallet +0.00, Bell −0.00, Reed −0.02, West +1.46, Wave −0.00 cents; long bells use 11 voices with 233 steals, largest sample jump 0.069 (no clicks); every voice idle 41.7 s after Density 0 (a metal bell rings to −60 dB) |
| harmony | weighting: root + fifth share 0.31 → 0.44, longest repeat unchanged (6); modal / fifths / Neo-Riemannian: 90 / 96 / 96 changes, every one on a phrase boundary of A, one step at a time (NR: one move of the set), notes in the mode / key / on chord tones |
| ensemble, input | Blend 0 / 0.3 / 1 = A / A+B / A+B+C; Source: the contour follows a 0.25 Hz input (corr 0.99; off 0.26) |
| osc | the cycle's period within 0.07 / 0.02 / 0.17 / 0.25 / 0.61 cents at Pitch 0.2 .. 1.0 (C2 .. C6); Freeze holds it (corr 0.9998 twenty periods apart); DC 0.44 % of rms |
| pulse | 475 pulses for 475 A strikes, B and C give none; highs 10.0 ms, lows ≥ 12.7 ms |
| sweep / CPU | 60 s of extremes: peak 0.668, no NaN, gate never over 10 ms. CPU vs the factory looper: 0.75x defaults, 1.08x sweep, **1.20x worst** (three tracks of long bells, ratchets, space; 35 strikes/s), 0.89x oscillator |
| 6.09.1 | compiles, plays, Size 0 = C4 on Wave (−0.02 cents), a locked Mallet loop repeats (corr 0.976), no NaN |

## Hardware questions
- CPU on the Pi at the worst case (three tracks of long bells, ratchets, space), against the factory looper.
- How Rho and Delta feel: is noon a useful "neutral", are the ends musical?
- Freeze + touch-to-steer: is 3 % the right dead zone?
- The 7 / 5 / 16 ensemble at different tempos; is C too sparse or too loud?
- The harmony zones: how often things change at each end of a zone.
- Clock follow and loss; Pulse into another module.
- Input: what kind of signal makes a good contour (through the Nebulae's AC-coupled input).
- The oscillator: tuning across the keyboard, and whether the evolving cycle is musical.
