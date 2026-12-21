// SpecBands core tests: run natively (x86) and under qemu-arm (the module's NEON build) by tools/specsnap_build.sh.
// Exit status = number of failed checks. The scenarios are 05_spectral's offline measurements (docs/SPECTRAL.md)
// plus the engine's own: identity, latency, block-size independence, aliasing, clicks, robustness.
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#include "bands.h"
#include "pffft.h"

using specbands::Params;

static int g_fail = 0;
static const double SR = 48000.0;
static const int N = specbands::kN;
static const int HOP = N / 4;
static const int LAT = N + HOP;   // n + hop: each frame is computed over the next hop (no burst)

static void check(bool ok, const char* what, double value) {
    printf("%s %-66s %.4g\n", ok ? "ok  " : "FAIL", what, value);
    if (!ok) ++g_fail;
}

struct Rng {
    unsigned s;
    explicit Rng(unsigned seed) : s(seed) {}
    float next() { s = s * 1664525u + 1013904223u; return (float)((s >> 8) & 0xFFFFFF) / 8388608.f - 1.f; }
    int below(int n) { s = s * 1664525u + 1013904223u; return (int)((s >> 8) % (unsigned)n); }
};

struct Buf {
    int frames;
    float *inL, *inR, *outL, *outR;
    explicit Buf(int f) : frames(f) {
        inL = (float*)calloc(f, 4); inR = (float*)calloc(f, 4);
        outL = (float*)calloc(f, 4); outR = (float*)calloc(f, 4);
    }
    ~Buf() { free(inL); free(inR); free(outL); free(outR); }
};

// an event from sample `at` on: new params, and/or a re-roll / re-capture trigger
struct Ev {
    int at;
    Params p;
    bool setp, roll, cap;
};

static Ev evp(double sec, const Params& p) { Ev e; e.at = (int)(sec * SR); e.p = p; e.setp = true; e.roll = e.cap = false; return e; }
static Ev evcap(double sec) { Ev e; e.at = (int)(sec * SR); e.setp = false; e.roll = false; e.cap = true; return e; }
static Ev evroll(double sec) { Ev e; e.at = (int)(sec * SR); e.setp = false; e.roll = true; e.cap = false; return e; }

// block <= 0: random sizes 1..64. alias: process in place (out = in buffers).
static void render(Buf& b, const Ev* ev, int nev, int block = 64, unsigned seed = 7, bool alias = false,
                   specbands::Engine* keep = 0) {
    const specbands::Shared* sh = specbands::shared();
    void* mem = malloc(specbands::Engine::bytes(sh->n));
    specbands::Engine local;
    specbands::Engine& e = keep ? *keep : local;
    e.init(mem, sh, 12345);
    Rng rng(seed);
    int i = 0, c = 0;
    if (alias) {
        memcpy(b.outL, b.inL, 4 * b.frames);
        memcpy(b.outR, b.inR, 4 * b.frames);
    }
    while (i < b.frames) {
        while (c < nev && ev[c].at <= i) {
            if (ev[c].setp) e.set_params(ev[c].p);
            if (ev[c].roll) e.reroll();
            if (ev[c].cap) e.capture();
            ++c;
        }
        int len = block > 0 ? block : 1 + rng.below(64);
        if (len > b.frames - i) len = b.frames - i;
        if (c < nev && ev[c].at < i + len) len = ev[c].at - i;
        if (alias) e.process(b.outL + i, b.outR + i, b.outL + i, b.outR + i, len);
        else e.process(b.inL + i, b.inR + i, b.outL + i, b.outR + i, len);
        i += len;
    }
    if (!keep) free(mem);
}

static void sine(float* x, int from, int to, double hz, double amp, double* phase = 0) {
    double ph = phase ? *phase : 0.0;
    for (int t = from; t < to; ++t) {
        x[t] = (float)(amp * sin(ph));
        ph += 2 * M_PI * hz / SR;
    }
    if (phase) *phase = ph;
}

static double rms(const float* x, double a, double b) {
    int i0 = (int)(a * SR), i1 = (int)(b * SR);
    double s = 0;
    for (int t = i0; t < i1; ++t) s += (double)x[t] * x[t];
    return sqrt(s / (i1 - i0));
}

static bool finite(const float* x, int n) {
    for (int t = 0; t < n; ++t)
        if (!(x[t] == x[t]) || fabsf(x[t]) > 1e6f) return false;
    return true;
}

// Hann-windowed DFT magnitude of x[a..b) at hz
static double dft(const float* x, int i0, int i1, double hz) {
    double re = 0, im = 0, w = 2 * M_PI * hz / SR;
    int n = i1 - i0;
    for (int t = 0; t < n; ++t) {
        double h = 0.5 - 0.5 * cos(2 * M_PI * t / n);
        re += h * x[i0 + t] * cos(w * t);
        im -= h * x[i0 + t] * sin(w * t);
    }
    return sqrt(re * re + im * im);
}

// the strongest frequency within +-span of guess (coarse 0.5 Hz, then 0.02 Hz)
static double peak_hz(const float* x, double a, double b, double guess, double span) {
    int i0 = (int)(a * SR), i1 = (int)(b * SR);
    double best = guess, bm = -1;
    for (double f = guess - span; f <= guess + span; f += 0.5) {
        double m = dft(x, i0, i1, f);
        if (m > bm) { bm = m; best = f; }
    }
    double c = best;
    for (double f = c - 0.6; f <= c + 0.6; f += 0.02) {
        double m = dft(x, i0, i1, f);
        if (m > bm) { bm = m; best = f; }
    }
    return best;
}

// energy outside +-width Hz of hz, relative to the total, in dB (a 16384-point Hann spectrum)
static double outside_db(const float* x, double a, double hz, double width) {
    const int L = 16384;
    int i0 = (int)(a * SR);
    PFFFT_Setup* s = pffft_new_setup(L, PFFFT_REAL);
    float* in = (float*)pffft_aligned_malloc(4 * L);
    float* out = (float*)pffft_aligned_malloc(4 * L);
    float* work = (float*)pffft_aligned_malloc(4 * L);
    for (int t = 0; t < L; ++t) in[t] = x[i0 + t] * (float)(0.5 - 0.5 * cos(2 * M_PI * t / L));
    pffft_transform_ordered(s, in, out, work, PFFFT_FORWARD);
    pffft_aligned_free(work);
    double tot = 0, off = 0;
    for (int k = 1; k < L / 2; ++k) {
        double p = (double)out[2 * k] * out[2 * k] + (double)out[2 * k + 1] * out[2 * k + 1];
        double f = k * SR / L;
        tot += p;
        if (fabs(f - hz) > width) off += p;
    }
    pffft_aligned_free(in);
    pffft_aligned_free(out);
    pffft_destroy_setup(s);
    return 10 * log10(off / tot + 1e-30);
}

static double db(double a, double b) { return 20 * log10(a / b); }

// ---------------------------------------------------------------------------------------------------------------

static void test_identity() {
    // flat = every band open, unfrozen: an exact passthrough n samples late (05_spectral's calibration), once the
    // gates have eased open (from 0 at start, ~0.35 per frame). DC isn't passed (as 05_spectral), so the test
    // signal has none: a sum of sines per side.
    const int F = (int)(1.5 * SR);
    Buf b(F);
    for (int t = 0; t < F; ++t) {
        const double s = t / SR;
        b.inL[t] = (float)(0.4 * sin(2 * M_PI * 440 * s) + 0.1 * sin(2 * M_PI * 3001.7 * s + 1) +
                           0.05 * sin(2 * M_PI * 197.3 * s));
        b.inR[t] = (float)(0.3 * sin(2 * M_PI * 1234.5 * s) + 0.1 * sin(2 * M_PI * 11111.1 * s));
    }
    Params p;
    p.flat = true;
    Ev e = evp(0, p);
    render(b, &e, 1);
    double m = 0;
    for (int t = (int)(0.5 * SR); t < F; ++t) {
        double d = fmax(fabs(b.outL[t] - b.inL[t - LAT]), fabs(b.outR[t] - b.inR[t - LAT]));
        if (!(d <= m)) m = d;
    }
    // (what's left is each frame's DC share of the sines, not passed: ~1e-4 here)
    check(m < 5e-4, "identity: flat = input delayed n + hop, after 0.5 s (max error)", m);
    double z = 0;
    for (int t = 0; t < N; ++t) z = fmax(z, fabs(b.outL[t]));
    check(z < 5e-3, "identity: (next to) nothing before the latency", z);
    // 440 Hz 0.5 -> 0.5 (the calibration figure)
    Buf c((int)(1.0 * SR));
    sine(c.inL, 0, c.frames, 440, 0.5);
    sine(c.inR, 0, c.frames, 440, 0.5);
    render(c, &e, 1);
    double pk = 0;
    for (int t = (int)(0.5 * SR); t < c.frames; ++t) pk = fmax(pk, fabs(c.outL[t]));
    check(fabs(pk - 0.5) < 0.001, "calibration: 440 Hz 0.500 in -> peak out", pk);
}

static void test_latency() {
    const int at0 = (int)(0.6 * SR);
    Buf b((int)(1.0 * SR));
    b.inL[at0] = 1.f;
    b.inR[at0] = 1.f;
    Params p;
    p.flat = true;
    Ev e = evp(0, p);
    render(b, &e, 1);
    int at = 0;
    float m = 0;
    for (int t = 0; t < b.frames; ++t) if (fabsf(b.outL[t]) > m) { m = fabsf(b.outL[t]); at = t; }
    check(at == at0 + LAT, "latency: an impulse comes out exactly n + hop later (samples)", at - at0);
    // the impulse's DC share (1/n per frame, not passed) is all that's missing
    check(fabsf(m - 1.f) < 2e-3f, "latency: at full level", m);
}

static void test_blocks() {
    // block-size independence and aliasing, with everything moving (bands, drift, re-roll, texture, pitch)
    const int F = (int)(1.5 * SR);
    Buf a(F), b(F), c(F);
    Rng r(5);
    for (int t = 0; t < F; ++t) {
        float x = 0.3f * (float)sin(2 * M_PI * 300 * t / SR) + 0.05f * r.next();
        a.inL[t] = b.inL[t] = c.inL[t] = x;
        a.inR[t] = b.inR[t] = c.inR[t] = 0.7f * x;
    }
    Params p;
    p.start = 0.8f; p.speed = 0.7f; p.overlap = 0.5f; p.window = 0.3f; p.spread = 0.5f;
    Params q = p;
    q.semis = -7.f;
    q.gather = true;
    Ev ev[4] = {evp(0, p), evroll(0.3), evp(0.6, q), evcap(1.0)};
    render(a, ev, 4, 64);
    render(b, ev, 4, 0, 11);
    render(c, ev, 4, 64, 7, true);
    double d1 = 0, d2 = 0;
    for (int t = 0; t < F; ++t) {
        d1 = fmax(d1, fabs(a.outL[t] - b.outL[t]) + fabs(a.outR[t] - b.outR[t]));
        d2 = fmax(d2, fabs(a.outL[t] - c.outL[t]) + fabs(a.outR[t] - c.outR[t]));
    }
    check(d1 == 0, "blocks: random block sizes = 64-sample blocks, bit for bit", d1);
    check(d2 == 0, "blocks: in place (out aliases in) = separate buffers", d2);
    check(finite(a.outL, F) && finite(a.outR, F), "blocks: finite", 0);
}

static void test_bands() {
    specbands::Engine e;
    Buf b((int)(0.3 * SR));
    sine(b.inL, 0, b.frames, 440, 0.5);
    Params p;
    p.size = 0.f;
    Ev ev = evp(0, p);
    render(b, &ev, 1, 64, 7, false, &e);
    check(e.bands() == 4, "bands: Size CCW = 4 bands", e.bands());
    // the smoothed count moves at the smoothing rate; window CCW = snap
    p.size = 1.f;
    p.window = 0.f;
    ev = evp(0, p);
    render(b, &ev, 1, 64, 7, false, &e);
    check(e.bands() == 128, "bands: Size CW = 128 bands", e.bands());
    // density: CW opens (nearly) every band, CCW shuts (nearly) all
    for (int k = 0; k < 2; ++k) {
        p.density = k == 0 ? 1.f : 0.f;
        ev = evp(0, p);
        render(b, &ev, 1, 64, 7, false, &e);
        int open = 0;
        for (int i = 0; i < specbands::kBands; ++i) open += e.gates(0)[i] > 0.f;
        if (k == 0) check(open >= 120, "bands: Density CW, open bands of 128", open);
        else check(open <= 8, "bands: Density CCW, open bands of 128", open);
    }
    p.density = 0.5f;
    ev = evp(0, p);
    render(b, &ev, 1, 64, 7, false, &e);
    int open = 0;
    for (int i = 0; i < specbands::kBands; ++i) open += e.gates(0)[i] > 0.f;
    check(open > 30 && open < 100, "bands: Density noon, about half open", open);
}

static void test_reroll() {
    // Reset re-rolls the targets: with smoothing CCW the gates change at once; without a Reset they hold
    const int F = (int)(1.0 * SR);
    specbands::Engine e;
    Buf b(F);
    sine(b.inL, 0, F, 440, 0.5);
    Params p;
    p.window = 0.f;
    p.size = 1.f;
    Ev ev[1] = {evp(0, p)};
    render(b, ev, 1, 64, 7, false, &e);
    float g1[specbands::kBands];
    memcpy(g1, e.gates(0), sizeof(g1));
    render(b, ev, 1, 64, 7, false, &e);
    int same = 0;
    for (int i = 0; i < specbands::kBands; ++i) same += g1[i] == e.gates(0)[i];
    check(same == specbands::kBands, "re-roll: Start CCW and no Reset = the gates stay", same);
    Ev ev2[2] = {evp(0, p), evroll(0.5)};
    render(b, ev2, 2, 64, 7, false, &e);
    same = 0;
    for (int i = 0; i < specbands::kBands; ++i) same += g1[i] == e.gates(0)[i];
    check(same < 64, "re-roll: after a Reset the gates are new (same of 128)", same);
}

static void test_clicks() {
    // a held sine through moving bands (drift + re-rolls), as 05_spectral's de-click measurement: 5 ms RMS steps
    // over 10 % of the peak, and the largest second difference against the sine's own (omega^2 A)
    const int F = (int)(8.5 * SR);
    Buf b(F);
    sine(b.inL, 0, F, 440, 0.5);
    sine(b.inR, 0, F, 440, 0.5);
    for (int k = 0; k < 2; ++k) {
        Params p;
        if (k == 0) { p.speed = 0.75f; }                    // drift (the Pd test: 66 steps -> 12 after the de-click)
        else { p.start = 0.6f; p.window = 0.2f; p.speed = 0.6f; p.density = 0.6f; }  // typical settings
        Ev ev = evp(0, p);
        render(b, &ev, 1);
        const int w = (int)(0.005 * SR);
        double pk = 0;
        for (int t = (int)(0.5 * SR); t < F; ++t) pk = fmax(pk, fabs(b.outL[t]));
        int steps = 0;
        double prev = -1;
        for (int t = (int)(0.5 * SR); t + w <= F; t += w) {
            double s = 0;
            for (int i = 0; i < w; ++i) s += (double)b.outL[t + i] * b.outL[t + i];
            s = sqrt(s / w) * sqrt(2.0);
            if (prev >= 0 && fabs(s - prev) > 0.1 * pk) ++steps;
            prev = s;
        }
        double d2 = 0;
        for (int t = (int)(0.5 * SR); t < F; ++t)
            d2 = fmax(d2, fabs(b.outL[t] - 2 * b.outL[t - 1] + b.outL[t - 2]));
        const double om = 2 * M_PI * 440 / SR;
        const double ratio = d2 / (om * om * fmax(pk, 1e-9));
        // bounds = 05_spectral rendered offline in Pd through the same scenario (2026-12-21: 159 and 3 steps,
        // ratio 1.00 both). The steps are the band pattern's tremolo, not clicks; the 2nd difference is the clicks.
        if (k == 0) {
            check(steps <= 159, "clicks: drift, 5 ms steps > 10 % in 8 s (Pd, same: 159)", steps);
            check(ratio < 1.2, "clicks: drift, largest 2nd difference / the sine's (Pd 1.00)", ratio);
        } else {
            check(steps <= 4, "clicks: typical settings, 5 ms steps > 10 % in 8 s (Pd, same: 3)", steps);
            check(ratio < 1.2, "clicks: typical settings, largest 2nd difference / the sine's (Pd 1.00)", ratio);
        }
    }
}

static void test_freeze() {
    // 440 Hz, then Freeze and the input muted: normal freeze takes the (silent) live phase, sealed holds
    const int F = (int)(3.0 * SR);
    for (int k = 0; k < 2; ++k) {
        Buf b(F);
        sine(b.inL, 0, (int)(1.0 * SR), 440, 0.5);
        sine(b.inR, 0, (int)(1.0 * SR), 440, 0.5);
        Params p;
        p.flat = true;
        Params q = p;
        q.freeze = true;
        q.seal = k == 1;
        Ev ev[2] = {evp(0, p), evp(0.9, q)};
        render(b, ev, 2);
        double before = rms(b.outL, 0.5, 0.85), after = rms(b.outL, 1.5, 2.9);
        if (k == 0) {
            check(db(after, before) < -6 && db(after, before) > -16,
                  "freeze: normal + input muted falls (dB; Pd -9.6, original ~-10)", db(after, before));
        } else {
            check(fabs(db(after, before)) < 2.5, "freeze: sealed + input muted holds (dB)", db(after, before));
            double hz = peak_hz(b.outL, 1.5, 2.9, 440, 20);
            check(fabs(hz - 440) < 0.5, "freeze: sealed holds 440 Hz", hz);
            double late = rms(b.outL, 2.5, 2.9);
            check(fabs(db(late, after)) < 0.5, "freeze: sealed level steady over time (dB)", db(late, after));
        }
    }
}

static void test_pitch() {
    // sealed 440 Hz, Pitch stepped -36 .. +24 (flat): each step on 440 * 2^(s/12), level kept, little else
    const int steps[] = {-36, -24, -12, -7, -1, 1, 7, 12, 24};
    const int ns = sizeof(steps) / sizeof(int);
    const double seg = 1.0;
    const int F = (int)((1.0 + ns * seg) * SR);
    Buf b(F);
    sine(b.inL, 0, (int)(0.8 * SR), 440, 0.5);
    sine(b.inR, 0, (int)(0.8 * SR), 440, 0.5);
    Params p;
    p.flat = true;
    Params q = p;
    q.freeze = true;
    q.seal = true;
    Ev ev[16];
    int ne = 0;
    ev[ne++] = evp(0, p);
    ev[ne++] = evp(0.7, q);
    for (int i = 0; i < ns; ++i) {
        Params r = q;
        r.semis = (float)steps[i];
        ev[ne++] = evp(1.0 + i * seg, r);
    }
    render(b, ev, ne);
    double ref = rms(b.outL, 0.75, 0.95);
    double worst_c = 0, worst_l = 0, worst_o = -200;
    for (int i = 0; i < ns; ++i) {
        double a = 1.0 + i * seg + 0.3, z = a + 0.6;
        double want = 440 * pow(2.0, steps[i] / 12.0);
        double hz = peak_hz(b.outL, a, z, want, fmax(4.0, want * 0.03));
        double c = 1200 * log2(hz / want);
        double lv = db(rms(b.outL, a, z), ref);
        double o = outside_db(b.outL, a, want, fmax(40.0, want * 0.05));
        char what[96];
        snprintf(what, sizeof(what), "pitch: %+d st -> %.1f Hz (cents)", steps[i], want);
        // within the FFT's resolution at the new pitch: a bin is 23.4 Hz, but peak-locking puts it on r * F
        check(fabs(c) < 5, what, c);
        if (fabs(lv) > fabs(worst_l)) worst_l = lv;
        if (o > worst_o) worst_o = o;
        if (fabs(c) > fabs(worst_c)) worst_c = c;
    }
    check(fabs(worst_l) < 1.5, "pitch: level kept across the sweep (worst dB)", worst_l);
    check(worst_o < -20, "pitch: energy away from the partial (worst dB; Pd -23 .. -51)", worst_o);
    check(finite(b.outL, F), "pitch: finite", 0);

    // live +7 (not frozen): 659 Hz at the input's level
    Buf c((int)(2.0 * SR));
    sine(c.inL, 0, c.frames, 440, 0.5);
    sine(c.inR, 0, c.frames, 440, 0.5);
    Params l;
    l.flat = true;
    l.semis = 7.f;
    Ev e1 = evp(0, l);
    render(c, &e1, 1);
    double hz = peak_hz(c.outL, 0.8, 1.8, 659.26, 20);
    check(fabs(1200 * log2(hz / 659.26)) < 5, "pitch: live +7 -> 659.3 Hz (Hz)", hz);
    check(fabs(db(rms(c.outL, 0.8, 1.8), 0.5 / sqrt(2.0))) < 1.5, "pitch: live +7 keeps the level (dB)",
          db(rms(c.outL, 0.8, 1.8), 0.5 / sqrt(2.0)));
    // the pitched path's reseed fires after Pitch settles
    specbands::Engine e;
    Ev e2[2] = {evp(0, l), evp(0.5, Params())};
    Buf d((int)(0.1 * SR));
    render(d, e2, 1, 64, 7, false, &e);
    check(!e.reseeding(), "pitch: no reseed while Pitch holds still", e.reseeding());
}

static void test_gather() {
    // gather: 440 held + 660 added; after the input stops it decays (alt Size noon: -60 dB in 7.7 s), Freeze stops it
    // (as 05_spectral's test source: a 5 ms fade-in and a phase-continuous change of frequency. Gather max-holds
    // whatever passes, so a click in the test signal would be held too, as broadband bins that beat)
    const int F = (int)(5.0 * SR);
    Buf b(F);
    double ph = 0;
    sine(b.inL, 0, (int)(1.0 * SR), 440, 0.4, &ph);
    sine(b.inL, (int)(1.0 * SR), (int)(2.0 * SR), 660, 0.4, &ph);
    for (int t = 0; t < (int)(0.005 * SR); ++t) b.inL[t] *= (float)(t / (0.005 * SR));
    for (int t = (int)(2.0 * SR) - (int)(0.005 * SR); t < (int)(2.0 * SR); ++t)
        b.inL[t] *= (float)(((int)(2.0 * SR) - t) / (0.005 * SR));
    memcpy(b.inR, b.inL, 4 * F);
    Params p;
    p.flat = true;
    p.gather = true;
    Params q = p;
    q.freeze = true;
    Ev ev[2] = {evp(0, p), evp(4.0, q)};
    render(b, ev, 2);
    double a440 = dft(b.outL, (int)(1.4 * SR), (int)(1.9 * SR), 440);
    double a660 = dft(b.outL, (int)(1.4 * SR), (int)(1.9 * SR), 660);
    check(a440 > 0.3 * a660 && a660 > 0.3 * a440, "gather: 440 held while 660 comes in (440/660)", a440 / a660);
    double r1 = rms(b.outL, 2.3, 2.6), r2 = rms(b.outL, 3.3, 3.6);
    double rate = -db(r2, r1);     // dB per second
    check(rate > 5 && rate < 11, "gather: decays after the input stops (dB/s; -60 dB in 7.7 s = 7.8)", rate);
    double f1 = rms(b.outL, 4.2, 4.5), f2 = rms(b.outL, 4.6, 4.95);
    if (getenv("BANDS_DEBUG"))
        for (double t = 1.8; t < 4.95; t += 0.1)
            printf("     gather rms %.1f s: %.4f  a440 %.2f a660 %.2f\n", t, rms(b.outL, t, t + 0.1),
                   dft(b.outL, (int)(t * SR), (int)((t + 0.1) * SR), 440),
                   dft(b.outL, (int)(t * SR), (int)((t + 0.1) * SR), 660));
    check(fabs(db(f2, f1)) < 0.6, "gather: Freeze stops the decay (dB over 0.4 s)", db(f2, f1));
}

static void test_recapture() {
    // frozen 440 -> File (re-capture) -> 660 held; the input moving on to 880 changes nothing
    const int F = (int)(4.0 * SR);
    Buf b(F);
    sine(b.inL, 0, (int)(1.5 * SR), 440, 0.5);
    sine(b.inL, (int)(1.5 * SR), (int)(2.6 * SR), 660, 0.5);
    sine(b.inL, (int)(2.6 * SR), F, 880, 0.5);
    memcpy(b.inR, b.inL, 4 * F);
    Params p;
    p.flat = true;
    Params q = p;
    q.freeze = true;
    q.seal = true;
    Ev ev[3] = {evp(0, p), evp(1.0, q), evcap(2.2)};
    render(b, ev, 3);
    check(fabs(peak_hz(b.outL, 1.6, 2.1, 440, 30) - 440) < 1, "re-capture: frozen 440 while the input is 660", 0);
    double hz = peak_hz(b.outL, 2.8, 3.8, 660, 30);
    check(fabs(hz - 660) < 1, "re-capture: File takes the live 660 and holds it (Hz)", hz);
    double a880 = dft(b.outL, (int)(2.8 * SR), (int)(3.8 * SR), 880);
    double a660 = dft(b.outL, (int)(2.8 * SR), (int)(3.8 * SR), 660);
    check(a880 < 0.03 * a660, "re-capture: the later 880 isn't let in (880/660)", a880 / a660);
}

static void test_drift() {
    // Speed on its click (0.625): 0.25 cycles/s, back at the start after 4 s; centre = still
    specbands::Engine e;
    Params p;
    p.speed = 0.625f;
    Buf b((int)(376 * HOP + 10));     // 375 band ticks = 4 s (the first tick comes a hop in)
    Ev ev = evp(0, p);
    render(b, &ev, 1, 64, 7, false, &e);
    float u = e.drift();
    double cyc = fmin(u, 1 - u);
    check(cyc < 0.002, "drift: Speed click = one cycle in 4 s (distance from start)", cyc);
    p.speed = 0.5f;
    ev = evp(0, p);
    render(b, &ev, 1, 64, 7, false, &e);
    check(e.drift() == 0.f, "drift: Speed centre = still", e.drift());
}

static void test_spread() {
    // the same input both sides: spread 0 = identical, spread 1 = decorrelated band patterns
    const int F = (int)(3.0 * SR);
    Rng r(9);
    for (int k = 0; k < 2; ++k) {
        Buf b(F);
        for (int t = 0; t < F; ++t) b.inL[t] = b.inR[t] = 0.3f * r.next();
        Params p;
        p.spread = k == 0 ? 0.f : 1.f;
        p.size = 0.6f;
        Ev ev = evp(0, p);
        render(b, &ev, 1);
        double sl = 0, sr = 0, slr = 0;
        for (int t = (int)(0.5 * SR); t < F; ++t) {
            sl += (double)b.outL[t] * b.outL[t];
            sr += (double)b.outR[t] * b.outR[t];
            slr += (double)b.outL[t] * b.outR[t];
        }
        double corr = slr / sqrt(sl * sr + 1e-30);
        if (k == 0) check(corr > 0.999, "spread: alt Start CCW = L and R identical (correlation)", corr);
        else check(corr < 0.8, "spread: alt Start CW = L and R apart (correlation; Pd 0.36-0.62)", corr);
    }
}

static void test_texture() {
    // texture scrambles phases: a sine's spectrum spreads but its level stays near
    const int F = (int)(2.0 * SR);
    Buf b(F);
    sine(b.inL, 0, F, 440, 0.5);
    sine(b.inR, 0, F, 440, 0.5);
    Params p;
    p.flat = true;
    p.overlap = 1.f;
    Ev ev = evp(0, p);
    render(b, &ev, 1);
    // overlapping frames with unrelated phases add in power, not amplitude (Pd, same: -6.07 dB)
    double lv = db(rms(b.outL, 0.5, 1.9), 0.5 / sqrt(2.0));
    check(lv > -8 && lv < -4, "texture: Overlap CW level (dB; Pd, same: -6.07)", lv);
    check(outside_db(b.outL, 0.5, 440, 30) > -25, "texture: Overlap CW smears the partial (dB outside)",
          outside_db(b.outL, 0.5, 440, 30));
}

static void test_robust() {
    const int F = (int)(2.0 * SR);
    Buf b(F);
    Params p;
    p.start = 1.f; p.speed = 1.f; p.overlap = 1.f; p.semis = -36.f; p.gather = true;
    Ev ev = evp(0, p);
    render(b, &ev, 1);
    double m = 0;
    for (int t = 0; t < F; ++t) m = fmax(m, fabs(b.outL[t]) + fabs(b.outR[t]));
    check(finite(b.outL, F) && m == 0, "robust: silence in = silence out (every control moving)", m);
    Rng r(2);
    for (int t = 0; t < F; ++t) { b.inL[t] = r.next(); b.inR[t] = r.next(); }
    const float semis[] = {-36.f, 24.f, 0.f};
    for (int i = 0; i < 3; ++i) {
        p.semis = semis[i];
        p.gather = i == 1;
        p.flat = i == 2;
        ev = evp(0, p);
        render(b, &ev, 1);
        m = 0;
        for (int t = 0; t < F; ++t) m = fmax(m, fmax(fabs(b.outL[t]), fabs(b.outR[t])));
        char what[80];
        snprintf(what, sizeof(what), "robust: full-scale noise, pitch %+.0f, finite and bounded (peak)", semis[i]);
        check(finite(b.outL, F) && finite(b.outR, F) && m < 8, what, m);
    }
    // DC and a full-scale square
    for (int t = 0; t < F; ++t) { b.inL[t] = 0.9f; b.inR[t] = (t / 100) & 1 ? 1.f : -1.f; }
    p = Params();
    ev = evp(0, p);
    render(b, &ev, 1);
    check(finite(b.outL, F) && finite(b.outR, F), "robust: DC and a full-scale square, finite", 0);
}

static void bench() {
    const int F = (int)(10.0 * SR);
    Buf b(F);
    Rng r(4);
    for (int t = 0; t < F; ++t) { b.inL[t] = 0.3f * r.next(); b.inR[t] = 0.3f * r.next(); }
    for (int k = 0; k < 2; ++k) {
        Params p;
        p.start = 0.5f; p.speed = 0.7f; p.overlap = 0.3f;
        p.semis = k == 0 ? 0.f : -36.f;
        Ev ev = evp(0, p);
        clock_t c0 = clock();
        render(b, &ev, 1);
        double sec = (double)(clock() - c0) / CLOCKS_PER_SEC;
        printf("info bench %s: %.1f us per hop, %.2f %% of real time\n", k == 0 ? "unpitched" : "-36 st",
               1e6 * sec / (F / HOP), 100 * sec / 10.0);
        // the burst profile: the median cost of each of the 8 block positions in a hop (the median ignores the
        // host's preemptions, which a single worst block would report)
        void* mem = malloc(specbands::Engine::bytes(N));
        specbands::Engine e;
        e.init(mem, specbands::shared(), 99);
        e.set_params(p);
        const int nblk = F / 64;
        double* us = (double*)malloc(sizeof(double) * nblk);
        for (int i = 0; i < nblk; ++i) {
            timespec a, z;
            clock_gettime(CLOCK_MONOTONIC, &a);
            e.process(b.inL + 64 * i, b.inR + 64 * i, b.outL + 64 * i, b.outR + 64 * i, 64);
            clock_gettime(CLOCK_MONOTONIC, &z);
            us[i] = 1e6 * (z.tv_sec - a.tv_sec) + 1e-3 * (z.tv_nsec - a.tv_nsec);
        }
        printf("info bench %s: median us per block position in the hop:", k == 0 ? "unpitched" : "-36 st");
        double worst = 0;
        for (int s = 0; s < 8; ++s) {
            int m = 0;
            double* v = (double*)malloc(sizeof(double) * nblk);
            for (int i = 80 + s; i < nblk; i += 8) v[m++] = us[i];
            for (int x = 1; x < m; ++x)
                for (int y = x; y > 0 && v[y] < v[y - 1]; --y) { double t = v[y]; v[y] = v[y - 1]; v[y - 1] = t; }
            printf(" %.1f", v[m / 2]);
            if (v[m / 2] > worst) worst = v[m / 2];
            free(v);
        }
        printf(" (worst %.1f of a 1333 us block)\n", worst);
        free(us);
        free(mem);
    }
}

int main(int argc, char** argv) {
    if (!specbands::init_shared()) { printf("FAIL init_shared\n"); return 1; }
#if defined(__ARM_NEON) || defined(__ARM_NEON__)
    printf("build: ARM NEON (pffft simd size %d)\n", pffft_simd_size());
#else
    printf("build: native (pffft simd size %d)\n", pffft_simd_size());
#endif
    test_identity();
    test_latency();
    test_blocks();
    test_bands();
    test_reroll();
    test_clicks();
    test_freeze();
    test_pitch();
    test_gather();
    test_recapture();
    test_drift();
    test_spread();
    test_texture();
    test_robust();
    printf("info memory: %u bytes per unit (RTAlloc)\n", (unsigned)specbands::Engine::bytes(specbands::kN));
    if (argc > 1 && strcmp(argv[1], "--bench") == 0) bench();
    specbands::destroy_shared();
    printf("%s: %d failed\n", g_fail ? "FAILED" : "PASSED", g_fail);
    return g_fail;
}
