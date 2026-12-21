# sc_spectral: Spectral Clouds+ on a compiled UGen

Built 2026-12-21. The owner: "Spectral Glitch still clicks really quite badly. Would it be better implemented in
CSound or SuperCollider?", then "Straight to SC" (over the recommended first step: an FFT 1024 Pd test).

`sc/20_sc_spectral.scd` is **the same instrument as the Pd `05_spectral`**: same panel, same algorithm, same
numbers (docs/SPECTRAL.md is still the reference for what every control does). The engine is our own SuperCollider
UGen **SpecBands** (C++, `sc/ugens/specsnap/src/core/bands.*`), built and shipped like SpecSnap (docs/SC_SNAP.md).
The Pd patch stays as it is.

## Why the Pd patch clicked, and what changed
- **The per-hop burst.** 05_spectral's whole STFT (~650 Pd signal objects, each over 2048 samples) runs in one Pd
  DSP tick of every eight. docs/SPECTRAL.md estimated a 1.7 ms (unpitched) to 3.3 ms (-36 st) burst on the Pi
  against Pd's `-audiobuf 5`, and named it the main risk. Offline the Pd output is clean: rendered through the
  scenarios below, its sharpest corner is exactly a sine's own (second-difference ratio 1.00). So the clicks on
  the module are the burst running late, not the algorithm.
- **SpecBands has no burst.** A hop's work is cut into 8 slices at fixed sample positions, one per 64-sample block:
  (1) controls, band tick, both forward FFTs; (2) analysis L; (3) analysis R; (4) synthesis L; (5) synthesis R;
  (6) inverse FFT L; (7) inverse FFT R; the frame is overlap-added at the next hop boundary. The cost: one hop of
  latency (2560 samples = 53 ms instead of Pd's 41 ms; the dry is delayed to match). The output is bit-identical
  whatever the block sizes.
- **Cheap angles.** libm's `atan2f` and `sinf`/`cosf` cost more than all four FFTs together (80 + 45 us per channel
  per hop on the PC). Like Pd's patch (a cubic atan, a cosine table), the engine uses polynomials: atan2 to 1e-5 rad
  (Pd's cubic: 5e-3), sin/cos to 4e-6.
- **Cost (PC, native, median per block position):** 12 / 34 / 35 / 38 / 38 / 6 / 6 / 10 us unpitched, 11 / 33 / 33 /
  81 / 82 / 5 / 5 / 10 us at -36 st, against a 1333 us block: about 180 us per frame, 1.7 % of real time (Pd on the
  same PC: 3.8 %, all in one tick). On the module expect a few times that; the hardware check is the owner's.

## Engine (`bands.cpp`, line by line after `tools/spectral.py`)
- FFT 2048, hop 512 (93.75 frames/s), sine window on analysis and synthesis, gain 1/(2n). DC and Nyquist are not
  passed (as Pd's `sp_nz`).
- **Band tick** (per frame, slice 1): maybe re-roll (Reset, or at random: Start below 0.1 = off, then a mean interval
  of 3 s .. every frame), smoothing `lp` (Window below 0.1 = snap, then tau 50 ms .. 3 s), band count 4 * 32^Size
  smoothed, drift u += -16 d|d| / fr (d = Speed - 0.5), the 128-band pass (smooth L and R, gates sqrt(2) s above the
  previous tick's threshold, R from (1 - spread) sL + spread sR), then mean, spread = clip(4.33 MAD, 1/32, 1),
  threshold = mean + (0.5 - Density) spread. The first tick snaps.
- **Analysis + store** per bin: magnitude, phase (turns), true frequency k + 4 princ(dphase - k/4); store M/F/P with
  freeze (hold), gather (max-hold with decay d = 60^-alt Size seconds to -60 dB, none while frozen), sealed (held
  bins advance at their stored frequency; gathering does too), re-capture (2 frames of the live input into the
  store). P is stored frame-centred (minus k/2), as in Pd.
- **Synthesis:** unpitched = the store. Pitched (|semis| >= 0.05) = peak-locked: bin k takes the loudest bin J of
  [floor(k/r - off), +2^lv), lv = clip(int(1.9999 - semis/12), 1, 4), with magnitude M_J W(k - r F_J) / max(W(J -
  F_J), 0.5) (W = the sine window's main lobe) and phase = an accumulator at r F / 4 per hop, reseeded from J's
  phase 40 ms after Pitch settles. Then the band mask `eff[int(n wrap(L_k + u))]`, eased per bin (0.35 a frame),
  texture (+-0.5 Overlap turns of noise per bin per frame).
- Real-time: as SpecSnap (FFT setup at PluginLoad; one RTAlloc of 135 KB per unit, its 3.10 exception caught: the
  unit then passes its input through and says so).

## The patch (`sc/20_sc_spectral.scd`)
- Knobs go to the UGen as they arrive (the curves are in the engine). Pitch -> semitones (pitch * 60 - 36).
- Freeze / Source / Record are latch states: freeze / sealed / gather. Reset and File are rising edges, ignored for
  1 s after load (stored states arrive at once), sent as `t_reroll` / `t_capture` triggers.
- Alt layer with 05_spectral's pickup: a value counts once it moves 0.02 from where its stream began; a new stream
  (150 ms quiet) or a jump over 0.2 (the alt-reset click) starts over. Start = spread, Size = gather decay, Window =
  tape time 25 * 80^v ms, Overlap = tape feedback 0.85 v, Density = wow v * 10/3 ms, Blend = tape mix.
- Post (SynthDef): 05_spectral's tape (DelayC with two-LFO wow, OnePole 3 kHz + LeakDC 30 Hz + the cubic soft
  saturation in a LocalIn/LocalOut loop), dry/wet with the dry delayed by `SpecBands.latency`, the soft clip (linear
  to 0.7, then towards 1 without pinning).

## Decisions made without a walk-through (the panel is 05_spectral's, already agreed)
| Decision | Why / alternative |
|---|---|
| A C++ UGen, not built-in PV_ UGens | Spectral Clouds' log-band gating, the store and the peak-locked pitch have no PV_ equivalents; `pvcollect` unrolls per bin in the language (huge SynthDefs, slow). Csound would need the per-bin logic in orchestra loops |
| FFT 2048 / hop 512, as Pd | the band layout, smoothing times and drift speed all assume 93.75 frames/s; 4096 would smear more |
| Spread over 8 slices, +1 hop latency (53 ms) | the burst is what clicked; 41 ms with one block per frame would be cheap enough now, but keeps the shape of the fault |
| Same `.so` project as SpecSnap, a second plugin | reuses the pinned pffft, the build, the qemu tests and the ABI checks; SpecSnap.so stays byte-identical (sha256 e0e4bede...) |
| Pd's quirks kept | band 0 for the top bin when drift is 0 (wrap(1) = 0), the threshold from L only, normal freeze taking the live (silent) phase: they are the instrument's sound |
| Soft clip, no limiter | as 05_spectral (the other SC patches use Limiter 0.98) |

## Tests
```
MSYS_NO_PATHCONV=1 wsl -u andy -- sh /mnt/c/Users/andyu/Documents/NebulaePD/tools/specsnap_build.sh   # + test_bands, native and NEON/qemu
python tools/sc_spectral_tests.py [workdir]        # logic (sclang), renders through the module's scsynth (qemu), live OSC
```
`tests/test_bands.cpp` (native and armhf NEON under qemu, 55 checks) redoes 05_spectral's offline measurements and
adds the engine's own:
- identity (flat gates): the input n + hop late within 7e-5; impulse latency exactly 2560; random block sizes and
  in-place buffers bit-identical to 64-sample blocks;
- bands (Size 4 / 128, Density CW all open / CCW none / noon about half), re-roll only on Reset at Start CCW;
- **clicks:** a 440 Hz sine through moving bands, second difference vs the sine's own: 1.00 (drift) / 1.00 (typical
  settings), as Pd's offline render (1.00 / 1.00). The 5 ms level-step count (the band pattern's tremolo, not
  clicks) 92 vs Pd's 159 (drift, Speed 0.75), 3 vs 3 (typical);
- freeze: normal + input muted falls (-14.5 dB; Pd -9.6), sealed holds 440 Hz at -0.03 dB;
- pitch: sealed 440 at -36 .. +24 st within 0.06 cent, level within 0.1 dB, other energy <= -24.5 dB (Pd -23 .. -51);
  live +7 = 659.3 Hz at the input's level;
- gather: 440 held under 660, decay 7.2 dB/s (alt Size noon: 7.8), Freeze stops it (-0.5 dB over 0.4 s: held bins
  each advance at their own stored frequency and beat slowly, +-2 dB; Pd's render of the same shows the same, +-1 dB);
- re-capture: File takes the live 660 under a sealed freeze and keeps out the later 880;
- drift: a cycle in 4 s at the Speed click, still at centre; spread: L/R correlation 1.00 -> 0.46 (Pd 0.36-0.62);
  texture CW: -6.7 dB (Pd -6.1), smeared; silence, full-scale noise at -36 / +24, DC, a full-scale square: finite.

`tools/sc_spectral_tests.py`: 22 logic checks (every control through `~specHandle`, pickup, primed buttons), then
the patch's own SynthDef through the module's scsynth 3.10.4 under qemu: calibration (unity, exact alignment of wet
and dry at blend 0.5 and 0, sealed freeze + Pitch +7, re-capture, let go, tape echoes every 224 ms), clicks (sine
through typical moving settings with Reset pulses, gather and Pitch -12), then the patch live in the PC's sclang
with every control through the firmware's OSC encoder.

## Hardware checklist
- No clicks on a held tone with Density, Size and Window at noon, Start CCW, Speed centre (the old fault), then with
  Speed off centre, Start up, Reset clocked, Pitch away from the click.
- The panel should feel exactly like 05_spectral, 12 ms later.
- CPU: if anything crackles, the module's log (`instr/diag_sclog.instr`) and the load figure come first.
