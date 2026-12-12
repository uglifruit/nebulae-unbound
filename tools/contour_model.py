#!/usr/bin/env python3
"""CONTOUR's melodic core in Python: the correlated walker, the playhead walk and the weighted quantiser.

This file is where instr/contour.instr's mappings were tuned (2026-12-12, stage 0 of the plan). It mirrors the
instrument's maths, not its random streams, so the checks are statistical:

  python tools/contour_model.py            run the checks
  python tools/contour_model.py table      print the rho / delta statistics table

Units: the contour x lives in -1..1 of the range (alt Size: RANGE semitones wide); a note is
centre + x * RANGE / 2 semitones, then quantised.
"""
import math
import sys

import numpy as np

RANGE = 24.0                       # semitones across the range (alt Size's default)


def rho_of(start):
    """Start (0..1) -> rho (-0.95 .. 0.97): noon = 0, a gentle centre, steep near the ends."""
    u = 2 * start - 1
    r = math.copysign(abs(u) ** 0.85, u)
    return max(-0.95, min(0.97, 0.97 * r if r > 0 else 0.95 * r))


def sigma_st(size):
    """Size (0..1) -> the typical step in semitones: 0 = still, 0.35 ~ 2 st, 0.6 ~ 6 st, 0.9 ~ 24 st."""
    if size < 0.03:
        return 0.0
    return 0.45 * 2 ** (6.3 * (size - 0.03) / 0.9)


def walk(start, size, n, seed=1, rng_range=RANGE):
    """The walker: v = rho v + sqrt(1 - rho^2) sigma n; x += v; a heavy-tail jump; reflection + edge pull."""
    rng = np.random.default_rng(seed)
    rho = rho_of(start)
    sig = sigma_st(size) / (rng_range / 2)
    pj = 0.08 * size * size                        # chance of a leap (x3 sigma)
    sh = size >= 0.95                              # the far end: sample and hold over the whole range
    x, v = 0.0, 0.0
    c = 0.0                                        # the slowly drifting centre (OU)
    out = np.zeros(n)
    for i in range(n):
        if sh:
            x = rng.uniform(-1, 1)
            out[i] = x
            continue
        v = rho * v + math.sqrt(1 - rho * rho) * sig * rng.standard_normal()
        c += -c * 0.01 + 0.03 * rng.standard_normal()
        b = 0.02 * min(sig, 0.25) * (c - x)        # drift towards the wandering centre (on x, not v: a
        if abs(x) > 0.8:                           # negative rho would flip a bias carried in v)
            b -= 0.3 * min(sig, 0.25) * math.copysign((abs(x) - 0.8) / 0.2, x)   # off the edges (no sticking)
        x += v + b
        if rng.random() < pj:
            x += 3 * sig * (1 if rng.random() < 0.5 else -1)
        y = (x + 1) % 4                            # reflect (fold), and v turns round on an odd fold
        if y > 2:
            x = 3 - y
            v = -v
        else:
            x = y - 1
        out[i] = x
    return out


# ---- scales: pitch-class masks (bit k = k semitones above the root) and importance
SCALES = [
    ("major", [0, 2, 4, 5, 7, 9, 11]),
    ("minor", [0, 2, 3, 5, 7, 8, 10]),
    ("dorian", [0, 2, 3, 5, 7, 9, 10]),
    ("mixolydian", [0, 2, 4, 5, 7, 9, 10]),
    ("lydian", [0, 2, 4, 6, 7, 9, 11]),
    ("phrygian", [0, 1, 3, 5, 7, 8, 10]),
    ("harmonic minor", [0, 2, 3, 5, 7, 8, 11]),
    ("major pentatonic", [0, 2, 4, 7, 9]),
    ("minor pentatonic", [0, 3, 5, 7, 10]),
    ("whole tone", [0, 2, 4, 6, 8, 10]),
    ("diminished", [0, 2, 3, 5, 6, 8, 9, 11]),
    ("chromatic", list(range(12))),
    ("unquantised", None),
]


def importance(pcs):
    """Structural weight of each pc of a scale: root 1, fifth .75, third .6, seventh .35, others .15."""
    w = np.zeros(12)
    for p in pcs:
        w[p] = 0.15
    w[0] = 1.0
    if 7 in pcs:
        w[7] = 0.75
    for t in (4, 3):
        if t in pcs:
            w[t] = 0.6
            break
    for s in (11, 10):
        if s in pcs:
            w[s] = 0.35
            break
    return w


# interval preference from the previous note (after Workshop-Tonnetz melody.cpp), by |semitones|
IPREF = [0.30, 1.0, 1.0, 0.5, 0.5, 0.18, 0.05, 0.12, 0.03, 0.03, 0.01, 0.01, 0.03]


def quant(p, pcs, W, prev=None, recent=()):
    """Weighted quantiser: the best-scoring scale note within +-7 semitones of p (semitones from the root)."""
    if pcs is None:
        return p
    imp = importance(pcs)
    mask = set(pcs)
    best, bs = None, -1e9
    c = int(math.floor(p))
    for n in range(c - 7, c + 9):
        pc = n % 12
        if pc not in mask:
            continue
        d = n - p
        s = -d * d
        s += W * 2.2 * imp[pc]
        if prev is not None:
            iv = min(abs(n - prev), 12)
            s += W * 0.6 * math.log(IPREF[iv] + 0.02) / 4
        s -= W * 0.5 * sum(1 for r in recent if r % 12 == pc)
        s += 1e-6 * ((n * 7919) % 13)              # deterministic tie-break
        if s > bs:
            bs, best = s, n
    return best


def notes_of(x, pcs, W, rng_range=RANGE):
    """Each step's note from the contour alone: prev / recent = the nearest-note quantisation of the steps before,
    so a phrase's notes depend only on its contour and the harmony (repeatable, re-quantisable)."""
    p = x * rng_range / 2
    near = [quant(v, pcs, 0) for v in p]
    out = []
    for i, v in enumerate(p):
        prev = near[i - 1] if i else None
        recent = near[max(0, i - 3):i]
        out.append(quant(v, pcs, W, prev, recent))
    return np.array(out)


def playhead(L, rho_p, jump, n, seed=2):
    """The locked playhead as the same kind of walk: keep direction with p = 0.5 + 0.5 rho_p; a jump with p = jump
    of up to jump * (L - 1) steps."""
    rng = np.random.default_rng(seed)
    i, d = 0, 1
    out = []
    for _ in range(n):
        out.append(i)
        if rng.random() > 0.5 + 0.5 * rho_p:
            d = -d
        k = 1
        if rng.random() < jump:
            k = 1 + int(rng.random() * jump * (L - 1))
        i = (i + d * k) % L
    return np.array(out)


# ---- checks
RES = []


def check(name, ok, detail=""):
    RES.append(bool(ok))
    print("  %s %s %s" % ("PASS" if ok else "FAIL", name, detail))


def stats(x):
    d = np.diff(x)
    ac = np.corrcoef(d[:-1], d[1:])[0, 1] if d.std() > 0 else 0
    return ac, np.median(np.abs(d)) * RANGE / 2, np.mean(np.abs(x) > 0.95)


def run_checks():
    print("walker: rho (Start) at Size 0.35")
    rows = []
    for st in (0.1, 0.3, 0.5, 0.7, 0.9):
        acs, meds = [], []
        for sd in range(6):
            ac, med, _ = stats(walk(st, 0.35, 2000, seed=sd))
            acs.append(ac)
            meds.append(med)
        rows.append((st, np.mean(acs), np.mean(meds)))
        print("    Start %.1f  rho %+.2f  lag-1 step corr %+.2f  median |step| %.2f st" % (st, rho_of(st), rows[-1][1], rows[-1][2]))
    check("rho: step correlation < -0.3 at Start 0.1, |.| < 0.15 at noon, > 0.5 at 0.9",
          rows[0][1] < -0.3 and abs(rows[2][1]) < 0.15 and rows[-1][1] > 0.5)
    m = [r[2] for r in rows]
    check("rho leaves the typical step alone (median within +-35 % of noon's across Start 0.1 .. 0.9)",
          max(m) / m[2] < 1.35 and min(m) / m[2] > 0.65, " ".join("%.2f" % v for v in m))
    print("walker: delta (Size) at Start 0.5")
    mi = []
    for sz in (0.0, 0.2, 0.4, 0.6, 0.8, 0.97):
        x = walk(0.5, sz, 2000, seed=3)
        mi.append(np.mean(np.abs(np.diff(x))) * RANGE / 2)
        print("    Size %.2f  mean |step| %.2f st" % (sz, mi[-1]))
    check("delta: mean |step| rises monotonically; Size 0 = still", all(b > a for a, b in zip(mi, mi[1:])) and mi[0] == 0,
          " ".join("%.2f" % v for v in mi))
    print("walker: long walks at the extremes")
    worst, longest = 0, 0
    for st in (0.0, 1.0):
        for sz in (0.2, 0.5, 0.9):
            x = walk(st, sz, 20000, seed=5)
            worst = max(worst, np.mean(np.abs(x) > 0.95))
            assert np.all(np.abs(x) <= 1)
            r = 0
            for e in np.abs(x) > 0.9:
                r = r + 1 if e else 0
                longest = max(longest, r)
    check("bounded; never stuck at an edge (|x| > 0.95 under 8 %, longest stay beyond 0.9 <= 24 steps: a slow run turning)",
          worst < 0.08 and longest <= 24, "worst %.3f, longest %d" % (worst, longest))
    print("quantiser")
    x = walk(0.6, 0.35, 64, seed=9)
    maj = SCALES[0][1]
    n0 = notes_of(x, maj, 0)
    n1 = notes_of(x, maj, 0)
    check("deterministic: the same contour gives the same notes", np.array_equal(n0, n1))
    p = x * RANGE / 2
    check("W 0 = nearest scale note (|error| <= 1 st)", np.all(np.abs(n0 - p) <= 1.0))
    dirs = []
    for nm, pcs in SCALES[:12]:
        nn = notes_of(x, pcs, 0)
        dirs.append(np.sign(np.diff(nn)))
    ref = np.sign(np.diff(p))
    agree = [np.mean((d == ref) | (d == 0)) for d in dirs]
    check("re-quantised into 12 scales: the contour's direction kept (no reversals > 10 %)", min(agree) > 0.9,
          "worst %.2f" % min(agree))
    # weighting: the root/fifth share rises, but no long runs of one note
    xl = walk(0.5, 0.3, 4000, seed=4)
    share = []
    runs = []
    for W in (0, 0.5, 1):
        nn = notes_of(xl, maj, W)
        share.append(np.mean(np.isin(nn % 12, [0, 7])))
        r, best = 1, 1
        for a, b in zip(nn, nn[1:]):
            r = r + 1 if a == b else 1
            best = max(best, r)
        runs.append(best)
    print("    root+fifth share W 0 / .5 / 1: %s; longest run of one note %s" % (" ".join("%.2f" % s for s in share), runs))
    check("weighting raises the root+fifth share (> +12 points at W 1) without longer runs of one note (+2 at most)",
          share[2] > share[0] + 0.12 and runs[2] <= runs[0] + 2)
    print("playhead")
    ph = playhead(7, 1.0, 0.0, 70)
    check("untouched (rho_p 1, jump 0) = straight forward, exact repeats", np.array_equal(ph, np.arange(70) % 7))
    a = np.diff(playhead(16, -0.9, 0.0, 400))
    b = np.diff(playhead(16, 0.9, 0.0, 400))
    fa = np.mean(np.sign(a[:-1]) != np.sign(a[1:]))
    fb = np.mean(np.sign(b[:-1]) != np.sign(b[1:]))
    check("playhead rho: zigzag flips direction often, runs rarely", fa > 0.8 and fb < 0.15, "%.2f / %.2f" % (fa, fb))
    j0 = np.mean(np.abs(np.diff(playhead(32, 1, 0.1, 400))) % 31 > 1)
    j1 = np.mean(np.abs(np.diff(playhead(32, 1, 0.8, 400))) % 31 > 1)
    check("playhead jumps grow with Size", j1 > j0 + 0.3, "%.2f -> %.2f" % (j0, j1))
    print("\n%d/%d passed" % (sum(RES), len(RES)))
    return all(RES)


if __name__ == "__main__":
    ok = run_checks()
    sys.exit(0 if ok else 1)
