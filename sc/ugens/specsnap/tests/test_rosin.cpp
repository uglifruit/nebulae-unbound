// Tests of the Rosin core (src/core/rosin.*), SC-free; built and run by tools/specsnap_build.sh (native + qemu).
//   test_rosin                      the checks
//   test_rosin render out.wav k=v.. a render for tuning (mono float WAV): mat=string|bowl|plate|wood, f0, beta,
//                                   vb, fn (fn2: a linear sweep to it), secs, mus, mud, v0, rough, cslack, cfreq,
//                                   cdamp, t60, attack (s, the bow's ramp in), release (s: bow off at that time)
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "rosin.h"

static int fails = 0, checks = 0;
static void check(bool ok, const char* what, double v) {
    ++checks;
    if (!ok) ++fails;
    printf("  %s %s (%.6g)\n", ok ? "ok  " : "FAIL", what, v);
}

static const int SR = 48000;
static const int BLK = 64;
static const double PI = 3.14159265358979323846;

struct Setup {
    const char* mat;
    double f0, beta, vb, fn, fn2, secs, mus, mud, v0, rough, roughHz, cslack, cfreq, cdamp, t60, attack, release;
};

static Setup defaults() {
    Setup s;
    s.mat = "string"; s.f0 = 196; s.beta = 0.13; s.vb = 0.1; s.fn = 0.1; s.fn2 = -1; s.secs = 2; s.mus = 0.8;
    s.mud = 0.3; s.v0 = 0.02; s.rough = 0; s.roughHz = 2000; s.cslack = 0; s.cfreq = 40; s.cdamp = 0.05; s.t60 = 2;
    s.attack = 0.03; s.release = -1;
    return s;
}

static const char* g_modes_file = 0;   // render: modes=<file> (5 lines of 16: freq, sigma, phi, out, cn)

static bool modes_from_file(float* f, float* sig, float* phi, float* out, float* cn) {
    if (!g_modes_file) return false;
    FILE* fh = fopen(g_modes_file, "r");
    if (!fh) { printf("can't read %s\n", g_modes_file); exit(1); }
    float* rows[5] = {f, sig, phi, out, cn};
    for (int r = 0; r < 5; ++r)
        for (int k = 0; k < rosin::kModes; ++k)
            if (fscanf(fh, "%f", &rows[r][k]) != 1) { printf("bad modes file\n"); exit(1); }
    fclose(fh);
    return true;
}

static void modes(const Setup& s, float* f, float* sig, float* phi, float* out, float* cn) {
    if (modes_from_file(f, sig, phi, out, cn)) return;
    static const double bowl[8] = {1, 2.76, 5.40, 8.93, 13.34, 18.64, 24.8, 31.9};
    static const double plate[16] = {1, 1.58, 2.24, 2.87, 3.32, 4.03, 4.61, 5.19, 5.73, 6.41, 7.12, 7.68, 8.39,
                                     9.05, 9.81, 10.6};
    static const double wood[16] = {1, 2.57, 3.97, 5.33, 6.89, 8.20, 9.71, 11.3, 12.6, 14.1, 15.8, 17.2, 18.9,
                                    20.3, 22.1, 23.6};
    double mx = 0;
    for (int k = 0; k < rosin::kModes; ++k) {
        double r, t, o;
        if (!strcmp(s.mat, "bowl")) {
            r = bowl[k / 2] * (1 + ((k & 1) ? 0.002 : -0.002));
            t = 4.0 / (1 + 0.4 * (k / 2)); o = 1.0 / (1 + 0.3 * (k / 2));
        } else if (!strcmp(s.mat, "plate")) {
            r = plate[k]; t = 1.6 / (1 + 0.04 * k); o = pow(k + 1.0, -0.25);
        } else if (!strcmp(s.mat, "wood")) {
            r = wood[k]; t = 0.22 / (1 + 0.3 * k); o = pow(k + 1.0, -1.1);
        } else {
            const double b = 0.00002;
            r = (k + 1) * sqrt((1 + b * (k + 1) * (k + 1)) / (1 + b));
            t = 1.0 / (1 + 0.06 * k); o = pow(k + 1.0, -0.5);
        }
        f[k] = (float)(s.f0 * r);
        const double t60 = s.t60 * t;
        sig[k] = (float)(6.9078 / t60);
        const double rr = !strcmp(s.mat, "string") ? (k + 1) : r;
        phi[k] = (float)(0.08 + 0.92 * fabs(sin(PI * rr * s.beta)));
        if (k == 0 && phi[k] < 0.6f) phi[k] = 0.6f;
        if (f[k] > 16000) { phi[k] = 0; o = 0; }
        if (phi[k] > mx) mx = phi[k];
        out[k] = (float)o;
        cn[k] = (float)(2 * (1 - exp(-sig[k] / (double)SR)));
    }
    for (int k = 0; k < rosin::kModes; ++k) phi[k] = (float)(phi[k] / mx);
}

static rosin::Contact contact(const Setup& s, double vb, double fn) {
    rosin::Contact c;
    c.vb = (float)vb; c.fn = (float)fn; c.mus = (float)s.mus; c.mud = (float)s.mud; c.v0 = (float)s.v0;
    c.rough = (float)s.rough; c.roughHz = (float)s.roughHz; c.cSlack = (float)s.cslack; c.cFreq = (float)s.cfreq;
    c.cDamp = (float)s.cdamp;
    return c;
}

// renders s into y (mono, even + odd); returns the number of samples
static int render(const Setup& s, float* y, int maxn, float* slip = 0) {
    rosin::Body b;
    b.init(SR);
    float f[16], sig[16], phi[16], out[16], cn[16];
    modes(s, f, sig, phi, out, cn);
    b.set_modes(f, sig, phi, out, cn, 16);
    int total = (int)(s.secs * SR);
    if (total > maxn) total = maxn;
    float o0[BLK], o1[BLK];
    for (int p = 0; p < total; p += BLK) {
        const double t = (double)p / SR;
        double env = s.attack > 0 ? t / s.attack : 1;
        if (env > 1) env = 1;
        if (s.release >= 0 && t >= s.release) env = 0;
        const double fn = s.fn2 >= 0 ? s.fn + (s.fn2 - s.fn) * t / s.secs : s.fn;
        b.set_contact(contact(s, s.vb * env, fn * (env > 0 ? 1 : 0)));
        const int m = total - p < BLK ? total - p : BLK;
        b.process(0, 0, o0, o1, m);
        for (int i = 0; i < m; ++i) y[p + i] = o0[i] + o1[i];
        if (slip) slip[p / BLK] = b.slip_fraction();
    }
    return total;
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

static double rms(const float* y, int a, int b) {
    double s = 0;
    for (int i = a; i < b; ++i) s += (double)y[i] * y[i];
    return sqrt(s / (b - a > 0 ? b - a : 1));
}

// the fundamental by autocorrelation over [a, b), searched in [lo, hi] Hz; *clar = the normalised peak
static double pitch(const float* y, int a, int b, double lo, double hi, double* clar) {
    const int l0 = (int)(SR / hi), l1 = (int)(SR / lo);
    double best = -1, bl = 0, e0 = 0;
    for (int i = a; i < b; ++i) e0 += (double)y[i] * y[i];
    double prev = 0, cur = 0;
    double* r = (double*)calloc(l1 + 2, sizeof(double));
    for (int l = l0 - 1; l <= l1 + 1; ++l) {
        double s = 0;
        for (int i = a; i < b - l; ++i) s += (double)y[i] * y[i + l];
        r[l] = s;
    }
    for (int l = l0; l <= l1; ++l) {
        prev = r[l - 1]; cur = r[l];
        if (cur > best && cur >= prev && cur >= r[l + 1]) { best = cur; bl = l; }
    }
    // parabolic interpolation
    const int L = (int)bl;
    double lag = bl;
    if (L > l0 && L < l1) {
        const double d = r[L - 1] - 2 * r[L] + r[L + 1];
        if (d != 0) lag = L + 0.5 * (r[L - 1] - r[L + 1]) / d;
    }
    *clar = e0 > 0 ? best / e0 : 0;
    free(r);
    return lag > 0 ? SR / lag : 0;
}

static double rnd(unsigned int* r) { *r = *r * 1664525u + 1013904223u; return (double)(*r >> 8) / 16777216.0; }

static bool finite_all(const float* y, int n) {
    for (int i = 0; i < n; ++i) if (!(y[i] == y[i]) || fabs(y[i]) > 1e6) return false;
    return true;
}

static void tests() {
    const int MAX = SR * 6;
    float* y = (float*)malloc(MAX * sizeof(float));
    float slip[MAX / BLK + 1];

    printf("[passive]\n");
    {
        // a strike into a body with no bow rings and decays at the modes' loss
        rosin::Body b;
        b.init(SR);
        Setup s = defaults();
        float f[16], sig[16], phi[16], out[16], cn[16];
        modes(s, f, sig, phi, out, cn);
        b.set_modes(f, sig, phi, out, cn, 16);
        b.set_contact(contact(s, 0, 0));
        float ext[BLK] = {0}, o0[BLK], o1[BLK];
        ext[0] = 1.0f;
        b.process(ext, 0, o0, o1, BLK);
        const double e0 = b.energy();
        ext[0] = 0;
        for (int i = 0; i < SR / BLK; ++i) b.process(ext, 0, o0, o1, BLK);   // 1 s
        const double e1 = b.energy();
        check(e0 > 0 && e1 < e0 * 0.1 && e1 > e0 * 1e-4, "a strike rings and decays (energy after 1 s / at the start)",
              e1 / e0);
        // the fundamental's ring: velocity 1 x phi after an impulse of 1 (the Ringz convention)
        rosin::Body c;
        c.init(SR);
        float ph1[16] = {1}, o1w[16] = {1}, z[16] = {0}, f1[16] = {440}, s1[16] = {6.9078f / 2};
        c.set_modes(f1, s1, ph1, o1w, z, 1);
        c.set_contact(contact(s, 0, 0));
        float e2[BLK] = {1}, a0[BLK], a1[BLK];
        c.process(e2, 0, a0, a1, BLK);
        double pk = 0;
        for (int i = 0; i < BLK; ++i) pk = fmax(pk, fabs(a0[i]));
        check(fabs(pk - 1) < 0.08, "an impulse of 1 rings a mode at about 1 (as Ringz)", pk);
        // and a sine at the mode's frequency, height h, holds it at h / (2 sigma / sr): the Ringz peak gain
        rosin::Body d;
        d.init(SR);
        d.set_modes(f1, s1, ph1, o1w, z, 1);
        d.set_contact(contact(s, 0, 0));
        double mx = 0;
        for (int p = 0; p < SR * 10; p += BLK) {
            float e3[BLK];
            for (int i = 0; i < BLK; ++i) e3[i] = (float)(0.001 * sin(2 * PI * 440 * (p + i) / SR));
            d.process(e3, 0, a0, a1, BLK);
            if (p > SR * 9) for (int i = 0; i < BLK; ++i) mx = fmax(mx, fabs(a0[i]));
        }
        const double want = 0.001 * SR / (2 * s1[0]);
        check(fabs(mx / want - 1) < 0.03, "a steady sine at the mode holds it at sr / (2 sigma) x its height", mx / want);
    }

    printf("[bowed string]\n");
    {
        Setup s = defaults();
        const int n = render(s, y, MAX, slip);
        double clar;
        const double f = pitch(y, SR, n, 100, 400, &clar);
        const double cents = 1200 * log2(f / 196);
        check(finite_all(y, n), "finite", 0);
        check(fabs(cents) < 15, "a steady bow sounds the string's pitch (cents off 196 Hz)", cents);
        check(clar > 0.9, "periodic (Helmholtz motion: autocorrelation peak)", clar);
        double sf = 0;
        for (int i = SR / BLK; i < n / BLK; ++i) sf += slip[i];
        sf /= (n / BLK - SR / BLK);
        check(sf > 0.03 && sf < 0.6, "it sticks and slips (share of samples slipping)", sf);
        const double r1 = rms(y, SR, n);
        Setup s2 = s; s2.vb = 0.2; s2.fn = 0.2;
        render(s2, y, MAX);
        const double r2 = rms(y, SR, n);
        check(fabs(20 * log10(r2 / r1) - 6) < 2, "twice the bow speed and pressure: about +6 dB", 20 * log10(r2 / r1));
        // pressure flattens the pitch (Schelleng / the friction curve): heavier = lower, never sharper
        Setup s3 = s; s3.fn = 0.4;
        render(s3, y, MAX);
        const double fh = pitch(y, SR, n, 100, 400, &clar);
        check(fabs(1200 * log2(fh / f)) < 25, "pressing four times harder keeps the pitch (cents vs the light bow)",
              1200 * log2(fh / f));
    }

    printf("[skate and release]\n");
    {
        Setup s = defaults();
        s.fn = 0.002;                         // far too light: it skates
        const int n = render(s, y, MAX);
        double clar;
        pitch(y, SR, n, 100, 400, &clar);
        const double rs = rms(y, SR, n);
        Setup s2 = defaults();
        render(s2, y, MAX);
        const double rt = rms(y, SR, n);
        check(rs < rt * 0.3, "a bow far too light skates: quieter than a tone", rs / rt);
        // the bow lifted: it rings on at the natural loss (energy falls, never grows)
        Setup s3 = defaults();
        s3.secs = 3; s3.release = 1.5;
        const int n3 = render(s3, y, MAX);
        const double a = rms(y, (int)(1.6 * SR), (int)(1.8 * SR)), b2 = rms(y, (int)(2.6 * SR), (int)(2.8 * SR));
        check(b2 < a && b2 > a * 0.01, "lifted, it rings on and fades (rms 1 s later / just after)", b2 / a);
        check(finite_all(y, n3), "finite", 0);
    }

    printf("[compliant contact: creaks]\n");
    {
        Setup s = defaults();
        s.mat = "wood"; s.f0 = 180; s.vb = 0.02; s.fn = 0.4; s.cslack = 0.002; s.cfreq = 150; s.secs = 3; s.t60 = 1;
        const int n = render(s, y, MAX, slip);
        check(finite_all(y, n), "finite", 0);
        // creaks: bursts. The 10 ms envelope's peaks well above its median
        const int W = SR / 100, nw = n / W;
        double env[400];
        int m = 0;
        for (int i = 1; i < nw && m < 400; ++i) env[m++] = rms(y, i * W, (i + 1) * W);
        double mx = 0, sum = 0;
        for (int i = 0; i < m; ++i) { mx = fmax(mx, env[i]); sum += env[i]; }
        const double mean = sum / m;
        check(mx > 3 * mean, "slow and heavy through a soft contact: bursts (10 ms peak / mean)", mx / mean);
        double sf = 0;
        for (int i = SR / BLK; i < n / BLK; ++i) sf += slip[i];
        sf /= (n / BLK - SR / BLK);
        check(sf < 0.25, "mostly stuck between slips (share of samples slipping)", sf);
    }

    printf("[robustness]\n");
    {
        // random settings: always finite and bounded
        unsigned int r = 12345;
        #define RND() rnd(&r)
        double worst = 0;
        bool ok = true;
        const char* mats[4] = {"string", "bowl", "plate", "wood"};
        for (int t = 0; t < 40; ++t) {
            Setup s = defaults();

            s.mat = mats[t % 4];
            s.f0 = 30 * pow(2, RND() * 7);
            s.beta = 0.02 + 0.46 * RND();
            s.vb = RND() * 0.5;
            s.fn = RND() * RND() * 2;
            s.mus = 0.3 + RND(); s.mud = s.mus * RND();
            s.v0 = 0.001 + RND() * 0.1;
            s.rough = RND();
            s.cslack = RND() < 0.5 ? 0 : RND() * 0.02;
            s.cfreq = 5 + RND() * 200;
            s.t60 = 0.05 + RND() * 20;
            s.secs = 0.5;
            const int n = render(s, y, MAX);
            if (!finite_all(y, n)) ok = false;
            for (int i = 0; i < n; ++i) worst = fmax(worst, fabs(y[i]));
        }
        check(ok, "40 random settings: finite", 0);
        check(worst < 50, "and bounded (largest sample)", worst);
    }
    free(y);
}

int main(int argc, char** argv) {
    if (argc >= 3 && !strcmp(argv[1], "render")) {
        Setup s = defaults();
        for (int i = 3; i < argc; ++i) {
            char k[64];
            const char* eq = strchr(argv[i], '=');
            if (!eq || eq - argv[i] >= 63) continue;
            memcpy(k, argv[i], eq - argv[i]);
            k[eq - argv[i]] = 0;
            const double v = atof(eq + 1);
            if (!strcmp(k, "mat")) s.mat = eq + 1;
            else if (!strcmp(k, "modes")) g_modes_file = eq + 1;
            #define P(name) else if (!strcmp(k, #name)) s.name = v;
            P(f0) P(beta) P(vb) P(fn) P(fn2) P(secs) P(mus) P(mud) P(v0) P(rough) P(roughHz) P(cslack) P(cfreq)
            P(cdamp) P(t60) P(attack) P(release)
        }
        const int maxn = (int)(s.secs * SR) + 1;
        float* y = (float*)malloc(maxn * sizeof(float));
        float* slip = (float*)malloc((maxn / BLK + 2) * sizeof(float));
        const int n = render(s, y, maxn, slip);
        double sf = 0;
        for (int i = 0; i < n / BLK; ++i) sf += slip[i];
        double clar;
        const double f = pitch(y, n / 2, n, 20, 2000, &clar);
        printf("rms %.4g  peak-ish pitch %.2f Hz  clarity %.3f  slip %.3f\n", rms(y, n / 2, n), f, clar,
               sf / (n / BLK));
        write_wav(argv[2], y, n);
        return 0;
    }
    printf("Rosin core tests\n");
    tests();
    printf("%d checks, %d failures\n", checks, fails);
    return fails ? 1 : 0;
}
