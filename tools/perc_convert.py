#!/usr/bin/env python3
"""Lay the Philharmonia Orchestra's percussion out chromatically for sc_multisample (sc/19_sc_multisample.scd):
each sound on its own semitone from C3 (Pitch's click) upward, so a sequencer's notes pick the instrument.

  python tools/perc_convert.py C:/Users/you/Downloads/Percussion

Three instruments (File steps through them after the clarinets, in this order):
  percussion          single hits: drums low, then skins, wood, shakers, metal, cymbals, horns and whistles
  percussion_fx       long sounds: rolls, gongs, tam-tams, swells, shakers, glissandos, whistles
  percussion_grooves  the played phrases (rhythms, flams, rolls), each at its own speed

Where one sound comes in several dynamics they become that note's velocity layers (v1 the softest, Density picks).
Decoding, trimming and the 48 kHz mono WAVs as tools/ms_convert.py; no tuning (the instruments are unpitched: every
note has its own sample, so each plays at its natural pitch). Levels: each note's loudest layer peaks at -3 dB, its
softer layers keep half their difference. Files longer than 30 s are cut there (the player's limit) with a 2 s fade.
The map is written next to the folders as samples/PERCUSSION_MAP.txt (the player and the firmware skip .txt files).

Philharmonia's samples are free to use in music, not to pass on as a library: the output goes to firmware/dist/
(gitignored) and the stick, never into git.
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ms_convert import ROOT, SR, decode, trim, write_wav  # noqa: E402

DYN = ["pianissimo", "piano", "mezzo-piano", "mezzo-forte", "forte", "fortissimo"]
NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
MAX_S = 30.0

# (label, folder, [file stems, softest first]); the stems are Philharmonia's names without "<inst>__" and ".mp3"
HITS = [
    ("bass drum", "bass drum", ["1_pianissimo_struck-singly", "1_mezzo-piano_struck-singly", "1_fortissimo_struck-singly"]),
    ("bass drum mallet", "bass drum", ["025_mezzo-forte_bass-drum-mallet", "025_forte_bass-drum-mallet"]),
    ("bass drum flam", "bass drum", ["1_mezzo-piano_flam", "1_mezzo-forte_flam"]),
    ("bass drum rute", "bass drum", ["025_mezzo-forte_rute"]),
    ("surdo open", "surdo", ["05_forte_undamped"]),
    ("surdo damped", "surdo", ["05_forte_damped"]),
    ("djundjun", "djundjun", ["05_mezzo-forte_struck-singly"]),
    ("djundjun sticks", "djundjun", ["05_mezzo-forte_medium-sticks"]),
    ("djembe", "djembe", ["05_forte_undamped"]),
    ("tom-tom", "tom-toms", ["05_mezzo-forte_struck-singly"]),
    ("snare drum", "snare drum", ["025_mezzo-forte_with-snares", "025_forte_with-snares", "025_fortissimo_with-snares"]),
    ("whip", "whip", ["025_mezzo-forte_struck-together", "025_forte_struck-together", "025_fortissimo_struck-together"]),
    ("woodblock", "woodblock", ["025_mezzo-forte_struck-singly"]),
    ("castanets", "castanets", ["025_mezzo-forte_struck-singly"]),
    ("agogo bells", "agogo bells", ["025_mezzo-forte_struck-singly"]),
    ("cowbell damped", "cowbell", ["025_mezzo-forte_damped"]),
    ("cowbell open", "cowbell", ["1_mezzo-forte_undamped", "1_forte_undamped"]),
    ("tambourine", "tambourine", ["025_forte_hand", "025_fortissimo_hand"]),
    ("tambourine shake", "tambourine", ["1_mezzo-piano_shaken"]),
    ("guiro tap", "guiro", ["025_mezzo-forte_struck-singly"]),
    ("guiro scrape", "guiro", ["05_mezzo-forte_scraped"]),
    ("washboard", "washboard", ["025_forte_scraped"]),
    ("cabasa", "cabasa", ["025_mezzo-forte_effect"]),
    ("sheep's toenails", "sheeps toenails", ["025_mezzo-forte_shaken"]),
    ("sleigh bells", "sleigh bells", ["05_mezzo-forte_shaken"]),
    ("ratchet", "ratchet", ["025_forte_clean"]),
    ("vibraslap", "vibraslap", ["05_forte_damped"]),
    ("flexatone", "flexatone", ["05_forte_shaken"]),
    ("spring coil", "spring coil", ["05_mezzo-forte_struck-singly"]),
    ("bell tree", "bell tree", ["025_forte_struck-singly"]),
    ("triangle", "triangle", ["long_piano_struck-singly"]),
    ("chinese hand cymbals", "chinese hand cymbals", ["1_mezzo-forte_struck-together", "15_forte_struck-together"]),
    ("clash cymbals", "clash cymbals", ["1_piano_struck-together", "15_fortissimo_struck-together"]),
    ("clash cymbals damped", "clash cymbals", ["05_forte_damped"]),
    ("chinese cymbal", "chinese cymbal", ["05_forte_damped"]),
    ("suspended cymbal", "suspended cymbal", ["05_mezzo-forte_damped"]),
    ("motor horn", "motor horn", ["05_forte_squeezed"]),
    ("squeaker", "squeaker", ["05_forte_squeezed"]),
    ("train whistle", "train whistle", ["025_forte_clean"]),
    ("swanee whistle", "swanee whistle", ["05_forte_effect"]),
]

FX = [
    ("bass drum swell", "bass drum", ["long_crescendo_bass-drum-mallet"]),
    ("snare roll", "snare drum", ["long_mezzo-forte_roll", "long_forte_roll"]),
    ("snare roll swell", "snare drum", ["very-long_cresc-decresc_roll"]),
    ("tam-tam", "tam-tam", ["long_mezzo-piano_undamped"]),
    ("tam-tam damped", "tam-tam", ["long_fortissimo_damped"]),
    ("tam-tam scraped", "tam-tam", ["long_forte_scraped"]),
    ("thai gong", "thai gong", ["Thai-gong__long_forte_undamped", "long_fortissimo_undamped"]),
    ("thai gong damped", "thai gong", ["long_forte_damped"]),
    ("suspended cymbal", "suspended cymbal", ["long_forte_vibe-mallet-undamped"]),
    ("suspended cymbal roll", "suspended cymbal", ["very-long_cresc-decresc_roll"]),
    ("suspended cymbal scrape", "suspended cymbal", ["1_forte_scraped"]),
    ("sizzle cymbal", "sizzle cymbal", ["long_mezzo-piano_sticks"]),
    ("clash cymbals", "clash cymbals", ["long_forte_undamped", "long_fortissimo_struck-together"]),
    ("chinese cymbal roll", "chinese cymbal", ["Chinese-cymbal__1_crescendo_roll"]),
    ("castanets roll", "castanets", ["long_mezzo-forte_roll"]),
    ("ratchet roll", "ratchet", ["long_forte_roll"]),
    ("tambourine shake", "tambourine", ["long_cresc-decresc_shaken"]),
    ("sleigh bells", "sleigh bells", ["long_mezzo-forte_shaken", "long_forte_shaken"]),
    ("sleigh bells long", "sleigh bells", ["very-long_mezzo-forte_shaken"]),
    ("banana shaker", "banana shaker", ["long_forte_shaken"]),
    ("lemon shaker", "lemon shaker", ["long_mezzo-forte_shaken", "long_forte_shaken"]),
    ("strawberry shaker", "strawberry shaker", ["long_forte_shaken"]),
    ("sheep's toenails", "sheeps toenails", ["very-long_mezzo-forte_shaken"]),
    ("bell tree glissando", "bell tree", ["long_mezzo-forte_glissando", "long_forte_glissando"]),
    ("spring coil glissando", "spring coil", ["1_mezzo-forte_glissando", "long_forte_glissando"]),
    ("spring coil ring", "spring coil", ["long_forte_struck-singly"]),
    ("triangle roll", "triangle", ["long_decrescendo_roll"]),
    ("triangle roll long", "triangle", ["very-long_mezzo-forte_roll"]),
    ("wind chimes", "wind chimes", ["long_mezzo-piano_hand"]),
    ("vibraslap ring", "vibraslap", ["very-long_forte_undamped"]),
    ("flexatone", "flexatone", ["very-long_forte_effect"]),
    ("swanee whistle", "swanee whistle", ["1_forte_effect"]),
    ("swanee whistle long", "swanee whistle", ["very-long_forte_effect"]),
    ("train whistle", "train whistle", ["long_forte_clean"]),
    ("cowbell rhythm", "cowbell", ["long_mezzo-forte_rhythm"]),
    ("chinese hand cymbals", "chinese hand cymbals", ["Chinese-hand-cymbals__long_mezzo-forte_rhythm"]),
]

GROOVES = [
    ("bass drum rhythm", "bass drum", ["phrase_mezzo-piano_rhythm"]),
    ("bass drum sticks", "bass drum", ["phrase_mezzo-forte_sticks"]),
    ("bass drum rute", "bass drum", ["phrase_mezzo-piano_rute", "phrase_mezzo-forte_rute", "phrase_forte_rute"]),
    ("bass drum pulse", "bass drum", ["15_pianissimo_rhythm", "15_mezzo-piano_rhythm"]),
    ("surdo", "surdo", ["phrase_forte_rhythm"]),
    ("djundjun", "djundjun", ["phrase_mezzo-forte_rhythm"]),
    ("djundjun short", "djundjun", ["1_mezzo-forte_rhythm"]),
    ("djembe", "djembe", ["phrase_mezzo-forte_rhythm", "phrase_fortissimo_rhythm"]),
    ("tenor drum", "tenor drum", ["phrase_forte_undamped"]),
    ("tenor drum damped", "tenor drum", ["phrase_forte_damped"]),
    ("tom-toms", "tom-toms", ["phrase_forte_medium-sticks"]),
    ("snare rhythm", "snare drum", ["phrase_mezzo-forte_rhythm"]),
    ("snare no snares", "snare drum", ["phrase_mezzo-forte_without-snares"]),
    ("snare swell", "snare drum", ["phrase_cresc-decresc_rhythm"]),
    ("snare flams", "snare drum", ["phrase_crescendo_flam"]),
    ("snare roll fade", "snare drum", ["phrase_decrescendo_roll"]),
    ("snare march", "snare drum", ["long_mezzo-forte_rhythm"]),
    ("woodblock", "woodblock", ["phrase_mezzo-piano_rhythm"]),
    ("castanets", "castanets", ["phrase_forte_rhythm"]),
    ("castanets roll", "castanets", ["phrase_mezzo-forte_roll"]),
    ("agogo bells", "agogo bells", ["phrase_mezzo-forte_rhythm"]),
    ("tambourine", "tambourine", ["phrase_mezzo-forte_hand", "phrase_forte_hand"]),
    ("tambourine up", "tambourine", ["phrase_crescendo_hand"]),
    ("tambourine down", "tambourine", ["phrase_decrescendo_hand"]),
    ("tambourine body", "tambourine", ["phrase_mezzo-forte_body"]),
    ("tambourine shake", "tambourine", ["phrase_mezzo-piano_shaken"]),
    ("guiro", "guiro", ["phrase_mezzo-forte_scraped"]),
    ("washboard", "washboard", ["phrase_forte_scraped"]),
    ("cabasa", "cabasa", ["phrase_mezzo-forte_effect"]),
    ("banana shaker", "banana shaker", ["phrase_mezzo-forte_rhythm"]),
    ("lemon shaker", "lemon shaker", ["phrase_mezzo-forte_rhythm"]),
    ("strawberry shaker", "strawberry shaker", ["phrase_mezzo-forte_rhythm"]),
    ("triangle", "triangle", ["phrase_mezzo-piano_rhythm"]),
    ("triangle damped", "triangle", ["phrase_mezzo-piano_damped"]),
    ("chinese hand cymbals", "chinese hand cymbals", ["very-long_mezzo-forte_rhythm"]),
    ("tam-tam rimshots", "tam-tam", ["phrase_mezzo-piano_rimshot"]),
    ("whip", "whip", ["phrase_forte_struck-together"]),
]

SETS = [("percussion", "single hits", HITS), ("percussion_fx", "long sounds", FX),
        ("percussion_grooves", "played phrases", GROOVES)]


def note_name(m):
    return NAMES[m % 12] + str(m // 12 - 1)


def find(src, folder, stem):
    """A Philharmonia file: <folder>/<inst>__<stem>.mp3, the instrument prefix in either case (or given in stem)."""
    d = os.path.join(src, folder)
    for f in os.listdir(d):
        if not f.lower().endswith(".mp3"):
            continue
        base = f[:-4]
        if base == stem or base.split("__", 1)[-1] == stem:
            return os.path.join(d, f)
    sys.exit("missing: %s/*__%s.mp3" % (folder, stem))


def cap(x):
    n = int(MAX_S * SR)
    if len(x) <= n:
        return x
    y = x[:n].copy()
    f = int(2 * SR)
    y[-f:] *= np.linspace(1, 0, f)
    return y


def build(src, out_root, name, sounds, first=48):
    out = os.path.join(out_root, "samples", name)
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if f.lower().endswith(".wav"):
            os.remove(os.path.join(out, f))
    rows, total, files = [], 0.0, 0
    for i, (label, folder, stems) in enumerate(sounds):
        m = first + i
        sigs = [cap(trim(decode(find(src, folder, s)))) for s in stems]
        peaks = [float(np.abs(x).max()) for x in sigs]
        top = max(peaks)
        tag = label.replace("'", "").replace(" ", "-")
        for k, (x, pk) in enumerate(zip(sigs, peaks)):
            y = x * (0.708 * np.sqrt(pk / top) / pk)
            layer = "_v%d" % (k + 1) if len(sigs) > 1 else ""
            write_wav(os.path.join(out, "%s_%s%s.wav" % (note_name(m), tag, layer)), y)
            total += len(y) / SR
            files += 1
        secs = max(len(x) for x in sigs) / SR
        rows.append((note_name(m), label, len(sigs), secs))
    print("%s: %d notes (%s .. %s), %d files, %.0f s of audio (%.1f MB)" % (
        name, len(rows), rows[0][0], rows[-1][0], files, total, total * SR * 2 / 1e6))
    return rows


def write_map(out_root, tables):
    lines = ["Philharmonia percussion for sc_multisample: one sound per semitone, C3 = Pitch's click.",
             "Speed between its clicks (no octave shift). Density = velocity: picks the layer where a sound has",
             "several (shown as 'layers'). Notes outside each range play the end sound pitched.",
             "Turn Size up for one-shot hits: a short gate otherwise cuts the sound when it ends.", ""]
    for name, what, rows in tables:
        lines.append("%s (%s)" % (name, what))
        for note, label, layers, secs in rows:
            extra = ("  %d layers" % layers) if layers > 1 else ""
            lines.append("  %-4s %-26s %5.1f s%s" % (note, label, secs, extra))
        lines.append("")
    path = os.path.join(out_root, "samples", "PERCUSSION_MAP.txt")
    with open(path, "w", newline="\r\n") as f:
        f.write("\n".join(lines))
    print("map -> %s" % os.path.relpath(path, ROOT))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("--out", default=os.path.join(ROOT, "firmware", "dist", "samples_demo"))
    a = ap.parse_args()
    tables = [(name, what, build(a.src, a.out, name, sounds)) for name, what, sounds in SETS]
    write_map(a.out, tables)


if __name__ == "__main__":
    main()
