#!/usr/bin/env python3
"""Turn a folder of Philharmonia Orchestra samples (e.g. clarinet_A3_15_forte_normal.mp3) into an instrument for
sc_multisample (sc/19_sc_multisample.scd): samples/<instrument>/<note>_v<layer>.wav, ready to copy to the stick.

  python tools/ms_convert.py C:/Users/you/Downloads/Woodwind clarinet --length 15
  python tools/ms_convert.py C:/Users/you/Downloads/Woodwind clarinet_short --length 025

  --length       the Philharmonia length to use: 025, 05, 1, 15 (seconds x10), long, very-long
  --style        the playing style (default normal)
  --out          the folder that gets samples/<instrument>/ (default firmware/dist/samples_demo, not in git)

Each note's dynamics become its velocity layers, softest first (pianissimo, piano, mezzo-piano, mezzo-forte, forte,
fortissimo: whichever it has), so v1 = the softest. The files are decoded (miniaudio, no ffmpeg needed), made mono
at 48 kHz (the module's rate), trimmed to start at the attack (2 ms before the first sample within 40 dB of the
peak; 1 ms fade-in), the tail cut 60 dB down with a 10 ms fade, and levelled: the dynamics' level differences are
halved (pp still softer than ff, the player's velocity does the rest). Note names: As3 = A#3, C4 = middle C (the
player's naming too).

Every file's pitch is measured (the strongest FFT peak within 1.5 semitones of its name), because the names aren't
always right: in the clarinet set every fortissimo from C#5 up plays a semitone BELOW its name (D5 ff is a C#5,
confirmed with a harmonic product spectrum; the forte files are right). So a file 70-130 cents off is filed under
the note it plays, and what's left (the players' own tuning: +5..+15 cents mostly, up to 60 at the top) is tuned out
by resampling, so every sample is at its note within a few cents. Where two files land on the same note and
dynamic, the one whose name was right wins. The report lists every relabel and the biggest corrections.

The samples aren't the repository's to share (Philharmonia's terms: free to use in music, not to pass on as a
library), so the output goes to firmware/dist/ (gitignored) and to the stick, never into git.
"""
import argparse
import os
import re
import sys
import wave

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 48000
DYN = ["pianissimo", "piano", "mezzo-piano", "mezzo-forte", "forte", "fortissimo"]
NAME_RE = re.compile(r"^(?P<inst>[a-z-]+)_(?P<note>[A-G]s?-?\d)_(?P<len>[a-z0-9-]+)_(?P<dyn>[a-z-]+)_(?P<style>[a-z-]+)"
                     r"\.mp3$", re.I)
PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def midi(note):
    """Philharmonia's note name (As3 = A#3) -> MIDI number, C4 = 60."""
    m = re.match(r"^([A-G])(s?)(-?\d)$", note)
    return (int(m.group(3)) + 1) * 12 + PC[m.group(1)] + (1 if m.group(2) else 0)


def name_of(m):
    """MIDI number -> Philharmonia-style name (61 -> Cs4)."""
    return ["C", "Cs", "D", "Ds", "E", "F", "Fs", "G", "Gs", "A", "As", "B"][m % 12] + str(m // 12 - 1)


def ours(note):
    """Philharmonia's name -> the player's (As3 -> A#3)."""
    return note.replace("s", "#")


def decode(path):
    import miniaudio
    d = miniaudio.decode_file(path, output_format=miniaudio.SampleFormat.FLOAT32, nchannels=1, sample_rate=SR)
    return np.frombuffer(d.samples, dtype=np.float32).astype(np.float64)


def trim(x):
    pk = float(np.abs(x).max())
    if pk <= 0:
        return x
    loud = np.flatnonzero(np.abs(x) > pk * 0.01)                  # within 40 dB of the peak
    a = max(0, int(loud[0]) - int(0.002 * SR))
    env = np.convolve(np.abs(x), np.ones(480) / 480, mode="same")
    tail = np.flatnonzero(env > pk * 0.001)                       # 60 dB down
    b = min(len(x), int(tail[-1]) + int(0.01 * SR)) if len(tail) else len(x)
    y = x[a:b].copy()
    fi, fo = int(0.001 * SR), int(0.01 * SR)
    y[:fi] *= np.linspace(0, 1, fi)
    y[-fo:] *= np.linspace(1, 0, fo)
    return y


def f0(x, guess):
    """The fundamental near `guess` Hz: the strongest FFT peak within a semitone and a half of it, parabolic."""
    s = x[int(0.15 * SR):int(0.15 * SR) + 16384] if len(x) > int(0.15 * SR) + 16384 else x
    s = s * np.hanning(len(s))
    n = 1 << 18
    sp = np.abs(np.fft.rfft(s, n))
    lo, hi = int(guess / 1.09 * n / SR), int(guess * 1.09 * n / SR)
    k = lo + int(np.argmax(sp[lo:hi]))
    a, b, c = sp[k - 1], sp[k], sp[k + 1]
    k = k + 0.5 * (a - c) / (a - 2 * b + c)
    return k * SR / n


def retune(x, cents):
    """x played `cents` higher (linear interpolation: the corrections are under a semitone)."""
    p = 2 ** (cents / 1200)
    t = np.arange(0, len(x) - 1, p)
    return np.interp(t, np.arange(len(x)), x)


def write_wav(path, x):
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def convert(src, name, length="15", style="normal", out=None):
    out = os.path.join(out or os.path.join(ROOT, "firmware", "dist", "samples_demo"), "samples", name)
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if f.lower().endswith(".wav"):
            os.remove(os.path.join(out, f))
    notes = {}
    for f in sorted(os.listdir(src)):
        m = NAME_RE.match(f)
        if m and m.group("len") == length and m.group("style") == style and m.group("dyn") in DYN:
            notes.setdefault(m.group("note"), {})[m.group("dyn")] = os.path.join(src, f)
    if not notes:
        sys.exit("no %s_%s files in %s" % (length, style, src))
    # measure every file; file it under the note it plays; tune out the rest
    placed, moved, tuned = {}, [], []
    for note in notes:
        for d, path in notes[note].items():
            x = trim(decode(path))
            hz = 440 * 2 ** ((midi(note) - 69) / 12)
            cents = 1200 * np.log2(f0(x, hz) / hz)
            shift = int(np.sign(cents)) if 70 < abs(cents) < 130 else 0
            rest = cents - 100 * shift
            if abs(rest) > 65:
                print("  skipped %s %s: %.0f cents from any note" % (note, d, cents))
                continue
            key = (midi(note) + shift, d)
            if key in placed and placed[key][2] == 0:
                continue                                          # a correctly named file is there already
            if shift:
                moved.append("%s %s -> %s" % (note, d, ours(name_of(midi(note) + shift))))
            if abs(rest) > 3:
                x = retune(x, -rest)
                tuned.append(abs(rest))
            placed[key] = (x, path, shift)
    by_note = {}
    for (m, d), v in placed.items():
        by_note.setdefault(m, {})[d] = v[0]
    written, total = 0, 0.0
    for m in sorted(by_note):
        dyns = [d for d in DYN if d in by_note[m]]
        sigs = [by_note[m][d] for d in dyns]
        peaks = [float(np.abs(x).max()) for x in sigs]
        top = max(peaks)
        for k, (x, pk) in enumerate(zip(sigs, peaks)):
            y = x * (0.708 * np.sqrt(pk / top) / pk)                # half the dynamics' level difference
            write_wav(os.path.join(out, "%s_v%d.wav" % (ours(name_of(m)), k + 1)), y)
            written += 1
            total += len(y) / SR
    print("%s: %d notes, %d files (%.0f s of audio, %.1f MB) -> %s" % (
        name, len(by_note), written, total, total * SR * 2 / 1e6, os.path.relpath(out, ROOT)))
    print("  notes %s .. %s; layers per note: %s" % (ours(name_of(min(by_note))), ours(name_of(max(by_note))),
                                                     sorted(set(len(v) for v in by_note.values()))))
    print("  relabelled (a semitone off their names): %d%s" % (len(moved), (": " + ", ".join(moved)) if moved else ""))
    if tuned:
        print("  tuned: %d files, median %.0f cents, largest %.0f" % (len(tuned), float(np.median(tuned)), max(tuned)))
    return written, moved


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("name")
    ap.add_argument("--length", default="15")
    ap.add_argument("--style", default="normal")
    ap.add_argument("--out")
    a = ap.parse_args()
    convert(a.src, a.name, a.length, a.style, a.out)


if __name__ == "__main__":
    main()
