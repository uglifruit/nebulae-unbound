#!/usr/bin/env python3
"""Tests of sc/19_sc_multisample.scd in SuperCollider 3.10.4 + sc3-plugins (the module's versions) on the PC.

  python tools/sc_multisample_tests.py [syntax logic nrt buttons]

  syntax   sclang compiles the file
  logic    in sclang (no server): file names -> note / layer / round robin; the nearest sample (a tie: the one
           below), the layer from velocity, round robin only when on; Pitch and Speed -> the note; voices (alt
           Size); the level curve (alt Density); loop sustain (alt Start); the samples folder's instruments
  nrt      the voice and output synths with test samples: the pitch from the rate and the file's own rate, the
           sample's end (a 5 ms fade, the voice frees), loop sustain, attack, release, the steal (gate -1.01), the
           tone opening with velocity, the room, a stereo sample, eight voices bounded
  buttons  live, driven by the firmware's OSC sender, with a samples folder of two instruments: notes on Reset gates
           (layer from velocity, round robin), the first-second guard, voices 8 -> 1 and stealing, the sustain pedal,
           File tap / hold, sampling your input, the CPU
Renders and logs go to firmware/dist/sc_multisample/.
"""
import os
import subprocess
import sys
import tempfile
import threading
import time

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.dont_write_bytecode = True              # no .pyc in firmware/src (it would be packaged)
sys.path.insert(0, os.path.join(ROOT, "firmware", "src", "QB_Nebulae_V2", "Code", "nebulae"))
import sctest               # noqa: E402
import sc_nrt_tests as N    # noqa: E402
import scsender             # noqa: E402

PATCH = os.path.join(ROOT, "sc", "19_sc_multisample.scd").replace("\\", "/")
OUT = os.path.join(ROOT, "firmware", "dist", "sc_multisample").replace("\\", "/")
SR = 48000
FAILS = []


def check(ok, msg):
    print(("  ok   " if ok else "  FAIL ") + msg)
    if not ok:
        FAILS.append(msg)


LOGIC = r"""
~nrtTest = true;
thisProcess.interpreter.executeFile("%(patch)s");
~say = { |ok, msg| ((if(ok, { "MSTEST ok   " }, { "MSTEST FAIL " })) ++ msg).postln };
~cases = [["C4.wav", [60, 1, 1]], ["F#2.wav", [42, 1, 1]], ["Bb4.flac", [70, 1, 1]], ["c-1.wav", [0, 1, 1]],
	["Piano_C4_v2_rr3.wav", [60, 2, 3]], ["A0.FLAC", [21, 1, 1]], ["Gb3 v2.aif", [54, 2, 1]], ["b4_rr2.wav", [71, 1, 2]],
	["E#4.wav", [65, 1, 1]], ["junk.wav", nil], ["H4.wav", nil], ["C44.wav", nil], ["G9.wav", [127, 1, 1]]];
~bad = ~cases.reject { |c| ~msParse.(c[0]) == c[1] }.collect { |c| c[0] ++ " -> " ++ ~msParse.(c[0]) };
~say.(~bad.isEmpty, "file names: note, _v layer, _rr round robin; non-notes refused " ++ ~bad);
// a map: C4 with 2 layers (layer 2 has 3 round robins), E4 one, G4 one
~m = ~msMap.([[60, 1, 1, \c1], [60, 2, 2, \c2b], [60, 2, 1, \c2a], [60, 2, 3, \c2c], [64, 1, 1, \e], [67, 1, 1, \g]]);
~say.(~m[\roots] == [60, 64, 67], "roots sorted " ++ ~m[\roots]);
~say.(~m[\groups][60] == [[\c1], [\c2a, \c2b, \c2c]], "layers softest first, round robins in order " ++ ~m[\groups][60]);
~p = { |n, v, rr = false| ~msPick.(~m, n, v, rr) };
~say.([~p.(60, 0.2)[1], ~p.(60, 0.9)[1], ~p.(60, 1.0)[1]] == [\c1, \c2a, \c2a], "velocity: under 0.5 layer 1, over layer 2");
~say.([~p.(62, 0.2)[0], ~p.(63, 0.2)[0], ~p.(66, 0.2)[0], ~p.(30, 0.2)[0], ~p.(100, 0.2)[0]] == [60, 64, 67, 60, 67],
	"the nearest sample (D4 a tie: C4, the one below; far notes: the ends)");
~say.(Array.fill(4, { ~p.(60, 0.9, false)[1] }) == [\c2a, \c2a, \c2a, \c2a], "round robin off: always the first");
~say.(Array.fill(4, { ~p.(60, 0.9, true)[1] }) == [\c2a, \c2b, \c2c, \c2a], "round robin on: in turn");
~say.(~msPick.(~msMap.([]), 60, 0.5) == nil, "no samples: nothing");
// Pitch, Speed
~nn = [[0.6, 0.5], [0.8, 0.5], [0.4, 0.5], [0.6, 0.375], [0.6, 0.625], [0.6, 0.3], [0.6, 0.1], [0.6, 0.7], [0.6, 0.95],
	[0.6167, 0.5]].collect { |c| ~ctl[\pitch] = c[0]; ~ctl[\speed] = c[1]; ~msNote.() };
~say.(~nn == [48, 60, 36, 48, 48, 36, 24, 60, 72, 49], "notes: click = C3, 1V/oct, Speed's clicks none, -1/-2, +1/+2 " ++ ~nn);
~ctl[\pitch] = 0.6; ~ctl[\speed] = 0.5;
~vv = [0, 0.1, 0.5, 1].collect { |a| ~ctl[\size_alt] = a; ~msVoices.() };
~say.(~vv == [8, 8, 5, 1], "voices: alt Size 8 -> 1 " ++ ~vv);
~ctl[\density_alt] = 0;
~a0 = ~msAmp.(0); ~a1 = ~msAmp.(1); ~ah = ~msAmp.(0.5);
~ctl[\density_alt] = 1; ~ahs = ~msAmp.(0.5);
~say.(((~a1 / ~a0).ampdb - 30).abs < 0.01 and: { (~a1 - 0.5).abs < 1e-6 } and: { ((~a1 / ~ah).ampdb - 15).abs < 0.01 }
	and: { ~ahs < (~ah * 0.3) }, "level: 30 dB from velocity 0 to 1, even; steep with alt Density (" ++ [~a0, ~ah, ~ahs, ~a1].round(0.001) ++ ")");
~ctl[\density_alt] = 0;
~ctl[\start_alt] = 0; ~l0 = ~msLoop.(48000, 0);
~ctl[\start_alt] = 0.03; ~l1 = ~msLoop.(48000, 0);
~ctl[\start_alt] = 1; ~l2 = ~msLoop.(48000, 0); ~l3 = ~msLoop.(3000, 0);
~say.((~l0 == 0) and: { (~l1 - 28000).abs < 1500 } and: { (~l2 - 2400).abs < 2 } and: { ~l3 == 2048 },
	"loop sustain: off, then 60 % -> 5 % of the sample, at least 2048 frames " ++ [~l0, ~l1, ~l2, ~l3].round(1));
~ctl[\start_alt] = 0;
// the samples folder
~sc = ~msScan.("%(dir)s").collect { |i| [i[0], i[1].collect(_.basename)] };
~say.(~sc == [["scan", ["C4.wav"]], ["a_set", ["C4_v1.wav", "C4_v2.wav"]], ["b_set", ["A3.wav"]]],
	"instruments: the folder's own files, then each subfolder (sorted; no notes / hidden / empty left out) " ++ ~sc);
~say.(~msScan.("%(dir)s/nothing_here") == [], "no samples folder: no instruments");
~say.([~msName.(60), ~msName.(61), ~msName.(21), ~msName.(0)] == ["C4", "C#4", "A0", "C-1"], "note names");
"MSTEST done".postln;
0.exit;
"""


def sc_syntax():
    print("[syntax]")
    check(sctest.check([PATCH]) == 0, "sclang compiles 19_sc_multisample.scd")


def sc_logic():
    print("[logic]")
    d = OUT + "/scan"
    if os.path.isdir(d):
        import shutil
        shutil.rmtree(d)
    for rel in ("C4.wav", "notes.txt", "a_set/C4_v2.wav", "a_set/C4_v1.wav", "b_set/A3.wav", "b_set/x.wav",
                ".hidden/C4.wav", "empty/readme.txt"):
        os.makedirs(os.path.dirname(os.path.join(d, rel)), exist_ok=True)
        open(os.path.join(d, rel), "w").write("x")
    path = OUT + "/logic.scd"
    open(path, "w").write(LOGIC.replace("%(patch)s", PATCH).replace("%(dir)s", d))
    code, out = sctest.sclang(path, 120)
    open(OUT + "/logic.log", "w").write(out)
    for ln in out.splitlines():
        if ln.startswith("MSTEST ok") or ln.startswith("MSTEST FAIL"):
            check(ln.startswith("MSTEST ok"), ln[12:])
    errs = [ln for ln in out.splitlines() if "ERROR" in ln]
    check("MSTEST done" in out and not errs, f"logic script ran to the end ({errs[:2]})")


# ---- NRT: the synths on their own ------------------------------------------------------------------------------------
NRT = r"""
~nrtTest = true;
thisProcess.interpreter.executeFile("%(patch)s");
~rows = ~neb.defs.collect { |d| [0.0, ['/d_recv', d.asBytes]] };
~rows = ~rows ++ %(bufs)s.collect { |p, i| [0.0, [\b_allocRead, i, p]] };
~rows = ~rows.add([0.01, [\s_new, \ms_out, 1000, 1, 0, \in, 16] ++ %(out)s]);
%(events)s
~rows = ~rows.add([%(dur)s, [\c_set, 0, 0]]);
~score = Score(~rows);
~opts = ServerOptions.new.numOutputBusChannels_(2).numInputBusChannels_(2).memSize_(65536);
~score.recordNRT(outputFilePath: "%(wav)s", inputFilePath: "%(inp)s", sampleRate: 48000, headerFormat: "WAV",
	sampleFormat: "float", options: ~opts, duration: %(dur)s, action: { "SCNRT done".postln; 0.exit });
SystemClock.sched(120, { "SCNRT timeout".postln; 1.exit; nil });
"""
BUFS = ["tone48", "tone441", "stereo", "saw", "long"]          # buffer numbers 0..4


def wav_at(path, x, sr):
    """A mono float32 WAV at sample rate sr."""
    import struct
    data = x.astype("<f4").tobytes()
    with open(path, "wb") as f:
        f.write(b"RIFF" + struct.pack("<I", 36 + len(data)) + b"WAVE")
        f.write(b"fmt " + struct.pack("<IHHIIHH", 16, 3, 1, sr, sr * 4, 4, 32))
        f.write(b"data" + struct.pack("<I", len(data)) + data)


def inputs():
    os.makedirs(OUT, exist_ok=True)
    t = np.arange(SR) / SR
    tone = (0.5 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)          # 1 s, A4
    N.write_wav(OUT + "/s_tone48.wav", [tone])
    t44 = np.arange(44100) / 44100
    wav_at(OUT + "/s_tone441.wav", (0.5 * np.sin(2 * np.pi * 440 * t44)).astype(np.float32), 44100)
    N.write_wav(OUT + "/s_stereo.wav", [tone, (0.5 * np.sin(2 * np.pi * 660 * t)).astype(np.float32)])
    saw = sum(np.sin(2 * np.pi * 220 * k * t) / k for k in range(1, 40)) * 0.3
    N.write_wav(OUT + "/s_saw.wav", [saw.astype(np.float32)])
    t3 = np.arange(3 * SR) / SR
    N.write_wav(OUT + "/s_long.wav", [(0.5 * np.sin(2 * np.pi * 440 * t3)).astype(np.float32)])
    sil = np.zeros(8 * SR, dtype=np.float32)
    N.write_wav(OUT + "/in_silent.wav", [sil, sil])


def sets(d):
    return "[" + ", ".join("\\%s, %r" % (k, float(v)) for k, v in d.items()) + "]"


def frames(buf):
    return {"tone48": SR, "tone441": 44100, "stereo": SR, "saw": SR, "long": 3 * SR}[buf]


def voice(t, node, buf, **kw):
    """A voice on buffer `buf` (a name in BUFS) at time t."""
    d = dict(out=16, buf=BUFS.index(buf), frames=frames(buf), rate=1, amp=0.5, vel=1, window=1, size=0.3)
    d.update(kw)
    name = "ms_voice2" if buf == "stereo" else "ms_voice1"
    return "~rows = ~rows.add([%r, [\\s_new, \\%s, %d, 0, 0] ++ %s]);" % (float(t), name, node, sets(d))


def nset(t, node, **kw):
    return "~rows = ~rows.add([%r, [\\n_set, %d] ++ %s]);" % (float(t), node, sets(kw))


def render(name, events, dur, out=None):
    wav = f"{OUT}/{name}.wav"
    if os.path.exists(wav):
        os.remove(wav)
    bufs = "[" + ", ".join('"%s/s_%s.wav"' % (OUT, b) for b in BUFS) + "]"
    scd = (NRT.replace("%(patch)s", PATCH).replace("%(bufs)s", bufs).replace("%(out)s", sets(out or dict(blend=0)))
           .replace("%(events)s", "\n".join(events)).replace("%(dur)s", repr(float(dur)))
           .replace("%(wav)s", wav).replace("%(inp)s", OUT + "/in_silent.wav"))
    path = f"{OUT}/{name}.scd"
    open(path, "w").write(scd)
    code, log = sctest.sclang(path, 150)
    if not os.path.exists(wav) and "TIMEOUT" in log:          # sclang on Windows now and then hangs starting up
        code, log = sctest.sclang(path, 150)
    open(f"{OUT}/{name}.log", "w").write(log)
    if not os.path.exists(wav):
        print(log[-1500:])
        raise SystemExit("no render for " + name)
    errs = [ln for ln in log.splitlines() if "ERROR" in ln or "FAILURE" in ln]
    if errs:
        check(False, f"{name}: errors {errs[:2]}")
    return N.read_wav(wav)[0]


def seg(x, t0, t1):
    return x[int(t0 * SR):int(t1 * SR)]


def rms(x, t0, t1):
    s = seg(x, t0, t1)
    return float(np.sqrt(np.mean(s ** 2))) if len(s) else 0.0


def freq(x, t0, t1):
    s = seg(x, t0, t1)
    s = s * np.hanning(len(s))
    n = 1 << int(np.ceil(np.log2(len(s) * 8)))
    sp = np.abs(np.fft.rfft(s, n))
    sp[:int(40 * n / SR)] = 0
    k = int(np.argmax(sp))
    a, b, c = sp[k - 1], sp[k], sp[k + 1]
    return (k + 0.5 * (a - c) / (a - 2 * b + c)) * SR / n


def centroid(x, t0, t1):
    s = seg(x, t0, t1)
    sp = np.abs(np.fft.rfft(s * np.hanning(len(s)))) ** 2
    f = np.fft.rfftfreq(len(s), 1 / SR)
    return float((sp * f).sum() / (sp.sum() + 1e-20))


def highs(x, t0, t1):
    """Energy above 1.5 kHz relative to the whole, dB."""
    s = seg(x, t0, t1)
    sp = np.abs(np.fft.rfft(s * np.hanning(len(s)))) ** 2
    f = np.fft.rfftfreq(len(s), 1 / SR)
    return 10 * np.log10(float(sp[f > 1500].sum()) / float(sp.sum()) + 1e-20)


def sc_nrt():
    print("[nrt]")
    inputs()
    # pitch: A4 sample played at C5 (3 semitones up); a 44.1 kHz file at its own pitch
    x = render("pitch", [voice(0.1, 2000, "tone48", rate=2 ** (3 / 12))], 0.9)[:, 0]
    f = freq(x, 0.2, 0.8)
    check(abs(f - 523.25) < 1.5, f"rate: an A4 sample at C5 = {f:.1f} Hz (523.3)")
    x = render("rate441", [voice(0.1, 2000, "tone441")], 0.9)[:, 0]
    f = freq(x, 0.2, 0.8)
    check(abs(f - 440) < 1.5, f"a 44.1 kHz file plays at its own pitch: {f:.1f} Hz")
    # the sample's end: gate held past it -> 5 ms fade, then silence (the voice frees)
    x = render("end", [voice(0.1, 2000, "tone48")], 1.6)[:, 0]
    a = rms(x, 0.5, 0.9)
    edge = float(np.abs(np.diff(seg(x, 1.09, 1.11))).max())
    check(rms(x, 1.12, 1.55) < 1e-4 and a > 0.08, f"no loop: silent after the sample's end (rms {a:.2f} -> "
                                                f"{rms(x, 1.12, 1.55):.6f})")
    check(edge < 0.02, f"... with a 5 ms fade, no click (largest step at the end {edge:.4f})")
    # loop sustain: a 0.2 s loop at the end keeps sounding while the gate is held
    x = render("loop", [voice(0.1, 2000, "tone48", loopLen=9600), nset(2.5, 2000, gate=0)], 3.0,
               out=dict(blend=0))[:, 0]
    check(rms(x, 1.5, 2.4) > 0.08 and rms(x, 2.75, 2.95) < 1e-3, f"loop sustain: sounding at 1.5-2.4 s "
                                                                f"(rms {rms(x, 1.5, 2.4):.2f}), released after")
    f = freq(x, 1.5, 2.4)
    check(abs(f - 440) < 2, f"... in tune through the loop ({f:.1f} Hz)")
    # attack and release
    x = render("attack", [voice(0.1, 2000, "long", overlap=1.0)], 2.2)[:, 0]
    check(rms(x, 0.15, 0.3) < 0.25 * rms(x, 1.9, 2.1), f"Overlap fully clockwise: a 2 s attack (rms at 0.2 s "
                                                        f"{rms(x, 0.15, 0.3):.3f}, at 2 s {rms(x, 1.9, 2.1):.3f})")
    x = render("rel_short", [voice(0.1, 2000, "long", size=0.0), nset(0.6, 2000, gate=0)], 1.2)[:, 0]
    check(rms(x, 0.7, 1.1) < 1e-4, f"Size 0: a 20 ms release (rms after {rms(x, 0.7, 1.1):.6f})")
    x = render("rel_long", [voice(0.1, 2000, "long", size=1.0), nset(0.6, 2000, gate=0)], 2.0)[:, 0]
    check(rms(x, 1.4, 1.7) > 0.3 * rms(x, 0.3, 0.55), f"Size fully clockwise: a long release (rms 1 s after "
                                                       f"{rms(x, 1.4, 1.7):.3f})")
    x = render("steal", [voice(0.1, 2000, "long", size=1.0), nset(0.6, 2000, gate=-1.01)], 1.2)[:, 0]
    check(rms(x, 0.64, 1.1) < 1e-4, f"stolen (gate -1.01): gone in 10 ms despite a 5 s release "
                                    f"(rms {rms(x, 0.64, 1.1):.6f})")
    # tone: velocity opens the filter
    hi = render("tone_hi", [voice(0.1, 2000, "saw", window=0.6, vel=1.0)], 0.8)[:, 0]
    lo = render("tone_lo", [voice(0.1, 2000, "saw", window=0.6, vel=0.0)], 0.8)[:, 0]
    ch, cl = highs(hi, 0.2, 0.7), highs(lo, 0.2, 0.7)
    check(cl < ch - 12, f"Window opens with velocity (energy above 1.5 kHz {cl:.0f} dB at velocity 0, {ch:.0f} dB at 1)")
    dark = render("tone_dark", [voice(0.1, 2000, "saw", window=0.0, vel=1.0)], 0.8)[:, 0]
    check(highs(dark, 0.2, 0.7) < ch - 30, f"Window anticlockwise: dark ({highs(dark, 0.2, 0.7):.0f} dB above 1.5 kHz)")
    # the room
    dry = render("dry", [voice(0.1, 2000, "tone48", size=0.0), nset(0.4, 2000, gate=0)], 1.5)[:, 0]
    wet = render("wet", [voice(0.1, 2000, "tone48", size=0.0), nset(0.4, 2000, gate=0)], 1.5,
                 out=dict(blend=1.0))[:, 0]
    check(rms(wet, 0.6, 1.2) > 30 * (rms(dry, 0.6, 1.2) + 1e-6), f"Blend: the room's tail after the note "
                                                                 f"(rms {rms(dry, 0.6, 1.2):.5f} -> {rms(wet, 0.6, 1.2):.4f})")
    # stereo sample
    x = render("stereo", [voice(0.1, 2000, "stereo")], 0.9)
    fl, fr = freq(x[:, 0], 0.2, 0.8), freq(x[:, 1], 0.2, 0.8)
    check(abs(fl - 440) < 2 and abs(fr - 660) < 2, f"a stereo sample keeps its sides ({fl:.0f} / {fr:.0f} Hz)")
    # eight voices, everything up
    ev = [voice(0.1 + 0.05 * k, 2000 + k, "saw", rate=2 ** (k / 12), amp=0.5, size=0.8, window=1.0,
                window_alt=1.0, pan=(k % 3 - 1) * 0.7, loopLen=4800) for k in range(8)]
    ev += [nset(1.5, 2000 + k, gate=0) for k in range(8)]
    x = render("level", ev, 2.5, out=dict(blend=1.0))
    pk = float(np.abs(x).max())
    check(not np.isnan(x).any() and pk <= 0.96 and rms(x[:, 0], 0.5, 1.4) > 0.05,
          f"eight voices, resonance and room up: bounded, no NaN (peak {pk:.3f})")


# ---- live buttons --------------------------------------------------------------------------------------------------
# no input device: on this PC opening the microphone hangs scsynth's boot (2026-12-19; the turntable's live test
# too). The patch's inputs then read silent buses, so sampling still runs (it records silence).
WRAP = """(
Server.local.options.numInputBusChannels = 0;
Server.local.options.numOutputBusChannels = 2;
Server.local.options.maxLogins = 4;                 // as on the module (scengine.py's startup file, Technobear's):
Server.local.options.memSize = 16 * 8192;           // maxLogins 4 = a quarter of the buffer numbers each (2026-12-20)
s = Server.default;
("NEBTEST port " ++ thisProcess.openUDPPort(3000)).postln;
~msDir = "%s";
~msLog = true;
~msSilent = -1;                                     // no input here: keep silent samples unless a test asks
OSCdef(\\nebtest_silent, { |msg| ~msSilent = msg[1] }, '/nebtest/silent', recvPort: 3000);
OSCdef(\\nebtest_cpu, { ("NEBTEST cpu " ++ s.avgCPU.round(0.1) ++ " peak " ++ s.peakCPU.round(0.1)).postln },
    '/nebtest/cpu', recvPort: 3000);
"%s".load;
)
"""


def sc_buttons(samples=None):
    print("[buttons]")
    inputs()
    d = samples or OUT + "/samples_live"
    if samples is None:
        import shutil
        if os.path.isdir(d):
            shutil.rmtree(d)
        t = np.arange(SR // 2) / SR
        for rel, hz, amp in [("a_sine/C4_v1.wav", 261.63, 0.1), ("a_sine/C4_v2.wav", 261.63, 0.4),
                             ("a_sine/E4_rr1.wav", 329.63, 0.3), ("a_sine/E4_rr2.wav", 329.63, 0.3),
                             ("b_mono/A3.wav", 220.0, 0.3)]:
            os.makedirs(os.path.dirname(os.path.join(d, rel)), exist_ok=True)
            N.write_wav(os.path.join(d, rel), [(amp * np.sin(2 * np.pi * hz * t)).astype(np.float32)])
    fd, w = tempfile.mkstemp(suffix=".scd")
    with os.fdopen(fd, "w") as f:
        f.write(WRAP % (d, PATCH))
    env = dict(os.environ, PATH=sctest.SC_DIR + os.pathsep + os.environ.get("PATH", ""))
    p = subprocess.Popen([sctest.SCLANG, w], cwd=sctest.SC_DIR, env=env, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, errors="replace")
    lines = []
    th = threading.Thread(target=lambda: [lines.append(ln.rstrip()) for ln in p.stdout], daemon=True)
    th.start()
    end = time.time() + 180                 # a busy PC can take minutes to start sclang
    while time.time() < end and not any("19_sc_multisample running" in ln for ln in lines):
        time.sleep(0.1)
    sock = scsender.ScSend()

    def send(name, v):
        sock.sock.sendto(scsender.osc_message("/neb/" + name, v), (sock.host, sock.sport))

    def tap(name, hold=0.15, after=0.4):
        send(name, 1)
        time.sleep(hold)
        send(name, 0)
        time.sleep(after)
    try:
        if samples is not None:                 # just load the real set and play a scale through its range
            time.sleep(8)
            for n, v in [("source", 0), ("freeze", 0), ("speed", 0.5), ("size", 0.2), ("density", 0.9)]:
                send(n, v)
            for k in range(0, 49, 4):
                send("pitch", 0.6 + k / 60)
                send("resetgate", 1)
                time.sleep(0.2)
                send("resetgate", 0)
                time.sleep(0.1)
            sock.sock.sendto(scsender.osc_message("/nebtest/cpu", 0), ("127.0.0.1", 3000))
            time.sleep(0.5)
            if os.path.isdir(os.path.join(samples, "percussion")):    # tools/perc_convert.py: File on to each set
                send("size", 1.0)
                for k in range(3):
                    tap("filestate", after=3.0 if k == 0 else 4.0)  # clarinet_short, then each percussion set
                    if k == 0:
                        tap("filestate", after=4.0)
                    for st in range(0, 40, 3):                        # every third semitone, C3 up
                        send("pitch", 0.6 + st / 60)
                        send("resetgate", 1)
                        time.sleep(0.06)
                        send("resetgate", 0)
                        time.sleep(0.12)
                for k in range(3):                                    # three quick taps while loading: 4 -> 2
                    tap("filestate", hold=0.1, after=0.05)
                time.sleep(8.0)
            return lines
        def pulse():                            # what firmware before uf2_16 sends: a 10 ms reset pulse
            send("reset", 1)
            time.sleep(0.01)
            send("reset", 0)

        def gate(hold=0.15, after=0.4):         # uf2_16: the gate level, with the pulse as before
            send("resetgate", 1)
            pulse()
            time.sleep(max(0, hold - 0.01))
            send("resetgate", 0)
            time.sleep(after)
        for n, v in [("record", 0), ("source", 0), ("filestate", 0), ("freeze", 0), ("speed", 0.5), ("size", 0.0),
                     ("size_alt", 0), ("pitch", 0.8), ("density", 0.9)]:
            send(n, v)
        pulse()                                 # in the first second: ignored
        time.sleep(1.2)
        pulse()                                 # no resetgate yet: a one-shot (no release), C4 layer 2
        time.sleep(0.8)                         # the 0.5 s sample ends, the voice frees itself
        send("density", 0.2)
        gate()                                  # resetgate seen: gate mode. C4 layer 1, released at the gate's end
        send("pitch", 0.6 + 16 / 60)            # E4
        send("source", 1)                       # round robin on
        time.sleep(0.1)
        gate()
        gate()
        send("source", 0)
        time.sleep(0.1)
        send("size", 1.0)                       # long release: voices pile up
        gate(after=0.1)
        gate(after=0.1)
        send("size_alt", 1.0)                   # one voice: the next note steals
        time.sleep(0.1)
        gate(after=0.2)
        send("size_alt", 0)
        send("size", 0.0)
        send("freeze", 1)                       # sustain: the gate's end doesn't release
        time.sleep(0.3)                         # (the last 0.5 s note has ended: 0.1 s left it ringing on a busy PC)
        gate()
        send("freeze", 0)
        time.sleep(0.3)
        send("resetgate", 1)                    # the pitch 3 ms after its gate (as on the module): C5 played
        t3 = time.perf_counter() + 0.003        # (time.sleep on Windows sleeps ~15 ms: wait exactly)
        while time.perf_counter() < t3:
            pass
        send("pitch", 1.0)
        time.sleep(0.15)
        send("resetgate", 0)
        time.sleep(0.4)
        send("resetgate", 1)                    # a 4 ms gate: the note still plays, and releases at once
        t4 = time.perf_counter() + 0.004
        while time.perf_counter() < t4:
            pass
        send("resetgate", 0)
        time.sleep(0.4)
        tap("filestate")                        # instrument 2
        time.sleep(0.5)
        tap("filestate", 1.4)                   # held: the previous (1)
        time.sleep(0.5)
        send("pitch", 0.8)
        sock.sock.sendto(scsender.osc_message("/nebtest/silent", 0.001), ("127.0.0.1", 3000))
        time.sleep(0.1)
        send("record", 1)                       # the module's check: a silent sample is dropped
        time.sleep(0.6)
        send("record", 0)
        time.sleep(0.4)
        sock.sock.sendto(scsender.osc_message("/nebtest/silent", -1), ("127.0.0.1", 3000))
        time.sleep(0.1)
        send("record", 1)                       # sample 0.6 s of the input
        time.sleep(0.6)
        send("record", 0)
        time.sleep(0.4)
        gate()                                  # plays your sample
        tap("filestate")                        # from your sample: the next = instrument 1
        time.sleep(0.6)
        sock.sock.sendto(scsender.osc_message("/nebtest/cpu", 0), ("127.0.0.1", 3000))
        time.sleep(0.3)
    finally:
        sock.close()
        p.kill()
        subprocess.run(["taskkill", "/F", "/IM", "scsynth.exe"], capture_output=True)
        th.join(2)
        os.remove(w)
        open(OUT + ("/buttons.log" if samples is None else "/realset.log"), "w").write("\n".join(lines))
    ev = [ln for ln in lines if ln.startswith("sc_multisample ") or ln.startswith("MSLOG")]
    errs = [ln for ln in lines if "ERROR" in ln]
    check(not errs, f"no sclang errors ({errs[:2]})")
    import re
    got = [re.sub(r"\(peak .* dB\)", "(peak x dB)", re.sub(r"sampled 0\.[5-7] s", "sampled 0.6 s", e)) for e in ev]
    want = ["sc_multisample instrument 1 a_sine (4 samples, 2.0 s)",
            "MSLOG note C4 from C4 layer 2 rr 1 voices 1",
            "MSLOG note C4 from C4 layer 1 rr 1 voices 1", "MSLOG release",
            "sc_multisample round robin on",
            "MSLOG note E4 from E4 layer 1 rr 1 voices 1", "MSLOG release",
            "MSLOG note E4 from E4 layer 1 rr 2 voices 1", "MSLOG release",
            "sc_multisample round robin off",
            "MSLOG note E4 from E4 layer 1 rr 1 voices 1", "MSLOG release",
            "MSLOG note E4 from E4 layer 1 rr 1 voices 2", "MSLOG release",
            "MSLOG note E4 from E4 layer 1 rr 1 voices 1", "MSLOG release",
            "sc_multisample sustain on",
            "MSLOG note E4 from E4 layer 1 rr 1 voices 1",
            "sc_multisample sustain off",
            "MSLOG note C5 from E4 layer 1 rr 1 voices 1", "MSLOG release",
            "MSLOG note C5 from E4 layer 1 rr 1 voices 1", "MSLOG release",
            "sc_multisample instrument 2 b_mono (1 samples, 0.5 s)",
            "sc_multisample instrument 1 a_sine (4 samples, 2.0 s)",
            "sc_multisample sampling",
            "sc_multisample nothing heard while sampling (peak x dB), dropped",
            "sc_multisample sampling",
            "sc_multisample sampled 0.6 s at C4",
            "MSLOG note C4 from C4 layer 1 rr 1 voices 1", "MSLOG release",
            "sc_multisample instrument 1 a_sine (4 samples, 2.0 s)"]
    check(got == want, "load = instrument 1; first-second pulse ignored; pulses alone = one-shots; resetgate = gate "
                       "mode, released at each gate's end; velocity -> layer; round robin only when on; voices pile "
                       "up / one voice steals; sustain holds past the gate; the pitch 3 ms after its gate is the one "
                       "played; a 4 ms gate plays and releases; File tap = 2, held = 1; a silent sample is dropped; sampling; "
                       "your sample plays; "
                       "File from it = instrument 1:\n       %s" % got)
    cpu = [ln for ln in lines if ln.startswith("NEBTEST cpu")]
    print("  info " + (cpu[0] if cpu else "no CPU reading") + " (scsynth on the PC, %)")
    return lines


def sc_realset():
    """The converted clarinet set (firmware/dist/samples_demo/samples, tools/ms_convert.py), if it's there."""
    print("[realset]")
    d = os.path.join(ROOT, "firmware", "dist", "samples_demo", "samples").replace("\\", "/")
    if not os.path.isdir(d):
        print("  skip (no converted set: python tools/ms_convert.py ...)")
        return
    lines = sc_buttons(d)
    inst = [ln for ln in lines if ln.startswith("sc_multisample instrument")]
    notes = [ln for ln in lines if ln.startswith("MSLOG note")]
    check(bool(inst) and "clarinet (" in inst[0], f"the clarinet set loads: {inst[:1]}")
    check(len(notes) >= 13 and not any("ERROR" in ln for ln in lines), f"13 notes C3 .. C7 played ({len(notes)})")
    if os.path.isdir(os.path.join(d, "percussion")):
        import re
        names = [re.sub(r" \(.*", "", ln.split(" ", 3)[3]) for ln in inst]
        check(names[:5] == ["clarinet", "clarinet_short", "percussion", "percussion_fx", "percussion_grooves"],
              f"File steps through the five sets: {names}")
        check(len(names) >= 7 and names[-1] == "percussion" and len(names) <= 8,
              f"three quick File taps while a set loads land three sets on (grooves -> percussion): {names[5:]}")
        perc = notes[13:]
        own = [ln for ln in perc if re.match(r"MSLOG note (\S+) from \1 ", ln)]
        check(len(perc) == 42 and len(own) == 39, f"the percussion notes each play their own sample: {len(own)} of "
              f"{len(perc)} (fx ends at B5 and grooves at C6: the 3 notes above borrow the last)")
        print("  info " + " | ".join(ln.split(" ", 4)[2] + "<-" + ln.split(" ", 5)[4] for ln in perc[:6]))
        for ln in inst:
            print("  info " + ln)
    cpu = [ln for ln in lines if ln.startswith("NEBTEST cpu")]
    print("  info " + (cpu[0] if cpu else "no CPU reading"))


if __name__ == "__main__":
    want = sys.argv[1:] or ["syntax", "logic", "nrt", "buttons", "realset"]
    for w in want:
        globals()["sc_" + w]()
    print(f"\n{len(FAILS)} failure(s)" + ("".join("\n  " + f for f in FAILS) if FAILS else ""))
    sys.exit(1 if FAILS else 0)
