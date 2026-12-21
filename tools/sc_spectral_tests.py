#!/usr/bin/env python3
"""Tests of sc/20_sc_spectral.scd (Spectral Clouds+ on the SpecBands UGen, docs/SC_SPECTRAL.md).

  python tools/sc_spectral_tests.py [workdir]

1. logic, in the PC's sclang (no server): the patch loaded with ~nrtTest; ~specHandle (a control value in -> the
   synth settings that change) checked control by control: knobs, Pitch, latches, primed buttons, alt pickup.
2. renders of the patch's own SynthDef through the module's own scsynth under qemu (as tools/sc_snap_tests.py),
   from scores built by ~specHandle:
     calib  flat gates: 440 Hz passes at unity, blend 0.5 / 0 stay aligned (no comb), sealed freeze + Pitch +7,
            the frozen 440 while the input is 660, File re-captures 660, let go = live, a blip's tape echoes;
     clicks a sine through typical moving settings with Reset pulses: no corner sharper than the sine's own.
   Needs firmware/dist/specsnap/SpecBands.so (tools/specsnap_build.sh) and the WSL bench (docs/SC_SNAP.md).
3. the patch live in the PC's sclang (no SpecBands plugin on Windows, so the synth itself fails there), every
   control sent through the firmware's OSC encoder: it boots, handles everything without an sclang error, and the
   state ends where the controls put it.
"""
import os
import subprocess
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sc_snap_tests as st  # noqa: E402

PATCH = os.path.join(st.REPO, "sc", "20_sc_spectral.scd")
PLUGIN = os.path.join(st.REPO, "firmware", "dist", "specsnap", "SpecBands.so")
SR = st.SR
LAT = 2560
results = []


def check(ok, what, value=""):
    results.append(bool(ok))
    print("%s %-70s %s" % ("ok  " if ok else "FAIL", what, value))


LOGIC = r"""(
~nrtTest = true;
"%(patch)s".load;
~bad = 0;
~t = { |cond, what, val|
	if(cond, { ("SPECT ok   " ++ what ++ " | " ++ val).postln }, { ~bad = ~bad + 1; ("SPECT FAIL " ++ what ++ " | " ++ val).postln })
};
~has = { |changes, key, val| var i = changes.indexOf(key); i.notNil and: { val.isNil or: { (changes[i + 1] - val).abs < 1e-6 } } };

~specReset.(0);
~c = ~specHandle.(\density, 0.7, 2) ++ ~specHandle.(\size, 0.3, 2) ++ ~specHandle.(\window, 0.2, 2) ++
	~specHandle.(\overlap, 0.4, 2) ++ ~specHandle.(\start, 0.6, 2) ++ ~specHandle.(\speed, 0.625, 2) ++ ~specHandle.(\blend, 0.8, 2);
~t.(~has.(~c, \density, 0.7) and: { ~has.(~c, \size, 0.3) } and: { ~has.(~c, \window, 0.2) } and: { ~has.(~c, \overlap, 0.4) }
	and: { ~has.(~c, \start, 0.6) } and: { ~has.(~c, \speed, 0.625) } and: { ~has.(~c, \blend, 0.8) }, "the six knobs + Speed reach the synth as they are", ~c);
~c = ~specHandle.(\pitch, 0.6, 2);
~t.(~c.isEmpty or: { ~has.(~c, \semis, 0) }, "Pitch on its click = 0 semitones", ~c);
~c = ~specHandle.(\pitch, 0.6 + (7/60), 2);
~t.(~has.(~c, \semis, 7), "Pitch +7 steps = +7 semitones", ~c);
~c = ~specHandle.(\pitch, 0.0, 2);
~t.(~has.(~c, \semis, -36), "Pitch CCW = -36", ~c);
~c = ~specHandle.(\freeze, 1, 2) ++ ~specHandle.(\source, 1, 2) ++ ~specHandle.(\record, 1, 2);
~t.(~has.(~c, \freeze, 1) and: { ~has.(~c, \seal, 1) } and: { ~has.(~c, \gather, 1) }, "Freeze / Source / Record = freeze / sealed / gather", ~c);
~c = ~specHandle.(\freeze, 1, 2);
~t.(~c.isEmpty, "a repeated value changes nothing (the resend every poll)", ~c);

~specReset.(10);
~c = ~specHandle.(\reset, 1, 10.5);
~t.(~c.isEmpty, "Reset within 1 s of load = ignored (stored states arrive at once)", ~c);
~specHandle.(\reset, 0, 10.6);
~c = ~specHandle.(\reset, 1, 11.2);
~t.(~has.(~c, \t_reroll, 1), "Reset after that = re-roll", ~c);
~c = ~specHandle.(\reset, 1, 11.205);
~t.(~c.isEmpty, "Reset held (resent) = one re-roll only", ~c);
~specHandle.(\reset, 0, 11.3);
~c = ~specHandle.(\filestate, 1, 11.4);
~t.(~has.(~c, \t_capture, 1), "File press = re-capture", ~c);
~c = ~specHandle.(\filestate, 1, 11.41);
~t.(~c.isEmpty, "File held = one re-capture only", ~c);

~specReset.(20);
~c = ~specHandle.(\blend_alt, 0.9, 21) ++ ~specHandle.(\blend_alt, 0.91, 21.005);
~t.(~c.indexOf(\tmix).isNil, "alt Blend: a stored value does nothing (pickup)", ~c);
~c = ~specHandle.(\blend_alt, 0.95, 21.01);
~t.(~has.(~c, \tmix, 0.95), "alt Blend: once it moves, tape mix", ~c);
~c = ~specHandle.(\window_alt, 0.5, 22) ++ ~specHandle.(\window_alt, 1.0, 22.005);
~t.(~c.indexOf(\ttime).isNil, "alt: a jump over 0.2 (the alt reset click) starts over", ~c);
~c = ~specHandle.(\window_alt, 1.0, 22.5) ++ ~specHandle.(\window_alt, 0.97, 22.505);
~t.(~has.(~c, \ttime, 25 * (80 ** 0.97)), "alt Window: tape time 25 * 80^v ms", ~c);
[0.2, 0.3, 0.45, 0.6, 0.75, 0.9, 1].do { |v, i| ~specHandle.(\overlap_alt, v, 23 + (i * 0.005)) };
~t.((~specState[\fb] - 0.85).abs < 1e-6, "alt Overlap: turned to CW = tape feedback 0.85", ~specState[\fb]);
~c = ~specHandle.(\density_alt, 0.5, 24) ++ ~specHandle.(\density_alt, 0.6, 24.005);
~t.(~has.(~c, \wow, 2), "alt Density: wow 0.6 * 10/3 ms", ~c);
~c = ~specHandle.(\start_alt, 0.5, 25) ++ ~specHandle.(\start_alt, 0.6, 25.005);
~t.(~has.(~c, \spread, 0.6), "alt Start: spread", ~c);
~c = ~specHandle.(\size_alt, 0.5, 26) ++ ~specHandle.(\size_alt, 0.4, 26.005);
~t.(~has.(~c, \decay, 0.4), "alt Size: gather decay", ~c);
~c = ~specHandle.(\size_alt, 0.45, 26.5);
~t.(~c.indexOf(\decay).isNil, "alt: after 150 ms quiet (Source let go) the next stream starts over", ~c);
~specReset.(0);
~t.(~specState[\ttime].round(0.01) == 223.61 and: { ~specState[\fb] == 0.425 } and: { ~specState[\wow] == 1 } and: { ~specState[\tmix] == 0 },
	"alt defaults: tape 224 ms, feedback 0.425, wow 1 ms, mix 0 (off)", [~specState[\ttime], ~specState[\fb], ~specState[\wow], ~specState[\tmix]]);

// --- scores through the module's scsynth: the patch's own SynthDef and ~specHandle ---
~def = ~specDef.value;
~nset = { |t, changes| [t, [\n_set, 1000] ++ changes] };
~mk = { |events, flat, extra|
	var sc;
	~specReset.(-10);
	sc = [[0.0, [\d_recv, ~def.asBytes], [\s_new, \spectral, 1000, 0, 0] ++ ~specArgs.value ++ [\flat, flat, \seed, 4321] ++ extra]];
	events.do { |e| var c = ~specHandle.(e[1], e[2], e[0]); if(c.notEmpty, { sc = sc.add(~nset.(e[0], c)) }) };
	sc
};
// calib: flat gates, a 440 Hz input that becomes 660 Hz at 3 s, silence from 6 s, a blip at 6.5 s
~ev = [[0.01, \blend, 1], [1.0, \blend, 0.5], [1.5, \blend, 0], [2.0, \blend, 1], [2.0, \source, 1], [2.0, \freeze, 1],
	[2.5, \pitch, 0.6 + (7/60)], [3.5, \pitch, 0.6], [4.5, \filestate, 1], [4.55, \filestate, 0],
	[5.5, \freeze, 0], [5.5, \source, 0], [6.0, \blend_alt, 0]] ++ (1..10).collect { |i| [6.0 + (i * 0.01), \blend_alt, i / 10] };
~sc = ~mk.(~ev, 1, []);
~sc = ~sc.add([8.0, [\c_set, 0, 0]]);
Score(~sc).writeOSCFile("%(dir)s/score_calib.osc");
// clicks: real gates moving (re-rolls at random + Reset every 0.5 s, smoothing short, drift), a 440 Hz sine
~ev = [[0.01, \density, 0.6], [0.01, \start, 0.6], [0.01, \window, 0.2], [0.01, \speed, 0.6], [0.01, \size, 0.5]];
(1..12).do { |i| ~ev = ~ev ++ [[1.5 + (i * 0.5), \reset, 1], [1.5 + (i * 0.5) + 0.01, \reset, 0]] };
~ev = ~ev ++ [[4.0, \record, 1], [5.0, \pitch, 0.6 - (12/60)], [6.0, \record, 0]];
~sc = ~mk.(~ev, 0, []);
~sc = ~sc.add([8.0, [\c_set, 0, 0]]);
Score(~sc).writeOSCFile("%(dir)s/score_clicks.osc");
("SPECT DONE " ++ ~bad).postln;
~bad.exit;
)
"""

LIVE = r"""(
Server.local.options.numInputBusChannels = 2;
Server.local.options.numOutputBusChannels = 2;
s = Server.default;
("SPECL port " ++ thisProcess.openUDPPort(3000)).postln;
OSCdef(\specl_quit, { ("SPECL state " ++ ~specArgs.value).postln; "SPECL done".postln; s.quit;
	AppClock.sched(1, { 0.exit }) }, '/specl/quit', recvPort: 3000);
"%(patch)s".load;
)
"""


def render(work, name, score, inp):
    plugdir = os.path.join(work, "plugins")
    os.makedirs(plugdir, exist_ok=True)
    with open(PLUGIN, "rb") as a, open(os.path.join(plugdir, "SpecBands.so"), "wb") as b:
        b.write(a.read())
    bundle = st.WSL_HOME + "/sc_linkcheck/bundle"
    out = os.path.join(work, name + ".wav")
    if os.path.exists(out):
        os.remove(out)
    cmd = ["wsl", "-u", "andy", "--", "qemu-arm-static", "-L", st.WSL_HOME + "/armroot",
           "-E", "LD_LIBRARY_PATH=" + bundle, bundle + "/scsynth",
           "-N", st.wsl_path(os.path.join(work, score)), st.wsl_path(os.path.join(work, inp)), st.wsl_path(out),
           str(SR), "WAV", "float", "-i", "2", "-o", "2", "-z", "64",
           "-U", st.WSL_HOME + "/sc_linkcheck/plugins:" + st.wsl_path(plugdir)]
    r = subprocess.run(cmd, capture_output=True, timeout=900)
    log = (r.stdout + r.stderr).decode("utf-8", "replace").replace("\0", "")
    with open(os.path.join(work, name + ".log"), "w") as f:
        f.write(log)
    ok = r.returncode == 0 and os.path.isfile(out)
    check(ok, "%s: the module's scsynth (qemu) rendered the patch's SynthDef" % name, "rc=%s" % r.returncode)
    if not ok:
        print(log[-3000:])
        return None
    bad = [l for l in log.splitlines() if "SpecBands" in l or "not installed" in l or "FAILURE" in l]
    check(not bad, "%s: no UGen or command errors in the server log" % name, bad[:2])
    return st.read_wav(out).astype(np.float64)


def seg(x, a, b):
    return x[int(a * SR):int(b * SR)]


def rms(x, a, b):
    return float(np.sqrt(np.mean(seg(x, a, b) ** 2)))


def freq_at(y, a, b, want, what):
    fr = st.zc_freq(seg(y, a, b))
    c = 1200 * np.log2(fr / want)
    check(abs(c) < 3, "%s (%.2f Hz; cents)" % (what, want), "%.2f" % c)


def calib(work):
    n = int(8.0 * SR)
    t = np.arange(n) / SR
    f = np.where(t < 3.0, 440.0, 660.0)
    x = 0.4 * np.sin(np.cumsum(2 * np.pi * f / SR))
    x[t >= 6.0] = 0
    blip = (t >= 6.5) & (t < 6.53)
    x[blip] = 0.5 * np.sin(2 * np.pi * 440 * t[blip])
    st.write_wav(os.path.join(work, "in_calib.wav"), np.stack([x, x], axis=1).astype(np.float32))
    y = render(work, "calib", "score_calib.osc", "in_calib.wav")
    if y is None:
        return
    L = y[:, 0]
    check(np.isfinite(y).all() and np.max(np.abs(y)) < 1.0, "calib: finite, below full scale", "%.3f" % np.max(np.abs(y)))
    ref = 0.4 / np.sqrt(2)
    check(abs(20 * np.log10(rms(L, 0.5, 0.95) / ref)) < 0.05, "calib: 440 Hz 0.4 passes at unity (dB)",
          "%.3f" % (20 * np.log10(rms(L, 0.5, 0.95) / ref)))
    d = L[int(0.5 * SR):int(0.95 * SR)] - x[int(0.5 * SR) - LAT:int(0.95 * SR) - LAT]
    check(np.max(np.abs(d)) < 1e-3, "calib: wet = the input exactly 2560 samples late", "%.2g" % np.max(np.abs(d)))
    for a, b, what in [(1.1, 1.45, "blend 0.5"), (1.6, 1.95, "blend 0 (dry)")]:
        d = L[int(a * SR):int(b * SR)] - x[int(a * SR) - LAT:int(b * SR) - LAT]
        check(np.max(np.abs(d)) < 2e-3, "calib: %s = the input 2560 late too: no comb (max error)" % what,
              "%.2g" % np.max(np.abs(d)))
    freq_at(L, 2.7, 3.4, 659.255, "calib: sealed freeze + Pitch +7")
    freq_at(L, 3.7, 4.4, 440.0, "calib: Pitch back: the frozen 440 while the input is 660")
    freq_at(L, 4.8, 5.4, 660.0, "calib: File re-captures 660 and holds it")
    hold = rms(L, 3.7, 4.4)
    check(abs(20 * np.log10(hold / ref)) < 1.5, "calib: the sealed hold keeps the level (dB)", "%.2f" % (20 * np.log10(hold / ref)))
    freq_at(L, 5.7, 5.95, 660.0, "calib: Freeze off = live")
    # the blip at 6.5 s: wet 2048 late, then tape echoes every 223.6 ms (alt Blend turned up = tape mix 1)
    env = np.abs(L)
    t0 = 6.5 + LAT / SR
    pk = []
    for k in range(4):
        a = t0 + k * 0.2236
        w = seg(env, a - 0.02, a + 0.06)
        pk.append(float(np.max(w)))
    check(pk[0] > 0.3 and pk[1] > 0.1 and pk[1] < pk[0] and pk[2] < pk[1],
          "calib: tape echoes every 224 ms after the blip, decaying", " ".join("%.2f" % p for p in pk))
    quiet = np.max(seg(env, t0 + 0.08, t0 + 0.2236 - 0.03))
    check(quiet < 0.25 * pk[1], "calib: quiet between the blip and its first echo", "%.3f" % quiet)


def clicks(work):
    n = int(8.0 * SR)
    t = np.arange(n) / SR
    x = 0.5 * np.sin(2 * np.pi * 440 * t)
    st.write_wav(os.path.join(work, "in_clicks.wav"), np.stack([x, x], axis=1).astype(np.float32))
    y = render(work, "clicks", "score_clicks.osc", "in_clicks.wav")
    if y is None:
        return
    check(np.isfinite(y).all() and np.max(np.abs(y)) < 1.0, "clicks: finite, below full scale", "%.3f" % np.max(np.abs(y)))
    for ch in (0, 1):
        v = y[int(0.6 * SR):int(7.8 * SR), ch]
        pk = np.max(np.abs(v))
        d2 = np.max(np.abs(v[2:] - 2 * v[1:-1] + v[:-2]))
        om = 2 * np.pi * 440 / SR
        # pitch -12 from 5 s: the sine becomes 220 Hz, its 2nd difference only smaller
        check(d2 / (om * om * pk) < 1.2, "clicks: %s, the sharpest corner vs the sine's own (re-rolls, gather, pitch)"
              % "LR"[ch], "%.3f" % (d2 / (om * om * pk)))
    lv = 20 * np.log10(rms(y[:, 0], 1.0, 4.0) / (0.5 / np.sqrt(2)))
    check(-15 < lv < 3, "clicks: the carved sound's level vs the input (dB)", "%.1f" % lv)
    freq_at(y[:, 0], 5.6, 5.95, 220.0, "clicks: Pitch -12 while gathering")


def live_test(work):
    import socket
    import threading
    import time
    sys.dont_write_bytecode = True
    sys.path.insert(0, os.path.join(st.REPO, "firmware", "src", "QB_Nebulae_V2", "Code", "nebulae"))
    import scsender
    scd = os.path.join(work, "live.scd")
    conf = os.path.join(work, "sclang_conf.yaml")
    with open(scd, "w") as f:
        f.write(LIVE % {"patch": PATCH.replace("\\", "/")})
    env = dict(os.environ, PATH=st.SC_DIR + os.pathsep + os.environ.get("PATH", ""))
    proc = subprocess.Popen([st.SCLANG, "-l", conf, scd], cwd=st.SC_DIR, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, errors="replace")
    lines = []
    threading.Thread(target=lambda: [lines.append(l.rstrip()) for l in proc.stdout], daemon=True).start()

    def wait_for(text, timeout):
        end = time.time() + timeout
        while time.time() < end:
            if any(text in l for l in lines):
                return True
            time.sleep(0.05)
        return False

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        check(wait_for("20_sc_spectral running", 60), "live: the patch boots on the PC")
        time.sleep(1.2)
        for name, v in [("density", 0.8), ("size", 0.25), ("window", 0.3), ("overlap", 0.6), ("start", 0.7),
                        ("speed", 0.65), ("pitch", 0.6 + 5 / 60.0), ("blend", 0.9), ("freeze", 1), ("source", 1),
                        ("record", 1), ("reset", 1), ("reset", 0), ("filestate", 1), ("filestate", 0),
                        ("start_alt", 0.3), ("start_alt", 0.5)]:
            sock.sendto(scsender.osc_message("/neb/" + name, v), ("127.0.0.1", 3000))
            time.sleep(0.03)
        time.sleep(0.5)
        sock.sendto(scsender.osc_message("/specl/quit", 0), ("127.0.0.1", 3000))
        wait_for("SPECL done", 10)
    finally:
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            proc.kill()
    state = next((l for l in lines if l.startswith("SPECL state")), "")
    print("     | " + state[:220])
    # (OSC floats are float32: 0.7 arrives as 0.69999998...)
    items = state.partition("[")[2].rstrip(" ]").split(",")
    got = {}
    for k, v in zip(items[0::2], items[1::2]):
        try:
            got[k.strip()] = float(v)
        except ValueError:
            pass
    want = dict(density=0.8, size=0.25, window=0.3, overlap=0.6, start=0.7, speed=0.65, semis=5.0, freeze=1,
                seal=1, gather=1, spread=0.5)
    missing = [k for k, v in want.items() if k not in got or abs(got[k] - v) > 1e-5]
    check(not missing, "live: the state after the controls (every knob, latches, alt Start picked up)", missing)
    bad = [l for l in lines if "ERROR" in l and "not found" not in l and "not installed" not in l]
    check(not bad, "live: no sclang errors (the missing Windows plugin aside)", bad[:3])


def main():
    work = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else tempfile.mkdtemp(prefix="sc_spectral_")
    os.makedirs(work, exist_ok=True)
    print("work dir:", work)
    scd = os.path.join(work, "logic.scd")
    conf = os.path.join(work, "sclang_conf.yaml")
    with open(scd, "w") as f:
        f.write(LOGIC % {"patch": PATCH.replace("\\", "/"), "dir": work.replace("\\", "/")})
    with open(conf, "w") as f:
        f.write(st.CONF % st.CLASSES.replace("\\", "/"))
    env = dict(os.environ, PATH=st.SC_DIR + os.pathsep + os.environ.get("PATH", ""))
    r = subprocess.run([st.SCLANG, "-l", conf, scd], cwd=st.SC_DIR, env=env, capture_output=True, text=True,
                       timeout=120, errors="replace")
    out = r.stdout + r.stderr
    for l in out.splitlines():
        if l.startswith("SPECT ok") or l.startswith("SPECT FAIL"):
            what, _, val = l[10:].partition(" | ")
            check(l.startswith("SPECT ok"), "logic: " + what.strip(), val[:60])
    done = any(l.startswith("SPECT DONE") for l in out.splitlines())
    errs = [l for l in out.splitlines() if "ERROR" in l]
    check(done and not errs, "logic: the patch loads in sclang 3.10.4 without errors", errs[:2])
    if not done:
        print(out[-3000:])
        return 1
    if "--logic" not in sys.argv:
        calib(work)
        clicks(work)
        live_test(work)
    bad = results.count(False)
    print("%s: %d of %d failed" % ("FAILED" if bad else "PASSED", bad, len(results)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
