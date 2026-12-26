#!/usr/bin/env python3
"""A printable user guide to the instruments alone (not the Nebulae, the firmware or the display): every
instrument's guide, one after another, each from a new page, with a contents list at the front.

  python tools/instruments_odt.py        # -> docs/manual/Nebulae instrument guides.odt (+ the PDF with --pdf)
  python tools/instruments_odt.py --pdf  # also export the PDF with LibreOffice (soffice, headless)
  python tools/instruments_odt.py --no-screens   # without the display screens

Each guide ends with the instrument's two companion-display screens (the knob page and the quick-reference card,
from tools/display_gallery.py's renders in docs/img/display/), colours inverted for paper.

The instruments and their guides are tools/nebinfo.py's INSTRUMENTS list (the same guides the display's help files
come from), in bank order: the factory instruments, Pure Data, Csound, SuperCollider. Each guide is converted by
tools/manual_odt.py's converter (the same markdown subset, the owner's document's look). The owner's document
("Nebulae PD instruments.odt") lends its styles and page layout only; none of its text is used, and it isn't
changed. Run it again after a guide changes (as for the manual).
"""
import argparse
import os
import re
import subprocess
import sys
import time
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import manual_odt as M    # noqa: E402
import nebinfo            # noqa: E402

OUT = os.path.join(ROOT, "docs", "manual", "Nebulae instrument guides.odt")
GROUPS = [("factory", "The factory instruments (Csound, built into the Nebulae)"), ("puredata", "Pure Data"),
          ("user", "Csound"), ("supercollider", "SuperCollider (needs the custom firmware)")]
SOFFICE = r"C:\Program Files\LibreOffice\program\soffice.exe"


def printable(md):
    """The guide as print wants it: a link is its text."""
    return re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", md)


SCREENS = os.path.join(ROOT, "docs", "img", "display")     # tools/display_gallery.py's renders
SCREEN_W = 17.0                                            # cm on the page (the text block is 19)
SCREEN_NOTE = ("## On the companion display\n\nThe knob page, then the quick-reference card (hold Source still for "
               "2 s). The colours are inverted for print: the screen shows light text on a dark background.\n")
IMG_STYLE = ('<style:style style:name="NBimg" style:family="graphic"><style:graphic-properties '
             'style:vertical-pos="top" style:vertical-rel="baseline" fo:padding="0cm" fo:border="none"/>'
             '</style:style><style:style style:name="NBimgpara" style:family="paragraph" '
             'style:parent-style-name="Standard"><style:paragraph-properties fo:text-align="center" '
             'fo:margin-top="0.2cm" fo:margin-bottom="0.3cm" fo:keep-with-next="auto"/></style:style>')


def inverted_png(path):
    """A display render, colours inverted for paper, with a thin grey border; PNG bytes and its size."""
    import io
    from PIL import Image, ImageOps
    im = ImageOps.invert(Image.open(path).convert("RGB"))
    framed = Image.new("RGB", (im.width + 4, im.height + 4), (150, 150, 150))
    framed.paste(im, (2, 2))
    buf = io.BytesIO()
    framed.quantize(colors=64, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(buf, "PNG",
                                                                                                optimize=True)
    return buf.getvalue(), framed.size


def screens_xml(key, pictures):
    """Two full-width frames (the knob page, the card) for one instrument; the pictures go into `pictures`."""
    out = []
    for kind in ("knobs", "card"):
        src = os.path.join(SCREENS, "%s_%s.png" % (key, kind))
        if not os.path.isfile(src):
            sys.exit("no render %s: run python tools/display_gallery.py first" % src)
        data, (w, h) = inverted_png(src)
        name = "Pictures/%s_%s.png" % (key, kind)
        pictures[name] = data
        out.append('<text:p text:style-name="NBimgpara"><draw:frame draw:style-name="NBimg" draw:name="%s_%s" '
                   'text:anchor-type="as-char" svg:width="%.2fcm" svg:height="%.2fcm" draw:z-index="0">'
                   '<draw:image xlink:href="%s" xlink:type="simple" xlink:show="embed" xlink:actuate="onLoad"/>'
                   '</draw:frame></text:p>' % (key, kind, SCREEN_W, SCREEN_W * h / w, name))
    return "".join(out)


def front_matter(groups, screens=True):
    lines = ["# Nebulae instruments", "",
             "A user guide to every instrument, one to a section, each starting on a new page. Each guide has the "
             "instrument's panel map, its controls, the buttons, the alt layer (hold Source) and a quick start%s." %
             (", and ends with its two companion-display screens (inverted for print)" if screens else ""),
             "", "Built %s from the guides in the NebulaePD repository (`tools/instruments_odt.py`)." %
             time.strftime("%d %B %Y").lstrip("0"), ""]
    for title, items in groups:
        lines += ["## %s" % title, ""]
        for key, nick, tag in items:
            lines.append("- **%s**%s%s" % (key, (" (%s)" % nick) if nick and nick != key.upper() else "",
                                           (": " + tag) if tag else ""))
        lines.append("")
    return "\n".join(lines)


def build(src=M.SRC, out=OUT, screens=True):
    tags, nicks = nebinfo.taglines(), nebinfo.nicknames()
    by_bank = {}
    for key, engine, bank, guide, aliases in nebinfo.INSTRUMENTS:
        tag = tags.get(re.sub(r"[^a-z0-9]", "", key.lower()), "")
        by_bank.setdefault(bank, []).append((key, guide, nicks.get(key, ""), tag))
    groups = [(title, [(k, n, t) for k, g, n, t in by_bank.get(bank, [])]) for bank, title in GROUPS]
    b = M.Builder()
    body = b.convert(front_matter(groups, screens))
    count = 0
    pictures = {}
    for bank, title in GROUPS:
        for key, guide, nick, tag in by_bank.get(bank, []):
            text = open(os.path.join(ROOT, guide), encoding="utf8").read()
            body += b.convert(printable(text))
            if screens:                                  # its own page: heading, note, the two screens
                body += re.sub(r'text:style-name="P6"', 'text:style-name="NBH2page"', b.convert(SCREEN_NOTE), 1)
                body += screens_xml(key, pictures)
            count += 1
    zin = zipfile.ZipFile(src)
    content = M.strip_generated(zin.read("content.xml").decode("utf8"))   # its old NB* styles would win over ours
    m = re.search(r"<office:text[^>]*>(\s*<text:sequence-decls>.*?</text:sequence-decls>)?", content, re.S)
    end = content.rindex("</office:text>")
    content = content[:m.end()] + body + content[end:]            # the owner's styles, none of their text
    a = content.index("</office:automatic-styles>")
    h2 = re.search(r'<style:style style:name="P6".*?</style:style>', content, re.S).group(0)
    h2page = h2.replace('"P6"', '"NBH2page"').replace("<style:paragraph-properties ",
                                                      '<style:paragraph-properties fo:break-before="page" ', 1)
    content = content[:a] + M.STYLES + IMG_STYLE + h2page + "".join(b.styles) + content[a:]
    os.makedirs(os.path.dirname(out), exist_ok=True)
    tmp = out + ".new"
    with zipfile.ZipFile(tmp, "w") as z:
        for info in zin.infolist():                      # mimetype first and stored, as ODF requires
            if info.filename.startswith("Thumbnails/"):
                continue                                 # the owner's first page: not this document's
            data = content.encode("utf8") if info.filename == "content.xml" else zin.read(info.filename)
            if info.filename == "META-INF/manifest.xml":
                data = re.sub(rb'\s*<manifest:file-entry[^>]*manifest:full-path="Thumbnails/[^"]*"[^>]*/>', b"", data)
                entries = "".join(' <manifest:file-entry manifest:full-path="%s" manifest:media-type="image/png"/>\n'
                                  % n for n in sorted(pictures))
                data = data.replace(b"</manifest:manifest>", entries.encode("utf8") + b"</manifest:manifest>")
            z.writestr(info, data, zipfile.ZIP_STORED if info.filename == "mimetype" else zipfile.ZIP_DEFLATED)
        for name in sorted(pictures):                    # PNGs are compressed already
            z.writestr(name, pictures[name], zipfile.ZIP_STORED)
    try:
        os.replace(tmp, out)
    except PermissionError:
        os.remove(tmp)
        sys.exit("%s is open (LibreOffice holds it): close it, then run this again." % out)
    return count


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", action="store_true", help="also export the PDF (LibreOffice, headless)")
    ap.add_argument("--no-screens", action="store_true", help="leave out the display screens")
    a = ap.parse_args()
    n = build(screens=not a.no_screens)
    print("%d instrument guides -> %s" % (n, os.path.relpath(OUT, ROOT)))
    if a.pdf:
        subprocess.check_call([SOFFICE, "--headless", "--convert-to", "pdf", "--outdir", os.path.dirname(OUT), OUT],
                              stdout=subprocess.DEVNULL)
        print("PDF -> %s" % os.path.relpath(os.path.splitext(OUT)[0] + ".pdf", ROOT))


if __name__ == "__main__":
    main()
