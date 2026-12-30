// Tests of the Billow core (src/core/billow.*), SC-free; built and run by tools/specsnap_build.sh (native + qemu).
//   test_billow                          the checks
//   test_billow render out.wav k=v ...   a stereo float WAV for tuning: in=impulse|noise|sine|clicks|burst|none,
//                                        secs, space, start, size, density, overlap, blend, window, a_<dest> (amounts),
//                                        rise, fall, thr, mode, freeze_at, clear_at, swell_at, burst_at, reverse,
//                                        size_at (Size jumps to size2 then), size2
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#include "billow.h"

using namespace billow;

static int fails = 0, checks = 0;
static void check(bool ok, const char* what, double v) {
    ++checks;
    if (!ok) ++fails;
    printf("  %s %s (%.6g)\n", ok ? "ok  " : "FAIL", what, v);
}

static const int SR = 48000, BLK = 64;
static const double PI = 3.14159265358979323846;

static Params base(int space = kCavern) {
    Params p;
    memset(&p, 0, sizeof(p));
    p.space = space;
    p.base[kStart] = 0.f;
    p.base[kSize] = 0.5f;
    p.base[kDensity] = 0.6f;
    p.base[kOverlap] = 0.4037f;   // RT60 2 s
    p.base[kBlend] = 1.f;         // wet only
    p.base[kWindow] = 0.3f;
    p.rise = 0.05f;
    p.fall = 0.5f;
    p.threshold = 0.f;
    p.mode = kInput;
    return p;
}

struct Run {
    Engine e;
    void* mem;
    float* L; float* R; float* E;
    int n, cap;
    Run(double secs) {
        mem = malloc(Engine::bytes(SR));
        e.init(mem, SR);
        cap = (int)(secs * SR) + BLK;
        L = (float*)calloc(cap, sizeof(float));
        R = (float*)calloc(cap, sizeof(float));
        E = (float*)calloc(cap, sizeof(float));
        n = 0;
    }
    ~Run() { free(mem); free(L); free(R); free(E); }
    // runs `secs` more with p; in: a function of the sample index (the same both sides) or none
    template <class F> void go(const Params& p, double secs, F in) {
        e.set(p);
        const int m = (int)(secs * SR);
        float a[BLK], b[BLK];
        for (int s = 0; s < m && n + BLK <= cap; s += BLK) {
            for (int i = 0; i < BLK; ++i) { a[i] = in(n + i, 0); b[i] = in(n + i, 1); }
            e.process(a, b, L + n, R + n, E + n, BLK);
            n += BLK;
        }
    }
};

static float silence(int, int) { return 0.f; }
static unsigned int nseed = 1;   // (kept for the stress run's own stream)
static float hashn(unsigned int i) { i ^= i >> 16; i *= 0x7feb352du; i ^= i >> 15; i *= 0x846ca68bu; i ^= i >> 16;
    return (float)((int)i * (1.0 / 2147483648.0)); }
static float noise(int i, int) { return hashn((unsigned int)i * 2654435761u + 12345u); }

static double rms2(const Run& r, double t0, double t1) {
    int a = (int)(t0 * SR), b = (int)(t1 * SR);
    if (b > r.n) b = r.n;
    double s = 0;
    for (int i = a; i < b; ++i) s += 0.5 * ((double)r.L[i] * r.L[i] + (double)r.R[i] * r.R[i]);
    return b > a ? sqrt(s / (b - a)) : 0;
}
static double db(double x) { return 20.0 * log10(x + 1e-12); }
static double peakabs(const Run& r, double t0, double t1) {
    int a = (int)(t0 * SR), b = (int)(t1 * SR);
    if (b > r.n) b = r.n;
    double m = 0;
    for (int i = a; i < b; ++i) { m = fabs(r.L[i]) > m ? fabs(r.L[i]) : m; m = fabs(r.R[i]) > m ? fabs(r.R[i]) : m; }
    return m;
}
static bool finite_all(const Run& r) {
    for (int i = 0; i < r.n; ++i) if (!(r.L[i] == r.L[i]) || !(r.R[i] == r.R[i]) || fabsf(r.L[i]) > 1e6f) return false;
    return true;
}
// clicks: the largest |second difference| in [t0, t1) over its median in 20 ms frames (a click = a lone spike)
static double click_ratio(const Run& r, double t0, double t1) {
    int a = (int)(t0 * SR) + 2, b = (int)(t1 * SR);
    if (b > r.n) b = r.n;
    const int F = SR / 50;
    double worst = 0;
    for (int f = a; f + F <= b; f += F) {
        double mx = 0, sum = 0;
        for (int i = f; i < f + F; ++i) {
            const double d = fabs((double)r.L[i] - 2.0 * r.L[i - 1] + r.L[i - 2]);
            mx = d > mx ? d : mx;
            sum += d;
        }
        const double mean = sum / F + 1e-9;
        worst = mx / mean > worst ? mx / mean : worst;
    }
    return worst;
}
// the decay time from the slope of the energy envelope between t0 and t1 (dB per s -> RT60)
static double rt_est(const Run& r, double t0, double t1) {
    const int nf = 10;
    double xs[nf], ys[nf];
    for (int k = 0; k < nf; ++k) {
        const double a = t0 + (t1 - t0) * k / nf, b = a + (t1 - t0) / nf;
        xs[k] = 0.5 * (a + b);
        ys[k] = db(rms2(r, a, b));
    }
    double mx = 0, my = 0;
    for (int k = 0; k < nf; ++k) { mx += xs[k]; my += ys[k]; }
    mx /= nf; my /= nf;
    double sxy = 0, sxx = 0;
    for (int k = 0; k < nf; ++k) { sxy += (xs[k] - mx) * (ys[k] - my); sxx += (xs[k] - mx) * (xs[k] - mx); }
    const double slope = sxy / sxx;
    return slope < 0 ? -60.0 / slope : 999;
}
static double centroid(const Run& r, double t0, double t1) {
    // a crude spectral balance: rms of the first difference / rms (rises with brightness)
    int a = (int)(t0 * SR) + 1, b = (int)(t1 * SR);
    double s = 0, d = 0;
    for (int i = a; i < b; ++i) { s += (double)r.L[i] * r.L[i]; const double q = r.L[i] - r.L[i - 1]; d += q * q; }
    return sqrt(d / (s + 1e-20));
}

static void tests() {
    printf("silence and the dry path\n");
    {
        Run r(2);
        r.go(base(), 1.0, silence);
        check(peakabs(r, 0, 1) == 0.0, "silence in, silence out (exactly)", peakabs(r, 0, 1));
        Params p = base();
        p.base[kBlend] = 0.f;
        Run q(2);
        nseed = 1;
        q.go(p, 1.0, noise);
        double err = 0;
        nseed = 1;
        for (int i = 0; i < q.n; ++i) { const double x = noise(i, 0); err = fabs(q.L[i] - x) > err ? fabs(q.L[i] - x) : err; }
        check(err < 1e-6, "Blend 0: the output is the input", err);
    }
    printf("decay per space (an impulse, RT60 2 s set)\n");
    for (int s = 0; s < kNumSpaces; ++s) {
        Run r(4.5);
        Params p = base(s);
        r.go(p, 0.2, silence);
        r.go(p, 4.2, [](int i, int) { return i == (int)(0.2 * SR) ? 1.f : 0.f; });
        char what[160];
        const double e0 = rms2(r, 0.25, 0.75);
        snprintf(what, sizeof what, "%s: it rings (rms 0.25-0.75 s, dB)", space_name(s));
        check(db(e0) > -60, what, db(e0));
        check(finite_all(r), "  finite", 0);
        if (s == kErosion) {
            const double e1 = rms2(r, 3.0, 3.5);
            snprintf(what, sizeof what, "%s: it dies away (3-3.5 s vs 0.25-0.75 s, dB)", space_name(s));
            check(db(e1) - db(e0) < -25, what, db(e1) - db(e0));
        } else {
            const double t = rt_est(r, 0.6, 2.4);
            snprintf(what, sizeof what, "%s: RT60 near 2 s (estimated)", space_name(s));
            check(t > 1.3 && t < 3.0, what, t);
        }
    }
    printf("decay range (Cavern)\n");
    {
        Params p = base();
        p.base[kOverlap] = 0.f;
        Run r(2);
        r.go(p, 0.1, silence);
        r.go(p, 1.5, [](int i, int) { return i == (int)(0.1 * SR) ? 1.f : 0.f; });
        const double t = rt_est(r, 0.25, 0.55);
        check(t < 0.5, "Overlap 0: short (RT60 under 0.5 s)", t);
        p.base[kOverlap] = 0.85f;
        Run q(8);
        q.go(p, 0.1, silence);
        q.go(p, 7.5, [](int i, int) { return i == (int)(0.1 * SR) ? 1.f : 0.f; });
        const double t2 = rt_est(q, 1.0, 7.0);
        check(t2 > 15, "Overlap 0.85: long (RT60 over 15 s)", t2);
    }
    printf("damping\n");
    {
        Params p = base();
        p.base[kWindow] = 0.f;
        Run a(3);
        a.go(p, 1.0, noise);
        a.go(p, 1.5, silence);
        p.base[kWindow] = 1.f;
        Run b(3);
        b.go(p, 1.0, noise);
        b.go(p, 1.5, silence);
        const double ca = centroid(a, 1.3, 2.0), cb = centroid(b, 1.3, 2.0);
        check(cb < 0.5 * ca, "Window fully clockwise: the tail much darker", cb / ca);
    }
    printf("freeze\n");
    for (int s = 0; s < kNumSpaces; ++s) {
        Params p = base(s);
        Run r(8);
        r.go(p, 0.8, noise);
        p.freeze = true;
        r.go(p, 7.0, noise);
        const double a = db(rms2(r, 1.5, 2.5)), b = db(rms2(r, 6.5, 7.5));
        char what[160];
        if (s == kErosion) {
            snprintf(what, sizeof what, "%s frozen: still sounding after 6 s (it erodes slowly; dB change)", space_name(s));
            check(b - a > -30, what, b - a);
        } else {
            snprintf(what, sizeof what, "%s frozen: holds its level with the input still playing (dB change 2->7 s)",
                     space_name(s));
            check(fabs(b - a) < 3, what, b - a);
        }
    }
    printf("clear\n");
    {
        Params p = base();
        p.base[kOverlap] = 0.8f;
        Run r(6);
        r.go(p, 1.0, noise);
        p.clear = 1;
        r.go(p, 1.5, silence);
        check(db(rms2(r, 2.0, 2.5)) < -75, "after a clear the tank is silent (only the input's DC-blocker tail; dB)", db(rms2(r, 2.0, 2.5)));
        r.go(p, 1.0, noise);
        check(db(rms2(r, 2.8, 3.5)) > -30, "  and rings again when played (dB)", db(rms2(r, 2.8, 3.5)));
        check(click_ratio(r, 1.0, 1.1) < 40, "  the clear fades (no click)", click_ratio(r, 1.0, 1.1));
    }
    printf("burst\n");
    {
        Params p = base(kMist);
        Run r(3);
        r.go(p, 0.5, silence);
        p.burst = 1;
        r.go(p, 2.0, silence);
        check(db(rms2(r, 0.6, 1.0)) > -30, "a burst blooms with no input (dB)", db(rms2(r, 0.6, 1.0)));
        check(db(rms2(r, 0, 0.5)) < -120, "  silent before it", db(rms2(r, 0, 0.5)));
    }
    printf("the envelope\n");
    {
        Params p = base();
        p.rise = 0.05f;
        p.fall = 0.5f;
        Run r(3);
        r.go(p, 0.5, silence);
        r.go(p, 0.5, [](int i, int) { return 0.5f * (float)sin(2 * PI * 220 * i / SR); });
        check(r.E[(int)(0.7 * SR)] > 0.9f, "Input: a -6 dB tone lifts it to 1 within 0.2 s (rise 50 ms)", r.E[(int)(0.7 * SR)]);
        r.go(p, 1.5, silence);
        check(r.E[(int)(1.5 * SR)] < 0.4f && r.E[(int)(1.5 * SR)] > 0.01f, "  it falls over ~0.5 s once the input stops",
              r.E[(int)(1.5 * SR)]);
        check(r.E[(int)(2.4 * SR)] < 0.05f, "  and is gone by 1.4 s later", r.E[(int)(2.4 * SR)]);
        // the threshold
        p.threshold = 1.f;
        Run t(1);
        t.go(p, 0.8, [](int i, int) { return 0.1f * (float)sin(2 * PI * 220 * i / SR); });
        check(t.E[(int)(0.7 * SR)] < 0.01f, "  a -20 dB tone under the -6 dB threshold: nothing", t.E[(int)(0.7 * SR)]);
        // triggered
        p = base();
        p.mode = kTriggered;
        p.rise = 0.2f;
        p.fall = 0.4f;
        Run g(2);
        g.go(p, 0.5, silence);
        check(g.E[(int)(0.4 * SR)] == 0.f, "Triggered: still until triggered", g.E[(int)(0.4 * SR)]);
        p.swell = 1;
        g.go(p, 1.2, silence);
        check(fabs(g.E[(int)(0.6 * SR)] - 0.5) < 0.06, "  a swell: halfway up after half the rise", g.E[(int)(0.6 * SR)]);
        check(g.E[(int)(0.71 * SR)] > 0.95f, "  at the top after the rise", g.E[(int)(0.71 * SR)]);
        check(fabs(g.E[(int)(0.9 * SR)] - 0.5) < 0.06, "  halfway down after half the fall", g.E[(int)(0.9 * SR)]);
        check(g.E[(int)(1.2 * SR)] == 0.f, "  then rests", g.E[(int)(1.2 * SR)]);
        // the input crossing the threshold triggers it too
        Run h(2);
        h.go(p, 0.3, silence);
        h.go(p, 0.1, [](int i, int) { return 0.5f * (float)sin(2 * PI * 220 * i / SR); });
        h.go(p, 0.3, silence);
        check(h.E[(int)(0.55 * SR)] > 0.5f, "  the input over the threshold fires one too", h.E[(int)(0.55 * SR)]);
        // cycling
        p = base();
        p.mode = kCycling;
        p.rise = 0.1f;
        p.fall = 0.15f;
        Run c(3);
        c.go(p, 2.6, silence);
        int peaks = 0;
        for (int i = 1; i < c.n - 1; ++i) if (c.E[i] >= 0.999f && c.E[i - 1] < 0.999f) ++peaks;
        check(peaks >= 9 && peaks <= 11, "Cycling: rise 0.1 + fall 0.15 = 10 cycles in 2.6 s", peaks);
        // a Source tap in a follower mode adds a swell
        p = base();
        p.rise = 0.05f;
        p.fall = 0.2f;
        Run f(1);
        f.go(p, 0.3, silence);
        p.swell = 3;
        f.go(p, 0.3, silence);
        check(f.E[(int)(0.36 * SR)] > 0.9f, "Input mode: a Source tap adds a swell on top", f.E[(int)(0.36 * SR)]);
        // the wet follower
        p = base();
        p.mode = kWet;
        Run wv(2);
        wv.go(p, 0.3, noise);
        wv.go(p, 1.0, silence);
        check(wv.E[(int)(0.5 * SR)] > 0.5f, "Wet: follows the tail", wv.E[(int)(0.5 * SR)]);
    }
    printf("the modulation\n");
    {
        Params p = base();
        p.base[kBlend] = 0.f;
        p.amt[kBlend] = 1.f;
        p.mode = kTriggered;
        p.rise = 0.01f;
        p.fall = 30.f;
        Run r(2);
        nseed = 1;
        r.go(p, 0.3, noise);
        const double dryOnly = rms2(r, 0.1, 0.3);
        p.swell = 1;
        r.go(p, 1.0, noise);
        // fully wet: the output differs from the input
        double diff = 0, sum = 0;
        nseed = 1;
        for (int i = 0; i < r.n; ++i) { const double x = noise(i, 0); if (i > (int)(0.8 * SR)) { diff += (r.L[i] - x) * (r.L[i] - x); sum += x * x; } }
        check(diff / sum > 0.5, "Blend 0 + amount +1: a swell turns it wet", diff / sum);
        check(dryOnly > 0.1, "  (dry before)", dryOnly);
        // size modulation glides the lines
        p = base();
        p.amt[kSize] = 1.f;
        p.base[kSize] = 0.f;
        p.mode = kTriggered;
        p.rise = 0.01f;
        p.fall = 10000.f;
        Run s(7);
        s.go(p, 0.5, noise);
        const double d0 = s.e.line_delay(7);
        p.swell = 1;
        s.go(p, 0.1, noise);
        const double d1 = s.e.line_delay(7);
        s.go(p, 6.0, noise);
        const double d2 = s.e.line_delay(7);
        const double want = 0.191 * SR * 2.5;
        check(d1 - d0 < 0.081 * 0.1 * SR, "Size +1: the lines glide (no jump: within Cavern's cap in 0.1 s)", d1 - d0);
        check(fabs(d2 - want) / want < 0.05, "  and arrive at the new size within 6 s", d2 / want);
    }
    printf("pre-delay\n");
    {
        Params p = base();
        p.base[kStart] = 0.5f;   // 0.25 s
        p.base[kDensity] = 0.f;
        Run r(2);
        r.go(p, 0.1, silence);
        r.go(p, 1.5, [](int i, int) { return i == (int)(0.1 * SR) ? 1.f : 0.f; });
        int first = -1;
        for (int i = 0; i < r.n; ++i) if (fabs(r.L[i]) > 1e-4 || fabs(r.R[i]) > 1e-4) { first = i; break; }
        const double t = (first - 0.1 * SR) / SR;
        check(t > 0.25 && t < 0.32, "forward: the first reflection after 0.25 s + the shortest line", t);
        p.reverse = true;
        p.base[kOverlap] = 0.f;
        Run q(3);
        q.go(p, 0.5, [](int i, int) { return 0.5f * (float)sin(2 * PI * 330 * i / SR); });
        q.go(p, 2.0, [](int i, int) { return 0.5f * (float)sin(2 * PI * 330 * i / SR); });
        check(db(rms2(q, 1.0, 2.0)) > -30, "reverse: sounds", db(rms2(q, 1.0, 2.0)));
        check(click_ratio(q, 1.0, 2.4) < 12, "reverse: the windows crossfade without clicks", click_ratio(q, 1.0, 2.4));
    }
    printf("glides and changes without clicks (a sustained tone in)\n");
    {
        auto tone = [](int i, int) { return 0.4f * (float)sin(2 * PI * 330 * i / SR); };
        for (int s = 0; s < kNumSpaces; ++s) {
            Params p = base(s);
            p.base[kSize] = 0.1f;
            Run r(5);
            r.go(p, 2.0, tone);
            const double before = click_ratio(r, 1.0, 2.0);
            p.base[kSize] = 1.0f;
            r.go(p, 1.0, tone);
            p.base[kSize] = 0.0f;
            r.go(p, 1.5, tone);
            const double during = click_ratio(r, 2.0, 4.5);
            char what[160];
            snprintf(what, sizeof what, "%s: Size jumps 0.1 -> 1 -> 0 (worst spike ratio during vs before)", space_name(s));
            check(during < 2.0 * before + 6, what, during);
        }
        Params p = base(kChamber);
        Run r(6);
        r.go(p, 1.0, tone);
        for (int s = 0; s < kNumSpaces; ++s) { p.space = (s + 3) % kNumSpaces; r.go(p, 0.8, tone); }
        check(finite_all(r), "every change of space: finite", 0);
        check(click_ratio(r, 1.0, 5.8) < 25, "  no clicks (worst spike ratio)", click_ratio(r, 1.0, 5.8));
    }
    printf("wild but bounded\n");
    {
        Params p = base(kCollapse);
        p.base[kOverlap] = 1.f;
        Run r(12);
        for (int k = 0; k < 6; ++k) {
            r.go(p, 0.15, noise);
            r.go(p, 1.5, silence);
        }
        check(finite_all(r), "Collapse at full Overlap: finite", 0);
        check(peakabs(r, 0, 12) < 0.95, "  under the limiter's ceiling", peakabs(r, 0, 12));
        check(r.e.collapses() > 0, "  it collapses", r.e.collapses());
        check(db(rms2(r, 8, 10)) > -40, "  and sustains itself (loop gain past unity)", db(rms2(r, 8, 10)));
        // the wet follower feeding the decay
        p = base(kCollapse);
        p.mode = kWet;
        p.amt[kOverlap] = 1.f;
        p.amt[kSize] = -1.f;
        p.base[kOverlap] = 0.7f;
        Run q(10);
        q.go(p, 0.5, noise);
        q.go(p, 9.0, silence);
        check(finite_all(q) && peakabs(q, 0, 10) < 0.95, "Wet follower on the decay: finite, bounded", peakabs(q, 0, 10));
        // random everything every block for 60 s, loud noise in
        srand(1234);
        Run z(61);
        float u[BLK];
        for (int b = 0; b < 60 * SR / BLK; ++b) {
            if (rand() % 8 == 0) {
                Params pr = base(rand() % kNumSpaces);
                for (int d = 0; d < kNumDest; ++d) { pr.base[d] = (rand() % 1001) / 1000.f; pr.amt[d] = (rand() % 2001) / 1000.f - 1.f; }
                pr.rise = 0.002f + (rand() % 1000) / 200.f;
                pr.fall = 0.01f + (rand() % 1000) / 100.f;
                pr.threshold = (rand() % 1001) / 1000.f;
                pr.mode = rand() % kNumModes;
                pr.swell = rand() % 3;
                pr.burst = rand() % 3;
                pr.clear = rand() % 40 == 0 ? rand() : z.e.flushing();
                pr.freeze = rand() % 3 == 0;
                pr.reverse = rand() % 2 == 0;
                z.e.set(pr);
            }
            for (int i = 0; i < BLK; ++i) u[i] = noise(b * BLK + i, 0) * (b % 300 < 150 ? 1.f : 0.f);
            z.e.process(u, u, z.L + z.n, z.R + z.n, z.E + z.n, BLK);
            z.n += BLK;
        }
        check(finite_all(z), "random everything for 60 s: finite", 0);
        check(peakabs(z, 0, 60) < 1.95, "  bounded (dry 1 + wet 0.9)", peakabs(z, 0, 60));
        check(z.e.nan_resets() == 0, "  never needed the safety reset", z.e.nan_resets());
    }
    printf("cpu\n");
    {
        Params p = base(kMist);
        p.reverse = true;
        p.amt[kSize] = 0.5f;
        Run r(31);
        const clock_t c0 = clock();
        r.go(p, 30.0, noise);
        const double secs = (double)(clock() - c0) / CLOCKS_PER_SEC;
        printf("  info 30 s of Mist (reverse pre-delay, size modulation) in %.3f s = %.2f %% of one core\n", secs,
               100.0 * secs / 30.0);
#if defined(__arm__)
        // the armhf build runs under qemu here (emulated, ~25x slower): the time is information only
        printf("  info (armhf: timing under emulation, not checked)\n");
#else
        check(secs < 30.0 * 0.25, "faster than a quarter of real time here", secs);
#endif
    }
}

static void write_wav(const char* path, const float* l, const float* r, int n) {
    FILE* f = fopen(path, "wb");
    if (!f) return;
    const int ch = 2, bits = 32, br = SR * ch * 4, data = n * ch * 4;
    fwrite("RIFF", 1, 4, f);
    int v = 36 + data; fwrite(&v, 4, 1, f);
    fwrite("WAVEfmt ", 1, 8, f);
    v = 16; fwrite(&v, 4, 1, f);
    short s = 3; fwrite(&s, 2, 1, f);
    s = ch; fwrite(&s, 2, 1, f);
    v = SR; fwrite(&v, 4, 1, f);
    v = br; fwrite(&v, 4, 1, f);
    s = ch * 4; fwrite(&s, 2, 1, f);
    s = bits; fwrite(&s, 2, 1, f);
    fwrite("data", 1, 4, f);
    fwrite(&data, 4, 1, f);
    for (int i = 0; i < n; ++i) { fwrite(&l[i], 4, 1, f); fwrite(&r[i], 4, 1, f); }
    fclose(f);
}

int main(int argc, char** argv) {
    if (argc >= 3 && !strcmp(argv[1], "render")) {
        Params p = base();
        double secs = 6, freezeAt = -1, clearAt = -1, swellAt = -1, burstAt = -1, sizeAt = -1, size2 = 1;
        char in[32] = "impulse";
        for (int i = 3; i < argc; ++i) {
            const char* eq = strchr(argv[i], '=');
            if (!eq) continue;
            const int kl = (int)(eq - argv[i]);
            const double v = atof(eq + 1);
            #define K(name) (kl == (int)strlen(name) && !strncmp(argv[i], name, kl))
            if (K("in")) { strncpy(in, eq + 1, 31); in[31] = 0; }
            else if (K("secs")) secs = v;
            else if (K("space")) p.space = (int)v;
            else if (K("start")) p.base[kStart] = (float)v;
            else if (K("size")) p.base[kSize] = (float)v;
            else if (K("density")) p.base[kDensity] = (float)v;
            else if (K("overlap")) p.base[kOverlap] = (float)v;
            else if (K("blend")) p.base[kBlend] = (float)v;
            else if (K("window")) p.base[kWindow] = (float)v;
            else if (K("a_start")) p.amt[kStart] = (float)v;
            else if (K("a_size")) p.amt[kSize] = (float)v;
            else if (K("a_density")) p.amt[kDensity] = (float)v;
            else if (K("a_overlap")) p.amt[kOverlap] = (float)v;
            else if (K("a_blend")) p.amt[kBlend] = (float)v;
            else if (K("a_window")) p.amt[kWindow] = (float)v;
            else if (K("rise")) p.rise = (float)v;
            else if (K("fall")) p.fall = (float)v;
            else if (K("thr")) p.threshold = (float)v;
            else if (K("mode")) p.mode = (int)v;
            else if (K("reverse")) p.reverse = v > 0.5;
            else if (K("freeze_at")) freezeAt = v;
            else if (K("clear_at")) clearAt = v;
            else if (K("swell_at")) swellAt = v;
            else if (K("burst_at")) burstAt = v;
            else if (K("size_at")) sizeAt = v;
            else if (K("size2")) size2 = v;
        }
        Run r(secs + 1);
        float a[BLK];
        for (int s = 0; s + BLK <= (int)(secs * SR); s += BLK) {
            const double t = (double)s / SR;
            Params q = p;
            q.freeze = freezeAt >= 0 && t >= freezeAt;
            q.clear = clearAt >= 0 && t >= clearAt;
            q.swell = swellAt >= 0 && t >= swellAt;
            q.burst = burstAt >= 0 && t >= burstAt;
            if (sizeAt >= 0 && t >= sizeAt) q.base[kSize] = (float)size2;
            r.e.set(q);
            for (int i = 0; i < BLK; ++i) {
                const int k = s + i;
                float x = 0.f;
                if (!strcmp(in, "impulse")) x = k == SR / 10 ? 1.f : 0.f;
                else if (!strcmp(in, "noise")) x = k < SR / 2 ? 0.5f * noise(k, 0) : 0.f;
                else if (!strcmp(in, "sine")) x = 0.4f * (float)sin(2 * PI * 330 * k / SR);
                else if (!strcmp(in, "clicks")) x = (k % (SR / 2)) < 48 ? 0.5f * (float)sin(PI * (k % (SR / 2)) / 48.0) : 0.f;
                else if (!strcmp(in, "burst")) x = (k % (2 * SR)) < SR / 10 ? 0.6f * noise(k, 0) : 0.f;
                a[i] = x;
            }
            r.e.process(a, a, r.L + r.n, r.R + r.n, r.E + r.n, BLK);
            r.n += BLK;
        }
        printf("rms 0.5-1 s %.1f dB, 2-3 s %.1f dB, peak %.3f, collapses %d, env end %.3f\n", db(rms2(r, 0.5, 1)),
               db(rms2(r, 2, 3)), peakabs(r, 0, secs), r.e.collapses(), r.E[r.n - 1]);
        write_wav(argv[2], r.L, r.R, r.n);
        return 0;
    }
    printf("Billow core tests\n");
    tests();
    printf("%d checks, %d failures\n", checks, fails);
    return fails ? 1 : 0;
}
