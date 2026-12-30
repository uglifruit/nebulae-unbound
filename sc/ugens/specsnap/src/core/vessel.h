// Vessel: two air chambers that feed reeds, pipes and whistles (sc_vessel's engine; docs/VESSEL.md).
// SC-free: the adapter is vessel_plugin.cpp, the tests tests/test_vessel.cpp.
//
// Pressure is normalised: a reed shuts at about 1, voices speak from about 0.3 (x tension). Each chamber's
// pressure follows the air in and out of it every sample:
//   V dP/dt = pump - vent - leak - the voices' draw - the safety valve -+ the connecting valve
// so a voice that opens takes air the others were using (they sag, stutter or stop), and a chamber holds its
// pressure when nothing moves (only the slow leak).
//
// The voices (each on a chamber, through its valve; a valve opens and closes over ~30 ms):
//   Reed     a beating reed on a cylindrical bore (the STK clarinet's waveguide and reed table): a threshold,
//            odd harmonics, squeal when overblown
//   Flue     a jet on an open pipe (the STK flute's jet delay and jet table): the jet's delay shortens as the
//            pressure rises (jet speed ~ sqrt(P)), so it overblows to the octave and beyond
//   FreeReed a self-oscillating reed (a van der Pol oscillator whose negative damping grows with the pressure over
//            its threshold) through a gap-flow nonlinearity: harmonium buzz
//   Whistle  a resonator driven by jet noise and its own amplified output: a breathy tone above a threshold that
//            jumps up an octave past a higher one (with hysteresis), drifting sharp with pressure
//   Squealer a balloon neck: a strongly nonlinear self-oscillator whose pitch rises with the pressure and whose air
//            draw follows its own motion, so it shakes its chamber: a squeal that turns violent
// The safety valve: a spring-loaded poppet per chamber that lifts above `relief`; it vents, the pressure falls, it
// slams shut (a click), the pressure rises again: chatter, from burps to a buzz.
#ifndef VESSEL_H
#define VESSEL_H

namespace vessel {

void tune(int which, double v);   // tests only: 0 flue jet delay, 1 flue gain, 2 reed breath

enum VoiceType { kReed = 0, kFlue = 1, kFreeReed = 2, kWhistle = 3, kSquealer = 4, kNumTypes = 5 };
const int kVoices = 5;
const int kMaxDelay = 4096;      // samples: a reed pipe down to ~6 Hz at 48 kHz

struct Params {
    float pump[2];      // air in (pressure x volume per second)
    float vent[2];      // vent opening 0..1
    float connect;      // the valve between the chambers 0..1
    float leak;         // 1/s
    float volume[2];    // chamber volumes (0.1 .. 10; small = quick and jumpy)
    float relief;       // safety valve set pressure (0 = none)
    float tension;      // the voices' thresholds x this (0.5 .. 2)
    float air;          // breath noise in the voices 0..1
    float freq[kVoices];
    float open[kVoices];      // valve targets 0..1
    int chamber[kVoices];     // 0 / 1
    int type[kVoices];        // VoiceType
};

struct Delay {
    float buf[kMaxDelay];
    int w;
    void clear();
    void write(float x) { buf[w] = x; w = (w + 1) & (kMaxDelay - 1); }
    float read(double d) const;   // d samples ago (fractional, >= 1)
};

struct Voice {
    int type;
    double phaseX, phaseV;        // FreeReed / Squealer oscillator state
    double r1, r2, rb1, rb2;      // Whistle resonator state
    double wb0, wa1, wa2;         // and its coefficients (per block)
    double bk, btau, bla, bw;     // per block: the reed's breath slope, the flue's jet delay and loss, the squealer's w
    double lp, dcx, dcy;          // reflection filters, DC blocker
    double o1, o2;                // the output's low-pass
    double open;                  // the valve, gliding
    int stage;                    // Whistle register
    float draw;                   // last sample's air draw (pressure x volume / s)
    Delay bore, jet;
};

class Engine {
public:
    void init(double sr);
    void reset();
    void set(const Params& p);
    // ext: the audio input (may be 0), ringing the open reed, flue and whistle; out: kVoices voice signals and 2
    // machine signals (each chamber's safety valve, vent hiss and pump noise)
    void process(const float* ext, float* const* voiceOut, float* const* machineOut, int n);
    float pressure(int c) const { return (float)P[c]; }
    float valve_lift(int c) const { return (float)vx[c]; }
    int relief_clicks(int c) const { return clicks[c]; }   // seat impacts so far (tests)
    void set_pressure(int c, float p) { P[c & 1] = p > 0.f ? p : 0.f; }   // tests: hold a chamber at p

private:
    double sr, dt;
    Params prm;
    double P[2];
    Voice v[kVoices];
    // safety valves: lift, velocity; their body's ring (2-pole) state
    double vx[2], vv[2], ring1[2], ring2[2], hissLp[2], pumpLp[2];
    int clicks[2];
    unsigned int seed;
    double white();
    float voice_tick(Voice& vc, int k, double pm, double noise, double ex);
    double radiate(Voice& vc, double x);
    double kRadK;
};

}  // namespace vessel

#endif
