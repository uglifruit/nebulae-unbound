# sc_cmdloop (SuperCollider): design and decisions

Built 2026-12-16, the fourth of the owner's norns round 2 shortlist (docs/INSTRUMENT_IDEAS.md). After norns' softcut
sequencers: **ideas only**, no code. Guide: `docs/manual/19i_sc_cmdloop.md`. Patch: `sc/18_sc_cmdloop.scd`. Tests:
`tools/sc_cmdloop_tests.py`. Built while the owner was away after the walk-through.

## Decided with the owner (walk-through, 2026-12-16)
| Step | Decision |
|---|---|
| Source | Your input (Record grabs clocked bars, as chop) + the stick's `records/` folder (shared with the turntable, no new firmware); File held = back to the last grab |
| Commands | Programs + mutation: Start = one of 16 programs (16-step command sequences, gentle → wild), Density = random commands on top, Freeze = lock |
| Knobs | Layout A: Start program, Density mutation, Size step length, Overlap repeat size, Window transitions, Blend mix, Pitch transpose, Speed tempo. Alt: grab length, swing, command set, loop length, filter, mute depth |
| Buttons | Reset clock, Record grab, File next / held = last grab, Freeze lock, Source bypass |

## Decided while building (to review)
| # | Decision | Alternatives |
|---|---|---|
| 1 | **SuperCollider**, with sc_series' clock (the PLL, steps sent ahead of the 32 ms latency, a clock start cancelling a pending free-running step) | Pd (chop's engine) |
| 2 | **The grid**: 16 slices a bar; every command plays its slice from the grid, so transposing, half speed and the rest never drift. A file is its first 1–4 bars at the tempo when loaded (rounded to whole bars) | stretching the loop to the tempo |
| 3 | **Commands**: play; reverse (the slice backwards from its end); half / double speed; skip (the slice four steps ahead); repeat (its first 1/32–1/4 note, re-attacked with 3 ms fades); back (slice 1); hold (continues from where the last step's head would be now, at its rate); mute (alt Blend: silence → half) | — |
| 4 | **Programs**: 15 written ones and "16 = random commands every bar" (the "everything, all the time" end) | — |
| 5 | **Mutation**: per step a die and a command die, rolled at each bar unless Freeze is lit; a step is mutated when its die is under Density, so turning Density back restores the program. alt Density over half: speed commands only (play, reverse, half, double) | rolling at every step |
| 6 | **Step length** (Size): 1, 2, 4 or 8 clock pulses per command; the program advances once per command | — |
| 7 | **Transitions** (Window): each command's speed glides from the last one's over 0–0.15 s, and the edges fade 2–20 ms | — |
| 8 | **Grabs** start at the next bar line and last 1/2/4 bars (alt Start), recorded from the step's own time stamp, so a grab is exactly its bars (2.00 s for a bar at 120 BPM in the test); two grab buffers, so the last grab survives a file | — |
| 9 | **Loop length** (alt Overlap): the whole loop → its first beat (4 steps), exponentially | — |
| 10 | Found: `~arg` (an environment variable named after the keyword `arg`) makes sclang hang while compiling, with no error: the test helper is `~argOf` | — |

## Tests
`python tools/sc_cmdloop_tests.py` (syntax, logic, nrt, live, liveq, buttons): **logic (18)**: programs, mutation
and its pools, bypass, the mappings, each command's slice, the step length, Freeze and the dice. **nrt (8)**: on a
loop of 16 tones: play, half, double, reverse, transpose, repeat (9 re-attacks in 0.5 s), short fades, the glide.
**buttons**: a file, a grab at the bar line (1.99 s), File held = the grab, the first-second guard. **live**:
sc_pattern's clock test (the same code as sc_series): on 2026-12-16 the PC's sender scattered pulses by
32-54 ms, so it wasn't judged; a forced run passed every order check (one step per pulse, carries on, restart, no
flam), steps p95 14.8 ms against a sender off by up to 37 ms. `python tools/sc_osc_tests.py sc/18_sc_cmdloop.scd`: 2
controls. CPU on the PC 1.1 %.
