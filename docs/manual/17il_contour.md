# contour: a melodic contour engine

A Csound generative melody instrument. Instead of notes, you set the character of the melodic **movement**: how
much one step follows the last (**Rho**) and how far it goes (**Delta**). The instrument draws a contour from that,
and only then fits it to a scale. Because the movement is remembered before it becomes notes, a phrase you
**capture** keeps its shape through any scale, root, range or harmony. You can loop it, steer it, let it vary,
write the variations in, and always go back to the original. Three tracks can play at once, on six voices, and at
the top of Speed the contour stops being a melody and becomes a waveform.

**Inspired by:** the Stochastic Instruments Strange-R, a melodic contour sequencer with a joystick for correlation
(rho) and deviation (delta). Our own design: its algorithm isn't published, and this is a complete instrument with
its own voices. The harmony moves after the owner's Workshop-Tonnetz.

**Bank:** Csound user (the page and button are in `nebulae_banks.txt` on the stick).

## Panel map
```
            [ speed ]            speed   = TEMPO / clock ratio
 start                  size               (top end: OSCILLATOR)
                                 start   = RHO  zigzag <-> runs
 density    [ pitch ]  overlap   size    = DELTA  still <-> leaps
                                 density = NOTES  how many sound
       blend     window          overlap = EVOLUTION  change
                                 window  = VOICE  pluck .. wave
                                 blend   = ENSEMBLE  A, +B, +C
                                 pitch   = ROOT  C4 at the click

 [record]  [file]    [source]  [reset]   [freeze]
  WRITE     RESTORE   INPUT     CLOCK     LOCK
  (on/off)  (hold:1)  (on/off)  (or tap)  (on/off)
```

## Controls
| Control | Does |
|---|---|
| **Pitch** + 1 V/oct | The root: C4 at the click for track A (B an octave below, C an octave above). Everything is tuned from it |
| **Speed** | Tempo: eighths at 100 BPM at noon, from about one step every two seconds (left) to 16 a second. **Fully left** stops it: then each Reset press is one step. With a clock on Reset it picks a ratio instead: ÷8, ÷6, ÷4, ÷3, ÷2, ×2/3, ×3/4, **one step per pulse at noon**, ×4/3, ×3/2, ×2, ×3, ×4, ×6, ×8. **The top end** (the last tenth) is the **oscillator** (below) |
| **Start** | **Rho**, correlation: how much each movement follows the one before. Left: the line zigzags, every step turning back. Noon: each step goes its own way. Right: runs that keep going up or down, longer and longer. It doesn't change how big the steps are |
| **Size** | **Delta**, deviation: how far each step moves. Fully left: one note, still. Then neighbouring notes, expressive intervals, big leaps, and fully right sample-and-hold: any note in the range, anywhere |
| **Density** | How many steps sound: none on the left, every one at 6/7 of the way. Each step keeps its own dice, so turning Density reveals or hides the same steps; a rest still moves the phrase on. The last part adds ratchets (quick repeats) |
| **Overlap** | **Evolution**. Playing free: a slow chaotic drift (tens of seconds) nudges Rho, Delta, Density and the timbre, so the music moves between calm and restless on its own. Locked: how much the loop varies (below) |
| **Window** | The voice, six zones: **Pluck** (a plucked string), **Mallet** (marimba to wooden bar), **Bell** (glass to metal), **Reed** (a held, breathy reed), **West** (FM through a wavefolder and a low-pass gate), **Wave** (each note's waveform is the phrase itself). Inside each zone: darker on the left, brighter or harder on the right. A ringing note keeps its voice |
| **Blend** | **Ensemble**. Left: track A alone. Turning right fades in **B** (an octave down, half speed: a counter-line), then **C** (an octave up, quarter speed, sparse, on the next voice along). Tracks that are faded out keep walking, so they come in mid-phrase |

| Button / jack | Does | LED |
|---|---|---|
| **Freeze** (button or gate) | **Lock**. Every track captures what it just played (its last phrase, of the length on alt Overlap) and loops it, exactly. Press again and the tracks walk on from where their loops were, with no jump | on = locked |
| **Start / Size while locked** | Do nothing until you move them (about 3 % of their travel). Then they steer the loop's **playhead** with the same kind of walk: Start = direction (left: back and forth; right: straight on), Size = jumps (left: step by step; right: skipping about). Unlock and they're Rho and Delta again | — |
| **Record** (button or gate) | **Write**. Off: Overlap's variations are only played: the loop itself never changes. On: they're written into the loop, so it evolves pass by pass | on = writing |
| **File** | Press: **restore** every track's loop to exactly what was captured. Hold 1 s: every playhead back to **step 1** (tracks realign) | — |
| **Source** | **Input** on/off: the audio input, sampled at each step, becomes the contour (slow signals, LFOs, envelopes and swells work best). Rho then offsets it and Delta adds wander. Freeze captures it like any other phrase | on = input |
| **Reset** (button or gate) | A clock: the steps follow it (Speed picks the ratio). Two taps set a tempo; one tap puts the step where you tapped. When the clock stops, the tempo glides back to Speed's. Speed fully left: each press is one step | flashes |
| **Pulse** out | A 10 ms gate for every note track A plays (rests send nothing), never held high | — |

## What Overlap does to a locked loop
| Overlap | The loop |
|---|---|
| left | exactly as captured |
| low | now and then one note moves a little |
| middle | some passes play reversed, rotated or upside down; more notes move |
| right | as well as that, fragments of the other tracks' loops get quoted in |

With **Write** off, each pass starts again from the stored loop, so it wanders and comes back. With **Write** on,
the changes stay: at low Overlap a phrase drifts slowly, at high Overlap it soon becomes something new (but still
in the same voice and harmony). **File** always brings the capture back.

## The oscillator (Speed's top end)
Past the last tenth of Speed the contour runs at audio rate: track A's phrase becomes **one cycle of a waveform**
at Pitch (1 V/oct, C4 at the click). Each new step replaces one segment of the cycle, so the waveform evolves; how
often depends on where Speed sits in that zone (from every 64 cycles to every cycle). **Start** and **Size**
reshape it as they shape a melody, **Window** goes from stepped (left of each zone) to smooth (right), the scale
quantises its levels (unquantised = free levels), **Freeze** holds the waveform still, and **Blend** adds B an
octave below and C a fifth above. The voices are silent in this zone.

## Alt layer (hold Source)
| Control | Does | Default |
|---|---|---|
| alt **Start** | Scale, 13 zones: major, minor, dorian, mixolydian, lydian, phrygian, harmonic minor, major pentatonic, minor pentatonic, whole tone, diminished, chromatic, unquantised (microtonal) | major |
| alt **Size** | Range: how wide the contour can go, 6 to 48 semitones. On a locked loop it widens or narrows the intervals | two octaves |
| alt **Density** | Note length, from staccato to two steps. Above about 4/5: legato, so Reed, West and Wave tie and glide from note to note | half a step |
| alt **Overlap** | Phrase length, 9 zones. Track A: 4, 5, **7**, 8, 12, 16, 24, 32, 64 steps; B and C have their own lengths alongside (7 / 5 / 16 by default), so the loops cross over each other | 7 |
| alt **Window** | **Harmony** (below) | a little weighting |
| alt **Blend** | Space: dry to a room, and the tracks spread wider | a small room |
| alt **Pitch** | Fine tune, up to +1 semitone | in tune |

## Harmony (alt Window)
| alt Window | Does |
|---|---|
| left half | **Weighting**: from all the scale's notes equally likely (left) to the root, fifth, third and seventh favoured (noon). Never so strongly that the line gets stuck on the root |
| 7 o'clock past noon | **Modal**: the scale moves between its parallel modes on the same root (lydian, major, mixolydian, dorian, minor, phrygian; other scales through their own rotations), one step at a time |
| next | **Fifths**: the key moves round the circle of fifths, a fifth at a time, drawn back towards home |
| right | **Neo-Riemannian**: a chord walks the Tonnetz (P, L and R moves, more distant ones further right) and the melody leans on its tones |

In the three moving zones, the change happens only at the end of track A's phrase; how far into the zone you are
sets how often. The contour itself is never touched: the same phrase is heard against new harmony.

## Quick start
1. Load `contour`. A plucked melody wanders in C major.
2. Turn **Start** right for long runs, left for a zigzag; **Size** for bigger or smaller steps.
3. Hear something you like? Press **Freeze**: it loops. Try other scales on **alt Start** and other voices on
   **Window**: it's still the same phrase.
4. Turn **Start** or **Size** a little and the playhead starts to wander through the loop. Turn **Overlap** up for
   variations. Press **Record** to let them stick; press **File** to get the original back.
5. Turn **Blend** right to bring in the counter-line and the bells.
6. Press **Freeze** again to let it walk on.
7. Turn **Speed** all the way right for the oscillator.

## Some settings
| Scene | Start | Size | Speed | Window | Blend | alt Start | alt Window |
|---|---|---|---|---|---|---|---|
| A slowly unfolding melody | 2 o'clock | 9 o'clock | 10 o'clock | Pluck | left | major | 10 o'clock |
| Hypnotic minimal loop | — | 9 o'clock | noon | Mallet | 2 o'clock | minor pentatonic | noon, then Freeze |
| Angular, unpredictable | 8 o'clock | 3 o'clock | 1 o'clock | West | left | chromatic | left |
| Bells across the lake | 3 o'clock | 10 o'clock | 9 o'clock | Bell | right | lydian | 2 o'clock (modal) |
| Chord changes under a fixed phrase | noon | 10 o'clock | noon | Reed, legato | noon | major | right (Neo-Riemannian), then Freeze |
| A living waveform | 2 o'clock | noon | top end | Wave | left | unquantised | — |

## Notes
- Rho and Delta are kept apart on purpose: Rho changes how the steps relate, not how big they are.
- A captured phrase is the last 64 steps; the loop is the last L of them, so changing the length on alt Overlap
  while locked lengthens or shortens the loop from the same capture.
- With Freeze on, only Start and Size change meaning, and only once you move them; everything else (scale, root,
  range, harmony, voice, Density, note length) keeps working on the loop.
