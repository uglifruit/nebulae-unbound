# sc_strike
A plucked string with a pluck-position comb and a wooden body: pluck it from Reset, or let it pluck itself.

set: speed=10 start=noon size=11 density=1 pitch=click overlap=9 blend=2 window=noon

## Patch
| Jack | Patch |
|---|---|
| Reset | Optional: gates from a sequencer (each one plucks) |
| Pitch (1 V/oct) | Optional: a sequencer's CV (C4 at the click) |
| Out L / R | Your mixer |

## First moves
1. Load it, wait for SuperCollider to start (5 to 10 s), then press **Reset**: a pluck.
2. **Size** sets the decay, **Density** the brightness, **Window** the body.
3. Patch a sequencer: CV → Pitch, gate → Reset.
4. Or press **Record** and set **Speed** for a self-playing pattern.

## What to expect
Silence until a pluck; each one rings for a couple of seconds. Source makes each pluck a chord; Freeze sustains.
