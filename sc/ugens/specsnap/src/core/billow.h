// Billow: an envelope-driven reverb (sc_billow's engine; docs/BILLOW.md). SC-free: the adapter is
// billow_plugin.cpp, the tests tests/test_billow.cpp.
//
// Signal path (stereo in, stereo out):
//   in -> pre-delay (forward: a gliding delay; reverse: two crossfaded heads reading windows of the pre-delay's
//   length backwards) -> a diffuser (8 channels through 4 stages of different delays, shuffles, polarity flips and a
//   Hadamard mix; its span reaches about as far as the shortest line, so the early sound runs into the tank with no
//   gap: no slap, no flutter) -> an 8-line feedback delay network:
//     each line: a gliding fractional delay (Hermite) + a slow LFO / jitter, a short in-loop allpass (density),
//     a one-pole damping low-pass, a gain for the decay time (RT60 from the line's own loop length)
//     the lines meet in an orthogonal matrix (Hadamard <-> Householder, with a slow rotation in Labyrinth), go
//     through a soft saturator (the bound: "wild but bounded") and back in with the input
//   the wet: every line's output in both sides (orthogonal signs) + the diffused input (heard at once)
//   -> a smooth limiter + a tanh knee below 0.95 -> dry / wet (equal power)
// One envelope (0..1) modulates six parameters by signed amounts (the alt attenuverters): pre-delay, size,
// density, decay, mix, damping. Its source is one of four modes: the input's level, the wet output's level
// (self-regulating or runaway: the saturator keeps it finite), a triggered rise/fall, a cycling rise/fall.
//
// Delay lengths never jump: each line's length glides towards its target with a capped rate of change (a capped
// pitch bend), so Size, its modulation and a change of space bend the tail instead of clicking. Six spaces set the
// line lengths, the diffusion, the modulation, the damping, the matrix, and two special behaviours: Erosion (each
// line through a wandering sample-rate reducer, bit truncation and drive) and Collapse (the tank's energy warps its
// own size; once loud it collapses, then blooms again; past 0.9 of Overlap its loop gain passes unity).
//
// Memory: one block from the caller (bytes(sr)), ~4.2 MB at 48 kHz.
#ifndef BILLOW_H
#define BILLOW_H

#include <stddef.h>

namespace billow {

const int kLines = 8;
const int kDiffStages = 4;
enum Space { kCavern = 0, kMist, kChamber, kLabyrinth, kErosion, kCollapse, kNumSpaces };
enum EnvMode { kInput = 0, kWet, kTriggered, kCycling, kNumModes };
enum Dest { kStart = 0, kSize, kDensity, kOverlap, kBlend, kWindow, kNumDest };

struct Params {
    int space;              // Space
    float base[kNumDest];   // the knobs 0..1: start (pre-delay), size, density, overlap (decay), blend (mix), window (damping)
    float amt[kNumDest];    // the envelope's amount per destination -1..1
    float rise, fall;       // seconds
    float threshold;        // 0..1
    int mode;               // EnvMode
    int swell, burst, clear;   // counters: a change = one event
    bool freeze, reverse;
};

// one space's character (the table in billow.cpp)
struct SpaceDef {
    float delayMs[kLines];
    float scaleLo, scaleHi;     // Size 0 / 1 -> the line lengths x this
    float inDiff, loopDiff;     // the input diffuser's span (x the shortest line), the in-loop allpasses' strength
    float modMs, modHz;         // LFO depth (ms at scale 1) and rate
    float jitMs, jitHz;         // smoothed random wander of each line
    float damp;                 // x the damping cutoff
    float house;                // 0 Hadamard .. 1 Householder
    float rotHz;                // the matrix's slow rotation
    float erode, collapse;      // the special behaviours 0..1
    float cap;                  // the glide's largest rate of change (|dD/dt|)
    float wet;                  // output level
};
const SpaceDef& space_def(int s);
const char* space_name(int s);

// the knob curves (shared with the tests)
float predelay_s(float start);            // 0 .. 1 s (start^2)
float rt60_s(float overlap);              // 0.2 .. 60 s
float damp_hz(float window, float k);     // 18 kHz .. ~630 Hz, x k
float thr_db(float threshold);            // -54 .. -6 dB
float scale_of(const SpaceDef& d, float size);

class Engine {
public:
    static size_t bytes(double sr);
    void init(void* mem, double sr);      // mem: bytes(sr), any alignment of 8
    void reset();                         // silence (clears the memory)
    void set(const Params& p);
    // in: two audio inputs; out: left, right, the envelope (per sample)
    void process(const float* inL, const float* inR, float* outL, float* outR, float* envOut, int n);

    // state for the tests
    float envelope() const { return (float)env; }
    float line_delay(int i) const { return (float)D[i]; }        // samples
    float energy() const { return (float)cE; }
    int collapses() const { return nCollapse; }
    int nan_resets() const { return nNan; }
    bool flushing() const { return flushLeft > 0; }

private:
    double sr;
    Params prm;
    bool havePrm;
    int lastSwell, lastBurst, lastClear, lastSpace;
    // memory
    float* pre[2];          // pre-delay, P samples each
    int P, pMask;
    float* line[kLines];    // L samples each
    int L, lMask;
    float* ap[kLines];      // in-loop allpasses, A samples each
    int A, aMask;
    int apLen[kLines];
    float* dif[kDiffStages * kLines];   // the input diffuser: 4 stages x 8 channels, Q samples each
    int Q, qMask;
    int w, pw, aw, qw;      // write positions (lines, pre-delay, allpasses, diffuser)
    // the space, smoothed (a blend of the table's rows as one moves to another)
    SpaceDef cur;
    double trans;           // seconds of fast glide left after a change of space
    // lines
    double D[kLines], V[kLines];      // the glide: delay (samples) and its rate
    double lp[kLines];                // damping states
    double lfoC[kLines], lfoS[kLines];
    double jit[kLines], jitT[kLines]; // jitter: value and target (samples)
    double hold[kLines], holdPh[kLines], wander[kLines];   // Erosion's sample-rate reducer
    double g0[kLines], g1[kLines];    // loop gains at the block's start and end
    double rot;                       // Labyrinth's rotation angle
    // pre-delay
    double pdD, pdV;                  // forward head: delay and rate
    double revPh[2], revW[2];         // reverse heads: phase 0..1 and their window (samples)
    double revMix;                    // 0 forward .. 1 reverse
    // dynamics
    double env;                       // the envelope 0..1
    double follow;                    // the follower part
    double ar; int arStage;           // triggered / cycling: value, 0 idle 1 rise 2 fall
    double levIn, levWet;             // peak followers
    bool armed;                       // triggered mode: re-armed below the threshold
    double frz;                       // freeze 0..1
    double flushG; int flushLeft;     // clear: gain and samples left
    double bEnv; int bAtt;            // burst envelope, attack samples left
    double bLp;                       // burst colour
    double dcx[2], dcy[2];            // input DC blockers
    double toneL, toneR;              // the wet's tone (frozen)
    double lim;                       // wet limiter gain
    double cE;                        // tank energy (Collapse)
    int cState; double cHold;         // Collapse: 0 blooming 1 collapsing, minimum time left
    double mixA;                      // the mix's angle at the block's end
    double spanA_, span;              // the diffuser's span (samples) at the block's start and end
    double gLa_, ca_;                 // in-loop diffusion and damping coefficients at the block's end
    double modDa_, erodeA_, hwA_, wgA_;   // LFO depth, Erosion, matrix blend, wet gain at the block's end
    unsigned int seed;
    int nCollapse, nNan;
    double white();
    void apply_space(int n);
    void dynamics(int n);
    void clear_memory();
    void reset_state();
};

}  // namespace billow

#endif
