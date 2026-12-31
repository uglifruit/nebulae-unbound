# 09_chop — design notes

A clocked tape chopper. First built on 2026-11-14 as an onset-slice sequencer (design walk-through with the owner:
source → sequencer → panel → buttons → alt layer); **reworked on 2026-12-30** to the owner's notes, which replaced
the onset slicing with clock divisions and the loop with a tape. Builder `tools/chop.py`, tests
`tools/chop_tests.py`, guide `patches/09_chop_README.md` (also the manual section `docs/manual/12_chop.md`), start
card `docs/manual/start/chop.md`.

## The owner's notes (2026-12-30) and how they were settled
| Note | Settled as |
|---|---|
| "If it's reading from a wav the blend knob should be blending from the wav to the stuttered version" | Blend = the straight tape ↔ chop while a WAV plays (a third voice plays the tape straight, in phase with chop); grabs keep input ↔ chop |
| "More than 32 slices is ridiculous ... 1/2/3/4/6/8/12/16/32 so the slices play back in meaningful chunks" | Speed = divisions **per bar** (owner's pick over per loop), nine zones |
| "'Back to step 1' should reset where in the wav we are (back to start) but if we got to end, then loop it" | Source = the next beat is step 1 and the tape starts again there; otherwise the tape loops at its end |
| "Without a clock in at all, assume the wav file is 16 beats long" | No clock: beat = WAV length / 16 (clamped 100–2750 ms); also after the clock stops for 2 s |
| "When there is clock, the length of the WAV is irrelevant, each clock division is just a beat. If the audio loops, the audio loops. If the incoming audio is used there is no detection - just the clock" | With a clock the tape runs at its own speed and loops wherever its end falls; no onset detection for WAVs or grabs |
| "The probability of reverse/stutter/ratchet depth/etc are per slice. And there should be an overall mangling, so it picks slices away from (or near to) the one it 'should' be playing" | Per-slice dice as before; Start = Mangle, one knob (owner's pick): chance m, distance up to max(1, m² × half the tape) steps |
| "With chop MIX at 100% it should still play the original sound as passthrough, if it's not chopping/glitching" (2026-12-31) | Blend full = chop, with the gaps it leaves (nothing loaded, dropped slices, a stab's tail) filled by the straight sound (the WAV, or the input), crossfaded by the slice envelopes; alt Pitch clockwise = silent gaps as before; a grab still plays its loop (all three the recommended picks) |
| "Can you try to make 'file' swap wav, even on a pi3" | Without `[file glob]` (Pd < 0.52) File tries `1.wav` .. `32.wav` (owner's pick over `chop1.wav` ..) |

## Panel
- **Speed** = divisions per bar 1/2/3/4/6/8/12/16/32 (16 at 3 o'clock); **Start** = mangle; **Size** = gate;
  **Density** = hits; **Overlap** = ratchet; **Window** = reverse; **Blend** = straight ↔ chop; **Pitch** = transpose.
- Buttons as before: Reset clock, Record grab, Freeze hold dice, File next / held = grab, Source = step 1 (+ tape).
- Alt: Start grab bars, **Size pitch jumps** (moved from Speed: one chance knob, up or down at random), Density
  swing (4/8/16/32 only), Overlap ratchet counts, Window edges, Blend stutter, **Pitch gaps** (original ↔ silent);
  Source + Record = alt reset.

## Decisions taken while building
| Decision | Why |
|---|---|
| The tape position is kept per step (position at the step's straight time + elapsed × rate, wrapped) | Exact over hours (no huge elapsed times in floats); swing doesn't move what a step plays |
| A slice is the stretch of tape under its step; mangle jumps whole steps from the playhead, ± at random | "Near to / away from the one it should be playing"; when the mangling stops chop is back on the tape |
| A hit lasts its slice + one edge, crossfading into the next | Back-to-back slices of a continuous tape were dipping at every step; now a straight replay is the file itself (offline: max difference 0.001 of 0.4) |
| A slice crossing the buffer's end is split there (vline~ jump, the ramp 0.02 ms later, the jump target compensated) | The tape loops mid-slice. vline~ drops a jump that shares its start time with a ramp |
| The first 3 samples are copied past the end of every slot | tabread4~ reads across the loop point |
| The straight tape: a voice re-anchored every 100 ms to the same playhead (250 ms ramps); a 3 ms fade around jumps | Stays in phase with chop (Blend 0.5 = 1.41 × the file offline), loops with the tape, follows Source |
| Steps come from a `[pipe]` scheduled at every beat (s0 = ceil(bt × N / 4) ..), cleared on re-anchors | Divisions that don't divide a beat (1, 2, 3, 6, 12) cross beats; the clock's lock/absorb logic is unchanged |
| Swing only for 4/8/16/32 | Their odd steps sit inside a beat; on 2 or the triplet divisions it would cross a beat or mean nothing |
| A WAV with no clock sets the tempo at the bar line where it starts (re-arming that beat's steps), and again 2 s after a clock stops | 16 beats = the file exactly, so the 4-bar pattern and the tape stay together |
| Pattern (dice) length: 4 bars for a WAV, the grab's bars for a grab; dice rolled only for the steps used | Freeze repeats with the tape; the roll at the pattern start stays as small as the old one at 16 |
| Onset analysis, slice tables, the 4-bar crop of long files: removed | The clock does all the chopping; the whole file (up to 43.7 s) is the tape |
| Pi 3 fallback: probe `1.wav` .. `32.wav` with soundfiler (synchronous), assuming 48 kHz stereo until the info outlet says otherwise | Vanilla Pd before 0.52 has no way to list a folder; the stock firmware sends Pd no file names; a failed read leaves the frame count at 0 on any version |
| Test prints off in the CPU test (`noprint`) | They were most of the measured cost |
| Gap fill = the dry source × clip(1 − (envelope 0 + envelope 1)) × (1 − alt Pitch), added to the wet side | The two voices' envelopes sum to 1 while chop plays (the hits crossfade), so the fill appears only in gaps and crossfades on the same edges; a straight replay is unchanged |

## Engine
- **Slots:** 4 stereo tables of 2^21 + 8 samples (43.7 s): 0/1 grabs, 2/3 files. Meta per slot: used length,
  bars, sample rate, mono.
- **Clock** (`[pd clock]`): restart / absorb / beat on each pulse, an internal beat after L + grace without one;
  `ch_beat 1` (a beat) / `0` (re-anchor). `ch_ext` = a pulse within max(2 s, 1.5 beats).
- **Steps** (`[pd steps]`): per beat, the bar's steps in this beat into a `[pipe]` (step, swing offset, relabel).
  Source sync: re-fire a beat up to 30 ms late as step 1, else the next beat is step 1.
- **Seq** (`[pd seq]`): bar line (relabel, grab end/start, switch) → tape position → dice at the pattern start →
  hit. **Hit**: dice → stutter / mangle / own slice, reverse, ratchet, jump → **ev**: next of 2 voices, index
  ramp split at the loop point, envelope; the other voice is choked. **Dry**: the straight tape voice.
- Control math uses `resonator.py`'s `E` compiler (`prog`, `val`, `when`, `loop`, `tape_assigns`).

## Tests (`python tools/chop_tests.py`, 2026-12-30: all pass)
| Scenario | Result |
|---|---|
| notempo | 4 s WAV, no clock: L = 250 ms, 62.5 ms steps, tape = time × 48 looping at 4 s; wet at Start 0 = the file (max diff 0.0012) |
| clock | 400 ms clock, 3.3 s WAV: L stays 400, the tape runs in real time and loops mid-bar; slices split at the loop; wet = the file |
| divs | all nine zones: N steps at bar + s × bar/N; swing 0.5 on 16 = odd steps half a step late; none on 6 |
| source | mid-beat: the next beat is step 1, tape 0; 10 ms after a beat: re-fired; the latch toggle is deduped |
| mangle | Start 0.25: ~26 % of hits jump ±1–2 steps; Start 1: all, up to 32 (half the tape); Freeze repeats a pattern exactly; no clicks |
| fx | reverse, ratchets, +12, jumps {−24 −12 5 7 12}, 13.5 ms stabs, Density 0.5 ≈ half, stutter; no clicks |
| blend | Blend 0 = the file (0.00007); Blend 0.5 = 1.41 × the file (in phase) |
| gaps | Blend full: nothing loaded = the input (1e-6); Density 0 = the file (0.00007); Size 0 stabs + fill = the file (0.00013); alt Pitch full = silent tails (80 % of samples) |
| grab | 500 ms clock: the bar grabbed (96000 samples) plays from the bar line and loops = the input (0.0026) |
| mono44 | tempo from the real length (L 250), 1 kHz stays 1 kHz, both outputs |
| clockstop | L 400 while clocked, the WAV's 250 after the 2 s timeout |
| filehold | grab → file → File held → grab, at bar lines, clock tempo |
| alt | 4-bar grab and pattern; alt Size jumps; Source + Record = none |
| pi3 | no `[file glob]`: presses load 2.wav, 5.wav, 2.wav; kick.wav never found |
| stick | the unit's WAVs: beat = length / 16, render bounded |
| cpu | per minute (no test prints): 32 divisions + ratchets 1.97× 04_glitch; 16 divisions ≈ 1.3–1.5× |

## Hardware questions
- Does the 16-beat assumption suit the owner's WAVs with no clock?
- Mangle's curve (neighbours first): too slow or too fast to go wide?
- CPU and control bursts at 32 divisions with ratchets on the Pi (Pd runs with `-audiobuf 5`).
- The Pi 3 path (1.wav ..) on a real Pi 3, and whether its Pd's `[soundfiler]` reports the sample rate.
