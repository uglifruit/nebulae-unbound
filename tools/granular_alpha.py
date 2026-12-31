#!/usr/bin/env python3
"""Writes instr/granular_alpha_plus.instr (038_granular_alpha_plus) from instr/granular_plus.instr.

  python tools/granular_alpha.py

Granular Looper Alpha Plus: Granular Looper Plus for the user who asked for it, with Size as a share of the file
(2026-12-31, the requester's follow-up relayed by the owner: "the size should define the length of the file and
it would remain fixed, but relative to the actual size ... fully clockwise we have the full length of the file, in
the middle half ... start scans the file"). Everything but the loop section is Plus, so this script derives the
file from Plus (every replacement must match exactly once): rerun it after editing granular_plus.instr.

The owner's picks (one walk-through round): Start keeps the piece inside the file (Start x (length - piece));
Speed plays the piece faster or slower (the loop time = the piece / Speed, pitch unchanged); with a clock the piece
is stretched over the nearest power-of-two number of beats (1/16 .. 16). Design notes: docs/GRANULAR_PLUS.md
("Alpha Plus"). Tests: tools/granular_plus_sim.py alpha_*.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "instr", "granular_plus.instr")
DST = os.path.join(ROOT, "instr", "granular_alpha_plus.instr")

MINPIECE = 0.01            # s: the shortest piece (Size fully anticlockwise)
MINSPEED = 0.0625          # the loop time uses at least this speed (Speed at noon: the loop still pulses, 16x slow)
HYST = 0.15                # octaves past the midpoint before the clocked beat count changes

HEADER_OLD = """; granular_plus.instr - the factory granular looper, extended: a steady loop, files on a knob, clock sync.
; NebulaePD (2026-12-28, a request relayed by the owner; design walk-through, all recommended). MIT."""
HEADER_NEW = """; granular_alpha_plus.instr - Granular Looper Alpha Plus: Granular Looper Plus with Size as a share of the file.
; GENERATED from granular_plus.instr by tools/granular_alpha.py (edit Plus or the script, then rerun it).
; NebulaePD (2026-12-31, for the user who asked for Plus: Size = the length of the piece relative to the file,
; Start scans it; the owner's picks). Plus: 2026-12-28, a request relayed by the owner. MIT.
;
; ALPHA PLUS changes Size, Start and Speed (the notes on them below are Plus's):
; Size     the PIECE: a share of the file (or the recorded take), linear: fully clockwise = all of it, noon =
;          half, fully anticlockwise = 10 ms. It stays that long whatever Start does.
; Start    where the piece sits: Start x (length - piece), so it scans the file and never runs past its end
; Speed    how fast the piece plays (pitch unchanged): the clicks = 1x, the loop = the piece's own length; 2x =
;          half the time, -1x = backwards; noon = still (the loop restarts every 16 piece lengths). The EOL pulse
;          depends on Size, Speed and the file's length only, never on Start.
; Reset    with a clock the piece is time-stretched over the nearest power-of-two number of beats (1/16 .. 16),
;          so the loop and its pulse lock to the clock while the piece stays what Size and Start chose.
"""

LOOP_OLD = """ilog1000 = log(1000)
kloopsec = 0.01 * exp(gkloopsize * ilog1000)          ; free: 10 ms .. 10 s
kridx init 4
kcand = int(gkloopsize * 12)
if kcand > 11 then
    kcand = 11
endif
if kcand != kridx then
    if gkloopsize < kridx / 12 - 0.01 || gkloopsize > (kridx + 1) / 12 + 0.01 then
        kridx = kcand
    endif
endif
kratio = giRatio[kridx]                               ; clocked: beats per loop
"""
LOOP_NEW = f"""; Alpha Plus: the piece = Size x the material (table seconds), at least {MINPIECE:g} s; its time at 1x = piece / srratio
kpiece = gkloopsize * kmatlen
if kpiece < {MINPIECE:g} * ksrratio then
    kpiece = {MINPIECE:g} * ksrratio
endif
if kpiece > kmatlen then
    kpiece = kmatlen
endif
kspabs = abs(kspeedknob)
if kspabs < {MINSPEED:g} then
    kspabs = {MINSPEED:g}
endif
kloopsec = kpiece / (ksrratio * kspabs)                ; free: the piece at Speed
; clocked: the nearest power-of-two number of beats (1/16 .. 16), {HYST:g} octave past the midpoint to change
kridx init 0
kcl = log(kloopsec / kperiod) / log(2)
kcand = round(kcl)
if kcand < -4 then
    kcand = -4
elseif kcand > 4 then
    kcand = 4
endif
if kcand != kridx then
    if abs(kcl - kridx) > 0.5 + {HYST:g} then
        kridx = kcand
    endif
endif
kratio = 2 ^ kridx                                    ; clocked: beats per loop
"""

# kperiod is declared in the clock section, after the loop section: declare it first (same init value)
PERIOD_OLD = "kcount init 0\nklocked init 0\nkperiod init 0.5\n"
PERIOD_NEW = "kcount init 0\nklocked init 0\n"
SPEEDSEC_OLD = "kspeedknob = kspeed             ; the window follows the knob, so Freeze doesn't move it\n"
SPEEDSEC_NEW = SPEEDSEC_OLD + "kperiod init 0.5\n"

WIN_OLD = """kW = kloopreal * abs(kspeedknob) * ksrratio
if kW > kmatlen then
    kW = kmatlen
endif
kwinstart = gkloopstart * (kmatlen - kW)
kofs init 0
if kloopwrap == 1 && abs(kspeed) > 0.001 then
    if kspeed >= 0 then
        kofs = 0
    else
        kofs = kW
    endif
endif
kofs0 = kofs
kofs += kspeed * ksrratio / kr
"""
WIN_NEW = """; Alpha Plus: the window is the piece; the playhead crosses it once per loop (clocked: stretched to the beats)
kW = kpiece
kwinstart = gkloopstart * (kmatlen - kW)
kspeff = 0
if abs(kspeed) > 0.001 then
    kspeff = (kspeed > 0 ? 1 : -1) * kW / (kloopreal * ksrratio)
    if abs(kspeed) < kspabs then
        kspeff = kspeff * abs(kspeed) / kspabs        ; below the floor speed: the playhead slows on
    endif
endif
kofs init 0
if kloopwrap == 1 && abs(kspeff) > 0.000001 then
    if kspeff >= 0 then
        kofs = 0
    else
        kofs = kW
    endif
endif
kofs0 = kofs
kofs += kspeff * ksrratio / kr
"""


def build():
    s = open(SRC, encoding="utf-8", newline="").read()
    crlf = "\r\n" in s
    s = s.replace("\r\n", "\n")
    for old, new in ((HEADER_OLD, HEADER_NEW), (LOOP_OLD, LOOP_NEW), (PERIOD_OLD, PERIOD_NEW),
                     (SPEEDSEC_OLD, SPEEDSEC_NEW), (WIN_OLD, WIN_NEW)):
        n = s.count(old)
        assert n == 1, f"granular_plus.instr changed: expected one match, found {n}:\n{old}"
        s = s.replace(old, new)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(DST, "w", encoding="utf-8", newline="").write(s)
    print(f"wrote {os.path.relpath(DST, ROOT)}")


if __name__ == "__main__":
    build()
