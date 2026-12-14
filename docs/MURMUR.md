# murmur (Csound 031): design notes

A speaking instrument: a word a gate, from a bank of 1,123 words in 40 topics (sweet to dark), each linked to the
last; pitched onto a 1 V/oct note by pitch-synchronous grains (TD-PSOLA); vowels landed on a predicted beat.
Owner's guide: `docs/manual/17io_murmur.md`. Instrument: `instr/murmur.instr`. Bank tool: `tools/murmur_bank.py`
(+ `tools/murmur_words.py`). Tests: `tools/murmur_sim.py`. Firmware: uf2_10 (the stick's `words/` folder).

## Origin
The owner asked (2026-12-13) whether daylight noise's **sweet nothings** (20 HP, RP2350; a woman's voice, 6,586
words in 40 topics, a word per rise at SAY, TUNE / TEMPER / DRIFT, CHARM / CURSE, stereo, TALKING and MEAN outs) could
be rebuilt functionally on the Nebulae. Yes, with our own words and voice:
- **Their code** is GPL-3.0+ (the VCV plugin's `https://daylightnoise.com/vcv/source.git`, and the module's
  `https://daylightnoise.com/sweetnothings/firmware/source.git`, identical `src/core`). This repo is MIT: it was read
  for **methods only**; nothing was copied.
- **Their words** (`res/sweetnothings-words.bin`), panels and names are "all rights reserved ... may not be used in
  other works, including forks of the code: a fork must bring its own panels, sounds and names" (the plugin's
  LICENSE.md). The owner asked about using them for research first; that was declined on these terms (the repo is
  public). Hence our own vocabulary and a TTS voice, and no "SWEET NOTHINGS" nickname on the display.

## Owner's decisions (walk-through, all recommended options)
| # | Question | Chosen |
|---|---|---|
| 1 | Bank storage | the stick's `words/` folder, firmware uf2_10 (root audio files load into every Csound instrument) |
| 2 | Voice | Kokoro TTS (Apache 2.0); the owner picked **bf_emma** from eight rendered samples |
| 3 | Content | dark, no profanity |
| 4 | Name | murmur |
| 5 | Spare knobs | Density = hold, Window = throat, Overlap = space |
| 6 | Self-talk | auto: Speed = her pace; gates take over, ~2 s (or 4 beats) after the last she goes on alone; Speed's centre = gates only |
| 7 | Charm / Curse | Freeze = charm (latched: Nebulae gates toggle), Record = curse (every edge) |
| 8 | File | next word bank (held 1 s: the first) |
| 9 | Source | ears: input onsets say words |
| 10 | Alt layer | Window = scale, Overlap = Pulse mode, Start = sentence length, Blend = level |
| 11 | Vocabulary | ~1,200 words |

Not carried over: MEAN (no CV outs; instruments can't set LEDs), the 89-LED shell, SAY's "unpatched" detection (the
Nebulae can't see a patched jack: Speed's centre stands in), a held CHARM (gate inputs only toggle).

## The bank (tools/murmur_bank.py)
- Words: `tools/murmur_words.py`, 40 topics x ~30, our own lists. Words missing from the CMU Pronouncing Dictionary
  are dropped (17 were replaced). Rhyme family = the phonemes from the last stressed vowel (CMU).
- Voice: Kokoro-82M ONNX (`kokoro-onnx`, models in WSL `~/murmur_models`, renders cached in `~/murmur_cache/<voice>`),
  one word per render, 24 kHz. Trimmed (3 % envelope threshold, 10/20 ms pads, 3 ms fades) and levelled (the main
  vowel's RMS to 0.12, peaks under 0.95), then low-passed at 10.5 kHz (255-tap Kaiser FIR, zero phase: the marks
  stay put; `--refilter` applies it to an existing bank). `--from-dir` reads recordings (`<word>.wav`, any rate).
- Analysis: pYIN (librosa, 75-500 Hz, 5 ms hop); **pitch marks** one per period on the stronger polarity's peaks of a
  900 Hz low-passed copy, searched within 0.75-1.25 periods of the last; unvoiced stretches every 4 ms. Main vowel =
  the voiced run with the most energy; its onset/end = the first/last mark at 30 % of its peak RMS (on, v1); the
  hold's steady middle at 60 % (h0, h1); centre c = the median pitch over on..v1. Her own note = the median of c.
- Files: `murmur_<n>_voice.wav` (16-bit), `murmur_<n>_data.wav` (float32: header, 16 floats a word, topic and rhyme
  indexes, 2 floats a mark; every value exact in a float; word starts split hi/lo past 2^24). GEN01 with a negative
  GEN number reads it unscaled, exact in 6.18 and 6.09.
- Checked with a numpy PSOLA before any Csound: median 12 cents on notes within ±3 semitones of her note; at +9
  semitones 8 % of words read an octave low (pYIN or real period doubling), hence the fold to within 7.5 semitones.

## The engine (instr/murmur.instr)
- **Grains**: each voice (4; a fifth word steals the oldest with a 30 ms fade) walks its word's marks at her own
  pace while laying a grain (two marks wide, Hann halves, L and R the neighbouring gaps) every target period: the
  word keeps its length, the pitch moves (shift clamped to ±12, gain 2^(-shift/24)). Scheduling is k-rate with
  exact fractional start times; 16 a-rate players (4 a voice) render them: `aN = gaRamp + (block start - grain
  start)` (gaRamp = `tablera` of a 0..31 table), windows from `limit` + `tablei`, samples by `table3kt` (cubic,
  k-rate table number, so banks can switch under a sounding word). THROAT reads the grain at another step
  (formants move; window lengths follow, gain x throat for the overlap).
- **Target pitch** per voiced grain: c + towards(x)(note - c) + left(x)(own - c) - shape(x) 2.5 j/(N-1) (+ shape(x)
  -2.5 progress over the last word's vowel), x = Blend: towards reaches 1 at noon; her contour left goes 1 -> 0.5
  (noon) -> 0.1; the prosody shape rises in over the first quarter and out over the last.
- **The note**: Pitch (C3 at 0.6), an optional scale (nearest degree, ties up), folded by octaves to within 7.5
  semitones of her own note (sticky). Latched 30 ms after the word's rise (a sequencer's settle); at her own pace
  it tracks.
- **The beat**: the last 49 rises. Prediction: the last three gaps searched for in the last 48 (each within 4 ms +
  3 %), the gap that followed is next; else a steady pulse (last three within 8 %). Up to two predictions. A word is
  chosen early and started at (predicted rise - its vowel onset - half a target period), the half period because
  its vowel's first grain comes on the next synthesis period. A rise within 25 ms claims it; a word that reaches
  its onset 1.5 ms past the prediction unclaimed waits there (grains ping-pong over the onset's marks); unclaimed
  25 ms after, it fades and comes back as the next word. An unclaimed rise starts a word at once.
- **Sentences**: a rest (a gap over max(0.45 s, 1.6 x the median of the last three)) sets the length to the rises
  since the last rest (1..8); 4 at load. Alternate lines end on a rhyme for the line before's last word (couplets).
- **The walk** (contexts in a table: Park-Miller streams, exact in doubles; her talk 0, the line's cast 1, places and
  pace 2): first word = home; drift < 0.2 = a chant circle (an anchor, its rhymes at home, then random home words;
  2..5 of it said, the first weighted 2; under 0.1 the same word may repeat); else classes: the last word's topic
  (weight 1), its rhyme family (2 (2d)^0.7 below noon, 2 above), home (5(1-d)), anywhere on the tether (0.13
  x 12^((d-0.5)/0.3)), and with smoothstep(0.7..1, d) straight to the tether. The tether weights topic t by
  s²/(s²+(t-T)²) x its size, s = 1.25 + 5d. Picks are rejection-sampled: not the last word, not among the last 64
  (16 after eight tries), words with no rhyme partner kept half the time in topic classes (they count 1 against 2).
- **The line**: 64 words cast from their own stream with the temper, drift and length of the moment, four a block
  (spread so no block spikes). Charm plays it from the top (its words keep their sentence places); the main
  context is untouched meanwhile, so she resumes exactly where she was. The pace's random gap uses stream 2 so
  the line can't move her talk on (a bug the `line` test caught).
- **Places**: foulness f = smoothstep(0.1..0.9) of the topic's place on Temper; sweet share cos(f pi/2) to the
  wrap, dark share sin(f pi/2) to a place. Wrap = each ear its own chain of three Schroeder allpasses (g 0.5;
  3.7/7.1/11.3 ms left, 4.3/7.9/12.7 ms right): flat in each ear, decorrelated between them (white-noise corr ~0,
  speech -0.14). The first version (both ears + a side part of 8 taps added left / taken right) made each ear a
  32 dB comb: the owner heard her "metallic" on hardware (2026-12-14). Places: 6 (front, a bit off, off, well off, hard, at the ear),
  each a side amount, an ear delay (0.12-0.65 ms, by `vdelay`: a `deltapi` tap under one block read stale
  samples and the far ear came out gritty, heard on hardware) and a far-ear shadow (1-pole, 9 kHz to 1.5 kHz); five zones
  (front, near left/right, far left/right) with runs of 1-4 words, crossing sides favoured, the zone before
  disfavoured. Space at 0 = the plain mono sum; past noon `reverbsc`.
- **Out**: four `butlp` at 10.5 kHz (8 poles), level, `tanh`. The bank is read at 48 kHz by cubic interpolation,
  so its content near 12 kHz mirrors just above it: sibilants whistled at 12.5-14 kHz, -13 dB under the voice
  (-7 dB with Throat left), heard on hardware as "a high pitched noise with a word". With the bank's own 10.5 kHz
  low-pass and the 8 poles: -42 dB worst, -59 dB median (`clean` test).
- **Ears**: rms 120 Hz vs 6 Hz followers, onset when fast > 2.2 x slow + 0.002 and above -40 dB, 60 ms apart.
- **Pulse**: talking (any voice between its vowel's landing and v1), 2 ms low at a new vowel; dark words only
  (topics 20+); sentence ends (10 ms at the last word's vowel).

## Tests (tools/murmur_sim.py)
WSL 6.18 through the murmur venv (pyin), deterministic (giSeedFix), plus 6.09.1 (`python tools/murmur_sim.py m609`,
the 120-word test bank). Results are in the commit message.

## Lessons (also in docs/INSTR.md)
- `date` doesn't exist in 6.09/6.11; `seed 0` + `random` gives a per-load seed. `prints` with a string argument
  doesn't compile in 6.09.
- PSOLA's vowel lands on the next synthesis period: start half a target period early.
- A side part made of a few taps (L = W + S, R = W - S) is a deep comb in each ear (32 dB here): metallic. Decorrelate
  with a different allpass chain per ear instead (flat in each ear).
- A 24 kHz table read at 48 kHz mirrors its top octave just above 12 kHz: low-pass the source below ~10.5 kHz and
  filter the output steeply, or store it at 48 kHz.
