// Hindsight core: a 30-minute stereo tape that always records, with a playhead that travels into the past
// (sc/23_sc_hindsight.scd, docs/HINDSIGHT.md). Free of SuperCollider headers (MIT).
//
// Why a UGen: SuperCollider's BufWr / BufRd / Phasor carry positions as 32-bit floats, exact only to 2^24 frames
// (5.8 min at 48 kHz). Here the write head is an integer and every read position a double.
//
// Memory: the caller owns it. The tape is a chain of chunks (n pointers, each chunkFrames x 2 interleaved floats,
// chunkFrames a power of two) treated as one ring of L = n x chunkFrames frames. In the UGen the chunks are
// ordinary SC buffers, allocated by sclang in the server's non-real-time thread. A Tape never allocates.
//
// State is kept as delays (frames behind the write head W), not absolute positions: d = 0 is now, d = filled is the
// oldest audio. Each sample, recording adds 1 to every delay and playing at rate r takes r off, so at 1x a delay
// stands still. "Caught up with now" (d < 2 ms) and "too old" (d > filled - guard) are then never confused at the
// ring's wrap. A delay becomes a ring index only when it is read: W - d (mod L).
#pragma once
#include <stddef.h>
#include <stdint.h>

namespace hindsight {

const int kMaxChunks = 64;
const int kGhosts = 4;

// Set once a block (control-rate inputs). Seconds and rates, not knob values: the patch does the curves, except
// Start's, which the tape needs for its jump deadband.
struct Params {
    float start;        // Start knob 0..1: how far back, curved (0 = now)
    float range;        // seconds at Start fully clockwise (alt Start: 60, 300 or 1800)
    float jog;          // cumulative jog in seconds (+ = towards now), wrapped into [-500, 500); the tape follows
                        // the change (unwrapped), with inertia
    float rate;         // tape speed (signed, -2 .. 2)
    bool pause;         // Freeze: the playhead stops (a short tape stop)
    bool protect;       // Source: recording stops, the tape you have is kept
    float loopFrac;     // Size: the loop shrunk from its in point (1, 1/2, 1/4, 1/8, 1/16)
    float seam;         // alt Size: loop seam crossfade, seconds
    float ghosts;       // Density: ghost level 0..1
    float spacing;      // alt Density: ghost spacing, seconds
    float age;          // Overlap: how much age shows (0 = perfect recall)
    Params()
        : start(0.f), range(1800.f), jog(0.f), rate(1.f), pause(false), protect(false), loopFrac(1.f),
          seam(0.02f), ghosts(0.f), spacing(1.f), age(0.f) {}
};

// The last save request: the span to write, as ring frames. serial counts requests (0 = none yet); len 0 = nothing
// to save (the tape is empty).
struct SaveSpan {
    uint32_t start;
    uint32_t len;
    int serial;
};

enum Flags { kLive = 1, kLooping = 2, kInMarked = 4, kProtected = 8, kPaused = 16 };

class Tape {
public:
    void init(float sr);
    // The chunks (see above). Different chunks reset the tape (empty, live). n = 0 = no tape: the input passes.
    void set_chunks(float* const* chunks, int n, uint32_t chunkFrames);
    bool same_chunks(float* const* chunks, int n, uint32_t chunkFrames) const;
    void set_params(const Params& p);
    // Buttons (applied at the start of the next process call)
    void mark() { markReq_ = true; }      // Record: in / out (the span loops) / loop off
    void reset() { resetReq_ = true; }    // Reset: back to now; looping: the loop's start
    void save() { saveReq_ = true; }      // File: latch the span to save (save_span())

    // out = the past (or the input itself while live); gL/gR = the ghosts. Inputs may alias outputs: each sample's
    // inputs are read first.
    void process(const float* inL, const float* inR, float* outL, float* outR, float* gL, float* gR, int frames);

    double delay_seconds() const;         // the audible head's distance behind now (0 while live)
    int flags() const;
    SaveSpan save_span() const { return save_; }
    uint32_t length() const { return L_; }
    uint32_t filled() const { return filled_; }
    uint32_t write_pos() const { return W_; }
    uint32_t chunk_frames() const { return cf_; }
    double sr() const { return sr_; }
    bool live() const { return live_; }
    // tests: the playhead's delay (frames), the loop (delay of its start, effective length)
    double head_delay() const { return h_[cur_]; }
    double loop_delay() const { return loopD_; }
    double loop_length() const;

private:
    struct Frame { float l, r; };
    void read(double d, float& l, float& r) const;
    void jump(double d, double xfSeconds);
    void go_live(double rampSeconds);
    void leave_live(double rampSeconds);
    double dmax() const;
    void apply_buttons(double effRate);
    void latch_save();

    float* chunk_[kMaxChunks];
    int nChunks_;
    uint32_t cf_, shift_, mask_, L_;
    uint32_t W_, filled_;
    double sr_;
    Params p_;
    bool haveParams_;
    float lastJumpStart_, lastJog_;

    // playhead: two heads (delays) for crossfades
    double h_[2];
    int cur_;
    bool xf_;
    double xfPos_, xfLen_;
    bool qJump_;                // a jump waiting for the crossfade to finish
    double qD_, qLen_;

    bool live_;
    double liveMix_, liveStep_; // 1 = the output is the input

    double rs_;                 // tape speed, slewed
    double rgS_;                // the output's speed gain (0 = a stopped head), smoothed
    double v_, pending_;        // jog: scrub speed (frames per frame) and distance still to go (frames)
    double rateCoef_, w_;

    int markState_;             // 0 none, 1 in marked, 2 looping
    double inD_, loopD_, loopLen_;

    double spacing_;            // ghost spacing (frames), slewed
    double wowDepth_, wowPh1_, wowPh2_;

    bool markReq_, resetReq_, saveReq_;
    SaveSpan save_;
};

// Start's curve: delay in seconds for a knob value (range = the seconds at fully clockwise).
double start_seconds(float knob, float range);

}  // namespace hindsight
