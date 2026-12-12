# ricochet: four horses that bound each other

A Csound instrument built from four **horses**: slopes that rise at one speed and fall at another, turning round
whenever they meet a bound. The bounds aren't fixed. Each inner horse bounces between its two neighbours, so the
four lean on each other, collide, trap and release one another. Nothing is quantised and nothing is random: the
sound is the four of them negotiating. A horse in a narrow room plays higher and quieter, one in a wide room lower
and louder. When a horse's lower bound passes above its upper one it has nowhere to be: the **paradox wave**, a
fizzing hyperoscillation.

**Inspired by:** Peter Blasser's Fourses (Ciat-Lonbarde, Ieaskul F. Mobenthey): bounds/bounce oscillators whose
bounds are their neighbours. Our own design.

**Bank:** Csound user (the page and button are in `nebulae_banks.txt` on the stick).

## Panel map
```
            [ speed ]            speed   = COUPLING
 start                  size              own rails -> paradox
                                 start   = H1 RATE
 density    [ pitch ]  overlap   density = H2 RATE
                                 size    = H3 RATE
       blend     window          overlap = H4 RATE
                                 blend   = OBSERVE
                                 window  = SYMMETRY
                                 pitch   = ALL RATES 1V/oct

 [record]  [file]   [source]  [reset]  [freeze]
  S&H       SET      EARS      KICK     HOLD
  (on/off)  (hold:   (on/off)  (or     BOUNDS
            start)             gate)   (on/off)
```

## Controls
| Control | Does |
|---|---|
| **Pitch** + 1 V/oct | **All four rates** together. With the coupling at zero each horse is a triangle that tracks 1 V/oct exactly; coupled, the network moves up and down as a whole but doesn't track |
| **Start** | **H1's rate** (the top horse). Noon = the root of its range (below); a flat stretch round noon for close ratios and slow beating, then ±3 octaves (±5 for a slow horse) |
| **Density** | **H2's rate** |
| **Size** | **H3's rate** |
| **Overlap** | **H4's rate** (the bottom horse) |
| **Speed** | **Coupling**. Left: each horse runs between its own rails, four free triangles. Turning right, the neighbours take over as bounds: beating, interference, then collisions; at about 2 o'clock they are fully the bounds (the Fourses). Past that, the bounds **lean** towards where each neighbour is heading, so two neighbours disagree about the line between them: rooms close up and invert, and **paradox waves** break out (more and more towards the right) |
| **Window** | **Symmetry**, for all four. Noon = even slopes (triangles). Right = fast rise, slow fall; left = slow rise, fast fall: towards saws, then a horse that creeps and snaps (it lingers up to 100 times longer on one side). Either way it slows the horse down |
| **Blend** | **Observe**: how you listen to the same four horses. Left = their positions; noon = their direction (comparator) signals, square and buzzy; right = each horse times its neighbour (ring-modulation-like) |

| Button / jack | Does | LED |
|---|---|---|
| **Reset** (button or gate) | **Kick**: a physical shove to the network, enough to break a pattern and let a new one form. Each kick is the next of four kinds, on the next horse: displace a horse, reverse two horses, part the two closest, a burst of speed. The same kicks in the same order always do the same thing; a clock into Reset becomes a rhythm of shoves | flashes |
| **Freeze** (button or gate) | **Hold bounds**: every bound stands still where it is while the horses keep running, so each settles into a steady cycle in its room. Off: the bounds come back to life over 80 ms | on = held |
| **Record** (button or gate) | **Intersexon**: each horse's top turn samples another horse's position (H1 samples H3, H2 H4, H3 H1, H4 H2) and holds it; each horse's speed is then bent by its sample times its neighbour's, up and down by most of an octave. Stepped, tangled, still deterministic | on = on |
| **File** | Next **range set** (below). Held 1 s: the **start state** (ORGANIC, the horses placed where they start at load) | — |
| **Source** | **Ears**: the left input moves every upper bound, the right input every lower bound (depth on alt Window). Something patched in joins the network; a steady voltage narrows or widens every room | on = ears |
| **Pulse** out | 10 ms gates, at least 10 ms apart, from **the slowest horse's top turns** as it plays now (only real swings count, not jitter; a horse that hardly swings at all is passed over). If every horse is turning more than ~25 times a second it's **H1 and H4 meeting**: a tick when they turn together after a turn apart, so two horses a little apart tick at their beat, and a locked pair goes quiet | — |

## Range sets (File)
Each set puts each horse in a range; Pitch moves them all.

| Set | H1 | H2 | H3 | H4 | Pulse (usually) |
|---|---|---|---|---|---|
| **CLUSTER** | audio | audio | audio | audio | H1 / H4 meeting |
| **GRAIN** | audio | low | audio | low | H1 / H4 meeting, once coupled |
| **ORGANIC** (at load) | audio | slow | audio | slow | the slower of H2 / H4 |
| **SWARM** | slow | audio | low | audio | H1 |
| **RHYTHM** | slow | slow | slow | slow | the slowest |
| **EXTREME** | audio | high | slow | audio | H3 |

Roots at noon (Pitch at the click): **slow** 1 Hz (±5 octaves: 0.03-32 Hz), **low** 27.5 Hz, **audio** C3 (130.8 Hz),
**high** C5 (523 Hz); the audio ones reach ±3 octaves. These are the free rates between the rails: in a narrower
room a horse goes faster.

## How it behaves
- **Speed left**: four triangles at their own rates. Turn up **Window** and they lean into saws.
- **Turning Speed up**: the horses start to share bounds. First beating and interference, then at about 2 o'clock
  the full Fourses: they keep their order (H1 on top) without ever being sorted, an inner horse turns exactly where
  a neighbour meets it, and a slow horse squeezed between fast ones sweeps their pitch and loudness together.
- **ORGANIC and GRAIN** are the most "animal": audio horses trapped between slow ones, growling, sputtering,
  bursting into grains when a slow one moves.
- **CLUSTER** with all four near noon: the horses run at one rate but keep pushing each other around, a fizzing
  unison (Blasser: "like bosons"). Spread the rate knobs for chords and beating.
- **Speed past 2 o'clock**: the paradox zone. Rooms invert for moments and the horses caught there fizz at a few
  kHz; further right, more of them, more often. Each set breaks up differently. Back to the left and it recovers.
- **Small turns matter**: a hair on one rate knob gives a different pattern of collisions, not just a different
  pitch.
- **Freeze** to capture a moment as a steady chord-like tone; **Reset** to knock it into a new one.

## Alt layer (hold Source)
| Control | Does | Default |
|---|---|---|
| alt **Start** | H1's own symmetry, added to Window (noon = none) | noon |
| alt **Density** | H2's own symmetry | noon |
| alt **Size** | H3's own symmetry | noon |
| alt **Overlap** | H4's own symmetry | noon |
| alt **Window** | Ears depth (with Source on): left = none, right = the inputs move the bounds by 1.5x their level | noon |
| alt **Blend** | Routing, six zones: PAIRS (1+2 left, 3+4 right), ALTERNATE (1+3 / 2+4), EXTREMES (1 / 4), INTERIOR (2 / 3), DIFFERENCE (1-2 / 3-4), LOGIC (the four comparators' parity / all four) | PAIRS |
| alt **Pitch** | Fine tune, up to +1 semitone | in tune |
| alt **Speed** | The Nebulae's own input gain (for Ears) | — |

## Quick start
1. Load `ricochet`. It plays at once: ORGANIC, two audio horses between two slow ones.
2. Turn **Speed** fully left: four separate triangles. Bring it up slowly to about 2 o'clock and listen to them
   start to lean on each other.
3. Move **Start** and **Size** a little either side of noon: new collision patterns, not just new pitches.
4. Turn **Window** right or left: the slopes tilt, the horses creep and snap.
5. Press **Reset** a few times: each kick knocks the network into a new pattern.
6. Press **File** for the other range sets; try **RHYTHM** with Blend at noon and patch the **Pulse** out.
7. Turn **Speed** past 2 o'clock for paradox waves; press **Freeze** to hold a moment, **Record** for the
   Intersexon.
8. **Hold File** for a second to go back to the start.

## Some settings
| Scene | Set | Speed | Rates (Start / Density / Size / Overlap) | Window | Blend |
|---|---|---|---|---|---|
| Four free triangles | CLUSTER | left | 10 / 11 / 1 / 3 o'clock | noon | left |
| Animal growl | ORGANIC | 2 o'clock | noon / noon / a hair right / 1 o'clock | noon | 9 o'clock |
| Grains and striations | GRAIN | 2 o'clock | noon / 10 / 1 / 11 o'clock | 1 o'clock | 10 o'clock |
| Fizzing unison | CLUSTER | 2 o'clock | all noon | noon | 9 o'clock |
| Organic rhythm (patch Pulse) | RHYTHM | 2 o'clock | 11 / noon / 1 / 2 o'clock | 2 o'clock | noon |
| Paradox weather | GRAIN | 4 o'clock | noon | noon | 9 o'clock |
| Creep and snap | SWARM | 2 o'clock | noon | far right | 10 o'clock |

## Notes
- There are no random numbers in ricochet: the same settings and the same kicks do the same thing.
- The positions keep their offsets inside the network (they are part of how it works); only the outputs are
  DC-blocked. Loudness follows the horses' swings: a narrow room really is quieter. A gentle level control only
  steps in when everything is loud at once.
- In the circuit, a horse in an impossible room oscillates as fast as its comparator can answer. Here that speed is
  a set delay (90-150 µs: a few kHz, slightly different per horse), so the paradox sounds the same at any sample
  rate rather than buzzing at the sample rate.
