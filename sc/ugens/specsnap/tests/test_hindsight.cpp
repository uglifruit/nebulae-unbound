// Hindsight core tests (tape.h): run natively (x86) and under qemu-arm by tools/specsnap_build.sh. Exit status =
// number of failed checks.
//
// The input is a coded ramp: sample n carries (n mod 2^20) / 2^20 on the left (exact in float) and minus that on
// the right, so every output sample says which input sample it came from: its delay. Hermite interpolation
// reproduces a ramp exactly, so even fractional positions decode (to float precision).
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "tape.h"

using hindsight::Params;
using hindsight::Tape;

static int g_fail = 0;
static const double SR = 48000.0;
static const int BLOCK = 64;
static const long CODE = 1L << 20;

static void check(bool ok, const char* what, double value) {
    printf("%s %-70s %.6g\n", ok ? "ok  " : "FAIL", what, value);
    if (!ok) ++g_fail;
}

static inline float code(long n) { return (float)(n & (CODE - 1)) * (1.0f / (float)CODE); }

struct Rng {
    unsigned s;
    explicit Rng(unsigned seed) : s(seed) {}
    double uni() { s = s * 1664525u + 1013904223u; return (double)((s >> 8) & 0xFFFFFF) / 16777216.0; }
};

struct Rig {
    float* ch[hindsight::kMaxChunks];
    int nch;
    uint32_t cf;
    Tape t;
    Params p;
    long n, cap;
    float *oL, *oR, *gL, *gR;
    int mode;            // 0 coded ramp, 1 an impulse at impAt, 2 noise
    long impAt;
    Rng rng;
    Rig(int nchunks, uint32_t chunkFrames, double capSeconds) : nch(nchunks), cf(chunkFrames), n(0), mode(0),
                                                                impAt(-1), rng(7) {
        for (int i = 0; i < nch; ++i) ch[i] = (float*)calloc((size_t)cf * 2, sizeof(float));
        cap = (long)(capSeconds * SR);
        oL = (float*)calloc(cap, 4); oR = (float*)calloc(cap, 4);
        gL = (float*)calloc(cap, 4); gR = (float*)calloc(cap, 4);
        t.init((float)SR);
        t.set_chunks(ch, nch, cf);
    }
    ~Rig() {
        for (int i = 0; i < nch; ++i) free(ch[i]);
        free(oL); free(oR); free(gL); free(gR);
    }
    float inL(long k) {
        if (mode == 0) return code(k);
        if (mode == 1) return k == impAt ? 1.f : 0.f;
        return 0.f;
    }
    float inR(long k) {
        if (mode == 0) return -code(k);
        if (mode == 1) return k == impAt ? 0.5f : 0.f;
        return 0.f;
    }
    void run(double seconds) {
        long frames = (long)(seconds * SR + 0.5);
        frames = (frames + BLOCK - 1) / BLOCK * BLOCK;
        float a[BLOCK], b[BLOCK], c[BLOCK], d[BLOCK], e[BLOCK], f[BLOCK];
        for (long done = 0; done < frames; done += BLOCK) {
            for (int i = 0; i < BLOCK; ++i) {
                if (mode == 2) { a[i] = (float)(rng.uni() * 2 - 1); b[i] = (float)(rng.uni() * 2 - 1); }
                else { a[i] = inL(n + i); b[i] = inR(n + i); }
            }
            t.set_params(p);
            t.process(a, b, c, d, e, f, BLOCK);
            for (int i = 0; i < BLOCK; ++i) {
                const long k = n + i;
                if (k < cap) { oL[k] = c[i]; oR[k] = d[i]; gL[k] = e[i]; gR[k] = f[i]; }
            }
            n += BLOCK;
        }
    }
    long at(double seconds) const { return (long)(seconds * SR); }
    // the decoded delay of output sample k (frames; 0 = the input itself)
    double delay(long k) const {
        const double idx = (double)oL[k] * CODE;
        double d = (double)(k & (CODE - 1)) - idx;
        if (d < -0.5) d += CODE;
        return d;
    }
    // every output sample in [a, b) exactly the input `frames` earlier (bit-exact, both channels)
    bool exact(long a, long b, long frames) const {
        for (long k = a; k < b; ++k)
            if (oL[k] != code(k - frames) || oR[k] != -code(k - frames)) return false;
        return true;
    }
};

// Start knob for a delay in seconds (the inverse of start_seconds)
static float knob_for(double seconds, double range) {
    return (float)(log(1.0 + seconds * 1049.0 / range) / log(1050.0));
}

static void test_curve() {
    check(hindsight::start_seconds(0.f, 1800.f) == 0.0, "Start curve: 0 = now", 0);
    check(fabs(hindsight::start_seconds(0.25f, 1800.f) - 8.1) < 0.3, "Start curve: 0.25 ~ 8 s", hindsight::start_seconds(0.25f, 1800.f));
    check(fabs(hindsight::start_seconds(0.5f, 1800.f) - 54.0) < 1.5, "Start curve: 0.5 ~ 54 s", hindsight::start_seconds(0.5f, 1800.f));
    check(fabs(hindsight::start_seconds(0.75f, 1800.f) - 314.0) < 5, "Start curve: 0.75 ~ 5.2 min", hindsight::start_seconds(0.75f, 1800.f));
    check(fabs(hindsight::start_seconds(1.f, 1800.f) - 1800.0) < 1e-6, "Start curve: 1 = the range", hindsight::start_seconds(1.f, 1800.f));
    check(fabs(knob_for(54.0, 1800) - 0.5) < 0.002, "Start curve: the test's inverse", knob_for(54.0, 1800));
}

static void test_no_tape() {
    Tape t;
    t.init((float)SR);
    t.set_chunks(0, 0, 0);
    float a[BLOCK], b[BLOCK], c[BLOCK], d[BLOCK], e[BLOCK], f[BLOCK];
    for (int i = 0; i < BLOCK; ++i) { a[i] = (float)i; b[i] = -(float)i; }
    t.process(a, b, c, d, e, f, BLOCK);
    bool ok = true;
    for (int i = 0; i < BLOCK; ++i) ok = ok && c[i] == a[i] && d[i] == b[i] && e[i] == 0.f && f[i] == 0.f;
    check(ok, "no tape: the input passes, no ghosts", 0);
    // a frame count that isn't a power of two = no tape
    float* bad[1] = {a};
    t.set_chunks(bad, 1, 1000);
    check(t.length() == 0, "a chunk size that isn't a power of two is refused", t.length());
}

static void test_live_and_jump() {
    Rig r(32, 32768, 12.0);     // 21.8 s of tape
    r.p.start = 0.4f;           // where the knob is at load: no jump (the playhead starts at now)
    r.p.range = 20.f;
    r.run(1.0);
    check(r.exact(0, r.at(1.0), 0), "live at load: the output is the input, bit-exact", 0);
    check(r.t.flags() & hindsight::kLive, "live at load: the live flag", r.t.flags());
    check(r.t.length() == 32u * 32768u, "the tape is 32 x 32768 frames", r.t.length());
    r.run(4.0);
    // Start to 2.0 s back
    r.p.start = knob_for(2.0, 20.0);
    const double want = floor(hindsight::start_seconds(r.p.start, 20.f) * SR + 0.5);
    r.run(1.0);
    const long a = r.at(5.0) + 2000, b = r.at(6.0);
    check(r.exact(a, b, (long)want - 1), "Start jump: then the past at 1x, bit-exact, a constant delay", want);
    check(fabs(r.t.delay_seconds() - 2.0) < 0.01, "Start jump: the delay output ~ 2.0 s", r.t.delay_seconds());
    check(!(r.t.flags() & hindsight::kLive), "Start jump: not live", r.t.flags());
    // the jump's crossfade: no step bigger than a 30 ms equal-power fade allows
    double worst = 0;
    for (long k = r.at(5.0); k < r.at(5.0) + 3000; ++k) worst = fmax(worst, fabs(r.oL[k] - r.oL[k - 1]));
    check(worst < 0.01, "Start jump: crossfaded (largest step, ramp input)", worst);
    // a tiny knob move (noise) is no jump
    r.p.start += 0.003f;
    r.run(0.5);
    check(r.exact(r.at(6.0), r.at(6.5), (long)want - 1), "Start: a move under the deadband is ignored", 0);
    // Start beyond what the tape holds: held at the oldest audio minus the guard
    r.p.range = 1800.f;
    r.p.start = 1.f;
    const double filledAt = (double)r.t.filled();
    r.run(0.5);
    const double d = r.delay(r.at(7.0) - 10);
    check(fabs(d - filledAt) < 2 * BLOCK, "Start past the tape (not full yet): the oldest audio", (d - filledAt) / SR);
    // back to now
    r.p.start = 0.f;
    r.run(0.5);
    check(r.exact(r.at(7.1), r.at(7.5), 0), "Start to 0: live again, bit-exact", 0);
}

static void test_wrap() {
    Rig r(16, 4096, 6.0);       // 65536 frames = 1.365 s: wraps about 4 times
    r.p.range = 1.f;
    r.run(2.0);
    r.p.start = knob_for(1.0, 1.0);
    const double want = floor(hindsight::start_seconds(r.p.start, 1.f) * SR + 0.5);
    r.run(4.0);
    check(r.exact(r.at(2.1), r.at(6.0), (long)want - 1), "ring of 16 x 4096: exact across every chunk and the wrap", want);
}

static void test_pause() {
    Rig r(32, 32768, 10.0);
    r.p.range = 20.f;
    r.run(3.0);
    r.p.start = knob_for(1.0, 20.0);
    r.run(0.5);
    const double d0 = r.delay(r.at(3.5) - 10);
    r.p.pause = true;
    r.run(2.0);
    double peak = 0;
    for (long k = r.at(4.6); k < r.at(5.5); ++k) peak = fmax(peak, fabs(r.oL[k]));
    check(peak == 0.0, "pause: silent once the tape has stopped", peak);
    check(r.t.flags() & hindsight::kPaused, "pause: the paused flag", r.t.flags());
    r.p.pause = false;
    r.run(2.5);
    const double d1 = r.delay(r.at(8.0) - 10);
    check(fabs(d1 - d0 - 2.0 * SR) < 0.01 * SR, "pause 2 s: the playhead resumes 2 s further behind (s)", (d1 - d0) / SR);
    double drift = 0;
    for (long k = r.at(7.0); k < r.at(8.0); ++k) drift = fmax(drift, fabs(r.delay(k) - d1));
    check(drift < 0.05, "after the pause: a steady delay again (frames of drift)", drift);
}

static void test_speed_merge_reverse() {
    Rig r(32, 32768, 12.0);
    r.p.range = 20.f;
    r.run(4.0);
    r.p.start = knob_for(1.0, 20.0);
    r.run(0.2);
    r.p.rate = 2.f;
    r.run(1.5);
    check(r.exact(r.at(5.4), r.at(5.7), 0), "2x: catches up with now and merges into live (bit-exact)", 0);
    check(r.t.flags() & hindsight::kLive, "2x: live flag after the merge", r.t.flags());
    r.p.rate = 1.f;
    r.run(0.5);
    check(r.exact(r.at(5.8), r.at(6.2), 0), "back to 1x: stays live", 0);
    // reverse
    r.p.start = knob_for(2.0, 20.0);
    r.run(0.3);
    r.p.rate = -1.f;
    r.run(1.5);
    double worst = 0;
    for (long k = r.at(7.4); k < r.at(7.9); ++k) {
        const double s = r.oL[k] * (double)CODE - r.oL[k - 1] * (double)CODE;
        if (fabs(s) < 1000) worst = fmax(worst, fabs(s + 1.0));
    }
    check(worst < 0.02, "reverse: the tape plays backwards at 1x (worst slope error, frames)", worst);
    // slowly: 0.5x
    r.p.rate = 0.5f;
    r.run(1.0);
    worst = 0;
    for (long k = r.at(8.6); k < r.at(8.9); ++k) {
        const double s = r.oL[k] * (double)CODE - r.oL[k - 1] * (double)CODE;
        if (fabs(s) < 1000) worst = fmax(worst, fabs(s - 0.5));
    }
    check(worst < 0.02, "0.5x: half speed (worst slope error)", worst);
}

static void test_loop() {
    Rig r(32, 32768, 12.0);
    r.p.range = 20.f;
    r.p.seam = 0.02f;
    r.run(4.0);
    r.p.start = knob_for(1.0, 20.0);
    r.run(0.5);
    const long kIn = r.n;
    r.t.mark();
    r.run(0.5);
    check(r.t.flags() & hindsight::kInMarked, "Record once: the in point is marked", r.t.flags());
    r.t.mark();
    r.run(2.0);
    check(r.t.flags() & hindsight::kLooping, "Record twice: looping", r.t.flags());
    const long len = 24000;
    check(fabs(r.t.loop_length() - len) < 1, "the loop is the marked span (0.5 s)", r.t.loop_length());
    bool per = true;
    for (long k = r.at(5.5); k < r.at(7.0); ++k) per = per && r.oL[k] == r.oL[k - len];
    check(per, "the loop repeats exactly every 0.5 s", 0);
    // the loop's content = the input from the in point on
    const double dIn = r.delay(kIn + 10);
    const long kMid = r.at(6.25);
    // phase of kMid in the loop: find the cycle start by the decoded index
    const double idxMid = r.oL[kMid] * (double)CODE;
    const double idxIn = (double)((kIn + 10) & (CODE - 1)) - dIn;
    double ph = idxMid - idxIn;
    check(ph > -12 && ph < len, "the loop plays the audio from the in point on", ph);
    // Size: half
    r.p.loopFrac = 0.5f;
    r.run(1.0);
    per = true;
    for (long k = r.at(7.5); k < r.at(8.0); ++k) per = per && r.oL[k] == r.oL[k - len / 2];
    check(per, "Size 1/2: the loop repeats every 0.25 s", 0);
    // Reset: the loop's start
    const long kR = r.n;
    r.t.reset();
    r.run(0.2);
    const double idx = r.oL[kR + 2000] * (double)CODE;
    const double back = idx - idxIn;
    check(fabs(back - 2000) < 12, "Reset while looping: back to the loop's start", back);
    // Record a third time: loop off, plays on
    r.t.mark();
    r.run(1.0);
    check(!(r.t.flags() & (hindsight::kLooping | hindsight::kInMarked)), "Record a third time: loop off", r.t.flags());
    bool lin = true;
    for (long k = r.at(8.5); k < r.at(9.2); ++k) {
        const double s = r.oL[k] * (double)CODE - r.oL[k - 1] * (double)CODE;
        if (fabs(s) < 1000) lin = lin && fabs(s - 1.0) < 1e-6;
    }
    check(lin, "loop off: the tape plays on at 1x", 0);
    // a loop marked while live
    r.p.start = 0.f;
    r.p.loopFrac = 1.f;
    r.run(0.3);
    const long kA = r.n;
    r.t.mark();
    r.run(0.256);                // 192 blocks = 12288 frames
    r.t.mark();
    r.run(1.0);
    long bad = -1;
    for (long k = r.n - 19200; k < r.n; ++k) if (bad < 0 && r.oL[k] != r.oL[k - 12288]) bad = k;
    if (bad >= 0) printf("     first mismatch at %.5f s: %.7f vs %.7f (loop delay %.1f len %.1f)\n", bad / SR, r.oL[bad] * (double)CODE, r.oL[bad - 12288] * (double)CODE, r.t.loop_delay(), r.t.loop_length());
    check(bad < 0, "a loop marked while live: the last 0.25 s repeats", bad / SR);
    const double a0 = r.oL[r.n - 9600] * (double)CODE - (double)(kA & (CODE - 1));
    check(a0 >= -16 && a0 < 12288, "... the audio from the in point", a0);
}

static void test_protect() {
    Rig r(32, 32768, 12.0);
    r.p.range = 20.f;
    r.run(5.0);
    const long kP = r.n;
    r.p.protect = true;
    r.run(0.01);
    const uint32_t W = r.t.write_pos(), F = r.t.filled();
    r.run(2.0);
    check(r.t.write_pos() == W && r.t.filled() == F, "protect: the write head and the tape stand still", r.t.write_pos());
    check(r.exact(r.at(5.1), r.at(7.0), 0), "protect while live: the input still passes", 0);
    check(r.t.flags() & hindsight::kProtected, "protect: the flag", r.t.flags());
    // jog back a second into the kept tape: it plays forwards and merges with now again
    r.p.jog -= 1.0f;
    r.run(0.8);
    double newest = -1;
    for (long k = r.at(7.2); k < r.at(7.8); ++k) {
        const double idx = r.oL[k] * (double)CODE;
        if (idx > newest) newest = idx;
    }
    check(newest <= (double)(kP & (CODE - 1)) + BLOCK + 1, "protect: the playhead plays the kept tape (nothing newer)", newest - kP);
    r.run(1.0);
    check(r.exact(r.at(8.5), r.at(8.8), 0), "protect: catching up with the kept tape's end = live", 0);
    bool kept = true;
    for (uint32_t i = 0; i < F; i += 97) {
        const float* f = r.ch[i >> 15] + 2 * (i & 32767);
        kept = kept && f[0] == code(i);
    }
    check(kept, "protect: the tape's content is unchanged", 0);
    r.p.protect = false;
    r.run(0.5);
    check(r.t.write_pos() != W, "protect off: recording resumes", r.t.write_pos());
}

static void test_jog() {
    Rig r(32, 32768, 22.0);
    r.p.range = 20.f;
    r.run(5.0);
    r.p.start = knob_for(1.0, 20.0);
    r.run(0.3);
    const double d0 = r.delay(r.at(5.3) - 10);
    r.p.jog -= 0.5f;             // half a second back
    // block by block: the playhead's speed = 1 - (its delay's change) / frames
    double fast = 0, settle = 0, prev = r.t.head_delay();
    for (int b = 0; b < (int)(1.2 * SR / BLOCK); ++b) {
        r.run(BLOCK / SR);
        const double hd = r.t.head_delay();
        const double speed = 1.0 - (hd - prev) / BLOCK;
        prev = hd;
        fast = fmax(fast, fabs(speed));
        if (fabs(speed - 1.0) > 1e-9) settle = (b + 1) * BLOCK / SR;
    }
    const double d1 = r.delay(r.at(6.5) - 10);
    check(fabs(d1 - d0 - 0.5 * SR) <= 1.0, "jog -0.5 s: the playhead lands 0.5 s further back (frames off)", d1 - d0 - 0.5 * SR);
    check(r.exact(r.at(6.2), r.at(6.5), (long)(d1 + 0.5)), "jog: settled on a whole frame, bit-exact again", d1);
    check(fast > 2.0 && fast <= 11.0 + 1e-9, "jog back: it scrubs (audible), at most 12x against the tape's 1x", fast);
    check(settle < 0.6, "jog: settles within 0.6 s (inertia)", settle);
    // a long jog: jumps most of the way, scrubs the rest
    r.run(9.0);
    r.p.jog -= 10.0f;
    r.run(1.5);
    const double d2 = r.delay(r.at(17.0) - 10);
    check(fabs(d2 - d1 - 10.0 * SR) <= 1.0, "jog -10 s: lands 10 s further back (frames off)", d2 - d1 - 10.0 * SR);
    // forward past now = live
    r.p.jog += 30.0f;
    r.run(1.0);
    check(r.exact(r.at(17.8), r.at(18.0), 0), "jog forward past now: live", 0);
    // the running total wraps at +-500 s: -499.8 -> 499.9 is 0.3 s back, not 999.7 s forward
    r.p.jog = -499.8f;
    r.run(0.1);
    r.p.jog = 499.9f;
    r.run(1.0);
    const double dw = r.delay(r.n - 10);
    check(fabs(dw - 0.3 * SR) <= 64, "jog: the running total unwraps at +-500 s (0.3 s back)", dw / SR);
}

// found by the patch's clicks render: a jog past the start of a tape still filling held the head on one frame
static void test_scrub_past_start() {
    Rig r(32, 32768, 8.0);
    r.p.range = 20.f;
    r.run(3.0);
    r.p.start = knob_for(1.7, 20.0);
    r.run(0.3);
    r.p.jog -= 3.0f;             // 3.3 s on tape, the head 1.7 s back: 3 s further is past the start
    r.run(2.0);
    long run = 0, worst = 0;
    for (long k = r.at(3.3); k < r.at(5.3); ++k) {
        if (r.oL[k] == r.oL[k - 1] && fabs(r.oL[k]) > 1e-4) { if (++run > worst) worst = run; }
        else run = 0;
    }
    check(worst < 48, "jog past the start of a filling tape: no stuck sample (longest run)", (double)worst);
    const double d = r.delay(r.n - 10);
    check(d > 3.2 * SR && fabs(r.delay(r.n - 2000) - d) < 1e-3,
          "... then the tape plays on from its oldest audio at 1x (s back)", d / SR);
    double step = 0;
    for (long k = r.at(3.3); k < r.at(5.3); ++k) step = fmax(step, fabs(r.oL[k] - r.oL[k - 1]));
    check(step < 0.02, "... with no jump in the output (largest step, ramp input)", step);
}

static void test_save() {
    Rig r(32, 32768, 22.0);
    r.p.range = 20.f;
    r.run(15.0);
    const double W0 = r.t.write_pos(), F0 = r.t.filled();   // the request is latched at the next block's start
    r.t.save();
    r.run(0.01);
    hindsight::SaveSpan s = r.t.save_span();
    check(s.serial == 1, "save: the serial counts", s.serial);
    check(fabs((double)s.len - (F0 - 4)) < 1, "save (live, 15 s on tape, < 60 s): all of it (s)", s.len / SR);
    const double endGap = fmod((double)s.start + s.len - W0 + 4.0 * r.t.length(), (double)r.t.length());
    check(endGap < 1.0 || endGap > r.t.length() - 1.0, "save (live): the span ends at now", endGap);
    // with a loop: the loop
    r.p.start = knob_for(3.0, 20.0);
    r.run(0.5);
    r.t.mark();
    r.run(0.76);                 // 570 blocks
    r.t.mark();
    r.run(0.1);
    const double ld = r.t.loop_delay();
    r.t.save();
    r.run(0.01);
    s = r.t.save_span();
    check(s.serial == 2 && fabs((double)s.len - 36480) < 1, "save (looping): the loop's length", s.len);
    const float* f = r.ch[s.start >> 15] + 2 * (s.start & 32767);
    const double idx = f[0] * (double)CODE;
    const double loopStartIdx = (double)((r.n - 512) & (CODE - 1)) - ld;
    check(fabs(idx - loopStartIdx) < 2, "save (looping): the span starts at the loop's start", idx - loopStartIdx);
    // last minute, not live: 60 s up to the playhead, clipped to the tape
    r.t.mark();
    r.p.start = knob_for(2.0, 20.0);
    r.run(0.2);
    r.t.save();
    r.run(0.01);
    s = r.t.save_span();
    check(s.serial == 3 && s.len > 0 && s.len < r.t.filled(), "save (no loop, 2 s back): the tape up to the playhead", s.len / SR);
}

static void test_ghosts() {
    Rig r(32, 32768, 3.0);
    r.mode = 1;
    r.impAt = 28800;            // 0.6 s in: the taps well inside the tape
    r.p.ghosts = 1.f;
    r.p.spacing = 0.1f;
    r.run(1.5);
    const long sp = 4800;
    const long base = 28800 + 7;     // live heads wait 8 frames back: delay 7
    const float wantL[4] = {0.7f, 0.5f * 0.5f, 0.35f, 0.25f * 0.5f};   // odd taps take the other channel
    bool ok = true;
    for (int k = 0; k < 4; ++k) {
        const long at = base + (k + 1) * sp;
        ok = ok && fabs(r.gL[at] - wantL[k]) < 1e-6;
    }
    check(ok, "ghosts: taps at 0.1 s steps, 0.7 / 0.5 / 0.35 / 0.25, odd ones channel-swapped", r.gL[base + sp]);
    double other = 0;
    for (long k = 0; k < r.at(1.5); ++k) {
        bool tap = false;
        for (int j = 1; j <= 4; ++j) tap = tap || k == base + j * sp;
        if (!tap) other = fmax(other, fabs(r.gL[k]));
    }
    check(other == 0.0, "ghosts: nothing between the taps", other);
    check(r.oL[28800] == 1.f, "ghosts: the live output itself untouched", r.oL[1000]);
    Rig q(32, 32768, 1.0);
    q.mode = 1;
    q.impAt = 100;
    q.run(0.5);
    double none = 0;
    for (long k = 0; k < q.at(0.5); ++k) none = fmax(none, fabs(q.gL[k]) + fabs(q.gR[k]));
    check(none == 0.0, "ghosts at 0: none", none);
}

static void test_age_and_edge() {
    Rig r(32, 32768, 17.0);
    r.p.range = 20.f;
    r.run(12.0);
    r.p.start = knob_for(10.0, 20.0);
    r.p.age = 1.f;
    r.run(2.0);
    double lo = 1e9, hi = -1e9;
    for (long k = r.at(13.0); k < r.at(14.0); ++k) { const double d = r.delay(k); lo = fmin(lo, d); hi = fmax(hi, d); }
    check(hi - lo > 5 && hi - lo < 0.003 * SR, "age at 10 s back: the read position wows (frames p-p)", hi - lo);
    r.p.age = 0.f;
    r.run(2.0);
    const double dd = r.delay(r.at(15.9));
    check(r.exact(r.at(15.5), r.at(16.0), (long)(dd + 0.5)), "age 0: perfect recall again (bit-exact)", dd);

    // the oldest edge: a 1.365 s tape, paused at the edge for 2 s
    Rig e(16, 4096, 8.0);
    e.p.range = 1.f;
    e.run(3.0);
    e.p.start = 1.f;
    e.run(0.2);
    e.p.pause = true;
    double worst = 0;
    for (int i = 0; i < 100; ++i) {
        e.run(0.02);
        worst = fmax(worst, e.t.head_delay() - (e.t.filled() - 0.25 * SR));
    }
    check(worst <= 1.0, "paused at the oldest audio: held inside the guard (frames over)", worst);
    // a loop about to be overwritten is cancelled
    e.p.pause = false;
    e.p.start = knob_for(0.9, 1.f);
    e.run(0.2);
    e.t.mark();
    e.run(0.05);
    e.t.mark();
    e.run(0.05);
    check(e.t.flags() & hindsight::kLooping, "edge: a loop near the oldest audio ...", e.t.flags());
    e.run(0.5);
    check(!(e.t.flags() & hindsight::kLooping), "... is cancelled before it is overwritten", e.t.flags());
}

static void test_fuzz() {
    Rig r(16, 4096, 1.0);
    r.mode = 2;
    Rng g(12345);
    bool finite = true;
    double peak = 0, dworst = 0;
    for (int b = 0; b < 6000; ++b) {
        if (g.uni() < 0.05) r.p.rate = (float)(g.uni() * 4 - 2);
        if (g.uni() < 0.02) r.p.pause = g.uni() < 0.3;
        if (g.uni() < 0.01) r.p.protect = g.uni() < 0.3;
        if (g.uni() < 0.03) r.p.start = (float)g.uni();
        if (g.uni() < 0.05) r.p.jog += (float)(g.uni() - 0.5);
        if (g.uni() < 0.01) r.p.range = (float)(g.uni() < 0.5 ? 1.0 : 1800.0);
        if (g.uni() < 0.01) r.t.mark();
        if (g.uni() < 0.01) r.t.reset();
        if (g.uni() < 0.005) r.t.save();
        if (g.uni() < 0.01) r.p.loopFrac = (float)(1.0 / (1 << (int)(g.uni() * 5)));
        if (g.uni() < 0.01) r.p.seam = (float)(0.005 + g.uni() * 0.2);
        if (g.uni() < 0.01) r.p.ghosts = (float)g.uni();
        if (g.uni() < 0.01) r.p.spacing = (float)(0.01 + g.uni() * 2);
        if (g.uni() < 0.01) r.p.age = (float)g.uni();
        const long n0 = r.n;
        r.n = 0;              // record each block at the start of the buffers
        r.run(BLOCK / SR);
        r.n = n0 + BLOCK;
        for (int i = 0; i < BLOCK; ++i) {
            const float v[4] = {r.oL[i], r.oR[i], r.gL[i], r.gR[i]};
            for (int j = 0; j < 4; ++j) {
                if (!(v[j] == v[j])) finite = false;
                peak = fmax(peak, fabs(v[j]));
            }
        }
        const double hd = r.t.head_delay();
        if (hd < 3.0 || hd > r.t.length()) dworst = fmax(dworst, hd);
        const hindsight::SaveSpan s = r.t.save_span();
        if (s.start >= r.t.length() || s.len > r.t.length()) finite = false;
    }
    check(finite, "fuzz (6000 blocks of random controls and buttons): finite, spans inside the tape", 0);
    check(peak < 3.5, "fuzz: bounded output (noise in at +-1)", peak);
    check(dworst == 0.0, "fuzz: the playhead always inside the tape", dworst);
}

int main() {
    test_curve();
    test_no_tape();
    test_live_and_jump();
    test_wrap();
    test_pause();
    test_speed_merge_reverse();
    test_loop();
    test_protect();
    test_jog();
    test_scrub_past_start();
    test_save();
    test_ghosts();
    test_age_and_edge();
    test_fuzz();
    printf("%s: %d failed\n", g_fail ? "FAILED" : "PASSED", g_fail);
    return g_fail;
}
