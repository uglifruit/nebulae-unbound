# sc_clockwork: two clockwork mechanisms you wind by hand

A SuperCollider instrument with two clockwork mechanisms: A on the left, B on the right. You give it energy, not
notes. Wind A with Speed and B with Pitch. Each spring turns a pinned cylinder against friction and a governor or
escapement, and the pins strike, blow or rub whatever the machine is made of. Couple the two and they pull on each
other: they fall into step, knock against each other or one winds the other. Left alone, both run down, slow,
stumble and stop with a last click.

**Bank:** SuperCollider (the page and button are in `nebulae_banks.txt` on the stick).

**Firmware:** uf2_18 (it winds B with the Pitch encoder and winds A and B from the Record and File jacks). With
uf2_17, Speed winds A and Pitch's position winds B roughly. Before uf2_17, both wind roughly from the knobs'
positions. uf2_19 counts fast winding in full (uf2_17 and uf2_18 miss steps when you turn fast and steadily).

## Panel map
```
            [ speed ]            speed   = WIND A (left)
 start                  size     start   = RATE A  the escapement
                                 size    = RATE B  the escapement
 density    [ pitch ]  overlap   density = PINS on the cylinders
                                 overlap = COUPLING  off at 0
       blend     window          window  = MATERIAL
                                 blend   = FRICTION
                                 pitch   = WIND B (right), jack 1V/oct

 [record]  [file]   [source]  [reset]   [freeze]
  NEW       NEXT     INPUT     TO THE    STOP
  PINS      MACHINE  RINGS     START
```

## Controls
| Control | Does |
|---|---|
| **Speed** (the encoder) | Winds A: clockwise winds its mainspring (ratchet clicks; past full the clutch slips), anticlockwise lets it down. About 300 steps from empty to full |
| **Pitch** (the encoder) | Winds B, the same way. The knob doesn't transpose (uf2_18 holds it at the click) |
| **Pitch** 1 V/oct jack | Transposes every pitched machine (the encoder doesn't) |
| **Start** | A's escapement rate: how fast its governor lets the cylinder turn, from a slow crawl (fully anticlockwise) to about six times noon's speed. For machines without a governor (the tin automaton) it sets how freely the cylinder spins |
| **Size** | B's escapement rate, the same. Set it apart from Start and the two cylinders drift against each other |
| **Density** | Pins on the cylinders: one (fully anticlockwise) to 32 on A, B three quarters of that. Turning it up adds pins and keeps the ones you already have where they are |
| **Overlap** | Coupling between A and B: off at 0 (they run on their own), up to locked together. Coupling only moves energy between the springs or loses it; it never adds any. It draws the two sides of the stereo in a little too |
| **Window** | The material, a smooth sweep through each machine's own range (below) |
| **Blend** | Friction: low = the cylinders run freely and the mechanism is quiet; high = they drag, the spring runs down sooner, and the mechanism's noises (gears, scraping, the escapement) come up. It also sets how loud the winding is (the ratchet, the clutch slipping, letting down): silent fully anticlockwise, loud fully clockwise |

| Button / jack | Does | LED |
|---|---|---|
| **Record** button | New pin patterns: new notes and rhythms on both cylinders (the same machine and note set) | flips with each press |
| **Record** jack | A gate in the jack winds A (a dose of 24 steps, about 8 %); the jack doesn't make new patterns | — |
| **File** tap | The next machine (below), round again. The springs keep their energy | — |
| **File** held 1 s | The next note set (below) | — |
| **File** jack | A gate in the jack winds B (24 steps, about 8 %) | — |
| **Source** tap | Input: lit = the audio input rings the machine's resonators, tuned to the pins' notes | lit = input on |
| **Reset** (button or gate) | Both cylinders back to their starting positions. The springs keep their energy | — |
| **Freeze** (button or gate) | Stops the escapements: the cylinders hold where they are, the springs keep their energy, the resonances ring out | lit = stopped |

## Machines (File)
| Machine | What it is |
|---|---|
| **music box** | A comb of tuned tines, a fan governor. Window: wood, kalimba, music box, glass, bell, heavy metal |
| **clock tower** | Heavy bells on three wheels at different speeds: the slowest strikes only when it lines up with the middle one. A slow escapement ticks and tocks. Window: glass to bell to heavy metal |
| **broken clock** | A worn escape wheel: some teeth catch, it hesitates, double-ticks and double-strikes, and with a weak spring it jams (wind it to free it). Window: kalimba to bell, out of tune |
| **mechanical birds** | The cylinders pump bellows and the pins open whistles: chirps, trills and warbles, louder the faster it turns. Window: pure pipe, warbling water whistle, reedy squeak |
| **tin automaton** | No governor: a tin toy that runs fast when wound and slows as it unwinds. Pins strike four loose objects, two of which rattle. A small spring. Window: glass to heavy metal, clangy |
| **flywheel** | A heavy wheel with holes instead of pins: a siren that sings the pins' notes as it spins up and coasts down, with a soft governor. Window: a wooden body to a metal one |
| **clocks** | No notes, only the works of two real clocks: A a pendulum clock (a slow wooden tick-tock, about one beat a second at noon), B a watch (fast, tiny metal ticks). The pins are the clock's other noises: gear clicks, levers dropping, the click spring, and once a turn the striking train (a warning click, the train running with its fan, then the hammer drops). Couple them and the two clocks pull into step. Window: a pocket watch to a grandfather clock |
| **clatter** | Only clockwork, nothing that rings or chimes: a crank and connecting rod knocking at the top and bottom of each stroke, the gear train clattering (denser the faster it turns, knocking back when it slows), pawls snapping over ratchets, the escapement ticking. The pins trip levers, thump cams, snap pawls and rattle chains. A is a heavy iron engine, B a lighter brass one. Window: light brass to heavy iron |

## Note sets (File held)
pentatonic, major, minor, dorian, lydian, whole tone, harmonic series, hirajoshi. A's notes walk the scale and B's
sit a consonant interval below them (an octave, a fifth, a third or a twelfth), so when the cylinders turn together
they agree.

## The spring
Both springs load a little wound: it plays for about a minute, then runs down and waits for you. A full wind is about
40 turns of the cylinder: at noon that's two or three minutes for the music box, longer for the clock tower (half
the rate), and much less with Start or Size up. Near the end the governor loses its grip: it slows, the strikes get
weaker, and it stops with a last click. Freeze costs the springs nothing.

## Alt layer (hold Source)
| Control | Does | Default |
|---|---|---|
| alt **Pitch** (encoder) | Common tuning: the key of both cylinders, 0 to 12 semitones up | C |
| alt **Start** | A's gear ratio, 1:1 to 1:6: higher = each wind lasts up to six times longer, but the torque is weaker (a weak spring can't turn it at all) | 1:1 |
| alt **Size** | B's gear ratio, the same | 1:1 |
| alt **Density** | Pin distribution, a morph: even, repeating, clustered, irregular | even |
| alt **Overlap** | Coupling character, a morph: elastic (pulls them into step, slips if forced), gear with backlash (engages, knocks, skips teeth), friction clutch (drags), counter-rotating (each pushes the other backwards: the stronger spring winds the weaker) | elastic |
| alt **Window** | Resonator damping: long rings to short, muted strikes | long |
| alt **Blend** | Spring capacity: a full wind lasts 40 to 400 turns of the cylinder | 40 turns |
| alt **Speed** | The module's input gain, as always | — |

Alt values only count once you move the knob.

## Quick start
1. Load `22_sc_clockwork` and wait for SuperCollider (5 to 10 s). The music box plays and runs down within a
   minute or so.
2. Wind A with **Speed** (clockwise, a couple of turns) and B with **Pitch**. Turn **Density** up for more pins.
3. Set **Size** a little away from **Start**: the cylinders drift against each other. Bring **Overlap** up and they
   pull into step.
4. Press **File** for the clock tower, the broken clock, the birds, the tin automaton, the flywheel, the clocks, the clatter. Hold
   **File**
   for another note set; press **Record** for new patterns.
5. Hold **Source** and turn **Overlap** to counter-rotating, then let go and wind only A: it winds B for you.
6. Patch a slow clock into the **Record** and **File** jacks to keep both wound by themselves.

## Notes
- Winding needs firmware uf2_18 for Pitch and the jacks (uf2_17 for Speed). Edges in the first second after it
  loads are ignored.
- Tines ringing at once are capped at 14 (CPU): past that, the tine struck longest ago fades out quickly.
- Notes sound about 50 ms after a pin reaches its striking point (they are sent ahead with exact timing).
- The audio input (Source) is quiet by design: it excites the resonators, it isn't mixed in. Turn alt Speed (input
  gain) up for a quiet source.
- The output goes through a limiter at −0.5 dB. CPU on the PC: about 9 %. Not measured on the module yet.
