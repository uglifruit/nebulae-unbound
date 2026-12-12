# flutter: two filters that ping each other

A Csound instrument with no oscillator. Its two voices are resonant **filters**, set ringing by narrow pulses
("pings"), like struck bells or plucked strings. Each filter's ringing is counted by a comparator, and every so
many cycles it sends out a new ping: to itself, to the other filter, or to both. That ping makes another ring,
which is counted in turn. Rhythm, melody and timbre all come out of the two coupled resonators: a small turn of
a ring time or a pitch changes the pattern. Left hand = filter A, right hand = filter B.

**Inspired by:** Meng Qi's Wing Pinger (its published signal-flow chart: two 4-pole low-pass filters, comparators,
binary counters, cross-fed shift registers, cross-FM). Our own design.

**Bank:** Csound user (the page and button are in `nebulae_banks.txt` on the stick).

## Panel map
```
            [ speed ]            speed   = DIVISION  slow <-> drone
 start                  size     start   = A RING  ping <-> sing
                                 size    = B RING
 density    [ pitch ]  overlap   density = A PITCH  +-3 octaves
                                 overlap = B PITCH
       blend     window          blend   = STEP  pitch patterns
                                 window  = CROSS-FM
                                 pitch   = ROOT  C4 at the click

 [record]  [file]    [source]  [reset]   [freeze]
  LOCK      MODE      INPUT     PING A    PING B
  (on/off)  (hold:    (on/off)  (or gate) (or gate)
            hush)
```

## Controls
| Control | Does |
|---|---|
| **Pitch** + 1 V/oct | The root: C4 at the click. Both filters are tuned from it |
| **Start** | **A ring**: how long filter A rings after a ping, from a short tick (0.04 s) to a long bell (20 s) over most of the knob; the last part makes it sing on its own (self-oscillation). The ring lasts the same time at any pitch |
| **Density** | **A pitch**: ±3 octaves round the root, on the scale's notes (alt Blend) unless the scale is raw |
| **Size** | **B ring** (as Start, for filter B) |
| **Overlap** | **B pitch** (as Density, for filter B) |
| **Speed** | **Division**: how many cycles of a filter's own ringing it counts before it pings. Left: 1024 cycles (slow, sparse); noon: 32; right: every cycle (a buzzing drone). So a higher filter pings faster, and the two filters' rates keep their pitch ratio |
| **Window** | **Cross-FM**: each filter's output bends the other's pitch, from a slight wobble to chirps, metallic sidebands and noise. The mode sets how far it can go |
| **Blend** | **Step**: how far each filter's register pattern moves its pitch, up to two octaves (on the scale's notes) |

| Button / jack | Does | LED |
|---|---|---|
| **Reset** (button or gate) | Ping filter A | flashes |
| **Freeze** (button or gate) | Ping filter B | flashes |
| **Record** (button or gate) | **Lock**: both registers turn as 8-step loops, so the pitch pattern repeats while everything else still plays | on = locked |
| **File** | Next **mode** (below). Held 1 s: **hush**: both filters stop at once and everything stays quiet until the next ping | — |
| **Source** | **Input**: the left input feeds filter A, the right feeds B. Anything you send in pings them, trips their comparators and drives the whole system | on = input |
| **Pulse** out | 10 ms gates from the stream chosen on alt Overlap, at least 10 ms apart however fast the filters run | — |

## Modes (File)
All four are the same instrument; the mode only changes where the pings go and how far Window reaches.

| Mode | The pings | Cross-FM | What you hear |
|---|---|---|---|
| **PING** | none: only Reset, Freeze, gates and the input | to 1 octave | two percussion voices to play by hand (their counters still clock the registers and the Pulse out) |
| **DUET** | each filter pings **the other** | to 1 octave | answers: A wakes B, B answers A; with short rings, a strict back-and-forth |
| **PATTERN** (at load) | each filter pings **itself** (as in Meng Qi's chart) | to 2 octaves | self-playing patterns, the register stepping the pitches |
| **SWARM** | each pings **both** | to 5 octaves | dense, unstable, from rhythm to tone to noise |

A ping that wakes a quiet filter starts its count again, so its answer comes that many cycles later. While a
filter rings it keeps counting, so a long ring answers again and again. Short rings answer once or not at all.
That's the edge where things get interesting: below.

## How it behaves
- **Long rings** (Start and Size past noon) keep each filter going by itself: two pulses at f ÷ D, in the ratio of
  the two pitches (a fifth gives a 2-against-3 pattern). Step and Window then make the pattern wander.
- **Short rings** (towards 9 o'clock) only just reach the count. Now the modes part ways: DUET settles into a
  ping-pong, PATTERN may leave one survivor, SWARM flickers and dies. Small turns of Start, Size or Speed tip it
  between life and silence. If it dies, ping it again (Reset / Freeze).
- **Lower alt Start / Size** (lighter pings) make every ping matter more, because a ping can strengthen or
  cancel a ring that is already sounding, depending on when it arrives.
- **Speed far right** pings every cycle: a sustained, beating drone.

## Alt layer (hold Source)
| Control | Does | Default |
|---|---|---|
| alt **Start** | Ping strength out of A: light (a ping can cancel a ring as easily as feed it) to heavy (every ping restarts the ring, and it saturates) | light-medium |
| alt **Size** | Ping strength out of B | light-medium |
| alt **Density** | Comparator sensitivity: left = deaf (only loud rings count), right = it hears the faintest ring (longer counting) | a little past noon |
| alt **Overlap** | Pulse source, six zones: A's pings, B's pings, both, coincidences (A and B within 10 ms), register (a new 1 in A's register), A's pings ÷ 4 | A's pings |
| alt **Window** | Cross-FM balance: left = only B bends A, noon = both, right = only A bends B | both |
| alt **Blend** | Scale, six zones: raw (free), chromatic, pentatonic, major, minor, just | pentatonic |
| alt **Pitch** | Fine tune, up to +1 semitone | in tune |
| alt **Speed** | The Nebulae's own input gain (for Source) | — |

## Quick start
1. Load `flutter`. It pings itself at load and starts a pattern in PATTERN mode.
2. Turn **Start** and **Size** down slowly until the pattern thins; somewhere near 10 o'clock it starts to
   negotiate and may die. Press **Reset** or **Freeze** to start it again.
3. Turn **Speed**: slower, sparser counting to the left; a drone at the far right.
4. Move **Density** and **Overlap**: the pitches, and with them the rhythm.
5. Bring in **Blend** for stepping melodies; press **Record** when a pattern is worth keeping.
6. **Window** for chirps and metallic sidebands. Press **File** for DUET, SWARM, PING.
7. **Hold File** for a second to hush everything.

## Some settings
| Scene | Mode | Start / Size | Speed | Density / Overlap | Blend | Window |
|---|---|---|---|---|---|---|
| A slow percussive garden | PATTERN | 2 o'clock | 9 o'clock | noon / 1 o'clock | 1 o'clock | left |
| Ping-pong | DUET | 10 o'clock | noon | noon / 2 o'clock | left | left |
| Bells and starry skies | PATTERN | 1 o'clock | 11 o'clock | 2 o'clock / 3 o'clock | noon | 9 o'clock |
| Chirping, bubbling | SWARM | noon | 1 o'clock | noon / 1 o'clock | 10 o'clock | 1 o'clock |
| Beating drone | PATTERN | 3 o'clock | right | noon / a hair right | left | 9 o'clock |
| Two hand drums | PING | 10 o'clock | — | 10 o'clock / 11 o'clock | left | left |

## Notes
- There are no random numbers in flutter: everything that happens comes from the two filters and their counters.
  The same settings and the same pings do the same thing.
- The filters are 4-pole ladder low-passes with a saturating input, so a hard ping or a self-oscillating filter
  stays bounded but grows a little grit.
- Pings last a quarter of the receiving filter's period, so a ping is equally strong at any pitch.
