# Csound `.instr` development notes

Sources: `reference/Nebulae_Development_Reference.pdf`, upstream `Code/nebulae/conductor.py`, `Code/instr/*`.
Desktop check: `python tools/instr2csd.py file.instr out.csd --set pitch=0.6 ...` builds the same orchestra the module's
`conductor.py` builds, then `csound -n out.csd` compiles and runs it offline (tested with Csound 6.18.1 portable).
## Csound version on the module: 6.09.1
- Firmware updates (`neb_update.zip`, really a tar.gz) only replace `Code/` (Python, instr, scripts). Csound comes
  from the factory OS image and is never updated by firmware.
- `Code/nebulae/ctcsound.py` (the Python binding, which must match libcsound's API) is **byte-identical to the one
  released with Csound 6.09.1** (July 2017); 6.09.0 differs by 16 lines, 6.10+ by 100+. The instr tester's
  `ctcsound_linux.py` matches 6.09.0. So: v2.1.2 modules run Csound 6.09.x. Pi 4 (USB-C) units ship a newer OS
  image; their version is unconfirmed. **The owner's unit is a Pi 4** (neb_log shows 3.8 GiB RAM), so for this unit
  6.09.1 is a lower bound / best guess, not a fact. Firmware updates would still install the 6.09.1 `ctcsound.py`
  (it is a ctypes binding and works across 6.x), so the file on the module does not prove the library version.
- Avoid opcodes/syntax added after 6.09 (check the "New in version" note in the Csound manual).
- `node tools/run_csound609.js out.csd 10` runs a CSD in Csound 6.09.1 (Emscripten build, float samples) the way the
  module does and reports `compileOrc` result, peak and NaN count. Setup: unzip `csound-emscripten-6.09.1.zip` from the
  Csound 6.09.1 GitHub release into `tools/csound609/`. Not the real ARM/ALSA runtime, but the same parser and opcodes.

## File layout
```
nebconfigbegin ... nebconfigend     optional: sr, ksmps, -B, -b, button modes, *_alt defaults
<global tables / opcodes>
instr 1 ... endin                   mandatory; runs forever. Start other instrs from it.
```
`conductor.py` generates a CSD with `nchnls=2`, `0dbfs=1`, default `sr 48000`, `ksmps 128`, and wraps your code.
Config line forms: `ksmps,64` / `-B,512` / `freeze, triggered, rising` / `density_alt, 0.5`.
Button modes: triggered, latching, momentary, incremental (needs max). Edge: rising, falling, state.

## Globals (actual names from conductor.py — the channel name differs for start/size!)
| Global | Channel | Notes |
|---|---|---|
| gkpitch gkspeed | pitch speed | 0-1; pitch clicks to 0.6, speed detent 0.375-0.625 |
| **gkloopstart gkloopsize** | start size | V2 names; V1-ports also use these |
| gkdensity gkoverlap gkblend gkwindow | same | 0-1 |
| gkfreeze gkrecord gkreset gksource gkfilestate gksourcegate gksourcebuttonstate | | button/gate state |
| gkfilesel | file | file index (limited by file count) |
| `*_alt` versions | `*_alt` | e.g. gkloopstart_alt, gkblend_alt (pots only) |
| gkeol, gksizestatus, gkrecordstatus, gkbufferlength | out channels | Csound -> Python (EOL/pulse out, UI) |
| gilen[] gichn[] gSname[] gisr[] gipeak[] ginumfiles | arrays | up to 100 files; tables start at 400 |

Stereo files: right channel table snippet is on page 2 of the dev reference (offset 599).
Pulse output: write `gkeol` (cleared by Python each control cycle).
- **Gate output as a level (stock firmware, checked 2026-12-05):** `controlhandler.handleEndOfLoop` (unit tree) holds
  the EOL jack high while `gkeol > 0` (with `gksizestatus` at 0) and low otherwise; the "cleared by Python" path is
  commented out. It polls once per pass (~5 ms), so the jack follows gates up to roughly 50-100 changes a second.
  `instr/tangle.instr` drives it with its register's output bit. `eol,engine` in nebconfig (uf2) hands the jack to
  an instrument's own GPIO code instead (Pearls).

## Gotchas
- **V1-era ports** (Drip Water, Vinyl Dust, Bowed Drone, FM Grit, Four Osc...) were written for Nebulae V1 and some
  comments/mappings (grain rate, mix, "freeze" = record) don't match V2 labels. Four Osc even reads `gkrecord` as an
  oscillator gate. Treat their control comments as stale; rely on the code.
- Many have no `nebconfig`, so they run at defaults (ksmps 128). Heavier ones set `ksmps,1`..`4` (World of Echo
  uses `ksmps,1`) - high CPU; a bad config can stall boot (see Known issues).
- Instrument load happens at boot / on reload. A bad instrument that crashes Csound can **boot-loop** the module:
  keep a known-good drive and `revert_to_factory_firmware` in mind (manual p.23). Remove the offending `.instr` from the USB
  root to recover.
- Test IO (`e_testio.instr`) is the recommended minimal template.
- **The owner's module runs Csound 6.11.0** (inventory, `csound 6.11.0-1`, double samples). The PC's WSL Csound is
  6.18, and they differ in ways found while building `stretch.instr` (2026-11-13; test with
  `tools/run_csound609.js`, which has 6.11-like semantics, as well as 6.18):
  - **An array element inside an expression evaluates to 0 in 6.09** (and very likely 6.11): `gisr[kidx] / sr` → 0,
    `(gichn[kidx] == 2 ? a : b)` → always b. 6.18 is fine. **Read array elements into a variable first**
    (`kr = gisr[kidx]` then `kr / sr`).
  - **`mincer` reads its table at sr in 6.09/6.11**; 6.18 corrects for the table's own sample rate. For a 44.1 kHz
    file in a 48 kHz orchestra, scale both the time pointer and the pitch by file sr / sr yourself (6.11), and test
    pitch-sensitive file playback in 6.09, or with 48 kHz files in 6.18.
  - **Held notes (p3 < 0) with the same p1 tie into one instance.** Several always-on copies of one instrument
    started with `event_i` need fractional numbers (10.1, 10.2, …), or only the last survives.
  - `filesr` / `filenchnls` may return 0 / 1 in the wasm build; fall back to `ftsr(table)` and then sr.
  - `pvsblur`'s cost grows with its blur time (a moving average over every frame in the window); `pvsmooth` (one
    pole per bin) gives a similar smear at constant cost.
  - **`scanu` / `scans` / `scanu2` are not in the module's build** (`libcsound64.so.6.0` and the plugin folder in
    the SD image, 2026-11-14; `scanhammer` is). The PC's 6.18 lacks them too. `instr/scan.instr` writes the
    mass-spring model out in orchestra code. The pvs opcodes (`pvsmorph`, `pvsvoc`, `pvsfreeze`, `pvscale`,
    `pvsmooth`) and `mincer` are there. Check any new opcode with `strings` on that library.
  - **`copya2ftab` gives different results in 6.09** (a k-rate array copied into a table each cycle and read
    back with `poscil3`: half the level, another pitch). A written-out `tablewkt` loop matches 6.18 exactly.
  - **`tablew`/`tablewkt`'s last argument: 0 = limit, 1 = wrap, 2 = guard point.** Only 2 also writes point 0
    into the guard point, which an interpolating oscillator (`poscil3`, `oscili`) reads at the wrap. A table
    rewritten in mode 1 keeps a guard of 0: a click once per cycle (scan, fixed 2026-11-17; checked in 6.18 and
    6.09). `table`/`tablew` in limit mode also clamp index `size` to `size - 1`: read the guard with `tab`.
  - **`portk`'s third argument (the start value) is ignored in 6.09**, and `i(kx)` of a k-rate expression is 0
    at init in both versions (the expression hasn't run yet). So `kx portk kx, h, i(kx)` glides up from 0 after a
    load. Seed a hand-written one-pole from i-rate copies of the knobs (`i(gkloopsize)` works); see `$GLIDE` in
    `instr/expanse.instr` (found 2026-12-11).
  - **A global scalar and a global array with the same name** (`gkDv init 0` and `gkDv[] init 8`) fail to parse
    with "Unable to find opcode entry for '='" pointing at an unrelated line (drip, 2026-12-11).
  - **The sample index within a block:** `tablera` on a 32-point 0..31 table gives an exact a-rate ramp in 6.09 and
    6.18 (`phasor sr/ksmps` read 1.0 at its first sample in 6.09). drip indexes its exciters with it, so every sample of a strike lands exactly.
  - **A `reson` can be skipped** (`kgoto` around it) once its mode has decayed; its state just waits. drip's
    voices skip each mode below -70 dB: worst-case CPU 1.91x -> 1.38x the looper.
  - **i-rate `min()` / `max()` don't compile in 6.09** ("Unable to find opcode entry for '='"). Use conditionals.
  - **Interleaved `delayr`/`delayw` pairs are matched in order** (first `delayr` ↔ first `delayw`), and a `deltap*`
    belongs to the `delayr` before it. So a whole delay network can be read, mixed and then written with no
    one-block lag, provided every tap is at least ksmps (+2 for `deltap3`). Verified to the sample in 6.18 and
    6.09 (`tools/expanse_sim.py loop`, `m609`).
  - In a lossless feedback loop: `tanh` costs ~1 % energy per pass even at moderate levels (use `clip` method 0,
    which is linear below its knee). `deltapx` (windowed sinc) has slightly more than unity gain in places, so
    one band takes over; `deltap3` only loses (at the top).
  - **`wguide1` adds one sample to its loop** beyond its one-pole's phase delay (measured flat by exactly 1.00
    sample at 130-880 Hz and every cutoff): shorten the delay by (phase delay + 1) / sr. **A low-pass gate whose
    cutoff sweeps down through the note drags its pitch flat** while it closes (5-10 cents): keep the cutoff above
    ~2.5 f0. **`kr` is a reserved word** (as a variable: a parse error).
  - **Inside a `setksmps 1` UDO, `ksmps` is 1**: a "first sample of the block" counter written with it resets every
    sample. Detect the edge of the global flag instead (flutter's manual pings).
  - **In a `setksmps 1` UDO the bookkeeping can cost more than the DSP.** Every operator in an expression line is an
    opcode call, every sample. ricochet's frame round its four horses (bounds, rate bends, edges, event counting)
    cost about the factory looper by itself; found by rendering copies with one part removed at a time. Move what
    only changes with the controls behind a sample counter (`kcn = (kcn >= giKs - 1 ? 0 : kcn + 1)`, `giKs =
    ksmps` at global scope = the caller's block) and branch around unused paths (`downsamp` inside an `if` is
    fine). 1.7-2.0x became 1.0-1.3x. A macro with 14 arguments (`$HORSE(...)`) works in 6.09 and 6.18.
  - **CPU timings in WSL drift** by up to 1.7x between runs (the looper took 8 s once, 14 s later). Measure each
    render between two looper renders and take the median ratio of several rounds (`ricochet_sim.py cpu`).
  - **A 4-pole ladder near self-oscillation** (loop gain within ~1 % of unity) is dominated by any saturation in
    the loop: tanh(u) halved the ring time. Saturate with headroom, 8·tanh(u/8) (flutter).
  - **`date` isn't in 6.09/6.11**, and `prints` with a string argument doesn't compile in 6.09 (murmur). For a
    per-load seed: `seed 0` at global scope, then `irs random 1, 2147483000`.
  - **A `deltap`/`deltapi` tap shorter than one block (ksmps/sr: 0.67 ms at 32 / 48 kHz) reads samples `delayw`
    hasn't written yet** (the taps run before the write each k-cycle): stale buffer contents, heard as grit. murmur's
    ear delays (0.12-0.65 ms) made each placed word's far ear gritty on hardware (L/R coherence 0.2-0.4 instead
    of ~1); `vdelay` (sample by sample) fixed it. hex and cauldron's `TimeFilter` had the same at the short end
    of Time (taps at time x 0.43, time >= 0.8 ms; the feedback tap shortened by its phase compensation): in hex a
    burst came back as a -41 dB ghost 6 s later (the 6 s line's far end). Fixed 2026-12-14: the feedback tap is
    held to a block + 1 sample, the output taps are `vdelay` after the write. veil's OctUp reaches under a block
    only in its windows' first 0.2 ms, where the window is silent: left as it is.
  - **A 24 kHz table read at 48 kHz mirrors its top octave just above 12 kHz** (cubic interpolation barely touches
    it): murmur's sibilants whistled at 12.5-14 kHz, -13 dB under the voice, audible on hardware. Low-pass the
    source at ~10.5 kHz and filter the output steeply (four `butlp` at 10.5 kHz), or store the table at 48 kHz.
  - **Stereo width from a few delay taps (L = W + S, R = W - S) is a deep comb in each ear** (32 dB in murmur's
    first version): it sounds metallic. A different allpass chain per ear (`alpass`, g ~0.5, 4-13 ms) keeps each
    ear flat. (`alpass` takes a ring time: g = 0.5 needs rvt = 9.97 x the loop time.)
  - **Sample-accurate grains without setksmps 1** (murmur): schedule at k-rate with fractional start times, render
    each grain player at a-rate as `aN = gaRamp + (block start - grain start)` (`gaRamp tablera` of a 0..31 table,
    as drip), windows by `limit` + `tablei`, samples by `table3kt` (k-rate table number). 16 players + 4
    schedulers came to 0.2-0.7x the looper.
  - **Float WAVs as data tables**: GEN01 with a negative GEN number (`ftgen 0, 0, 0, -1, file, 0, 0, 1`) reads a
    float32 WAV unscaled and exact in 6.18 and 6.09 (integers up to 2^24; split bigger ones).
  - **A pitch step in a ringing filter clicks.** Changing a TPT ladder's cutoff in one sample (a register step, a
    V/oct jump) kinks the ring: a broadband tick ~50 dB above the ring's own highs, −52..−83 dBFS, heard on
    hardware "when the pings finish" (flutter, 2026-12-13; the offline click checks had a level floor that hid it).
    Glide the frequency per sample: one 2 ms one-pole took 37-40 dB off, **two 1.5 ms one-poles in series** 60-70 dB
    (−116..−147 dBFS), still instant to the ear. Measure clicks against the local high-frequency floor, not with an
    absolute floor.
  - **An output limiter that cuts at once and lets go slowly punches holes.** quartet's (cut in one control period,
    0.4 s release, hard ceiling) turned every loud peak into a 6–20 dB drop for ~0.3 s, heard on hardware as "crops
    out for a fraction of a second when I'm changing parameters" (2026-12-18). A peak follower with a 5 ms rise and a
    0.15 s fall, easing the level at 3:1 above a threshold and leaving the tips to a `tanh`, leaves none. Test it
    with every knob jumping at hand speed and the gain on a probe channel (`quartet_sim.py rough`), not with smooth
    single-knob sweeps: those never reached it.
  - **`interp` ramps from the previous k-cycle's value**, so a gain clamp computed from this block's peak (`max_k`)
    still lets the block start at the old gain: a one-block spike of 4.5 into the limiter (contour's oscillator,
    when its cycle grew at once). When clamping, assign the a-rate gain directly instead of interpolating.
  - Pitch tests of restruck notes: a long spectrum of notes struck with unrelated phases is a comb of lines at the
    restrike rate, and its peak can sit 10 cents off: measure each strike on its own (`contour_sim.py voices`). An
    evolving cycle (contour's oscillator) needs an autocorrelation period, not a spectral peak.
  - **A Doppler pitch shifter (two crossfaded `deltapi` taps sweeping across a window) puts its output on a grid
    of twice the window rate**, not at ratio x input: it's the input plus multiples of that spacing, weighted
    round the target. veil's grains had 80 ms windows, so a 12.5 Hz grid: a C2 fifth came out at 102.9 Hz instead
    of 98.1 (at 100 Hz the target is on the grid, so the first test passed). Make the window a whole number of
    groups of a few periods of the note (veil: 4m / f0, about 100 ms), and every shifted harmonic lands
    exactly. A random wobble on the tap position bends the pitch by its slope (12 ms at 3 Hz = 6 %) (2026-12-15).
  - **Opposite modulation on the two channels cancels in mono**: L = f(c + m), R = f(c − m) flips the sign of
    every odd-order sideband of m, so they vanish from L + R (and from the tests, which sum the channels). Offset
    the second channel's modulator in phase instead (veil's phase scan, 2026-12-15).
  - **Tuning a feedback line by taking out its filters' phase delay** (mutual, 2026-12-26): compute it at the
    line's own frequency 1/T with `taninv2` (one-pole low-pass, DC block), and **only where 1/T is audible**: at a
    100 ms line's "pitch" (10 Hz) an 8 Hz DC block leads by 0.68 rad = −10.7 ms, which moved the echo to 110.7 ms.
    Faded in from 20 to 40 Hz, echoes are exact and 110-440 Hz rings land at 0.0 cents.
  - **Saturation that lets self-oscillation grow smoothly:** a cubic x − 4x³/27 (clamped at ±1.5, flat ±1 there)
    loses gain from the first sample, so past unity the ring settles at about 3·√(1 − 1/G); `clip` method 0 (linear
    below its knee) jumps straight to the knee as soon as G passes 1.
  - **Every opcode line is its own instance with its own state** (observatory, 2026-12-26): a `biquad` in an
    `if` branch to "flush" the filters after Clear was a second filter, and the real ones rang on. Flush a filter
    on its own line instead (here: three samples with its coefficients multiplied by 0).
  - **Tuning a resonant peak in a loop with a fixed delay** (observatory): move the peak's pole angle until its
    phase at the note equals ω·D (4 Newton steps on the exact biquad phase, `taninv2`, step ≤ 0.3ω), then set its
    gain to 1 there; C3-C7 land within 2.4 cents with a 2-sample loop. Skirts of other paths in the loop shift the
    threshold: normalise the whole loop's response at the note, not just the peak.
  - **A DC blocker after the final clip** leaves a tail of its learned offset when the signal stops (40 ms after a
    Clear) and can push the clipped peak past 1. Block DC inside the loop and on the dry input before the mix.
  - **`in` is an opcode name**, so it can't be a variable (a parse error, like `kr`), and **macros can call
    macros** (`$BLEP` inside `$WAVE`): both work in 6.09 and 6.18 (tetrad, 2026-12-26).
  - **Band-limit a phase-modulated oscillator with the read phase's own increment** (tetrad): polyBLEP with
    dt = |read phase − last read phase| (wrapped) instead of the base frequency's. Steps nobody can predict (sync
    restarts, logic flips) can be corrected on the output held back one sample. A 2-point polyBLEP gains ~26 dB at
    880 Hz but only ~15 dB at 3.5 kHz: compare aliasing with an ideal one, below 15 kHz.
  - **FM feedback hunts at Nyquist at a high index** even through a two-sample average (tetrad's mutual FM at
    4 rad: −9.5 dB in 23-24 kHz); a one-pole at 4 kHz after the average stops it.
  - **Four oscillators in a `setksmps 1` opcode with per-sample shape arithmetic were ~2x the looper and pulsed
    on the module** (a steady ~2 Hz dropout = the audio buffer running dry; tetrad, 2026-12-27). Keep phases at
    block rate (phase = block phase + increment x `tablera` ramp), run feed-forward parts as vectors, read
    band-limited wavetables (GEN30 per octave; `tableikt` takes a k-rate table number at a- or k-rate), and keep
    the per-sample opcode for real feedback only, handing phases in and out through globals: 0.46-0.74x.
  - **Kuramoto-style locking needs an antisymmetric pull** (tetrad's swarm): a phase response of cos against the
    others' sine outputs averages to sin(phase difference); −sin averages to a cos that is the same on both sides
    and cancels in their difference, so nothing locks.
  - `run_csound609.js`: `CS609_MEM=512` for big tables, `CS609_FILES=a.wav,…` to load audio files; there is no live
    input, and `printks` prints only once in that build.
  - **`ftgen` inside a k-rate `if` runs once at init, whatever the condition** (granular_plus, 2026-12-28). The
    factory `a_granularlooper` "clears" its record buffer with `ftgen` in two such blocks: at load that only
    allocated six more 300-second tables, and at run time the clear just marks the buffer empty. Leaving them out
    took the instrument from 304 MB to 85 MB (max RSS, 6.18), which matters on a Pi 3 (1 GB).
  - **A sample-exact pulse train without a per-sample opcode:** with a block-rate counter B (value at the block
    start + a `phasor kr` ramp x its step), `floor(aG) - floor(aG - step)` is 1 on exactly the samples where aG =
    B x D crosses a whole number (granular_plus's grain sync into partikkel's `async`; `floor` works at a-rate in
    6.09).
  - **`mincer` overshoots full scale where its pointer jumps within one steady tone** (phase locking sums the
    overlapping frames): the factory looper peaks at 1.74 on a test sine at its loop wrap, granular_plus the same.
    Expect it in loop renders of test tones; real material rarely shows it.
  - A clock follower for Reset pulses (granular_plus): lock on two equal intervals, take the tempo as the mean of
    the last four beats, correct half the phase error over half a beat. The loop then runs steadier than the
    firmware's jittery pulses (±3 ms in, ±2.7 ms out at the beat; grains on the beat within ±1.3 ms).

## How a bad instrument becomes a boot loop (from upstream nebulae.py)
1. The selected bank/instr is saved to `Code/config/bootinstr.txt` and reloaded on every start.
2. `start()` calls `compileOrc()` **without checking the result**, then starts the performance thread.
3. If Csound fails (compile error, crash, perf thread ends), `run()` exits / Python dies, systemd restarts
   `nebulae.service`, which reloads the same instr -> loop every few seconds (boot LEDs each time).
4. Recovery: replace the file's contents with a working instrument under the **same name** (owner-verified), or remove
   it so `nebulae.py` falls back to the factory granular looper. `neb_log.txt` on the USB gets a new block per restart.

## Reading neb_log.txt
Each start of the Nebulae app (`nebulae.py` -> `logger.spill_basic_info`) appends a block: VERSION, VERSION_DATE, CPU/GPU
temp, `free -h`. The boot script (`checkfirmware.sh`, on the OS image, not in the repo) adds the
"mandatory_files ... reversion request" lines once per service start. Instrument changes from the selector add a
VERSION block without the mandatory/reversion lines.
- No RTC: the clock restarts from a saved time at each cold power-on, so timestamps jump **backwards** at power cycles.
- `buff/cache` ~88-90 MiB means a fresh kernel (cold boot). ~180+ MiB means the same kernel kept running.
- A boot loop shows as blocks every ~10-15 s, each with mandatory/reversion lines, and buff/cache staying ~185 MiB:
  that is the **service** restarting (app crash -> systemd restart), not the Pi rebooting.
- **The mandatory/reversion lines come BEFORE the VERSION block of the start they belong to** (checkfirmware.sh runs
  first). So: a block preceded by those lines with buff/cache ~90 MiB = a cold boot; preceded by them with
  buff/cache > 150 MiB = **an app crash** (systemd restarted the service on the same kernel); a block without them
  = an instrument change from the selector. The instrument isn't named; the next cold boot's display report (or
  `bootinstr.txt`) names the last one selected. Found 2026-12-12 reading the somnus crash (the only one on uf2_8).
- Csound's own error messages are **not** written here; they go to the systemd journal (`journalctl -u nebulae`).
  **Firmware uf2_9** copies the journal to the stick's `neb_crash.txt` after a crash, and reports freezes
  (`docs/FIRMWARE.md`).

## Csound 6.11 source notes (read 2026-12-12, hunting a crash and a freeze)
- `deltapi` has **no bounds check** on the delay time. The k-rate form wraps with a `while` loop (safe); the a-rate
  form (e.g. `deltapi interp(k)`) wraps **once**, so a delay beyond the buffer by more than its length reads
  outside it. Keep every tap inside its `delayr`.
- `mincer` takes its table with `FTnp2Find` and **doesn't check for NULL** (a missing table = a segfault), and wraps
  its read position one table length per loop pass (a huge time pointer = a very long k-cycle).
- `pvscale` loops only with `keepform` 1/2 (cepstrum iteration); `pvsvoc`, `pvsmorph`, `pvsmooth`, `pvsanal`,
  `pvsynth` (fmod phase) have no data-dependent loops.
- **`tablewa` (6.11, `OOps/ugtabs.c` `table_wa`) is only safe on a power-of-two table.** It ignores the kstart you
  pass (it keeps its own position from init) and wraps that position with `pos &= lenmask`, which is wrong for any
  other length: morph's 30 s tables (1,440,000) were written past their end from 30 s on, corrupting Csound's heap,
  and the module segfaulted about 39 s after morph loaded (2026-12-16, read from the five reports in neb_crash.txt;
  reproduced with the module's own 6.11 under qemu: "double free" at exit after 32 s). Use 2^n table sizes with
  `tablewa`. (The 2026-12-12 reading here, "wraps its own position every sample", missed the mask.)
  **stretch had the same bug** (2026-12-25, a Pi 3 user: "after 2-3 minutes it stops and reloads", morph too, from
  the uf2_8 release's pre-fix copy): its 120 s tables (5,760,000) overran from 120 s on. Under qemu 6.11 the old
  file aborted at exit after 125 s ("free(): invalid pointer"); the fix (2^22 = 87.4 s, grab N 5-87 s) ran 110 s
  clean, and a grab spanning the wrap played back right (`firmware/dist/cs611_stretch.sh`, `stretch611/`).
  Csound 6.11 is on Pi 3 units too, so this hits them the same way.
- **The module's Csound 6.11 runs on the PC** under qemu-arm-static: `~/cs611root` (WSL) holds `/usr/bin/csound`,
  `libcsound64.so.6.0` and the plugins out of the SD image, plus their libraries (`tools/armroot.py`). Run with
  `OPCODE6DIR64` pointing at an empty folder (with the image's plugins, `csound --version` hangs): about 20× slower
  than real time. Scripts: `firmware/dist/cs611_*.sh`; morph's case: `firmware/dist/morph611/`.
- With `--realtime` (the module's setting) `csoundPerformKsmps` takes **no API lock**, control-channel writes are
  lock-free and `csoundGetCurrentTimeSamples` is a plain read: a stuck Csound engine does not by itself freeze
  the Python control loop.
- Stick files load as score `f` statements at time 0, inside the first k-cycles; the stick's 24 kHz FLACs load fine
  (mono tables, `gisr` gives the rate).

## Known issues
- **GENDYN (`Instruments/GENDYN/gendyn.instr`) boot-loops on the owner's unit**, and so does our first rewrite
  `instr/demos/gendyn_fixed.instr` (tested 2026-10-18). Root cause still unconfirmed (needs the journal, see below).
  - What is ruled out: parse errors (compiles in 6.09.1 and 6.18), the syntax quirks (`/* */` + UTF-8 header, global
    `init` lines, `\` continuation, `port` into its own global: the rewrite removed them all), CRLF (every upstream
    instr is CRLF), a missing opcode (`gendy` and `butterlp` are both in core libcsound 6.03-6.18), a `gendy` change
    between versions (`Opcodes/gendy.c` is semantically identical 6.03.2-6.18.1), `--realtime` init races (perf waits
    for `init_done`), and a clean exit (`nebulae.service` is `Restart=on-failure`, runs as root; `sys.exit()` from
    `run()` exits 0 and would not loop). So it is a **crash** (Csound segfault or a Python exception, non-zero exit).
  - Opcodes used **only** by GENDYN among all Qu-Bit instruments: `gendy` and `butterlp`. Neither can crash on
    reading of the C source, which is why the journal is needed.
  - Real bug found (2026-10-22): the hardware's Pitch range is **-0.30..1.30** (`control.py` HybridData), not 0..1.
    Pitch < 0 makes `kminfreq` negative, `gendy`'s phase runs backwards and its interpolation ramps without bound:
    peak 1028 after 8 s, 17000 after 2 min (6.09.1). ALSA output clips, so this is a sound bug, not the crash.
  - Mapping quirks in the original: `port` approaches targets from below and `gendy` truncates, so Blend at 0 gives
    `int(0.99..)` = 0 → `gendy` falls back to 20 points (a true 1 point is near-DC), and Window never reaches
    distribution 5 (expon).
  - **`instr/gendyn_orc.instr` (2026-10-22, awaiting hardware):** the gendy algorithm and the 4750 Hz Butterworth
    ported line for line from `gendy.c`/`butter.c` into a `setksmps 1` UDO (the construct the factory Granular
    Looper uses), so no `gendy`/`butterlp`. Frequencies clamped >= 13 Hz, Blend = 2-20 points (rounded), Window = 6
    equal zones, stereo out, looper's buffer config. Offline: same RMS/zero-crossing/centroid statistics as the
    original over 60 s, peak <= 0.73 at every extreme, no NaN. CPU ~3.5x the original (~13% of a desktop core in
    wasm). If it plays, `gendy` (or `butterlp`) on the module's build was the culprit. If it also loops, the cause is
    outside the DSP: capture the log.
  - Original also: mono `out` (left only).

## Capturing the crash log (no SSH): `instr/diag_log.instr`
`nebulae.service` runs as root and Csound/Python errors go to the systemd journal, which is in RAM (`/var/log` is
tmpfs) and survives service restarts but not power-off. `diag_log.instr` uses `system_i` (plugin `system_call`) to
mount the stick and write `neb_diag.txt`: service journal, `dmesg`, Csound/OS versions, `checkfirmware.sh`, then beeps
at ~10 s. Procedure: let the bad instrument boot-loop a few times, **don't power off**, replace the looping file on the
stick with `diag_log.instr` under the **same name**, plug it back in; the next service restart loads it. No beep =
`system_i` missing on that build. The shell script avoids `$` and `;` (Csound macro/comment characters); verified in
6.09.1 that the string arrives intact (wasm has no `system_i`, so only the module can run it).
`node tools/run_csound609.js file.csd secs out.wav` also writes a stereo float WAV of the render.
