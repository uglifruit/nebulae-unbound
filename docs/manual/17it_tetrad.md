# tetrad: four linked oscillators

A Csound instrument: four oscillators, A, B, C and D, each tuned as a ratio of one fundamental and linked by one of
eleven algorithms. They can play side by side or modulate one another (FM, ring, sync), pull each other's phases
into step, compete for space like animals, be combined as logic, or chatter like birds. Window moves the whole network from a
20-second cycle to a pitched note and keeps its ratios, so the same patch works as a set of related slow
rhythms, a fluttering texture, a drone or a complex oscillator. Changing how the oscillators relate matters as
much as changing their pitches.

**Bank:** Csound user (the page and button are in `nebulae_banks.txt` on the stick).

## Panel map
```
            [ speed ]            speed   = DRIFT SPEED  0.01..10 Hz
 start                  size               (depth on alt Blend)
                                 start   = RATIO A  1/5 | 1:1 | 5x
 density    [ pitch ]  overlap   size    = RATIO B
                                 density = RATIO C
       blend     window          overlap = RATIO D
                                 window  = FUNDAMENTAL 0.05 Hz..1 kHz
                                 blend   = COUPLING  (per algorithm)
                                 pitch   = TRANSPOSE all, 1 V/oct

 [record]  [file]    [source]  [reset]   [freeze]
  MODE      ALGORITHM SCATTER   PHASES    HOLD
  (ratios)  hold=FREE           to 0      drift (lit)
```

## Controls
| Control | Does |
|---|---|
| **Start** | Ratio A: 1/5 of the fundamental fully anticlockwise, 1:1 at noon (a small rest makes it easy to find), 5x fully clockwise. Logarithmic, so both halves sound alike. Record's mode can snap it to a set of ratios |
| **Size** | Ratio B, the same way |
| **Density** | Ratio C, the same way |
| **Overlap** | Ratio D, the same way |
| **Window** | The fundamental, the whole network's speed: 0.05 Hz (one cycle in 20 s) fully anticlockwise to 1 kHz. Below 20 Hz it moves smoothly; above 20 Hz it steps in semitones from C, so the network sits on a note. Moving it never restarts the oscillators |
| **Pitch** + 1 V/oct | Transposes the whole network (the click = no change). An octave up doubles all four, so the ratios stay exact and a sequence plays in tune |
| **Speed** | Drift speed: how fast each oscillator's slow random wander moves, from 0.01 to 10 Hz. Nothing drifts until alt Blend is up |
| **Blend** | Coupling: how strongly the oscillators act on each other. At the left they are independent; noon is an audible, controlled interaction; the right is strong, feedback and chaos. What it does depends on the algorithm (below) |

| Button / jack | Does | LED |
|---|---|---|
| **File** | A tap = the next algorithm (a 25 ms dip; the oscillators run on, so their phases carry over). Held 1 s = back to Free, the first one | — |
| **Record** (button or gate) | The next ratio mode, for all four ratios: Free, Harmonic, Rational, Chromatic, then Free again. Loads in Free | flashes |
| **Reset** (button or gate) | All four phases to 0: every oscillator starts its cycle together. Clock it for patterns that restart on the beat | — |
| **Freeze** (button or gate) | The drift holds where it is (the oscillators keep running, slightly detuned as the drift left them). Off: it moves on from there | on = held |
| **Source** | Each press scatters the four phases to new random places (Reset's opposite). Its light just changes with each press | — |
| **Pulse** out | A gate from oscillator A: high for the first half of each of its cycles. When A runs faster than 40 Hz it is divided by octaves, so it stays a clock the module can follow. In Logic it is the left logic bit instead | — |

## Algorithms (File)
| # | Algorithm | How they link | Blend | Left / right |
|---|---|---|---|---|
| 1 | **Free** | All four on their own: chords, drones, beating | Drives the mix into a soft clipper: difference tones and grit | A B left, C D right |
| 2 | **Parallel FM** | B modulates A, D modulates C | FM index (brighter, more sidebands) | A / C |
| 3 | **Cascade** | A modulates B, B modulates C, C modulates D | Every stage's index; the more, the more complex | D on both, a little heavier on the right |
| 4 | **Mutual** | A and B modulate each other; so do C and D | Feedback index: from a shimmer to chaos | A+B / C+D |
| 5 | **Circular** | A modulates B, B C, C D, and D A: a closed ring | Every index: up to dense noise | A+C / B+D |
| 6 | **Ring** | A times B, C times D | From the plain sums to the products alone | A×B / C×D |
| 7 | **Sync** | At each of A's cycles B is pulled to restart; D likewise from C | Soft phase correction → hard sync; past half, C follows A too | B / D |
| 8 | **Swarm** | Each oscillator speeds up or holds back by the others' signals | Pull: free → locking into step (1:1, 2:1, and others through the shapes) → competing | A B left, C D right |
| 9 | **Predator-prey** | Four populations: A eats B eats C eats D eats A. Each sets its oscillator's level and bends its pitch | Interaction: steady below about 10 o'clock; above, the four take turns to grow, crash and recover | A C left, B D right |
| 10 | **Logic** | Each oscillator becomes a bit (above a threshold or not). Left = A xor B xor (C and D), right = C xor D xor (A and B) | First half: from the oscillators to the bits; second half: the threshold rises, so bits are shorter and the patterns sparser | left bits / right bits |
| 11 | **Chirp** | Mutual's pairs, made to chatter: when a saw, square or pulse edge comes round, the loop between A and B (or C and D) twitters in a short rising cheep. **Pitch** moves the cheeps' register, about an octave per octave, from about 1 to 7 kHz; the ratios and Window set how often they come. Sines hardly chirp | From rare short cheeps to constant twittering | A+B / C+D |

## Ratio modes (Record)
| # | Mode | The ratio knobs give |
|---|---|---|
| 1 | **Free** | Any ratio, continuously |
| 2 | **Harmonic** | 1/5, 1/4, 1/3, 1/2, 1, 2, 3, 4, 5: whole-number cycles, so slow networks make related rhythms |
| 3 | **Rational** | Every simple fraction p/q with p and q up to 5: 1/5, 1/4, 1/3, 2/5, 1/2, 3/5, 2/3, 3/4, 4/5, 1, 5/4, 4/3, 3/2, 5/3, 2, 5/2, 3, 4, 5 |
| 4 | **Chromatic** | Equal-tempered semitones, about 2 octaves 4 semitones either way |

The drift comes after the snapping, so even snapped ratios can wander slightly.

## Alt layer (hold Source)
| Control | Does | Default |
|---|---|---|
| alt **Start** | Shape of A: off → sine → triangle → saw → square → narrow pulse, morphing smoothly. Fully anticlockwise A is off: silent, and it no longer acts on the others (only Sync and Pulse still follow its timing). The shape counts when A modulates too | sine (9 o'clock) |
| alt **Size** | Shape of B | sine (9 o'clock) |
| alt **Density** | Shape of C | sine (9 o'clock) |
| alt **Overlap** | Shape of D | sine (9 o'clock) |
| alt **Window** | Stereo width: mono fully anticlockwise → each algorithm's full left/right split | wide |
| alt **Blend** | Drift depth: none (exact ratios) → each oscillator wandering up to about a semitone and a half on its own: beating, instability, organic movement | none |
| alt **Speed** | The Nebulae's input gain (no input is used here) | — |

## Quick start
1. Load `tetrad`. All four ratios at noon, Window at 3 o'clock: a single tone. Turn **Start** to 2 o'clock and
   **Density** to 10: a chord of three ratios on the fundamental.
2. Press **Record** to step to Harmonic and move the ratio knobs: they click into whole-number ratios.
3. Tap **File** for Parallel FM and turn up **Blend**. Tap on through Cascade, Mutual and Circular. Hold **File**
   for a second to get back to Free.
4. Turn **Window** down to 9 o'clock: the network slows to a few cycles a second. In Harmonic mode the four
   oscillators now beat out related rhythms; patch **Pulse** to a drum or an envelope. **Reset** lines them up.
5. Turn up alt **Blend** (drift depth) and **Speed** for movement; light **Freeze** to hold it.

## Some settings
| Scene | Algorithm | Start | Size | Density | Overlap | Window | Blend | Speed | alt Start / Size / Density / Overlap | alt Blend |
|---|---|---|---|---|---|---|---|---|---|---|
| Birds (from the module) | Chirp | 10:30 | 2:30 | 11:30 | 1 o'clock | 9:30 | 1 o'clock | 8:30 | 2:30 / 2 o'clock / 2:30 / 4 o'clock | 10 o'clock |

Pitch at the click, ratio mode Free. All four oscillators run below 1 Hz here; the cheeps come from the shapes'
edges, so keep the shapes between saw and narrow pulse. Turn Pitch for higher or lower birds, Blend for more of
them. The same knobs in Mutual cheep too, and in Circular higher and sparser.

## Notes
- Exact: with drift at zero the ratios hold to a fraction of a cent, and Pitch's 1 V/oct moves the network exactly
  an octave per volt. FM, Swarm and Predator-prey bend the pitches by design.
- Slow networks reach the outputs whole: there's no DC blocker in the instrument. Whether the slowest shapes
  survive depends on the Nebulae's output circuit.
- The display can't show which algorithm or ratio mode is running. Count from a known start: File held = Free,
  and a fresh load is in Free mode. The display's quick-reference card lists both.
- Mutual and Circular at the top of Blend are deliberately chaotic and noisy; the fed-back signal is smoothed so
  the loops can't buzz at the top of the spectrum, and everything stays bounded.
- The shapes come from band-limited wavetables (one per octave), so saw, square and pulse are alias-free; hard sync is band-limited too. Aliasing grows only with heavy FM.
- The output eases its level above about −2 dB.
- CPU, measured offline: about half the factory granular looper (Free) to three quarters (the sample-by-sample algorithms: Mutual, Circular, Sync, Swarm, Logic, Chirp).
