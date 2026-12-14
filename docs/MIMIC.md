# mimic.instr: design notes

Built 2026-12-14. A Csound phrase recorder after the owner's idea while discussing contour (Strange-R): "a clean
buffer; Record records the movement of the 1 V/oct pitch (and CV in), referenced to an incoming clock, then
distort from there", a phrase that "loops, or I can retrigger", of any length. Instrument `instr/mimic.instr`,
tests `tools/mimic_sim.py`, guide `docs/manual/17ip_mimic.md`. Stick `032_mimic.instr` (Csound user).

mimic reuses contour's tested parts verbatim (the weighted quantiser `QN`, the harmony tables and moves, the
dispatcher, the six voices and the space); they were assembled once from `instr/contour.instr`, with small marked
edits (one track, the Wave cycle from the take, pan by pitch, the Pulse source).

## Decisions
Two walk-through rounds on 2026-12-14 (every answer the recommended option; the name was the owner's pick).
Rows marked *(mine)* were my calls.

| # | Decided | Alternatives offered |
|---|---|---|
| 1 | **A separate instrument**, not a mode of contour | a mode on contour's File |
| 2 | **The take is as long as you record** (press to start, press to stop; 60 s at most); with a clock both ends snap to pulses | a fixed 2 s; a length knob; the time between two Resets |
| 3 | **Reset restarts**; a steady clock locks the take (restart every N pulses, stretched with the tempo); a pulse after a pause restarts at once | every pulse restarts; restart only, free timing |
| 4 | **Pitch transposes after the take**, relative to where it was when the take ended (held while re-recording) | ignored until the next take; transposed only at a restart |
| 5 | **contour's six voices** | one continuous follow voice; both |
| 6 | **contour-like panel** (Start / Size = the playhead once touched, Density, Overlap = variation never written, Window, Blend = space, Speed = rate) | time-first (a window start / length); a mix |
| 7 | **Source = record contour's walker** | overdub; follow the curve |
| 8 | **Record while looping: the new take starts at the loop's next top** and replaces it at the stop | overdub; replace at once |
| 9 | **File: press = undo (swap with the previous take), hold 1 s = clear** (the cleared take becomes the undo) | three slots; clear only |
| 10 | **Freeze lit = loops, off = once per Reset** (the LEDs say what's happening: Record lit = recording, Freeze lit = looping) | Pulse at the top as the indicator; firmware: Reset lit with the Pulse out |
| 11 | *(mine)* **Notes**: a new note where the pitch settles (25 ms within 0.1 st) at least a quarter tone from the last, at the moment it arrived; up to 512 notes. A glide records where it rests | every poll as a sample (a continuous curve) |
| 12 | *(mine)* **Clock** = steady pulses (two intervals in a row within 10 %); anything else is a retrigger. Two hand presses 0.8 s apart were first taken as a clock and the second didn't restart | contour's two-pulse rule |
| 13 | *(mine)* **Recording snaps**: armed until the next pulse with a clock (or the loop's next top while looping); the stop goes to the last pulse if it came less than half a period ago, else to the next. A take made with no clock locks to one that appears later (N = its length in pulses) | — |
| 14 | *(mine)* **Playback** is event-driven: each note's real length = (next onset − its onset) ÷ rate, the lead-in before the first note kept, so a pass lasts exactly the take ÷ rate; with a clock the rate is ratio × take ÷ (N periods) and the N-th pulse re-anchors the top (unless it came by itself < 30 ms before) | a time pointer through the take |
| 15 | *(mine)* **Variation** (contour's, per pass): reverse / rotate / invert with p = 0.9·max(0, Overlap − 0.35), a moved note (±(0.5 + 3·Overlap) st) with p = 0.2·Overlap²; never written into the take | — |
| 16 | *(mine)* **You hear what you record**: each note sounds (unquantised) as it is captured | silent recording |
| 17 | *(mine)* **alt layer**: scale (unquantised by default: the take plays exactly as played), interval stretch ½..2×, note length, trim, harmony, Pulse source, fine tune | — |
| 18 | *(mine)* A new take, an undo or a clear takes effect on the **next block** (0.7 ms), with everything read afresh: in the same block the player still read the old take's reference (a transposed first note, a 1.5 s first note after an undo) | — |
| 19 | *(mine)* **Output level**: flutter's gentle control (above 0.3 rms down in 20 ms, a block-peak clamp applied at once) before the soft limit; only the extremes reach it (very low notes stretched 2× on Reed or West while recording peaked at 1.0, now 0.86) | — |

**The firmware's Pitch** (read from `control.py` for this): the jack and the encoder arrive summed; 12-bit (about
1/40 semitone); once settled, changes under 0.005 (0.3 semitone) are ignored until a bigger one; values within
1/8 semitone of an octave snap to it; polled every ~5 ms. Notes are taken 25 ms after they settle, well after the
poll, so a sequencer's CV that changes with its clock is never caught half-way.

**LEDs** (from `ui.py`): an instrument can't light anything; the buttons show their own latch states, and the
firmware lights Reset with the end-of-loop only for Qu-Bit's granular looper. A small firmware change (Reset lit
with the Pulse out for every Csound instrument) was discussed as a later option.

**Also fixed in contour on the way:** its Neo-Riemannian harmony step had loops inside an `if/else` block (the
6.09 rule says not to; its 6.09 check never reached that zone). It is now written with labels, re-tested.

## Tests (2026-12-14)
`wsl -u andy -- python3 /mnt/c/Users/andyu/Documents/NebulaePD/tools/mimic_sim.py` (renders in `~/mimic_sim`) and
`python tools/mimic_sim.py m609`.

**25/25 in 6.18 + the 6.09 check.** Key measurements (seed 7):

| Scenario | Result |
|---|---|
| clean | at load: no notes, silence |
| record | a 7-note line: every onset within 1 ms (0.000, 0.100, 0.420, 0.701, 1.300, 1.480, 1.900 s), pitches exact; the take 2.401 s; loops every 2.4007 s; each pass the same notes at the same times |
| glide | a 1 s glide C4 → C5, then F4: three notes (C4, C5, F4), not every step |
| oneshot | Freeze off: once after the take, once per Reset, a Reset mid-phrase restarts it (7 / 7 / 4 / 7 notes) |
| clock | Record at 3.2 s starts on the 3.5 s pulse, the stop at 5.3 s goes to 5.5: 2.000 s = 4 pulses; tops on pulses every 2.0 s, then every 1.6 s on a faster clock (stretched), within 2 ms; a lone pulse after a pause restarts at once |
| transpose | Pitch +12 after the take: every note 12 up |
| undo | take 2 plays; File = take 1 (transposed by Pitch's move since); held = cleared, a Reset plays nothing; File = take 1 back |
| rerecord | Record pressed while looping: the new take starts at the loop's next top |
| walker | Source lit: a note every 0.3 s (Speed's tempo), played back |
| shape | trim 0.4 → 3 of 7 notes loop (0.70 s); stretch 2× → [0 4 8 14 18 24]; pentatonic → the take on the scale; Overlap 0.95 changes 50 % of the notes or their order, and back at 0 the take plays exactly; Start touched → the playhead zigzags (76 % flips), untouched = in order |
| pulse | a gate per note (17 / 17); the take's top: one per pass |
| sweep / CPU | 60 s of extremes: peak 0.86, no NaN, gate never stuck; a recording stops itself at 60.00 s and plays; CPU vs the factory looper **0.7x** playing, 0.5x worst |
| 6.09.1 | compiles, records a C4 → C5 take and loops it, C5 at +0.00 cents, no NaN |

## Hardware questions
- A sequencer into Pitch: are notes caught cleanly (the 25 ms settle, the quarter-tone step) at fast tempos?
- The clock lock: snapping the start and stop; a tempo change; a clock that stops.
- One-shot with triggers from a drum; retriggering mid-phrase.
- Is the walker (Source) useful as a phrase maker?
- CPU (it plays one note at a time: expected below contour's).
