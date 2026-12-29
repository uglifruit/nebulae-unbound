# sc_interferometer: design notes

Built 2026-12-29 from the owner's brief "Spectral Interferometer" (an original instrument on the principles of
quadrature lock-in amplifiers, synchronous detection and frequency translation; the general inspiration is the
Joranalogue / Hainbach Collide 4, not its circuit or panel). Patch `sc/26_sc_interferometer.scd`, tests
`tools/sc_interferometer_tests.py`, guide `docs/manual/19q_sc_interferometer.md`, start card
`docs/manual/start/sc_interferometer.md`.

## Walk-through (2026-12-29, three rounds + a build summary)
| # | Question | The owner's answer |
|---|---|---|
| 1 | Engine | **SuperCollider** (Csound was recommended for Pi 3 reach and a per-sample loop) |
| 2 | Scope for the first hardware build | **All five modes** (recommended); the §11 extensions later |
| 3 | Reference on Speed / Pitch | **Speed signed** (centre exactly 0 Hz, right up, left down, the click flips), **Pitch = fine + 1V/oct** (recommended) |
| 4 | Mode select (an SC patch can't light an LED) | **Window, five zones** (recommended): visible, CV-addressable; stereo routing to alt Window, File freed |
| 5 | Main-layer pots | **Loop on the panel** (recommended): Start = loop time, drive to alt Start |
| 6 | Ping / phase reset | **Reset = ping** (recommended; as strike, resonator, west, mutual), Record = sync |
| 7 | File | **Tap = clear, hold = hush** (recommended): the one recovery action |
| 8 | Freeze | **Hold the loop** (recommended); in Detection also the detected magnitude/phase |
| 9 | Source | **Live / noise** (recommended): the LED shows it |

## Decisions made while building (for review)
| # | Decided | Why / alternatives |
|---|---|---|
| 1 | **Speed: 4 kHz × a^K, a = distance from the centre (0..1), K = log 800 / log 4**: 0 Hz at the centre, ±5 Hz at the clicks, ±141 Hz halfway, ±1 kHz at three quarters, ±4 kHz at the ends | A power curve passes through 0 continuously (no dead zone needed), and the encoder's slow steps (0.001) give fine control near 0. The click = 5 Hz: slow phasing / a stereo rotation, a useful landmark. Alternatives: an exponential with a dead zone; the click at 100 Hz |
| 2 | **Pitch multiplies the reference by 2^V** (the click = ×1), capped at 20 kHz | 1V/oct on the reference as the brief's CV mapping; at 0 Hz it does nothing |
| 3 | **Density fully anticlockwise = no filter** (the first 8 % crossfades into the band-pass, Q 0.5) | The brief's band-pass always colours; translating or ring-modulating a whole sound needs it out of the way: the "obvious route back to a simple sound" |
| 4 | **Resonance: Density = ring time 5 ms – 4 s** on a `Ringz` (input scaled to unity gain at its centre, pings ring at 0.5) | Q 25 rings only ~8 ms at 1 kHz: too short for percussion. A ring time gives the same decay at every pitch (as flutter) |
| 5 | **Overlap per mode**: bandwidth (a 4-pole low-pass after the multipliers, 20 Hz – open) in Interference / Translation / Resonance; the lock-in's bandwidth 0.1 – 50 Hz in Detection; **split → anchor** in Recursion | No dead control (brief §7). Recursion: see "The anchor" below |
| 6 | **Detection is heard as resynthesis**: A = 2(I cos + Q sin) (the band at the reference, in phase), B = 2(I sin − Q cos) (its quadrature) | The brief's convention; AC-coupled outputs can't carry the near-DC I/Q. The energy/phase aren't used as modulation yet (an extension) |
| 7 | **Branches per mode**: Interference A/B = sound × cos / × sin (×√2), Translation = up / down, Recursion = up / down, Detection = in phase / quadrature, Resonance = the ring / the ring shifted up | Two branches everywhere, so alt Window's routing means the same in every mode |
| 8 | **The return is branch A** (Recursion: up + down + anchor) | A return of L + R would turn Translation's two sidebands back into ring modulation |
| 9 | **Blend → loop gain: 1.6 b to 0.8 at noon, 0.8 → 1.0 by 0.9, then to 1.5 at the top** | Most of the travel near regeneration (brief §10 M2). 1.5: a shifted return walks energy out of the band each pass, so unity rarely sustains. A downward governor (Amplitude, 0.5 knee, ^0.8) + tanh bound the level |
| 10 | **Feedback is 0 after a load until Blend moves 0.02** | The brief's "on initialization, feedback must be zero or low"; a pot can't be reset |
| 11 | **Freeze = a level hold**: input shut, the loop gain becomes 0.7 × (the loudest since Freeze) / now, at most ×3 | A fixed unity gain can't hold a shifting loop (the energy walks out of the band in a second or two). The level hold keeps it alive while it keeps moving. Alternative: freeze the shift too (a static hold) |
| 12 | **File tap = the loop muted for its loop time + 30 ms** (the delay line empties), the resonator's ring time cut to 5 ms meanwhile; **hold = muted while held** | SC can't zero a delay line; muting the return for one loop time empties it |
| 13 | **Sync = a 4 ms dip, the phase to 0 at its foot** (`TDelay` + `Phasor` reset) | Click-free reset (brief §5.3) |
| 14 | **Pings: an impulse scaled to ring the band at 0.5** (0.25 / α for the RBJ band-pass, α = sin ω / 2Q), a noise burst scaled kImp / 8.5 (Ringz: 0.06); **noise scaled to come out of the band at rms 0.15** (its noise bandwidth π/2 · fc/Q) | A raw impulse into a narrow band is inaudible; a raw noise into a narrow band too. Pings go in after the drive, so the drive never clips them |
| 15 | **Drive: linear to 0.7, a soft knee to 1, gain-compensated past unity** (÷√drive); alt Start ×0.25 – ×4, noon = ×1 | A hot Eurorack signal through a tanh at "unity" would already saturate; this is clean at noon |
| 16 | **Loop time: two `DelayC` read heads crossfading over 40 ms**, switched by sclang at most every 50 ms; the LocalIn block (64 samples) taken off the delay | No Doppler bend inside a shifting loop. The shortest loop is 2 ms (the block is 1.33 ms) |
| 17 | **Mode changes crossfade over 50 ms**; all five paths run all the time | Cheap (3 % of the PC), and no switching clicks |
| 18 | **Live input = (L + R) × 0.707** into the processing; the dry is stereo | A mono source in L comes in at −3 dB, both sides of a stereo pair at +3 dB |
| 19 | **Output: DC block, a soft clip (linear to 0.7, towards 1 without pinning)** | The protective stage, separate from the creative ones |
| 20 | **Stick name `26_sc_interferometer.scd`** (SC bank, after harmonium) | — |

## The anchor (Recursion's Overlap)
A frequency-shifted return moves every partial by the shift on each pass, so with a band-pass in the loop the energy
walks out of the band: a ping climbs and dies (measured: +30 Hz per 100 ms pass exactly, then gone). Adding the
down-shifted branch spreads it both ways, but the filter's phase differs at the two frequencies, so the two paths
back to a frequency don't add up: it still dies at loop gain 1.5 (Q 3, 30 Hz). Only an unshifted share of the band
(the anchor) lets the band ring on by itself; and the shifted copies must be weaker than the anchor, or they make its
loop gain swing through zero every cycle (on average it loses). So Overlap in Recursion goes:
- 0: the up branch alone (chirps climb out of the band);
- 0 → 0.5: the down branch joins (power kept: 1 / √(1 + d²));
- 0.5 → 0.8: the anchor joins, the shifted pair falls to half;
- 0.8 → 1: the shifted pair falls to 0.3 (a steady drone with a gentle swirl).
Measured (feedback 1.25, 100 ms loop): from Overlap 0.8 on, a ping grows to the governor at Q 3 / 30 Hz, Q 12 / 3 Hz,
Q 3 / 200 Hz and Q 14 / −12 Hz; below it, every setting tried died within 1–3 s.

## Engine (one synth, `si_core`)
- Input: SoundIn L/R → (L + R) × 0.707 (or noise, Source) × (1 − Freeze) + the loop's return → drive.
- Filter: `BPF` (RBJ, peak 1) crossfaded with the unfiltered signal by Density's first 8 %; `Ringz` for Resonance;
  pings and noise added after the drive, scaled per band (sclang works the gains out at 50 Hz).
- Reference: one `Phasor` (signed rate, reset by Record's sync) → cos and sin by `SinOsc` phase.
- Shifter: SC's `Hilbert` (IIR); **its sign is the opposite of the brief's formula**: up = re·cos + im·sin.
- Detection: y × cos, y × sin through two cascaded `LPF`s at the lock-in bandwidth, `Gate` held by Freeze.
- Loop: return → two `DelayC` heads → `LPF` (damping) → `LeakDC` (4 Hz) → gain (Blend / Freeze's level hold) × hush →
  governor → tanh → `LocalOut`.
- Out: routing (alt Window), dry/wet (equal power), `LeakDC`, soft clip.
- sclang: `~siHandle` (state from OSC), `~siPlan` (state → settings), `~siCommit` (changed values only, head
  switching, triggers, the log). The tests drive the same functions into NRT scores.

## Tests (`python tools/sc_interferometer_tests.py`, 2026-12-29: all pass)
| Part | Result |
|---|---|
| logic (sclang) | Speed's curve (0 Hz, ±5 Hz clicks, ±4 kHz, 141 Hz / 1 kHz), Pitch 1V/oct, every curve, the anchor's weights, zones + hysteresis, feedback waiting for Blend, primed pings / syncs, File tap / hold timing, Freeze latch + jack, alt pickup + reset, the head switching and the messages |
| shift | 200, 440, 1000, 3000, 6000 Hz +100 Hz and 440 − 250 Hz: the wanted sideband at the input's level (±0.00 dB), **the other 56–62 dB down** (target ≥ 30); 100 Hz: 171 dB, 8 kHz: 68 dB; Speed centre = the tone unshifted on both sides (±0.01 dB) |
| ring | 440 × 100 Hz: 340 and 540 equal, the carrier 155 dB down; left/right correlation 0.000 (quadrature); bandwidth 200 Hz keeps a 40 Hz difference, removes the 840 Hz sum by 50 dB |
| detect | a 440 Hz tone in equal-power white noise found at its level (+0.00 dB), **signal-to-noise +32 dB**; the reference 30 Hz off: −34 dB; output phase = the input's (correlation +1.000), B in quadrature (+0.009); Freeze holds the tone after it stops (−0.11 dB) |
| res | the ping rings at 1000.0 Hz, **T60 0.500 s** (set 0.5), 4 s measured within 10 %, an impulse rings at 0.51, a burst within 10 dB |
| recur | a burst climbs 500, 530, 560, 590, 620 Hz (+30 Hz / pass); anchored + feedback 1.25: sustains (rms 0.16, peak 0.68); File tap: silence; a ping rebuilds it; Freeze holds it with Blend at 0 (rms 0.38); released: dies away |
| load | Blend fully up at load: no feedback; moved: it sustains |
| modes | mode changes and syncs without clicks (largest second difference 0.011); every mode at a sensible level |
| stress | 30 s of every control at random every 5 ms (fixed seed: modes, feedback 0.85–1, Q, speed, freeze, pings, clears, alt layer): finite, peak 0.999 (the soft clip), sounding; then feedback 0 + clear: silence |
| module | the shift score through **the module's own scsynth (armhf) under qemu**: identical to the PC's (largest difference 0); stress: finite, bounded, quiet at the end |
| live | boots in the PC's sclang (server muted, maxLogins 4), every control over the firmware's OSC encoder, the log in order, **CPU 3.0 % of the PC** (harmonium 8.3 %, steamworks 5.8 %) |

## Not implemented (the brief's §11 and some §5 options)
- The experimental extensions: spectral ecosystem, independent reference drift, spectral memory, cross-channel
  recursion, threshold triggers (and the gate out: an SC patch can't drive it), phase as a modulation source, sample
  excavation. alt Pitch is free for one of them.
- Detection's magnitude / phase don't modulate other blocks yet (brief §5.4 "internal modulation").
- USB / file playback as a source (brief §5.1, later).
- Through-zero audio-rate FM of the reference (brief §5.3, later revision).
- Signed / cross-channel feedback (brief §5.6, after the mono return is proven on hardware).
- The companion display shows the knobs and the card, not live values (reference Hz, energy): it stays
  patch-agnostic.

## Platform assumptions to confirm on hardware
- CPU on the Pi 4: expected low (3 % of the PC; the heaviest SC patches are ~8 %). The log prints the CPU after 20 s.
- The Pi 3 has no SC bank (the SC runtime is Pi 4 only), so this instrument is Pi 4 only; the core is small enough
  that a Csound port would be plausible.
- Input level: Recursion's anchor and the governor were tuned with a 0.1–0.2 test level; hot Eurorack levels go
  through the drive's soft knee.
- How Recursion's sweet spots feel (Overlap past ~2 o'clock, Blend past ~2 o'clock) needs ears; the curves are in
  `~siSplit` / `~siFb`.
