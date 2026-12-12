# crashwatch.py exercised under the module's own Python 2.7 (qemu-arm, from the SD image): tools/py2check.sh runs
# it as  python2.7 -B firmware/tests/py2_crashwatch.py <firmware/src/.../nebulae>  (-B: no .pyc in the source tree).
# Python 2 syntax on purpose; the desktop suite (test_firmware.py, Python 3) has the same checks and more.
import os, sys, time, shutil, tempfile, threading, subprocess
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
import crashwatch as cw

ok = [0, 0]


def check(name, cond, detail=""):
    ok[0 if cond else 1] += 1
    print "  %s %s %s" % ("PASS" if cond else "FAIL", name, detail)


d = tempfile.mkdtemp()
ses = os.path.join(d, "ses")
stick = os.path.join(d, "stick")
os.mkdir(stick)

# session
check("first start", cw.app_start(ses) is None)
cw.set_state("loading", "csound", "user", "020_somnus", path=ses)
cw.set_state("running", "csound", "user", "020_somnus", path=ses)
prev = cw.app_start(ses)
check("crash seen", prev is not None and prev["instr"] == "020_somnus" and prev["state"] == "running", repr(prev))
cw.set_state("exit", path=ses)
check("clean exit", cw.app_start(ses) is None)
check("died while starting", cw.doing(cw.app_start(ses)) == "starting up")

# report with the real runner (journalctl/dmesg may be missing here: their error text lands in the report)
text = cw.crash_report(prev)
check("crash report", "CRASH: the app died while running user/020_somnus (csound)" in text, text.splitlines()[2])
check("run captures output", cw.run("echo hello").strip() == "hello")
check("run times out", "" == cw.run("sleep 5", secs=1).strip())
check("write_report", cw.write_report(text, None, None, stick) and "020_somnus" in open(os.path.join(stick, cw.REPORT_NAME)).read())
check("not a mount: refused", not cw.write_report("x", None, None, "/mnt/memory") or os.path.ismount("/mnt/memory"))


# watchdog logic with a fake clock
class Clock(object):
    t = 1000.0

    def __call__(self):
        return self.t
clk, reports, exits = Clock(), [], []
w = cw.Watchdog(report=reports.append, exit=exits.append, clock=clk, runner=lambda c: "", session=ses)
pos = [0]
w.arm("csound", "user", "007_morph", progress=lambda: pos[0])
for i in range(30):
    clk.t += 2.0
    pos[0] += 96000
    w.beat()
    assert w.check() is None
clk.t += 11.0
reason = w.check()
check("loop stall", reason is not None and "control loop stopped" in reason, reason)
w.fire(reason)
check("fired", exits == [cw.EXIT_CODE] and "FREEZE: user/007_morph (csound)" in reports[0])
check("report has threads + stacks", "--- threads" in reports[0] and "MainThread" in reports[0])
print "\n".join("    | " + l for l in reports[0].splitlines()[3:12])
check("session marked", cw.read_session(ses)["state"] == "watchdog")

# real thread, real clock
done = threading.Event()
rep2 = []
w2 = cw.Watchdog(report=rep2.append, exit=lambda c: done.set(), stall_s=0.5, period=0.1, runner=lambda c: "",
                 session=ses, heartbeat=os.path.join(d, "hb"))
w2.arm("puredata", "puredata", "03_gloop")
t0 = time.time()
w2.start()
while time.time() - t0 < 0.4:
    w2.beat()
    time.sleep(0.05)
check("heartbeat touched", os.path.isfile(os.path.join(d, "hb")))
fired = done.wait(10.0)
check("thread fires after the loop stops", fired and "crashwatch" in rep2[0], "%.2f s" % (time.time() - t0))

# backstop when the report hangs
ex3, gate = [], threading.Event()
cw.REPORT_TIMEOUT_S = 0.3
w3 = cw.Watchdog(report=lambda t: gate.wait(5.0), exit=ex3.append, runner=lambda c: "", session=ses)
th = threading.Thread(target=w3.fire, args=("test",))
th.daemon = True
th.start()
time.sleep(1.0)
check("backstop exit", ex3 == [cw.EXIT_CODE])
gate.set()

# the last resort, started from Python 2 against a dummy app (sleep)
dummy = subprocess.Popen(["sleep", "300"])
cw.set_state("running", "csound", "user", "007_morph", path=ses)
p = cw.start_last_resort(dummy.pid, os.path.join(d, "lr.sh"), os.path.join(d, "hb2"), ses, 1, stick, False)
t0 = time.time()
rc = dummy.wait()
p.wait()
crash = open(os.path.join(stick, cw.REPORT_NAME)).read()
check("last resort kills", rc == -9, "rc %s after %.1f s" % (rc, time.time() - t0))
check("last resort report", "FREEZE (last resort)" in crash and "instr=007_morph" in crash)
check("last resort log line", "killed by the last resort" in open(os.path.join(stick, "neb_log.txt")).read())
check("session marked by sh", cw.read_session(ses)["state"] == "watchdog")

shutil.rmtree(d)
print "%d passed, %d failed (Python %s)" % (ok[0], ok[1], sys.version.split()[0])
sys.exit(1 if ok[1] else 0)
