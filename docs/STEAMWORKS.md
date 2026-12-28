# STEAMWORKS (sc/24_sc_steamworks.scd): design

The owner's ask (2026-12-28), after Clockwork's *clocks* and *clatter* machines still didn't sound mechanical enough:
"If it's better/easier to make a new instrument that is all clunks/scrapes/mechanical ticks etc, then build that…
I'd like it to sound like a steampunk clockwork machine… DO make a new one, to go alongside Clockwork… It can sound
metallic, but not tuned. I'm away from keyboard, so use your initiative." Built in one go while they were away;
the decisions below are for the owner to review. Owner guide: `docs/manual/19o_sc_steamworks.md`. Tests:
`python tools/sc_steamworks_tests.py`.

## Why Clockwork's attempts missed
- **clatter** made every hit a burst of white noise through a broad band-pass. That reads as a hiss puff, not metal.
- Its gear clatter was **random** (Dust, a coin gate), which sounds like rain or crackle. Machines are **periodic**:
  the same parts meet at the same angles every turn.
- Both lived inside a wound mechanism that spends most of its life slow or stopped (noon = a quarter turn a
  second), so at a first try there was little to hear.

## Decisions
| # | Decision | Why |
|---|---|---|
| 1 | **A new instrument**, not a ninth Clockwork machine (Clockwork keeps its eight) | The owner's call. It also frees every control for the machine instead of winding |
| 2 | **Struck metal, not noise**: each part is a short contact pulse (a raised cosine 0.06–3 ms wide: narrow = a hard click, wide = a dull thud) into **16 inharmonic modes** (12 of the part, spread at random over its band; 4 of its frame), decays 1.5–90 ms, higher modes shorter | The physics of two metal parts meeting. Dense, unrelated modes that die within a fraction of a second sound metallic without ever giving a pitch |
| 3 | **12 parts × 8 variants rendered at load** into one buffer (one synth per variant, normalised per part, copied in), each hit a variant at random, ±6 % rate, −25…+5 % strength | Rich sounds for almost no CPU while playing; no two hits alike, so it never machine-guns |
| 4 | **One shaft, ten geared stations**, every station locked to the shaft's angle (hits a turn, a pattern of 1–16 steps, a phase), the angle wrapping at 64 turns (every ratio a multiple of ¼, so every pattern stays in step across the wrap) | The rhythm repeats every few turns, with interlocking polyrhythms, as real machinery does |
| 5 | **A flywheel** (the speed follows in ~2 s), a **brake** (stops in ~0.5 s, scraping), a **clutch** (Reset: the shaft back to 0 = every station's first step at once, a slam) | Heavy-machine behaviour; Reset doubles as sync to a clock |
| 6 | **Speed = engine speed** (0.08–3 turns a second, noon 0.47, fully anticlockwise stopped). No winding | The owner asked for a machine, not another wind-up; always busy at noon (~19 hits a second for the clockwork) |
| 7 | **Pitch = the parts' size** (playback rate, 1V/oct = ×2), not a note | Pitch stays musical (heavy ↔ tiny) while nothing is tuned |
| 8 | **Start = a three-gear gearbox**: even (every ratio rounded to a power of two), as built, odd (×1.25–1.75: polyrhythms) | A knob that changes the character in big steps, with a clunk, like a real gear change |
| 9 | **Density = mechanisms engaged** (2–10, in order of importance), **Overlap = wear** (up to 14 ms slop, 22 % missed teeth, 60 % bounces, loose bolts and chains rattling at random) | More / fewer things going on; precise ↔ worn out |
| 10 | **Window = metal**: brass (−4 dB above 3.5 kHz), steel (bright), cast iron (−12 dB, +5 dB lows) | Material without touching the rendered parts |
| 11 | **Blend = friction**: stick-slip through eight 3–9 ms modes on each slide stroke, a gear-mesh grind, the brake's scrape | The owner asked for scrapes; it has to be optional (0 = oiled, silent) |
| 12 | **Source = steam** (a chuff on each piston stroke, a leak, +25–60 % drive; alt Blend = pressure), **Size = the housing** (five broad resonances + FreeVerb) | Steampunk. The input isn't used |
| 13 | **Six machines on File** (clockwork, steam engine, trip hammer, loom, difference engine, automaton), tap = next, held = previous; **Record = new cam patterns** (a new seed: euclidean rotations, random steps, bursts and accents re-drawn) | Variety without menus |
| 14 | **alt Start = cam slip**: twice a second, a chance (up to 80 %) to flip one step of an engaged station | Slow evolution when wanted; 0 = fixed |
| 15 | **No alt Window damping** (dropped for CPU: it cost an audio-rate exp per hit player) | Cast iron already sounds dead |

## Engine notes
- **Control-rate gears, sample-exact hits.** The shaft and the stations run at control rate (a hit lands on a
  block, at most 1.3 ms late). Each hit is chosen in its block (part, variant, rate, strength, all latched at
  control rate) and `PlayBuf` starts it **two blocks later**. A control value reaches audio rate ramped across the
  block after it changes, and the gate envelope reaches 1 a block after its trigger. Starting earlier played the
  previous part (one block) or faded in the click (the tick's centroid fell from 7.8 to 4.2 kHz).
  `PlayBuf` reads its start position once, at the trigger, so nothing ramps through the buffer.
- **CPU.** The first build had every station and player at audio rate: 18.9 % of the PC. Moving the gears to
  control rate and dropping the per-hit exp brought it to 9.9 %; `PlayBuf` players brought it to **5.8 %**,
  constant whatever is engaged (scsynth runs every unit regardless). Clockwork is ~8.6 %.
- **Rendering at load**: 96 `sw_mkhit` synths in groups of 32, about 0.4 s, then `b_gen normalize` per part and
  `b_gen copy` into the one buffer (`PlayBuf` needs one buffer so the part can be picked per hit). 12 × 8 slots of
  (0.14 s + 1024 frames): 3 MB.
- **Levels**: per machine (`level`), balanced by loudness (the 99th percentile of 10 ms frames): 0.10–0.17, all
  within ~5 dB.
- **"Not tuned", measured**: the sharpest 20 Hz slice of a running machine stands 1.7–3.1× over its neighbourhood
  (−20 %/+25 %); a tone or a ringing resonance stands 10× and more. (Share-of-energy measures flagged the heavy
  parts' low thump as "pitch": 40–57 % of the energy sat below 200 Hz before the frame bands were raised.)

## Not done / to try on hardware
- CPU on the Pi (expect ~2–3× the PC's 5.8 %).
- Whether noon's pace and the default blend suit the owner; the levels against Clockwork's.
