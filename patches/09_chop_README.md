# chop — tape chopper

A Pure Data instrument that plays a loop like a tape and chops it in time with your clock. The tape is either
something you grab from the inputs (Record grabs exactly 1, 2 or 4 bars, starting on a bar line) or a WAV from the
stick (File). Speed sets how finely it chops: 1 to 32 slices a bar. Turned all the way down, chop plays the tape
straight. Turning the knobs up mangles it: slices jump away from where the tape is, drop out, repeat as ratchets,
play backwards and jump in pitch, each slice rolling its own dice. Wherever chop isn't playing a slice, the
original comes through, even with Blend fully clockwise: the WAV, or the live input when no WAV is playing.

**Bank:** Pd (the page and button are in `nebulae_banks.txt` on the stick). Repo file: `09_chop.pd`.

## Panel map
```
            [ speed ]            speed   = DIVISIONS  1 2 3 4 6 8 12
 start                  size               16 32 slices a bar
                                 start   = MANGLE    near -> far
 density    [ pitch ]  overlap   size    = GATE      stabs -> full
                                 density = HITS      none -> all
       blend     window          overlap = RATCHET   chance of 2-6x
                                 window  = REVERSE   chance
                                 blend   = WAV or input <-> chop
                                 pitch   = TRANSPOSE, 1V/oct

 [record]  [file]    [source]  [reset]   [freeze]
  GRAB      WAV       STEP 1    CLOCK     HOLD DICE
```

## Controls
| Control | Does |
|---|---|
| **Speed** | Divisions: how many slices a bar is chopped into (a bar = 4 beats). Nine zones, anticlockwise to clockwise: 1, 2, 3, 4, 6, 8, 12, 16, 32. 16 (sixteenths) is at 3 o'clock; 3, 6 and 12 are triplet chunks. A change starts on the next beat |
| **Start** | Mangle: how often a slice jumps away from the part of the tape it should play, and how far. Fully anticlockwise = the tape straight. A little = now and then a slice plays its neighbour; more = more slices, further away; fully clockwise = every slice plays from anywhere on the tape |
| **Size** | Gate: how much of each slice plays. Fully clockwise = the whole slice (a straight replay); anticlockwise = short stabs (down to 12 ms), the original filling the rest of the step (silence instead with alt Pitch) |
| **Density** | Hits: the chance that a slice gets chopped at all. Fully clockwise = every slice; turning down drops slices out, and the original plays in their place (silence instead with alt Pitch) |
| **Overlap** | Ratchet: the chance that a slice repeats 2, 3, 4 or 6 times within its step (the counts are set on alt Overlap). The last repeat plays on |
| **Window** | Reverse: the chance that a slice plays backwards (from its end) |
| **Blend** | The straight sound ↔ chop (equal power). While a WAV plays, the straight side is the WAV itself, running as the tape (so Blend fades from the WAV to its chopped version); with a grab, or nothing loaded, it's the live input. Fully clockwise = only chop, but the straight sound still fills the gaps chop leaves (nothing loaded yet, dropped slices, the rest of a short stab), so with nothing chopping you hear the original |
| **Pitch** + 1 V/oct | Transpose every slice, in semitones; the click = original. Like a sampler: higher is also shorter. The straight WAV on Blend isn't transposed |

| Button / jack | Does | LED |
|---|---|---|
| **Reset** (button or gate) | Clock in: **one pulse = one beat** (a quarter note). Tap the button twice for a tempo by hand. With a clock, the WAV's length doesn't matter: the tape runs at its own speed and the clock chops it. With no clock, a WAV counts as **16 beats** (4 bars), so chop's tempo comes from the WAV's length; a grab (or nothing loaded) runs at the last tempo (120 BPM from load). If the clock stops for over 2 s, a WAV goes back to its own tempo, and the next pulse is step 1 (so starting your sequencer starts chop's bar) | — |
| **Record** (button or gate) | Grab: the next 1, 2 or 4 bars of the input (alt Start), starting at the next bar line. When the grab ends, at a bar line, it plays at once and loops. A press during a grab is ignored | toggles (no meaning) |
| **File** | Short press: the next `.wav` / `.aif` on the stick (FLAC can't be read by Pd). It plays from the next bar line, from its start. **Held ½ s**: back to the last grab. On a Pi 3, see "Files on a Pi 3" below | — |
| **Source** (button or gate) | Step 1: the next beat becomes step 1, and the tape goes back to its start there. Otherwise the tape plays to its end and loops. A gate up to 30 ms after a beat re-plays that beat as step 1, so a gate sent together with the clock is never a beat late. Holding Source still opens the alt layer | toggles (no meaning) |
| **Freeze** (button or gate) | Hold the dice. Off: new dice for every slice at the start of every pattern (4 bars for a WAV, the grab's length for a grab). On: the same choices repeat. The knobs still work while it's held: turning Mangle up adds jumps (the same ones each time), and turning it back takes them away again | on = held |

## Alt layer (hold Source)
| Control | Does | Default |
|---|---|---|
| alt **Start** | Grab length: 1 / 2 / 4 bars (three zones) | 1 bar |
| alt **Size** | Pitch jumps: the chance that a slice jumps up (+5, +7 or +12) or down (−12 or −24, a tape drop) | off |
| alt **Density** | Swing: straight → heavy (the odd steps up to half a step late). With 4, 8, 16 or 32 divisions only | straight |
| alt **Overlap** | Ratchet counts: anticlockwise 2× only → 2–3× → 2–4× → clockwise 2, 3, 4 or 6× | 2–4× |
| alt **Window** | Slice edges: tight 1 ms fades → soft 20 ms fades | 1.5 ms |
| alt **Blend** | Stutter: the chance that a slice repeats the slice before it (beat-repeat) | off |
| alt **Pitch** | Gaps: anticlockwise = the original fills the gaps chop leaves (dropped slices, stab tails); clockwise = the gaps are silent (drop-outs and dry stabs) | original |
| alt **Speed** | Not used (it's the Nebulae's input gain) | — |
| **Source + Record** | All of the above back to their defaults | — |

Alt values only count once you move the knob (holding Source shows the old values first).

## Quick start
1. Copy a drum loop WAV to the stick. Load chop. Set Blend fully clockwise, Size, Density fully clockwise,
   Speed at 3 o'clock (16), the rest anticlockwise.
2. Press **File**. From the next bar line chop plays the WAV straight, as a 4-bar loop at its own tempo.
3. Turn **Start** up: slices start to jump around the loop, near ones first. Every pattern brings new choices.
   Like one? Press **Freeze**.
4. Add **Overlap** for rolls and **Window** for reversed slices; pull **Density** and **Size** down for space;
   turn **Speed** for bigger or smaller chunks.
5. Patch a clock (one pulse per beat) into **Reset**: the tape now runs at its own speed and the clock chops it.
   Or patch drums into the inputs and press **Record** just before a bar to chop those instead.

## How it chops
- Whatever is loaded is a **tape** that runs at its own speed from step 1, and loops when it reaches its end
  (mid-bar, if that's where the end falls). **Source** sends it back to the start on the next beat.
- Every step plays its **own slice**: the stretch of tape under it. So with nothing turned up you hear the tape
  exactly as it is, and Blend at noon sounds like the WAV, only louder.
- **Mangle** picks a slice a number of steps away from the tape's position instead: one or two steps at first,
  up to half the tape at full. The tape itself carries on underneath, so when the mangling stops, chop is
  right back where the WAV is.
- Each slice rolls its **own dice** for drop (Density), mangle (Start), stutter (alt Blend), reverse (Window),
  ratchet (Overlap) and pitch jump (alt Size). Freeze keeps the dice.
- Where chop isn't sounding, the **original** fills in, crossfaded on the slice edges: chop replaces the sound only
  while it plays a slice. Before anything is loaded the input simply passes through. alt Pitch clockwise makes
  the gaps silent instead.
- With **no clock**, a WAV is 16 beats long: a 4-bar loop plays at its own tempo, 16 divisions = its sixteenths.
  A WAV of a different length still counts as 16 beats (a 1-bar loop plays slower; a long recording gets long
  beats).
- There's no hit detection: the clock does all the chopping, for WAVs and grabs alike.
- Files at any sample rate play at the right pitch; mono files come out of both sides.

## Files on a Pi 3
Older Pd (before 0.52, as on Pi 3 units) can't list the stick. There, File looks for WAVs named **1.wav, 2.wav …
32.wav** in the stick's root instead, each press trying the next number (gaps are fine: 1, 2 and 5 work). Other
names aren't found on a Pi 3; on a Pi 4 every name works.

## Notes
- Loading a file reads it in one go, so expect a very short dropout when you press File (Pd can't read files in
  the background). Grabs have no dropout.
- Up to 43 s per grab or file (a longer WAV gives its first 43 s). chop keeps two grabs and two files in memory,
  so what's playing is never overwritten by what's loading.
- CPU, measured offline: at 16 divisions about 1.5× glitch; at 32 divisions with ratchets up, about 2×.
