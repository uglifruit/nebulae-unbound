# tabla: a tabla that keeps taal

A Csound tabla player. It plays the theka (the standard pattern) of six taals, clocked by your rack or on its own
tempo, and improvises around it: fills at two, three or four strokes a beat, and a tihai, a phrase played three
times whose last stroke lands exactly on sam (beat 1). The drums are synthesised: a dayan (the right, tuned drum)
whose harmonic overtones come from its black syahi, and a bayan (the left, bass drum) that swoops when the heel
presses it. Tune the dayan to your Sa and it sits with tanpura.

**Bank:** Csound (the page and button are in `nebulae_banks.txt` on the stick).

## Panel map
```
            [ speed ]            speed   = TEMPO  (no clock in Reset)
 start                  size     start   = VARIATION  theka -> fills
                                 size    = BAYAN BEND  (gamak)
 density    [ pitch ]  overlap   density = LAYA of fills  2x -> 4x
                                 overlap = RING  open -> dry
       blend     window          window  = STROKE  soft -> hard
                                 blend   = ROOM
                                 pitch   = SA, 1V/oct (click C#3)

 [record]  [file]   [source]  [reset]   [freeze]
  TIHAI     TAAL     TO SAM    CLOCK     HOLD
```

## Controls
| Control | Does |
|---|---|
| **Start** | Variation: anticlockwise the plain theka; clockwise fills on more and more beats (sam and the beat before it are never filled) |
| **Density** | Laya of the fills: 2 strokes a beat (dugun) → 3 (tigun) → 4 (chaugun) |
| **Size** | Bayan bend (gamak): the bass swoops up and back after its open strokes, none → deep |
| **Overlap** | Ring: open and ringing → dry and choked |
| **Window** | Stroke: soft fingertips → hard, bright strokes |
| **Blend** | Room: dry → a hall |
| **Pitch** + 1 V/oct | The dayan's Sa (the click = C#3). The bayan follows at half the interval. Patch the same CV as tanpura to keep them together |
| **Speed** | Tempo when nothing is patched into Reset: 40 to 240 beats a minute (about 98 at the centre) |

| Button / jack | Does | LED |
|---|---|---|
| **Reset** (button or gate) | Clock: one pulse = one beat (matra). The tabla subdivides inside the beat. No clock = its own tempo; a pause, then a clock = it starts at sam | — |
| **File** (button or gate) | The next taal, from the next sam: teental (16), jhaptaal (10), rupak (7), ektaal (12), keherwa (8), dadra (6), then round | — |
| **Record** (button or gate) | Tihai: a phrase three times, its last stroke on the next sam. Pressed too late in the cycle, it lands on the sam after | — |
| **Freeze** (button or gate) | Hold: the same cycle repeats exactly, fills and all. Unlit, it improvises new fills every cycle | on = held |
| **Source** (button or gate) | To sam: free-running, the cycle starts again now; with a clock, the next pulse is sam | — |

**The thekas:**
- teental: Dha Dhin Dhin Dha | Dha Dhin Dhin Dha | Dha Tin Tin Ta | Ta Dhin Dhin Dha
- jhaptaal: Dhi Na | Dhi Dhi Na | Ti Na | Dhi Dhi Na
- rupak: Tin Tin Na | Dhi Na | Dhi Na
- ektaal: Dhin Dhin | DhaGe TiRaKiTa | Tu Na | Kat Ta | DhaGe TiRaKiTa | Dhi Na
- keherwa: Dha Ge Na Ti | Na Ka Dhi Na
- dadra: Dha Dhi Na | Dha Ti Na

In the khali (the "empty" part of a cycle, such as teental's beats 9 to 12) the fills use the closed bayan, as a
player would.

## Alt layer (hold Source)
| Control | Does | Default |
|---|---|---|
| alt **Start** | Sam accent: how much beat 1 stands out | a little |
| alt **Size** | Bayan level | normal |
| alt **Density** | Swing: the off-beats lag, lilting | straight |
| alt **Overlap** | Humanise: looser timing and touch | tight |
| alt **Window** | Stereo: dayan right, bayan left → mono | spread |
| alt **Blend** | Your input mixed in (a tanpura, a drone, a voice) | none |

Alt values only count once you move the knob.

## Quick start
1. Load `tabla`: teental starts at once at about 98 beats a minute.
2. Turn **Pitch** to your Sa (or patch the same CV as tanpura); **Window** and **Overlap** for the touch.
3. Turn **Start** up for fills, **Density** for faster ones, **Size** for the bayan's swoop.
4. Press **Record**: a tihai, landing on the next sam.
5. Press **File** for jhaptaal, rupak, ektaal, keherwa, dadra.
6. Patch a clock into **Reset** (one pulse a beat) to play in time with your rack.

## Notes
- A closed stroke (Te, Re, Ka) damps the drum's ringing, as the hand does.
- The output is softly limited just under full level. CPU: light (roughly a sixth of the factory looper).
