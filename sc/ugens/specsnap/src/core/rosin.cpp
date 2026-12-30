// Rosin: see rosin.h.
#include "rosin.h"

#include <math.h>

namespace rosin {

static const double kPi = 3.14159265358979323846;

void Body::init(double sampleRate) {
    sr = sampleRate > 1000.0 ? sampleRate : 48000.0;
    T = 1.0 / sr;
    n = 0;
    seed = 22222u;
    // roughness noise: a one-pole low-pass; its coefficient is set with the contact
    rk = 0.1;
    first = true;
    Contact c;
    c.vb = 0.f; c.fn = 0.f; c.mus = 0.8f; c.mud = 0.3f; c.v0 = 0.02f; c.rough = 0.f; c.roughHz = 2000.f;
    c.cSlack = 0.f; c.cFreq = 40.f; c.cDamp = 0.05f;
    cur = tgt = c;
    for (int k = 0; k < kModes; ++k) {
        phi[k] = outw[k] = cn[k] = 0.f;
        A[k] = 1.0; B[k] = 0.0; C[k] = 0.0; w2[k] = 0.0;
    }
    Y = 0.0;
    compliant = false;
    cA = 1.0; cB = 0.0; cC = 0.0; cY = 0.0; cInvM = 0.0;
    reset();
}

void Body::reset() {
    for (int k = 0; k < kModes; ++k) x[k] = u[k] = fprev[k] = 0.0;
    ce = cep = cfprev = 0.0;
    rz = 0.0;
    slipFrac = 0.f;
    lastF = 0.f;
}

static void coefs(double f, double sigma, double sr, double T, double* a, double* b, double* c, double* ww) {
    if (!(f > 1.0)) f = 1.0;
    if (f > 0.45 * sr) f = 0.45 * sr;
    if (!(sigma > 0.0)) sigma = 0.0;
    const double w = 2.0 * sr * tan(kPi * f / sr);      // prewarped: the discrete resonance sits at f
    const double q = w * w * T * T * 0.25;
    const double d = 1.0 + sigma * T + q;
    *a = (1.0 - sigma * T - q) / d;
    *b = -T * w * w / d;
    *c = 0.5 * T / d;
    *ww = w * w;
}

void Body::set_modes(const float* f, const float* sigma, const float* ph, const float* out, const float* cw, int count) {
    n = count < 0 ? 0 : (count > kModes ? kModes : count);
    Y = 0.0;
    for (int k = 0; k < kModes; ++k) {
        if (k < n) {
            coefs(f[k], sigma[k], sr, T, &A[k], &B[k], &C[k], &w2[k]);
            phi[k] = ph[k] == ph[k] ? ph[k] : 0.f;
            outw[k] = out[k] == out[k] ? out[k] : 0.f;
            cn[k] = cw[k] == cw[k] ? cw[k] : 0.f;
        } else {
            // unused: silent, and whatever was ringing dies within a few ms
            coefs(1000.0, 2000.0, sr, T, &A[k], &B[k], &C[k], &w2[k]);
            phi[k] = outw[k] = cn[k] = 0.f;
        }
        Y += (double)phi[k] * phi[k] * C[k];
    }
}

void Body::set_contact(const Contact& c) {
    tgt = c;
    if (!(tgt.vb == tgt.vb)) tgt.vb = 0.f;
    if (!(tgt.fn > 0.f)) tgt.fn = 0.f;
    if (!(tgt.mus > 0.f)) tgt.mus = 0.f;
    if (!(tgt.mud >= 0.f)) tgt.mud = 0.f;
    if (tgt.mud > tgt.mus) tgt.mud = tgt.mus;
    if (!(tgt.v0 > 1e-6f)) tgt.v0 = 1e-6f;
    if (!(tgt.rough > 0.f)) tgt.rough = 0.f;
    if (first) { cur = tgt; first = false; }
    double fc = tgt.roughHz > 10.f ? tgt.roughHz : 10.0;
    if (fc > 0.45 * sr) fc = 0.45 * sr;
    rk = 1.0 - exp(-2.0 * kPi * fc / sr);
    compliant = tgt.cSlack > 1e-9f && Y > 0.0;
    if (compliant) {
        const double fcon = tgt.cFreq > 1.f ? tgt.cFreq : 1.0;
        const double sig = (tgt.cDamp > 0.f ? tgt.cDamp : 0.0) * 2.0 * kPi * fcon;
        double ww;
        coefs(fcon, sig, sr, T, &cA, &cB, &cC, &ww);
        // the spring: its pull at cSlack = fn's normal force; the mass: rings at fcon (per unit mass in coefs)
        const double FN = (tgt.fn > 1e-4f ? tgt.fn : 1e-4) / Y;
        const double k = FN / tgt.cSlack;
        cInvM = ww / k;
        cY = cC * cInvM;
    } else {
        cY = 0.0;
        cInvM = 0.0;
        ce = cep = cfprev = 0.0;
    }
}

double Body::energy() const {
    double e = 0.0;
    for (int k = 0; k < kModes; ++k) e += 0.5 * (u[k] * u[k] + w2[k] * x[k] * x[k]);
    return e;
}

void Body::process(const float* ext, const float* coup, float* out0, float* out1, int len) {
    double uh[kModes], fe[kModes];
    const double halfT = 0.5 * T;
    const double nscale = 1.0 / sqrt(rk / (2.0 - rk)) * 0.577;   // the low-passed noise back to about +-1 spread
    const double mus = tgt.mus, mud = tgt.mud, v0 = tgt.v0;
    const double Yt = Y + cY;
    int on = 0, slips = 0;
    double F = 0.0;
    for (int i = 0; i < len; ++i) {
        const double fr = (double)(i + 1) / len;
        const double vb = cur.vb + (tgt.vb - cur.vb) * fr;
        const double fn = cur.fn + (tgt.fn - cur.fn) * fr;
        const double rough = cur.rough + (tgt.rough - cur.rough) * fr;
        const double e = ext ? (double)ext[i] * sr : 0.0;
        const double c = coup ? (double)coup[i] * sr : 0.0;
        double vh = 0.0;
        for (int k = 0; k < kModes; ++k) {
            fe[k] = phi[k] * e + cn[k] * c;
            uh[k] = A[k] * u[k] + B[k] * x[k] + C[k] * (fprev[k] + fe[k]);
            vh += phi[k] * uh[k];
        }
        double eph = 0.0;
        if (compliant) eph = cA * cep + cB * ce + cC * cfprev;
        // the pressure, with the rosin's grain
        seed = seed * 1664525u + 1013904223u;
        const double white = (double)(seed >> 8) * (2.0 / 16777216.0) - 1.0;
        rz += rk * (white - rz);
        double fnE = fn;
        if (rough > 0.0) {
            const double m = 1.0 + rough * rz * nscale;
            fnE = m > 0.0 ? fn * m : 0.0;
        }
        F = 0.0;
        if (fnE > 0.0 && Y > 0.0) {
            ++on;
            const double FN = fnE / Y;                 // the normal force (fn is in velocity units: rosin.h)
            const double a0 = vb + eph - vh;           // the slip if the contact pushed nothing
            const double fst = a0 / Yt;                // the force that holds it at no slip
            if (fabs(fst) <= mus * FN) {
                F = fst;                               // sticks
            } else {
                // slips: d = |a0| - Yt FN mu(d), mu(d) = mud + (mus - mud) v0 / (v0 + d): one positive root
                const double a = fabs(a0), fm = Yt * FN;
                const double cc = a - fm * mud, kk = fm * (mus - mud);
                const double p = cc - v0;
                double disc = p * p + 4.0 * v0 * (cc - kk);
                if (disc < 0.0) disc = 0.0;
                double d = 0.5 * (p + sqrt(disc));
                if (d < 0.0) d = 0.0;
                const double mu = mud + (mus - mud) * v0 / (v0 + d);
                F = (a0 > 0.0 ? 1.0 : -1.0) * FN * mu;
                ++slips;
            }
        }
        double o0 = 0.0, o1 = 0.0;
        for (int k = 0; k < kModes; ++k) {
            const double un = uh[k] + C[k] * phi[k] * F;
            x[k] += halfT * (u[k] + un);
            u[k] = un;
            fprev[k] = fe[k] + phi[k] * F;
            if (k & 1) o1 += outw[k] * un; else o0 += outw[k] * un;
        }
        if (compliant) {
            const double fc = -F * cInvM;
            const double epn = eph + cC * fc;
            ce += halfT * (cep + epn);
            cep = epn;
            cfprev = fc;
        }
        out0[i] = (float)o0;
        out1[i] = (float)o1;
    }
    cur = tgt;
    lastF = (float)F;
    slipFrac = on > 0 ? (float)slips / on : 0.f;
    // a safety net: anything not finite starts the body again, silent
    const double en = energy() + ce * ce + cep * cep;
    if (!(en == en) || en > 1e12) {
        reset();
        for (int i = 0; i < len; ++i) out0[i] = out1[i] = 0.f;
    }
}

}  // namespace rosin
