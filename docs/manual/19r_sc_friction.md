# sc_friction: bow it, choke it

A SuperCollider instrument played with the two encoders as a bow and a damper. Turn **Speed** clockwise and you
bow body A: energy goes in, and the faster you turn the harder you bow. Stop and it rings on by itself. Turn it
anticlockwise and you choke it: the energy is taken out of the body, slowly (the top dies first) or at once. The
**Pitch** encoder does the same to body B. The two bodies can pass energy to each other, so bowing one makes the
other sing. Six materials: string, singing bowl, glass, plate, wood and an impossible one.

The bow is real friction (the **Rosin** engine): it sticks to the body and slips, many times a second, as rosin on
a string does. Bow speed and pressure decide what happens: a steady tone, an airy harmonic, a scrape, a creak.

**Bank:** SuperCollider (the page and button are in `nebulae_banks.txt` on the stick).

**Firmware:** uf2_20 is best (the Speed jack bows and chokes; every encoder step reaches the patch). uf2_19 and
uf2_18 work too, without the Speed jack (Pitch's raw steps, a clean
1V/oct Pitch jack, the four jacks as held gates; the patch fills in the steps it drops); uf2_17 has Speed's raw
steps. Older firmware: the encoders bow and choke roughly from their positions, the jacks toggle the buttons, and
Pitch doesn't tune.

**SuperCollider runtime:** the stick's `sc_runtime.tgz` with the Rosin engine (from 2026-12-30). With an older one
Friction still plays, with its first engine: a bow made of pulses and noise instead of real friction (same panel).

## Panel map
```
            [ speed ]            speed   = BOW / CHOKE A  (cw bows, ccw chokes)
 start                  size     start   = TUNING  C1 .. C6
                                 size    = BODY  partial spacing + ring
 density    [ pitch ]  overlap   density = RESONANCES  3 .. 16
                                 overlap = COUPLING  A <-> B
       blend     window          window  = RING TIME
                                 blend   = BOW PRESSURE  airy .. crunchy
                                 pitch   = BOW / CHOKE B; jack = 1V/oct

 [record]  [file]   [source]  [reset]   [freeze]
  SNAP B    MATERIAL INPUT     STRIKE    SUSTAIN
  jack:     jack:    jack:              jack:
  bow A     bow B    damp B             damp A
```

## Controls
| Control | Does |
|---|---|
| **Speed** (the encoder) | Body A. **Clockwise bows it**: a single click is a light scrape, steady turning a full bowed tone, fast turning a hard bow. **Anticlockwise chokes it**: slowly = a gradual damping (the high partials die first, the sound darkens), fast = silence within a fraction of a second, with no click and nothing coming back. **Still** = it rings on by itself. Only the turning counts, never the position: turn as far as you like |
| **Pitch** (the encoder) | Body B, the same way |
| **Speed** jack | Turns both bodies at once, as if you turned the encoders: positive voltage bows (more = harder), negative chokes, 0 V does nothing. Full strength at about ±2.5 V; an LFO or envelope bows and damps hands-free, and the encoders still play each body on top (needs firmware uf2_20) |
| **Pitch** jack | 1 V/oct for both bodies. It tunes; it never bows or chokes |
| **Start** | Tuning: C1 to C6, both bodies (each material sits in its own octave above it) |
| **Size** | Body size: stretches the spacing of the partials (a string turns bell-like towards either end) and lengthens the ring clockwise. The fundamental stays put |
| **Density** | How many resonances each body has: 3 to 16. Fewer = purer; turning it down lets the extra ones ring out |
| **Overlap** | Coupling: fully anticlockwise = two separate bodies. Turning it up, B rings when you bow A (and A when you bow B). B is tuned a hair above A, so they beat. Choking either one drains both |
| **Window** | Ring time: 0.15 s to 15 s at the String's fundamental, times the material's own |
| **Blend** | Bow pressure: light (the string jumps to an airy harmonic an octave up; glass doesn't speak yet), noon = a full tone, heavy (crunchy past 3 o'clock, raucous at the top; bowls chatter) |

| Button / jack | Does | LED |
|---|---|---|
| **File** tap | The next material: String, Bowl, Glass, Plate, Wood, Impossible (round again). The bodies glide into the new one | — |
| **File** held 1 s | The previous material | — |
| **Freeze** | Sustain: the bodies hardly lose any energy (ring times x 10), so they sing until you choke them | lit = sustain |
| **Source** tap | Input: the audio input excites both bodies (a drum loop or a contact mic rings them; a matching note makes them sing). Hold Source for the alt layer, as always | lit = input on |
| **Record** | Snap B's interval to unison, a near unison, minor / major third, fourth, fifth or octave (up or down: the nearest to alt Start) | lit = snapped |
| **Reset** (button or gate) | Strike both bodies, like a soft mallet: about as loud as a steady bow, on every material | — |
| **Record** jack | Bow A while the gate is high (a steady medium bow) | — |
| **File** jack | Bow B while high | — |
| **Freeze** jack | Damp A while high | — |
| **Source** jack | Damp B while high | — |

A choke always beats a bow on the same body: turning Speed anticlockwise silences A even while the Record jack is
bowing it, and once you stop choking, the jack bows it again.

## Materials (File)
| Material | Sound |
|---|---|
| **String** | Harmonic and slightly stiff, a real bowed string: a clean tone from a light bow to a full one. Bowing near the bridge (alt Size anticlockwise) is thin and bright, further along round and full |
| **Bowl** | A singing bowl rubbed with a leather stick: it sings on its fundamental, each mode a pair that beats slowly, and rings long. Pressed hard it chatters |
| **Glass** | A wine glass under a wet finger: below a quarter of Blend it doesn't speak, then a pure, bright tone |
| **Plate** | Dense, inharmonic: scraping and squealing, growing into cymbal wash |
| **Wood** | Dark and short, through a springy contact: it creaks and groans (slow and heavy: a creaking door) |
| **Impossible** | Artificial ratios (golden, pi ...) whose high partials ring longer than the low ones; chaotic when bowed slowly |

## Alt layer (hold Source)
| Control | Does | Default |
|---|---|---|
| alt **Start** | B's interval: ±12 semitones from A (Record lit snaps it) | 8 cents above A |
| alt **Size** | Bow position: at the bridge (anticlockwise, bright) to the middle (clockwise, round) | near the bridge |
| alt **Density** | Inharmonicity and detune: a stiffer string, the bowl's pairs further apart, the bodies less alike | a little |
| alt **Overlap** | Stereo: both bodies in the middle (anticlockwise) to A left, B right (clockwise) | apart |
| alt **Window** | Choke character: soft (anticlockwise: the top dies first, the low partials last) to abrupt (everything at once). **Fully clockwise = no choke:** turning anticlockwise and the Speed jack's negative half do nothing, so the bodies only ring down by themselves (the Freeze and Source jacks still damp) | in between |
| alt **Blend** | Input level (Source lit) | noon |
| alt **Pitch** (encoder) | Gesture sensitivity: x0.25 to x4 (how hard a given speed of turning bows and chokes) | x1 |
| alt **Speed** | The module's input gain, as always (Friction never uses it) | — |

Alt values only count once you move the knob. Clicking Pitch while holding Source puts them all back to their
defaults.

## Quick start
1. Load `27_sc_friction` and wait for SuperCollider (5 to 10 s). Nothing sounds until you turn something.
2. Turn **Speed** clockwise slowly, then steadily: a scrape, then a bowed string. Stop: it rings on.
3. Turn Speed anticlockwise slowly: it darkens and fades. Bow again, then flick it anticlockwise: silence.
4. Tiny back-and-forth movements: scrapes, stutters, little plucked accents.
5. **Overlap** to 2 o'clock and bow A again: B joins in, beating against A. Choke B (**Pitch** anticlockwise) and
   listen to the pair change.
6. Tap **File** (Bowl), **Window** at 2 o'clock: bow slowly for a couple of seconds and let it bloom; stop and let
   it ring.
7. **Freeze** lit, bow, stop: it sings on until you choke it.

## Notes
- The bow builds up: a single click from rest is a light scrape on purpose; keep turning for the full tone.
- The bow is physical, so the same turn can give a tone one moment and a scratch the next, as a real bow does:
  heavier Blend or a slower turn tips it towards scratches and creaks.
  Below about ten clicks a second each click is its own little scrape; turning faster joins them into one bow.
- Choking takes the energy out of the body (as a hand on a bell would), not the volume: a partly choked sound rings
  on, quieter, from where you left it.
- Gates and CV keep it sounding with the encoders still (a gate into Record bows A), and your hand on the encoder
  can still silence it.
- The SC log (`neb_sclog.txt`, via `zz_sc_log`) records every bout of turning: how many raw steps each way, how long,
  the peak speed. Turning exactly one click and reading the log tells us the encoder's steps per click, which tunes
  the feel.
