// Rosin: the SuperCollider adapter (scsynth plugin API 3, SuperCollider 3.10.4 headers). All DSP is in core/rosin.*
// (SC-free); this file moves the controls and fills the outputs.
//
// Inputs (classes/Rosin.sc): 0 ext, 1 coup (audio), 2 vb, 3 fn, 4 mus, 5 mud, 6 v0, 7 rough, 8 roughHz, 9 cSlack,
// 10 cFreq, 11 cDamp, 12 numModes (control), then 16 each of freq, sigma, phi, out, cn (control).
// Outputs (audio): 0 the even modes, 1 the odd modes, 2 the share of the block's samples slipping (one value a block).
//
// Real-time: no allocation; the body lives in the unit (fixed arrays).
#include "SC_PlugIn.h"

#include "rosin.h"

static InterfaceTable* ft;

namespace {
enum { kExt, kCoup, kVb, kFn, kMus, kMud, kV0, kRough, kRoughHz, kSlack, kCFreq, kCDamp, kNum, kArrays };
const int kNumInputs = kArrays + 5 * rosin::kModes;
const int kNumOutputs = 3;
}

struct Rosin : public Unit {
    rosin::Body body;
};

extern "C" {
void Rosin_Ctor(Rosin* unit);
}

static void Rosin_next(Rosin* unit, int inNumSamples) {
    const int M = rosin::kModes;
    float f[M], sg[M], ph[M], ou[M], cn[M];
    for (int k = 0; k < M; ++k) {
        f[k] = IN0(kArrays + k);
        sg[k] = IN0(kArrays + M + k);
        ph[k] = IN0(kArrays + 2 * M + k);
        ou[k] = IN0(kArrays + 3 * M + k);
        cn[k] = IN0(kArrays + 4 * M + k);
    }
    rosin::Body& b = unit->body;
    b.set_modes(f, sg, ph, ou, cn, (int)IN0(kNum));
    rosin::Contact c;
    c.vb = IN0(kVb);
    c.fn = IN0(kFn);
    c.mus = IN0(kMus);
    c.mud = IN0(kMud);
    c.v0 = IN0(kV0);
    c.rough = IN0(kRough);
    c.roughHz = IN0(kRoughHz);
    c.cSlack = IN0(kSlack);
    c.cFreq = IN0(kCFreq);
    c.cDamp = IN0(kCDamp);
    b.set_contact(c);
    b.process(IN(kExt), IN(kCoup), OUT(0), OUT(1), inNumSamples);
    const float s = b.slip_fraction();
    float* o2 = OUT(2);
    for (int i = 0; i < inNumSamples; ++i) o2[i] = s;
}

static void Rosin_next_silent(Rosin* unit, int inNumSamples) {
    for (int o = 0; o < (int)unit->mNumOutputs; ++o) {
        float* out = OUT(o);
        for (int i = 0; i < inNumSamples; ++i) out[i] = 0.f;
    }
}

void Rosin_Ctor(Rosin* unit) {
    if (unit->mNumInputs < (uint32)kNumInputs || unit->mNumOutputs < (uint32)kNumOutputs ||
        INRATE(kExt) != calc_FullRate || INRATE(kCoup) != calc_FullRate) {
        Print("Rosin: wrong inputs or outputs (ext and coup must be audio rate, 5 x 16 mode values); silent\n");
        SETCALC(Rosin_next_silent);
        ClearUnitOutputs(unit, 1);
        return;
    }
    unit->body.init((double)SAMPLERATE);
    SETCALC(Rosin_next);
    ClearUnitOutputs(unit, 1);
}

PluginLoad(Rosin) {
    ft = inTable;
    DefineSimpleUnit(Rosin);
}
