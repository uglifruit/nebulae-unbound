#!/usr/bin/env python3
"""A printable user guide to the instruments alone (not the Nebulae, the firmware or the display): every
instrument's guide, one after another, each from a new page, with a contents list at the front.

  python tools/instruments_odt.py        # -> docs/manual/Nebulae instrument guides.odt (+ the PDF with --pdf)
  python tools/instruments_odt.py --pdf  # also export the PDF with LibreOffice (soffice, headless)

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


def front_matter(groups):
    lines = ["# Nebulae instruments", "",
             "A user guide to every instrument, one to a section, each starting on a new page. Each guide has the "
             "instrument's panel map, its controls, the buttons, the alt layer (hold Source) and a quick start.",
             "", "Built %s from the guides in the NebulaePD repository (`tools/instruments_odt.py`)." %
             time.strftime("%d %B %Y").lstrip("0"), ""]
    for title, items in groups:
        lines += ["## %s" % title, ""]
        for key, nick, tag in items:
            lines.append("- **%s**%s%s" % (key, (" (%s)" % nick) if nick and nick != key.upper() else "",
                                           (": " + tag) if tag else ""))
        lines.append("")
    return "\n".join(lines)


def build(src=M.SRC, out=OUT):
    tags, nicks = nebinfo.taglines(), nebinfo.nicknames()
    by_bank = {}
    for key, engine, bank, guide, aliases in nebinfo.INSTRUMENTS:
        tag = tags.get(re.sub(r"[^a-z0-9]", "", key.lower()), "")
        by_bank.setdefault(bank, []).append((key, guide, nicks.get(key, ""), tag))
    groups = [(title, [(k, n, t) for k, g, n, t in by_bank.get(bank, [])]) for bank, title in GROUPS]
    b = M.Builder()
    body = b.convert(front_matter(groups))
    count = 0
    for bank, title in GROUPS:
        for key, guide, nick, tag in by_bank.get(bank, []):
            text = open(os.path.join(ROOT, guide), encoding="utf8").read()
            body += b.convert(printable(text))
            count += 1
    zin = zipfile.ZipFile(src)
    content = zin.read("content.xml").decode("utf8")
    m = re.search(r"<office:text[^>]*>(\s*<text:sequence-decls>.*?</text:sequence-decls>)?", content, re.S)
    end = content.rindex("</office:text>")
    content = content[:m.end()] + body + content[end:]            # the owner's styles, none of their text
    a = content.index("</office:automatic-styles>")
    content = content[:a] + M.STYLES + "".join(b.styles) + content[a:]
    os.makedirs(os.path.dirname(out), exist_ok=True)
    tmp = out + ".new"
    with zipfile.ZipFile(tmp, "w") as z:
        for info in zin.infolist():                      # mimetype first and stored, as ODF requires
            if info.filename.startswith("Thumbnails/"):
                continue                                 # the owner's first page: not this document's
            data = content.encode("utf8") if info.filename == "content.xml" else zin.read(info.filename)
            if info.filename == "META-INF/manifest.xml":
                data = re.sub(rb'\s*<manifest:file-entry[^>]*manifest:full-path="Thumbnails/[^"]*"[^>]*/>', b"", data)
            z.writestr(info, data, zipfile.ZIP_STORED if info.filename == "mimetype" else zipfile.ZIP_DEFLATED)
    try:
        os.replace(tmp, out)
    except PermissionError:
        os.remove(tmp)
        sys.exit("%s is open (LibreOffice holds it): close it, then run this again." % out)
    return count


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", action="store_true", help="also export the PDF (LibreOffice, headless)")
    a = ap.parse_args()
    n = build()
    print("%d instrument guides -> %s" % (n, os.path.relpath(OUT, ROOT)))
    if a.pdf:
        subprocess.check_call([SOFFICE, "--headless", "--convert-to", "pdf", "--outdir", os.path.dirname(OUT), OUT],
                              stdout=subprocess.DEVNULL)
        print("PDF -> %s" % os.path.relpath(os.path.splitext(OUT)[0] + ".pdf", ROOT))


if __name__ == "__main__":
    main()
