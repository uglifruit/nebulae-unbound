#!/usr/bin/env python3
"""Start cards: one printed page per instrument, to get it going. A drawing of the panel with every knob where to
set it and the buttons to light, the jacks to patch, a few first moves and what you should hear.

  python tools/startcards.py          # -> docs/manual/Nebulae start cards.odt
  python tools/startcards.py --pdf    # also the PDF (LibreOffice, headless)
  python tools/startcards.py --png mimic   # just one card's panel drawing, to look at (-> firmware/dist/startcards/)

The cards are docs/manual/start/<instrument>.md (the names in tools/nebinfo.py's INSTRUMENTS), in this shape:

  # mimic
  One line: what it is.

  set: speed=noon start=noon size=10 density=2 overlap=min window=8 blend=10 pitch=click
  lit: freeze
  labels: pitch=TRANSPOSE

  ## Patch
  | Jack | Patch |
  |---|---|
  | Pitch (1 V/oct) | a sequencer's CV |
  | Reset | optional: a clock |
  | Out L / R | your mixer |

  ## First moves
  1. ...

  ## What to expect
  ...

`set:` gives each knob's position as a clock face: min (fully anticlockwise, 7 o'clock), 8 .. 11, noon, 1 .. 4,
max (5 o'clock), or a half hour (10:30); - = not used (drawn pale). Speed also takes lclick / rclick (its two clicks), between (noon, between them) and turn (its turns are the control),
Pitch takes click (its home, 0.6) and turn. `lit:` lists the buttons to light. `labels:` overrides the drawing's short label for
a control (otherwise it's the guide's panel-map label, as on the companion display). The jacks in the Patch table's
first column get a cable on the drawing (an open ring when the second column says "optional"). The rest of the card
is the guide's markdown subset (tools/manual_odt.py), and the whole card must fit one page.

Like the guides, a card never says where an instrument sits on the stick (only its bank).
"""
import argparse
import io
import os
import re
import subprocess
import sys
import time
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import manual_odt as M      # noqa: E402
import nebinfo              # noqa: E402
import instruments_odt as I  # noqa: E402

CARDS = os.path.join(ROOT, "docs", "manual", "start")
OUT = os.path.join(ROOT, "docs", "manual", "Nebulae start cards.odt")
PNG_DIR = os.path.join(ROOT, "firmware", "dist", "startcards")
SKIP = {"spectral": "retired from the stick (sc_spectral replaces it)", "e_testio": "a test, not an instrument"}
BANKS = {"factory": "factory", "puredata": "Pd", "user": "Csound user", "supercollider": "SuperCollider"}
KNOBS = ["speed", "start", "size", "density", "pitch", "overlap", "blend", "window"]
BUTTONS = ["record", "file", "source", "reset", "freeze"]
PANEL_W = 16.0    # cm on the page


# ------------------------------------------------------------------------------------------------- the card file
def parse_card(key, text):
    """The card's settings and its markdown body (the heading, the tagline, then the sections)."""
    card = {"set": {}, "lit": [], "labels": {}, "title": key, "tagline": "", "body": ""}
    lines = text.replace("\r\n", "\n").split("\n")
    body = []
    for ln in lines:
        m = re.match(r"^(set|lit|labels):\s*(.*)$", ln.strip())
        if m:
            kind, rest = m.groups()
            if kind == "lit":
                card["lit"] = [w.lower() for w in rest.replace(",", " ").split()]
                bad = [w for w in card["lit"] if w not in BUTTONS]
            else:
                pairs = re.findall(r"(\w+)=(.*?)(?=\s+\w+=|$)", rest.strip())   # a label may have spaces
                card[kind] = dict((k.lower(), v) for k, v in pairs)
                bad = [k for k in card[kind] if k not in KNOBS + BUTTONS]
            if bad:
                sys.exit("%s card: unknown control(s) %s" % (key, ", ".join(bad)))
            continue
        body.append(ln)
    while body and not body[0].strip():
        body.pop(0)
    if not body or not body[0].startswith("# "):
        sys.exit("%s card: must start with '# <name>'" % key)
    card["title"] = body[0][2:].strip()
    rest = body[1:]
    i = 0
    while i < len(rest) and not rest[i].strip():
        i += 1
    tag = []
    while i < len(rest) and rest[i].strip() and not rest[i].startswith("#"):
        tag.append(rest[i].strip())
        i += 1
    card["tagline"] = " ".join(tag)
    card["body"] = "\n".join(rest[i:]).strip() + "\n"
    missing = [k for k in KNOBS if k not in card["set"]]
    if missing:
        sys.exit("%s card: set: has no %s" % (key, ", ".join(missing)))
    return card


def position(ctrl, word):
    """A knob position word -> (0..1, the words printed under the knob)."""
    w = word.lower()
    if w == "-":
        return None, "not used"
    if ctrl in ("speed", "pitch") and w == "turn":          # the encoder as a control, not a position (mainspring, clockwork)
        return None, "turn it"
    if ctrl == "speed" and w in ("lclick", "rclick"):
        return (0.375, "left click") if w == "lclick" else (0.625, "right click")
    if ctrl == "speed" and w == "between":
        return 0.5, "between the clicks"
    if ctrl == "pitch" and w == "click":
        return 0.6, "click"
    if w in ("min", "max"):
        return (0.0, "min") if w == "min" else (1.0, "max")
    if w in ("noon", "12"):
        return 0.5, "noon"
    m = re.match(r"^(\d{1,2})(?::(\d\d))?$", w)
    if not m:
        sys.exit("%s: knob position %r? (min, 8 .. 11, noon, 1 .. 4, max, 10:30)" % (ctrl, word))
    h = int(m.group(1)) + (int(m.group(2) or 0) / 60.0)
    v = ((h - 7) % 12) / 10.0
    if v > 1.0001:
        sys.exit("%s: %r is past the knob's travel (7 o'clock .. 5 o'clock)" % (ctrl, word))
    return v, ("%s o'clock" % word) if ":" not in word else word


def patched(body):
    """{control: 'solid' | 'optional'} from the Patch table's first column."""
    out = {}
    m = re.search(r"^## Patch\s*\n(.*?)(?=^## |\Z)", body, re.S | re.M)
    if not m:
        return out
    for row in m.group(1).split("\n"):
        if not row.strip().startswith("|") or re.match(r"^\|\s*-", row.strip()):
            continue
        cells = [c.strip() for c in row.strip().strip("|").split("|")]
        if len(cells) < 2 or cells[0].lower() in ("jack", "jacks"):
            continue
        first, second = cells[0].lower(), cells[1].lower()
        kind = "optional" if "optional" in second or "optional" in first else "solid"
        if "pulse" in first or "eol" in first:
            names = ["pulse"]
        else:
            names = [c for c in KNOBS + BUTTONS + ["in", "out"] if re.search(r"\b%s\b" % c, first)]
        for n in names:
            if out.get(n) != "solid":
                out[n] = kind
    return out


# ------------------------------------------------------------------------------------------------- the drawing
INK, GREY, PALE, LIT = (30, 30, 30), (120, 120, 120), (215, 215, 215), (245, 190, 70)


def font(size, bold=False):
    from PIL import ImageFont
    name = "arialbd.ttf" if bold else "arial.ttf"
    for d in (r"C:\Windows\Fonts", "/usr/share/fonts/truetype/msttcorefonts", "/usr/share/fonts/truetype/dejavu"):
        p = os.path.join(d, name)
        if os.path.isfile(p):
            return ImageFont.truetype(p, size)
    return ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", size)


def short(label):
    """A guide label trimmed for the drawing: its first clause, at most ~16 characters on a line."""
    s = re.split(r",| \(|  |\|", label)[0].strip()
    return s


def wrap(draw, text, f, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=f) <= width or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def centred(draw, x, y, lines, f, fill):
    for ln in lines:
        w = draw.textlength(ln, font=f)
        draw.text((x - w / 2, y), ln, font=f, fill=fill)
        y += f.size * 1.18
    return y


def panel_png(card, labels, jacks):
    """The panel drawing: PNG bytes and (w, h)."""
    import math
    from PIL import Image, ImageDraw
    S = 2                                       # drawn at 2x, scaled down for smooth lines
    W, H = 1000, 730
    img = Image.new("RGB", (W * S, H * S), (255, 255, 255))
    d = ImageDraw.Draw(img)
    fname, flab, fpos, fsmall = font(17 * S, True), font(15 * S, True), font(16 * S), font(13 * S)
    pos = {"speed": (500, 80), "start": (190, 160), "size": (810, 160), "density": (190, 345), "pitch": (500, 330),
           "overlap": (810, 345), "blend": (345, 485), "window": (655, 485)}

    def cable(x, y, kind):
        """A jack with a cable going up-right from (x, y)."""
        r = 9 * S
        d.ellipse([x - r, y - r, x + r, y + r], outline=INK, width=3 * S, fill=(255, 255, 255) if kind == "optional"
                  else INK)
        if kind == "optional":
            d.line([x + r * 0.7, y - r * 0.7, x + 34 * S, y - 34 * S], fill=INK, width=3 * S)
            for k in range(4):                                         # dashed for optional
                a = 0.25 + k * 0.2
                d.line([x + 34 * S * a, y - 34 * S * a, x + 34 * S * (a + 0.08), y - 34 * S * (a + 0.08)],
                       fill=(255, 255, 255), width=4 * S)
        else:
            d.line([x + r * 0.7, y - r * 0.7, x + 34 * S, y - 34 * S], fill=INK, width=4 * S)

    for ctrl in KNOBS:
        cx, cy = pos[ctrl]
        big = ctrl in ("speed", "pitch")
        r = (50 if big else 40) * S
        x, y = cx * S, cy * S
        v, words = position(ctrl, card["set"][ctrl])
        name = ctrl.capitalize()
        w = d.textlength(name, font=fname)
        d.text((x - w / 2, y - r - 26 * S), name, font=fname, fill=GREY)
        for a in (-150, 150):                                          # the travel's ends
            t = math.radians(a)
            d.line([x + (r + 4 * S) * math.sin(t), y - (r + 4 * S) * math.cos(t),
                    x + (r + 12 * S) * math.sin(t), y - (r + 12 * S) * math.cos(t)], fill=GREY, width=2 * S)
        if v is None:                                                  # not used: a pale knob, no pointer
            d.ellipse([x - r, y - r, x + r, y + r], outline=PALE, width=3 * S, fill=(255, 255, 255))
        else:
            d.ellipse([x - r, y - r, x + r, y + r], outline=INK, width=3 * S, fill=(246, 246, 246))
            t = math.radians(-150 + 300 * v)
            d.line([x, y, x + (r - 6 * S) * math.sin(t), y - (r - 6 * S) * math.cos(t)], fill=INK, width=6 * S)
            d.ellipse([x - 5 * S, y - 5 * S, x + 5 * S, y + 5 * S], fill=INK)
        # the position, in a pill under the knob, then the label
        pw = d.textlength(words, font=fpos) + 18 * S
        py = y + r + 8 * S
        d.rounded_rectangle([x - pw / 2, py, x + pw / 2, py + 24 * S], radius=12 * S, fill=(235, 235, 235))
        d.text((x - pw / 2 + 9 * S, py + 3 * S), words, font=fpos, fill=INK)
        lab = labels.get(ctrl, "") if (v is not None or words == "turn it") else ""   # a turned encoder keeps its label
        if lab and not lab.startswith("("):
            centred(d, x, py + 30 * S, wrap(d, lab, flab, (150 if not big else 190) * S)[:2], flab, INK)
        if ctrl in jacks:
            cable(x + r * 0.85, y - r * 0.85, jacks[ctrl])
    # the buttons
    by = 668
    for i, b in enumerate(BUTTONS):
        x, y = (120 + 190 * i) * S, by * S
        lit = b in card["lit"]
        d.rounded_rectangle([x - 34 * S, y - 22 * S, x + 34 * S, y + 22 * S], radius=8 * S, outline=INK, width=3 * S,
                            fill=LIT if lit else (255, 255, 255))
        if lit:
            tw = d.textlength("LIT", font=flab)
            d.text((x - tw / 2, y - 9 * S), "LIT", font=flab, fill=INK)
        name = b.capitalize()
        w = d.textlength(name, font=fname)
        d.text((x - w / 2, y - 48 * S), name, font=fname, fill=GREY)
        lab = labels.get(b, "")
        if lab and not lab.startswith("("):
            centred(d, x, y + 26 * S, wrap(d, lab, fsmall, 170 * S)[:2], fsmall, INK)
        if b in jacks:
            cable(x + 34 * S, y - 22 * S, jacks[b])
    # audio and Pulse, in the top corners
    for i, (k, txt) in enumerate((("in", "IN L/R"), ("out", "OUT L/R"), ("pulse", "PULSE out"))):
        x = (24 + 0 * i) * S
        y = (18 + 34 * i) * S
        on = k in jacks
        tw = d.textlength(txt, font=fsmall)
        d.rounded_rectangle([x, y, x + tw + 44 * S, y + 26 * S], radius=6 * S, outline=INK if on else PALE,
                            width=2 * S, fill=(255, 255, 255))
        d.text((x + 34 * S, y + 5 * S), txt, font=fsmall, fill=INK if on else PALE)
        rr = 7 * S
        cx, cy = x + 16 * S, y + 13 * S
        if on:
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=INK, width=3 * S,
                      fill=(255, 255, 255) if jacks[k] == "optional" else INK)
        else:
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=PALE, width=2 * S)
    img = img.resize((W, H), Image.LANCZOS)
    buf = io.BytesIO()
    img.quantize(colors=64, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(buf, "PNG", optimize=True)
    return buf.getvalue(), (W, H)


# ------------------------------------------------------------------------------------------------- the document
def instruments():
    """(key, bank, guide, card path) in bank order, as tools/instruments_odt.py orders the guides."""
    rows = []
    for bank, _ in I.GROUPS:
        for key, engine, b, guide, aliases in nebinfo.INSTRUMENTS:
            if b == bank and key not in SKIP:
                rows.append((key, b, guide, os.path.join(CARDS, key + ".md")))
    return rows


def card_labels(key, guide, card):
    data = nebinfo.parse(nebinfo.load(guide))
    labels = dict((c, short(v)) for (layer, c), v in data["labels"].items() if layer == "main")
    labels.update(card["labels"])
    return labels


def load_card(key, guide, path):
    card = parse_card(key, open(path, encoding="utf8").read())
    return card, card_labels(key, guide, card), patched(card["body"])


FRONT = """# Nebulae start cards

One page per instrument, to get it making sound: where to set the knobs, which buttons to light, what to patch,
a few first moves and what you should hear. The instrument's guide (in the guides document) has the rest.

## Reading a card
- **The knobs** are drawn where to set them, and the words under each say the same as a clock face: **min** =
  fully anticlockwise (7 o'clock), **noon**, **max** = fully clockwise (5 o'clock). The short label is what the knob
  does on this instrument (the same words as the companion display).
- **Speed and Pitch** are endless knobs: their light shows where they are. **Click** Pitch to bring it home; Speed's
  **left click** and **right click** are its two click positions. Speed keeps its value from the instrument before,
  so set it first.
- **LIT** buttons: press them after loading, so their light is on (a Csound instrument starts with every button
  unlit).
- **A cable** on a control means patch into that control's jack (a knob's jack adds to the knob; a button's jack
  presses it). An **open ring** with a dashed cable is optional. **IN**, **OUT** and **PULSE** are in the top left
  corner.
- **The alt layer** (hold Source) starts at the instrument's own defaults. If it's been moved, hold Source and
  click Pitch to put it all back.
- **SuperCollider** instruments need the custom firmware, and take 5 to 10 seconds to start after loading.

Built %s from the cards in the NebulaePD repository (`docs/manual/start/`, `tools/startcards.py`).
"""


def card_md(key, bank, card):
    head = "# %s\n\n%s **Bank:** %s.\n" % (card["title"], card["tagline"].rstrip(".") + ".", BANKS[bank])
    return head, card["body"]


def image_xml(name, w, h):
    return ('<text:p text:style-name="NBimgpara"><draw:frame draw:style-name="NBimg" draw:name="%s" '
            'text:anchor-type="as-char" svg:width="%.2fcm" svg:height="%.2fcm" draw:z-index="0">'
            '<draw:image xlink:href="Pictures/%s.png" xlink:type="simple" xlink:show="embed" xlink:actuate="onLoad"/>'
            '</draw:frame></text:p>' % (name, PANEL_W, PANEL_W * h / w, name))


def build(out=OUT, only=None):
    rows = instruments()
    missing = [k for k, b, g, p in rows if not os.path.isfile(p)]
    rows = [r for r in rows if os.path.isfile(r[3]) and (not only or r[0] in only)]
    b = M.Builder()
    body = b.convert(FRONT % time.strftime("%d %B %Y").lstrip("0"))
    pictures = {}
    for key, bank, guide, path in rows:
        card, labels, jacks = load_card(key, guide, path)
        head, rest = card_md(key, bank, card)
        data, (w, h) = panel_png(card, labels, jacks)
        pictures["Pictures/%s_start.png" % key] = data
        body += b.convert(I.printable(head)) + image_xml(key + "_start", w, h) + b.convert(I.printable(rest))
    zin = zipfile.ZipFile(M.SRC)
    content = M.strip_generated(zin.read("content.xml").decode("utf8"))   # its old NB* styles would win over ours
    m = re.search(r"<office:text[^>]*>(\s*<text:sequence-decls>.*?</text:sequence-decls>)?", content, re.S)
    end = content.rindex("</office:text>")
    content = content[:m.end()] + body + content[end:]
    a = content.index("</office:automatic-styles>")
    content = content[:a] + M.STYLES + I.IMG_STYLE + "".join(b.styles) + content[a:]
    tmp = out + ".new"
    with zipfile.ZipFile(tmp, "w") as z:
        for info in zin.infolist():
            if info.filename.startswith("Thumbnails/"):
                continue
            data = content.encode("utf8") if info.filename == "content.xml" else zin.read(info.filename)
            if info.filename == "META-INF/manifest.xml":
                data = re.sub(rb'\s*<manifest:file-entry[^>]*manifest:full-path="Thumbnails/[^"]*"[^>]*/>', b"", data)
                entries = "".join(' <manifest:file-entry manifest:full-path="%s" manifest:media-type="image/png"/>\n'
                                  % n for n in sorted(pictures))
                data = data.replace(b"</manifest:manifest>", entries.encode("utf8") + b"</manifest:manifest>")
            z.writestr(info, data, zipfile.ZIP_STORED if info.filename == "mimetype" else zipfile.ZIP_DEFLATED)
        for name in sorted(pictures):
            z.writestr(name, pictures[name], zipfile.ZIP_STORED)
    try:
        os.replace(tmp, out)
    except PermissionError:
        os.remove(tmp)
        sys.exit("%s is open (LibreOffice holds it): close it, then run this again." % out)
    return len(rows), missing


def page_check(pdf, n):
    """Every card on one page: the PDF has the front matter's pages plus exactly one page per card."""
    try:
        from pypdf import PdfReader
    except ImportError:
        return None
    r = PdfReader(pdf)
    starts = []
    for i, p in enumerate(r.pages):
        t = (p.extract_text() or "")
        if "Bank:" in t:
            starts.append(i)
    over = [r.pages[i].extract_text().strip().split("\n")[0] for k, i in enumerate(starts)
            if (starts[k + 1] if k + 1 < len(starts) else len(r.pages)) - i > 1]
    return len(r.pages), len(starts), over


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", action="store_true", help="also export the PDF (LibreOffice, headless)")
    ap.add_argument("--png", nargs="*", help="only draw these cards' panels into firmware/dist/startcards/")
    ap.add_argument("--only", nargs="*", help="build the document from these cards alone")
    a = ap.parse_args()
    if a.png is not None:
        os.makedirs(PNG_DIR, exist_ok=True)
        for key, bank, guide, path in instruments():
            if (a.png and key not in a.png) or not os.path.isfile(path):
                continue
            card, labels, jacks = load_card(key, guide, path)
            data, _ = panel_png(card, labels, jacks)
            p = os.path.join(PNG_DIR, key + ".png")
            open(p, "wb").write(data)
            print(os.path.relpath(p, ROOT))
        return
    n, missing = build(only=a.only)
    print("%d start cards -> %s" % (n, os.path.relpath(OUT, ROOT)))
    if missing:
        print("no card yet: " + ", ".join(missing))
    if a.pdf:
        subprocess.check_call([I.SOFFICE, "--headless", "--convert-to", "pdf", "--outdir", os.path.dirname(OUT), OUT],
                              stdout=subprocess.DEVNULL)
        pdf = os.path.splitext(OUT)[0] + ".pdf"
        print("PDF -> %s" % os.path.relpath(pdf, ROOT))
        chk = page_check(pdf, n)
        if chk:
            pages, cards, over = chk
            print("%d pages, %d cards found%s" % (pages, cards, ("; more than one page: " + ", ".join(over))
                                                     if over else "; every card on one page"))


if __name__ == "__main__":
    main()
