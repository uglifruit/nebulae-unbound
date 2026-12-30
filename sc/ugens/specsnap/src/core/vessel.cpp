// Vessel: see vessel.h.
#include "vessel.h"

#include <math.h>

namespace vessel {

static const double kPi = 3.14159265358979323846;
// air each voice draws at pressure 1, valve open (pressure x volume / s)
static const double kDraw[kNumTypes] = {0.75, 1.05, 0.6, 0.9, 1.2};   // (a steady turn feeds one or two voices: a second valve on the same pump starves the first)

static inline double clipd(double x, double lo, double hi) { return x < lo ? lo : (x > hi ? hi : x); }
// the flue's jet: its delay in periods at P = tension, and its gain (tuned: tests/test_vessel.cpp)
static double kFlueJet = 0.5, kFlueGain = 1.0, kFlueLp = 3.0;
// the reed's breath at P = tension (it speaks from ~0.55 and shuts past ~1)
static double kReedBreath = 1.0;

void tune(int which, double v) {
    if (which == 0) kFlueJet = v;
    else if (which == 1) kFlueGain = v;
    else if (which == 2) kReedBreath = v;
    else if (which == 3) kFlueLp = v;
}

void Delay::clear() {
    for (int i = 0; i < kMaxDelay; ++i) buf[i] = 0.f;
    w = 0;
}

float Delay::read(double d) const {
    if (d < 1.0) d = 1.0;
    if (d > kMaxDelay - 2) d = kMaxDelay - 2;
    const double pos = (double)w - d;
    const double fl = floor(pos);
    const int i0 = ((int)fl) & (kMaxDelay - 1);
    const int i1 = (i0 + 1) & (kMaxDelay - 1);
    const double fr = pos - fl;
    return (float)(buf[i0] + (buf[i1] - buf[i0]) * fr);
}

void Engine::init(double sampleRate) {
    sr = sampleRate > 1000.0 ? sampleRate : 48000.0;
    dt = 1.0 / sr;
    kRadK = 1.0 - exp(-2.0 * kPi * 7500.0 / sr);
    seed = 777u;
    Params p;
    for (int c = 0; c < 2; ++c) { p.pump[c] = 0.f; p.vent[c] = 0.f; p.volume[c] = 1.f; }
    p.connect = 0.f; p.leak = 0.02f; p.relief = 2.f; p.tension = 1.f; p.air = 0.3f;
    for (int k = 0; k < kVoices; ++k) { p.freq[k] = 220.f; p.open[k] = 0.f; p.chamber[k] = k & 1; p.type[k] = k; }
    prm = p;
    reset();
}

void Engine::reset() {
    for (int c = 0; c < 2; ++c) {
        P[c] = 0.0; vx[c] = vv[c] = ring1[c] = ring2[c] = hissLp[c] = pumpLp[c] = 0.0;
        clicks[c] = 0;
    }
    for (int k = 0; k < kVoices; ++k) {
        Voice& vc = v[k];
        vc.type = prm.type[k];
        vc.phaseX = vc.phaseV = 0.0;
        vc.r1 = vc.r2 = vc.rb1 = vc.rb2 = 0.0;
        vc.wb0 = 0.0; vc.wa1 = 0.0; vc.wa2 = 0.0;
        vc.lp = vc.dcx = vc.dcy = vc.o1 = vc.o2 = 0.0;
        vc.open = 0.0;
        vc.stage = 0;
        vc.draw = 0.f;
        vc.bore.clear();
        vc.jet.clear();
    }
}

void Engine::set(const Params& p) {
    prm = p;
    for (int c = 0; c < 2; ++c) {
        prm.pump[c] = p.pump[c] == p.pump[c] ? (float)clipd(p.pump[c], 0.0, 100.0) : 0.f;
        prm.vent[c] = p.vent[c] == p.vent[c] ? (float)clipd(p.vent[c], 0.0, 1.0) : 0.f;
        prm.volume[c] = p.volume[c] == p.volume[c] ? (float)clipd(p.volume[c], 0.05, 20.0) : 1.f;
    }
    prm.connect = p.connect == p.connect ? (float)clipd(p.connect, 0.0, 1.0) : 0.f;
    prm.leak = p.leak == p.leak ? (float)clipd(p.leak, 0.0, 50.0) : 0.f;
    prm.relief = p.relief == p.relief ? (float)clipd(p.relief, 0.0, 20.0) : 0.f;
    prm.tension = p.tension == p.tension ? (float)clipd(p.tension, 0.3, 3.0) : 1.f;
    prm.air = p.air == p.air ? (float)clipd(p.air, 0.0, 1.0) : 0.f;
    for (int k = 0; k < kVoices; ++k) {
        prm.freq[k] = p.freq[k] == p.freq[k] ? (float)clipd(p.freq[k], 20.0, 0.4 * sr) : 220.f;
        prm.open[k] = p.open[k] == p.open[k] ? (float)clipd(p.open[k], 0.0, 1.0) : 0.f;
        prm.chamber[k] = p.chamber[k] ? 1 : 0;
        const int t = p.type[k];
        prm.type[k] = (t >= 0 && t < kNumTypes) ? t : kReed;
        if (prm.type[k] != v[k].type) {
            // a new kind of voice in this slot: it starts from rest
            Voice& vc = v[k];
            vc.type = prm.type[k];
            vc.phaseX = vc.phaseV = vc.r1 = vc.r2 = vc.rb1 = vc.rb2 = vc.lp = vc.dcx = vc.dcy = vc.o1 = vc.o2 = 0.0;
            vc.stage = 0;
            vc.bore.clear();
            vc.jet.clear();
        }
    }
}

double Engine::white() {
    seed = seed * 1664525u + 1013904223u;
    return (double)(seed >> 8) * (2.0 / 16777216.0) - 1.0;
}

// a self-oscillator x'' = -w^2 x + mu w (g - x^2) x': the damping half implicit (stable), the growth explicit
// (bounded by the x^2 term); x clipped as a last safety
static inline void vdp(double& x, double& v, double w, double mu, double g, double dt) {
    const double d = mu * w * (g - x * x);
    double vn = v + dt * (-w * w * x);
    if (d < 0.0) vn = vn / (1.0 - dt * d);
    else vn = vn * (1.0 + dt * d);
    v = vn;
    x += dt * v;
    if (x > 6.0) { x = 6.0; if (v > 0.0) v = 0.0; }
    if (x < -6.0) { x = -6.0; if (v < 0.0) v = 0.0; }
}

float Engine::voice_tick(Voice& vc, int k, double pm, double noise, double ex) {
    const double t = prm.tension;
    const double f = prm.freq[k];
    double out = 0.0;
    switch (vc.type) {
    case kReed: {
        // the STK clarinet: a reed table on a cylindrical bore (round trip = half a period)
        const double L = clipd(0.5 * sr / f - 1.0, 2.0, kMaxDelay - 3);
        // (the breath grows slowly with the pressure: it speaks from ~0.5 x tension and beats shut near 2)
        // (its slope worked out once a block, vc.bk: breath = bk x pm near the block's pressure)
        const double breath = vc.bk * pm * (1.0 + noise * 0.08);
        const double b = vc.bore.read(L);
        const double refl = 0.5 * (b + vc.lp);
        vc.lp = b;
        const double pd = -0.95 * refl - breath;
        const double r = clipd(0.7 - 0.3 * pd, -1.0, 1.0);
        const double nv = breath + pd * r + ex;            // (the audio input rings the bore)
        vc.bore.write((float)nv);
        out = 0.6 * nv;
        break;
    }
    case kFlue: {
        // a jet on an open pipe: the returning wave deflects the jet, which reaches the edge a jet-delay later and
        // drives the pipe through a saturating edge (tanh). The jet's speed ~ sqrt(P), so its delay shortens as
        // the pressure rises and the pipe jumps to its higher modes: it overblows
        const double Lb = clipd(sr / f - 1.0, 4.0, kMaxDelay - 3);
        const double pj = pm > 0.02 ? pm : 0.02;
        // (the jet's delay: half a period at P = tension, halving as the pressure doubles: the octave takes over
        // near twice the speaking pressure)
        const double tau = vc.btau;                        // (once a block)
        const double b = vc.bore.read(Lb);
        // the pipe's losses grow with frequency (radiation): a one-pole low-pass at kFlueLp x its pitch
        const double la = vc.bla;
        vc.lp = la * b + (1.0 - la) * vc.lp;
        const double refl = 0.88 * vc.lp;                  // a round trip of an open pipe (two inversions)
        vc.jet.write((float)refl);
        const double jd = vc.jet.read(tau);
        // the edge: small-signal gain grows with the pressure (it speaks above ~0.3 x tension), the amplitude with
        // the jet's speed; inverting (the jet's deflection lags the acoustic flow)
        const double G = kFlueGain * 0.14 * pj / (0.3 * t), A = 0.3 * sqrt(pj);
        const double Aon = pm > 0.0 ? 0.3 * sqrt(pm) : 0.0;   // (a shut valve: no jet, no hiss)
        double nb = refl - Aon * tanh((G / A) * jd + noise * 0.3) + ex;
        // DC block inside the loop
        const double dcn = nb - vc.dcx + 0.995 * vc.dcy;
        vc.dcx = nb;
        vc.dcy = dcn;
        nb = dcn;
        vc.bore.write((float)nb);
        out = 0.3 * nb;
        return (float)radiate(vc, out);
    }
    case kFreeReed: {
        const double pth = 0.3 * t;
        const double g = clipd((pm - pth) / pth, -1.0, 4.0);
        if (fabs(vc.phaseX) < 1e-6 && pm > pth) vc.phaseX = 1e-3 * (noise + 0.1);
        // (the nonlinearity scaled by g: the waveform keeps its shape, the amplitude grows as sqrt(g); the small
        // flattening of a van der Pol oscillator at mu 0.5 compensated)
        vdp(vc.phaseX, vc.phaseV, 2.0 * kPi * f * 1.025, g > 0.02 ? 0.5 / g : 0.5, g, dt);
        const double gap = clipd(1.0 + 0.45 * vc.phaseX, 0.0, 3.0);
        out = gap * gap * sqrt(pm > 0.0 ? pm : 0.0) * 0.25 + noise * 0.03 * pm * gap;
        break;
    }
    case kWhistle: {
        // a band-pass (coefficients per block) with its own output fed back through tanh, plus jet noise
        const double pp = pm > 0.0 ? pm : 0.0;
        const double in = ex + noise * pp * sqrt(pp) * 0.25 * (0.3 + prm.air) +
                          tanh(3.0 * vc.rb1) / 3.0 * (1.12 * pm / (0.32 * t));
        const double y = vc.wb0 * (in - vc.r2) - vc.wa1 * vc.rb1 - vc.wa2 * vc.rb2;
        vc.r2 = vc.r1;
        vc.r1 = in;
        vc.rb2 = vc.rb1;
        vc.rb1 = clipd(y, -4.0, 4.0);
        out = 0.35 * vc.rb1;
        break;
    }
    default: {   // kSquealer
        const double pth = 0.25 * t;
        const double g = clipd((pm - pth) / pth, -1.0, 3.0);
        const double w = vc.bw;                            // (once a block: the pitch climbs with the pressure)
        if (fabs(vc.phaseX) < 1e-6 && pm > pth) vc.phaseX = 1e-3 * (noise + 0.1);
        // raspier as it is pushed (relaxation), the nonlinearity scaled by g so the pitch follows the pressure
        const double m = 1.0 + 2.0 * clipd(pm / t - 1.0, 0.0, 2.0);
        const double gg = g + 0.3 * noise * g;
        vdp(vc.phaseX, vc.phaseV, clipd(w, 20.0, 0.3 * kPi * sr), gg > 0.02 ? m / gg : m, gg, dt);
        const double gap = clipd(1.0 + 0.6 * vc.phaseX, 0.0, 4.0);
        out = gap * gap * sqrt(pm > 0.0 ? pm : 0.0) * 0.12 + noise * 0.05 * pm * gap;
        break;
    }
    }
    // DC block (not for the flue: it has its own on the reflection)
    const double y = out - vc.dcx + 0.995 * vc.dcy;
    vc.dcx = out;
    vc.dcy = y;
    return (float)radiate(vc, y);
}

// every voice through a gentle 2-pole low-pass at 7.5 kHz (radiation; the reed table's and the squealer's corners
// are sharper than air makes them)
double Engine::radiate(Voice& vc, double x) {
    vc.o1 += kRadK * (x - vc.o1);
    vc.o2 += kRadK * (vc.o1 - vc.o2);
    return vc.o2;
}

void Engine::process(const float* ext, float* const* voiceOut, float* const* machineOut, int n) {
    const double glide = 1.0 - exp(-dt / 0.03);
    // the pressure-dependent shapes, once a block (the pressure moves slowly against a block; pow costs)
    for (int k = 0; k < kVoices; ++k) {
        Voice& vc = v[k];
        const double t = prm.tension, f = prm.freq[k];
        const double pmb = (P[prm.chamber[k]] > 0.0 ? P[prm.chamber[k]] : 0.0) * vc.open;
        if (vc.type == kReed) {
            // the breath grows slowly with the pressure: it speaks from ~0.5 x tension and beats shut near 2
            const double pq = pmb > 1e-4 ? pmb : 1e-4;
            vc.bk = 0.62 * kReedBreath * pow(pq / (0.5 * t), 0.35) / pq;
        } else if (vc.type == kFlue) {
            const double pj = pmb > 0.02 ? pmb : 0.02;
            vc.btau = clipd(kFlueJet * pow(t / pj, 0.9), 0.15, 1.2) * sr / f;
            vc.bla = 1.0 - exp(-2.0 * kPi * clipd(kFlueLp * f, 50.0, 0.45 * sr) / sr);
        } else if (vc.type == kSquealer) {
            vc.bw = 2.0 * kPi * f * pow(0.35 + 0.8 * pmb / t, 0.7);
        }
    }
    // the whistles' tuning for this block (from the pressure at its start), with their register's hysteresis
    for (int k = 0; k < kVoices; ++k) {
        Voice& vc = v[k];
        if (vc.type != kWhistle) continue;
        const double pm = P[prm.chamber[k]] * vc.open;
        const double t = prm.tension;
        if (vc.stage == 0 && pm > 1.6 * t) vc.stage = 1;
        else if (vc.stage == 1 && pm < 1.3 * t) vc.stage = 0;
        const double fw = clipd(prm.freq[k] * (vc.stage ? 2.0 : 1.0) * (1.0 + 0.04 * pm / t), 30.0, 0.4 * sr);
        const double w0 = 2.0 * kPi * fw / sr, q = 25.0;
        const double al = sin(w0) / (2.0 * q), a0 = 1.0 + al;
        vc.wb0 = al / a0;
        vc.wa1 = -2.0 * cos(w0) / a0;
        vc.wa2 = (1.0 - al) / a0;
    }
    // the safety valves' body ring (2-pole at 1100 Hz, ~30 ms)
    const double rr = exp(-1.0 / (0.03 * sr / 6.9)), rc = 2.0 * rr * cos(2.0 * kPi * 1100.0 / sr);
    const double wv = 2.0 * kPi * 35.0, zv = 0.15;
    const double hk = 1.0 - exp(-2.0 * kPi * 5000.0 / sr), pk = 1.0 - exp(-2.0 * kPi * 600.0 / sr);
    for (int i = 0; i < n; ++i) {
        double drawC[2] = {0.0, 0.0};
        for (int k = 0; k < kVoices; ++k) {
            Voice& vc = v[k];
            vc.open += (prm.open[k] - vc.open) * glide;
            const int c = prm.chamber[k];
            const double Pc = P[c] > 0.0 ? P[c] : 0.0;
            const double pm = Pc * vc.open;
            const double nz = white() * prm.air;
            voiceOut[k][i] = voice_tick(vc, k, pm, nz, ext ? (double)ext[i] * vc.open : 0.0);
            double d = kDraw[vc.type] * vc.open * sqrt(Pc);
            if (vc.type == kSquealer) d *= clipd(0.3 + 0.35 * (1.0 + 0.6 * vc.phaseX), 0.0, 2.0);
            vc.draw = (float)d;
            drawC[c] += d;
        }
        double q[2];
        for (int c = 0; c < 2; ++c) {
            const double Pc = P[c] > 0.0 ? P[c] : 0.0, sq = sqrt(Pc);
            const double qvent = 20.0 * prm.vent[c] * sq;   // (wide open: a chamber dumps in a fraction of a second)
            const double qrel = 60.0 * vx[c] * sq;
            q[c] = prm.pump[c] - qvent - prm.leak * Pc - drawC[c] - qrel;
            // the safety valve: lifts above the set pressure, slams onto its seat (a click into its ring)
            double imp = 0.0;
            if (prm.relief > 0.0) {
                // once lifted, the air meets more of the valve's face (a huddling chamber): it pops open and stays
                // open until the pressure is well below the set point (blowdown), then slams shut and the chamber
                // fills again: chatter, whose rate follows the pump and the chamber's size
                const double area = 1.0 + 0.3 * clipd(vx[c] / 0.05, 0.0, 1.0);
                const double force = (Pc * area - prm.relief) / prm.relief;
                if (vx[c] <= 0.0 && vv[c] <= 0.0 && force <= 0.0) {
                    vx[c] = vv[c] = 0.0;           // seated and pressed shut: at rest (no impacts, no ring)
                } else {
                    const bool lifted = vx[c] > 0.0;
                    vv[c] += dt * (wv * wv * (force - vx[c]) - 2.0 * zv * wv * vv[c]);
                    vx[c] += dt * vv[c];
                    if (vx[c] < 0.0) {
                        // it lands on its seat: a click into its ring (only coming down from a lift), a small bounce
                        if (lifted && vv[c] < -1e-4) { imp = clipd(-vv[c] / wv, 0.0, 2.0); if (imp > 0.01) ++clicks[c]; }
                        vx[c] = 0.0;
                        vv[c] = (lifted && vv[c] < 0.0) ? -0.3 * vv[c] : 0.0;
                        if (vv[c] < 1e-4) vv[c] = 0.0;
                    }
                }
            } else {
                vx[c] = vv[c] = 0.0;
            }
            const double ring = rc * ring1[c] - rr * rr * ring2[c] + imp * 3.0;
            ring2[c] = ring1[c];
            ring1[c] = ring;
            hissLp[c] += hk * (white() * (sqrt(qrel) * 0.5 + sqrt(qvent) * 0.25) - hissLp[c]);
            pumpLp[c] += pk * (white() * prm.pump[c] * 0.15 - pumpLp[c]);
            machineOut[c][i] = (float)(0.25 * ring + hissLp[c] + pumpLp[c]);
        }
        // the valve between the chambers (A -> B positive)
        const double dP = P[0] - P[1];
        const double qc = 2.0 * prm.connect * (dP > 0.0 ? 1.0 : -1.0) * sqrt(fabs(dP));
        q[0] -= qc;
        q[1] += qc;
        for (int c = 0; c < 2; ++c) P[c] = clipd(P[c] + dt * q[c] / prm.volume[c], 0.0, 20.0);
    }
    // a safety net: anything not finite starts again, silent
    for (int c = 0; c < 2; ++c)
        if (!(P[c] == P[c]) || !(vx[c] == vx[c])) { reset(); break; }
    for (int k = 0; k < kVoices; ++k) {
        const Voice& vc = v[k];
        if (!(vc.phaseX == vc.phaseX) || !(vc.rb1 == vc.rb1) || !(vc.lp == vc.lp) || !(vc.dcy == vc.dcy)) { reset(); break; }
    }
}

}  // namespace vessel
