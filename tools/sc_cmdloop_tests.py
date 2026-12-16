#!/usr/bin/env python3
"""Tests of sc/18_sc_cmdloop.scd in SuperCollider 3.10.4 + sc3-plugins (the module's versions) on the PC.

  python tools/sc_cmdloop_tests.py [syntax logic nrt live liveq buttons]

  logic    in sclang (no server): 16 programs of 16 valid commands; the program as it is at Density 0, all of it
           mutated at 1 (speed-only commands with alt Density up); bypass; Start/Size/alt mappings; loop length
           (alt Overlap); what each command does to the slice (play, reverse, half, double, skip, repeat, back, mute);
           commands every 2 pulses at an 8th; Freeze keeps the dice, unlit they change each bar
  nrt      the slice voice on a test loop whose 16 slices are 16 tones: play = the slice's tone, reverse, half and
           double speed, repeat stutters, transpose, the glide (Window), short fades
  live     the clock, as sc_pattern's test (the same PLL)
  buttons  live, driven by the firmware's OSC sender: a grab waits for the bar line and lasts it (1 bar at 120 BPM =
           2 s); File = the records folder; File held = back to the grab; the first-second guard; CPU
Renders and logs go to firmware/dist/sc_cmdloop/.
"""
import os
import re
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
import sc_pattern_tests as T   # noqa: E402
import scsender             # noqa: E402
from sc_turntable_tests import freq, rms  # noqa: E402

PATCH = os.path.join(ROOT, "sc", "18_sc_cmdloop.scd").replace("\\", "/")
OUT = os.path.join(ROOT, "firmware", "dist", "sc_cmdloop").replace("\\", "/")
SR = 48000
FAILS = T.FAILS
check = T.check

LOGIC = r"""
~nrtTest = true;
thisProcess.interpreter.executeFile("%(patch)s");
~say = { |ok, msg| ((if(ok, { "CLTEST ok   " }, { "CLTEST FAIL " })) ++ msg).postln };
~say.((~programs.size == 16) and: { ~programs.every { |p| (p.size == 16) and: { p.every { |c| (~allCmds ++ "?").includes(c) } } } },
	"16 programs of 16 commands");
~ctl[\start] = 1/16 + 0.01; ~ctl[\density] = 0;
~say.((0..15).collect { |i| ~cmdAt.(i) }.join == ~programs[1], "Density 0: program 2 as it is (" ++ (0..15).collect { |i| ~cmdAt.(i) }.join ++ ")");
~ctl[\density] = 1; ~mut = (0..15).collect { |i| ~cmdAt.(i) }.join;
~say.(~mut != ~programs[1] and: { ~mut.every { |c| ~allCmds.includes(c) } }, "Density 1: every step mutated (" ++ ~mut ++ ")");
~ctl[\density_alt] = 1; ~mut2 = (0..15).collect { |i| ~cmdAt.(i) }.join;
~say.(~mut2.every { |c| ~speedCmds.includes(c) }, "alt Density up: speed commands only (" ++ ~mut2 ++ ")");
~ctl[\density_alt] = 0; ~ctl[\source] = 1;
~say.((0..15).every { |i| ~cmdAt.(i) == $P }, "Source (bypass): plain play");
~ctl[\source] = 0; ~ctl[\density] = 0;
~ctl[\start] = 0; ~a = ~progIndex.(); ~ctl[\start] = 1; ~b = ~progIndex.();
~ctl[\size] = 0; ~s1 = ~stepDiv.(); ~ctl[\size] = 1; ~s8 = ~stepDiv.(); ~ctl[\size] = 0.4; ~s2 = ~stepDiv.();
~ctl[\start_alt] = 0; ~g1 = ~grabBars.(); ~ctl[\start_alt] = 1; ~g4 = ~grabBars.(); ~ctl[\start_alt] = 0; ~ctl[\size] = 0;
~say.([~a, ~b, ~s1, ~s8, ~s2, ~g1, ~g4] == [0, 15, 1, 8, 2, 1, 4], "Start = program 1..16, Size = 1/2/4/8 pulses, alt Start = 1..4 bars " ++ [~a, ~b, ~s1, ~s8, ~s2, ~g1, ~g4]);
~loop = (buf: 0, frames: 96000, sr: 48000, bars: 1);
~ctl[\overlap_alt] = 0; ~u16 = ~usedSteps.(); ~ctl[\overlap_alt] = 1; ~u4 = ~usedSteps.(); ~ctl[\overlap_alt] = 0;
~say.([~u16, ~u4] == [16, 4], "alt Overlap: loop length 16 steps -> 4 (a beat)");
// what each command does: program 16 replaced by a fixed test sequence
~programs[15] = "PRHDSTBMPPPPPPPP"; ~ctl[\start] = 1; ~ctl[\freeze] = 1; ~k = 0;
~ev = (0..7).collect { var e = ~clTick.(0.125); e };
~argOf = { |e, key| var a = e[0][1]; a[a.indexOf(key) + 1] };
~say.((~argOf.(~ev[0], \pos) == 0) and: { ~argOf.(~ev[0], \rate) == 1 } and: { ~argOf.(~ev[0], \rev) == 0 }, "play: the slice from its start at rate 1");
~say.((~argOf.(~ev[1], \rev) == 1) and: { ~argOf.(~ev[1], \pos) == (2 * 6000) }, "reverse: from the slice's end, backwards");
~say.(~argOf.(~ev[2], \rate) == 0.5 and: { ~argOf.(~ev[3], \rate) == 2 }, "half and double speed");
~say.(~argOf.(~ev[4], \pos) == (8 * 6000), "skip: four slices ahead");
~say.(~argOf.(~ev[5], \rep) > 0, "repeat: a stutter length");
~say.(~argOf.(~ev[6], \pos) == 0, "back: the loop's start");
~say.(~ev[7].isEmpty or: { ~argOf.(~ev[7], \amp) < 0.01 }, "mute: silent (alt Blend 0)");
~ctl[\size] = 0.4; ~k = 0; ~programs[15] = "PPPPPPPPPPPPPPPP";
~cnt = (0..15).collect { ~clTick.(0.125).size };
~say.(~cnt == [1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0], "Size at an 8th: a command every 2 pulses");
~ctl[\size] = 0;
~d0 = ~dice.copy; ~k = 0; 32.do { ~clTick.(0.125) };
~say.(~dice == ~d0, "Freeze: the dice stay");
~ctl[\freeze] = 0; 16.do { ~clTick.(0.125) };
~say.(~dice != ~d0, "unlit: new dice each bar");
"CLTEST done".postln;
0.exit;
"""


def sc_syntax():
    print("[syntax]")
    check(sctest.check([PATCH]) == 0, "sclang compiles 18_sc_cmdloop.scd")


def sc_logic():
    print("[logic]")
    os.makedirs(OUT, exist_ok=True)
    path = OUT + "/logic.scd"
    open(path, "w").write(LOGIC.replace("%(patch)s", PATCH))
    code, out = sctest.sclang(path, 120)
    open(OUT + "/logic.log", "w").write(out)
    for ln in out.splitlines():
        if ln.startswith("CLTEST ok") or ln.startswith("CLTEST FAIL"):
            check(ln.startswith("CLTEST ok"), ln[12:])
    errs = [ln for ln in out.splitlines() if "ERROR" in ln]
    check("CLTEST done" in out and not errs, f"logic script ran to the end ({errs[:2]})")


# a test loop: 16 slices of 6000 frames, slice i a tone of 200 + 50 i Hz
NRT = r"""
~nrtTest = true;
thisProcess.interpreter.executeFile("%(patch)s");
~rows = ~neb.defs.collect { |d| [0.0, ['/d_recv', d.asBytes]] };
~rows = ~rows ++ [[0.0, [\b_allocRead, 0, "%(loop)s"]],
	[0.01, [\s_new, \cl_master, 1001, 1, 0, \in, 16, \blend, 1, \window_alt, 0.5]]];
%(events)s
~rows = ~rows.add([%(dur)s, [\c_set, 0, 0]]);
~score = Score(~rows);
~opts = ServerOptions.new.numOutputBusChannels_(2).numInputBusChannels_(2).memSize_(65536);
~score.recordNRT(outputFilePath: "%(wav)s", inputFilePath: "%(inp)s", sampleRate: 48000, headerFormat: "WAV",
	sampleFormat: "float", options: ~opts, duration: %(dur)s, action: { "SCNRT done".postln; 0.exit });
SystemClock.sched(120, { "SCNRT timeout".postln; 1.exit; nil });
"""


def inputs():
    os.makedirs(OUT, exist_ok=True)
    x = np.concatenate([0.3 * np.sin(2 * np.pi * (200 + 50 * i) * np.arange(6000) / SR) for i in range(16)])
    x = x.astype(np.float32)
    N.write_wav(OUT + "/loop16.wav", [x, x])
    sil = np.zeros(4 * SR, dtype=np.float32)
    N.write_wav(OUT + "/in_silent.wav", [sil, sil])


def render(name, slices, dur):
    """slices: list of (t, dict of cl_slice args)."""
    lines = []
    for t, a in slices:
        args = dict(buf=0, frames=96000, rate=1, rev=0, rep=0, dur=0.3, amp=1, glide=0, fade=0.003, pitch=0.6, out=16,
                    from_=1)
        args.update(a)
        args["from"] = args.pop("from_")
        lines.append("~rows = ~rows.add([%r, [\\s_new, \\cl_slice, -1, 0, 0, %s]]);" % (
            float(t), ", ".join("\\%s, %r" % (k, float(v)) for k, v in args.items())))
    wav = f"{OUT}/{name}.wav"
    if os.path.exists(wav):
        os.remove(wav)
    scd = (NRT.replace("%(patch)s", PATCH).replace("%(loop)s", OUT + "/loop16.wav").replace("%(events)s", "\n".join(lines))
           .replace("%(dur)s", repr(float(dur))).replace("%(wav)s", wav).replace("%(inp)s", OUT + "/in_silent.wav"))
    path = f"{OUT}/{name}.scd"
    open(path, "w").write(scd)
    code, out = sctest.sclang(path, 150)
    open(f"{OUT}/{name}.log", "w").write(out)
    if not os.path.exists(wav):
        print(out[-1500:])
        raise SystemExit("no render for " + name)
    errs = [ln for ln in out.splitlines() if "ERROR" in ln or "FAILURE" in ln]
    if errs:
        check(False, f"{name}: errors {errs[:2]}")
    return N.read_wav(wav)[0][:, 0]


def sc_nrt():
    print("[nrt]")
    inputs()
    x = render("play", [(0.2, dict(pos=3 * 6000, dur=0.1))], 0.5)
    f = freq(x, 0.21, 0.29)
    check(abs(f - 350) < 15, f"play slice 4: its tone ({f:.0f} Hz, 350)")
    x = render("half", [(0.2, dict(pos=3 * 6000, dur=0.2, rate=0.5))], 0.5)
    f = freq(x, 0.21, 0.39)
    check(abs(f - 175) < 10, f"half speed: an octave down ({f:.0f} Hz, 175)")
    x = render("double", [(0.2, dict(pos=3 * 6000, dur=0.06, rate=2))], 0.4)
    f = freq(x, 0.205, 0.255)
    check(abs(f - 700) < 30, f"double speed: an octave up ({f:.0f} Hz, 700)")
    x = render("reverse", [(0.2, dict(pos=4 * 6000, dur=0.1, rev=1))], 0.5)
    f = freq(x, 0.21, 0.29)
    check(abs(f - 350) < 15, f"reverse from slice 5's start = slice 4 backwards ({f:.0f} Hz, 350)")
    x = render("pitch", [(0.2, dict(pos=3 * 6000, dur=0.06, pitch=0.8))], 0.4)
    f = freq(x, 0.205, 0.255)
    check(abs(f - 700) < 30, f"Pitch +12: transposed ({f:.0f} Hz, 700)")
    x = render("repeat", [(0.2, dict(pos=0, dur=0.5, rep=0.05))], 0.8)
    f = freq(x, 0.25, 0.65)
    env = np.array([rms(x, 0.2 + k * 0.0025, 0.2025 + k * 0.0025) for k in range(200)])
    dips = int(np.count_nonzero((env[1:] < 0.5 * env.max()) & (env[:-1] >= 0.5 * env.max())))
    check(abs(f - 200) < 15 and dips >= 7, f"repeat: the first 50 ms stutters (slice 1's 200 Hz throughout, {dips} "
                                           f"re-attacks in 0.5 s)")
    x = render("fades", [(0.2, dict(pos=3 * 6000, dur=0.1))], 0.5)
    nz = int(np.argmax(np.abs(x) > 1e-6))             # where it starts (the master's limiter delays it)
    on = np.abs(x[nz:nz + 40]).max()
    check(on < 0.1 and rms(x, nz / SR + 0.11, 0.48) < 1e-4, f"short fades: no click at the start ({on:.3f} in the "
                                                             f"first 40 samples), silent after")
    x = render("glide", [(0.2, dict(pos=0, dur=0.6, rate=2, from_=0.5, glide=0.4))], 0.9)
    f1, f2 = freq(x, 0.22, 0.3), freq(x, 0.66, 0.78)
    check(f1 < 0.7 * f2, f"Window: the speed glides from the last command's ({f1:.0f} -> {f2:.0f} Hz)")


def use_patch():
    T.PATCH, T.OUT, T.RUNNING = PATCH, OUT, "18_sc_cmdloop running"
    os.makedirs(OUT, exist_ok=True)


def sc_live():
    use_patch()
    T.sc_live()


def sc_liveq():
    use_patch()
    T.sc_live(quant=True)


WRAP = """(
Server.local.options.numInputBusChannels = 2;
Server.local.options.numOutputBusChannels = 2;
s = Server.default;
("NEBTEST port " ++ thisProcess.openUDPPort(3000)).postln;
~clDir = "%s";
OSCdef(\\nebtest_cpu, { ("NEBTEST cpu " ++ s.avgCPU.round(0.1) ++ " peak " ++ s.peakCPU.round(0.1)).postln },
    '/nebtest/cpu', recvPort: 3000);
"%s".load;
)
"""


def sc_buttons():
    print("[buttons]")
    inputs()
    d = OUT + "/records_live"
    os.makedirs(d, exist_ok=True)
    for f in os.listdir(d):
        os.remove(os.path.join(d, f))
    t = np.arange(int(4.1 * SR)) / SR
    N.write_wav(d + "/beat.wav", [(0.3 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)] * 2)
    fd, w = tempfile.mkstemp(suffix=".scd")
    with os.fdopen(fd, "w") as f:
        f.write(WRAP % (d, PATCH))
    env = dict(os.environ, PATH=sctest.SC_DIR + os.pathsep + os.environ.get("PATH", ""))
    p = subprocess.Popen([sctest.SCLANG, w], cwd=sctest.SC_DIR, env=env, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, errors="replace")
    lines = []
    th = threading.Thread(target=lambda: [lines.append(ln.rstrip()) for ln in p.stdout], daemon=True)
    th.start()
    end = time.time() + 60
    while time.time() < end and not any("18_sc_cmdloop running" in ln for ln in lines):
        time.sleep(0.1)
    sock = scsender.ScSend()

    def send(name, v):
        sock.sock.sendto(scsender.osc_message("/neb/" + name, v), (sock.host, sock.sport))

    def tap(name, hold=0.15):
        send(name, 1)
        time.sleep(hold)
        send(name, 0)
        time.sleep(0.3)
    try:
        for n, v in [("record", 0), ("filestate", 0), ("speed", 0.5)]:
            send(n, v)
        tap("record")                       # in the first second: ignored
        time.sleep(1.2)
        send("record", 1)                   # grab 1 bar at the next bar line (2 s a bar at 120 BPM)
        time.sleep(5.0)
        tap("filestate")                    # the file again (wraps: one file)
        time.sleep(0.5)
        tap("filestate", 1.4)               # back to the grab
        sock.sock.sendto(scsender.osc_message("/nebtest/cpu", 0), ("127.0.0.1", 3000))
        time.sleep(0.3)
    finally:
        sock.close()
        p.kill()
        subprocess.run(["taskkill", "/F", "/IM", "scsynth.exe"], capture_output=True)
        th.join(2)
        os.remove(w)
    open(OUT + "/buttons.log", "w").write("\n".join(lines))
    ev = [ln for ln in lines if ln.startswith("sc_cmdloop ")]
    errs = [ln for ln in lines if "ERROR" in ln]
    check(not errs, f"no sclang errors ({errs[:2]})")
    gr = [e for e in ev if e.startswith("sc_cmdloop grabbed")]
    m = re.search(r"([\d.]+) s\)", gr[0]) if gr else None
    want = ["sc_cmdloop file 1 beat.wav (2 bars)", "sc_cmdloop grab at the next bar", "sc_cmdloop grabbing 1 bar"]
    check(ev[:3] == want and m is not None and abs(float(m.group(1)) - 2.0) < 0.05
          and ev[4:] == ["sc_cmdloop file 1 beat.wav (2 bars)", "sc_cmdloop back to the last grab"],
          "load = the file (4.1 s = 2 bars at 120); first-second edge ignored; Record = a grab at the bar line, one "
          "bar = 2.00 s; File = the file again; held = the grab:\n       %s" % ev)
    cpu = [ln for ln in lines if ln.startswith("NEBTEST cpu")]
    print("  info " + (cpu[0] if cpu else "no CPU reading") + " (scsynth on the PC, %)")


if __name__ == "__main__":
    want = sys.argv[1:] or ["syntax", "logic", "nrt", "live", "liveq", "buttons"]
    for w in want:
        globals()["sc_" + w]()
    print(f"\n{len(FAILS)} failure(s)" + ("".join("\n  " + f for f in FAILS) if FAILS else ""))
    sys.exit(1 if FAILS else 0)
