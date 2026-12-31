# sc_vessel: pump it, let it go

A SuperCollider drone machine made of air. Two chambers, A and B, fill with air as you turn the encoders clockwise
and empty when you turn them back. Five voices sit on valves: a reed, a flue pipe, a free reed, a whistle and a
squealer. Each one speaks only once its chamber's pressure is high enough, overblows or chokes when it gets too
high, and takes air the others were using, so opening another valve can make the first voice sag, stutter or fall
silent. A safety valve on each chamber chatters when the pressure runs away.

**Bank:** SuperCollider (the page and button are in `nebulae_banks.txt` on the stick).

**Firmware:** uf2_20 is best (the Speed jack pumps and vents; every encoder step reaches the patch). uf2_19 and
uf2_18 work without the Speed jack (Pitch's raw steps, a clean 1V/oct
Pitch jack, the jacks as held gates); uf2_16 for Reset's jack held open. Older firmware: the encoders pump roughly
from their positions.

**SuperCollider runtime:** the stick's `sc_runtime.tgz` with the Vessel engine (from 2026-12-30). With an older one
the instrument only beeps softly every 2 seconds, and the SC log (`zz_sc_log`) says why.

## Panel map
```
            [ speed ]            speed   = PUMP / VENT A  (cw pumps, ccw vents)
 start                  size     start   = ROOT  C1 .. C5
                                 size    = CHORD SET
 density    [ pitch ]  overlap   density = CHAMBER SIZE
                                 overlap = A <-> B VALVE
       blend     window          window  = SAFETY VALVE
                                 blend   = AIR AND MACHINE
                                 pitch   = PUMP / VENT B; jack = 1V/oct

 [record]  [file]   [source]  [reset]   [freeze]
  REED      FLUE     WHISTLE   SQUEALER  FREE REED
  (A)       (A)      (B)       (fuller)  (B)
  jack: each valve open while the gate is high
```

## Controls
| Control | Does |
|---|---|
| **Speed** (the encoder) | Chamber A. **Clockwise pumps air in**: the faster you turn, the more air (a chuff with every stroke). **Anticlockwise opens the vent**: the faster, the wider (a hiss); a flick lets it all out. **Still** = the vent shuts and the pressure holds, except for what the open voices use and a little leak. Only the turning counts, never the position |
| **Pitch** (the encoder) | Chamber B, the same way |
| **Speed** jack | Works both chambers at once, as if you turned the encoders: positive voltage pumps (more = faster), negative opens the vents, 0 V does nothing. Full strength at about ±2.5 V; the encoders still work each chamber on top (needs firmware uf2_20) |
| **Pitch** jack | 1 V/oct for every voice. It tunes; it never pumps or vents |
| **Start** | The root: C1 to C5 |
| **Size** | Chord set: the five voices' pitches. Eight steps: octaves, fifths, sus4, minor 7, harmonics, cluster, Bhairav, quartal |
| **Density** | Chamber size: small (anticlockwise) = quick and jumpy, every turn and every valve heard at once, the safety valve buzzing; large = a slow reservoir that swells and fades over seconds |
| **Overlap** | The valve between the chambers: fully anticlockwise = two separate machines. Turning it up, air flows from the fuller chamber to the emptier one, so pumping A feeds B's voices too, and a big difference whistles through the gap |
| **Window** | The safety valves: low = they lift early and burp, keeping things polite; high = the pressure climbs into overblowing, squeals and reeds beating shut before they let go |
| **Blend** | Air and machine: clean pipes (anticlockwise) to breathy voices plus the machine itself: pump chuffs, vent hiss, safety-valve clatter (clockwise) |

| Button / jack | Does | LED |
|---|---|---|
| **Record** | The reed's valve (chamber A): each press opens or closes it. Open when the instrument loads | flips each press |
| **File** | The flue pipe's valve (chamber A): each press opens or closes it | — |
| **Freeze** | The free reed's valve (chamber B): each press opens or closes it. Open when the instrument loads | flips each press |
| **Source** tap | The whistle's valve (chamber B). Hold Source for the alt layer, as always | flips each press |
| **Reset** | The squealer's valve: a tap opens or closes it; held, it is open while you hold it. The squealer sits on whichever chamber is fuller | — |
| **Record** jack | The reed open while the gate is high | — |
| **File** jack | The flue open while high | — |
| **Freeze** jack | The free reed open while high | — |
| **Source** jack | The whistle open while high | — |
| **Reset** jack | The squealer open while high (a short trigger opens or closes it, like a tap) | — |

The button lights flip on every press, so they can't show which valves are open: listen (the SC log lists them).

## The voices
| Voice | Valve | Sound |
|---|---|---|
| **Reed** | Record, chamber A | A clarinet-like reed: speaks once the pressure is up, odd harmonics, and beats itself shut (silent) if pushed far too hard |
| **Flue pipe** | File, chamber A | A flute-like pipe: breathy at first, its note as the pressure rises, then it overblows to the octave |
| **Free reed** | Freeze, chamber B | A harmonium-like reed: a buzz that grows with the pressure |
| **Whistle** | Source, chamber B | Breathy and high; past a higher pressure it jumps up a register (and back down only when the pressure falls further) |
| **Squealer** | Reset, the fuller chamber | A balloon neck: its pitch climbs with the pressure, and pushed hard it turns violent and shakes its chamber |

## Alt layer (hold Source)
| Control | Does | Default |
|---|---|---|
| alt **Start** | B's transposition: ±12 semitones for chamber B's voices (free reed, whistle) | none |
| alt **Size** | Tension: the voices' thresholds. Soft (anticlockwise) = they speak at a breath and overblow easily; stiff = they need real pumping | in between |
| alt **Density** | Leak: airtight (anticlockwise) to a steady hiss away (you must keep pumping) | a little |
| alt **Overlap** | Stereo: everything in the middle (anticlockwise) to A's voices left, B's right (clockwise) | apart |
| alt **Window** | Vent size: small = turning back bleeds the air gently; large = a flick dumps it at once. **Fully clockwise = no vent:** turning anticlockwise and the Speed jack's negative half do nothing, so the air only goes through the voices, the leak and the safety valves | fairly large |
| alt **Blend** | Input level: the audio input rings the open reed, flue and whistle at their pitches, even with nothing pumped. Off fully anticlockwise | low |
| alt **Pitch** (encoder) | Sensitivity: x0.25 to x4 (how much a given speed of turning pumps and vents) | x1 |
| alt **Speed** | The module's input gain, as always (Vessel never uses it) | — |

Alt values only count once you move the knob. Clicking Pitch while holding Source puts them all back to their
defaults.

## Quick start
1. Load `28_sc_vessel` and wait for SuperCollider (5 to 10 s). Nothing sounds until you pump.
2. Turn **Speed** clockwise steadily: after a second or two the reed speaks. Stop: it holds, slowly sagging as the
   reed uses the air.
3. Turn **Pitch** clockwise: chamber B's free reed joins in. Pump harder and listen to them push.
4. Tap **File** while pumping A: the flue opens on the same air and the reed gives way.
5. Flick **Speed** anticlockwise: chamber A empties at once.
6. **Window** fully anticlockwise, **Density** small, pump hard: the safety valve chatters. **Window** up and **Reset**
   tapped: the squealer.
7. **Overlap** up and pump only A: B's voices fill too.

## Notes
- Every voice takes air: two open voices on one chamber need twice the pumping, and a hungry voice (the flue, the
  squealer) can starve a quieter one. Close valves to give the others more.
- The pressure is real state: a chamber stays full when you stop (minus what the voices use), so you can pump one
  chamber up, leave it, and work the other.
- Gates in the jacks play the valves like an organ's stops while you keep the air going with the encoders.
- The SC log (`neb_sclog.txt`, via `zz_sc_log`) records every bout of turning and every change of the open valves.
