// Hindsight core (tape.h). MIT.
#include "tape.h"

#include <math.h>

namespace hindsight {

namespace {
const double kPi = 3.14159265358979323846;
const double kGuard = 0.25;        // s kept between the playhead and the oldest audio (about to be overwritten)
const double kMinD = 4.0;          // frames: the closest a head reads behind the write head
const double kLiveD = 8.0;         // frames: where the heads wait while live
const double kMerge = 0.002;       // s: closer than this to now, moving towards it = live
const double kJumpXf = 0.03;       // s: crossfade of a Start jump
const double kMergeRamp = 0.005;   // s: into / out of live when the playhead meets now
const double kResetRamp = 0.01;    // s: Reset back to now
const double kRateTau = 0.05;      // s: tape speed slew (a pause = a short tape stop)
const double kScrubHz = 4.0;       // the jog follower's natural frequency (inertia)
const double kMaxScrub = 12.0;     // scrub speed limit (x)
const double kBigJog = 4.0;        // s: more pending than this jumps ...
const double kJogKeep = 0.25;      // s: ... all but this much, which is scrubbed
const float kDeadband = 0.004f;    // Start: a move smaller than this from the last jump is noise
const double kMinLoop = 0.02;      // s
const double kMaxSave = 600.0;     // s
const double kLastSave = 60.0;     // s: no loop = the last minute up to the playhead
const double kSilentRate = 0.1;    // below this speed the output fades out (no DC from a stopped head)
const double kWowMax = 0.003;      // s of read offset at full age
const double kGhostFade = 0.1;     // s: ghosts fade out over this before the oldest audio
const float kGhostGain[kGhosts] = {0.7f, 0.5f, 0.35f, 0.25f};

inline float hermite(float x0, float x1, float x2, float x3, float t) {
    const float c1 = 0.5f * (x2 - x0);
    const float c2 = x0 - 2.5f * x1 + 2.f * x2 - 0.5f * x3;
    const float c3 = 0.5f * (x3 - x0) + 1.5f * (x1 - x2);
    return ((c3 * t + c2) * t + c1) * t + x1;
}

inline double age_curve(double seconds) {
    if (seconds <= 0.0) return 0.0;
    const double a = log(1.0 + seconds / 5.0) / log(1.0 + 1800.0 / 5.0);
    return a > 1.0 ? 1.0 : a;
}

inline double clampd(double x, double lo, double hi) { return x < lo ? lo : (x > hi ? hi : x); }
}  // namespace

double start_seconds(float knob, float range) {
    const double k = clampd(knob, 0.0, 1.0);
    const double a = log(1050.0);
    return range * (exp(a * k) - 1.0) / (1050.0 - 1.0);
}

void Tape::init(float sr) {
    sr_ = sr > 1000.f ? sr : 48000.0;
    nChunks_ = 0;
    for (int i = 0; i < kMaxChunks; ++i) chunk_[i] = 0;
    cf_ = shift_ = mask_ = L_ = 0;
    W_ = filled_ = 0;
    p_ = Params();
    haveParams_ = false;
    lastJumpStart_ = lastJog_ = 0.f;
    h_[0] = h_[1] = kLiveD;
    cur_ = 0;
    xf_ = qJump_ = false;
    xfPos_ = xfLen_ = qD_ = qLen_ = 0.0;
    live_ = true;
    liveMix_ = 1.0;
    liveStep_ = 1.0 / (kMergeRamp * sr_);
    rs_ = 1.0;
    rgS_ = 1.0;
    v_ = pending_ = 0.0;
    rateCoef_ = 1.0 - exp(-1.0 / (kRateTau * sr_));
    w_ = 2.0 * kPi * kScrubHz / sr_;
    markState_ = 0;
    inD_ = loopD_ = loopLen_ = 0.0;
    spacing_ = 1.0 * sr_;
    wowDepth_ = wowPh1_ = wowPh2_ = 0.0;
    markReq_ = resetReq_ = saveReq_ = false;
    save_.start = save_.len = 0;
    save_.serial = 0;
}

bool Tape::same_chunks(float* const* chunks, int n, uint32_t chunkFrames) const {
    if (n > kMaxChunks) n = kMaxChunks;
    if (n != nChunks_ || (n > 0 && chunkFrames != cf_)) return false;
    for (int i = 0; i < n; ++i)
        if (chunks[i] != chunk_[i]) return false;
    return true;
}

void Tape::set_chunks(float* const* chunks, int n, uint32_t chunkFrames) {
    const float sr = (float)sr_;
    const Params keep = p_;
    const bool had = haveParams_;
    const float js = lastJumpStart_, jg = lastJog_;
    init(sr);
    p_ = keep;
    haveParams_ = had;
    lastJumpStart_ = js;
    lastJog_ = jg;
    spacing_ = p_.spacing * sr_;
    if (n > kMaxChunks) n = kMaxChunks;
    // chunkFrames must be a power of two
    if (n <= 0 || chunkFrames < 64 || (chunkFrames & (chunkFrames - 1)) != 0) return;
    for (int i = 0; i < n; ++i) chunk_[i] = chunks[i];
    nChunks_ = n;
    cf_ = chunkFrames;
    shift_ = 0;
    while ((1u << shift_) < cf_) ++shift_;
    mask_ = cf_ - 1;
    L_ = (uint32_t)n * cf_;
}

// the oldest a head may read: everything recorded while the tape isn't full; once it wraps, a guard short of the
// write head (the audio about to be overwritten). min() keeps the step between the two smooth.
double Tape::dmax() const {
    const double a = (double)filled_ - kMinD, b = (double)L_ - kGuard * sr_;
    return a < b ? a : b;
}

double Tape::loop_length() const {
    double f = p_.loopFrac;
    f = clampd(f, 1.0 / 64.0, 1.0);
    const double len = loopLen_ * f;
    const double lo = 0.005 * sr_;
    return len < lo ? lo : len;
}

double Tape::delay_seconds() const {
    if (live_ && liveMix_ >= 0.5) return 0.0;
    return h_[cur_] / sr_;
}

int Tape::flags() const {
    int f = 0;
    if (live_ && liveMix_ >= 0.5) f |= kLive;
    if (markState_ == 2) f |= kLooping;
    if (markState_ == 1) f |= kInMarked;
    if (p_.protect) f |= kProtected;
    if (p_.pause) f |= kPaused;
    return f;
}

// one stereo frame at delay d (frames behind the write head), interpolated
void Tape::read(double d, float& l, float& r) const {
    const double hi = (double)filled_ - 3.0;
    if (hi < 3.0) { l = r = 0.f; return; }
    d = clampd(d, 3.0, hi);
    double pos = (double)W_ - d;
    if (pos < 0.0) pos += (double)L_;
    const double fl = floor(pos);
    const float t = (float)(pos - fl);
    uint32_t i1 = (uint32_t)fl;
    if (i1 >= L_) i1 -= L_;
    const uint32_t i0 = i1 == 0 ? L_ - 1 : i1 - 1;
    uint32_t i2 = i1 + 1;
    if (i2 >= L_) i2 -= L_;
    uint32_t i3 = i2 + 1;
    if (i3 >= L_) i3 -= L_;
    const float* f0 = chunk_[i0 >> shift_] + 2 * (i0 & mask_);
    const float* f1 = chunk_[i1 >> shift_] + 2 * (i1 & mask_);
    const float* f2 = chunk_[i2 >> shift_] + 2 * (i2 & mask_);
    const float* f3 = chunk_[i3 >> shift_] + 2 * (i3 & mask_);
    if (t == 0.f) {
        l = f1[0];
        r = f1[1];
        return;
    }
    l = hermite(f0[0], f1[0], f2[0], f3[0], t);
    r = hermite(f0[1], f1[1], f2[1], f3[1], t);
}

void Tape::go_live(double rampSeconds) {
    live_ = true;
    liveStep_ = 1.0 / (rampSeconds * sr_);
    if (pending_ > 0.0) pending_ = 0.0;
    if (v_ > 0.0) v_ = 0.0;
}

void Tape::leave_live(double rampSeconds) {
    live_ = false;
    liveStep_ = 1.0 / (rampSeconds * sr_);
    h_[0] = h_[1] = kLiveD;
    xf_ = qJump_ = false;
}

void Tape::jump(double d, double xfSeconds) {
    const double dm = dmax();
    if (dm < kLiveD) return;
    d = floor(clampd(d, kLiveD, dm) + 0.5);     // whole frames: at 1x the past comes back bit-exact
    if (xfSeconds < 0.001) xfSeconds = 0.001;
    if (live_) {                       // the live fade is the crossfade
        leave_live(xfSeconds);
        h_[cur_] = d;
        return;
    }
    if (xf_) {
        qJump_ = true;
        qD_ = d;
        qLen_ = xfSeconds;
        return;
    }
    h_[1 - cur_] = d;
    xf_ = true;
    xfPos_ = 0.0;
    xfLen_ = xfSeconds * sr_;
}

void Tape::set_params(const Params& p) {
    if (!haveParams_) {
        haveParams_ = true;
        lastJumpStart_ = p.start;
        lastJog_ = p.jog;
        p_ = p;
        spacing_ = floor(p.spacing * sr_ + 0.5);
        return;
    }
    p_ = p;
    // jog: a running total the patch keeps in [-500, 500) s (float precision over hours), so unwrap
    float dj = p.jog - lastJog_;
    if (dj > 500.f) dj -= 1000.f;
    if (dj < -500.f) dj += 1000.f;
    lastJog_ = p.jog;
    if (L_ == 0) return;
    if (dj != 0.f) pending_ += (double)dj * sr_;
    // Start: a jump when the knob moves past the deadband, at most one per crossfade
    if (fabsf(p.start - lastJumpStart_) > kDeadband && !xf_) {
        lastJumpStart_ = p.start;
        markState_ = 0;
        pending_ = 0.0;
        v_ = 0.0;
        const double kd = start_seconds(p.start, p.range) * sr_;
        if (kd < kMerge * sr_) {
            if (!live_) go_live(kJumpXf);
        } else {
            jump(kd, kJumpXf);
        }
    }
}

void Tape::latch_save() {
    const double dm = dmax();
    double dS, len;
    if (markState_ == 2) {
        dS = loopD_;
        len = loop_length();
    } else {
        const double dEnd = (live_ && liveMix_ >= 0.5) ? 0.0 : h_[cur_];
        double avail = dm - dEnd;
        if (avail < 0.0) avail = 0.0;
        len = avail < kLastSave * sr_ ? avail : kLastSave * sr_;
        dS = dEnd + len;
    }
    if (len > kMaxSave * sr_) len = kMaxSave * sr_;
    if (filled_ < 8 || len < 1.0) len = 0.0;
    double start = (double)W_ - floor(dS + 0.5);
    while (start < 0.0) start += (double)L_;
    uint32_t s = (uint32_t)start;
    if (s >= L_) s = 0;
    save_.start = s;
    save_.len = (uint32_t)floor(len + 0.5);
    save_.serial += 1;
}

void Tape::apply_buttons(double effRate) {
    // Positions here are "the next frame the playhead reads": a head at delay h reads h - effRate next (the update
    // comes before the read), and live, the next frame is the next input (delay 0). So a loop holds exactly the
    // frames heard between the two presses, and a jump to X + effRate reads X first.
    const double lenNow = loop_length();
    const double startOfLoop = effRate >= 0.0 ? loopD_ + effRate : loopD_ - lenNow + 1.0 + effRate;
    if (markReq_) {
        markReq_ = false;
        const double here = live_ ? 0.0 : h_[cur_] - effRate;
        if (markState_ == 0) {
            inD_ = here;
            markState_ = 1;
        } else if (markState_ == 1) {
            double start = inD_ > here ? inD_ : here;
            double len = fabs(inD_ - here);
            if (len < kMinLoop * sr_) len = kMinLoop * sr_;
            if (start > dmax()) {
                markState_ = 0;
            } else {
                loopD_ = start;
                loopLen_ = len;
                markState_ = 2;
                pending_ = 0.0;
                v_ = 0.0;
                if (live_) jump(effRate >= 0.0 ? loopD_ + effRate : loopD_ - loop_length() + 1.0 + effRate, p_.seam);
            }
        } else {
            markState_ = 0;
        }
    }
    if (resetReq_) {
        resetReq_ = false;
        pending_ = 0.0;
        v_ = 0.0;
        if (markState_ == 2) {
            jump(startOfLoop, p_.seam);
        } else if (!live_) {
            go_live(kResetRamp);
        }
    }
    if (saveReq_) {
        saveReq_ = false;
        latch_save();
    }
}

void Tape::process(const float* inL, const float* inR, float* outL, float* outR, float* gL, float* gR,
                   int frames) {
    if (L_ == 0) {
        for (int i = 0; i < frames; ++i) {
            const float a = inL[i], b = inR[i];
            outL[i] = a;
            outR[i] = b;
            gL[i] = 0.f;
            gR[i] = 0.f;
        }
        return;
    }
    apply_buttons(rs_ + v_);

    // a long jog: jump most of it, scrub the rest
    if (!xf_ && fabs(pending_) > kBigJog * sr_) {
        const double keep = (pending_ > 0.0 ? 1.0 : -1.0) * kJogKeep * sr_;
        const double disp = pending_ - keep;
        const double from = live_ ? kLiveD : h_[cur_];
        const double target = from - disp;
        const double dm = dmax();
        if (target < kMerge * sr_) {
            pending_ = 0.0;
            v_ = 0.0;
            if (markState_ == 2) markState_ = 0;
            if (!live_) go_live(kJumpXf);
        } else if (dm >= kLiveD) {
            const double t = clampd(target, kLiveD, dm);
            if (markState_ == 2) loopD_ -= (from - t);
            pending_ = (t == target) ? keep : 0.0;
            jump(t, kJumpXf);
        } else {
            pending_ = 0.0;
        }
    }

    const bool gainsOn = p_.ghosts > 0.0005f;
    const double spTarget = floor((double)p_.spacing * sr_ + 0.5);    // whole frames: exact taps
    const double spCoef = 1.0 - exp(-1.0 / (0.3 * sr_));
    const double wowCoef = 1.0 - exp(-1.0 / (0.2 * sr_));
    const double wowInc1 = 0.5 / sr_, wowInc2 = 6.3 / sr_;
    const double rgCoef = 1.0 - exp(-1.0 / (0.003 * sr_));
    const double rec = p_.protect ? 0.0 : 1.0;
    const double rateTarget = p_.pause ? 0.0 : (double)p_.rate;

    for (int i = 0; i < frames; ++i) {
        const float xl = inL[i], xr = inR[i];
        if (!p_.protect) {
            float* f = chunk_[W_ >> shift_] + 2 * (W_ & mask_);
            f[0] = xl;
            f[1] = xr;
            if (++W_ == L_) W_ = 0;
            if (filled_ < L_) ++filled_;
        }
        // tape speed and the jog follower (critically damped: the reel under your hand)
        rs_ += (rateTarget - rs_) * rateCoef_;
        if (fabs(rateTarget - rs_) < 1e-7) rs_ = rateTarget;
        if (pending_ != 0.0 || v_ != 0.0) {
            v_ += w_ * w_ * pending_ - 2.0 * w_ * v_;
            v_ = clampd(v_, -kMaxScrub, kMaxScrub);
            pending_ -= v_;
            if (fabs(pending_) < 0.5 && fabs(v_) < 0.002) {
                pending_ = v_ = 0.0;
                if (!live_ && !xf_) h_[cur_] = floor(h_[cur_] + 0.5);   // settled: back on a whole frame
            }
        }
        const double eff = rs_ + v_;
        const double dm = dmax();

        if (live_) {
            const bool leave = p_.pause || eff < rec - 1e-9 || pending_ < -0.5;
            if (leave && dm >= kLiveD) leave_live(kMergeRamp);
            else if (pending_ > 0.0) pending_ = v_ = 0.0;
        }
        inD_ += rec;
        double moved = eff;           // how fast the audible head really moves through the tape
        if (live_ && liveMix_ >= 1.0) {
            h_[0] = h_[1] = kLiveD;
            xf_ = qJump_ = false;
            loopD_ += rec;
            moved = 1.0;
        } else {
            const double step = rec - eff;
            const double before = h_[cur_];
            h_[cur_] += step;
            if (xf_) h_[1 - cur_] += step;
            if (qJump_) qD_ += step;
            loopD_ += rec - (markState_ == 2 ? v_ : 0.0);
            for (int k = 0; k < 2; ++k) {
                if (h_[k] > dm) {
                    // the oldest audio: a jog pushing further back ends here, and the tape plays on from it
                    h_[k] = dm > kMinD ? dm : kMinD;
                    if (k == cur_ && v_ < 0.0) pending_ = v_ = 0.0;
                }
                if (h_[k] < kMinD) h_[k] = kMinD;
            }
            moved = rec - (h_[cur_] - before);
            if (markState_ == 2 && loopD_ > dm) markState_ = 0;    // about to be overwritten
            if (!live_ && !xf_) {
                if (markState_ == 2) {
                    const double len = loop_length();
                    const double o = loopD_ - h_[cur_];
                    if (o >= len || o < 0.0) {
                        const double o2 = o - floor(o / len) * len;
                        double seam = p_.seam;
                        if (seam > 0.5 * len / sr_) seam = 0.5 * len / sr_;
                        jump(loopD_ - o2, seam);
                    }
                } else if (h_[cur_] < kMerge * sr_ && step < 0.0) {
                    go_live(kMergeRamp);
                }
            }
        }
        if (markState_ == 1 && inD_ > dm) markState_ = 0;

        // crossfade and live fade
        double a = 0.0;
        if (xf_) {
            xfPos_ += 1.0;
            if (xfPos_ >= xfLen_) {
                cur_ = 1 - cur_;
                xf_ = false;
                if (qJump_) {
                    qJump_ = false;
                    jump(qD_, qLen_);
                }
            } else {
                a = xfPos_ / xfLen_;
            }
        }
        if (live_) {
            liveMix_ += liveStep_;
            if (liveMix_ > 1.0) liveMix_ = 1.0;
        } else {
            liveMix_ -= liveStep_;
            if (liveMix_ < 0.0) liveMix_ = 0.0;
        }

        // age: wow on the read position, deeper the further back
        const double back = (live_ && liveMix_ >= 1.0) ? 0.0 : h_[cur_] / sr_;
        const double depthT = (double)p_.age * age_curve(back) * kWowMax * sr_;
        wowDepth_ += (depthT - wowDepth_) * wowCoef;
        if (depthT == 0.0 && wowDepth_ < 1e-3) wowDepth_ = 0.0;     // age off: exact again
        wowPh1_ += wowInc1;
        if (wowPh1_ >= 1.0) wowPh1_ -= 1.0;
        wowPh2_ += wowInc2;
        if (wowPh2_ >= 1.0) wowPh2_ -= 1.0;
        const double wow = wowDepth_ > 1e-6
            ? wowDepth_ * (0.5 + 0.35 * sin(2.0 * kPi * wowPh1_) + 0.15 * sin(2.0 * kPi * wowPh2_)) : 0.0;
        spacing_ += (spTarget - spacing_) * spCoef;
        if (fabs(spTarget - spacing_) < 1e-6) spacing_ = spTarget;

        float pl = 0.f, pr = 0.f, ql = 0.f, qr = 0.f;
        const int nh = xf_ ? 2 : 1;
        for (int j = 0; j < nh; ++j) {
            const int k = j == 0 ? cur_ : 1 - cur_;
            const float g = (float)(xf_ ? (j == 0 ? cos(0.5 * kPi * a) : sin(0.5 * kPi * a)) : 1.0);
            const double d = h_[k] + wow;
            if (liveMix_ < 1.0) {
                float l, r;
                read(d, l, r);
                pl += g * l;
                pr += g * r;
            }
            if (gainsOn) {
                for (int n = 0; n < kGhosts; ++n) {
                    const double dg = d + (n + 1) * spacing_;
                    if (dg > dm) break;
                    double fade = (dm - dg) / (kGhostFade * sr_);
                    if (fade > 1.0) fade = 1.0;
                    const float gg = g * p_.ghosts * kGhostGain[n] * (float)fade;
                    float l, r;
                    read(dg, l, r);
                    if (n & 1) {        // odd taps: the channels swapped (a little width)
                        ql += gg * r;
                        qr += gg * l;
                    } else {
                        ql += gg * l;
                        qr += gg * r;
                    }
                }
            }
        }
        // a stopped head (paused, or held at the oldest audio of a tape still filling) fades out: no DC, no
        // stuck sample; smoothed so a head that starts moving again fades in
        double rgT = (fabs(eff) < fabs(moved) ? fabs(eff) : fabs(moved)) / kSilentRate;
        if (rgT > 1.0) rgT = 1.0;
        if (live_ && liveMix_ >= 1.0) rgT = 1.0;
        rgS_ += (rgT - rgS_) * rgCoef;
        if (fabs(rgT - rgS_) < 1e-6) rgS_ = rgT;
        const double rg = rgS_;
        const float lm = (float)liveMix_, pm = (float)((1.0 - liveMix_) * rg);
        outL[i] = lm * xl + pm * pl;
        outR[i] = lm * xr + pm * pr;
        gL[i] = (float)rg * ql;
        gR[i] = (float)rg * qr;
    }
}

}  // namespace hindsight
