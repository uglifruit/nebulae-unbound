// Billow: the SuperCollider adapter (scsynth plugin API 3, SuperCollider 3.10.4 headers). All DSP is in
// core/billow.* (SC-free); this file moves the controls and the buffers.
//
// Inputs (classes/Billow.sc): 0 inL, 1 inR (audio), 2 space, 3..8 the knobs (start, size, density, overlap, blend,
// window: 0..1), 9..14 the envelope's amounts (-1..1, same order), 15 rise (s), 16 fall (s), 17 threshold (0..1),
// 18 mode (0 input, 1 wet, 2 triggered, 3 cycling), 19 swell, 20 burst, 21 clear (counters: a change = one event),
// 22 freeze, 23 reverse (0/1); all control rate. Outputs (audio): left, right, the envelope.
//
// Real-time safety: the constructor runs on the audio thread. It RTAllocs one block (Engine::bytes, ~4.2 MB at
// 48 kHz) and clears it once. SC 3.10's RTAlloc THROWS when the pool is full (see plugin.cpp): this file alone is
// built with exceptions and catches it; without the memory the unit passes its input through and says so once.
#include "SC_PlugIn.h"

#include "billow.h"

static InterfaceTable* ft;

namespace {
enum { kInL, kInR, kSpace, kBase, kAmt = kBase + billow::kNumDest, kRise = kAmt + billow::kNumDest, kFall, kThr,
       kMode, kSwell, kBurst, kClear, kFreeze, kReverse, kNumInputs };
}

struct Billow : public Unit {
    billow::Engine eng;
    void* mem;
};

extern "C" {
void Billow_Ctor(Billow* unit);
void Billow_Dtor(Billow* unit);
}

static void* try_rtalloc(World* world, size_t bytes) {
    try {
        return RTAlloc(world, bytes);
    } catch (...) {
        return 0;
    }
}

static inline int as_int(float v) { return (int)(v + (v < 0.f ? -0.5f : 0.5f)); }

static void read_params(Billow* unit, billow::Params& p) {
    p.space = as_int(IN0(kSpace));
    for (int d = 0; d < billow::kNumDest; ++d) {
        p.base[d] = IN0(kBase + d);
        p.amt[d] = IN0(kAmt + d);
    }
    p.rise = IN0(kRise);
    p.fall = IN0(kFall);
    p.threshold = IN0(kThr);
    p.mode = as_int(IN0(kMode));
    p.swell = as_int(IN0(kSwell));
    p.burst = as_int(IN0(kBurst));
    p.clear = as_int(IN0(kClear));
    p.freeze = IN0(kFreeze) > 0.5f;
    p.reverse = IN0(kReverse) > 0.5f;
}

static void Billow_next(Billow* unit, int inNumSamples) {
    billow::Params p;
    read_params(unit, p);
    unit->eng.set(p);
    unit->eng.process(IN(kInL), IN(kInR), OUT(0), OUT(1), OUT(2), inNumSamples);
}

static void Billow_next_bypass(Billow* unit, int inNumSamples) {
    const float* l = IN(kInL);
    const float* r = IN(kInR);
    float* ol = OUT(0);
    float* orr = OUT(1);
    float* oe = OUT(2);
    for (int i = 0; i < inNumSamples; ++i) {
        const float a = l[i], b = r[i];
        ol[i] = a;
        orr[i] = b;
        oe[i] = 0.f;
    }
}

void Billow_Ctor(Billow* unit) {
    unit->mem = 0;
    if (unit->mNumInputs < (uint32)kNumInputs || unit->mNumOutputs < 3 || INRATE(kInL) != calc_FullRate ||
        INRATE(kInR) != calc_FullRate) {
        Print("Billow: wrong inputs or outputs (24 inputs, the first two audio rate; 3 outputs); passing through\n");
        SETCALC(Billow_next_bypass);
        ClearUnitOutputs(unit, 1);
        return;
    }
    const size_t bytes = billow::Engine::bytes((double)SAMPLERATE);
    unit->mem = try_rtalloc(unit->mWorld, bytes);
    if (!unit->mem) {
        Print("Billow: out of real-time memory (needs %d KB); passing through\n", (int)(bytes / 1024));
        SETCALC(Billow_next_bypass);
        ClearUnitOutputs(unit, 1);
        return;
    }
    unit->eng.init(unit->mem, (double)SAMPLERATE);
    SETCALC(Billow_next);
    ClearUnitOutputs(unit, 1);
}

void Billow_Dtor(Billow* unit) {
    if (unit->mem)
        RTFree(unit->mWorld, unit->mem);
}

PluginLoad(Billow) {
    ft = inTable;
    DefineDtorUnit(Billow);
}
