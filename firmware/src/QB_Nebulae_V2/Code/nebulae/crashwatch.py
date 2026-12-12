# uf2_9: crash and freeze reports on the stick (neb_crash.txt). Python 2 and 3 compatible. Never raises.
#
# Crashes. The app keeps SESSION up to date (which instrument is loading or running). SESSION is in /run, which is
# RAM: it survives an app restart but not a power cycle. If an app start finds it still saying "loading" or
# "running", the previous app died in this boot (a crash; systemd restarted it), and that start writes a report: the
# instrument, the service journal (a Python traceback, Csound's last messages, how the process ended) and the
# kernel's last lines (a segfault names the library it happened in). The journal is in RAM too, so it is read
# straight away, before a power cycle loses it.
#
# Freezes. A watchdog thread watches the main loop (it beats every pass) and, for Csound, the engine's clock. If the
# loop stops for STALL_S (blocked somewhere), or the clock stops while the loop runs (the audio engine stuck), it
# writes a report (where every Python thread is, which threads are using the CPU, the journal) and exits the app, so
# systemd restarts it instead of the module staying frozen until a power cycle. No report after a freeze that needed
# a power cycle means the whole system stopped, not the app.
#
# Last resort. If the main thread hangs inside C code that holds Python's lock, the watchdog thread can't run either.
# So the thread also touches HEARTBEAT each second, and a small shell process (LAST_RESORT, started with the app)
# watches it: stale for LAST_RESORT_S, it writes what it can see (each thread's state and kernel stack) to the stick
# and kills the app.
#
# `crash_watch = 0` in neb_options.txt turns both off (nebulae.py checks it).
import os
import sys
import threading
import time
import traceback
import subprocess

SESSION = "/run/neb_session.txt"
STICK_DIR = "/mnt/memory"
REPORT_NAME = "neb_crash.txt"
REPORT_KEEP = 300000            # bytes of neb_crash.txt kept on the stick (the newest)
STALL_S = 10.0                  # the main loop's pass is ~5 ms: 10 s without one is a freeze
ENGINE_STALL_S = 60.0           # Csound's clock: a long i-time load (the factory looper reads every file's right
                                # channel at 1 s) stops it for seconds; a minute is stuck
HEARTBEAT = "/run/neb_heartbeat"
LAST_RESORT = "/run/neb_lastresort.sh"
LAST_RESORT_S = 30
EXIT_CODE = 70                  # any non-zero exit makes systemd restart the app (Restart=on-failure)
REPORT_TIMEOUT_S = 40.0         # the watchdog exits after this even if writing its report hangs

JOURNAL_CMD = "journalctl -u nebulae --no-pager -n 250 -o short-monotonic"
KERNEL_CMD = "dmesg | tail -n 40"


# ---- the session marker ---------------------------------------------------------------------------------------
def read_session(path=SESSION):
    d = {}
    try:
        with open(path, "r") as f:
            for line in f:
                if "=" in line:
                    k, v = line.rstrip("\n").split("=", 1)
                    d[k.strip()] = v.strip()
    except Exception:
        pass
    return d


def write_session(d, path=SESSION):
    try:
        tmp = path + ".new"
        with open(tmp, "w") as f:
            for k in sorted(d):
                f.write("%s=%s\n" % (k, d[k]))
        try:
            os.rename(tmp, path)            # (atomic on Linux; Python 2 has no os.replace)
        except OSError:
            os.remove(path)                 # (Windows, the desktop tests: rename does not overwrite)
            os.rename(tmp, path)
        return True
    except Exception:
        return False


def app_start(path=SESSION, clock=time.time):
    """Call once at app start. Returns the previous session (a dict) if that app died in this boot, else None."""
    prev = read_session(path)
    died = prev.get("state") in ("starting", "loading", "running")      # (starting: it died during its own start)
    count = 0
    try:
        count = int(prev.get("starts", "0"))
    except Exception:
        pass
    write_session({"state": "starting", "pid": str(os.getpid()), "app_since": "%.0f" % clock(),
                   "starts": str(count + 1)}, path)
    return prev if died else None


def set_state(state, engine="", bank="", instr="", path=SESSION, clock=time.time):
    """loading / running (with the instrument), exit, watchdog."""
    d = read_session(path)
    d["state"] = state
    if instr:
        d["engine"], d["bank"], d["instr"] = engine, bank, instr
        d["since"] = "%.0f" % clock()
    return write_session(d, path)


# ---- reports ----------------------------------------------------------------------------------------------------
def run(cmd, secs=10):
    """A shell command's output (stdout + stderr), cut off after `secs`; never raises."""
    try:
        p = subprocess.Popen("timeout %d %s" % (secs, cmd), shell=True, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT)
        out = p.communicate()[0]
        if not isinstance(out, str):
            out = out.decode("utf-8", "replace")
        return out
    except Exception as e:
        return "(%s failed: %s)\n" % (cmd, e)


def stamp(clock=time.time):
    try:
        return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(clock()))
    except Exception:
        return "?"


def doing(s):
    return {"starting": "starting up", "loading": "loading"}.get(s.get("state"), "running")


def describe_session(s, clock=time.time):
    what = "%s/%s (%s)" % (s.get("bank", "?"), s.get("instr", "?"), s.get("engine", "?"))
    try:
        ran = "%.0f s" % (clock() - float(s.get("since")))
    except Exception:
        ran = "?"
    return what, ran


def crash_report(prev, clock=time.time, runner=run):
    what, ran = describe_session(prev, clock)
    lines = ["", "=" * 78,
             "%s  CRASH: the app died while %s %s (%s since then); systemd restarted it" % (
                 stamp(clock), doing(prev), what, ran),
             "previous session: %s" % ", ".join("%s=%s" % kv for kv in sorted(prev.items())),
             "", "--- service journal (the end of the previous run is just before this start)",
             runner(JOURNAL_CMD), "--- kernel (a segfault line names the process and library)", runner(KERNEL_CMD),
             "--- uptime / memory", runner("uptime"), runner("free -m")]
    return "\n".join(lines)


def write_report(text, mount=None, unmount=None, stick_dir=STICK_DIR, name=REPORT_NAME, keep=REPORT_KEEP):
    """Append to the stick's neb_crash.txt (newest `keep` bytes kept). mount/unmount: the logger's. True if written."""
    ok = False
    try:
        if mount is not None:
            mount()
        path = os.path.join(stick_dir, name)
        # (/mnt/memory is an empty folder on the card when no stick is mounted: write only to the stick itself)
        if os.path.isdir(stick_dir) and (stick_dir != STICK_DIR or os.path.ismount(stick_dir)):
            old = ""
            if os.path.isfile(path):
                with open(path, "r") as f:
                    old = f.read()
            data = old + text + "\n"
            if len(data) > keep:
                data = data[-keep:]
                cut = data.find("\n" + "=" * 78)
                if cut > 0:
                    data = data[cut:]
            with open(path, "w") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            ok = True
    except Exception:
        ok = False
    try:
        if unmount is not None:
            unmount()
    except Exception:
        pass
    return ok


def thread_cpu(task_dir="/proc/self/task", gap=0.5, sleep=time.sleep):
    """Each thread's name, state and CPU ticks used over `gap` seconds (a spinning thread uses ~gap*100)."""
    def snap():
        out = {}
        try:
            for tid in os.listdir(task_dir):
                try:
                    with open(os.path.join(task_dir, tid, "stat"), "r") as f:
                        st = f.read()
                    comm = st[st.index("(") + 1:st.rindex(")")]
                    rest = st[st.rindex(")") + 2:].split()
                    out[tid] = (comm, rest[0], int(rest[11]) + int(rest[12]))
                except Exception:
                    pass
        except Exception:
            pass
        return out
    a = snap()
    sleep(gap)
    b = snap()
    rows = []
    for tid in sorted(b, key=lambda t: int(t) if t.isdigit() else 0):
        comm, state, ticks = b[tid]
        used = ticks - a.get(tid, (comm, state, ticks))[2]
        wchan = ""
        try:
            with open(os.path.join(task_dir, tid, "wchan"), "r") as f:
                wchan = f.read().strip()
        except Exception:
            pass
        rows.append("  tid %s %-16s state %s cpu %3d ticks in %.1f s%s %s" % (
            tid, comm, state, used, gap, " <- BUSY" if used >= gap * 60 else "", wchan))
    return "\n".join(rows)


def python_stacks():
    names = {}
    try:
        for t in threading.enumerate():
            names[t.ident] = t.name
    except Exception:
        pass
    out = []
    try:
        for ident, frame in sys._current_frames().items():
            out.append("  thread %s (%s):" % (ident, names.get(ident, "?")))
            out.append("".join("    " + l for l in traceback.format_stack(frame)).rstrip())
    except Exception as e:
        out.append("  (no stacks: %s)" % e)
    return "\n".join(out)


# ---- the watchdog -----------------------------------------------------------------------------------------------
class Watchdog(object):
    """Armed by the run loops, which call beat() every pass. check() is the logic (testable); start() runs it in a
    daemon thread once a second and, on a stall, calls report(text) and then exit(EXIT_CODE)."""

    def __init__(self, report=None, exit=None, clock=time.time, stall_s=STALL_S, period=1.0, sleep=time.sleep,
                 runner=run, cpu=thread_cpu, session=SESSION, engine_stall_s=ENGINE_STALL_S, heartbeat=None):
        self.report = report
        self.session = session
        self.engine_stall_s = engine_stall_s
        self.heartbeat = heartbeat
        self.exit = exit if exit is not None else os._exit
        self.clock = clock
        self.stall_s = stall_s
        self.period = period
        self.sleep = sleep
        self.runner = runner
        self.cpu = cpu
        self.lock = threading.Lock()
        self.armed = False
        self.fired = False
        self.what = ("", "", "")
        self.progress = None
        self.armed_at = self.last_beat = self.last_move = 0.0
        self.last_pos = None
        self.moved = False
        self.thread = None

    def arm(self, engine, bank, instr, progress=None):
        with self.lock:
            now = self.clock()
            self.what = (engine, bank, instr)
            self.progress = progress
            self.armed_at = self.last_beat = self.last_move = now
            self.last_pos = None
            self.moved = False
            self.armed = True

    def beat(self):
        self.last_beat = self.clock()

    def disarm(self):
        with self.lock:
            self.armed = False
            self.progress = None

    def check(self):
        """None, or why the instrument counts as frozen."""
        with self.lock:
            if not self.armed or self.fired:
                return None
            now = self.clock()
            if now - self.last_beat > self.stall_s:
                return "the control loop stopped: no pass for %.1f s (blocked)" % (now - self.last_beat)
            if self.progress is not None:
                try:
                    pos = self.progress()
                except Exception:
                    return None
                if pos != self.last_pos:
                    # (the first reading is a baseline: the clock counts as running once it has moved, so a
                    # long load at time 0, e.g. the stick's files read into tables, is not a freeze)
                    self.moved = self.last_pos is not None
                    self.last_pos, self.last_move = pos, now
                elif self.moved and now - self.last_move > self.engine_stall_s:
                    return ("the audio engine's clock stopped at sample %s for %.1f s while the control loop ran"
                            % (pos, now - self.last_move))
            return None

    def describe(self, reason):
        engine, bank, instr = self.what
        now = self.clock()
        parts = ["", "=" * 78,
                 "%s  FREEZE: %s/%s (%s), armed %.0f s: %s; the watchdog restarts the app" % (
                     stamp(self.clock), bank, instr, engine, now - self.armed_at, reason),
                 "last control-loop pass %.1f s ago" % (now - self.last_beat),
                 "", "--- threads of the app: state (R = running, S = sleeping, D = waiting on I/O), CPU use",
                 self.cpu(), "", "--- where each Python thread is", python_stacks(),
                 "", "--- load", self.runner("cat /proc/loadavg"),
                 "--- service journal", self.runner(JOURNAL_CMD), "--- kernel", self.runner(KERNEL_CMD)]
        return "\n".join(parts)

    def fire(self, reason):
        self.fired = True
        # exit even if writing the report hangs (a stuck mount): a backstop timer
        try:
            backstop = threading.Timer(REPORT_TIMEOUT_S, self.exit, [EXIT_CODE])
            backstop.daemon = True
            backstop.start()
        except Exception:
            pass
        try:
            if self.session is not None:
                set_state("watchdog", path=self.session)      # the next start: not a crash, the watchdog
        except Exception:
            pass
        try:
            if self.report is not None:
                self.report(self.describe(reason))
        except Exception:
            pass
        self.exit(EXIT_CODE)

    def loop(self):
        while True:
            try:
                self.sleep(self.period)
                reason = self.check()
                if reason:
                    self.fire(reason)
                elif self.heartbeat is not None:
                    touch(self.heartbeat)
            except Exception:
                pass

    def start(self):
        try:
            self.thread = threading.Thread(target=self.loop, name="crashwatch")
            self.thread.daemon = True
            self.thread.start()
            return True
        except Exception:
            return False


def touch(path):
    try:
        with open(path, "a"):
            pass
        os.utime(path, None)
        return True
    except Exception:
        return False


# The last-resort watcher: sh LAST_RESORT <app pid> <heartbeat> <session> <stale s> <stick dir> <mount 0/1>.
# ASCII; no bash-only syntax (the module's /bin/sh).
LAST_RESORT_SH = r"""#!/bin/sh
# uf2_9 crashwatch: the last resort (crashwatch.py). The app's watchdog thread touches the heartbeat every second;
# if it goes stale (the whole app stuck, even that thread), write what the kernel can show and kill the app.
PID=$1
HB=$2
SES=$3
STALE=$4
STICK=$5
MOUNT=$6
touch "$HB"
while kill -0 "$PID" 2>/dev/null; do
    sleep 5
    NOW=$(date +%s)
    LAST=$(stat -c %Y "$HB" 2>/dev/null || echo "$NOW")
    AGE=$((NOW - LAST))
    if [ "$AGE" -gt "$STALE" ]; then
        OUT=$(dirname "$SES")/neb_lastresort.txt
        {
            echo ""
            echo "=============================================================================="
            echo "$(date '+%Y-%m-%d %H:%M:%S')  FREEZE (last resort): app pid $PID gave no sign of life for $AGE s, not even its watchdog thread; killing it"
            echo "session:"
            cat "$SES" 2>/dev/null
            echo "--- threads: name, state (R running, S sleeping, D waiting on I/O), CPU ticks, kernel wait + stack"
            for T in /proc/"$PID"/task/*; do
                echo "$(basename "$T") $(cat "$T"/comm 2>/dev/null) $(cut -d' ' -f3,14,15 "$T"/stat 2>/dev/null) wchan $(cat "$T"/wchan 2>/dev/null)"
                cat "$T"/stack 2>/dev/null | head -n 12
            done
            echo "--- load"
            cat /proc/loadavg
            echo "--- service journal"
            journalctl -u nebulae --no-pager -n 120 -o short-monotonic 2>&1
            echo "--- kernel"
            dmesg 2>&1 | tail -n 30
        } > "$OUT" 2>&1
        MOUNTED=0
        if [ "$MOUNT" = "1" ] && ! grep -q " $STICK " /proc/mounts; then
            sh /home/alarm/QB_Nebulae_V2/Code/scripts/mountfs.sh rw
            mount /dev/sda1 "$STICK" && MOUNTED=1
            sh /home/alarm/QB_Nebulae_V2/Code/scripts/mountfs.sh ro
        fi
        cat "$OUT" >> "$STICK"/neb_crash.txt
        echo "uf2: freeze: the whole app stopped for $AGE s; killed by the last resort (details in neb_crash.txt)" >> "$STICK"/neb_log.txt
        sync
        if [ "$MOUNTED" = "1" ]; then
            umount /dev/sda1
        fi
        sed -i 's/^state=.*/state=watchdog/' "$SES" 2>/dev/null
        kill -9 "$PID"
        exit 0
    fi
done
"""


def start_last_resort(pid=None, script=LAST_RESORT, heartbeat=HEARTBEAT, session=SESSION, stale=LAST_RESORT_S,
                      stick=STICK_DIR, mount=True, popen=subprocess.Popen):
    """Write and start the last-resort watcher for this app; returns the process or None."""
    try:
        touch(heartbeat)
        with open(script, "w") as f:
            f.write(LAST_RESORT_SH)
        return popen(["sh", script, str(pid if pid is not None else os.getpid()), heartbeat, session, str(int(stale)),
                      stick, "1" if mount else "0"], close_fds=True)
    except Exception:
        return None
