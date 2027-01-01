# sc_weather: wind, rain, sea and thunder

A SuperCollider instrument that makes weather out of noise: four layers (wind, rain, sea, thunder) in four scenes,
with the same knob roles in every scene. Speed says how hard it blows, rains or breaks; Start puts it near or far;
Size sets the space around you; Window is what the rain falls on. The wind's openings howl in tune, so the weather
can sit in the key of your patch. Your own sound can be put out in it, and Source takes you indoors to hear it all
through a window.

**Bank:** SuperCollider (the page and button are in `nebulae_banks.txt` on the stick).

**Firmware:** uf2_17 gives Speed's raw steps (intensity in even detents, the Speed position held); uf2_20 makes the
Speed jack gusts. With older firmware intensity follows the Speed position.

## Panel map
```
            [ speed ]            speed   = INTENSITY  calm .. gale
 start                  size     start   = NEAR / FAR  close & bright .. distant
                                 size    = SPACE  open ground .. a valley
 density    [ pitch ]  overlap   density = DETAIL  drops, waves, turbulence
                                 overlap = GUSTINESS  steady .. wild
       blend     window          window  = SURFACE  leaves / roof / tent / water
                                 blend   = YOUR SOUND  out in the weather
                                 pitch   = TUNING  the wind's howl

 [record]  [file]   [source]  [reset]   [freeze]
  CHANGE    SCENE    INDOORS   EVENT     HOLD
```

## Controls
| Control | Does |
|---|---|
| **Speed** (the encoder) | Intensity: calm to gale, drizzle to downpour, ripples to a heavy swell. About 40 detents from calm to full (faster when spun); it stops at both ends. The click does nothing |
| **Speed** jack | Gusts (firmware uf2_20): positive blows harder, negative calms it. An LFO or an envelope here makes the weather breathe |
| **Pitch** (the encoder) and 1 V/oct jack | The howl's tuning, in semitones: the openings the wind blows across sound the root, fifth, octave and twelfth, and the whistles in the gaps the same series higher. The click is C |
| **Start** | Near (close and bright) to far (distant, the highs gone, more of the space) |
| **Size** | The space: open ground (almost dry), among trees and walls, then a valley with echoes (thunder rolls round it) |
| **Density** | Detail. Wind: slow broad gusts to fast turbulence. Rain: big separate drops to fine dense rain. Sea: a long swell (a wave every 14 s) to a short chop (every 3.5 s) |
| **Overlap** | Gustiness: steady to wild. The wind gusts, the rain comes in squalls, the waves come unevenly |
| **Window** | Surface: the rain on leaves, a roof, a tent, then water; the beach from sand (a soft hiss as the wave draws back) to shingle (the pebbles rattle) |
| **Blend** | Your sound out in the weather: it wavers in the wind and moves back with Start. Fully anticlockwise = the weather only |

| Button / jack | Does | LED |
|---|---|---|
| **Record** | Change: the weather moves on its own. Intensity wanders, the layers come and go a little, and every few minutes a front passes (a swell lasting a minute or so). Off: it settles back to your settings in a few seconds | lit = changing |
| **File** tap | The next scene (table below), crossfading over 5 s | — |
| **Source** tap | Indoors: the weather through a window. Muffled, with rain tapping on the glass, the wind whistling in the frame and rattling it in the strong gusts, and a room around you. Your sound (Blend) is indoors with you (hold Source for the alt layer: that doesn't change it) | lit = indoors |
| **Reset** (button or gate) | The scene's event: WIND a blast, RAIN a cloudburst, SEA a big wave, STORM thunder close by. A clock makes waves or thunder in time | — |
| **Freeze** (button or gate) | Hold: the weather stops changing where it is. The gusts and Record's wander stop; drops still fall and waves still break, at the size they had | lit = held |

## Scenes (File)
| Scene | Layers | Reset |
|---|---|---|
| **WIND** | wind over open ground | a blast |
| **RAIN** | rain, a little wind | a cloudburst |
| **SEA** | surf, a sea breeze | a big wave |
| **STORM** | all four: wind, rain, sea and thunder | thunder close by |

Thunder rolls in on its own in STORM, more often the harder it blows; close strikes crack, distant ones only rumble.

## Alt layer (hold Source)
| Control | Does | Default |
|---|---|---|
| alt **Start** | Wind level | the scene's |
| alt **Size** | Rain level | the scene's |
| alt **Density** | Sea level | the scene's |
| alt **Overlap** | Thunder level (how often it comes) | the scene's |
| alt **Window** | Howl: how much the wind sings | a little |
| alt **Blend** | Stereo width: mono (anticlockwise), as recorded (noon), wider | noon |
| alt **Pitch** (encoder) | Fine tune: up to a semitone sharp | in tune |
| alt **Speed** | The module's input gain, as always | — |

The four layer levels let you mix your own weather: rain on the sea, thunder over the wind. The next scene starts
again from its own mix. Alt values only count once you move the knob. Clicking Pitch while holding Source puts them
all back to their defaults (the layer levels back to the scene's mix).

## Quick start
1. Load `31_sc_weather` and wait for SuperCollider (5 to 10 s): wind over open ground.
2. Turn **Speed** clockwise: the wind rises to a gale. Back anticlockwise for a breeze.
3. Tap **File**: rain. Turn **Window** to hear it on leaves, a roof, a tent, then water. **Density** anticlockwise
   for big heavy drops.
4. Tap **File** again: the sea. Press **Reset** for a big wave.
5. Tap **File** once more: the storm. Press **Reset** for thunder overhead, turn **Size** up for the valley.
6. Light **Source**: you're indoors, watching it through the window.
7. Light **Record** and leave it: the weather changes on its own.

## Notes
- Nothing loops: every gust, drop, wave and strike comes from random processes, so it never repeats.
- The howl (alt Window up, Speed past halfway) is how the weather joins your patch's key: set Pitch to the root.
- A layer turned down to 0 stops and costs no CPU: WIND alone is the lightest scene, STORM the heaviest.
- The SC log (`zz_sc_log.txt`) prints each scene, event, indoors, change, hold and the CPU after 20 s, and says
  which firmware feature is missing if any is.
