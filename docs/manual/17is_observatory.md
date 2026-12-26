# observatory: two feedback loops you can watch, disturb and steer

A Csound instrument where feedback is the sound. Two loops, A (left) and B (right), are built like the channels of
a no-input mixer: a gain, three resonant EQ peaks and a saturation, each one fed back into itself and into the
other. Below the threshold they ring when something hits them: plinks, metallic rings, long whistles. Past it they
sing by themselves, and coupled together they chase each other, swell and trade places. Your input can excite
them, duck them, bend their colour or knock them into a new state; a compressor inside each loop can make them
pump and stutter. Use it as an effect, or as a sound source with nothing patched.

**Inspired by:** the Bastl Instruments / Casper Electronics **Dark Matter** and **no-input mixing**. Our own design
and name, not a copy. (horizon is the single-loop Dark Matter instrument; this one is the two-channel mixer.)

**Bank:** Csound user (the page and button are in `nebulae_banks.txt` on the stick).

## Panel map
```
            [ speed ]            speed   = COUPLING  off between the
 start                  size               clicks; CW / CCW = which
                                           loop leads (CCW inverted)
 density    [ pitch ]  overlap   pitch   = COLOUR  the EQ peak, 1 V/oct
                                           (click = C5)
       blend     window          start   = TENSION  loop delay: bends,
                                           then hops between modes
                                 size    = RESONANCE  broad -> sharp
                                 density = ENERGY  rings -> sustains
                                           (~2 o'clock) -> wild
                                 overlap = DYNAMICS  off at noon:
                                           CW input feeds, CCW ducks
                                 window  = DRIVE  gain into the clip
                                 blend   = MIX  input <-> loops

 [record]  [file]    [source]  [reset]   [freeze]
  LOCK      CLEAR     INSERT    EXCITE    BREATH
  (lit)     hold=DAMP (lit)               (lit)
```

## Controls
| Control | Does |
|---|---|
| **Pitch** + 1 V/oct | Colour: the frequency of both loops' main EQ peak (loop B sits an interval above, alt Size). A loop that sings sings at this note: in tune with 1 V/oct while Tension is fully anticlockwise and Coupling is off. Click = C5 |
| **Start** | Tension: the delay inside each loop, from a couple of samples to 25 ms. A little bends the note down; more splits it into comb modes, and the loop hops between them (and its two side peaks) suddenly rather than gliding |
| **Size** | Resonance: how sharp the peaks are. Anticlockwise the loops are broad (your input comes through wide and hissy, and a singing loop picks its own frequency); clockwise they are narrow: clean whistles, plinks and long rings at Colour |
| **Density** | Energy: the feedback. A strike gives a short plink at the bottom, rings longer and longer up to about 2 o'clock, then the loops sustain by themselves, louder and harder as you turn; at the top they are driven wild |
| **Window** | Drive: the channel's gain into its saturation (0 to +24 dB). More Drive also brings the self-oscillation in earlier (as a mixer's gain does), so Energy's "2 o'clock" is with Drive low |
| **Overlap** | Dynamics, bipolar, off at noon. Clockwise your input feeds the loops (playing pushes them over the edge, silence lets them die); anticlockwise it suppresses them (they sing in the gaps). What else your input does is set by Response (alt Overlap) |
| **Blend** | Mix: your input ↔ the loops, equal power |
| **Speed** | Coupling. Off between the clicks: two independent loops. Turned either way, each loop sends to the other (as a mixer's aux sends), their sounds cross-modulate (sum and difference tones, radio-like interference), and their levels push each other: one leads and the other lives off it, so the pair swells, chases and trades places by itself. Clockwise A leads; anticlockwise B leads and the cross-feed is inverted (it partly cancels, so near the threshold it can calm them) |

| Button / jack | Does | LED |
|---|---|---|
| **Reset** (button or trigger) | Excite: a strike into both loops. alt Start chooses it: a click (a plink) or a longer, darker noise burst. With Energy low it rings and dies; near or past the threshold it can start a sustained, evolving state | — |
| **Freeze** (button or gate) | Breath: a continuous low noise feeds both loops (alt Density sets its level), so with Energy past the threshold it plays with nothing patched | on = breath |
| **Record** (button or gate) | Lock: the input follower, the compressors and Coupling's level-pushing all hold where they are, so a pocket you found stays put while you play | on = locked |
| **Source** (button or gate) | Insert: Out R becomes a send from loop B and In R its return, replacing B's own feedback, so another module becomes part of loop B (Energy sets how hard it is driven). In L still feeds both loops; Out L carries the mix, mono. Hold Source = the alt layer (holding doesn't toggle) | on = insert |
| **File** | A tap = Clear: silent at once, the loops start afresh. Held = Damp: the rings die away while you hold it; let go and they come back | — |
| **Pulse** out | High while the loops sound (above about −30 dB): bursts, swells and sudden silences become gates | — |

## Alt layer (hold Source)
| Control | Does | Default |
|---|---|---|
| alt **Start** | Strike: at the bottom a click (a plink); turning up, noise bursts that last longer (1 to 300 ms) and get darker (a thump, a swell) | a short burst |
| alt **Size** | Spread: loop B's interval above A. Unison, fifth, octave, octave + fifth, two octaves (a plateau on each), sliding between them; B's delay follows | fifth |
| alt **Density** | Breath level (−80 to −20 dB) | about −60 dB |
| alt **Window** | Pump: the compressor inside each loop. Off at the bottom; low = gentle breathing (a strong loop sits lower); higher, it clamps a loud loop hard and holds until it has died, then lets go: bursts and stutters, at a rate that comes from the loop itself (Energy, Drive, Resonance, Colour) | off |
| alt **Overlap** | Response: what Dynamics does with your input. Anticlockwise gain only; to noon also the colour (playing bends the rings' pitch, up when Dynamics is clockwise, down anticlockwise); clockwise also jolts: each hit knocks the delay, the colour and the gain, so drums throw the loops into new states | noon |
| alt **Blend** | Drive shape: soft → hard clip → asymmetric (even harmonics) | soft |
| alt **Pitch** | Detune: loop B up to 100 cents above its interval: slow beating → roughness | 0 |
| alt **Speed** | The Nebulae's input gain | — |

## Quick start
1. Load `observatory` with nothing plugged in. Press **Reset**: a plink in each ear, a fifth apart. Turn **Density**
   up and press again: the rings get longer. Past about 2 o'clock the loops start to sing by themselves.
2. Turn **Pitch** to play the whistle; **Size** sharper or broader; **Start** slowly up from the bottom: the note
   bends, then jumps between modes.
3. Turn **Speed** off its click either way: the loops start to chase each other and interfere. Light **Record** to
   hold a state you like. Tap **File** to clear everything.
4. Hold **Source** and raise alt **Window** (Pump) for bursts and stutters. Light **Freeze** to breathe noise in.
5. With an input (drums are good): Density below the threshold, **Overlap** clockwise: the loops sing while you play.
   Overlap anticlockwise with Density past the threshold: they sing in the gaps. alt **Overlap** clockwise for jolts.
6. Insert: patch Out R into another module (a filter, a delay, a wavefolder) and its output into In R, light
   **Source**, and raise Density.

## Notes
- There is no randomness inside: the bursts, chases, hops and jolts come from the loops, the filters, the
  saturation and your input. The same settings and the same input give the same behaviour. Breath is the only
  noise (and a −90 dB whisper so a loop past the threshold can start by itself).
- Through the Insert, the module's own round trip (tens of milliseconds) is part of loop B: the outside path
  pulses and repeats rather than squealing.
- Everything in the loops is saturated and DC-blocked, so they stay bounded at any setting; the output eases its
  level above about −4 dB.
- CPU, measured offline: about 1.4× the factory granular looper.
