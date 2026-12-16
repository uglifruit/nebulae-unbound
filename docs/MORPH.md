# morph.instr — design notes

Built 2026-11-14 **without a design walk-through** (the owner was away: "make auto decisions and carry on").
`instr/morph.instr`, tests `tools/morph_sim.py` (WSL Csound 6.18 + `m609` in 6.09.1), guide
`docs/manual/16_morph.md`. The owner's shortlist said "morph / scan"; both were built, morph first.

## Decisions for the owner to review
| # | Decided | Alternatives |
|---|---|---|
| 1 | **A = left input (live), B = a stick file** (through `mincer`, so B has stretch's speed/freeze/scrub), or the right input (Source), or a grab of A (Record) | A = left, B = right always (no files); A = file, B = input |
| 2 | **Blend = morph** (`pvsmorph`, amplitudes and frequencies together) | Blend = dry/wet with the morph position on another knob |
| 3 | **Overlap = cross**: crossfade (in the spectral domain) from the morph to `pvsvoc` cross-synthesis, A's partials under B's envelope, with +20 dB makeup at full | Separate amplitude / frequency morph amounts (tried first: amplitude-only morphing mostly gives B, not "A's notes in B's colour"); B's notes in A's colour |
| 4 | **Window = blur** (`pvsmooth`, 0.02–2 s) | Spectral smear (stretch's Window) |
| 5 | **Density = dry/wet** (loads at full wet) | Layers (as stretch); a spectral arpeggiator (`pvsarp`) on V/oct, as the idea list suggested |
| 6 | **Pitch = plain transpose** (`pvscale`) | Formant-keeping transpose (tried first: on simple spectra it moved the energy oddly) |
| 7 | **Speed / Start / Size = B's pointer**, stretch's map (centre frozen, clicks 1×) | B at normal speed only |
| 8 | **Freeze = hold A's spectrum** (`pvsfreeze`); B's freeze = Speed centre | Freeze both; Freeze B |
| 9 | **Record = B becomes the last N s of A** (until File) | Record = grab B from the right input |
| 10 | Alt: grab length, tone, reverb size/amount (as stretch) | — |
| 11 | Stick name **`007_morph.instr`** (Csound user, orange page, File; `999_fw_backup` and the rest move one along, Pearls to the yellow page) | — |

## Engine
- instr 1 (stretch's structure): file sample rates (`giRate[]`, the 6.11 mincer fix), a rolling recorder of A (two
  30 s buffers), B's source (file / grab), region, Speed → rate map, playhead with soft jumps.
- instr 90: B = `mincer` (2048, locked) at the file rate ratio, or the right input; `pvsanal` A and B (2048 / 512);
  `pvsfreeze` A; `pvsmorph` (Blend); `pvsvoc` B-envelope × A-frequencies; `pvsmorph` between the two (Overlap);
  `pvsmooth` (Window); `pvscale` (Pitch); `pvsynth`; makeup; tone shelf; `reverbsc`; dry/wet; `tanh`.
- An adaptive makeup (B's / A's level against the output) was tried for the cross side: it pumped and spiked on
  near-empty spectra, so the makeup is fixed (× 1 + 9 · Overlap).

## Tests (2026-11-14: 13/13 in 6.18, 1/1 in 6.09.1)
| Scenario | Result |
|---|---|
| morph | Blend 0 = A (439.8 Hz), 1 = B (659.9 Hz); Speed centre freezes B and it still sounds |
| cross | A's saw partials gated by B's noise envelope (on 0.054 rms, off 0), the 220 Hz harmonics carry 43 % of the energy; no discontinuities beyond the saw's own |
| freeze | A's 440 held after the input moved to 880 |
| pitch | +12: 440 → 880 |
| source | B = the right input (330 Hz) |
| grab | Record: B = A's earlier 550 after A moved on to 770 |
| full | everything moving for 70 s: rms 0.14, peak 0.92, no NaN, no clicks; CPU 0.79× the factory looper |
| m609 | Csound 6.09.1: compiles; B from a 44.1 kHz file in tune (659.9 Hz) |

## Hardware reports
- **Freezes (the whole module).** First report before 2026-12-13, offline nothing reproduced (opcodes audited against
  the 6.11 source, 6 × 180 s fuzz with the stick's files). Second on 2026-12-15 under fw uf2_11 (crash watch on): while
  turning knobs, silence, controls dead, LEDs frozen; switched off after 30-60 s. Nothing reached the stick
  (`neb_crash.txt` absent, neb_log ends at the 19:06:37 instrument load, no later boot). Frozen LEDs mean the app's
  main loop stopped; the in-app watchdog (10 s) wrote nothing either, so the whole app was stuck (GIL held in a C
  call, or the system itself), and the last resort (heartbeat stale 30 s, checked every 5 s, then journal and dmesg
  before the stick) had no time. The instrument allocates only at init and has no k-rate loops. The owner chose to
  wait for the next one and leave it hung **2 minutes or more** before switching off. If that still leaves nothing:
  the black box (status to the SD card every few seconds, read back at the next boot) offered as uf2_12.

- **Crashes: found and fixed 2026-12-16.** Under uf2_11 the crash watch caught five crashes in a row
  (`neb_crash.txt`): each time Csound segfaulted ("Csound tidy up: Segmentation fault") 39.1-39.3 s after morph's
  orchestra loaded, and the restart went straight back into morph. Cause: the rolling recorder's `tablewa`. In
  Csound 6.11 it keeps its own write position and wraps it with the table's bit mask, which is only right for a
  power-of-two table; the 30 s tables (1,440,000 samples) were written past their end from 30 s on, into Csound's
  heap, and the damage crashed the module a few seconds later. Reproduced on the module's own Csound 6.11 under
  qemu (`firmware/dist/morph611/`): "double free" / "free(): invalid pointer" at exit after 32 s and 70 s (with
  all 35 stick files or one), clean at 6 s and with `tablewa` removed (the other suspects, `mincer`, `pvsvoc`,
  `pvscale`, `reverbsc`, each removed in turn, still corrupted). **Fix:** the buffers are 2^21 samples (43.7 s);
  50 s on 6.11 under qemu: clean. Very likely the earlier freezes too (the same heap damage hitting the engine
  rather than killing it). To test on hardware: morph for several minutes.

## Hardware questions
- Levels: the cross makeup (+20 dB at full Overlap) with real material; the dry/wet default (full wet).
- CPU on the module (two analyses, one `mincer`, one resynthesis).
