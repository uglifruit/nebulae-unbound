"""granular_plus explainer images: what changed from the factory looper, and the loop timing.

Writes docs/img/granular_plus_changes.png and docs/img/granular_plus_timing.png (made for the user who asked for
the instrument; linked from docs/GRANULAR_PLUS.md). Run: python tools/granular_plus_images.py
"""
import os
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "img")
F = "C:/Windows/Fonts/"
def font(name, size):
    return ImageFont.truetype(F + name, size)

BG = (18, 22, 24)
PANEL = (30, 36, 39)
TXT = (232, 236, 238)
DIM = (140, 150, 155)
NEW = (255, 170, 60)      # changed
SAME = (110, 190, 235)    # unchanged
KNOB = (55, 63, 68)

H1 = font("DejaVuSans-Bold.ttf", 40)
H2 = font("DejaVuSans-Bold.ttf", 22)
B = font("DejaVuSans-Bold.ttf", 19)
R = font("DejaVuSans.ttf", 16)
S = font("DejaVuSans.ttf", 14)
SB = font("DejaVuSans-Bold.ttf", 14)


def wrap(d, text, f, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= width:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def knob_block(d, cx, cy, panel, new, was, changed, width=300):
    col = NEW if changed else SAME
    r = 34
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=KNOB, outline=col, width=4)
    d.line([cx, cy, cx - 18, cy + 18], fill=TXT, width=4)
    x = cx + r + 14
    d.text((x, cy - 34), panel.upper(), font=S, fill=DIM)
    y = cy - 16
    for ln in wrap(d, new, B, width):
        d.text((x, y), ln, font=B, fill=col)
        y += 23
    if was:
        for ln in wrap(d, "was: " + was, S, width):
            d.text((x, y), ln, font=S, fill=DIM)
            y += 18


def panel_image():
    W, Hh = 1400, 1120
    im = Image.new("RGB", (W, Hh), BG)
    d = ImageDraw.Draw(im)
    d.text((40, 30), "GRANULAR LOOPER PLUS", font=H1, fill=TXT)
    d.text((40, 82), "037_granular_plus  ·  Csound  ·  stock firmware, Pi 3 and Pi 4  ·  "
           "based on Qu-Bit's a_granularlooper (MIT)", font=R, fill=DIM)
    # legend
    d.rectangle([40, 118, 58, 136], fill=NEW)
    d.text((66, 117), "changed from the factory looper", font=R, fill=TXT)
    d.rectangle([370, 118, 388, 136], fill=SAME)
    d.text((396, 117), "as on the factory looper", font=R, fill=TXT)

    d.rounded_rectangle([30, 160, W - 30, 760], radius=18, fill=PANEL)
    knob_block(d, 600, 230, "Speed", "PLAYHEAD SPEED inside the loop",
               "playback speed (also changed the loop's length)", True, 360)
    knob_block(d, 110, 380, "Start", "SCAN: moves a fixed-length window through the file",
               "loop start", True, 300)
    knob_block(d, 900, 380, "Size", "LOOP TIME 10 ms..10 s; clocked: 1/16..16 beats",
               "loop size as a share of the file", True, 330)
    knob_block(d, 110, 540, "Density", "GRAIN RATE; File lit: grains per beat (1/4..32)",
               "grain rate", True, 300)
    knob_block(d, 520, 540, "Pitch", "PITCH, 1V/oct", None, False, 250)
    knob_block(d, 900, 540, "Overlap", "GRAIN SIZE", None, False, 300)
    knob_block(d, 300, 690, "Blend", "CLEAN <-> GRAINS", None, False, 250)
    knob_block(d, 700, 690, "Window", "FILE: first .. last file on the stick (knob or CV)",
               "grain shape (now alt Window)", True, 330)

    # buttons
    btns = [("RECORD", "RECORD", None, False),
            ("FILE", "SYNC (lit)", "next file", True),
            ("SOURCE", "LIVE IN", None, False),
            ("RESET", "CLOCK / RESTART", "restart", True),
            ("FREEZE", "FREEZE", None, False)]
    bw, gap, x0, by = 250, 17, 40, 785
    for i, (lab, new, was, ch) in enumerate(btns):
        x = x0 + i * (bw + gap)
        col = NEW if ch else SAME
        d.rounded_rectangle([x, by, x + bw, by + 110], radius=10, outline=col, width=3, fill=PANEL)
        d.text((x + 14, by + 10), lab, font=S, fill=DIM)
        d.text((x + 14, by + 34), new, font=B, fill=col)
        if was:
            d.text((x + 14, by + 64), "was: " + was, font=S, fill=DIM)

    # alt + lost
    y = 925
    d.text((40, y), "ALT LAYER (hold Source)", font=H2, fill=TXT)
    alts = [("alt Window", "grain shape", "was random drop-outs", True),
            ("alt Blend", "random grain drop-outs", "was input FM (gone)", True),
            ("alt File / alt Freeze", "not used", "were file order / Source-jack grain sync", True),
            ("all the others", "as on the factory looper", None, False)]
    yy = y + 36
    for k, v, was, ch in alts:
        d.text((40, yy), k, font=B, fill=NEW if ch else SAME)
        d.text((280, yy + 2), v + ("   (" + was + ")" if was else ""), font=R, fill=TXT)
        yy += 30
    d.text((760, y), "OUTPUT", font=H2, fill=TXT)
    eol = ("EOL: one pulse per loop; its timing depends on Size (and the clock) only, "
           "so Start, Speed, Freeze and file changes never move it.")
    ty = y + 36
    for ln in wrap(d, eol, R, 600):
        d.text((760, ty), ln, font=R, fill=TXT)
        ty += 22
    ty += 10
    for ln in wrap(d, "Hold File + Reset: forget the clock and clear the buffer. "
                   "File + Freeze saves the buffer; File + Source reloads (as factory).", R, 600):
        d.text((760, ty), ln, font=R, fill=DIM)
        ty += 22
    im.save(os.path.join(OUT, "granular_plus_changes.png"))


def timing_image():
    W, Hh = 1400, 760
    im = Image.new("RGB", (W, Hh), BG)
    d = ImageDraw.Draw(im)
    d.text((40, 28), "Size = a fixed loop time, so Start scans and the pulse stays put",
           font=H2, fill=TXT)

    def row(y0, title, sub, windows, pulses, col):
        d.text((40, y0), title, font=B, fill=col)
        d.text((40, y0 + 26), sub, font=S, fill=DIM)
        fx0, fx1 = 420, 1360
        fy = y0
        d.rectangle([fx0, fy, fx1, fy + 34], fill=KNOB)
        d.text((fx0, fy - 20), "the file", font=S, fill=DIM)
        for (a, b, lab) in windows:
            xa, xb = fx0 + a * (fx1 - fx0), fx0 + b * (fx1 - fx0)
            d.rectangle([xa, fy + 2, xb, fy + 32], outline=col, width=3)
            d.text(((xa + xb) / 2, fy + 46), lab, font=S, fill=col, anchor="mm")
        # pulse line
        py = fy + 110
        d.text((40, py - 12), "EOL pulse out", font=S, fill=DIM)
        d.line([fx0, py + 20, fx1, py + 20], fill=DIM, width=2)
        for t in pulses:
            x = fx0 + t * (fx1 - fx0)
            d.line([x, py + 20, x, py - 10], fill=col, width=4)

    # factory: Size is a share of what follows Start; moving Start changes the length
    row(110, "Factory looper", "Size = a share of the file after Start",
        [(0.05, 0.45, "Start low: long loop"), (0.6, 0.78, "Start high: shorter loop")],
        [0.0, 0.17, 0.34, 0.51, 0.60, 0.66, 0.72, 0.78, 0.84, 0.90, 0.96], NEW)
    d.text((420, 300), "turn Start (or Speed) and the loop length and pulse rate change",
           font=R, fill=NEW)

    row(400, "Granular Looper Plus", "Size = seconds (or beats)",
        [(0.05, 0.25, "Start low"), (0.42, 0.62, "Start mid"), (0.76, 0.96, "Start high")],
        [i / 12 for i in range(13)], SAME)
    d.text((420, 590), "same window length wherever Start is; the pulse never moves",
           font=R, fill=SAME)
    d.text((40, 650), "Speed moves the playhead inside each loop (window = loop time × speed); "
           "noon holds the playhead still and it keeps looping.", font=R, fill=TXT)
    d.text((40, 680), "A clock into Reset locks the loop to beats; with File lit, "
           "the grains fall on divisions of the beat.", font=R, fill=TXT)
    im.save(os.path.join(OUT, "granular_plus_timing.png"))


panel_image()
timing_image()
print("ok")
