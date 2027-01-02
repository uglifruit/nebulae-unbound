#!/usr/bin/env python3
"""Each SuperCollider patch's alt starting values, in its // nebconfig chunk, so the firmware (and the companion
display) start the alt knobs where the patch does.

  python tools/sc_altdefaults.py            write them (only lines that change; creates the chunk if missing)
  python tools/sc_altdefaults.py --check    exit 1 if any patch's chunk and its own defaults disagree

Why (the owner, 2027-01-02: "the screen reports the starting position of the ALT knobs to be 0, but they definitely
aren't"): at each load the firmware puts every alt knob at its default and holds it there until the knob picks it up
(controlhandler.restoreAltToDefault), and the display shows that held value. The defaults are
Code/config/defaultnebsettings.txt (0 for every alt pot) unless the instrument's config chunk names one
(`size_alt,0.5`, settings.populateDefaultDict). Csound instruments always did; no SC patch did, so every SC alt knob
showed 0 while the patch played its own default. scconfig.py reads the same chunk from a .scd, so the same lines
work there: `// start_alt,0.5`. Source + Pitch click (the alt reset) puts the firmware's values back to these too.

Where the defaults come from: the patch's own source, whatever its style, as long as each alt name is given one
number: a SynthDef argument (`start_alt = 0.5`), a ~ctl table (`\\start_alt -> 0.7`) or an ~xxAltDefaults event
(`start_alt: 0.5`). Only values other than 0 are written (0 is the firmware's own default). Exceptions:
  31_sc_weather  alt Start / Size / Density / Overlap are the four layer levels, which follow the scene; the chunk
                 gives the first scene's (WIND, from ~wxScenes[0]); window / blend / pitch come from ~wxAltMap.
  10_sc_snap     alt Window = fine tune, noon = in tune (~snapTuneOf centres on v - 0.5): window 0.5.
alt Speed (the input gain) is never written: the firmware keeps its own.
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEYS = ("start_alt", "size_alt", "density_alt", "overlap_alt", "window_alt", "blend_alt", "pitch_alt")
ASSIGN = re.compile(r"\b(" + "|".join(KEYS) + r")[ \t]*(?:=|->|:)[ \t]*(-?[0-9][0-9.]*)")
CHUNK_ALT = re.compile(r"^//[ \t]*(" + "|".join(KEYS) + r")[ \t]*,")
SKIP = ("01_sctest.scd", "10_sc_snapcheck.scd", "14_display.scd")       # not instruments


def num(s):
    v = float(s)
    return int(v) if v == int(v) else v


def weather(text):
    out = {}
    for k, v in re.findall(r"\b(window_alt|blend_alt|pitch_alt):[ \t]*\[\\\w+,[ \t]*(-?[0-9.]+)\]", text):
        out[k] = num(v)
    m = re.search(r"~wxScenes = \[\s*\(name: \"\w+\", mix: \[([^\]]*)\]", text)
    if not m or len(out) != 3:
        raise ValueError("31_sc_weather: ~wxScenes[0] or ~wxAltMap not found")
    mix = [num(x.strip()) for x in m.group(1).split(",")]
    for k, v in zip(("start_alt", "size_alt", "density_alt", "overlap_alt"), mix):
        out[k] = v
    return out


def defaults(path):
    """{key: value} of the patch's own alt defaults (every alt it names)."""
    text = open(path, encoding="utf-8").read()
    if os.path.basename(path) == "31_sc_weather.scd":
        return weather(text)
    if os.path.basename(path) == "10_sc_snap.scd":
        if "~snapTuneOf = { |v| var d = v - 0.5;" not in text:
            raise ValueError("10_sc_snap: ~snapTuneOf no longer centres on 0.5: check its alt Window default")
        return {"window_alt": 0.5}
    found = {}
    for k, v in ASSIGN.findall(text):
        found.setdefault(k, set()).add(num(v))
    bad = {k: sorted(v) for k, v in found.items() if len(v) > 1}
    if bad:
        raise ValueError("%s: more than one default for %s" % (os.path.basename(path), bad))
    return {k: v.pop() for k, v in found.items()}


def lines_for(d):
    return ["// %s,%s\n" % (k, d[k]) for k in KEYS if d.get(k, 0) != 0]


def rewrite(text, want):
    """The patch text with its chunk's alt lines replaced by want (the chunk made at the top when there is none)."""
    lines = text.splitlines(True)
    nl = "\r\n" if lines and lines[0].endswith("\r\n") else "\n"
    want = [w.replace("\n", nl) for w in want]
    try:
        b = next(i for i, ln in enumerate(lines[:120]) if ln.strip() == "// nebconfigbegin")
    except StopIteration:
        if not want:
            return text
        return "".join(["// nebconfigbegin" + nl] + want + ["// nebconfigend" + nl] + lines)
    e = next(i for i in range(b + 1, len(lines)) if lines[i].strip() == "// nebconfigend")
    body = [ln for ln in lines[b + 1:e] if not CHUNK_ALT.match(ln.strip())]
    return "".join(lines[:b + 1] + body + want + lines[e:])


def chunk_alts(text):
    lines = text.splitlines()
    out = {}
    inside = False
    for ln in lines[:120]:
        s = ln.strip()
        if s == "// nebconfigbegin":
            inside = True
        elif s == "// nebconfigend":
            break
        elif inside:
            m = CHUNK_ALT.match(s)
            if m:
                out[m.group(1)] = num(s.split(",")[1])
    return out


def main():
    check = "--check" in sys.argv
    bad = 0
    for path in sorted(glob.glob(os.path.join(ROOT, "sc", "[0-9]*.scd"))):
        name = os.path.basename(path)
        if name in SKIP:
            continue
        d = defaults(path)
        want = {k: v for k, v in d.items() if v != 0}
        text = open(path, encoding="utf-8", newline="").read()
        have = chunk_alts(text)
        shown = ", ".join("%s %s" % (k[:-4], want[k]) for k in KEYS if k in want) or "all 0"
        if have == want:
            print("  ok   %-26s %s" % (name, shown))
            continue
        if check:
            bad += 1
            print("  FAIL %-26s chunk %s, patch %s" % (name, have, want))
            continue
        open(path, "w", encoding="utf-8", newline="").write(rewrite(text, lines_for(d)))
        print("  set  %-26s %s" % (name, shown))
    if check:
        print("%d disagree" % bad)
        sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
