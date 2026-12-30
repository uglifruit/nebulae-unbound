// Vessel: the SuperCollider adapter (scsynth plugin API 3, SuperCollider 3.10.4 headers). All DSP is in
// core/vessel.* (SC-free); this file moves the controls and fills the outputs.
//
// Inputs (classes/Vessel.sc): 0 pumpA, 1 pumpB, 2 ventA, 3 ventB, 4 connect, 5 leak, 6 volA, 7 volB, 8 relief,
// 9 tension, 10 air (control), 11 the audio input (audio), then 5 voices x (freq, open, chamber, type) (control).
// Outputs (audio): 0..4 the voices, 5 / 6 chamber A / B's machine (safety valve, vent, pump), 7 / 8 the chambers'
// pressures (one value a block).
//
// Real-time: no allocation; the engine (with its delay lines, ~80 kB) lives in the unit.
#include "SC_PlugIn.h"

#include "vessel.h"

static InterfaceTable* ft;

namespace {
enum { kPumpA, kPumpB, kVentA, kVentB, kConnect, kLeak, kVolA, kVolB, kRelief, kTension, kAir, kIn, kVoiceIn };
const int kNumInputs = kVoiceIn + 4 * vessel::kVoices;
const int kNumOutputs = vessel::kVoices + 4;
}

struct Vessel : public Unit {
    vessel::Engine eng;
};

extern "C" {
void Vessel_Ctor(Vessel* unit);
}

static void Vessel_next(Vessel* unit, int inNumSamples) {
    vessel::Params p;
    p.pump[0] = IN0(kPumpA);
    p.pump[1] = IN0(kPumpB);
    p.vent[0] = IN0(kVentA);
    p.vent[1] = IN0(kVentB);
    p.connect = IN0(kConnect);
    p.leak = IN0(kLeak);
    p.volume[0] = IN0(kVolA);
    p.volume[1] = IN0(kVolB);
    p.relief = IN0(kRelief);
    p.tension = IN0(kTension);
    p.air = IN0(kAir);
    for (int k = 0; k < vessel::kVoices; ++k) {
        const int b = kVoiceIn + 4 * k;
        p.freq[k] = IN0(b);
        p.open[k] = IN0(b + 1);
        p.chamber[k] = IN0(b + 2) > 0.5f ? 1 : 0;
        p.type[k] = (int)(IN0(b + 3) + 0.5f);
    }
    vessel::Engine& e = unit->eng;
    e.set(p);
    float* vo[vessel::kVoices];
    float* mo[2];
    for (int k = 0; k < vessel::kVoices; ++k) vo[k] = OUT(k);
    mo[0] = OUT(vessel::kVoices);
    mo[1] = OUT(vessel::kVoices + 1);
    e.process(IN(kIn), vo, mo, inNumSamples);
    for (int c = 0; c < 2; ++c) {
        float* o = OUT(vessel::kVoices + 2 + c);
        const float v = e.pressure(c);
        for (int i = 0; i < inNumSamples; ++i) o[i] = v;
    }
}

static void Vessel_next_silent(Vessel* unit, int inNumSamples) {
    for (int o = 0; o < (int)unit->mNumOutputs; ++o) {
        float* out = OUT(o);
        for (int i = 0; i < inNumSamples; ++i) out[i] = 0.f;
    }
}

void Vessel_Ctor(Vessel* unit) {
    if (unit->mNumInputs < (uint32)kNumInputs || unit->mNumOutputs < (uint32)kNumOutputs ||
        INRATE(kIn) != calc_FullRate) {
        Print("Vessel: wrong inputs or outputs (12 + 5 x 4 inputs, the input audio rate, 9 outputs); silent\n");
        SETCALC(Vessel_next_silent);
        ClearUnitOutputs(unit, 1);
        return;
    }
    unit->eng.init((double)SAMPLERATE);
    SETCALC(Vessel_next);
    ClearUnitOutputs(unit, 1);
}

PluginLoad(Vessel) {
    ft = inTable;
    DefineSimpleUnit(Vessel);
}
