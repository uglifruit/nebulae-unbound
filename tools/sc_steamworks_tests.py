#!/usr/bin/env python3
"""Tests of sc/24_sc_steamworks.scd in SuperCollider 3.10.4 + sc3-plugins (the module's versions) on the PC.

  python tools/sc_steamworks_tests.py [syntax logic nrt machines buttons]

  syntax    sclang compiles the file
  logic     in sclang (no server): the gearbox (every ratio a multiple of 1/4 that keeps its pattern in step with
            the shaft's wrap), the patterns (16 values, the first L used, never empty, deterministic per seed, a new
            seed changes them, tick-tock alternates, an even spread has its count), the machines (ten stations of
            known parts each), the speed map, the parts' modes (inside their bands, below Nyquist)
  nrt       the engine on its own: every part sounds and is gone within 0.2 s; stopped = silent; running = sound
            with no pitch; the brake stops it; Reset slams; friction on Blend, steam on Source, both silent when off;
            Pitch scales the parts (brighter smaller), Window's iron is darker than steel, wear rattles, Size's tail
  machines  each of the six machines whole at noon, every station engaged: a sensible level, no pitch, bounded;
            all within ~10 dB of each other; fewer stations at low Density
  buttons   live, driven by the firmware's OSC sender (muted): File tap through all six machines, held = the
            previous one, Record = new patterns, Freeze = brake, Reset, Source = steam, the gearbox, the CPU
Renders and logs go to firmware/dist/sc_steamworks/.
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
import scsender             # noqa: E402

PATCH = os.path.join(ROOT, "sc", "24_sc_steamworks.scd").replace("\\", "/")
OUT = os.path.join(ROOT, "firmware", "dist", "sc_steamworks").replace("\\", "/")
SR = 48000
FAILS = []
NAMES = ["clockwork", "steam engine", "trip hammer", "loom", "difference engine", "automaton"]


def check(ok, msg):
    print(("  ok   " if ok else "  FAIL ") + msg)
    if not ok:
        FAILS.append(msg)


def sc_syntax():
    print("[syntax]")
    q = PATCH
    path = f"{OUT}/syntax.scd"
    os.makedirs(OUT, exist_ok=True)
    res = f"{OUT}/syntax.result"
    if os.path.exists(res):
        os.remove(res)
    open(path, "w").write('File.use("%s", "w", { |f| f.write(if(File.readAllString("%s").compile.isNil, { "BAD" }, { "OK" })) }); 0.exit;\n' % (res, q))
    sctest.sclang(path, 90)
    check(os.path.exists(res) and open(res).read() == "OK", "sclang compiles 24_sc_steamworks.scd")


LOGIC = r"""
~nrtTest = true;
thisProcess.interpreter.executeFile("%(patch)s");
~progress = "%(progress)s";
~fail = { |e| File.use(~progress, "a", { |f| f.write("SWTEST FAIL error: " ++ e.errorString ++ "
") }); 0.exit };
~say = { |ok, msg| var ln = (if(ok, { "SWTEST ok   " }, { "SWTEST FAIL " })) ++ msg;
	ln.postln; File.use(~progress, "a", { |f| f.write(ln ++ "
") }) };
{
	var bad = List.new, pats, a, b, k;
	// the gearbox
	~swMachines.do { |m, mi| m[\st].do { |st, i| 3.do { |g| var n = ~swGearN.(st[3], i, g);
		if(((n * 4) != (n * 4).round) or: { n < 0.25 } or: { ((n * ~swTurns) % st[4]) != 0 }, { bad.add([m[\name], i, g, n]) }) } } };
	~say.(bad.isEmpty, "the gearbox: every ratio a multiple of 1/4, at least 1/4, in step with the shaft's wrap " ++ bad.asArray.keep(3));
	~say.((~swGearN.(6, 1, 0) == 8) and: { ~swGearN.(3, 2, 0) == 4 } and: { ~swGearN.(8, 0, 2) == 12 }, "gears: even rounds to powers of two, odd multiplies");
	// the patterns
	bad = List.new;
	~swMachines.do { |m| m[\st].do { |st, i| [1, 2, 7].do { |seed| var p = ~swPattern.(st, seed, i), nl = st[4];
		if((p.size != 16) or: { p.keep(nl).every { |x| x == 0 } } or: { p.drop(nl).any { |x| x != 0 } } or: { p.any { |x| x.abs > 1.0001 } },
			{ bad.add([m[\name], i, seed]) }) } } };
	~say.(bad.isEmpty, "patterns: 16 values, the first L used, never empty, within +-1 " ++ bad.asArray.keep(3));
	a = ~swMasks.(~swMachines[0], 3); b = ~swMasks.(~swMachines[0], 3);
	~say.(a == b, "patterns: the same seed, the same patterns");
	k = 0; ~swMachines.do { |m| if(~swMasks.(m, 1) != ~swMasks.(m, 2), { k = k + 1 }) };
	~say.(k == ~swMachines.size, "patterns: a new seed (Record) changes every machine's (" ++ k ++ " of " ++ ~swMachines.size ++ ")");
	a = ~swPattern.(~swMachines[0][\st][0], 1, 0).keep(2);
	~say.((a[0] > 0) and: { a[1] < 0 }, "tick-tock: A then B " ++ a);
	a = ~swPattern.([\lever, nil, nil, 1, 8, \eu, 3, 1, 0, 0, 1, 0, 0], 5, 3).keep(8);
	~say.(a.count { |x| x > 0 } == 3, "an even spread of 3 over 8 has 3 hits " ++ a.round(0.01));
	// the machines
	bad = List.new;
	~swMachines.do { |m| if(m[\st].size != 10, { bad.add(m[\name]) });
		m[\st].do { |st| [st[0], st[1] ? st[0], st[2] ? st[0]].do { |p| if(~swPartIx[p].isNil, { bad.add(p) }) } } };
	~say.(bad.isEmpty and: { ~swMachines.size == 6 }, "six machines of ten stations, every part known " ++ bad.asArray);
	~say.((~swSpeed.(0) == 0) and: { (~swSpeed.(0.5) - 0.47).abs < 0.01 } and: { ~swSpeed.(1) > ~swSpeed.(0.7) } and: { ~swSpeed.(0.03) > 0 },
		"speed: stopped at 0, ~0.47 turns a second at noon, rising (" ++ [~swSpeed.(0.03), ~swSpeed.(0.5), ~swSpeed.(1)].round(0.01) ++ ")");
	~say.((~swScale.(0.6) == 1) and: { (~swScale.(0.8) - 2).abs < 1e-6 }, "Pitch: the click = as built, 1V/oct = twice the rate");
	~say.((~swCount.(0) == 2) and: { ~swCount.(1) == 10 }, "Density: 2 to 10 stations");
	bad = List.new;
	~swParts.do { |pt, p| ~swVars.do { |v| var sp = ~swHitSpec.(p, v);
		if(sp[0].keep(12).any { |f| (f < (pt[1][0] * 0.999)) or: { f > (pt[1][1] * 1.001) } } or: { sp[0].any { |f| f > 21000 } }
			or: { sp[1].any { |d| d <= 0 } } or: { sp[4][0] <= 0 } or: { sp[4].count { |x| x > 0 } != pt[8] }, { bad.add([pt[0], v]) }) } };
	~say.(bad.isEmpty, "parts: every variant's modes inside its bands, below Nyquist, its impacts " ++ bad.asArray.keep(3));
	"SWTEST done".postln; File.use(~progress, "a", { |f| f.write("SWTEST done
") });
	0.exit;
}.try(~fail);
"""


def sc_logic():
    print("[logic]")
    os.makedirs(OUT, exist_ok=True)
    path = f"{OUT}/logic.scd"
    prog = f"{OUT}/logic.progress"
    if os.path.exists(prog):
        os.remove(prog)
    open(path, "w").write(LOGIC.replace("%(patch)s", PATCH).replace("%(progress)s", prog))
    code, out = sctest.sclang(path, 120)
    if "SWTEST done" not in out and os.path.exists(prog):     # sclang killed on exit: its output lost, the file kept
        out = open(prog).read() + out
    open(f"{OUT}/logic.log", "w").write(out)
    for ln in out.splitlines():
        if ln.startswith("SWTEST ok") or ln.startswith("SWTEST FAIL"):
            check(ln.startswith("SWTEST ok"), ln[12:])
    errs = [ln for ln in out.splitlines() if "ERROR" in ln]
    check("SWTEST done" in out and not errs, f"logic script ran to the end ({errs[:2]})")
    if errs or "SWTEST done" not in out:
        print(out[-2500:])


# ---- NRT renders -----------------------------------------------------------------------------------------------------
NRT = r"""
~nrtTest = true;
thisProcess.interpreter.executeFile("%(patch)s");
~rows = ~neb.defs.collect { |d| [0.0, ['/d_recv', d.asBytes]] };
~add = { |t, msg| ~rows = ~rows.add([t, msg.asOSCArgArray]) };
~sr = 48000; ~nP = ~swParts.size; ~slot = ~swSlot.(~sr); ~len = ~swLen.(~sr);
~add.(0.0, [\b_alloc, 10, ~slot * ~swVars * ~nP]);
~add.(0.0, [\b_alloc, 11, 160]);
~nP.do { |p| ~add.(0.0, [\b_alloc, 100 + p, ~slot * ~swVars]) };
~nP.do { |p| ~swHitMsgs.(p, 100 + p, ~sr).do { |m| ~rows = ~rows.add([0.001, m]) } };
~nP.do { |p| ~add.(0.2, [\b_gen, 100 + p, \normalize, 0.9]) };
~nP.do { |p| ~add.(0.21, [\b_gen, 10, \copy, p * ~swVars * ~slot, 100 + p, 0, ~swVars * ~slot]) };
// the engine at t (node id), for machine mach in gear g with seed, then any args
~engine = { |id, t, mach = 0, g = 1, seed = 1, args| var m = ~swMachines[mach];
	~add.(t - 0.005, [\b_setn, 11, 0, 160] ++ ~swMasks.(m, seed));
	~add.(t, [\s_new, \sw_engine, id, 1, 0, \buf, 10, \mbuf, 11, \slot, ~slot, \len, ~len, \nvar, ~swVars,
		\scrape, m[\scrape], \chuff, m[\chuff], \grind, m[\grind], \scrF, m[\scrF], \level, m[\level]] ++ ~swArrays.(m, g) ++ (args ? [])) };
%(events)s
~rows = ~rows.add([%(dur)s, [\c_set, 0, 0]]);
~score = Score(~rows);
~score.sort;
~opts = ServerOptions.new.numOutputBusChannels_(2).numInputBusChannels_(2).memSize_(65536).maxNodes_(4096);
~score.recordNRT(outputFilePath: "%(wav)s", inputFilePath: "%(inp)s", sampleRate: 48000, headerFormat: "WAV",
	sampleFormat: "float", options: ~opts, duration: %(dur)s, action: { "SCNRT done".postln; 0.exit });
SystemClock.sched(170, { "SCNRT timeout".postln; 1.exit; nil });
"""


def render(name, events, dur):
    os.makedirs(OUT, exist_ok=True)
    inp = OUT + "/in_silent.wav"
    if not os.path.exists(inp):
        sil = np.zeros(2 * SR, dtype=np.float32)
        N.write_wav(inp, [sil, sil])
    wav = f"{OUT}/{name}.wav"
    if os.path.exists(wav):
        os.remove(wav)
    scd = (NRT.replace("%(patch)s", PATCH).replace("%(events)s", events).replace("%(dur)s", repr(float(dur)))
           .replace("%(wav)s", wav).replace("%(inp)s", inp))
    path = f"{OUT}/{name}.scd"
    open(path, "w").write(scd)
    code, log = sctest.sclang(path, 200)
    if not os.path.exists(wav) and "TIMEOUT" in log:
        code, log = sctest.sclang(path, 200)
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


def rms(x, t0=0, t1=None):
    s = x[int(t0 * SR):] if t1 is None else seg(x, t0, t1)
    return float(np.sqrt(np.mean(s ** 2))) if len(s) else 0.0


def centroid(x, t0, t1):
    s = seg(x, t0, t1)
    if s.ndim > 1:
        s = s.mean(axis=1)
    sp = np.abs(np.fft.rfft(s * np.hanning(len(s))))
    f = np.fft.rfftfreq(len(s), 1 / SR)
    return float((sp * f).sum() / max(sp.sum(), 1e-12))


def peakiness(x, t0, t1):
    """How far the sharpest 20 Hz slice (0.1-10 kHz) stands above its neighbourhood (the slices within -20 % / +25 %):
    a tone, a chime or a ringing resonance stands many times over; struck metal and noise stay near 1-2."""
    s = seg(x, t0, t1)
    if s.ndim > 1:
        s = s.mean(axis=1)
    sp = np.abs(np.fft.rfft(s * np.hanning(len(s)))) ** 2
    f = np.fft.rfftfreq(len(s), 1 / SR)
    band = (f > 100) & (f < 10000)
    idx = np.arange(0, band.sum(), int(20 / (f[1] - f[0])) or 1)
    sl, fl = np.add.reduceat(sp[band], idx), f[band][idx]
    r = [sl[i] / max(sl[(fl > fl[i] * 0.8) & (fl < fl[i] * 1.25)].mean(), 1e-30) for i in range(len(sl))]
    return float(max(r))


def loudness(x, t0, t1):
    """The 99th percentile of 10 ms frames' rms (fair to sparse clicks)."""
    s = seg(x, t0, t1)
    fr = np.sqrt((s[:len(s) // 480 * 480].reshape(-1, 480, s.shape[1]) ** 2).mean(axis=(1, 2)))
    return float(np.percentile(fr, 99))


def onsets(x, t0, t1, ratio=4.0):
    """Hits: 2 ms frames whose energy jumps ratio x over the previous 10 ms' mean."""
    s = seg(x, t0, t1)
    if s.ndim > 1:
        s = s.mean(axis=1)
    e = (s[:len(s) // 96 * 96].reshape(-1, 96) ** 2).mean(axis=1)
    n, last = 0, -99
    for i in range(5, len(e)):
        if e[i] > ratio * (e[i - 5:i].mean() + 1e-9) and e[i] > 1e-7 and i - last > 3:
            n += 1
            last = i
    return n


def sane(x, name):
    ok = np.all(np.isfinite(x)) and float(np.max(np.abs(x))) <= 1.0
    check(ok, f"{name}: finite and within full scale (peak {float(np.max(np.abs(x))):.3f})")
    return ok


def sc_nrt():
    print("[nrt]")
    # every part, one at a time (no stations, no friction, dry)
    parts = r"""
~engine.(1000, 0.25, 0, 1, 1, [\non, 0, \blend, 0, \size, 0, \overlap, 0, \rt, 0]);
~swParts.do { |p, i| ~add.(0.5 + (i * 0.4), [\n_set, 1000, \onePart, i, \oneRate, 1, \t_one, 1]) };
"""
    x = render("parts", parts, 0.5 + 12 * 0.4 + 0.3)
    m = x.mean(axis=1)
    hits = [rms(m, 0.5 + i * 0.4, 0.5 + i * 0.4 + 0.1) for i in range(12)]
    tails = [rms(m, 0.5 + i * 0.4 + 0.2, 0.5 + i * 0.4 + 0.38) for i in range(12)]
    check(rms(m, 0.26, 0.49) < 1e-5 and all(h > 2e-3 for h in hits), "every part sounds, silent before (" + ", ".join(f"{h:.3f}" for h in hits) + ")")
    check(all(t < 0.03 * h for t, h in zip(tails, hits)), "nothing rings: every part gone within 0.2 s ("
          + ", ".join(f"{t / h * 100:.1f}%" for t, h in zip(tails, hits)) + ")")
    cs = [centroid(m, 0.5 + i * 0.4, 0.5 + i * 0.4 + 0.1) for i in range(12)]
    print("  info centroids: " + ", ".join(f"{n} {c:.0f}" for n, c in zip(
        ["tick", "tock", "tooth", "pawl", "clunk", "lever", "thud", "hammer", "chain", "tappet", "latch", "bolt"], cs)))
    check(cs[3] > cs[2] > cs[6] and cs[0] > cs[4], "the parts' characters: pawl brighter than tooth than thud; tick brighter than clunk")
    sane(x, "parts")
    # running, stopped, the brake, Reset
    run = r"""
~engine.(1000, 0.25, 0, 1, 1, [\non, 10, \blend, 0, \size, 0, \overlap, 0, \rt, 0]);
~add.(1.0, [\n_set, 1000, \rt, 0.47]);
~add.(6.0, [\n_set, 1000, \run, 0]);
~add.(7.5, [\n_set, 1000, \t_reset, 1]);
"""
    x = render("run", run, 8.0)
    m = x.mean(axis=1)
    still, going, braked = rms(m, 0.3, 0.95), rms(m, 3.0, 6.0), rms(m, 6.8, 7.45)
    check(still < 1e-5 and going > 5e-3, f"stopped = silent ({still:.6f}); running = sound ({going:.4f})")
    pk = peakiness(m, 3.0, 6.0)
    check(pk < 4, f"running: no pitch (the sharpest peak stands {pk:.1f}x over its neighbours; a tone, 10x and more)")
    n1 = onsets(x, 3.0, 6.0)
    check(n1 > 3 * 5, f"running at noon: busy ({n1 / 3:.1f} hits a second heard)")
    check(braked < 0.05 * going, f"the brake stops it within ~0.8 s ({braked:.5f} vs {going:.4f})")
    check(rms(m, 7.5, 7.6) > 10 * braked, f"Reset slams (the clutch: {rms(m, 7.5, 7.6):.4f})")
    sane(x, "run")
    # speed: twice the speed, about twice the hits
    fast = r"""
~engine.(1000, 0.25, 0, 1, 1, [\non, 1, \blend, 0, \size, 0, \overlap, 0, \rt, 0.25]);
~add.(4.0, [\n_set, 1000, \rt, 0.5]);
"""
    x = render("speed", fast, 8.0)
    a, b = onsets(x, 1.5, 4.0, 3.0) / 2.5, onsets(x, 5.5, 8.0, 3.0) / 2.5
    check(1.7 < b / max(a, 0.1) < 2.3, f"Speed: twice the speed, twice the escapement's beats ({a:.1f} -> {b:.1f} a second; "
          f"8 a turn at 0.25 and 0.5 turns a second = 2 and 4)")
    # friction, steam (no stations)
    fric = r"""
~engine.(1000, 0.25, 1, 1, 1, [\non, 0, \blend, 0, \size, 0, \overlap, 0, \rt, 0.47, \steam, 0]);
~add.(3.0, [\n_set, 1000, \blend, 1]);
~add.(5.5, [\n_set, 1000, \blend, 0, \steam, 1]);
~add.(8.0, [\n_set, 1000, \steam, 0]);
"""
    x = render("friction", fric, 10.0)
    m = x.mean(axis=1)
    f0, f1, st, off = rms(m, 2.0, 2.9), rms(m, 3.5, 5.4), rms(m, 6.5, 7.9), rms(m, 9.3, 9.9)
    check(f0 < 2e-3 and f1 > 10 * max(f0, 1e-5), f"Blend: oiled = quiet ({f0:.5f}); full = scraping and grinding ({f1:.4f})")
    check(st > 10 * max(f0, 1e-5) and off < 0.1 * st, f"Source: steam ({st:.4f}), gone when closed ({off:.5f})")
    check(peakiness(m, 3.5, 5.4) < 4, f"the scrape is not a tone (its sharpest peak {peakiness(m, 3.5, 5.4):.1f}x)")
    sane(x, "friction")
    # Pitch (the parts' size), Window (metal), wear, the housing
    tone = r"""
~engine.(1000, 0.25, 0, 1, 1, [\non, 0, \blend, 0, \size, 0, \overlap, 0, \rt, 0]);
~add.(0.3, [\n_set, 1000, \pscale, 0.5]); ~add.(0.5, [\n_set, 1000, \onePart, 2, \t_one, 1]);
~add.(0.8, [\n_set, 1000, \pscale, 2]); ~add.(1.0, [\n_set, 1000, \onePart, 2, \t_one, 1]);
~add.(1.2, [\n_set, 1000, \pscale, 1, \window, 0.5]); ~add.(1.5, [\n_set, 1000, \onePart, 4, \t_one, 1]);
~add.(1.7, [\n_set, 1000, \window, 1]); ~add.(2.0, [\n_set, 1000, \onePart, 4, \t_one, 1]);
~add.(2.2, [\n_set, 1000, \window, 0.4, \size, 1]); ~add.(2.5, [\n_set, 1000, \onePart, 7, \t_one, 1]);
~add.(3.2, [\n_set, 1000, \size, 0]); ~add.(3.5, [\n_set, 1000, \onePart, 7, \t_one, 1]);
"""
    x = render("tone", tone, 4.5)
    m = x.mean(axis=1)
    big, small = centroid(m, 0.5, 0.6), centroid(m, 1.0, 1.1)
    check(small > 1.5 * big, f"Pitch: smaller parts are brighter ({big:.0f} -> {small:.0f} Hz)")
    steel, iron = centroid(m, 1.5, 1.6), centroid(m, 2.0, 2.1)
    check(iron < 0.8 * steel, f"Window: cast iron darker than steel ({steel:.0f} -> {iron:.0f} Hz)")
    hall, dry = rms(m, 2.8, 3.3), rms(m, 3.8, 4.3)
    check(hall > 5 * max(dry, 1e-6), f"Size: the engine house's tail ({hall:.4f} vs dry {dry:.5f})")
    sane(x, "tone")
    wear = r"""
~engine.(1000, 0.25, 0, 1, 1, [\non, 0, \blend, 0, \size, 0, \overlap, 0, \rt, 0.47]);
~add.(3.0, [\n_set, 1000, \overlap, 1]);
"""
    x = render("wear", wear, 6.0)
    w0, w1 = rms(x, 1.5, 2.9), rms(x, 3.5, 6.0)
    check(w0 < 1e-4 and w1 > 1e-3, f"Overlap: worn = loose bolts rattling ({w0:.6f} -> {w1:.4f})")


# ---- whole machines --------------------------------------------------------------------------------------------------
def sc_machines():
    print("[machines]")
    lv = {}
    for mi, nm in enumerate(NAMES):
        ev = (f"~engine.(1000, 0.25, {mi}, 1, 1, [\\non, 10, \\blend, 0.3, \\size, 0.25, \\overlap, 0.15, \\window, 0.4, \\rt, 0.47]);\n"
              "~add.(6.0, [\\n_set, 1000, \\non, 2]);\n")
        x = render("full_" + nm.replace(" ", "_"), ev, 10.0)
        r = loudness(x, 2.5, 6.0)
        lv[nm] = r
        check(0.08 < r < 0.6, f"{nm}: plays at a sensible level (loudness {r:.4f}, rms {rms(x, 2.5, 6.0):.4f})")
        pk = peakiness(x, 2.5, 6.0)
        check(pk < 4, f"{nm}: no pitch (the sharpest peak {pk:.1f}x its neighbours)")
        a, b = rms(x, 2.5, 6.0), rms(x, 7.0, 10.0)
        check(b < 0.93 * a, f"{nm}: Density down = fewer mechanisms, quieter (rms {a:.4f} -> {b:.4f})")
        sane(x, "full_" + nm)
    v = list(lv.values())
    check(max(v) / min(v) < 3, "the six machines within ~10 dB of each other: " + ", ".join(f"{n} {r:.3f}" for n, r in lv.items()))


# ---- live: the firmware's OSC sender -> sclang -> scsynth (muted) ----------------------------------------------------
WRAP = r"""(
Server.local.options.numInputBusChannels = 2;
Server.local.options.numOutputBusChannels = 2;
Server.local.options.maxLogins = 4;
Server.local.options.memSize = 16 * 8192;
s = Server.default;
s.volume.mute;                                      // silent on the PC's speakers (the owner, 2026-12-27)
("NEBTEST port " ++ thisProcess.openUDPPort(3000)).postln;
OSCdef(\nebtest_cpu, { ("NEBTEST cpu " ++ s.avgCPU.round(0.1) ++ " peak " ++ s.peakCPU.round(0.1)).postln }, '/nebtest/cpu', recvPort: 3000);
OSCdef(\nebtest_state, { ("NEBTEST state " ++ ~sw[\mach] ++ " " ++ ~sw[\gear] ++ " " ++ ~sw[\seed]).postln }, '/nebtest/state', recvPort: 3000);
"%s".load;
)
"""


def sc_buttons():
    print("[buttons]")
    fd, w = tempfile.mkstemp(suffix=".scd")
    with os.fdopen(fd, "w") as f:
        f.write(WRAP % PATCH)
    env = dict(os.environ, PATH=sctest.SC_DIR + os.pathsep + os.environ.get("PATH", ""))
    p = subprocess.Popen([sctest.SCLANG, w], cwd=sctest.SC_DIR, env=env, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, errors="replace")
    lines = []
    th = threading.Thread(target=lambda: [lines.append(ln.rstrip()) for ln in p.stdout], daemon=True)
    th.start()
    end = time.time() + 180
    t_start = time.time()
    while time.time() < end and not any("24_sc_steamworks running" in ln for ln in lines):
        time.sleep(0.1)
    sock = scsender.ScSend()

    def send(name, v):
        sock.sock.sendto(scsender.osc_message("/neb/" + name, v), (sock.host, sock.sport))

    def ctl(name, v=0):
        sock.sock.sendto(scsender.osc_message("/nebtest/" + name, v), ("127.0.0.1", 3000))

    def tap(name, hold=0.15, after=0.4):
        send(name, 1)
        time.sleep(hold)
        send(name, 0)
        time.sleep(after)
    try:
        for n, v in [("record", 0), ("source", 0), ("freeze", 0), ("filestate", 0), ("speed", 0.5), ("start", 0.5),
                     ("size", 0.25), ("density", 0.6), ("blend", 0.3), ("overlap", 0.15), ("window", 0.4), ("pitch", 0.6)]:
            send(n, v)
        time.sleep(1.3)
        send("record", 1)                       # new patterns
        time.sleep(0.4)
        send("freeze", 1)
        time.sleep(1.0)
        send("freeze", 0)
        time.sleep(0.5)
        tap("reset")
        for _ in range(6):                      # every machine, back to the first
            tap("filestate", 0.15, 0.8)
        tap("filestate", 1.4, 0.5)              # held: the previous one
        send("source", 1)
        time.sleep(0.6)
        send("source", 0)
        time.sleep(0.3)
        send("start", 0.1)                      # gear 1
        time.sleep(0.3)
        send("start", 0.9)                      # gear 3
        time.sleep(0.3)
        send("start_alt", 1)                    # cam slip
        for n, v in [("density", 1.0), ("overlap", 0.6), ("blend", 0.8), ("speed", 0.8), ("size", 0.8)]:
            send(n, v)
        send("source", 1)
        time.sleep(4.0)
        ctl("cpu")
        time.sleep(0.3)
        ctl("state")
        time.sleep(0.3)
    finally:
        sock.close()
        p.kill()
        subprocess.run(["taskkill", "/F", "/IM", "scsynth.exe"], capture_output=True)
        th.join(2)
        os.remove(w)
        os.makedirs(OUT, exist_ok=True)
        open(OUT + "/buttons.log", "w").write("\n".join(lines))
    errs = [ln for ln in lines if "ERROR" in ln or "FAILURE" in ln]
    check(not errs, f"no sclang errors ({errs[:2]})")
    ev = [ln for ln in lines if ln.startswith("sc_steamworks ")]
    want = (["sc_steamworks machine 1 clockwork", "sc_steamworks new patterns 2", "sc_steamworks brake on",
             "sc_steamworks brake off", "sc_steamworks reset"]
            + [f"sc_steamworks machine {i % 6 + 1} {NAMES[i % 6]}" for i in range(1, 7)]
            + ["sc_steamworks machine 6 automaton", "sc_steamworks steam on", "sc_steamworks steam off",
               "sc_steamworks gear 1", "sc_steamworks gear 3", "sc_steamworks steam on"])
    check(ev == want, "Record = new patterns, Freeze = brake, Reset, File tap through all six machines, held = the "
                      "previous one, Source = steam, Start = gears:\n       %s" % ev)
    cpu = [ln for ln in lines if ln.startswith("NEBTEST cpu")]
    print("  info " + (cpu[0] if cpu else "no CPU reading") + " (scsynth on the PC, %; everything engaged, worn, steam)")
    run_at = [ln for ln in lines if "24_sc_steamworks running" in ln]
    check(bool(run_at), "starts (" + ("running" if run_at else "never said running") + ")")
    return lines


if __name__ == "__main__":
    want = sys.argv[1:] or ["syntax", "logic", "nrt", "machines", "buttons"]
    for w_ in want:
        globals()["sc_" + w_]()
    print(f"\n{len(FAILS)} failure(s)" + ("".join("\n  " + f for f in FAILS) if FAILS else ""))
    sys.exit(1 if FAILS else 0)
