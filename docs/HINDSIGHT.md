# HINDSIGHT (sc/23_sc_hindsight.scd): design

The owner's pick from the 2026-12-28 ideas round ("Time machine. Go!", the platform list's **time machine**, now
possible without new firmware because uf2_18 sends the Pitch encoder's raw steps). It always records the last 30
minutes of the stereo input in RAM; you jog back into the past, play it against the present, loop a moment and save
it to the stick. Owner guide: `docs/manual/19n_sc_hindsight.md`. Tests: the tape core in
`sc/ugens/specsnap/tests/test_hindsight.cpp` (built and run by `tools/specsnap_build.sh`), the patch in
`python tools/sc_hindsight_tests.py`.

## Decisions (five walk-through steps, 2026-12-28, all recommended except the length)
1. **Memory: 30 minutes, stereo** (the owner's pick over 60 min with a fallback). **Model: DVR + mix**: the input
   passes through live; a playhead travels into the past and plays on from there at 1x; Blend mixes live and past.
   **Save: mark in / out**, write the span to the stick.
2. **Travel: Start = how far back** (curved: now · 10 s · 1 min · 5 min · 30 min; CV scans), **the Pitch encoder
   jogs** around that point (raw steps, uf2_18, `pitchsteps,hold`). **The jog scrubs** audibly with inertia; Start
   moves are quick crossfaded jumps. **Edges:** catching up with now merges into live; the playhead is held just
   inside the oldest audio.
3. **Buttons:** Record = in / out (the span loops) / third press = loop off; File = save; Source = **protect** (lit =
   recording stops, so the tape you have is kept); Reset = back to now (looping: the loop's start, so a clock keeps
   it in time); Freeze = pause the playhead. Saves go to `hindsight/hs_001.wav`, ... (24-bit stereo, at most 10 min,
   numbered: the module's clock isn't real). The design said `timemachine/`; the folder follows the name.
4. **Knobs: memory character.** Window = tone (dark - flat at noon - bright), Size = loop size (the marked loop
   shrunk from its in point to 1/2, 1/4, 1/8, 1/16), Overlap = age (the further back, the more worn: duller, wow;
   0 = perfect recall), Density = ghosts (echoes from further back bleed in), Speed = tape speed (1x between the
   clicks, up to 2x, down through a stop to -2x), the Pitch jack = transpose (pitch shift, the place in time kept).
5. **Alt:** Start = range (1 / 5 / 30 min), Size = loop seam fade, Density = ghost spacing, Overlap = hiss, Window =
   jog sensitivity, Blend = the past's level (to +6 dB), Pitch = fine tune ±1 semitone; alt Speed = input gain.
   **Jacks:** as the buttons, Freeze momentary (paused while high), Source = protect while high, File = save at most
   once every 30 s.
- **Name:** "time machine" is Apple's backup product; the owner picked **hindsight**.

## Platform facts that shaped it
- **RAM:** ~3.6 GB free on the module, but 32-bit Linux: scsynth gets at most ~3 GB of address space. 30 min stereo
  float = 0.69 GB.
- **SC can't index a long buffer exactly:** `BufWr`/`BufRd`/`Phasor` carry positions as 32-bit floats, exact only to
  2^24 frames (5.8 min at 48 kHz); past that, writes land on even, then every fourth frame (garbled). So the tape is
  our own UGen, **Hindsight**, in the SpecSnap project (`sc/ugens/specsnap/src/hindsight_plugin.cpp` + the SC-free
  core `src/core/tape.*`): integer write head, double read positions.
- **The memory is ordinary SC buffers:** 21 consecutive buffers of 2^22 frames, stereo (`Buffer.allocConsecutive`,
  32 MB each, 30.6 min at 48 kHz), allocated by sclang in the server's non-real-time thread (no real-time pool,
  no 3.10 RTAlloc exception). The UGen gets the first buffer number and the count, and treats them as one ring.
  Chunks keep every allocation small (no 0.7 GB contiguous block in a 32-bit process). The UGen re-checks the
  buffers every block and uses the leading run of valid ones (a failed allocation = a shorter tape, logged).
- **Writing to the stick:** SC can write `/mnt/memory/...` (as `10_sc_snapcheck`). A save copies the span into a
  temporary buffer (`/b_gen copy`, chunk by chunk) and `b_write`s it as 24-bit WAV, all in the non-real-time thread.
- **The SC button lights** flip on every press (the firmware's latch), so Record's light can't show the loop state.
- **The tape lives in scsynth:** loading another instrument or powering off forgets it.

## The tape core (`src/core/tape.*`)
- **Ring:** L = chunks x chunkFrames frames (chunkFrames a power of two), interleaved stereo. W = the next write
  frame, `filled` = frames that hold audio. Recording writes the input at W every sample unless protected.
- **Playhead:** two heads for crossfaded jumps and loop seams, each kept as a delay d (frames behind W, a double;
  recording adds 1 a frame, playing at rate r takes r off). Valid reads keep 4 <= d <= min(filled - 4, L - guard):
  everything recorded while the tape is filling, and once it wraps a guard of 0.25 s short of the audio about to
  be overwritten. 4-point Hermite interpolation across chunk boundaries; whole-frame delays read exactly.
- **The oldest edge:** a head pushed past it is held there. Full tape: the overwrite pushes it along at 1x. Tape
  still filling: the oldest audio is fixed, so a jog pushing further back is cancelled there and the tape plays on
  from its start (found by the clicks render: the head sat on one frame = DC). The output's speed gain follows the
  head's real motion as well as its intended speed (min of the two, below 0.1x fades out, 3 ms smoothing), so a head
  that can't move is silent, never a stuck sample.
- **Live:** at load, and whenever the playhead catches up with now (d < 2 ms while moving towards now), the output is
  the input itself (a 5 ms crossfade) and the heads track W - 8. Falling behind (speed < 1, pause, jog back, a jump)
  leaves live with a crossfade from near-identical audio.
- **Tape speed:** the target rate (Speed; 0 while paused) is slewed with a 50 ms one-pole, so a pause is a short tape
  stop; below 0.1x the output fades to silence (no DC from a stopped head). Marks and jumps count in "the next frame
  the playhead reads" (a head at d reads d - rate next), so a loop holds exactly the frames heard between the two
  presses and repeats sample-exactly from its first cycle.
- **Start:** knob -> delay = range x (e^(a k) - 1) / (e^a - 1), a = ln 1050 (k 0.25 ~ 8 s, 0.5 ~ 54 s, 0.75 ~ 5.2
  min at 30 min range). A jump happens when the knob moves more than 0.004 from where it last jumped (deadband for
  noise), at most one per 30 ms crossfade (a CV scans the past in 30 ms steps). Not at load: the playhead starts at
  now. A jump cancels a loop and any pending jog.
- **Jog:** raw steps (cumulative) x step size (alt Window, 25 ms .. 2 s a click) x acceleration (up to 20x when
  spun) feed a "pending" distance; a critically damped follower (about 4 Hz) turns it into scrub speed, at most 12x,
  added to the tape speed: you hear the reel. More than 4 s pending jumps all but the last 0.25 s. While looping,
  the jog slides the whole loop through time.
- **Loop:** mark 1 = in (the playhead's position), mark 2 = out: the span (at least 20 ms; marked in reverse, the
  ends swap) loops, mark 3 = off. Size shrinks it from the in point (x 1, 1/2, 1/4, 1/8, 1/16). At the end (or the
  start, in reverse) the head jumps back with a seam crossfade (alt Size, 10-200 ms, at most half the loop). Reset =
  the loop's start. A loop about to be overwritten (older than the tape) is cancelled.
- **Ghosts:** four taps at the playhead minus k x spacing (k = 1..4; alt Density 0.15 s .. 3 min, slewed), gains
  Density x 0.7, 0.5, 0.35, 0.25, odd taps with the channels swapped; each head has its own, mixed by the crossfade.
  Taps past the oldest audio fade out.
- **Age wow:** Overlap x age(d) moves the read position by up to 3 ms (0.5 Hz wow + 6.3 Hz flutter); age(d) =
  log(1 + d / 5 s) / log(1 + 1800 / 5), 0 at now.
- **Save:** a trigger latches the span: the loop if there is one, else the last 60 s up to the playhead (clipped to
  what the tape holds), at most 10 min. Reported as (start, length) in frames, each split into two exact floats
  (x / 65536, x mod 65536).

## The patch (sclang + SynthDef)
- Outputs of the UGen: past L/R, ghosts L/R, the playhead's delay (s), flags (live, looping, in marked, protected),
  and the save report. The SynthDef: ghosts darkened, both through age (a low-pass 18 kHz -> 1.5 kHz, crossfaded in
  from 0 so age 0 is exact), hiss (alt Overlap x age), tone (shelves, flat at noon), transpose (`PitchShift`,
  crossfaded out within ±0.02 semitones so 0 is exact), then live x (1 - Blend) + past x Blend x level, soft clip.
- **Speed:** 1x between the clicks (0.375 .. 0.625); 0.625 -> 1 = 1x -> 2x (exponential); 0.375 -> 0.19 = 1x -> 0
  (a stop zone 0.17 .. 0.21), then -> -2x at 0.
- **Alt layer:** pickup as 20_sc_spectral (an alt value acts only once its knob moves 0.02; a jump over 0.2, the alt
  reset click, puts the alt settings back to their defaults). alt Pitch is relative: fine tune = 4 x its movement
  since the stream started, ±1 semitone.

## Tests
```
MSYS_NO_PATHCONV=1 wsl -u andy -- sh /mnt/c/Users/andyu/Documents/NebulaePD/tools/specsnap_build.sh   # + test_hindsight
python tools/sc_hindsight_tests.py [workdir] [--logic]
```
- **Core** (`tests/test_hindsight.cpp`, native and the armhf NEON build under qemu): a coded ramp input (each sample
  carries its own index, so every output sample shows its delay; Hermite reproduces a ramp exactly): live at load
  bit-exact; Start jumps bit-exact at a constant delay, crossfaded, deadband, clamped to the tape, back to now;
  exact across 16 chunks and the ring's wrap; pause = silent, resumes 2 s further back; 2x merges into live;
  reverse and 0.5x slopes; loops repeat sample-exactly (marked in the past and while live), Size 1/2, Reset = the
  loop's start, third press = off; protect freezes the tape and its content, merges at its end; jog lands exactly
  (0.5 s and 10 s), scrubs at most 12x, settles within 0.6 s, forward past now = live, the +-500 s unwrap; a jog past
  the start of a filling tape never sticks on a frame; save spans (live, looping, not live); ghosts' taps and gains;
  age wow and back to exact; the oldest edge; a 6000-block fuzz of every control and button.
- **Patch** (`tools/sc_hindsight_tests.py`): sclang logic of every control (curves, Speed's clicks and stop zone,
  primed buttons, Record's latch, Freeze / Source latch or jack, the File jack's 30 s gap, jog acceleration and
  wrap, alt pickup, defaults and the alt reset, save segments and file names); the patch's SynthDef through the
  module's own scsynth 3.10.4 under qemu on a 10.9 s tape (8 x 2^16): live and past bit-exact, Start, loops, Size,
  Reset; **the save path** (`/b_gen copy` counts frames; a span across a chunk boundary and one across the ring's
  wrap, b_write 24-bit = the span's input samples exactly); Pitch +12 = an octave, back = exact; tone dark /
  bright / flat; age at 10 s back wears the top end; hiss in a silent stretch; clicks (Start jumps, a loop clocked
  by Reset, Freeze, Speed) and a jog into the start of the tape; live on the PC (muted): every control, the state,
  and the save routine on a faked reply (`hindsight/hs_001.wav`).
