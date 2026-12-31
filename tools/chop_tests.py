#!/usr/bin/env python3
"""Offline tests of 09_chop, the clocked tape chopper (Pd batch runs + log/WAV checks). Run from the repo root:

  python tools/chop_tests.py [scenario ...]        (no arguments = all)

Test audio: a stereo log chirp (left 100 -> 800 Hz over the file, right a fifth up at half level), so any sample of
the output can be compared with the file. Pd's test prints ("st:", "sw:", "ev:") carry the logical time in ms; the
recorded WAV starts at logical 300 ms (DSP comes on then). Renders and logs go to firmware/dist/chop_sim/<scenario>/.

Scenarios
  notempo   a 4 s WAV, no clock: 16 beats = 250 ms beats; mangle 0 = the file itself, looping every 4 bars
  clock     external clock 400 ms, a 3.3 s WAV: the tape runs at its own speed and loops mid-bar
  divs      Speed's nine zones: N steps per bar at the right times; swing on 16, not on 6
  source    Source mid-beat: the next beat is step 1 and the tape starts again; 10 ms after a beat: re-fired
  mangle    Start 0.25: a quarter of the hits jump 1-2 slices; Start 1: all jump, up to half the tape; Freeze holds
  fx        reverse, ratchet, transpose, pitch jumps (alt Size), gate, density, stutter (alt Blend); no clicks
  blend     WAV: Blend 0 = the straight tape (the file), Blend 0.5 = wet and dry in phase
  gaps      Blend full: nothing loaded = the input; dropped slices / gated tails = the file; alt Pitch = silent
  grab      Record on a 500 ms clock grabs the next bar, which then loops in time (the input muted)
  mono44    a mono 44.1 kHz WAV: tempo from its real length, right pitch, both outputs
  clockstop the clock stops: after 2 s a WAV goes back to its own tempo
  filehold  grab, then a file, then File held: back to the grab
  alt       alt Start (grab bars), alt Size (jumps); Source + Record = alt defaults
  pi3       no [file glob] (Pd < 0.52, Pi 3 units): File finds 1.wav .. 32.wav by trying them
  stick     the unit's own WAVs (if firmware/dist/stick_audio exists): load, tempo, render
  cpu       60 s of everything on, against 04_glitch
"""
import math
import os
import re
import subprocess
import sys
import time
import wave

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import gen     # noqa: E402
import chop    # noqa: E402

PD = r"C:\Program Files\Pd\bin\pd.com"
OUT = os.path.join(ROOT, "firmware", "dist", "chop_sim").replace("\\", "/")
SR = 48000
T0 = 0.3                                # logical s of WAV sample 0
ZONE = {d: (i + 0.5) / len(chop.DIVS) for i, d in enumerate(chop.DIVS)}
CH0 = ("\\; blend 1 \\; start 0 \\; size 1 \\; density 1 \\; overlap 0 \\; window 0 "
       f"\\; speed {ZONE[16]:.4f} \\; pitch 0.6 \\; freeze 0 \\; record 0 \\; source 0 \\; filestate 0")
FILE = [(1200, "\\; filestate 1"), (1260, "\\; filestate 0")]
FAILS = []


# --- test audio ------------------------------------------------------------------------------------------------------
def chirp(sec, sr, f0=100.0, f1=800.0):
    t = np.arange(int(round(sec * sr))) / sr
    k = math.log(f1 / f0) / sec
    ph = 2 * np.pi * f0 * (np.exp(k * t) - 1) / k
    left = 0.4 * np.sin(ph)
    right = 0.2 * np.sin(1.5 * ph)
    return np.stack([left, right], axis=1)


def write_wav(path, x, sr):
    """x: [frames] (mono) or [frames, 2]."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1 if pcm.ndim == 1 else pcm.shape[1])
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())
    return np.round(np.clip(x, -1, 1) * 32767) / 32767       # what Pd reads back (16 bit)


def read_wav(path):
    """Pd's float WAV (or PCM16/24) -> (sr, array [frames, channels])."""
    b = open(path, "rb").read()
    pos, fmt, data = 12, None, None
    while pos + 8 <= len(b):
        cid, size = b[pos:pos + 4], int.from_bytes(b[pos + 4:pos + 8], "little")
        body = b[pos + 8:pos + 8 + size]
        if cid == b"fmt ":
            fmt = (int.from_bytes(body[0:2], "little"), int.from_bytes(body[2:4], "little"),
                   int.from_bytes(body[4:8], "little"), int.from_bytes(body[14:16], "little"))
        elif cid == b"data":
            data = body
        pos += 8 + size + (size & 1)
    tag, ch, sr, bits = fmt
    if bits == 24:
        u = np.frombuffer(data[:len(data) // 3 * 3], np.uint8).reshape(-1, 3).astype(np.int32)
        a = ((u[:, 0] | (u[:, 1] << 8) | (u[:, 2] << 16)) ^ 0x800000) - 0x800000
        a = a / 8388608.0
    else:
        a = np.frombuffer(data, "<f4" if bits == 32 else "<i2").astype(float)
        if bits == 16:
            a /= 32768
    return sr, a[:len(a) // ch * ch].reshape(-1, ch)


# --- running ---------------------------------------------------------------------------------------------------------
def run(name, steps, dur_ms, files=None, extra_test=None):
    """files: {name: array} written at 48 kHz, or {name: (array, sr)}. Returns (Log, wav [frames, 3], seconds)."""
    d = f"{OUT}/{name}"
    os.makedirs(f"{d}/wavs", exist_ok=True)
    for f in os.listdir(f"{d}/wavs") if files is not None else []:      # files=None: keep what's there
        os.remove(f"{d}/wavs/{f}")
    for fname, x in (files or {}).items():
        x, sr = x if isinstance(x, tuple) else (x, SR)
        write_wav(f"{d}/wavs/{fname}", x, sr)
    test = dict(steps=steps + [(dur_ms, "\\; pd quit")], wav=f"{d}/out.wav", dir=f"{d}/wavs", patterns=["*.wav"])
    test.update(extra_test or {})
    gen.write(f"{d}/t.pd", chop.chop_patch(gen.Canvas, gen.controls_canvas, test=test))
    t0 = time.time()
    p = subprocess.run([PD, "-nogui", "-batch", "-r", "48000", "-stderr", "-open", f"{d}/t.pd"],
                       capture_output=True, text=True, timeout=900)
    el = time.time() - t0
    log = p.stdout + p.stderr
    open(f"{d}/log.txt", "w").write(log)
    sr, w = read_wav(f"{d}/out.wav")
    return Log(log), w, el


class Log:
    def __init__(self, text):
        self.text = text
        self.rows = []
        for line in text.splitlines():
            m = re.match(r"(\w+): (.*)", line.strip())
            if m:
                self.rows.append((m.group(1), m.group(2).split()))

    def get(self, label):
        out = []
        for lab, v in self.rows:
            if lab == label:
                out.append([float(a) if re.match(r"^-?[\d.e+-]+$", a) else a for a in v])
        return out

    def errors(self):
        return [ln for ln in self.text.splitlines() if "error" in ln.lower() or "no such" in ln.lower()
                or "bad arguments" in ln.lower() or "couldn't" in ln.lower() or "no method" in ln.lower()]


def check(name, ok, msg):
    print(("  ok   " if ok else "  FAIL ") + msg)
    if not ok:
        FAILS.append(f"{name}: {msg}")


def no_errors(name, log):
    e = log.errors()
    check(name, not e, f"no Pd errors ({len(e)}: {e[:3]})")


def clicks(x, thr):
    """Discontinuities: the second difference (a 3.2 kHz sine at 0.4 gives 0.07; a step of s gives about s)."""
    x = x[:-int(0.4 * SR)]                  # the recording table outlasts the DSP run: its tail is zeros
    d = np.abs(np.diff(x, 2))
    return int(np.count_nonzero(d > thr)), float(d.max(initial=0))


def tape_expect(f, t_start, n_out, gain=1.0, rate=1.0):
    """The file f [frames, 2] played as a tape from logical t_start s, looping: the WAV's frames from t_start."""
    i0 = int(round((t_start - T0) * SR)) - 1          # the recording's first sample is logical T0 + 1 sample
    k = (np.arange(n_out) * rate) % len(f)
    ki = np.floor(k).astype(int)
    fr = (k - ki)[:, None]
    y = f[ki] * (1 - fr) + f[(ki + 1) % len(f)] * fr
    return i0, gain * y


def compare(w, i0, y, skip_ms=2.0):
    """Max abs difference between the WAV [i0:i0+len(y)] and y (both channels), skipping the first skip_ms."""
    s = int(skip_ms * SR / 1000)
    a = w[i0 + s:i0 + len(y), :2]
    b = y[s:len(a) + s]
    return float(np.abs(a - b).max()), float(np.abs(b).max())


def st_rows(log):
    """[(t, s, k, tp, so, L)]"""
    return [(r[0], int(r[1]), int(r[2]), r[3], r[4], r[5]) for r in log.get("st")]


def ev_rows(log):
    keys = ["t", "k", "vt", "xs", "ea", "erev", "esemi", "xa", "xb", "xd", "xe", "hr", "xw", "tp", "esn", "ss"]
    return [dict(zip(keys, r)) for r in log.get("ev")]


# --- scenarios -------------------------------------------------------------------------------------------------------
def sc_notempo():
    """No clock: free-run 120 BPM from 1 s (bars at 1, 3 s). File (4 s) at 1.2 s -> plays from the 3 s bar line at
    16 beats = 250 ms a beat; 16ths = 62.5 ms steps; the tape loops every 4 s = 4 bars."""
    name = "notempo"
    f = chirp(4.0, SR)
    log, w, _ = run(name, [(10, CH0)] + FILE, 12000, files={"a.wav": f})
    f = np.round(f * 32767) / 32767
    no_errors(name, log)
    sw = log.get("sw")
    check(name, sw and abs(sw[0][0] - 3000) < 0.01 and sw[0][1] == 2 and sw[0][2] == 192000 and sw[0][3] == 250,
          f"switch at the 3 s bar line, n = 192000, L = 250 ms ({sw})")
    st = [r for r in st_rows(log) if r[0] >= 3000]
    d = np.diff([r[0] for r in st])
    check(name, len(d) > 100 and np.allclose(d, 62.5, atol=0.01), f"62.5 ms steps ({d[:3]})")
    bad = [r for r in st if abs(r[3] - ((r[0] - 3000) * 48) % 192000) > 0.6]
    check(name, not bad, f"tape position = time since step 1 x 48, looping at 4 s ({bad[:2]})")
    at7 = [r for r in st if abs(r[0] - 7000) < 0.01]
    check(name, at7 and at7[0][2] == 0 and at7[0][3] < 0.6, f"at 7 s: pattern step 0, tape at 0 ({at7})")
    i0, y = tape_expect(f, 3.0, int(8.5 * SR))
    err, pk = compare(w, i0, y)
    check(name, err < 0.002, f"wet, mangle 0 = the file, looping (max diff {err:.5f} of {pk:.2f})")
    n, mx_ = clicks(w[int(2.8 * SR):, 0], 0.1)
    check(name, n == 0, f"no clicks (max step {mx_:.3f})")


def sc_clock():
    """Clock 400 ms from 1.2 s (bars 1.2, 2.8, 4.4 ...). File (3.3 s) at 1.3 s -> plays from 2.8 s; L stays 400 (16ths
    = 100 ms); the tape runs at its own speed and loops at 6.1 s, 9.4 s (mid-bar)."""
    name = "clock"
    f = chirp(3.3, SR)
    log, w, _ = run(name, [(10, CH0), (1200, "\\; ch_tclk 400"), (1300, "\\; filestate 1"),
                           (1360, "\\; filestate 0")], 11000, files={"a.wav": f})
    f = np.round(f * 32767) / 32767
    no_errors(name, log)
    sw = log.get("sw")
    check(name, sw and abs(sw[0][0] - 2800) < 0.01 and sw[0][3] == 400, f"switch at 2.8 s, L stays 400 ({sw})")
    st = [r for r in st_rows(log) if r[0] >= 2800]
    d = np.diff([r[0] for r in st])
    check(name, len(d) > 50 and np.allclose(d, 100, atol=0.01), f"100 ms steps ({d[:3]})")
    bad = [r for r in st if abs(r[3] - ((r[0] - 2800) * 48) % 158400) > 0.6]
    check(name, not bad, f"tape = real time since the switch, looping at 3.3 s ({bad[:2]})")
    wr = [e for e in ev_rows(log) if e["xw"] == 1]
    check(name, len(wr) >= 2, f"hits across the loop point are split there ({len(wr)})")
    i0, y = tape_expect(f, 2.8, int(8.0 * SR))
    err, pk = compare(w, i0, y)
    check(name, err < 0.002, f"wet = the file at its own speed, looping mid-bar (max diff {err:.5f})")


def sc_divs():
    """Nothing loaded, free-run 120 BPM (bars at 1 + 2n s). Each zone for one bar from 3 s; then 16 + swing 0.5
    (21 s) and 6 + swing (23 s)."""
    name = "divs"
    steps = [(10, CH0)]
    for i, nd in enumerate(chop.DIVS):
        steps.append((2800 + 2000 * i, f"\\; speed {ZONE[nd]:.4f}"))
    steps += [(20800, f"\\; speed {ZONE[16]:.4f} \\; ch_sw 0.5"), (22800, f"\\; speed {ZONE[6]:.4f}")]
    log, w, _ = run(name, steps, 25500)
    no_errors(name, log)
    st = st_rows(log)
    for i, nd in enumerate(chop.DIVS):
        b = 3000 + 2000 * i
        rows = [r for r in st if b - 0.01 <= r[0] < b + 1999]
        exp_ = [(b + s * 2000 / nd, s) for s in range(nd)]
        ok = len(rows) == nd and all(abs(r[0] - e[0]) < 0.06 and r[1] == e[1] for r, e in zip(rows, exp_))
        check(name, ok, f"{nd:2d} per bar: steps at bar + s x {2000 / nd:.1f} ms "
                        f"({len(rows)}: {[(round(r[0] - b, 1), r[1]) for r in rows[:4]]})")
    b = 21000
    rows = [r for r in st if b - 0.01 <= r[0] < b + 1999]
    ok = len(rows) == 16 and all(abs(r[0] - (b + s * 125 + (s % 2) * 62.5)) < 0.01 for r, s in zip(rows, range(16)))
    check(name, ok, f"16 + swing 0.5: odd steps half a step late ({[round(r[0] - b, 1) for r in rows[:4]]})")
    b = 23000
    rows = [r for r in st if b - 0.01 <= r[0] < b + 1999]
    ok = len(rows) == 6 and all(abs(r[0] - (b + s * 2000 / 6)) < 0.06 for r, s in zip(rows, range(6)))
    check(name, ok, f"6 + swing: straight (no swing on triplets) ({[round(r[0] - b, 1) for r in rows]})")


def sc_source():
    """File, no clock (beats at 3 + 0.25 n s). Source gate at 4.1 s -> the 4.25 s beat is step 1, tape 0; at 5.01 s
    (10 ms after a beat) -> re-fired as step 1."""
    name = "source"
    log, w, _ = run(name, [(10, CH0)] + FILE + [(4100, "\\; sourcegate 1"), (4105, "\\; sourcegate 0"),
                                                (5010, "\\; sourcegate 1 \\; source 1"), (5015, "\\; sourcegate 0")],
                    6000, files={"a.wav": chirp(4.0, SR)})
    no_errors(name, log)
    st = st_rows(log)
    a = [r for r in st if abs(r[0] - 4250) < 0.01]
    check(name, a and a[0][1] == 0 and a[0][2] == 0 and a[0][3] < 0.6, f"mid-beat: 4.25 s = step 1, tape 0 ({a})")
    nx = [r for r in st if 4250 < r[0] < 4400]
    bad = [r for r in nx if abs(r[3] - (r[0] - 4250) * 48) > 0.6]
    check(name, nx and not bad, "the tape runs on from 0")
    b = [r for r in st if 4999 <= r[0] <= 5011]
    check(name, len(b) == 2 and abs(b[1][0] - 5010) < 0.01 and b[1][1] == 0 and b[1][3] < 0.6,
          f"10 ms after a beat: re-fired as step 1, tape 0 ({[(r[0], r[1], round(r[3])) for r in b]})")
    c_ = [r for r in st if 5011 < r[0] < 5100]
    check(name, c_ and c_[0][1] == 1, f"latch toggle from the same gate is ignored ({c_[:1]})")


def offsets(evs, n, hsl):
    """Signed jump of each hit from the playhead, in steps."""
    out = []
    for e in evs:
        d = (e["ea"] - e["tp"]) % n
        if d > n / 2:
            d -= n
        out.append(round(d / hsl, 3))
    return out


def sc_mangle():
    """File, no clock (patterns of 4 bars = 4 s from 3 s). Start 0.25 for 2 patterns; Start 1 from 11 s; Freeze at
    14.9 s (15, 19 s repeat); off at 22.9 s."""
    name = "mangle"
    log, w, _ = run(name, [(10, CH0 + " \\; start 0.25")] + FILE + [(10900, "\\; start 1"), (14900, "\\; freeze 1"),
                                                                     (22900, "\\; freeze 0")],
                    27100, files={"a.wav": chirp(4.0, SR)})
    no_errors(name, log)
    evs = ev_rows(log)
    n, hsl = 192000, 3000
    q = offsets([e for e in evs if 3000 <= e["t"] < 10900], n, hsl)
    moved = [o for o in q if o != 0]
    check(name, 0.12 < len(moved) / max(1, len(q)) < 0.4 and all(abs(o) in (1, 2) for o in moved),
          f"Start 0.25: {len(moved)}/{len(q)} hits jump, by {sorted(set(moved))} steps")
    r = offsets([e for e in evs if 11000 <= e["t"] < 15000], n, hsl)
    check(name, r and all(o != 0 for o in r) and max(abs(o) for o in r) > 16 and all(o == int(o) for o in r),
          f"Start 1: every hit jumps whole steps, up to {max(abs(o) for o in r) if r else None} (32 = half the tape)")
    pa = [(e["ss"], e["ea"]) for e in evs if 15000 <= e["t"] < 19000]
    pb = [(e["ss"], e["ea"]) for e in evs if 19000 <= e["t"] < 23000]
    pc = [(e["ss"], e["ea"]) for e in evs if 23000 <= e["t"] < 27000]
    check(name, len(pa) == 64 and pa == pb, f"Freeze: the next pattern repeats exactly ({len(pa)}, {len(pb)})")
    check(name, pc and pc != pb, "unfrozen: a new pattern")
    n_, mx_ = clicks(w[int(2.8 * SR):, 0], 0.1)
    check(name, n_ == 0, f"no clicks while mangling (max step {mx_:.3f})")


def stream(knob, v0, v1, t):
    """An alt knob turned from v0 to v1 over 50 ms (the module streams alt values while Source is held)."""
    return [(t + 5 * i, f"\\; {knob} {v0 + (v1 - v0) * i / 10:g}") for i in range(11)]


def sc_fx():
    """File, no clock; one effect per 4 s pattern from 3 s."""
    name = "fx"
    base = "\\; window 0 \\; overlap 0 \\; pitch 0.6 \\; size 1 \\; density 1 \\; start 0"
    seq = [("rev", "\\; window 1"), ("rat", "\\; overlap 1"), ("pitch", "\\; pitch 0.8"), ("jump", ""),
           ("gate", "\\; size 0"), ("dens", "\\; density 0.5"), ("stut", ""),
           ("all", "\\; window 0.5 \\; overlap 0.5 \\; size 0.6 \\; density 0.8 \\; start 0.5")]
    steps = [(10, CH0)] + FILE
    for i, (nm, m) in enumerate(seq):
        t = 2900 + 4000 * i
        steps.append((t, base + " " + m))
        if nm == "jump":
            steps += stream("size_alt", 0, 1, t - 400)
        if nm == "gate":
            steps += stream("size_alt", 1, 0, t - 400)
        if nm == "stut":
            steps += stream("blend_alt", 0, 1, t - 400)
        if nm == "all":
            steps += stream("blend_alt", 1, 0.3, t - 600) + stream("size_alt", 0, 0.5, t - 400)
    log, w, _ = run(name, steps, 3000 + 4000 * len(seq) + 100, files={"a.wav": chirp(4.0, SR)})
    no_errors(name, log)
    evs = ev_rows(log)

    def part(i):
        return [e for e in evs if 3000 + 4000 * i <= e["t"] < 6250 + 4000 * i]     # before the next part's knobs
    p = part(0)
    check(name, p and all(e["erev"] == 1 for e in p) and all(e["xa"] > e["xb"] for e in p if e["xw"] == 0),
          f"Window 1: every hit reversed ({len(p)})")
    p = part(1)
    first = [e for e in p if abs((e["t"] - 3000) % 62.5) < 0.01 or abs((e["t"] - 3000) % 62.5 - 62.5) < 0.01]
    check(name, first and all(e["hr"] >= 2 for e in first) and len(p) == sum(int(e["hr"]) for e in first),
          f"Overlap 1: every hit ratchets ({len(first)} hits, {len(p)} events)")
    p = part(2)
    check(name, p and all(e["esemi"] == 12 for e in p), "Pitch +1 octave: +12 on every hit")
    p = part(3)
    js = sorted(set(int(e["esemi"]) for e in p))
    check(name, p and set(js) <= set(chop.JUMPS) and len(js) >= 4, f"alt Size full: every hit jumps ({js})")
    p = part(4)
    check(name, p and all(abs(e["xd"] - (chop.MINMS + chop.EDGE0)) < 0.01 for e in p),
          f"Size 0: {chop.MINMS:g} ms stabs + the edge ({p[0]['xd'] if p else None})")
    p = part(5)
    check(name, 0.3 < len(p) / 52 < 0.7, f"Density 0.5: {len(p)}/52 hits play")
    p = part(6)
    check(name, len(p) == 52 and len(set(e["ea"] for e in p)) == 1, "alt Blend full: every hit repeats the one before")
    n, mx_ = clicks(w[int(2.8 * SR):, 0], 0.1)
    check(name, n == 0, f"no clicks through all of it (max step {mx_:.3f})")


def sc_blend():
    """File, no clock; Blend 0 (the straight tape only) until 6 s, then Blend 0.5 (wet and dry, equal power)."""
    name = "blend"
    f = chirp(4.0, SR)
    log, w, _ = run(name, [(10, CH0 + " \\; blend 0")] + FILE + [(6000, "\\; blend 0.5")], 10000,
                    files={"a.wav": f})
    f = np.round(f * 32767) / 32767
    no_errors(name, log)
    i0, y = tape_expect(f, 3.0, int(2.9 * SR))
    err, _ = compare(w, i0, y, skip_ms=DRYSKIP)
    check(name, err < 0.002, f"Blend 0 = the straight tape = the file (max diff {err:.5f})")
    i0, y = tape_expect(f, 3.0, int(7.0 * SR), gain=2 * math.cos(math.pi / 4))
    s = int(3.1 * SR)
    err = float(np.abs(w[i0 + s:i0 + len(y), :2] - y[s:]).max())
    check(name, err < 0.003, f"Blend 0.5 = 1.41 x the file: wet and dry in phase (max diff {err:.5f})")
    n, mx_ = clicks(w[int(2.8 * SR):, 0], 0.1)
    check(name, n == 0, f"no clicks (max step {mx_:.3f})")


DRYSKIP = 25                            # the 20 ms crossfade input -> tape at the switch


def sc_gaps():
    """Blend fully clockwise, the gaps filled with the original (the owner, 2026-12-31). 1) nothing loaded, the input
    playing: the output = the input. 2) a WAV, no clock: Density 0 (every slice dropped) = the file; Size 0 (13.5 ms
    stabs) = the file; then alt Pitch full: the stabs' tails are silent again."""
    name = "gaps"
    path = f"{OUT}/{name}/src.wav"
    write_wav(path, chirp(2.0, SR)[:, 0], SR)
    log, w, _ = run(name, [(10, CH0 + f" \\; ch_tload {path}"), (1200, "\\; ch_tclk 500")], 4000)
    no_errors(name, log)
    a, b = w[int(1.5 * SR):int(3.6 * SR)], w[int(1.5 * SR):int(3.6 * SR), 2]
    err = float(max(np.abs(a[:, 0] - b).max(), np.abs(a[:, 1] - b).max()))
    check(name, err < 1e-5 and np.abs(b).max() > 0.3, f"nothing loaded: the input passes (max diff {err:.6f})")

    f = chirp(4.0, SR)
    steps = [(10, CH0 + " \\; density 0")] + FILE + [(5000, "\\; density 1 \\; size 0")] + stream("pitch_alt", 0, 1,
                                                                                                    8800)
    log, w, _ = run(name + "_wav", steps, 11000, files={"a.wav": f})
    f = np.round(f * 32767) / 32767
    no_errors(name, log)
    i0, y = tape_expect(f, 3.0, int(1.9 * SR))
    err, _ = compare(w, i0, y, skip_ms=DRYSKIP)
    check(name, err < 0.002, f"Density 0: every slice dropped = the file (max diff {err:.5f})")
    i0, y = tape_expect(f, 3.0, int(5.6 * SR))
    s = int(2.3 * SR)                                                 # 5.3 .. 8.6 s
    err = float(np.abs(w[i0 + s:i0 + len(y), :2] - y[s:]).max())
    check(name, err < 0.005, f"Size 0: 13.5 ms stabs, the rest filled = the file (max diff {err:.5f})")
    seg = w[int(9.3 * SR):int(10.8 * SR), 0]
    quiet = float(np.mean(np.abs(seg) < 1e-4))
    check(name, quiet > 0.6, f"alt Pitch full: the stabs' tails silent ({quiet:.0%} of samples)")
    n, mx_ = clicks(w[int(2.8 * SR):, 0], 0.1)
    check(name, n == 0, f"no clicks (max step {mx_:.3f})")


def sc_grab():
    """Clock 500 ms from 1.2 s (bars 1.2, 3.2, 5.2 ...), the input = a 2 s loop restarted every bar. Record at 1.5 s ->
    the grab runs 3.2..5.2 s, then plays and loops; the input is muted at 5.3 s."""
    name = "grab"
    src = chirp(2.0, SR)
    path = f"{OUT}/{name}/src.wav"
    src = write_wav(path, src[:, 0], SR)
    log, w, _ = run(name, [(10, CH0 + f" \\; ch_tload {path}"), (1200, "\\; ch_tclk 500"), (1500, "\\; record 1"),
                           (5300, "\\; ch_tmute 1")], 10500)
    no_errors(name, log)
    sw = log.get("sw")
    check(name, sw and abs(sw[0][0] - 5200) < 0.01 and sw[0][1] in (0, 1) and abs(sw[0][2] - 96000) <= 1,
          f"the grab (2 s = 96000 samples) plays from the 5.2 s bar line ({sw})")
    f2 = np.stack([src, src], axis=1)
    best = None
    for lag in range(-128, 129):
        i0, y = tape_expect(f2, 5.2, int(4.5 * SR))
        err, _ = compare(w, i0 + lag, y, skip_ms=3)
        if best is None or err < best[0]:
            best = (err, lag)
    check(name, best[0] < 0.003 and abs(best[1]) <= 64,
          f"replay = the input loop, looping each bar (max diff {best[0]:.5f} at {best[1]} samples)")


def sc_mono44():
    name = "mono44"
    t = np.arange(int(4.0 * 44100)) / 44100
    x = 0.4 * np.sin(2 * np.pi * 1000 * t)
    log, w, _ = run(name, [(10, CH0)] + FILE, 8000, files={"m.wav": (x, 44100)})
    no_errors(name, log)
    sw = log.get("sw")
    check(name, sw and sw[0][2] == 176400 and abs(sw[0][3] - 250) < 0.01, f"tempo from 4.0 s: L = 250 ({sw})")
    seg = w[int(3.0 * SR):int(7.0 * SR)]
    zc = np.count_nonzero(np.diff(np.signbit(seg[:, 0]))) / 2 / 4.0
    check(name, abs(zc - 1000) < 5, f"right pitch: {zc:.1f} Hz")
    check(name, np.allclose(seg[:, 0], seg[:, 1], atol=1e-6), "mono: the same on both outputs")


def sc_clockstop():
    """Clock 400 ms from 1.2 s, a 4 s file from 2.8 s (L 400); the clock stops at 6.1 s (last pulse 6.0 s): free-run
    at 400, then 2 s after the last pulse the file's own tempo (250)."""
    name = "clockstop"
    log, w, _ = run(name, [(10, CH0), (1200, "\\; ch_tclk 400"), (1300, "\\; filestate 1"),
                           (1360, "\\; filestate 0"), (6100, "\\; ch_tclk 0")], 12000, files={"a.wav": chirp(4.0, SR)})
    no_errors(name, log)
    st = st_rows(log)
    a = [r[5] for r in st if 3000 <= r[0] < 7900]
    b = [r[5] for r in st if 8500 <= r[0]]
    check(name, a and set(a) == {400} and b and set(b) == {250}, f"L 400 while clocked and just after, then 250 "
                                                                 f"({sorted(set(a))} -> {sorted(set(b))})")
    d = np.diff([r[0] for r in st if 8500 <= r[0]])
    check(name, len(d) > 20 and np.allclose(d, 62.5, atol=0.01), f"own tempo: 62.5 ms steps ({d[:3]})")


def sc_filehold():
    """Grab (as in grab), then File at 6 s (plays from 7.2 s), then File held 9.0-9.6 s: back to the grab at
    11.2 s."""
    name = "filehold"
    path = f"{OUT}/{name}/src.wav"
    write_wav(path, chirp(2.0, SR)[:, 0], SR)
    log, w, _ = run(name, [(10, CH0 + f" \\; ch_tload {path}"), (1200, "\\; ch_tclk 500"), (1500, "\\; record 1"),
                           (5300, "\\; ch_tmute 1"), (6000, "\\; filestate 1"), (6060, "\\; filestate 0"),
                           (9000, "\\; filestate 1"), (9600, "\\; filestate 0")], 12000,
                    files={"a.wav": chirp(4.0, SR)})
    no_errors(name, log)
    sw = [(r[0], int(r[1]), r[3]) for r in log.get("sw")]
    check(name, len(sw) == 3 and sw[1][:2] == (7200, 2) and sw[2][0] == 11200 and sw[2][1] == sw[0][1]
          and all(s[2] == 500 for s in sw), f"grab -> file at 7.2 s -> back to the grab at 11.2 s, clock tempo ({sw})")
    ld = log.get("load")
    check(name, len(ld) == 1, f"the held press loads nothing ({len(ld)} loads)")


def sc_alt():
    """alt Start full = 4-bar grabs; alt Size = jumps; Source + Record (record_alt) = defaults: no jumps."""
    name = "alt"
    path = f"{OUT}/{name}/src.wav"
    write_wav(path, chirp(2.0, SR)[:, 0], SR)
    steps = [(10, CH0 + f" \\; ch_tload {path}")] + stream("start_alt", 0, 1, 500) + [
        (1200, "\\; ch_tclk 500"), (1500, "\\; record 1")] + stream("size_alt", 0, 1, 12000) + [
        (16000, "\\; record_alt 1"), (16100, "\\; record_alt 0")]
    log, w, _ = run(name, steps, 19500)
    no_errors(name, log)
    sw = log.get("sw")
    check(name, sw and abs(sw[0][0] - 11200) < 0.01 and sw[0][4] == 4 and abs(sw[0][2] - 4 * 96000) <= 1,
          f"alt Start full: a 4-bar grab (3.2..11.2 s), 4-bar pattern ({sw})")
    evs = ev_rows(log)
    j = [e["esemi"] for e in evs if 12200 <= e["t"] < 16000]
    k = [e["esemi"] for e in evs if 16200 <= e["t"]]
    check(name, j and all(x != 0 for x in j) and k and all(x == 0 for x in k),
          f"alt Size: jumps; Source + Record: none ({sorted(set(j))} -> {sorted(set(k))})")


def sc_pi3():
    """A Pd without [file glob] (Pi 3 units): File tries 1.wav .. 32.wav. The stick has 2.wav (4 s), 5.wav (2 s) and
    kick.wav: presses at 1.2, 4, 7 s load 2, 5, then 2 again; kick.wav is never found."""
    name = "pi3"
    log, w, _ = run(name, [(10, CH0)] + FILE + [(4000, "\\; filestate 1"), (4060, "\\; filestate 0"),
                                                (7000, "\\; filestate 1"), (7060, "\\; filestate 0")], 10000,
                    files={"2.wav": chirp(4.0, SR), "5.wav": chirp(2.0, SR), "kick.wav": chirp(1.0, SR)},
                    extra_test=dict(noglob=True))
    fr = [int(r[1]) for r in log.get("frames") if r[1] > 0]
    check(name, fr == [192000, 96000, 192000], f"loads 2.wav, 5.wav, 2.wav ({fr})")
    sw = [(r[0], int(r[1]), int(r[2])) for r in log.get("sw")]
    check(name, [x[2] for x in sw] == [192000, 96000, 192000] and [x[1] for x in sw] == [2, 3, 2],
          f"each plays from the next bar line, alternating slots ({sw})")
    ld = [r[2] for r in log.get("load")]
    check(name, not any("kick" in str(x) for x in ld), f"tried {len(ld)} names, never kick.wav")


def sc_stick():
    """The unit's own stick WAVs (firmware/dist/stick_audio, from the SD image): load, tempo = length / 16, render
    two bars (no NaN, bounded)."""
    name = "stick"
    src = os.path.join(ROOT, "firmware", "dist", "stick_audio")
    if not os.path.isdir(src):
        print("  skip (no firmware/dist/stick_audio)")
        return
    import shutil
    for f in sorted(os.listdir(src)):
        n2 = f"{name}_{f[:12]}"
        d = f"{OUT}/{n2}/wavs"
        os.makedirs(d, exist_ok=True)
        for g in os.listdir(d):
            os.remove(f"{d}/{g}")
        shutil.copy(os.path.join(src, f), d)
        log, w, _ = run(n2, [(10, CH0 + " \\; start 0.4 \\; window 0.2 \\; overlap 0.2")] + FILE, 9000,
                        files=None)
        no_errors(n2, log)
        sw = log.get("sw")
        srf, x = read_wav(os.path.join(src, f))
        if not sw:
            check(n2, False, "loaded")
            continue
        sec = min(len(x), chop.BUF) / srf
        L = min(chop.LMAX, max(chop.LMIN, sec * 1000 / 16))
        print(f"  info {f}: {len(x) / srf:.2f} s @ {srf} Hz -> beat {sw[0][3]:.1f} ms")
        check(n2, abs(sw[0][3] - L) < 0.5, f"beat = length / 16 ({L:.1f} ms)")
        check(n2, not np.isnan(w).any() and np.abs(w).max() <= 1.0, "render: no NaN, bounded")


def sc_cpu():
    """CPU per minute of audio: (63 s run - 3 s run) of chop with everything on (no test prints or WAV recording)
    against the same for 04_glitch's glitch test; best of 3 each. Batch runs = CPU time, so this is a ratio."""
    name = "cpu"
    import glitch
    d = f"{OUT}/{name}"
    os.makedirs(f"{d}/wavs", exist_ok=True)
    write_wav(f"{d}/wavs/a.wav", chirp(4.0, SR), SR)
    fx = (f"\\; window 0.4 \\; overlap 0.6 \\; speed {ZONE[32]:.4f} \\; size 0.7 \\; density 0.9 \\; start 0.6 "
          "\\; blend 0.7")
    for dur in (3000, 63000):
        steps = [(10, CH0)] + FILE + [(2900, fx), (dur, "\\; pd quit")]
        gen.write(f"{d}/c{dur}.pd", chop.chop_patch(gen.Canvas, gen.controls_canvas,
                                                   test=dict(steps=steps, dir=f"{d}/wavs", patterns=["*.wav"],
                                                             noprint=True)))
        sc = gen.glitch_glitch_test()
        sc["steps"] = [s_ for s_ in sc["steps"] if "quit" not in s_[1]] + [(dur, "\\; pd quit")]
        gen.write(f"{d}/g{dur}.pd", glitch.glitch_patch(gen.Canvas, gen.controls_canvas, test=sc))

    def tm(path):
        best = 1e9
        for _ in range(3):
            t0 = time.time()
            subprocess.run([PD, "-nogui", "-batch", "-r", "48000", "-stderr", "-open", path], capture_output=True)
            best = min(best, time.time() - t0)
        return best
    r = {(k, dur): tm(f"{d}/{k}{dur}.pd") for k in "cg" for dur in (3000, 63000)}
    pc, pg = r["c", 63000] - r["c", 3000], r["g", 63000] - r["g", 3000]
    print(f"  info per minute of audio: chop {pc:.2f} s, 04_glitch {pg:.2f} s ({pc / pg:.2f}x); "
          f"load + 3 s: chop {r['c', 3000]:.2f} s, glitch {r['g', 3000]:.2f} s")
    check(name, pc / pg < 2.0, "under 2x 04_glitch per minute")


SCEN = dict(notempo=sc_notempo, clock=sc_clock, divs=sc_divs, source=sc_source, mangle=sc_mangle, fx=sc_fx,
            blend=sc_blend, gaps=sc_gaps, grab=sc_grab, mono44=sc_mono44, clockstop=sc_clockstop, filehold=sc_filehold,
            alt=sc_alt, pi3=sc_pi3, stick=sc_stick, cpu=sc_cpu)

if __name__ == "__main__":
    names = sys.argv[1:] or list(SCEN)
    for n in names:
        print(f"[{n}]")
        SCEN[n]()
    print(f"\n{len(FAILS)} failure(s)" + ("".join("\n  " + f for f in FAILS) if FAILS else ""))
    sys.exit(1 if FAILS else 0)
