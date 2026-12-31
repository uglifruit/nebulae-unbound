# granular_plus (Csound, `instr/granular_plus.instr`, stick `037_granular_plus.instr`)

Built 2026-12-28 from a request the owner relayed from another Nebulae user:

> expand on a granular looper on original nebulae. the 2 main things for me are: a. size to be an absolute number
> so start will "scan" the file and the length of the played file will remain the same - and the pulse out will
> remain stable so it wont change the sync to other modules b. the ability to load files with a knob, so you can
> easily jump to the first or the last files on your stick. [...] and then you have the files button free to be
> assigned with a function (it would be great when there could be a way to sync the grains to an external clock)

Owner's constraints: Csound, Pi 3 compatible if possible. Guide: `docs/manual/17iu_granular_plus.md`. Tests:
`tools/granular_plus_sim.py`.

Explainer images for the requester (redraw with `python tools/granular_plus_images.py`):

![Granular Looper Plus panel map: the changed controls in orange, each with what it did on the factory looper](img/granular_plus_changes.png)

![Loop timing: on the factory looper, Start changes the loop length and the pulse rate; on Plus the window keeps its length and the pulse stays even](img/granular_plus_timing.png)

## Decisions (two walk-through rounds; the owner took every recommendation, and chose the name)
| Question | Choice | Alternatives offered |
|---|---|---|
| Engine | Qu-Bit's `a_granularlooper` (MIT), its mincer + partikkel engine, recorder and windows kept | — |
| Firmware | Stock only: a Pi 3 can't install ours, so nothing from uf2 (no `resetgate`, `gatelevels`) | — |
| File knob | **Window** = file (CV-able); grain shape -> alt Window; drop-outs -> alt Blend; input FM dropped | alt Window = file; Blend = file |
| Size / pulse | **The loop period = Size (and the clock) only**; Speed = the playhead's speed inside the loop (window = loop time x speed) | tape-like: period = Size / Speed |
| Clock | **Reset jack**: two equal intervals lock; Size counts beats; an off-beat pulse restarts | File jack as clock |
| File button | **Grain sync, lit** (latching: the firmware draws the LED); Density = divisions of the beat | reverse; random file |
| Recording | **As factory** (free length, overdub, alt Record); Start / Size window into the take | snap takes to the pulse |
| Name | `037_granular_plus` (the owner's pick) | steadyloop, grainloop |

Details decided while building:
- Size free: 10 ms .. 10 s, exponential (0.01 x 1000^Size). Clocked: 12 ratios 1/16 .. 16 beats, hysteresis 0.01.
- Start: window start = Start x (length - window), so the window stays inside the file; past the end (window longer
  than the file) the playhead wraps.
- File select: slot = 1 / files, a change needs the knob a quarter slot (at most 0.02) past the edge; 8 ms fade
  out, switch, 8 ms fade in.
- Clock range 30 ms .. 4 s per pulse. Locked, a pulse within 0.2 beat of a whole beat is a clock pulse; three
  off-beat pulses with two equal intervals = a new tempo; tempo = mean of the last 4 beats; phase: half the error
  over half a beat. The clock stopping keeps the last tempo; File + Reset forgets it.
- Grain sync divisions 1/4 .. 32 per beat (per loop with no clock), one-sample pulses into partikkel's `async`
  with the grain rate 0 (the factory's own sync mechanism); grain size from the effective rate.
- Freeze = speed 0 (factory): the playhead stays, the loop keeps pulsing, Start still moves the window (the window
  uses the knob's speed, so freezing doesn't move it).
- Recording restarts the loop at the first take's start and end, as on the factory, but not while clocked (the
  clock owns the downbeat).
- EOL: 20 k-cycles (27 ms) at each loop start and restart; loops under 40 ms set `gksizestatus` (EOL held low), as
  the factory does over 25 Hz.
- With no files on the stick it runs on live input.
- The factory's run-time `ftgen` "clears" are left out (see docs/INSTR.md): 85 MB instead of 304 MB.

## What the firmware won't give it
The firmware special-cases the name `a_granularlooper`: the Reset light flashing at each loop end (here it flashes
on Reset presses), the alt File order, and the Source gate ignored under alt Freeze (the factory's grain sync from
the Source jack). Naming this instrument `a_granularlooper` would get them, but would also make the firmware drive
`file` as a file counter; not done.

`file` is shared in the settings: the factory stores its file number there, so after the factory looper File may
start lit (sync = file value > 0.5, which matches the LED).

## Tests (2026-12-28)
`tools/granular_plus_sim.py`: 6.18 (WSL) 28/28, 6.09.1 (`m609`, a 44.1 kHz file) 4/4, the module's 6.11 under qemu
(`m611prep` / `firmware/dist/cs611_granular_plus.sh` / `m611check`, 20 s of everything moving) 2/2.
- scan: pulse 1.0000 s exactly while Start moves; Start 0 / 0.5 / 1 = the first second / the middle / the last.
- speed: 1x, 2x, 0.5x, -1x, Freeze: pulse 1.0000 s throughout; 2x reads a 2 s window, -1x plays it backwards.
- files: three files (one stereo) on Window; +-0.006 CV noise on a slot edge = no flicker; 0 clicks.
- clock: +-3 ms jittered pulses; Size 2 beats = 1.0 s (0.9987..1.0027), within 4 ms of the clock's beat; 0.5 ->
  0.6 s relocks (1.1987 s); stop keeps it; a lone tap restarts; File + Reset frees it; 0 clicks.
- sync: 4 per beat = 123..126 ms apart, on the grid +-1.3 ms; no clock: 4 per 1 s loop, exact.
- live: a take plays back after the input stops; the loop pulses 1 s over it.
- full: CPU 0.84x the factory looper (WSL), 85 MB vs 304 MB.

## Alpha Plus (`instr/granular_alpha_plus.instr`, stick `038_granular_alpha_plus.instr`)
Built 2026-12-31. After trying Plus, the requester explained what they had meant (relayed by the owner):

> the size should define the length of the file and it would remain fixed, but relative to the actual size. thus,
> for example fully clockwise we have the full length of the file, in the middle (12 oclock) half the size of the
> file etc. so for instance if the file is 2 seconds with size at 12, we have a 1 second length and start will move
> this [...] so the final length is always the same, defined by the size and start scans the file

The owner asked for it as a separate instrument for the requester, next to Plus, named Granular Looper Alpha Plus.
The file is **generated from Plus** by `tools/granular_alpha.py`: asserted replacements of the header, the
loop-length section and the playhead section, so fixes to Plus reach both (rerun the script after editing Plus).
Guide `docs/manual/17iv_granular_alpha_plus.md`.

| Question (one walk-through round) | Choice | Alternative offered |
|---|---|---|
| How far Start reaches | **Inside the file**: start = Start x (length - piece), as Plus (the owner's pick) | the whole file, wrapping past the end (recommended: it matched the requester's "9 o'clock = 0:30-1:30") |
| Speed | **Plays the piece** faster / slower, pitch unchanged (mincer); the loop time = piece / Speed | as Plus: the loop time fixed, Speed reads more or less file |
| Clock | **Stretch to whole beats**: the nearest power of two, 1/16 .. 16 beats | restart on beats only; keep Plus's clock (Size counts beats) |
| Name | `038_granular_alpha_plus` (the owner's) | `038_granular_alpha` |

Details decided while building:
- Size is linear (the requester's noon = half); the piece is at least 10 ms and at most the file (or the take).
- The loop time uses at least 1/16 speed, so Speed at noon (still) keeps the loop pulsing, every 16 piece lengths
  (the playhead stays put; below 1/16 the playhead crosses only part of the piece before the restart).
- Freeze stops the playhead; the loop keeps the knob's time.
- Clocked: beats = 2^round(log2(piece time / beat)), changing only 0.15 octave past the midpoint (no flicker
  while a knob or the tempo drifts); the playhead's speed = piece / (beats x beat), its sign from Speed.
- The pulse out depends on Size, Speed, the file's length and the clock; Start never moves it.

Tests (`tools/granular_plus_sim.py`, WSL Csound 6.18):
- alpha_scan: Size 0.1 of a 10 s file: every 1.000 s while Start moves; Start 0 / 0.5 / 1 = 0-1 / 4.5-5.5 / 9-10 s;
  Size 0.25 = 2.500 s and 7.5-10 s at Start 1; no clicks.
- alpha_rel: Size 0.5 = 5.000 s on a 10 s file, 1.500 s on a 3 s file.
- alpha_speed: 1x / 2x / 0.5x / -1x / Freeze = 1 / 0.5 / 2 / 1 / 1 s; the same piece in tune at 2x and 0.5x;
  backwards at -1x; Freeze holds.
- alpha_clock: 0.5 s beats: a 1 s piece = 2 beats on the clock; a 1.3 s piece squeezed into 2 beats, in tune;
  0.5 s = 1 beat.

## Hardware questions
- Does the clock lock from the owner's sequencers (and divided clocks), and how fast do tempo changes follow?
- Is the EOL pulse steady enough for the modules it drives (the firmware reads it every ~5 ms)?
- File knob with many files: is a quarter-slot margin enough for CV noise and pot jitter?
- Pi 3 CPU at high Density (the factory's ceiling; this adds almost nothing).
