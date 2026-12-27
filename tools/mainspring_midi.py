#!/usr/bin/env python3
"""MIDI files for sc/21_sc_mainspring: a tiny Standard MIDI File writer, the demo files and the test files.

  python tools/mainspring_midi.py [out_dir]     # the demo files -> sc/midi/ (or out_dir)

Demo files (our own, MIT like the rest):
  01_waltz.mid     an original music-box waltz in C, 16 bars of 3/4 (type 1: a tempo track with a ritardando into
                   the last two bars, the melody, the bass and chords on beats 2 and 3)
  02_chorale.mid   eleven slow block chords of four or five notes (type 0), for the rake (Size)
The writer: smf(fmt, division, tracks) where a track is a list of (tick, bytes) at absolute ticks; note() and
tempo() make the events; running=True writes running status.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def vlq(n):
    out = [n & 127]
    n >>= 7
    while n:
        out.insert(0, (n & 127) | 128)
        n >>= 7
    return bytes(out)


def track(events, running=False, end=None):
    """events: [(tick, bytes)] at absolute ticks (any order, stable) -> an MTrk chunk ending with end-of-track."""
    evs = sorted(events, key=lambda e: e[0])
    last_tick = evs[-1][0] if evs else 0
    end = last_tick if end is None else max(end, last_tick)
    data, t, status = b"", 0, None
    for tick, ev in evs:
        data += vlq(tick - t)
        t = tick
        if running and ev[0] < 0xF0 and ev[0] == status:
            data += ev[1:]
        else:
            data += ev
            status = ev[0] if ev[0] < 0xF0 else status
    data += vlq(end - t) + b"\xff\x2f\x00"
    return b"MTrk" + len(data).to_bytes(4, "big") + data


def smf(fmt, division, tracks, extra_chunks=b""):
    head = b"MThd" + (6).to_bytes(4, "big") + fmt.to_bytes(2, "big") + len(tracks).to_bytes(2, "big")
    head += division.to_bytes(2, "big")
    return head + extra_chunks + b"".join(tracks)


def note(tick, n, v, dur, ch=0, off_as_zero=True):
    """A note-on and its note-off (a note-on at velocity 0, or a real note-off)."""
    on = (tick, bytes([0x90 | ch, n, v]))
    off = (tick + dur, bytes([0x90 | ch, n, 0]) if off_as_zero else bytes([0x80 | ch, n, 64]))
    return [on, off]


def tempo(tick, bpm):
    us = int(round(60_000_000 / bpm))
    return (tick, b"\xff\x51\x03" + us.to_bytes(3, "big"))


def text(tick, s, kind=0x03):
    b = s.encode()
    return (tick, bytes([0xFF, kind]) + vlq(len(b)) + b)


# ---- the demo files ---------------------------------------------------------------------------------------------------
PPQ = 480
CHORDS = {   # bass, the chord on beats 2 and 3 (and the F|G bar: F's bass, G's chord)
    "C": (48, [64, 67, 72]), "Am": (45, [64, 69, 72]), "F": (41, [65, 69, 72]), "G7": (43, [65, 67, 71]),
    "Em": (40, [64, 67, 71]), "F|G": (41, [62, 67, 71]), "Dm": (50, [65, 69, 74]), "G": (43, [62, 67, 71]),
    "C/E": (52, [64, 67, 72]),
}
WALTZ = [   # (chord, melody [(note, beats)])
    ("C", [(76, 2), (79, 1)]), ("Am", [(81, 1.5), (79, 0.5), (76, 1)]), ("F", [(77, 1), (81, 1), (84, 1)]),
    ("G7", [(83, 2), (79, 1)]), ("C", [(84, 1), (83, 0.5), (81, 0.5), (79, 1)]), ("Em", [(79, 1.5), (76, 0.5), (71, 1)]),
    ("F|G", [(81, 1), (77, 0.5), (74, 0.5), (71, 1)]), ("C", [(72, 3)]), ("Am", [(76, 1), (81, 1), (84, 1)]),
    ("Dm", [(86, 1.5), (84, 0.5), (81, 1)]), ("G", [(83, 1), (86, 1), (83, 1)]), ("C/E", [(84, 2), (79, 1)]),
    ("F", [(81, 1), (84, 1), (89, 1)]), ("G7", [(88, 1), (86, 1), (83, 1)]), ("C", [(84, 1), (79, 1), (76, 1)]),
    ("C", [(84, 3)]),
]


def waltz():
    bar = 3 * PPQ
    tempo_trk = [text(0, "Mainspring waltz", 0x03), tempo(0, 132), tempo(14 * bar, 112), tempo(15 * bar, 88)]
    mel, acc = [], []
    for b, (ch, line) in enumerate(WALTZ):
        t = b * bar
        for n, beats in line:
            d = int(beats * PPQ)
            mel += note(t, n + 12, 100, d)
            t += d
        bass, chord = CHORDS[ch]
        acc += note(b * bar, bass + 12, 84, PPQ)
        if b == len(WALTZ) - 1:                            # the last bar: one full chord, then a rolled arpeggio
            for n in chord:
                acc += note(b * bar, n + 12, 70, bar)
            for k, n in enumerate([72, 76, 79, 84]):
                acc += note(b * bar + PPQ + k * PPQ // 2, n + 12, 64, PPQ)
        else:
            for beat in (1, 2):
                for n in chord:
                    acc += note(b * bar + beat * PPQ, n + 12, 66 if beat == 1 else 58, PPQ // 2)
    return smf(1, PPQ, [track(tempo_trk, end=len(WALTZ) * bar), track(mel, running=True),
                        track(acc, running=True)])


CHORALE = [[48, 55, 64, 72], [45, 57, 64, 72, 76], [41, 57, 65, 69, 77], [42, 57, 62, 72, 74], [43, 55, 62, 71, 79],
           [40, 55, 64, 71, 76], [45, 57, 64, 69, 72], [38, 57, 65, 72, 74], [43, 55, 65, 72, 74],
           [43, 55, 65, 71, 74], [36, 55, 64, 72, 79]]


def chorale():
    evs = [tempo(0, 72), text(0, "Mainspring chorale", 0x03)]
    for k, chord in enumerate(CHORALE):
        dur = 4 * PPQ if k == len(CHORALE) - 1 else 2 * PPQ
        for n in chord:
            evs += note(k * 2 * PPQ, n + 12, 88 if k % 2 == 0 else 74, dur)
    return smf(0, PPQ, [track(evs, running=True)])


def write_demos(out):
    os.makedirs(out, exist_ok=True)
    for name, data in [("01_waltz.mid", waltz()), ("02_chorale.mid", chorale())]:
        with open(os.path.join(out, name), "wb") as f:
            f.write(data)
        print("wrote", os.path.join(out, name), len(data), "bytes")


if __name__ == "__main__":
    write_demos(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "sc", "midi"))
