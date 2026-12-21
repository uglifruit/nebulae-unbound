// SpecBands core (see bands.h). MIT. The arithmetic follows tools/spectral.py (05_spectral) line by line; where
// Pd needed a workaround (clip~ steps, tables read a frame late) this uses the plain operation. Like Pd's (a cubic
// atan, a cosine table), the angle maths is approximate and cheap: libm's atan2f/sinf/cosf cost more than both FFTs.
#include "bands.h"

#include <math.h>
#include <string.h>

#include "pffft.h"

namespace specbands {

namespace {

const size_t kAlign = 64;
const float kTwoPi = 6.28318530717959f;
const float kPi = 3.14159265358979f;
const float kDeclick = 0.35f;       // per-frame easing of each bin's band gate (~95 % in 7 frames = 75 ms)
const float kLowHz = 190.f;         // bins up to ~190 Hz share band 0
const float kTiny = 1e-15f;         // flush: decaying stores and gates never reach denormals
Shared g_shared = {0, 0, 0, 0};

inline float ffloor(float x) {      // |x| < 2^31
    const int i = (int)x;
    return (float)(i - (x < (float)i));
}
inline float wrap1(float x) { return x - ffloor(x); }              // [0, 1)
inline float princ(float x) { return x - ffloor(x + 0.5f); }       // [-0.5, 0.5)

// atan2(y, x) / 2pi in [0, 1): an odd minimax polynomial for atan on [0, 1] (max error 1e-5 rad; 05_spectral's
// cubic: 0.005 rad), then the octant reflections
inline float atan2_turns(float y, float x) {
    const float ax = fabsf(x), ay = fabsf(y);
    const float mx = ax > ay ? ax : ay, mn = ax > ay ? ay : ax;
    if (mx == 0.f) return 0.f;
    const float a = mn / mx, s = a * a;
    float r = a * (0.99997726f + s * (-0.33262347f + s * (0.19354346f + s * (-0.11643287f +
                                                                        s * (0.05265332f - 0.01172120f * s)))));
    if (ay > ax) r = 1.57079633f - r;
    if (x < 0.f) r = kPi - r;
    if (y < 0.f) r = -r;
    r *= 1.f / kTwoPi;
    return r < 0.f ? r + 1.f : r;
}

// cos and sin of 2 pi t (t in turns, any value): reduced to [-1/4, 1/4], Taylor to x^9 / x^10 (error < 4e-6)
inline void sincos_turns(float t, float& c, float& s) {
    float u = t - ffloor(t + 0.5f);           // [-0.5, 0.5)
    float sign = 1.f;
    if (u > 0.25f) { u = 0.5f - u; sign = -1.f; }
    else if (u < -0.25f) { u = -0.5f - u; sign = -1.f; }
    const float x = kTwoPi * u, x2 = x * x;
    s = x * (1.f + x2 * (-1.f / 6 + x2 * (1.f / 120 + x2 * (-1.f / 5040 + x2 * (1.f / 362880)))));
    c = sign * (1.f + x2 * (-0.5f + x2 * (1.f / 24 + x2 * (-1.f / 720 + x2 * (1.f / 40320 - x2 * (1.f / 3628800))))));
}

// sine-window kernel |W(d)| (main lobe only): |cos(pi d) / (1 - 4 d^2)|, pi/4 at |d| = 0.5
inline float kernel(float d) {
    const float a = fabsf(d);
    if (a >= 1.5f) return 0.f;
    const float q = 1.f - 4.f * a * a;
    if (fabsf(q) < 1e-3f) return kPi * 0.25f;
    float c, s;
    sincos_turns(0.5f * a, c, s);
    return fabsf(c / q);
}

size_t padded(size_t count, size_t elem) {
    size_t b = count * elem;
    return (b + kAlign - 1) / kAlign * kAlign;
}

char* align_up(void* p) {
    uintptr_t u = (reinterpret_cast<uintptr_t>(p) + kAlign - 1) & ~(uintptr_t)(kAlign - 1);
    return reinterpret_cast<char*>(u);
}

const int kFulls = 9;       // in x2, acc x2, fb x2, sp x2, work
const int kHalves = 14;     // M F P php A mk cur, x2
const int kBandArrays = 6;  // tL tR sL sR effL effR

}  // namespace

bool init_shared() {
    Shared& s = g_shared;
    if (s.fft) return true;
    s.n = kN;
    s.fft = pffft_new_setup(s.n, PFFFT_REAL);
    s.window = static_cast<float*>(pffft_aligned_malloc(sizeof(float) * s.n));
    s.lband = static_cast<float*>(pffft_aligned_malloc(sizeof(float) * (s.n / 2 + 1)));
    if (!s.fft || !s.window || !s.lband) {
        destroy_shared();
        return false;
    }
    for (int j = 0; j < s.n; ++j)
        s.window[j] = (float)sin(M_PI * (j + 0.5) / s.n);
    // 05_spectral's sp_L: 0 up to bin LOWMERGE, then log(k / LOWMERGE) / log((n/2) / LOWMERGE), capped at 1. The
    // bin of 190 Hz is taken at 48 kHz (8 at 2048) whatever the rate, so the band layout is the instrument's own.
    const int low = (int)(kLowHz * s.n / 48000.f);
    const double span = log((s.n / 2.0) / low);
    for (int k = 0; k <= s.n / 2; ++k)
        s.lband[k] = k <= low ? 0.f : (float)fmin(1.0, log((double)k / low) / span);
    return true;
}

void destroy_shared() {
    Shared& s = g_shared;
    if (s.fft) pffft_destroy_setup(s.fft);
    if (s.window) pffft_aligned_free(s.window);
    if (s.lband) pffft_aligned_free(s.lband);
    s.fft = 0;
    s.window = 0;
    s.lband = 0;
    s.n = 0;
}

const Shared* shared() { return g_shared.fft ? &g_shared : 0; }

size_t Engine::bytes(int n) {
    return kAlign + kFulls * padded(n, sizeof(float)) + kHalves * padded(n / 2 + 1, sizeof(float)) +
           kBandArrays * padded(kBands, sizeof(float));
}

void Engine::init(void* block, const Shared* sh, uint32_t seed) {
    sh_ = sh;
    p_ = Params();
    q_ = p_;
    n_ = sh->n;
    hop_ = n_ / kOverlap;
    pos_ = 0;
    step_ = hop_ / kSlices;
    pending_ = false;
    capNow_ = false;
    char* p = align_up(block);
    char* start = p;
    const size_t full = padded(n_, sizeof(float)), half = padded(n_ / 2 + 1, sizeof(float)),
                 nb = padded(kBands, sizeof(float));
    float** fulls[kFulls] = {&in_[0], &in_[1], &acc_[0], &acc_[1], &fb_[0], &fb_[1], &sp_[0], &sp_[1], &work_};
    for (int i = 0; i < kFulls; ++i) { *fulls[i] = reinterpret_cast<float*>(p); p += full; }
    float** halves[kHalves] = {&M_[0], &M_[1], &F_[0], &F_[1], &P_[0], &P_[1], &php_[0], &php_[1],
                               &A_[0], &A_[1], &mk_[0], &mk_[1], &cur_[0], &cur_[1]};
    for (int i = 0; i < kHalves; ++i) { *halves[i] = reinterpret_cast<float*>(p); p += half; }
    float** bandsv[kBandArrays] = {&tL_, &tR_, &sL_, &sR_, &eff_[0], &eff_[1]};
    for (int i = 0; i < kBandArrays; ++i) { *bandsv[i] = reinterpret_cast<float*>(p); p += nb; }
    memset(start, 0, p - start);
    rng_ = seed ? seed : 0x9E3779B9u;
    nrng_ = rng_ ^ 0x6A09E667u;
    if (!nrng_) nrng_ = 1;
    ns_ = 16.f;
    u_ = 0.f;
    mean_ = 0.f;
    thr_ = 0.f;
    nb_ = 16;
    first_ = true;      // the first tick snaps the smoothed states to their targets
    reroll_ = false;
    cap_ = 0;
    lastSemis_ = 0.f;
    since_ = 1000;
    rs_ = false;
    hops_ = 0;
    refill();
}

float Engine::rand01() {
    uint32_t x = rng_;
    x ^= x << 13; x ^= x >> 17; x ^= x << 5;
    rng_ = x;
    return (float)(x >> 8) * (1.f / 16777216.f);
}

float Engine::noise() {
    uint32_t x = nrng_;
    x ^= x << 13; x ^= x >> 17; x ^= x << 5;
    nrng_ = x;
    return (float)(x >> 8) * (2.f / 16777216.f) - 1.f;
}

void Engine::refill() {
    for (int b = 0; b < kBands; ++b) {
        tL_[b] = rand01();
        tR_[b] = rand01();
    }
}

void Engine::process(const float* inL, const float* inR, float* outL, float* outR, int frames) {
    const int tail = n_ - hop_;
    for (int i = 0; i < frames; ++i) {
        const float xl = inL[i], xr = inR[i];
        const float wl = acc_[0][pos_], wr = acc_[1][pos_];
        in_[0][tail + pos_] = xl;
        in_[1][tail + pos_] = xr;
        outL[i] = wl;
        outR[i] = wr;
        ++pos_;
        if (pos_ == hop_) {
            boundary();
            pos_ = 0;
        } else if (hops_ > 0 && pos_ % step_ == 0) {     // (no frame to work on before the first boundary)
            slice(pos_ / step_);
        }
    }
}

// the hop boundary: overlap-add the frame finished over the last hop, take the next frame's input (this is slice 0)
void Engine::boundary() {
    const float* w = sh_->window;
    const int tail = n_ - hop_;
    const float s = 1.f / (2.f * n_);        // the inverse FFT's gain n, and sum(w^2) = 2 at overlap 4
    for (int c = 0; c < 2; ++c) {
        float* acc = acc_[c];
        memmove(acc, acc + hop_, sizeof(float) * tail);
        memset(acc + tail, 0, sizeof(float) * hop_);
        if (pending_) {
            const float* y = fb_[c];
            for (int j = 0; j < n_; ++j)
                acc[j] += y[j] * w[j] * s;
        }
        float* in = in_[c];
        float* x = fb_[c];
        for (int j = 0; j < n_; ++j)
            x[j] = in[j] * w[j];
        memmove(in, in + hop_, sizeof(float) * tail);
    }
    pending_ = false;
    ++hops_;
}

void Engine::slice(int s) {
    switch (s) {
    case 1:
        // this frame's controls, pitch reseed timing, re-capture, the band tick; then both forward FFTs
        q_ = p_;
        if (fabsf(q_.semis - lastSemis_) > 1e-6f) {
            lastSemis_ = q_.semis;
            since_ = 0;
        } else if (since_ < 1000) {
            ++since_;
        }
        rs_ = since_ >= 4 && since_ <= 5;   // 40 ms after Pitch settles, for 2 frames
        capNow_ = cap_ > 0;
        if (cap_ > 0) --cap_;
        tick();
        pffft_transform_ordered(sh_->fft, fb_[0], sp_[0], work_, PFFFT_FORWARD);
        pffft_transform_ordered(sh_->fft, fb_[1], sp_[1], work_, PFFFT_FORWARD);
        break;
    case 2: analyse(0); break;
    case 3: analyse(1); break;
    case 4: synthesise(0); break;
    case 5: synthesise(1); break;
    case 6: pffft_transform_ordered(sh_->fft, sp_[0], fb_[0], work_, PFFFT_BACKWARD); break;
    case 7:
        pffft_transform_ordered(sh_->fft, sp_[1], fb_[1], work_, PFFFT_BACKWARD);
        pending_ = true;
        break;
    default: break;
    }
}

// one band tick per frame, as 05_spectral's [pd bands]: maybe re-roll -> smoothing -> band count + drift -> the
// 128-band pass (smooth, stats, gates against the previous tick's threshold) -> the threshold for the next tick
void Engine::tick() {
    const Params& p = q_;
    const float fr = (p.sr > 0 ? p.sr : 48000.f) / hop_;       // frames per second (93.75)
    // re-roll: Reset, or at random (start: off below 0.1, then a mean interval of 3 s .. every tick)
    float rr = 0.f;
    if (p.start >= 0.1f) rr = expf(((p.start - 0.1f) / 0.9f - 1.f) * logf(3.f * fr));
    if (rr > 0.f && rand01() < rr) reroll_ = true;
    if (reroll_) {
        refill();
        reroll_ = false;
    }
    // smoothing: window below 0.1 = snap, then tau 50 ms .. 3 s
    float lp = 0.f;
    if (p.window >= 0.1f) lp = expf(-1.f / (0.05f * powf(60.f, (p.window - 0.1f) / 0.9f) * fr));
    if (first_) lp = 0.f;
    // band count 4 .. 128, smoothed
    const float sz = p.size < 0.f ? 0.f : (p.size > 1.f ? 1.f : p.size);
    const float nt = 4.f * expf(sz * logf(32.f));
    ns_ = nt + (ns_ - nt) * lp;
    int n = (int)(ns_ + 0.5f);
    nb_ = n < 4 ? 4 : (n > kBands ? kBands : n);
    // drift: 16 d |d| cycles per second, d = speed - 0.5; positive Speed = the pattern rises
    const float d = p.speed - 0.5f;
    u_ = wrap1(u_ - 16.f / fr * d * fabsf(d));
    // the pass
    const float spread = p.spread < 0.f ? 0.f : (p.spread > 1.f ? 1.f : p.spread);
    float sum = 0.f, dev = 0.f;
    for (int b = 0; b < kBands; ++b) {
        const float sl = tL_[b] + (sL_[b] - tL_[b]) * lp;
        const float sr = tR_[b] + (sR_[b] - tR_[b]) * lp;
        sL_[b] = sl;
        sR_[b] = sr;
        sum += sl;
        dev += fabsf(sl - mean_);
        const float mr = (1.f - spread) * sl + spread * sr;
        if (p.flat) {
            eff_[0][b] = 1.f;
            eff_[1][b] = 1.f;
        } else {
            eff_[0][b] = sl >= thr_ ? 1.414f * sl : 0.f;     // sqrt(2) makes up the level lost to the shut bands
            eff_[1][b] = mr >= thr_ ? 1.414f * mr : 0.f;
        }
    }
    mean_ = sum / kBands;
    float spr = 4.33f * dev / kBands;
    spr = spr < 0.03125f ? 0.03125f : (spr > 1.f ? 1.f : spr);
    thr_ = mean_ + (0.5f - p.density) * spr;
    first_ = false;
}

// analysis + store of one channel (sp_[c], ordered: [0] DC, [1] Nyquist, then re/im pairs)
void Engine::analyse(int c) {
    const int half = n_ / 2;
    const float* sp = sp_[c];
    float *M = M_[c], *F = F_[c], *P = P_[c], *php = php_[c], *cur = cur_[c];
    const bool g = q_.gather && !capNow_;               // gathering
    const bool nfz = !(q_.freeze && !capNow_);          // the store follows the live frame
    const bool hold = q_.seal || g;                     // held bins advance at their stored frequency
    const float fr = (q_.sr > 0 ? q_.sr : 48000.f) / hop_;
    // gather decay per frame (-60 dB in 60^decay s), none while frozen
    const float dk = q_.decay < 0.f ? 0.f : (q_.decay > 1.f ? 1.f : q_.decay);
    const float d = q_.freeze ? 1.f : expf(-6.9078f / (expf(dk * logf(60.f)) * fr));
    for (int k = 1; k < half; ++k) {
        const float re = sp[2 * k], im = sp[2 * k + 1];
        const float m = sqrtf(re * re + im * im);
        const float p = atan2_turns(im, re);
        // true frequency in bins from the phase advance over one hop (k/4 turns expected)
        const float f = k + 4.f * princ(p - php[k] - 0.25f * (k & 3));
        php[k] = p;
        const float hk = (k & 1) ? 0.5f : 0.f;          // frame-centred storage: a windowed partial's bins alternate
        const float Mo = M[k], Fo = F[k];
        const float Md = Mo * d;
        const bool sel = m > Md;
        float nM, nF;
        if (g) { nM = sel ? m : Md; nF = sel ? f : Fo; }
        else if (nfz) { nM = m; nF = f; }
        else { nM = Mo; nF = Fo; }
        const bool live = g ? sel : nfz;
        const float nP = (!live && hold) ? wrap1(P[k] + hk + 0.25f * nF) : p;
        M[k] = nM < kTiny ? 0.f : nM;
        F[k] = nF;
        P[k] = wrap1(nP - hk);
        cur[k] = nP;
    }
    M[0] = M[half] = 0.f;
}

// synthesis of one channel into sp_[c]: unpitched = the store, pitched = peak-locked; band mask; texture
void Engine::synthesise(int c) {
    const int half = n_ / 2;
    float* sp = sp_[c];
    const float *M = M_[c], *F = F_[c], *P = P_[c], *cur = cur_[c];
    float *A = A_[c], *mk = mk_[c];
    const float* eff = eff_[c];
    const float* lband = sh_->lband;
    const bool pitched = q_.semis >= 0.05f || q_.semis <= -0.05f;
    float r = 1.f, ir = 1.f, off = 0.f;
    int win = 1;
    if (pitched) {
        r = exp2f(q_.semis / 12.f);
        ir = 1.f / r;
        int lv = (int)(1.9999f - q_.semis / 12.f);
        lv = lv < 1 ? 1 : (lv > kLevels ? kLevels : lv);
        win = 1 << lv;                                   // 2^lv >= 2/r bins, centred on k/r
        off = (float)(1 << (lv - 1)) - 0.5f;
    }
    const bool cpz = pitched && !rs_;                   // accumulate at r*F (else take the source phase)
    const float tex = 0.5f * (q_.overlap < 0.f ? 0.f : (q_.overlap > 1.f ? 1.f : q_.overlap));
    const float u = u_;
    const float nbf = (float)nb_;
    for (int k = 1; k < half; ++k) {
        const float hk = (k & 1) ? 0.5f : 0.f;
        float mag, phi;
        if (!pitched) {
            mag = M[k];
            phi = cur[k];
        } else {
            // the loudest bin J of [j, j + win) (the leftmost on ties), j = floor(k/r - off)
            int j = (int)ffloor(k * ir - off);
            if (j < 0) j = 0;
            int J = j;
            float best = -1.f;
            const int jend = j + win;
            for (int i = j; i < jend; ++i) {
                const float mi = i < half ? M[i] : 0.f;
                if (mi > best) { best = mi; J = i; }
            }
            if (J >= half || best <= 0.f) {
                mag = 0.f;
                phi = A[k];
            } else {
                const float Fj = F[J];
                const float inc = 0.25f * r * Fj;           // turns per hop at the new frequency
                mag = best * kernel(k - r * Fj) / fmaxf(kernel(J - Fj), 0.5f);
                phi = cpz ? wrap1(A[k] + inc) : wrap1(P[J] + hk);
            }
        }
        A[k] = phi;
        // band mask: eff[n * wrap(L + u)], eased per bin
        int bi = (int)(nbf * wrap1(lband[k] + u));
        bi = bi < 0 ? 0 : (bi >= kBands ? kBands - 1 : bi);
        float mkv = mk[k] + kDeclick * (eff[bi] - mk[k]);
        if (mkv < kTiny && mkv > -kTiny) mkv = 0.f;
        mk[k] = mkv;
        const float gm = mag * mkv;
        float cs, sn;
        sincos_turns(phi + tex * noise(), cs, sn);
        sp[2 * k] = gm * cs;
        sp[2 * k + 1] = gm * sn;
    }
    sp[0] = 0.f;
    sp[1] = 0.f;
}

}  // namespace specbands
