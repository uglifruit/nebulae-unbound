// Tests of the Vessel core (src/core/vessel.*), SC-free; built and run by tools/specsnap_build.sh (native + qemu).
//   test_vessel                         the checks
//   test_vessel render out.wav k=v ...  a render for tuning (mono float WAV of voice `voice`, or `mix` = all + the
//                                       machines): type=0..4 freq P (held) or pump= (rate), secs, tension, air,
//                                       relief, volume, open
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "vessel.h"

static int fails = 0, checks = 0;
static void check(bool ok, const char* what, double v) {
    ++checks;
    if (!ok) ++fails;
    printf("  %s %s (%.6g)\n", ok ? "ok  " : "FAIL", what, v);
}

static const int SR = 48000, BLK = 64;
static const double PI = 3.14159265358979323846;
static const char* NAMES[5] = {"reed", "flue", "free reed", "whistle", "squealer"};

static vessel::Params base() {
    vessel::Params p;
    for (int c = 0; c < 2; ++c) { p.pump[c] = 0; p.vent[c] = 0; p.volume[c] = 1; }
    p.connect = 0; p.leak = 0.02f; p.relief = 0; p.tension = 1; p.air = 0.3f;
    for (int k = 0; k < vessel::kVoices; ++k) { p.freq[k] = 220; p.open[k] = 0; p.chamber[k] = 0; p.type[k] = k; }
    return p;
}

struct Run {
    vessel::Engine e;
    float vo[vessel::kVoices][BLK], mo[2][BLK];
    float* vp[vessel::kVoices];
    float* mp[2];
    Run() {
        e.init(SR);
        for (int k = 0; k < vessel::kVoices; ++k) vp[k] = vo[k];
        mp[0] = mo[0]; mp[1] = mo[1];
    }
    // runs `secs`, holding chamber 0 at `hold` if >= 0; y gets voice `voice` (or the mix if voice < 0)
    const float* in_ = 0;   // an audio input (as long as the run), or none
    int go(const vessel::Params& p, double secs, double hold, int voice, float* y, int at = 0) {
        e.set(p);
        const int n = (int)(secs * SR);
        for (int s = 0; s < n; s += BLK) {
            if (hold >= 0) e.set_pressure(0, (float)hold);
            e.process(in_ ? in_ + s : 0, vp, mp, BLK);
            if (y)
                for (int i = 0; i < BLK && s + i < n; ++i) {
                    double m = 0;
                    if (voice >= 0) m = vo[voice][i];
                    else { for (int k = 0; k < vessel::kVoices; ++k) m += vo[k][i]; m += mo[0][i] + mo[1][i]; }
                    y[at + s + i] = (float)m;
                }
        }
        return n;
    }
};

static double rms(const float* y, int a, int b) {
    double s = 0;
    for (int i = a; i < b; ++i) s += (double)y[i] * y[i];
    return sqrt(s / (b > a ? b - a : 1));
}

static bool finite_all(const float* y, int n) {
    for (int i = 0; i < n; ++i) if (!(y[i] == y[i]) || fabs(y[i]) > 1e3) return false;
    return true;
}

// the strongest frequency in [lo, hi] by a direct DFT scan (coarse then fine)
static double peak(const float* y, int a, int b, double lo, double hi) {
    double best = 0, bf = lo;
    for (int pass = 0; pass < 2; ++pass) {
        const double step = pass == 0 ? (hi - lo) / 400 : (hi - lo) / 400 / 50;
        const double f0 = pass == 0 ? lo : bf - (hi - lo) / 400, f1 = pass == 0 ? hi : bf + (hi - lo) / 400;
        best = 0;
        for (double f = f0; f <= f1; f += step) {
            double re = 0, im = 0;
            const double w = 2 * PI * f / SR;
            for (int i = a; i < b; i += 1) { re += y[i] * cos(w * i); im += y[i] * sin(w * i); }
            const double m = re * re + im * im;
            if (m > best) { best = m; bf = f; }
        }
    }
    return bf;
}

static void write_wav(const char* path, const float* y, int n) {
    FILE* fh = fopen(path, "wb");
    if (!fh) { printf("can't write %s\n", path); exit(1); }
    const unsigned int data = n * 4, riff = 36 + data, sr = SR, br = SR * 4, fmt = 16;
    const unsigned short tag = 3, ch = 1, align = 4, bits = 32;
    fwrite("RIFF", 1, 4, fh); fwrite(&riff, 4, 1, fh); fwrite("WAVEfmt ", 1, 8, fh); fwrite(&fmt, 4, 1, fh);
    fwrite(&tag, 2, 1, fh); fwrite(&ch, 2, 1, fh); fwrite(&sr, 4, 1, fh); fwrite(&br, 4, 1, fh);
    fwrite(&align, 2, 1, fh); fwrite(&bits, 2, 1, fh); fwrite("data", 1, 4, fh); fwrite(&data, 4, 1, fh);
    fwrite(y, 4, n, fh);
    fclose(fh);
}

static void tests() {
    float* y = (float*)malloc(sizeof(float) * SR * 12);

    printf("[chambers]\n");
    {
        Run r;
        vessel::Params p = base();
        p.pump[0] = 1.0f;
        r.go(p, 2, -1, 0, 0);
        const double p0 = r.e.pressure(0);
        check(fabs(p0 - 2.0) < 0.1, "pumping 1 / s for 2 s into a closed chamber of volume 1: about 2", p0);
        p.pump[0] = 0;
        r.go(p, 2, -1, 0, 0);
        const double p1 = r.e.pressure(0);
        check(p1 > 0.9 * p0 && p1 < p0, "left alone, it holds (only the slow leak) (after 2 s / before)", p1 / p0);
        p.vent[0] = 1;
        r.go(p, 1, -1, 0, 0);
        check(r.e.pressure(0) < 0.1 * p1, "the vent wide open: drained within a second (after / before)",
              r.e.pressure(0) / p1);
        // the valve between them
        Run c;
        vessel::Params q = base();
        q.pump[0] = 2;
        c.go(q, 1, -1, 0, 0);
        q.pump[0] = 0;
        q.connect = 1;
        c.go(q, 1, -1, 0, 0);
        check(fabs(c.e.pressure(0) - c.e.pressure(1)) < 0.1 && c.e.pressure(1) > 0.8,
              "the connecting valve open: the chambers share (A - B after 1 s)", c.e.pressure(0) - c.e.pressure(1));
    }

    printf("[voices: thresholds and pitch]\n");
    for (int t = 0; t < vessel::kNumTypes; ++t) {
        char msg[200];
        vessel::Params p = base();
        p.type[0] = t; p.open[0] = 1; p.freq[0] = 220;
        Run lo;
        lo.go(p, 2, 0.12, 0, y);
        const double rl = rms(y, SR, 2 * SR);
        Run hi;
        hi.go(p, 2, 0.8, 0, y);
        const double rh = rms(y, SR, 2 * SR);
        snprintf(msg, sizeof msg, "%s: silent (or breath) below its threshold, sounding above (rms at P 0.8 / 0.12)", NAMES[t]);
        check(rh > 0.02 && rh > 8 * rl, msg, rh / (rl + 1e-9));
        check(finite_all(y, 2 * SR), "  finite", rh);
        if (t != vessel::kSquealer) {
            const double f = peak(y, SR, SR + SR / 2, 100, 500);
            const double cents = 1200 * log2(f / 220);
            snprintf(msg, sizeof msg, "  %s at P 0.8 sounds near its pitch (cents off 220 Hz)", NAMES[t]);
            check(fabs(cents) < 60, msg, cents);
        }
    }

    printf("[overblowing, squealing]\n");
    {
        vessel::Params p = base();
        p.type[0] = vessel::kFlue; p.open[0] = 1; p.freq[0] = 220;
        Run a;
        a.go(p, 1.5, 3.0, 0, y);
        const double f = peak(y, SR / 2, SR + SR / 2, 150, 1200);
        check(f > 330, "flue: pressed hard (P 3) it overblows (strongest frequency, Hz)", f);
        p.type[0] = vessel::kSquealer;
        Run s1, s2;
        s1.go(p, 1.5, 0.5, 0, y);
        const double f1 = peak(y, SR / 2, SR + SR / 2, 50, 2000);
        s2.go(p, 1.5, 1.5, 0, y);
        const double f2 = peak(y, SR / 2, SR + SR / 2, 50, 2000);
        check(f2 > f1 * 1.3, "squealer: its pitch climbs with the pressure (Hz at P 1.5 / at P 0.5)", f2 / f1);
        p.type[0] = vessel::kWhistle;
        Run w1, w2;
        w1.go(p, 1.5, 0.8, 0, y);
        const double g1 = peak(y, SR / 2, SR + SR / 2, 100, 1200);
        w2.go(p, 1.5, 2.0, 0, y);
        const double g2 = peak(y, SR / 2, SR + SR / 2, 100, 1200);
        check(g2 > g1 * 1.8, "whistle: past its upper threshold it jumps up a register (Hz ratio)", g2 / g1);
    }

    printf("[input]\n");
    {
        vessel::Params p = base();
        p.type[0] = vessel::kFlue; p.open[0] = 1; p.freq[0] = 220; p.air = 0;
        float* in = (float*)calloc(SR * 2, sizeof(float));
        for (int i = SR / 2; i < SR * 2; i += SR / 4) in[i] = 0.5f;   // clicks
        Run r;
        r.in_ = in;
        r.go(p, 2, 0.1, 0, y);
        const double ri = rms(y, SR / 2, 2 * SR);
        Run q;
        q.go(p, 2, 0.1, 0, y);
        const double rq = rms(y, SR / 2, 2 * SR);
        check(ri > 5 * rq && ri > 1e-4, "the input rings an open pipe below its speaking pressure (rms with / without)", ri / (rq + 1e-12));
        free(in);
    }

    printf("[stealing]\n");
    {
        vessel::Params p = base();
        p.type[0] = vessel::kReed; p.type[1] = vessel::kFlue; p.open[0] = 1; p.pump[0] = 0.6f;
        Run r;
        r.go(p, 6, -1, 0, y);
        const double pa = r.e.pressure(0);
        const double ra = rms(y, 5 * SR, 6 * SR);
        p.open[1] = 1;
        r.go(p, 4, -1, 0, y);
        const double pb = r.e.pressure(0);
        const double rb = rms(y, 3 * SR, 4 * SR);
        check(pb < 0.8 * pa, "a second valve opens on the same pump: the pressure sags (after / before)", pb / pa);
        check(rb < ra, "  and the first voice gives way (rms after / before)", rb / (ra + 1e-9));
    }

    printf("[safety valve]\n");
    {
        vessel::Params p = base();
        p.relief = 1.5f; p.pump[0] = 4;
        Run r;
        double mx = 0;
        for (int i = 0; i < 40; ++i) { r.go(p, 0.05, -1, 0, 0); mx = fmax(mx, r.e.pressure(0)); }
        check(mx < 2.2 && mx > 1.4, "pumped hard: the safety valve caps the pressure near its set point (peak)", mx);
        check(r.e.relief_clicks(0) >= 5, "  and chatters on its seat (clicks in 2 s)", r.e.relief_clicks(0));
    }

    printf("[robustness]\n");
    {
        unsigned int s = 99;
        bool ok = true;
        double worst = 0;
        for (int t = 0; t < 40; ++t) {
            #define RND() ((s = s * 1664525u + 1013904223u), (double)(s >> 8) / 16777216.0)
            vessel::Params p = base();
            for (int c = 0; c < 2; ++c) {
                p.pump[c] = (float)(RND() * 6); p.vent[c] = (float)(RND() < 0.5 ? 0 : RND());
                p.volume[c] = (float)(0.1 + RND() * 5);
            }
            p.connect = (float)RND(); p.leak = (float)(RND() * 0.5); p.relief = (float)(RND() < 0.3 ? 0 : 0.5 + RND() * 3);
            p.tension = (float)(0.5 + RND() * 1.5); p.air = (float)RND();
            for (int k = 0; k < vessel::kVoices; ++k) {
                p.type[k] = (int)(RND() * 5); p.open[k] = (float)(RND() < 0.4 ? 0 : RND());
                p.freq[k] = (float)(30 * pow(2, RND() * 7)); p.chamber[k] = RND() < 0.5;
            }
            Run r;
            const int n = r.go(p, 0.6, -1, -1, y);
            if (!finite_all(y, n)) ok = false;
            for (int i = 0; i < n; ++i) worst = fmax(worst, fabs(y[i]));
        }
        check(ok, "40 random settings: finite", 0);
        check(worst < 20, "and bounded (largest sample of the mix)", worst);
    }
    free(y);
}

int main(int argc, char** argv) {
    if (argc >= 3 && !strcmp(argv[1], "render")) {
        vessel::Params p = base();
        double P = 0.8, secs = 3, pump = -1;
        int voice = 0;
        p.open[0] = 1;
        for (int i = 3; i < argc; ++i) {
            const char* eq = strchr(argv[i], '=');
            if (!eq) continue;
            const double v = atof(eq + 1);
            const int kl = (int)(eq - argv[i]);
            #define K(name) (kl == (int)strlen(name) && !strncmp(argv[i], name, kl))
            if (K("type")) p.type[0] = (int)v;
            else if (K("freq")) p.freq[0] = (float)v;
            else if (K("P")) P = v;
            else if (K("pump")) pump = v;
            else if (K("secs")) secs = v;
            else if (K("tension")) p.tension = (float)v;
            else if (K("air")) p.air = (float)v;
            else if (K("relief")) p.relief = (float)v;
            else if (K("volume")) p.volume[0] = (float)v;
            else if (K("open")) p.open[0] = (float)v;
            else if (K("voice")) voice = (int)v;
            else if (K("flj")) vessel::tune(0, v);
            else if (K("flg")) vessel::tune(1, v);
            else if (K("rb")) vessel::tune(2, v);
            else if (K("fll")) vessel::tune(3, v);
        }
        if (pump >= 0) { p.pump[0] = (float)pump; P = -1; }
        float* y = (float*)malloc(sizeof(float) * (int)(secs * SR + BLK));
        Run r;
        const int n = r.go(p, secs, P, voice, y);
        printf("rms %.4g  P %.3f  peak %.1f Hz\n", rms(y, n / 2, n), r.e.pressure(0), peak(y, n / 2, n / 2 + SR / 2, 40, 3000));
        write_wav(argv[2], y, n);
        return 0;
    }
    printf("Vessel core tests\n");
    tests();
    printf("%d checks, %d failures\n", checks, fails);
    return fails ? 1 : 0;
}
