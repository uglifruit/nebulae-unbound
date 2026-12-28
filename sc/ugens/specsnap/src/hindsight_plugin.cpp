// Hindsight: the SuperCollider adapter (scsynth plugin API 3, SuperCollider 3.10.4 headers). All DSP is in
// core/tape.* (SC-free); this file finds the chunk buffers, moves controls and fills the outputs.
//
// Inputs (classes/Hindsight.sc): 0 firstBuf, 1 numBufs (scalar: consecutive stereo buffers of the same power-of-two
// frame count = the tape), 2 inL, 3 inR (audio), 4 start, 5 range, 6 jog, 7 rate, 8 pause, 9 protect, 10 mark,
// 11 reset, 12 save (triggers: a rise above 0), 13 loopFrac, 14 seam, 15 ghosts, 16 spacing, 17 age (control).
// Outputs (audio rate; 4.. hold one value a block): 0 past L, 1 past R, 2 ghosts L, 3 ghosts R, 4 delay (s),
// 5 flags (tape.h Flags), 6 save serial, 7 save start / 65536, 8 save start % 65536, 9 save length / 65536,
// 10 save length % 65536, 11 tape filled (s), 12 tape length (s).
//
// Real-time: no allocation at all. The memory is SC buffers that sclang allocated (the non-real-time thread); the
// unit only reads world->mSndBufs, every block, and uses the leading run of valid buffers (data, 2 channels, the
// first one's frame count). If that run changes (a buffer freed or reallocated), the tape starts again, empty.
#include <math.h>
#include <stdint.h>

#include "SC_PlugIn.h"

#include "tape.h"

static InterfaceTable* ft;

namespace {
enum {
    kFirstBuf, kNumBufs, kInL, kInR, kStart, kRange, kJog, kRate, kPause, kProtect, kMark, kReset, kSave, kLoopFrac,
    kSeam, kGhosts, kSpacing, kAge, kNumInputs
};
const int kNumOutputs = 13;
}

struct Hindsight : public Unit {
    hindsight::Tape tape;
    float* chunks[hindsight::kMaxChunks];
    float prevMark, prevReset, prevSave;
    int warned;
};

extern "C" {
void Hindsight_Ctor(Hindsight* unit);
}

// the leading run of valid chunk buffers; returns how many, fills chunks and frames
static int find_chunks(Hindsight* unit, uint32_t* frames) {
    World* world = unit->mWorld;
    const int first = (int)IN0(kFirstBuf);
    int n = (int)IN0(kNumBufs);
    if (n > hindsight::kMaxChunks) n = hindsight::kMaxChunks;
    *frames = 0;
    int got = 0;
    for (int i = 0; i < n; ++i) {
        const int b = first + i;
        if (b < 0 || b >= (int)world->mNumSndBufs) break;
        const SndBuf* buf = world->mSndBufs + b;
        if (!buf->data || buf->channels != 2 || buf->frames < 64) break;
        const uint32_t f = (uint32_t)buf->frames;
        if ((f & (f - 1)) != 0) break;
        if (i == 0) *frames = f;
        else if (f != *frames) break;
        unit->chunks[i] = buf->data;
        ++got;
    }
    return got;
}

static void Hindsight_next(Hindsight* unit, int inNumSamples) {
    hindsight::Tape& t = unit->tape;
    uint32_t frames;
    const int n = find_chunks(unit, &frames);
    if (!t.same_chunks(unit->chunks, n, frames)) {
        t.set_chunks(unit->chunks, n, frames);
        if (n > 0)
            Print("Hindsight: tape of %d buffers x %u frames = %.1f s\n", n, frames,
                  (double)n * frames / SAMPLERATE);
    }
    if (n == 0 && !unit->warned) {
        Print("Hindsight: no tape buffers (firstBuf %d, %d wanted); passing the input through\n",
              (int)IN0(kFirstBuf), (int)IN0(kNumBufs));
        unit->warned = 1;
    }
    hindsight::Params p;
    p.start = IN0(kStart);
    p.range = IN0(kRange);
    p.jog = IN0(kJog);
    p.rate = IN0(kRate);
    p.pause = IN0(kPause) > 0.5f;
    p.protect = IN0(kProtect) > 0.5f;
    p.loopFrac = IN0(kLoopFrac);
    p.seam = IN0(kSeam);
    p.ghosts = IN0(kGhosts);
    p.spacing = IN0(kSpacing);
    p.age = IN0(kAge);
    if (!(p.range > 0.f)) p.range = 1800.f;
    if (!(p.spacing > 0.001f)) p.spacing = 0.001f;
    if (!(p.seam > 0.0005f)) p.seam = 0.0005f;
    t.set_params(p);
    const float mk = IN0(kMark), rs = IN0(kReset), sv = IN0(kSave);
    if (mk > 0.f && unit->prevMark <= 0.f) t.mark();
    if (rs > 0.f && unit->prevReset <= 0.f) t.reset();
    if (sv > 0.f && unit->prevSave <= 0.f) t.save();
    unit->prevMark = mk;
    unit->prevReset = rs;
    unit->prevSave = sv;

    t.process(IN(kInL), IN(kInR), OUT(0), OUT(1), OUT(2), OUT(3), inNumSamples);

    const hindsight::SaveSpan sp = t.save_span();
    const float vals[kNumOutputs - 4] = {
        (float)t.delay_seconds(), (float)t.flags(), (float)sp.serial,
        (float)(sp.start >> 16), (float)(sp.start & 0xFFFF), (float)(sp.len >> 16), (float)(sp.len & 0xFFFF),
        (float)((double)t.filled() / t.sr()), (float)((double)t.length() / t.sr())
    };
    for (int o = 4; o < kNumOutputs; ++o) {
        float* out = OUT(o);
        const float v = vals[o - 4];
        for (int i = 0; i < inNumSamples; ++i) out[i] = v;
    }
}

static void Hindsight_next_bypass(Hindsight* unit, int inNumSamples) {
    const float* l = IN(kInL);
    const float* r = IN(kInR);
    float* ol = OUT(0);
    float* orr = OUT(1);
    for (int i = 0; i < inNumSamples; ++i) {
        const float a = l[i], b = r[i];
        ol[i] = a;
        orr[i] = b;
    }
    for (int o = 2; o < (int)unit->mNumOutputs; ++o) {
        float* out = OUT(o);
        for (int i = 0; i < inNumSamples; ++i) out[i] = 0.f;
    }
}

void Hindsight_Ctor(Hindsight* unit) {
    unit->prevMark = unit->prevReset = unit->prevSave = 0.f;
    unit->warned = 0;
    for (int i = 0; i < hindsight::kMaxChunks; ++i) unit->chunks[i] = 0;
    if (unit->mNumInputs < kNumInputs || unit->mNumOutputs < kNumOutputs || INRATE(kInL) != calc_FullRate ||
        INRATE(kInR) != calc_FullRate) {
        Print("Hindsight: wrong inputs or outputs (inL and inR must be audio rate); passing through\n");
        SETCALC(Hindsight_next_bypass);
        ClearUnitOutputs(unit, 1);
        return;
    }
    unit->tape.init((float)SAMPLERATE);
    SETCALC(Hindsight_next);
    ClearUnitOutputs(unit, 1);
}

PluginLoad(Hindsight) {
    ft = inTable;
    DefineSimpleUnit(Hindsight);
}
