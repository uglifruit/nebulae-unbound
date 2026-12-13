# flutter.instr: design notes

Built 2026-12-12. A Csound instrument after the owner's brief (FLUTTER), inspired by Meng Qi's Wing Pinger: two
resonant filters that ping each other. There is no oscillator: every sound is a filter ringing after a pulse, and
every pulse comes from a filter's ringing.

Instrument `instr/flutter.instr`, tests `tools/flutter_sim.py`, guide `docs/manual/17im_flutter.md`. Stick
`029_flutter.instr` (Csound user).

## What the Wing Pinger does (its published chart)
The manufacturer's manual is password-protected; the alex4 page and the VCV Rack thread (Koen Kaptijn's patch on
the Cytomic CF100 filter, with his own additions: a stereo swap, more divider steps, a trigger probability, a
quantiser, velocity from STEP, Rob Hordijk-style self-FM) give little detail. **The signal-flow chart from the
manual (linked in that thread) was read:** per channel, Filter → Comparator; its POS output clocks a Binary
Counter, which clocks the Shift Register and drives a Gate-to-Trigger that **pings the same filter** (and the
TRIGGER out); the **NEG output is the data of the other channel's shift register**; the register's Weighted Mixer
is the STEP that moves the filter's own cutoff; each filter's audio **exponentially FMs the other**. So the
original's filters ping themselves and couple through cross-FM and cross-fed register data; "A pings B" is the
brief's own idea.

## Decisions
A walk-through on 2026-12-12; every answer was the recommended option. Rows marked *(mine)* were my calls.

| # | Decided | Alternatives offered |
|---|---|---|
| 1 | **The modes choose the ping routing**: PING (none), DUET (cross), PATTERN (self, as the chart), SWARM (both; FM to 5 octaves) | an alt Route knob (self ↔ cross) in every mode; cross-ping only |
| 2 | **Source = INPUT in any mode; four modes** (the brief's FILTER = any mode + Input) | a fifth FILTER mode; input always on |
| 3 | **File held 1 s = HUSH** (choked in 20 ms, counters and pings cleared, registers kept; quiet until a ping) | resonance down only; Source = hush |
| 4 | **Alt layer**: Start / Size = ping strength A / B, Density = comparator sensitivity, Overlap = Pulse source, Window = FM balance, Blend = scale, Pitch = fine tune; alt Speed is the Nebulae's input gain (the brief's "input gain" for free). Stereo fixed (A 0.85 / 0.3, B mirrored) | the brief's list (separate thresholds, width on alt Blend; scale and Pulse by mode); width kept, scale by mode |
| 5 | *(mine)* **The filter**: a TPT (zero-delay-feedback) 4-pole ladder, the feedback solved each sample, the cascade's input saturated as 8·tanh(u/8). The headroom matters: with tanh(u) (and even 3·tanh(u/3)) a ring decayed twice as fast as set and a self-ping couldn't carry it to the next count, because near the oscillation threshold the loop gain is within 1 % of unity and any compression outweighs it | 2× oversampling (CPU would double: 1.42x → ~2.8x the looper); a nonlinear solve per stage |
| 6 | *(mine)* **Resonance compensation by ring time**: Start/Size set a T60 (0.04 → 20 s exponentially over 85 % of the knob, then self-oscillation k = 4..4.6). An analogue 4-pole ladder's poles are wc(−1 + k^¼ e^(±jπ/4)), so k = 4(1 − 6.91/(2πfT60))⁴ and the cutoff is f/(1 − 6.91/(2πfT60)) so the ring sounds at f. The same knob position rings the same time at every pitch, and the region below oscillation is most of the knob | the brief's "measured decay" table |
| 7 | *(mine)* **Pings last a quarter of the receiving filter's period** (≥ 1 sample): equally strong at every pitch. Fixed 3-sample pulses gave a tenth of the energy of a block-long manual ping and nothing sustained | fixed width |
| 8 | *(mine)* **Comparators**: Schmitt, up past +th and down past −th/2 (one edge per cycle of a ring above th), on the output **AC-coupled at ~20 Hz** (a filter pinged every cycle carries the pulse train's average and held a DC comparator high). Sensitivity th 0.003 .. 0.45 on alt Density | — |
| 9 | *(mine)* **Counters**: D = 2^(10(1 − Speed)), 1024 .. 1, continuous; a fractional D alternates its whole counts (an accumulator). Same D for both: the pitches set the ratio of their rates | separate D per channel |
| 10 | *(mine)* **A ping that wakes a quiet filter** (no comparator edge for two periods) **restarts its count**, so an answer comes D cycles after it. Restarting on every ping locked a filter out when the other pinged it faster than D | no restart (the modes sounded alike); restart on every ping |
| 11 | *(mine)* **Registers** (8 bits): A's is clocked by A's fires, its data = B's comparator low (the chart's NEG line), and vice versa; locked = the output bit recirculates (an 8-step loop). The top three bits (4/2/1) are the step: raw = 0 .. 2 octaves × Blend continuously, a scale = degree round(value/7 × Blend × 2n). The low three bits shade the ping's strength (0.55 .. 1) | a Rungler XOR |
| 12 | *(mine)* **Defaults**: PATTERN at load with a ping of each filter (it starts by itself); rings 0.5 (1.5 s); ping strength 0.7 (alt 0.3). Strong pings (1.6) made every mode the same: a ping that dwarfs the ring left over just restarts it. Lighter pings interfere with the ring they land on, and the modes part ways | strength 1.6 |
| 13 | *(mine)* **Pulse**: 10 ms high, ≥ 10 ms low, requests in the gap wait ≤ 20 ms; six sources | — |
| 15 | *(mine)* **Output level**: A 0.85 + B 0.3 (and mirrored), dcblock, then a gentle level control: above 0.3 rms (both singing, hard pings) the gain comes down in 20 ms and recovers over 0.6 s, a block-peak term (applied at once, not ramped) keeps peaks under the soft limit. Normal playing (−21 dB rms) never reaches it | a harder limiter (the worst case sat at −1.4 dB rms, crushed) |
| 14 | *(mine)* **No random numbers anywhere** (two renders are identical) | a noise source (the VCV patch has one) |

## Engine notes
- **Instruments:** 1 launcher; 10 controls (pitches quantised with `QS`, ring → k and cutoff with `RingK`, the mode,
  hush, manual pings, a ping of each at load); 20 the engine (`Flutter`, `setksmps 1`: both ladders, cross-FM from
  each other's previous sample, comparators, counters, pings, registers, coincidences); 30 Pulse + out (dcblock,
  A 0.85 / 0.3 B, tanh).
- **Order inside a sample:** frequencies (from the last outputs: an explicit one-sample cross-FM delay) →
  excitation → ladder A → ladder B → hush → comparators → counters → fires (pings take effect next sample).
- **Traps found:** inside a `setksmps 1` UDO `ksmps` is 1, so a "first sample of the block" counter reset every
  sample (a manual ping became a 32-sample pulse): detect the global flag's edge instead. A variable reused for
  two jobs in one instrument (`kgp`: the Pulse gap counter and the level control's previous gain) silently broke
  the gate's timing. Two automation lines
  assigning the same global (`gkfilestate`) in a test: the second wins. `kr` is reserved.

## Tests (2026-12-12)
`wsl -u andy -- python3 /mnt/c/Users/andyu/Documents/NebulaePD/tools/flutter_sim.py` (renders in `~/flutter_sim`)
and `python tools/flutter_sim.py m609`. A listening set: `flutter_sim.py listen` → `firmware/dist/flutter_sim/listen/`.

**32/32 in 6.18 + the 6.09 check.** No seed: the instrument is deterministic.

| Scenario | Result |
|---|---|
| ping | PING: T60 A 1.50 s, B 1.49 s for a set 1.55 s; quiet after; no automatic pings |
| pitch | the ring at the root C2 .. C6: −0.02 .. −0.06 cents (short rings), −0.35 .. −1.88 (long); offsets snap to the scale (G3, E4 exact) |
| ring | T60 0.08 / 0.24 / 0.73 / 2.14 / 6.12 s for a set 0.08 / 0.25 / 0.75 / 2.23 / 6.68; past the top a steady self-oscillation (±0 dB over 4 s, peak 1.17) |
| comp | Start 0.5 from C2 to C6: 1.54 / 1.52 / 1.50 / 1.48 / 1.44 s (set 1.55) |
| cross | after a hush, one Reset ping: A, then B answers inside the rings A starts, A answers B: 97 / 145 fires, 100 % answers |
| autonomy | defaults: 118 / 126 / 123 fires per 5 s at 5 / 15 / 26 s; rings 0.2: dead by 4 s, silent |
| divider | A's rate 2.00 / 8.10 / 32.3 per s for f/D = 2.04 / 8.18 / 32.7 |
| fm | A's pitch sd 0 / 447 / 1785 / 2777 cents at Window 0 / .3 / .6 / 1 (SWARM); energy off its own harmonics 0.01 → 0.99 |
| step | pentatonic: 7 degrees, all pentatonic; raw: free steps (205.7, 411.4 …); Record: register A an exact 8-step loop over 246 fires, the pitch pattern with it |
| sense | Start 0.50 → 0.52: only 9 % of A's fire times in common; a 3 × 2 × 3 survey: 3 silent, 3 periodic, 6 complex, 6 drones; in the interplay zone (rings 0.35) DUET = an exact ping-pong (120 / 120), PATTERN = B alone (0 / 292), SWARM = silence |
| stereo | L = 1.00 A + 0.35 B, R = 0.35 A + 1.00 B |
| input | Source: the input's clicks fire A 25 and B 33 times (off: 0); DUET + Input drives an otherwise silent system (244 fires) |
| hush | silent within 50 ms, no fires, the mode kept, a ping restarts it |
| pulse | 47 gates for 47 fires; at 525 fires/s still 10.0 ms high, ≥ 10 ms low; all six sources give gates |
| sweep / CPU | 60 s of extremes: out peak 0.93, filters 2.60, no NaN, no stuck gate. CPU vs the factory looper **1.3-1.6x** (measurements on a busy PC ranged 1.0-1.7x; worst case 1.4-1.7x); the worst case held at −12 dB rms, peak 0.92; the defaults (−21.5 dB) never reach the level control |
| 6.09.1 | compiles, plays by itself, A at C5 −0.3 cents, no NaN |

## Hardware fixes
- **2026-12-13: a click on the pings** (the owner: "the clicks on the pings sound like they are there when the pings
  finish"). Each register step (a counter fire with Blend up) changed the ladder's cutoff in one sample, which
  kinks the ring: a broadband tick ~50 dB over the ring's own highs, −52..−83 dBFS. In PING mode the steps keep
  coming through a ring, the last as it fades; in PATTERN each fire also starts the next ping, so it sat on the
  attack too. The base frequency (root × ring factor × step) now glides through two 1.5 ms one-poles per sample:
  the ticks are −116..−147 dBFS, the steps still instant to the ear (a V/oct jump is smoothed the same way). The
  earlier offline click checks missed it: their level floor hid a tick in a quiet tail. New scenario `stepclick`
  (fails on the old engine at −52 dBFS, passes at −116). Ruled out on the way: the ping's attack itself (smooth in
  6.18 and 6.09), the level control (steps only at full ping strength).

## Hardware questions
- CPU on the Pi (worst: SWARM, rings singing, full FM and step), against the factory looper.
- Where the interplay zone sits on Start / Size / Speed, and whether the default lands somewhere inviting.
- The modes: does DUET feel like conversation, SWARM like a swarm?
- Ping strength and sensitivity defaults; the hush.
- Pulse into another module from each source; Input with an external drum.
