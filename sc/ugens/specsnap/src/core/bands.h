// SpecBands core: "Spectral Clouds+" (05_spectral) as compiled code, free of SuperCollider headers (MIT).
//
// The Pd instrument 05_spectral ran its whole STFT as ~650 Pd signal objects in one DSP tick of every eight, a
// per-hop CPU burst that clicked on the module. This is the same algorithm (docs/SPECTRAL.md, docs/SC_SPECTRAL.md)
// in C++: the same FFT size (2048, hop 512, sine windows on analysis and synthesis), the same band engine, store,
// peak-locked pitch and per-bin de-click, so it sounds the same at a small fraction of the cost.
//
// Real-time rules (as SpecSnap, engine.h): init_shared() is the only code that allocates (call it at server
// boot); an Engine lives in one caller-provided block of Engine::bytes(n) and never allocates.
//
// Per hop: the band tick (re-roll, smoothing, drift, the 128-band gates and next tick's threshold), then per
// channel: analysis (magnitude, phase, true frequency) -> the write-back store (freeze holds, gather max-holds
// with a decay, sealed advances held phases at their own frequency) -> unpitched = the store, pitched = each
// output bin takes the loudest bin near k/r, redrawn at r*F -> band mask (eased per bin) -> texture -> inverse FFT.
//
// No burst: a hop's work is cut into kSlices slices, one every hop/kSlices samples (one per 64-sample block at
// hop 512): FFTs + band tick, analysis L, analysis R, synthesis L, synthesis R, inverse FFT L, inverse FFT R; the
// finished frame is overlap-added at the next hop boundary. That costs one hop of latency (n + hop samples), and
// no block ever carries a whole frame's work (05_spectral's did, every 8th Pd tick: the clicks on the module).
#pragma once
#include <stddef.h>
#include <stdint.h>

struct PFFFT_Setup;

namespace specbands {

const int kN = 2048;            // FFT size (05_spectral's)
const int kOverlap = 4;
const int kBands = 128;         // band gain tables (the original's kMaxBands)
const int kLevels = 4;          // pitched peak search: 2, 4, 8, 16 bins (down to -36 semitones)
const int kSlices = 8;          // a hop's work, spread over this many equal steps

struct Shared {
    int n;
    PFFFT_Setup* fft;
    float* window;              // sine window sin(pi (j + 0.5) / n), analysis and synthesis
    float* lband;               // per bin: the log band coordinate 0..1 (0 up to ~190 Hz)
};

bool init_shared();             // allocates; false if it failed
void destroy_shared();
const Shared* shared();         // nullptr until init_shared() succeeded

// The panel, in knob units (0..1 unless said): the engine does the curves, so the patch only forwards values.
struct Params {
    float density;      // probability: threshold = mean + (0.5 - density) * spread
    float size;         // bands: 4 * 32^size (4 .. 128)
    float window;       // smoothing: CCW (< 0.1) = snap, then 50 ms .. 3 s
    float overlap;      // texture: +-0.5 * overlap turns of random phase per bin per frame
    float start;        // re-roll rate: CCW (< 0.1) = Reset only, then a mean interval of 3 s .. every hop
    float speed;        // drift (barber pole): 16 d |d| cycles/s, d = speed - 0.5 (0.5 = still, clicks +-0.25)
    float semis;        // spectral pitch in semitones (|semis| < 0.05 = off)
    bool freeze;        // hold the store
    bool seal;          // held bins advance at their own frequency (sealed freeze)
    bool gather;        // max-hold with decay: new material layers in
    bool flat;          // calibration: every band gate fully open (the engine is then an exact passthrough)
    float spread;       // alt Start: R's band gains move away from L's (0 = linked)
    float decay;        // alt Size: gather decay, -60 dB in 1 s (0) .. 60 s (1)
    float sr;
    Params()
        : density(0.5f), size(0.5f), window(0.5f), overlap(0.f), start(0.f), speed(0.5f), semis(0.f),
          freeze(false), seal(false), gather(false), flat(false), spread(0.f), decay(0.5f), sr(48000.f) {}
};

class Engine {
public:
    static size_t bytes(int n);
    void init(void* block, const Shared* sh, uint32_t seed);
    int latency() const { return n_ + hop_; }   // samples (n + hop: the frame is computed over the next hop)
    int size() const { return n_; }
    void set_params(const Params& p) { p_ = p; }    // read at the next frame
    void reroll() { reroll_ = true; }               // new band targets at the next frame (Reset)
    void capture() { cap_ = 2; }                    // re-capture: the store takes the next 2 live frames (File)

    // in/out may alias: each sample's inputs are read before its outputs are written. Output = wet only,
    // latency() samples late. Deterministic whatever the block sizes (slices run at fixed sample positions).
    void process(const float* inL, const float* inR, float* outL, float* outR, int frames);

    // tests
    const float* gates(int c) const { return eff_[c]; }
    int bands() const { return nb_; }
    float drift() const { return u_; }
    float threshold() const { return thr_; }
    int hops() const { return hops_; }
    bool reseeding() const { return rs_; }

private:
    void slice(int s);
    void boundary();
    void tick();
    void refill();
    void analyse(int c);
    void synthesise(int c);
    float rand01();                 // [0, 1)
    float noise();                  // [-1, 1)

    const Shared* sh_;
    Params p_;                      // as last set
    Params q_;                      // this frame's (taken at its first slice: L and R see the same)
    int n_, hop_, pos_, step_;
    bool pending_;                  // a finished frame waits for the next boundary
    bool capNow_;                   // this frame re-captures
    float* in_[2];                  // last n input samples
    float* acc_[2];                 // overlap-add accumulator
    float* fb_[2];                  // this frame: windowed input, then its resynthesis (time domain)
    float* sp_[2];                  // this frame's spectrum (ordered pffft layout)
    float* work_;
    float* M_[2];                   // store: magnitude, true frequency (bins), frame-centred phase (turns)
    float* F_[2];
    float* P_[2];
    float* php_[2];                 // last frame's analysis phase (turns)
    float* A_[2];                   // per output bin: last frame's output phase (the pitched accumulator)
    float* mk_[2];                  // per bin: the eased band gate
    float* cur_[2];                 // this frame's unpitched output phase per bin (analysis -> synthesis)
    float* tL_, *tR_, *sL_, *sR_;   // band targets and smoothed gains
    float* eff_[2];                 // band gates
    uint32_t rng_, nrng_;
    float ns_, u_, mean_, thr_;
    int nb_;
    bool first_, reroll_;
    int cap_;
    float lastSemis_;
    int since_;                     // hops since the last pitch change (the reseed)
    bool rs_;
    int hops_;
};

}  // namespace specbands
