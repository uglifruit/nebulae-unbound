# sc_steamworks: a steampunk clockwork machine

A SuperCollider instrument that is all machine: clunks, scrapes, ticks, cranks, ratchets, chains and hammers, and
nothing tuned. Twelve kinds of metal part (escapement pallets, gear teeth, pawls, an iron crank, levers, cam
followers, an anvil hammer, chains, valve tappets, latches, loose bolts) hang off one shaft through gears, so the
machine's rhythm repeats every few turns the way a real one does. Every hit is one of eight versions of its part,
a little faster or slower, softer or harder, so it never sounds like a sample on repeat. Speed drives the engine,
Blend brings in the scraping, Source opens the steam valve, and File swaps the whole machine.

**Bank:** SuperCollider (the page and button are in `nebulae_banks.txt` on the stick).

**Firmware:** any SC firmware (no new features needed).

## Panel map
```
            [ speed ]            speed   = ENGINE SPEED
 start                  size     start   = GEARBOX  three gears
                                 size    = HOUSING  dry -> engine house
 density    [ pitch ]  overlap   density = MECHANISMS  2 -> 10
                                 overlap = WEAR
       blend     window          window  = METAL  brass, steel, iron
                                 blend   = FRICTION  scrapes, grinding
                                 pitch   = PART SIZE (jack 1V/oct)

 [record]  [file]   [source]  [reset]   [freeze]
  NEW       NEXT     STEAM     CLUTCH    BRAKE
  CAMS      MACHINE
```

## Controls
| Control | Does |
|---|---|
| **Speed** (the encoder) | The engine's speed. The flywheel takes a moment to follow, so it winds up and runs down like a heavy machine. Fully anticlockwise = stopped. Noon is a steady working pace, fully clockwise is flat out |
| **Pitch** + 1 V/oct | The size of the parts, not a note: anticlockwise = big, heavy parts (darker, slower rings), clockwise = small ones (brighter, quicker). The click = as built. The jack follows 1 V/oct (an octave up = half the size) |
| **Start** | The gearbox, three gears with a clunk as they change: **even** (every gear ratio a power of two: a square, marching rhythm) / **as built** (noon: the machine as designed) / **odd** (ratios of 3, 5 and 7: polyrhythms that take longer to come round) |
| **Size** | The housing: fully anticlockwise = close up and dry, fully clockwise = a great iron engine house with its own boom and echo |
| **Density** | How many of the machine's ten mechanisms are engaged: two (the main ones) to all ten. Each machine adds them in order of importance |
| **Overlap** | Wear: 0 = precise; up = sloppy timing, missed teeth, parts bouncing, and loose bolts and chains rattling while it runs |
| **Window** | The metal: brass (warm, fully anticlockwise), steel (bright, noon), cast iron (dark, heavy, dead, fully clockwise) |
| **Blend** | Friction: fully anticlockwise = well oiled (only the hits); up = slides scraping on every stroke, the gears grinding, and the brake scraping when you stop it |

| Button / jack | Does | LED |
|---|---|---|
| **Record** (button or gate) | New cam patterns: the same machine, new rhythms on its mechanisms (with a lever's clack) | flips with each press |
| **File** tap | The next machine (below), round again | — |
| **File** held 1 s | The previous machine | — |
| **Source** tap | The steam valve: lit = a chuff on every piston stroke, leaks hissing, and the engine runs a little faster and hits harder | lit = steam on |
| **Reset** (button or gate) | The clutch: every wheel back in step, with a slam. A clock into the jack keeps the machine in step with it | — |
| **Freeze** (button or gate) | The brake: it scrapes to a stop in about half a second (louder with Blend up). Off again: it spins back up | lit = braking |

## Machines (File)
| Machine | What it is |
|---|---|
| **clockwork** | The works of a big clock laid bare: the escapement's tick and tock, the great wheel and the third and fourth wheels, the click spring, levers and detents, and every so often the striking train's rack falling and the warning lever letting go |
| **steam engine** | A mill engine: the crank knocking at the top and bottom of each stroke with the rod's slack, valve tappets, the crosshead, the gear drive and chain, the governor's ratchet, the feed pump. With steam: four chuffs a turn |
| **trip hammer** | A forge: a cam-lifted helve hammer slamming the anvil and bouncing, the feed ratchet, the hoist chain running out, the waterwheel's shaft, a small hammer, things rattling on the bench |
| **loom** | A power loom: the picking stick throwing the shuttle and its landing, the beater, the heddles, the take-up ratchet, the dobby's pegs, the treadle, the pick counter |
| **difference engine** | A calculating engine: figure wheels clicking round in runs, carry levers cascading, locking detents, the main crank, and now and then the printing hammer |
| **automaton** | A mechanical figure: irregular cams, springs letting go, odd gearing (it takes a long time to repeat), an arm's lever, a chain, ratchets, a striker |

## Alt layer (hold Source)
| Control | Does | Default |
|---|---|---|
| alt **Start** | Cam slip: the patterns drift, a step coming or going now and then (0 = fixed) | fixed |
| alt **Blend** | Steam pressure: how loud the steam is and how hard it drives the engine | normal |
| alt **Speed** | The module's input gain, as always (Steamworks doesn't use the input) | — |

Alt values only count once you move the knob.

## Quick start
1. Load `24_sc_steamworks` and wait for SuperCollider (5 to 10 s): the clockwork runs at a steady pace.
2. Turn **Speed** up and down: the flywheel follows. Turn **Density** up for every mechanism.
3. **Overlap** up to wear it out; **Blend** up for scraping; **Window** for brass, steel or iron.
4. Press **File** for the steam engine, then press **Source** for steam. Press **Freeze** to brake it, again to
   let it go.
5. Turn **Start** past noon for the odd gear, below it for the even one. **Record** for new patterns.
6. Patch a clock into **Reset** to keep it in step with your other modules.

## Notes
- Nothing in it is tuned: every part is a short strike into many unrelated resonances that die away within
  a fraction of a second. Pitch changes the size, not a note.
- The parts are made when it loads (about a second of the start-up). The machine's patterns are the same every
  time you load it; Record moves on to new ones.
- Hits are worked out once every 1.3 ms and land up to 2.7 ms after the gear reaches them: far inside any
  machine's slop, and it keeps the CPU down. CPU on the PC: about 6 %. Not measured on the module yet.
- The output goes through a limiter at −0.5 dB.
