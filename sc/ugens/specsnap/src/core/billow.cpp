// Billow: the engine (see billow.h). SC-free, no allocation, no C++ runtime.
#include "billow.h"

#include <math.h>
#include <string.h>

namespace billow {

namespace {
const double kPi = 3.14159265358979323846;

// the six spaces (docs/BILLOW.md "Spaces")
//   delays (ms at scale 1) | scale lo, hi | inDiff, loopDiff | mod ms, Hz | jitter ms, Hz | damp | house | rot Hz |
//   erode, collapse | glide cap | wet
const SpaceDef kSpaces[kNumSpaces] = {
    // Cavern: enormous, dark, slowly dissipating; long lines, heavy input diffusion, a slow gentle drift
    {{61, 73, 89, 103, 127, 149, 167, 191}, 0.4f, 2.5f, 1.0f, 0.5f, 0.25f, 0.12f, 0.f, 0.f, 0.55f, 0.f, 0.f,
     0.f, 0.f, 0.08f, 1.35f},
    // Mist: highly diffused and modulated, almost granular; strong in-loop diffusion, LFO + random wander
    {{23, 29, 37, 43, 53, 61, 71, 79}, 0.3f, 2.2f, 1.0f, 0.72f, 0.9f, 0.9f, 1.2f, 3.f, 0.8f, 0.f, 0.f,
     0.f, 0.f, 0.1f, 1.35f},
    // Chamber: short, dense, metallic; short lines, Householder (each line keeps much of itself), bright, still
    {{3.1f, 4.3f, 5.9f, 7.1f, 8.9f, 10.3f, 12.7f, 14.9f}, 0.35f, 3.0f, 0.5f, 0.25f, 0.f, 0.f, 0.f, 0.f, 1.2f, 1.f,
     0.f, 0.f, 0.f, 0.1f, 1.05f},
    // Labyrinth: lines spread from 17 ms to 0.3 s, a slow rotation of the matrix: echoes that recirculate and smear
    {{17, 41, 67, 97, 139, 181, 233, 293}, 0.25f, 1.8f, 0.7f, 0.45f, 0.4f, 0.3f, 0.f, 0.f, 0.75f, 0.f, 0.07f,
     0.f, 0.f, 0.1f, 1.35f},
    // Erosion: degraded and saturated; each line through a wandering sample-rate reducer, truncation and drive,
    // with tape-like wow and flutter
    {{31, 43, 59, 71, 89, 107, 131, 157}, 0.3f, 2.5f, 0.7f, 0.5f, 1.5f, 0.35f, 0.5f, 6.f, 0.5f, 0.f, 0.f,
     1.f, 0.f, 0.2f, 1.5f},
    // Collapse: unstable and nonlinear; its energy warps its size, it collapses when loud and blooms again
    {{37, 47, 59, 79, 97, 113, 139, 163}, 0.3f, 2.5f, 0.8f, 0.55f, 0.6f, 0.5f, 0.3f, 2.f, 0.8f, 0.f, 0.f,
     0.f, 1.f, 0.3f, 1.35f},
};
const char* kNames[kNumSpaces] = {"Cavern", "Mist", "Chamber", "Labyrinth", "Erosion", "Collapse"};

// in-loop allpass lengths at 48 kHz (scaled with the rate): 1.4 .. 5.2 ms
const int kApLen[kLines] = {199, 263, 337, 419, 491, 571, 661, 751};
// the input diffuser: 4 stages, each delaying 8 channels by different amounts, shuffling them, flipping some
// polarities and mixing them all (Hadamard): one click in becomes thousands of echoes within the span. Each stage's
// share of the span (shortest first) and each channel's place within its stage (one channel per stage at 0: the
// early sound starts with the input, faint, and thickens):
const double kDiffShare[kDiffStages] = {0.08, 0.14, 0.24, 0.54};
const double kDiffFrac[kDiffStages][kLines] = {
    {0.62, 0.19, 0.94, 0.37, 0.0, 0.71, 0.48, 0.83},
    {0.33, 0.88, 0.0, 0.57, 0.76, 0.24, 0.97, 0.45},
    {0.91, 0.41, 0.66, 0.0, 0.29, 0.79, 0.52, 0.17},
    {0.14, 0.73, 0.39, 0.86, 0.58, 0.0, 0.68, 0.27}};
const int kDiffPerm[kDiffStages][kLines] = {
    {3, 6, 1, 4, 7, 2, 5, 0}, {5, 2, 7, 0, 3, 6, 1, 4}, {6, 3, 0, 5, 2, 7, 4, 1}, {1, 4, 7, 2, 5, 0, 3, 6}};
const float kDiffSign[kDiffStages][kLines] = {
    {1, -1, 1, 1, -1, 1, -1, -1}, {-1, 1, 1, -1, 1, -1, -1, 1}, {1, 1, -1, 1, -1, -1, 1, -1},
    {-1, 1, -1, -1, 1, 1, -1, 1}};
const double kDiffMin = 0.008;      // s: the shortest span
const double kDiffMax = 0.17;       // s: each diffuser channel's buffer
const float kTapL[kLines] = {1.f, -1.f, -1.f, 1.f, 1.f, 1.f, -1.f, -1.f};
const float kTapR[kLines] = {1.f, 1.f, -1.f, -1.f, -1.f, 1.f, 1.f, -1.f};
const float kBurstSign[kLines] = {1.f, -1.f, 1.f, 1.f, -1.f, 1.f, -1.f, -1.f};

const double kMaxLine = 0.7;        // seconds: the longest a line may glide to
const double kPreMax = 1.0;         // seconds of forward pre-delay
const double kGlideTau = 0.08;      // s: a line's glide towards its target (small moves)
const double kVelTau = 0.01;        // s: the glide's rate itself is smoothed (no corners in the pitch)
const double kTransCap = 0.35;      // the glide cap for 0.6 s after a change of space
const double kPdCap = 0.25;         // the forward pre-delay's glide cap
const double kBurstLevel = 0.25;     // (0.8 until 2026-12-31: the owner found the hit loud; -10 dB)
const double kInject = 0.5;
const double kEarly = 0.5;          // the diffused input straight to the wet

int pow2_at_least(double x) {
    int p = 1;
    while (p < x && p < (1 << 26)) p <<= 1;
    return p;
}

inline float clip01(float x) { return x < 0.f ? 0.f : (x > 1.f ? 1.f : x); }
inline double clipd(double x, double lo, double hi) { return x < lo ? lo : (x > hi ? hi : x); }

// 4-point Hermite read, d samples behind position w (d >= 2: every point already written)
// linear read (the diffuser: its delays only glide with the span)
inline float rdl(const float* b, int mask, int w, double d) {
    const double r = (double)w - d;
    const double fl = floor(r);
    const int i = (int)fl;
    const float f = (float)(r - fl);
    const float x0 = b[i & mask], x1 = b[(i + 1) & mask];
    return x0 + f * (x1 - x0);
}

inline float rd(const float* b, int mask, int len, int w, double d) {
    const double r = (double)w - d + (double)len;
    const int i = (int)r;
    const float f = (float)(r - (double)i);
    const float xm1 = b[(i - 1) & mask], x0 = b[i & mask], x1 = b[(i + 1) & mask], x2 = b[(i + 2) & mask];
    const float c1 = 0.5f * (x1 - xm1);
    const float c2 = xm1 - 2.5f * x0 + 2.f * x1 - 0.5f * x2;
    const float c3 = 0.5f * (x2 - xm1) + 1.5f * (x0 - x1);
    return ((c3 * f + c2) * f + c1) * f + x0;
}

// the bound: linear to 1, then a smooth knee towards 2 (slope 1 at the knee)
inline float sat(float x) {
    const float a = fabsf(x);
    if (a <= 1.f) return x;
    const float t = a - 1.f;
    const float y = 1.f + t / (1.f + t);
    return x < 0.f ? -y : y;
}

// the wet's ceiling: linear to 0.6, then a tanh knee towards 0.95 (slope 1 and no curvature at the knee: no corner
// even in the slope's slope, so a loud pure tone bending into it does not tick)
inline double knee(double x) {
    const double a = fabs(x);
    if (a <= 0.6) return x;
    const double y = 0.6 + 0.35 * tanh((a - 0.6) / 0.35);
    return x < 0 ? -y : y;
}

// sin(pi p), p in 0..1 (Bhaskara: within 0.2 %)
inline double sinpi01(double p) {
    const double q = p * (1.0 - p);
    return 16.0 * q / (5.0 - 4.0 * q);
}
}  // namespace

const SpaceDef& space_def(int s) { return kSpaces[s < 0 ? 0 : (s >= kNumSpaces ? kNumSpaces - 1 : s)]; }
const char* space_name(int s) { return kNames[s < 0 ? 0 : (s >= kNumSpaces ? kNumSpaces - 1 : s)]; }

float predelay_s(float start) { const float x = clip01(start); return (float)kPreMax * x * x; }
float rt60_s(float overlap) { return 0.2f * powf(300.f, clip01(overlap)); }
float damp_hz(float window, float k) {
    float f = 18000.f * powf(0.035f, clip01(window)) * k;
    return f < 200.f ? 200.f : (f > 20000.f ? 20000.f : f);
}
float thr_db(float threshold) { return -54.f + 48.f * clip01(threshold); }
float scale_of(const SpaceDef& d, float size) { return d.scaleLo * powf(d.scaleHi / d.scaleLo, clip01(size)); }

size_t Engine::bytes(double sr) {
    const size_t P = (size_t)pow2_at_least(2.1 * kPreMax * sr);
    const size_t L = (size_t)pow2_at_least((kMaxLine + 0.05) * sr);
    const size_t A = (size_t)pow2_at_least(0.016 * sr);
    const size_t Q = (size_t)pow2_at_least(kDiffMax * sr);
    return (2 * P + kLines * L + kLines * A + kDiffStages * kLines * Q) * sizeof(float);
}

void Engine::init(void* mem, double sr_) {
    sr = sr_ > 1000.0 ? sr_ : 48000.0;
    P = pow2_at_least(2.1 * kPreMax * sr);
    L = pow2_at_least((kMaxLine + 0.05) * sr);
    A = pow2_at_least(0.016 * sr);
    Q = pow2_at_least(kDiffMax * sr);
    qMask = Q - 1;
    pMask = P - 1;
    lMask = L - 1;
    aMask = A - 1;
    float* m = (float*)mem;
    for (int c = 0; c < 2; ++c) { pre[c] = m; m += P; }
    for (int i = 0; i < kLines; ++i) { line[i] = m; m += L; }
    for (int i = 0; i < kLines; ++i) { ap[i] = m; m += A; }
    for (int i = 0; i < kDiffStages * kLines; ++i) { dif[i] = m; m += Q; }
    const double k = sr / 48000.0;
    for (int i = 0; i < kLines; ++i) apLen[i] = (int)(kApLen[i] * k + 0.5);
    seed = 0x2545F491u;
    havePrm = false;
    memset(&prm, 0, sizeof(prm));
    reset();
}

double Engine::white() {
    seed = seed * 1664525u + 1013904223u;
    return (double)(int)seed * (1.0 / 2147483648.0);
}

void Engine::clear_memory() {
    memset(pre[0], 0, (size_t)(2 * P + kLines * L + kLines * A + kDiffStages * kLines * Q) * sizeof(float));
}

void Engine::reset() {
    clear_memory();
    reset_state();
}

// everything but the memory (which init() and reset() clear): the first set() only needs this, so the 4.2 MB are
// cleared once at load, not again in the first audio block
void Engine::reset_state() {
    w = pw = aw = qw = 0;
    cur = kSpaces[prm.space >= 0 && prm.space < kNumSpaces ? prm.space : 0];
    trans = 0;
    const SpaceDef& d = cur;
    const double sc = scale_of(d, havePrm ? prm.base[kSize] : 0.5f);
    for (int i = 0; i < kLines; ++i) {
        D[i] = clipd(d.delayMs[i] * 0.001 * sr * sc, 8.0, kMaxLine * sr);
        V[i] = 0;
        lp[i] = 0;
        const double ph = 2.0 * kPi * (0.13 + 0.37 * i);
        lfoC[i] = cos(ph);
        lfoS[i] = sin(ph);
        jit[i] = jitT[i] = 0;
        hold[i] = 0;
        holdPh[i] = 0;
        wander[i] = 0;
        g0[i] = g1[i] = 0;
    }
    rot = 0;
    pdD = pdV = 0;
    pdD = havePrm ? clipd(predelay_s(prm.base[kStart]) * sr, 3.0, kPreMax * sr) : 3.0;
    revPh[0] = 0;
    revPh[1] = 0.5;
    revW[0] = revW[1] = 0.04 * sr;
    revMix = (havePrm && prm.reverse) ? 1 : 0;
    env = follow = ar = 0;
    arStage = 0;
    levIn = levWet = 0;
    armed = true;
    frz = (havePrm && prm.freeze) ? 1 : 0;
    flushG = 1;
    flushLeft = 0;
    bEnv = 0;
    bAtt = 0;
    bLp = 0;
    dcx[0] = dcx[1] = dcy[0] = dcy[1] = 0;
    toneL = toneR = 0;
    lim = 1;
    cE = 0;
    cState = 0;
    cHold = 0;
    mixA = havePrm ? 0.5 * kPi * clip01(prm.base[kBlend]) : 0;
    gLa_ = 0;
    {
        const double dens = havePrm ? clip01(prm.base[kDensity]) : 0.5;
        double dmin = D[0];
        for (int i = 1; i < kLines; ++i) dmin = D[i] < dmin ? D[i] : dmin;
        spanA_ = span = clipd(dmin * cur.inDiff * (1.3 + 0.5 * dens), kDiffMin * sr,
                              (Q - 8) / kDiffShare[kDiffStages - 1]);
    }
    ca_ = 1;
    modDa_ = cur.modMs * 0.001 * sr * sqrt(sc);
    erodeA_ = cur.erode;
    hwA_ = cur.house;
    wgA_ = cur.wet * 0.8;
    nCollapse = 0;
}

void Engine::set(const Params& p) {
    if (!havePrm) {
        prm = p;
        havePrm = true;
        lastSwell = p.swell;
        lastBurst = p.burst;
        lastClear = p.clear;
        lastSpace = p.space;
        nNan = 0;
        reset_state();
        return;
    }
    prm = p;
}

// the space's character follows its row in the table (blended over ~80 ms after a change)
void Engine::apply_space(int n) {
    const int s = prm.space < 0 ? 0 : (prm.space >= kNumSpaces ? kNumSpaces - 1 : prm.space);
    if (s != lastSpace) {
        lastSpace = s;
        trans = 0.6;
    }
    if (trans > 0) trans -= n / sr;
    const SpaceDef& t = kSpaces[s];
    const float a = (float)(1.0 - exp(-n / (0.08 * sr)));
#define BL(f) cur.f += (t.f - cur.f) * a
    BL(scaleLo); BL(scaleHi); BL(inDiff); BL(loopDiff); BL(modMs); BL(modHz); BL(jitMs); BL(jitHz); BL(damp);
    BL(house); BL(rotHz); BL(erode); BL(collapse); BL(cap); BL(wet);
#undef BL
    for (int i = 0; i < kLines; ++i) cur.delayMs[i] = t.delayMs[i];
}

// the envelope over this block (the levels measured in the last one)
void Engine::dynamics(int n) {
    const double dt = n / sr;
    const double dbIn = 20.0 * log10(levIn + 1e-9), dbWet = 20.0 * log10(levWet + 1e-9);
    const double thr = thr_db(prm.threshold);
    const int mode = prm.mode < 0 ? 0 : (prm.mode >= kNumModes ? kNumModes - 1 : prm.mode);
    const double rise = prm.rise > 0.001f ? prm.rise : 0.001, fall = prm.fall > 0.001f ? prm.fall : 0.001;
    double tgt = 0;
    if (mode == kInput) tgt = clipd((dbIn - thr) / 36.0, 0, 1);
    else if (mode == kWet) tgt = clipd((dbWet - thr) / 36.0, 0, 1);
    const double tau = (tgt > follow ? rise : fall) / 2.2;
    follow += (tgt - follow) * (1.0 - exp(-dt / tau));
    if (prm.swell != lastSwell) {
        lastSwell = prm.swell;
        arStage = 1;
    }
    if (mode == kTriggered) {
        if (armed && dbIn > thr) {
            arStage = 1;
            armed = false;
        }
        if (dbIn < thr - 6.0) armed = true;
    }
    if (mode == kCycling && arStage == 0) arStage = 1;
    if (arStage == 1) {
        ar += dt / rise;
        if (ar >= 1) { ar = 1; arStage = 2; }
    } else if (arStage == 2) {
        ar -= dt / fall;
        if (ar <= 0) { ar = 0; arStage = (mode == kCycling) ? 1 : 0; }
    }
    env = (mode == kInput || mode == kWet) ? clipd(follow + ar, 0, 1) : ar;
}

void Engine::process(const float* inL, const float* inR, float* outL, float* outR, float* envOut, int n) {
    if (!havePrm) {
        for (int k = 0; k < n; ++k) outL[k] = outR[k] = envOut[k] = 0.f;
        return;
    }
    // ---- the block's events --------------------------------------------------------------------------------------
    if (prm.burst != lastBurst) {
        lastBurst = prm.burst;
        bAtt = (int)(0.003 * sr);
    }
    const SpaceDef& tdef = space_def(prm.space);
    double maxD = 0;
    for (int i = 0; i < kLines; ++i) maxD = D[i] > maxD ? D[i] : maxD;
    if (prm.clear != lastClear) {
        lastClear = prm.clear;
        // everything in the tank and the pre-delay drains while the loop and the input are shut
        const double pd = prm.reverse ? 2.0 * (revW[0] > revW[1] ? revW[0] : revW[1]) : pdD;
        flushLeft = (int)(maxD + A + Q + pd + 0.05 * sr);
    }
    apply_space(n);
    const double envStart = env;
    dynamics(n);
    // ---- the modulated values ------------------------------------------------------------------------------------
    float eff[kNumDest];
    for (int d = 0; d < kNumDest; ++d) eff[d] = clip01(prm.base[d] + prm.amt[d] * (float)env);
    const double frzT = prm.freeze ? 1.0 : 0.0;
    // Collapse: the tank's energy warps its size; once loud it collapses (a short decay) until it is quiet again
    const double cw = cur.collapse * (1.0 - frz);
    if (cState == 0 && cE > 0.06 && cw > 0.05) {
        cState = 1;
        cHold = 0.08;
        ++nCollapse;
    } else if (cState == 1) {
        cHold -= n / sr;
        if ((cHold <= 0 && cE < 0.0012) || cw <= 0.05) cState = 0;
    }
    const double warp = 1.0 + 0.6 * cw * clipd(2.0 * sqrt(cE), 0, 1);
    const double scale = scale_of(tdef, eff[kSize]) * warp;
    // the LFO's depth follows the lines' current (gliding) length, not the target: no jump when Size jumps
    const double curScale = D[kLines - 1] / (cur.delayMs[kLines - 1] * 0.001 * sr);
    const double modD1 = cur.modMs * 0.001 * sr * sqrt(curScale > 0.05 ? curScale : 0.05);
    const double modD0 = modDa_;
    const double modD = modD1 > modD0 ? modD1 : modD0;   // (the clamp's margin)
    // jitter (and Erosion's rate wander): new random targets now and then, approached smoothly
    const double jp = cur.jitHz * n / sr, ja = 1.0 - exp(-n * cur.jitHz * 2.0 * kPi / sr);
    for (int i = 0; i < kLines; ++i) {
        if (white() * 0.5 + 0.5 < jp) jitT[i] = white() * cur.jitMs * 0.001 * sr * sqrt(scale);
        jit[i] += (jitT[i] - jit[i]) * ja;
        if (white() * 0.5 + 0.5 < 0.3 * n / sr) wander[i] = white();
    }
    double T[kLines];
    for (int i = 0; i < kLines; ++i)
        T[i] = clipd(cur.delayMs[i] * 0.001 * sr * scale + jit[i], 4.0 + modD, kMaxLine * sr - modD - 4.0);
    // the decay: each line's gain from its own loop length (line + allpass); Collapse: short while collapsing,
    // past unity at the top of Overlap; frozen: lossless
    double rt = rt60_s(eff[kOverlap]);
    const double cOn = cw * cState;
    if (cOn > 0) rt = exp(log(rt) * (1.0 - cOn) + log(0.15) * cOn);
    const double gmul = 1.0 + 0.04 * cw * clipd((eff[kOverlap] - 0.9) / 0.1, 0, 1) * (1 - cState);
    for (int i = 0; i < kLines; ++i) {
        g0[i] = g1[i];
        g1[i] = pow(10.0, -3.0 * (D[i] + apLen[i]) / (rt * sr)) * gmul;
    }
    const double dens = eff[kDensity];
    // the diffuser's span glides (a capped rate: its delays bend, never jump)
    // (it reaches about as far as the shortest line, so the early sound runs into the tank's first return: no gap)
    double dmin = D[0];
    for (int i = 1; i < kLines; ++i) dmin = D[i] < dmin ? D[i] : dmin;
    const double spanT = clipd(dmin * cur.inDiff * (1.3 + 0.5 * dens), kDiffMin * sr,
                               (Q - 8) / kDiffShare[kDiffStages - 1]);
    spanA_ = span;
    span += clipd((spanT - span) * (1.0 - exp(-n / (0.05 * sr))), -0.03 * n, 0.03 * n);
    const double gL1 = clipd((0.3 + 0.7 * dens) * cur.loopDiff, 0, 0.75);
    const double c1 = 1.0 - exp(-2.0 * kPi * damp_hz(eff[kWindow], cur.damp) / sr);
    const double cTone = 1.0 - exp(-2.0 * kPi * damp_hz(eff[kWindow], 1.0f) / sr);
    const double bc = 1.0 - exp(-2.0 * kPi * 12000.0 * pow(0.1, eff[kWindow]) / sr);
    const double eroR = 16000.0 * pow(0.3, eff[kWindow]) / sr;
    const double mixA1 = 0.5 * kPi * eff[kBlend];
    const double wg = cur.wet * pow(1.0 + rt / 1.5, -0.25);
    // the pre-delay: forward target, reverse window
    const double pdT = clipd(predelay_s(eff[kStart]) * sr, 3.0, kPreMax * sr);
    const double revWT = clipd((predelay_s(eff[kStart]) > 0.04f ? predelay_s(eff[kStart]) : 0.04) * sr, 64.0,
                               (P - 16) * 0.5 - 4.0);
    const double revT = prm.reverse ? 1.0 : 0.0;
    if (revT > 0 && revMix <= 0) {
        revPh[0] = 0;
        revPh[1] = 0.5;
        revW[0] = revW[1] = revWT;
    }
    // Labyrinth's rotation
    rot += 2.0 * kPi * cur.rotHz * n / sr;
    if (rot > 2.0 * kPi) rot -= 2.0 * kPi;
    const float rc = (float)cos(rot), rs = (float)sin(rot);
    // the LFOs: a rotation per line
    float lc[kLines], ls[kLines];
    for (int i = 0; i < kLines; ++i) {
        const double f = cur.modHz * (0.6 + 0.12 * i);
        lc[i] = (float)cos(2.0 * kPi * f / sr);
        ls[i] = (float)sin(2.0 * kPi * f / sr);
        const double m = 1.0 / sqrt(lfoC[i] * lfoC[i] + lfoS[i] * lfoS[i]);
        lfoC[i] *= m;
        lfoS[i] *= m;
    }
    // per-sample constants
    const double cap = trans > 0 ? kTransCap : cur.cap;
    const double kg = 1.0 / (kGlideTau * sr), kv = 1.0 - exp(-1.0 / (kVelTau * sr));
    const double kpd = 1.0 / (0.05 * sr);
    const double kf = 1.0 - exp(-1.0 / (0.03 * sr));
    const double kr = 1.0 - exp(-1.0 / (0.03 * sr));
    const double relIn = exp(-1.0 / (0.06 * sr)), relLim = exp(-1.0 / (0.15 * sr));
    const double kAtt = 1.0 - exp(-1.0 / (0.002 * sr));
    const double bDec = exp(-1.0 / (0.07 * sr));
    const double fDown = 1.0 - exp(-1.0 / (0.003 * sr)), fUp = 1.0 - exp(-1.0 / (0.02 * sr));
    const float erode1 = cur.erode, hw1 = cur.house;
    const float erode0 = (float)erodeA_, hw0 = (float)hwA_;
    const double wg0 = wgA_;
    const double inv = 1.0 / n;
    double gL = gL1;
    double sumSq = 0;
    float lastWet = 0;
    // the interpolated coefficients start where the last block ended; the mix as equal-power gains
    const double gLa = gLa_, ca = ca_;
    const double dry0 = cos(mixA), wet0 = sin(mixA), dry1 = cos(mixA1), wet1 = sin(mixA1);
    for (int k = 0; k < n; ++k) {
        const double u = (k + 1) * inv;
        const double sp = spanA_ + (span - spanA_) * u;
        gL = gLa + (gL1 - gLa) * u;
        double c = ca + (c1 - ca) * u;
        const float fu = (float)u;
        const float erode = erode0 + (erode1 - erode0) * fu, hw = hw0 + (hw1 - hw0) * fu;
        const double md = modD0 + (modD1 - modD0) * u;
        const double wgu = wg0 + (wg - wg0) * u;
        frz += (frzT - frz) * kf;
        revMix += (revT - revMix) * kr;
        if (revMix < 1e-6 && revT == 0) revMix = 0;
        if (flushLeft > 0) { --flushLeft; flushG += (0.0 - flushG) * fDown; }
        else flushG += (1.0 - flushG) * fUp;
        // ---- input: DC block, level, pre-delay ----
        double xl = inL[k], xr = inR[k];
        dcy[0] = xl - dcx[0] + 0.9995 * dcy[0]; dcx[0] = xl; xl = dcy[0];
        dcy[1] = xr - dcx[1] + 0.9995 * dcy[1]; dcx[1] = xr; xr = dcy[1];
        const double a = fabs(xl) > fabs(xr) ? fabs(xl) : fabs(xr);
        levIn = a > levIn ? a : levIn * relIn;
        pre[0][pw] = (float)xl;
        pre[1][pw] = (float)xr;
        pdV += (clipd((pdT - pdD) * kpd, -kPdCap, kPdCap) - pdV) * kv;
        pdD = clipd(pdD + pdV, 3.0, kPreMax * sr);
        double pl = 0, pr = 0;
        if (revMix < 1) {
            pl = rd(pre[0], pMask, P, pw, pdD) * (1 - revMix);
            pr = rd(pre[1], pMask, P, pw, pdD) * (1 - revMix);
        }
        if (revMix > 0) {
            // two heads read windows of revW backwards (the delay grows 2 samples a sample), Hann-crossfaded
            double s2[2], dd[2];
            for (int h = 0; h < 2; ++h) {
                revPh[h] += 1.0 / revW[h];
                if (revPh[h] >= 1.0) { revPh[h] -= 1.0; revW[h] = revWT; }
                const double s = sinpi01(revPh[h]);
                s2[h] = s * s;
                dd[h] = 3.0 + 2.0 * revW[h] * revPh[h];
            }
            const double nrm = revMix / (s2[0] + s2[1] + 1e-12);
            for (int h = 0; h < 2; ++h) {
                pl += rd(pre[0], pMask, P, pw, dd[h]) * s2[h] * nrm;
                pr += rd(pre[1], pMask, P, pw, dd[h]) * s2[h] * nrm;
            }
        }
        const double inG = (1.0 - frz) * flushG;
        float xL = (float)(pl * inG), xR = (float)(pr * inG);
        // ---- the input diffuser: 8 channels (left on the even, right on the odd) through 4 stages ----
        float ch[kLines];
        for (int i = 0; i < kLines; ++i) ch[i] = (i & 1) ? xR : xL;
        for (int st = 0; st < kDiffStages; ++st) {
            float dl[kLines];
            const double range = sp * kDiffShare[st];
            for (int i = 0; i < kLines; ++i) {
                float* b = dif[st * kLines + i];
                b[qw] = ch[i];
                dl[i] = rdl(b, qMask, qw, 1.0 + kDiffFrac[st][i] * range);
            }
            for (int i = 0; i < kLines; ++i) ch[i] = dl[kDiffPerm[st][i]] * kDiffSign[st][i];
            for (int s = 1; s < kLines; s <<= 1)
                for (int i = 0; i < kLines; i += 2 * s)
                    for (int j = i; j < i + s; ++j) {
                        const float p = ch[j], q = ch[j + s];
                        ch[j] = p + q;
                        ch[j + s] = p - q;
                    }
            for (int i = 0; i < kLines; ++i) ch[i] *= 0.35355339f;
        }
        // ---- a burst of noise ----
        float bs = 0.f;
        if (bAtt > 0 || bEnv > 1e-5) {
            if (bAtt > 0) { bEnv += (1.0 - bEnv) * (1.0 / bAtt); --bAtt; }
            else bEnv *= bDec;
            bLp += bc * (white() - bLp);
            bs = (float)(bLp * bEnv * kBurstLevel * flushG * 1.7);
        } else bEnv = 0;
        // ---- the lines ----
        float y[kLines], z[kLines];
        float wl = 0.f, wr = 0.f;
        for (int i = 0; i < kLines; ++i) {
            const float c0 = (float)lfoC[i], s0 = (float)lfoS[i];
            lfoC[i] = c0 * lc[i] - s0 * ls[i];
            lfoS[i] = c0 * ls[i] + s0 * lc[i];
            V[i] += (clipd((T[i] - D[i]) * kg, -cap, cap) - V[i]) * kv;
            D[i] += V[i];
            float v = rd(line[i], lMask, L, w, D[i] + md * s0);
            if (erode > 0.001f) {
                // Erosion: a sample-rate reducer whose rate wanders, truncation towards zero, drive
                holdPh[i] += eroR * (1.0 + 0.25 * wander[i]);
                if (holdPh[i] >= 1.0) { holdPh[i] -= 1.0; hold[i] = v; }
                const float q = truncf((float)hold[i] * 384.f) * (1.f / 384.f);
                const float e = sat(3.f * q) * (1.f / 3.f);
                v += erode * (e - v);
            }
            const float g = (float)((i & 1) ? -gL : gL);
            float* b = ap[i];
            const float dv = b[(aw - apLen[i]) & aMask];
            const float uu = v + g * dv;
            v = dv - g * uu;
            b[aw] = uu;
            y[i] = v;
            const double cc = c + (1.0 - c) * frz;
            lp[i] += cc * (v - lp[i]);
            const double gi = (g0[i] + (g1[i] - g0[i]) * u) * (1.0 - frz) + frz;
            z[i] = (float)(lp[i] * gi * flushG);
        }
        // the wet: the lines' outputs (the tank) and the diffused input (the early sound, heard at once)
        // (every line in both sides, with orthogonal signs: each line's return is heard, and the sides differ)
        wl = 0.f;
        wr = 0.f;
        for (int i = 0; i < kLines; ++i) {
            const float t = y[i] + (float)kEarly * ch[i];
            wl += kTapL[i] * t;
            wr += kTapR[i] * t;
        }
        wl *= 0.35355339f;
        wr *= 0.35355339f;
        // ---- the matrix: rotation (pairs i, i+4), Hadamard <-> Householder ----
        for (int i = 0; i < 4; ++i) {
            const float p = z[i], q = z[i + 4];
            z[i] = rc * p - rs * q;
            z[i + 4] = rs * p + rc * q;
        }
        float h[kLines], sum = 0.f;
        for (int i = 0; i < kLines; ++i) { h[i] = z[i]; sum += z[i]; }
        for (int s = 1; s < kLines; s <<= 1)
            for (int i = 0; i < kLines; i += 2 * s)
                for (int j = i; j < i + s; ++j) {
                    const float p = h[j], q = h[j + s];
                    h[j] = p + q;
                    h[j + s] = p - q;
                }
        const float hs = 0.35355339f, hh = 0.25f * sum;
        for (int i = 0; i < kLines; ++i) {
            const float had = h[i] * hs, hou = z[i] - hh;
            float f = had + hw * (hou - had);
            f += ch[i] * (float)kInject + bs * kBurstSign[i] * 0.5f;
            f = sat(f);
            if (fabsf(f) < 1e-20f) f = 0.f;
            line[i][w] = f;
        }
        w = (w + 1) & lMask;
        pw = (pw + 1) & pMask;
        aw = (aw + 1) & aMask;
        qw = (qw + 1) & qMask;
        // ---- the wet: tone while frozen, level, limiter; the mix ----
        toneL += cTone * (wl - toneL);
        toneR += cTone * (wr - toneR);
        double ol = (wl + (toneL - wl) * frz) * wgu * flushG, orr = (wr + (toneR - wr) * frz) * wgu * flushG;
        // a smooth limiter (2 ms attack, 150 ms release: no corners) holding loud steady sound at 0.7, then a soft
        // tanh knee from 0.6 that never passes 0.95, for the transients the attack lets through
        const double pk = fabs(ol) > fabs(orr) ? fabs(ol) : fabs(orr);
        const double lt = pk > 0.7 ? 0.7 / pk : 1.0;
        lim = lt < lim ? lim + (lt - lim) * kAtt : 1.0 - (1.0 - lim) * relLim;
        ol = knee(ol * lim);
        orr = knee(orr * lim);
        const double aw2 = pk * lim;
        levWet = aw2 > levWet ? aw2 : levWet * relIn;
        sumSq += 0.5 * (wl * wl + wr * wr);
        const double dry = dry0 + (dry1 - dry0) * u, wet = wet0 + (wet1 - wet0) * u;
        outL[k] = (float)(inL[k] * dry + ol * wet);
        outR[k] = (float)(inR[k] * dry + orr * wet);
        envOut[k] = (float)(envStart + (env - envStart) * u);
        lastWet = (float)(ol + orr);
    }
    mixA = mixA1;
    modDa_ = modD1;
    erodeA_ = erode1;
    hwA_ = hw1;
    wgA_ = wg;
    gLa_ = gL1;
    ca_ = c1;
    cE += (sumSq * inv - cE) * (1.0 - exp(-n / (0.04 * sr)));
    for (int i = 0; i < kLines; ++i)
        if (fabs(lp[i]) < 1e-20) lp[i] = 0;
    // a non-finite value anywhere: start again silent (never seen; a safety)
    bool bad = !(lastWet == lastWet) || fabsf(lastWet) > 1e6f || !(cE == cE);
    for (int i = 0; i < kLines && !bad; ++i) bad = !(D[i] == D[i]) || !(lp[i] == lp[i]);
    if (bad) {
        ++nNan;
        reset();
        for (int k = 0; k < n; ++k) { outL[k] = inL[k]; outR[k] = inR[k]; }
    }
}

}  // namespace billow
