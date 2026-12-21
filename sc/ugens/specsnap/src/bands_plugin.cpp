// SpecBands: the SuperCollider adapter (scsynth plugin API 3, SuperCollider 3.10.4 headers). All DSP is in
// core/bands.* (SC-free); this file only moves buffers and controls. Same real-time rules as plugin.cpp
// (SpecSnap): FFT setup at PluginLoad, one RTAlloc in the constructor (3.10 throws when the pool is full: caught
// here, the unit then passes its input through and says so).
//
// Inputs (classes/SpecBands.sc): 0 inL, 1 inR (audio); 2 density, 3 size, 4 window, 5 overlap, 6 start, 7 speed
// (knob values 0..1), 8 semis, 9 freeze, 10 seal, 11 gather, 12 capture (trigger), 13 reroll (trigger),
// 14 spread, 15 decay, 16 flat (control); 17 seed (scalar). Two audio outputs: the wet signal, n + hop (2560) samples late.
#include <math.h>
#include <stdint.h>

#include "SC_PlugIn.h"

#include "bands.h"

static InterfaceTable* ft;

namespace {
enum {
    kInL, kInR, kDensity, kSize, kWindow, kOverlap, kStart, kSpeed, kSemis, kFreeze, kSeal, kGather, kCapture,
    kReroll, kSpread, kDecay, kFlat, kSeed, kNumInputs
};
}

struct SpecBands : public Unit {
    specbands::Engine eng;
    void* mem;
    float prevCap, prevRoll;
};

extern "C" {
void SpecBands_Ctor(SpecBands* unit);
void SpecBands_Dtor(SpecBands* unit);
}

static void* try_rtalloc(World* world, size_t bytes) {
    try {
        return RTAlloc(world, bytes);
    } catch (...) {     // 3.10: "alloc failed, increase server's memory allocation"; the pool is unchanged
        return 0;
    }
}

static void SpecBands_next(SpecBands* unit, int inNumSamples) {
    specbands::Params p;
    p.density = IN0(kDensity);
    p.size = IN0(kSize);
    p.window = IN0(kWindow);
    p.overlap = IN0(kOverlap);
    p.start = IN0(kStart);
    p.speed = IN0(kSpeed);
    p.semis = IN0(kSemis);
    p.freeze = IN0(kFreeze) > 0.5f;
    p.seal = IN0(kSeal) > 0.5f;
    p.gather = IN0(kGather) > 0.5f;
    p.flat = IN0(kFlat) > 0.5f;
    p.spread = IN0(kSpread);
    p.decay = IN0(kDecay);
    p.sr = (float)SAMPLERATE;
    unit->eng.set_params(p);
    const float cap = IN0(kCapture), roll = IN0(kReroll);
    if (cap > 0.f && unit->prevCap <= 0.f) unit->eng.capture();
    if (roll > 0.f && unit->prevRoll <= 0.f) unit->eng.reroll();
    unit->prevCap = cap;
    unit->prevRoll = roll;
    unit->eng.process(IN(kInL), IN(kInR), OUT(0), OUT(1), inNumSamples);
}

static void SpecBands_next_bypass(SpecBands* unit, int inNumSamples) {
    const float* l = IN(kInL);
    const float* r = IN(kInR);
    float* ol = OUT(0);
    float* orr = OUT(1);
    for (int i = 0; i < inNumSamples; ++i) {
        const float a = l[i], b = r[i];
        ol[i] = a;
        orr[i] = b;
    }
}

void SpecBands_Ctor(SpecBands* unit) {
    unit->mem = 0;
    unit->prevCap = 0.f;
    unit->prevRoll = 0.f;
    if (unit->mNumInputs < kNumInputs || INRATE(kInL) != calc_FullRate || INRATE(kInR) != calc_FullRate) {
        Print("SpecBands: inL and inR must be audio rate; passing through\n");
        SETCALC(SpecBands_next_bypass);
        ClearUnitOutputs(unit, 1);
        return;
    }
    const specbands::Shared* sh = specbands::shared();
    if (sh)
        unit->mem = try_rtalloc(unit->mWorld, specbands::Engine::bytes(sh->n));
    if (!unit->mem) {
        Print("SpecBands: out of real-time memory (needs %d KB); passing through\n",
              sh ? (int)(specbands::Engine::bytes(sh->n) / 1024) : 0);
        SETCALC(SpecBands_next_bypass);
        ClearUnitOutputs(unit, 1);
        return;
    }
    const float seed = IN0(kSeed);
    unit->eng.init(unit->mem, sh, (uint32_t)(seed > 0.f ? seed : 1.f));
    SETCALC(SpecBands_next);
    ClearUnitOutputs(unit, 1);
}

void SpecBands_Dtor(SpecBands* unit) {
    if (unit->mem)
        RTFree(unit->mWorld, unit->mem);
}

PluginLoad(SpecBands) {
    ft = inTable;
    if (!specbands::init_shared())
        Print("SpecBands: could not build the FFT setup\n");
    DefineDtorUnit(SpecBands);
}
