// Rosin: a bowed modal body with real stick-slip friction (sc_friction's engine; docs/FRICTION.md "Rosin").
// SC-free: the adapter is rosin_plugin.cpp, the tests tests/test_rosin.cpp.
//
// The body: up to 16 modes, each a damped oscillator  x'' + 2 sigma x' + w^2 x = f  (velocity u = x' radiates),
// integrated with the trapezoidal rule (A-stable: any loss >= 0 and any change of it per block is stable; the
// frequency is prewarped, so a mode rings at its frequency). The state is physical (displacement, velocity), so a
// change of loss takes energy out of what is already ringing: the choke is never an output gain.
//
// The bow: a contact at the bow point, where the body's velocity is v = sum phi_k u_k. The bow moves at vb and
// presses with fn; friction follows a curve from static (mus) down to dynamic (mud) friction as the slip grows
// (mu(d) = mud + (mus - mud) v0 / (v0 + d)). Each sample the contact force is solved exactly against the body's
// instantaneous response (v = v_free + Y F): it sticks while the force needed to hold it is below mus x fn, else it
// slips at the one slip speed where the curve and the body agree (a quadratic, one positive root). Helmholtz
// motion, squeaks, raucous scrapes and pitch flattening under pressure come out of this, nothing is faked.
//
// fn is in velocity units: the contact can hold the bow point against a slip of up to mus x fn (with a rigid
// contact). So fn compared with vb is what matters: fn << vb = the bow skates (surface sound), fn ~ vb = a tone,
// fn >> vb = creaks and raucous sticking.
//
// An optional compliant contact (cSlack > 0): the bow touches the body through a small mass on a spring: the
// spring winds up while it sticks and lets go in a burst: creaking hinges, groaning wood. cSlack = how far (in the
// modes' displacement units) the spring winds before its pull equals fn's holding force: creaks come at about
// vb / (mus x cSlack) a second. The mass is set so the contact rings at cFreq. Roughness: the contact pressure wobbles with band-limited noise (rosin grain, scrape).
//
// External forces (per sample): ext (a strike, the input) through phi, coup (the other body) through cn; both
// scaled by the sample rate so that an input sample of height h moves a mode's velocity by h x weight, as a Ringz
// rings at an impulse's height: the levels, the coupling bound and the input governor of the Ringz version hold.
#ifndef ROSIN_H
#define ROSIN_H

namespace rosin {

const int kModes = 16;

struct Contact {
    float vb;       // bow speed (>= 0; the patch's bow amount x the speed scale)
    float fn;       // bow pressure, velocity units (see above); 0 = the bow is off the body
    float mus;      // static friction coefficient
    float mud;      // dynamic friction coefficient (< mus)
    float v0;       // the slip speed over which friction falls from mus towards mud
    float rough;    // pressure wobble 0..1
    float roughHz;  // its bandwidth
    float cSlack;   // compliant contact: its wind-up before it slips (0 = rigid)
    float cFreq;    // its spring's frequency (Hz)
    float cDamp;    // its damping ratio
};

class Body {
public:
    void init(double sr);
    void reset();
    // per block: n modes (rest silent): frequency (Hz), loss sigma (1/s, amplitude decay rate = 6.9078 / T60),
    // bow / strike weight phi (the mode's shape at the bow point), radiation out, coupling weight cn
    void set_modes(const float* f, const float* sigma, const float* phi, const float* out, const float* cn, int n);
    void set_contact(const Contact& c);     // vb and fn glide over the next block (no zipper)
    // ext / coup may be 0 (silence); out0 = the even modes (0, 2, ...), out1 = the odd ones
    void process(const float* ext, const float* coup, float* out0, float* out1, int n);
    float slip_fraction() const { return slipFrac; }   // of the last block's samples with the bow on: slipping
    float bow_force() const { return lastF; }          // the last sample's contact force
    double energy() const;                              // sum of the modes' energies (tests)

private:
    double sr, T;
    int n;
    // per mode: state and trapezoid coefficients (u1 = A u0 + B x0 + C (f0 + f1); x1 = x0 + T/2 (u0 + u1))
    double x[kModes], u[kModes], fprev[kModes];
    double A[kModes], B[kModes], C[kModes], w2[kModes];
    float phi[kModes], outw[kModes], cn[kModes];
    double Y;               // sum phi^2 C: the bow point's instantaneous admittance
    // the compliant contact (relative to the bow): e, ep, its previous force
    double ce, cep, cfprev, cA, cB, cC, cY, cInvM;
    bool compliant;
    Contact cur, tgt;
    bool first;
    // roughness noise
    unsigned int seed;
    double rz, rk;
    float slipFrac, lastF;
};

}  // namespace rosin

#endif
