"""uf1 firmware logic tests (desktop Python 3).  Run:  python firmware/tests/test_firmware.py

Covers the new uf1 modules directly and the changed stock modules through py2shim (print statements rewritten,
hardware stubbed). It cannot prove Python 2 compatibility: compile every changed file with python2 as well.
"""
import inspect
import io
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import py2shim  # noqa: E402

py2shim.install_hardware_stubs()
import instrpager  # noqa: E402
import nebopts  # noqa: E402
import ufmigrate  # noqa: E402
import pdsender  # noqa: E402
import scsender  # noqa: E402
import scengine  # noqa: E402
import bootguard  # noqa: E402
import csplugins  # noqa: E402
import pickupguide  # noqa: E402
import stickfolders  # noqa: E402
import displaysender  # noqa: E402
import crashwatch  # noqa: E402
import bootclock  # noqa: E402
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "display"))
import nd_status  # noqa: E402  (the display's own parser: both sides must agree)

CHANGED = ["check_calibration", "control", "controlhandler", "filehandler", "fileloader", "nebulae", "pdsender", "ui",
           "instrpager", "nebopts", "ufmigrate", "scsender", "scengine", "bootguard", "csplugins", "csplugins_check",
           "settings", "pickupguide", "stickfolders", "displaysender", "crashwatch",
           "bootclock"]


class TestSyntax(unittest.TestCase):
    def test_changed_files_compile(self):
        for name in CHANGED:
            py2shim.compile_check(os.path.join(py2shim.SRC, name + ".py"))

    def test_no_py3_only_syntax(self):
        # things Python 2.7 would reject, in the files uf1/uf2 touched. f-strings are found by the tokenizer (a regex
        # can't tell f"x" from b",f" or ">f"); the rest by pattern, outside comments
        import re
        import tokenize
        bad = re.compile(r'\bnonlocal\b|print\([^)]*\bend=|\basync\b|\bawait\b|:=')
        for name in CHANGED:
            path = os.path.join(py2shim.SRC, name + ".py")
            with open(path) as f:
                for i, line in enumerate(f, 1):
                    self.assertIsNone(bad.search(line.split("#")[0]), "%s.py:%d %s" % (name, i, line.strip()))
            with open(path) as f:
                for tok in tokenize.generate_tokens(f.readline):
                    kind = tokenize.tok_name[tok.type]
                    prefix = re.match(r"[A-Za-z]*", tok.string).group(0).lower() if kind == "STRING" else ""
                    self.assertFalse(kind == "FSTRING_START" or "f" in prefix,
                                     "%s.py:%d f-string %s" % (name, tok.start[0], tok.string[:20]))


class TestPager(unittest.TestCase):
    def test_pages_clamp(self):
        for n, pages in [(0, 1), (3, 1), (5, 1), (7, 2), (25, 5), (30, 6), (31, 7), (63, 13)]:
            p = instrpager.InstrPager(n)
            self.assertEqual(p.numPages(), pages, n)
            p.turn(100)
            self.assertEqual(p.page, pages - 1, n)              # clamped at the last page, no wrap
            p.turn(-100)
            self.assertEqual(p.page, 0, n)

    def test_no_cap(self):
        # uf2_5: no 25 cap (uf1-uf2_4 showed page 1 for index 27 of 30)
        p = instrpager.InstrPager(63)
        p.showIndex(27)
        self.assertEqual((p.page, p.slotIndex(2)), (5, 27))
        p.showIndex(62)
        self.assertEqual((p.page, p.slotIndex(2), p.slotIndex(3)), (12, 62, None))
        self.assertEqual(p.leds(62), [0.3, 0.3, 1.0, 0.0, 0.0])

    def test_page_light(self):
        # pages 1-5 as before (white, orange, yellow, blue, green), 6 purple, 7-12 again blinking slowly, 13+ fast
        self.assertEqual([instrpager.pageLight(i) for i in range(6)], [(i, 0) for i in range(6)])
        self.assertEqual([instrpager.pageLight(i) for i in range(6, 12)], [(i, 1) for i in range(6)])
        self.assertEqual([instrpager.pageLight(i) for i in (12, 17, 18, 40)], [(0, 2), (5, 2), (0, 2), (4, 2)])
        self.assertEqual(instrpager.pageLight(-1), (0, 0))

    def test_blink(self):
        on = lambda b: [instrpager.blinkOn(b, t) for t in range(0, 2000, 125)]
        self.assertEqual(on(0), [True] * 16)
        self.assertEqual(on(1), [True] * 4 + [False] * 4 + [True] * 4 + [False] * 4)   # 1 Hz
        self.assertEqual(on(2), [True, False] * 8)                                     # 4 Hz

    def test_slots_on_a_short_page(self):
        p = instrpager.InstrPager(7)
        p.turn(1)                                               # page 2 holds files 6 and 7
        self.assertEqual([p.slotIndex(i) for i in range(5)], [5, 6, None, None, None])
        self.assertIsNone(p.slotIndex(5))
        self.assertIsNone(p.slotIndex(-1))
        self.assertEqual(p.leds(), [0.3, 0.3, 0.0, 0.0, 0.0])   # lit = available
        self.assertEqual(p.leds(6), [0.3, 1.0, 0.0, 0.0, 0.0])  # the running one is bright

    def test_show_index_ge_5(self):
        p = instrpager.InstrPager(12)
        p.showIndex(7)
        self.assertEqual((p.page, p.offset()), (1, 5))
        self.assertEqual(p.leds(7), [0.3, 0.3, 1.0, 0.3, 0.3])
        self.assertEqual(p.leds(2), [0.3] * 5)                  # running one on another page

    def test_empty(self):
        p = instrpager.InstrPager(0)
        p.turn(3)
        self.assertIsNone(p.slotIndex(0))
        self.assertEqual(p.leds(), [0.0] * 5)


class TestOptions(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.path = os.path.join(self.d, "opts.txt")

    def tearDown(self):
        shutil.rmtree(self.d)

    def write(self, text):
        with open(self.path, "w") as f:
            f.write(text)

    def test_default_without_file(self):
        self.assertEqual(nebopts.get("pitch_coeff", self.path), 0.95)

    def test_value_comment_clamp_garbage(self):
        self.write("# tuning\npitch_coeff = 0.5  # half\n")
        self.assertEqual(nebopts.get("pitch_coeff", self.path), 0.5)
        self.write("PITCH_COEFF=7\n")
        self.assertEqual(nebopts.get("pitch_coeff", self.path), 1.0)
        self.write("pitch_coeff=0\n")
        self.assertEqual(nebopts.get("pitch_coeff", self.path), 0.05)
        self.write("pitch_coeff=fast\nnonsense line\n")
        self.assertEqual(nebopts.get("pitch_coeff", self.path), 0.95)
        self.write("pitch_coeff=nan\n")
        self.assertEqual(nebopts.get("pitch_coeff", self.path), 0.95)

    def test_copy_from_usb(self):
        usb = os.path.join(self.d, "usb")
        os.mkdir(usb)
        self.assertFalse(nebopts.copy_from_usb(usb, self.path))
        with open(os.path.join(usb, "neb_options.txt"), "w") as f:
            f.write("pitch_coeff=0.6\n")
        self.assertTrue(nebopts.copy_from_usb(usb, self.path))
        self.assertEqual(nebopts.get("pitch_coeff", self.path), 0.6)
        os.remove(os.path.join(usb, "neb_options.txt"))
        self.assertFalse(nebopts.copy_from_usb(usb, self.path))   # stick without the file keeps the last copy
        self.assertEqual(nebopts.get("pitch_coeff", self.path), 0.6)


CAL_GOOD = "start,0.01,\nsize,0.0,\ndensity,-0.002,\noverlap,0.0,\nblend,0.0,\nwindow,0.0,\nspeed,0.003,\npitch,0.027,\n"


class TestMigrate(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.code = os.path.join(self.d, "new") + "/"
        self.old = os.path.join(self.d, "old") + "/"
        for root in (self.code, self.old):
            os.makedirs(root + "config")
            os.makedirs(root + "misc")

    def tearDown(self):
        shutil.rmtree(self.d)

    def put(self, root, rel, text, mtime=None):
        with open(root + rel, "w") as f:
            f.write(text)
        if mtime is not None:
            os.utime(root + rel, (mtime, mtime))

    def read(self, root, rel):
        with open(root + rel) as f:
            return f.read()

    def test_restores_after_update(self):
        self.put(self.old, ufmigrate.CAL, CAL_GOOD)
        self.put(self.old, "config/bootinstr.txt", "bank,puredata\ninstr,07_shimmer\n")
        self.put(self.old, "config/nebsettings.txt", "x")
        self.put(self.code, ufmigrate.CAL, CAL_GOOD.replace("0.027", "0.3"))           # update.sh's forced one
        log = ufmigrate.migrate(self.code, self.old)
        self.assertEqual(self.read(self.code, ufmigrate.CAL), CAL_GOOD)
        self.assertIn("07_shimmer", self.read(self.code, "config/bootinstr.txt"))
        self.assertTrue(os.path.exists(self.code + ufmigrate.MARKER), log)
        # second start: marker present -> untouched
        self.put(self.code, ufmigrate.CAL, "changed")
        self.assertEqual(ufmigrate.migrate(self.code, self.old), [])
        self.assertEqual(self.read(self.code, ufmigrate.CAL), "changed")

    def test_frozen_clock(self):
        """The unit's clock restarts at the same moment every boot, so the forced calibration from the install boot
        can carry a time later than this boot's start. It must still be replaced."""
        now = time.time()
        self.put(self.old, ufmigrate.CAL, CAL_GOOD, mtime=now - 3600)
        self.put(self.code, ufmigrate.CAL, "forced at install", mtime=now + 30)
        ufmigrate.migrate(self.code, self.old)
        self.assertEqual(self.read(self.code, ufmigrate.CAL), CAL_GOOD)

    def test_settings_kept_if_present(self):
        self.put(self.old, ufmigrate.CAL, CAL_GOOD)
        self.put(self.old, "config/nebsettings.txt", "old")
        self.put(self.code, "config/nebsettings.txt", "new")
        ufmigrate.migrate(self.code, self.old)
        self.assertEqual(self.read(self.code, "config/nebsettings.txt"), "new")

    def test_unit_calibration_is_valid(self):
        """The calibration file from the unit's own backup (firmware/device) passes the restore check."""
        import tarfile
        p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "device", "neb_update.zip")
        if not os.path.isfile(p):
            self.skipTest("no firmware/device backup")
        with tarfile.open(p) as t:
            data = t.extractfile("QB_Nebulae_V2/Code/" + ufmigrate.CAL).read().decode("ascii")
        self.put(self.code, "unit_cal.txt", data)
        self.assertTrue(ufmigrate.valid_calibration(self.code + "unit_cal.txt"))

    def test_invalid_or_missing_old(self):
        self.put(self.old, ufmigrate.CAL, "start,abc,\n")
        self.put(self.code, ufmigrate.CAL, "new")
        ufmigrate.migrate(self.code, self.old)
        self.assertEqual(self.read(self.code, ufmigrate.CAL), "new")
        shutil.rmtree(self.old)
        os.remove(self.code + ufmigrate.MARKER)
        self.assertIn("no previous tree", ufmigrate.migrate(self.code, self.old)[0])
        self.assertFalse(ufmigrate.valid_calibration(self.d + "/nope.txt"))
        self.put(self.code, "x.txt", CAL_GOOD.replace("pitch,0.027", "pitch,9"))
        self.assertFalse(ufmigrate.valid_calibration(self.code + "x.txt"))

    def test_never_raises(self):
        self.assertTrue(ufmigrate.migrate(self.d + "/missing/", self.old)[-1].startswith("migration error"))


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


class TestPdSender(unittest.TestCase):
    def test_batch_bytes_equal_stock_stream(self):
        msgs = ["start 0.5", "pitch 0.6", "reset 0"]
        self.assertEqual(pdsender.PdSend.batch(None, msgs), b"start 0.5;pitch 0.6;reset 0;")

    def test_late_listener_and_reconnect(self):
        port = free_port()
        pdsender.PdSend.sport = port
        try:
            s = pdsender.PdSend()
            self.assertFalse(s.is_connected())
            self.assertFalse(s.retry())                 # rate-limited: too soon after the first attempt
            got = []
            srv = socket.socket()
            srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            srv.bind(("127.0.0.1", port))
            srv.listen(1)

            def accept():
                c, _ = srv.accept()
                c.settimeout(2)
                data = b""
                while not data.endswith(b"b 2;"):
                    chunk = c.recv(100)
                    if not chunk:                        # peer closed: stop instead of spinning
                        break
                    data += chunk
                got.append(data)
                c.close()
            t = threading.Thread(target=accept)
            t.daemon = True                              # a failure must not hang the test run
            t.start()
            time.sleep(0.3)
            self.assertTrue(s.retry())
            s.send(["a 1", "b 2"])
            t.join(3)
            self.assertEqual(got, [b"a 1;b 2;"])
            srv.close()
            time.sleep(0.1)
            for _ in range(5):                           # peer gone: send fails and drops the connection
                s.send(["c 3"])
                if not s.is_connected():
                    break
                time.sleep(0.1)
            self.assertFalse(s.is_connected())
            s.close()
        finally:
            pdsender.PdSend.sport = 3000


class TestFileHandler(unittest.TestCase):
    def test_hide_exact_list(self):
        fh_mod = py2shim.load("filehandler")
        d = tempfile.mkdtemp() + "/"
        try:
            for n in ["b_two.pd", "a_one.pd", "_helper.pd", "x~.pd_linux", "y~.l_arm", "readme.md", "01_drone.pd"]:
                open(d + n, "w").close()
            fh = fh_mod.FileHandler(d, [".pd"], hide_prefix="_")
            self.assertEqual(fh.getFileNames(), ["01_drone", "a_one", "b_two"])
            self.assertEqual(fh.getIndex("drone"), None)          # stock: substring match hit 01_drone
            self.assertEqual(fh.getIndex("01_drone"), 0)
            stock = py2shim.load("filehandler", src=py2shim.BASE, register=False).FileHandler(d, ".pd")
            self.assertIn("readme", stock.getFileNames())            # the string-extension quirk uf1 removes
            self.assertEqual(stock.getIndex("drone"), 0)
        finally:
            shutil.rmtree(d)


class FakeADC(object):
    code = 2048

    def read_adc(self, ch):
        return FakeADC.code


class TestPitchFilter(unittest.TestCase):
    def response(self, src, coeff_file=None):
        sys.modules["MCP3208"].MCP3208 = lambda **k: FakeADC()
        py2shim.stub("digitaldata")
        ctl = py2shim.load("control", src=src, register=False)
        h = ctl.HybridData(4, "pitch", 0.0, 1.0, 0.6)
        h.offset = 0.0
        h.staticVal = 0.0

        def code_for(v):      # ADC code that reads as pitch v (inverse of HybridData's scaling)
            return int(round((1.0 - (v / h.scaling - h.minimum) / h.range) * 4095))
        FakeADC.code = code_for(0.2)
        for _ in range(300):
            h.getValue()
        settled = h.getValue()
        FakeADC.code = code_for(0.8)
        out = [h.getValue() for _ in range(100)]
        final = out[-1]
        jump = final - settled
        polls99 = next(i + 1 for i, v in enumerate(out) if abs(final - v) <= 0.01 * abs(jump))
        # steady input with +-1 LSB noise: output must not move
        base = FakeADC.code
        changes, prev = 0, h.getValue()
        for i in range(500):
            FakeADC.code = base + (1 if i % 2 else -1)
            v = h.getValue()
            changes += v != prev
            prev = v
        return settled, final, polls99, changes

    def test_stock_vs_uf1(self):
        s0, f0, p_stock, n_stock = self.response(py2shim.BASE)
        s1, f1, p_uf1, n_uf1 = self.response(py2shim.SRC)
        print("\n  pitch jump %.3f -> %.3f: polls to 99%%: stock %d, uf1 %d; output changes under +-1 LSB noise: "
              "stock %d, uf1 %d" % (s1, f1, p_stock, p_uf1, n_stock, n_uf1))
        self.assertAlmostEqual(f0, f1, places=3)
        self.assertGreaterEqual(p_stock, 10)
        self.assertLessEqual(p_uf1, 3)
        self.assertEqual(n_uf1, 0)


class TestKnobPickup(unittest.TestCase):
    """uf2_2: after a layer change a knob keeps its value until it is turned to it or through it (no jump).

    Mirrors controlhandler: one pot read by a primary and an alt AdcData. Entering the alt layer freezes the primary
    (setIgnoreHID) and starts the alt's resist from the primary's pot (resistNormalSettings); leaving it unfreezes the
    primary and starts its resist (resistSecondarySettings). The alt is read only inside the alt layer, so its
    smoothing filter is stale when the layer is entered."""

    def build(self, src, pickup=1.0):
        sys.modules["MCP3208"].MCP3208 = lambda **k: FakeADC()
        py2shim.stub("digitaldata")
        real_get = nebopts.get
        nebopts.get = lambda key, *a: pickup if key == "knob_pickup" else real_get(key, *a)
        try:
            ctl = py2shim.load("control", src=src, register=False)
            self.p = ctl.AdcData(0, -1, 0.0, 1.0, init_val=0.7)
            self.a = ctl.AdcData(0, -1, 0.0, 1.0, init_val=0.3)     # the stored alt value
        finally:
            nebopts.get = real_get

    @staticmethod
    def knob(v):
        FakeADC.code = int(round(v * 511)) << 3

    def sweep(self, chans, frm, to, step):
        """Turn the knob from frm to to; returns [(knob, value of each channel)] per poll."""
        n = int(round(abs(to - frm) / step))
        out = []
        for i in range(n + 1):
            k = frm + (to - frm) * i / float(n)
            self.knob(k)
            out.append((k, [c.getValue() for c in chans]))
        for _ in range(30):                        # let it settle at the end
            out.append((to, [c.getValue() for c in chans]))
        return out

    def run_layers(self, src, pickup=1.0, step=0.005):
        self.build(src, pickup)
        p, a = self.p, self.a
        self.knob(0.7)
        for _ in range(100):
            p.getValue()
        # into the alt layer, then turn the knob from 0.7 down to 0.1 (the alt's held value is 0.3)
        self.p_before = p.getValue()
        p.setIgnoreHID(True)
        a.setResistVal(p.getPotValue())
        into = self.sweep([p, a], 0.7, 0.1, step)
        # back out, then turn the knob up to 0.95 (the primary's held value is 0.7)
        p.setIgnoreHID(False)
        p.setResistVal(p.getPotValue())
        out = self.sweep([p], 0.1, 0.95, step)
        # into the alt layer again from above: the alt now holds 0.1, the knob goes down to 0
        p.setIgnoreHID(True)
        a.setResistVal(p.getPotValue())
        again = self.sweep([p, a], 0.95, 0.0, step)
        return into, out, again

    @staticmethod
    def biggest_step(rows, ch):
        vals = [r[1][ch] for r in rows]
        return max(abs(b - c) for b, c in zip(vals, vals[1:]))

    @staticmethod
    def held_until(rows, ch, held):
        """The knob position where the value first leaves held."""
        return next((k for k, v in rows if abs(v[ch] - held) > 0.003), None)

    def picks_up_at(self, rows, ch, held, down, lag):
        """Never before the knob reaches the held value (going down or up), and at most lag past it."""
        k = self.held_until(rows, ch, held)
        past = (held - k) if down else (k - held)
        self.assertGreaterEqual(past, -0.015)
        self.assertLessEqual(past, lag)

    def check_pickup(self, into, out, again, max_step, lag):
        self.assertTrue(all(v[0] == self.p_before for _, v in into))           # primary frozen in the alt layer
        self.assertTrue(all(v[1] == 0.3 for _, v in into[:3]))                 # the alt starts at its stored value
        self.picks_up_at(into, 1, 0.3, True, lag)                              # alt: at its own value
        self.assertLess(self.biggest_step(into, 1), max_step)
        self.assertAlmostEqual(into[-1][1][1], 0.1, delta=0.01)
        self.picks_up_at(out, 0, 0.7, False, lag)                              # primary: at its own value
        self.assertLess(self.biggest_step(out, 0), max_step)
        self.assertAlmostEqual(out[-1][1][0], 0.95, delta=0.01)
        self.assertTrue(all(abs(v[0] - 0.95) < 0.01 for _, v in again))        # (frozen at 0.95)
        self.picks_up_at(again, 1, into[-1][1][1], True, lag)
        self.assertLess(self.biggest_step(again, 1), max_step)
        self.assertEqual(again[-1][1][1], 0.0)

    def test_stock_jumps(self):
        for src, pickup in ((py2shim.BASE, 1.0), (py2shim.SRC, 0.0)):        # stock, and uf2_2 with knob_pickup=0
            into, out, again = self.run_layers(src, pickup)
            self.assertGreater(self.biggest_step(into, 1), 0.25)               # alt: 0.3 -> the knob at ~0.6
            self.assertGreater(self.biggest_step(out, 0), 0.35)                # primary: 0.7 -> the knob at ~0.2

    def test_pickup_slow_and_fast(self):
        into, out, again = self.run_layers(py2shim.SRC)
        print("\n  pickup: biggest step in / out / in again %.3f / %.3f / %.3f (stock: 0.3 / 0.5 jumps)"
              % (self.biggest_step(into, 1), self.biggest_step(out, 0), self.biggest_step(again, 1)))
        self.check_pickup(into, out, again, 0.03, 0.05)
        into, out, again = self.run_layers(py2shim.SRC, step=0.05)             # a fast turn: passes through
        # a turn this fast moves the value in steps of up to 0.146 even without a layer change (stock's smoothing
        # and stability gate), and the value follows the knob by about 20 ms
        self.check_pickup(into, out, again, 0.15, 0.25)

    def test_no_pickup_without_layer_change(self):
        self.build(py2shim.SRC)
        self.knob(0.2)
        vals = [self.p.getValue() for _ in range(60)]                          # at load: straight to the knob
        self.assertAlmostEqual(vals[-1], 0.2, delta=0.01)


class TestPickupGuide(unittest.TestCase):
    """uf2_3 pickupguide.py: where a held knob's value is, on Record / File / Reset / Freeze."""

    def lit(self, gap, now_ms=0):
        out = pickupguide.leds(("gap", gap), now_ms)
        return [k for k in pickupguide.BUTTONS if out[k] > 0]

    def test_zones_and_edges(self):
        self.assertEqual(self.lit(-0.5), ["record"])        # much lower
        self.assertEqual(self.lit(-0.151), ["record"])
        self.assertEqual(self.lit(-0.15), ["next"])          # lower (File)
        self.assertEqual(self.lit(-0.02), ["next"])
        self.assertEqual(self.lit(0.02), ["reset"])          # higher
        self.assertEqual(self.lit(0.15), ["reset"])
        self.assertEqual(self.lit(0.151), ["freeze"])        # much higher
        self.assertEqual(self.lit(0.9), ["freeze"])

    def test_blink_flash_none(self):
        self.assertEqual(self.lit(0.5, 0), ["freeze"])
        self.assertEqual(self.lit(0.5, 60), [])               # off half the time (about 8 Hz)
        self.assertEqual(self.lit(0.5, 120), ["freeze"])
        out = pickupguide.leds(("flash",), 60)
        self.assertEqual(sorted(out), sorted(pickupguide.BUTTONS))
        self.assertTrue(all(v == 1.0 for v in out.values()))
        self.assertIsNone(pickupguide.leds(None, 0))

    def test_choose(self):
        c = pickupguide.choose
        self.assertIsNone(c([], 10))
        self.assertIsNone(c([None, (0.0, 0.3, 0.0)], 10))                   # never moved
        self.assertEqual(c([(9.5, 0.3, 0.0)], 10), ("gap", 0.3))
        self.assertIsNone(c([(8.5, 0.3, 0.0)], 10))                          # stopped turning > 1 s ago
        self.assertEqual(c([(9.0, 0.3, 0.0), (9.8, -0.1, 0.0)], 10), ("gap", -0.1))   # the latest turned
        self.assertEqual(c([(9.9, None, 9.85)], 10), ("flash",))            # just picked up
        self.assertIsNone(c([(9.9, None, 9.7)], 10))                          # flash over: normal LEDs
        self.assertIsNone(c([(9.9, None, 0.0)], 10))                          # a free knob: nothing


class TestPickupState(unittest.TestCase):
    """uf2_3 control.AdcData.pickupState: the held gap, when the knob moved, when it picked up."""

    def test_states(self):
        k = TestKnobPickup("test_stock_jumps")
        k.build(py2shim.SRC)
        p = k.p
        k.knob(0.7)
        for _ in range(100):
            p.getValue()
        self.assertIsNone(p.pickupState()[1])                 # not held
        p.setIgnoreHID(True)                                  # the alt layer: the knob goes to 0.3
        k.sweep([p], 0.7, 0.3, 0.01)
        self.assertGreater(p.pickupState()[0], 0)             # it moved
        p.setIgnoreHID(False)                                 # let go of Source
        p.setResistVal(p.getPotValue())
        p.getValue()
        moved, gap, picked = p.pickupState()
        self.assertEqual((moved, picked), (0.0, 0.0))         # earlier turns forgotten: no guide yet
        self.assertAlmostEqual(gap, 0.4, delta=0.02)          # held 0.7, knob 0.3: higher
        t0 = time.time()
        k.sweep([p], 0.3, 0.5, 0.005)
        moved, gap, picked = p.pickupState()
        self.assertGreaterEqual(moved, t0)
        self.assertAlmostEqual(gap, 0.2, delta=0.03)
        self.assertEqual(picked, 0.0)
        k.sweep([p], 0.5, 0.8, 0.005)                         # through 0.7: picked up
        moved, gap, picked = p.pickupState()
        self.assertIsNone(gap)
        self.assertGreaterEqual(picked, t0)

    def test_untouched_knob_shows_nothing(self):
        # (the owner, 2026-11-19: a knob not touched in the alt layer still sits on its main value, so leaving the
        # alt layer must not ask for a pickup)
        k = TestKnobPickup("test_stock_jumps")
        k.build(py2shim.SRC)
        p = k.p
        k.knob(0.62)
        for _ in range(100):
            p.getValue()
        held = p.getValue()
        p.setIgnoreHID(True)                                  # Source held; this knob isn't touched
        for i in range(200):
            FakeADC.code = (int(round(0.62 * 511)) + (i % 3 - 1)) << 3    # +-1 LSB of noise
            p.getValue()
        p.setIgnoreHID(False)                                 # let go of Source
        p.setResistVal(p.getPotValue())
        p.getValue()
        moved, gap, picked = p.pickupState()
        self.assertIsNone(gap)                                # picked up on the first read: not held
        self.assertEqual(picked, 0.0)                         # ... and no flash to show
        rows = k.sweep([p], 0.62, 0.8, 0.005)                 # turned straight away
        moved, gap, picked = p.pickupState()
        self.assertGreater(moved, 0)
        self.assertIsNone(pickupguide.choose([p.pickupState()], time.time()))   # no guide, no flash
        self.assertEqual(rows[0][1][0], held)                 # no jump at the start ...
        self.assertAlmostEqual(rows[-1][1][0], 0.8, delta=0.01)   # ... and it follows the knob


class TestPickupLeds(unittest.TestCase):
    """uf2_3: real controlhandler + ui (stubbed hardware); the knobs' pickup states are scripted."""

    def setUp(self):
        TestSelector.setUp(self)
        # Pd mode: the same main-knob path as normal mode (whose loop has stock Python 2 code: has_key)
        self.ch.pdSock = FakePdSock()
        self.ch.enterPureDataMode()
        self.ch.getEditFunctionFlag = lambda name: False         # (stock has_key, Python 2 only): no animation
        py2shim.FakeControlChannel.script = {"freeze": [1]}     # Freeze latched: its LED is on normally
        py2shim.FakeControlChannel.pickup = {}

    def tearDown(self):
        py2shim.FakeControlChannel.pickup = {}
        TestSelector.tearDown(self)

    def tick(self, n=1):
        TestSelector.tick(self, n)

    def leds(self):
        return TestSelector.leds(self)                          # record, file, source, reset, freeze

    def at(self, now_ms):
        self.ui.now = now_ms                                    # the blink phase, made deterministic
        self.ui.show_pickup_guide()
        return self.leds()

    def test_main_knobs_after_source(self):
        self.tick(2)
        self.assertEqual(self.leds()[4], 1)                     # normal: Freeze's latch
        t = time.time()
        py2shim.FakeControlChannel.pickup = {"start": (t, -0.4, 0.0)}
        self.tick()
        self.assertEqual(self.at(0), [1.0, 0.0, self.leds()[2], 0.0, 0.0])    # much lower: Record blinks
        self.assertEqual(self.at(60)[0], 0.0)
        py2shim.FakeControlChannel.pickup = {"start": (t, 0.05, 0.0), "size": (t - 0.5, -0.4, 0.0)}
        self.assertEqual(self.at(0), [0.0, 0.0, self.leds()[2], 1.0, 0.0])    # the latest knob: higher, Reset
        py2shim.FakeControlChannel.pickup = {"start": (t, None, time.time())}
        self.assertEqual(self.at(60), [1.0, 1.0, self.leds()[2], 1.0, 1.0])   # picked up: all four flash
        py2shim.FakeControlChannel.pickup = {"start": (t - 2.0, -0.4, 0.0)}
        self.tick()
        self.assertEqual(self.leds()[4], 1)                     # stopped turning a while ago: normal LEDs

    def test_alt_knobs_and_option_off(self):
        self.tick(2)
        self.ch.enterSecondaryMode()
        t = time.time()
        py2shim.FakeControlChannel.pickup = {"density": (t, 0.5, 0.0), "density_alt": (t, -0.05, 0.0)}
        self.tick()
        self.assertEqual(self.ch.mode(), "secondary controls")
        self.assertEqual(self.at(0)[:2] + self.at(0)[3:], [0.0, 1.0, 0.0, 0.0])   # the alt knob's: File
        self.ch.pickup_leds = False                             # pickup_leds=0
        self.assertIsNone(self.ch.pickupGuide())


class TestSelector(unittest.TestCase):
    """Real controlhandler.py + ui.py (stubbed hardware): Speed = bank, Pitch = page, a button loads its slot."""

    def setUp(self):
        self.root = tempfile.mkdtemp().replace("\\", "/")
        self.dirs = {"/home/alarm/pd/": self.root + "/pd/", "/home/alarm/instr/": self.root + "/instr/",
                     "/home/alarm/QB_Nebulae_V2/Code/instr/": self.root + "/factory/"}
        for d in self.dirs.values():
            os.makedirs(d)
        self.pd = ["%02d_p" % i for i in range(1, 13)]           # 12 patches: pages 1-5, 6-10, 11-12
        for n in self.pd + ["_helper"]:
            open(self.dirs["/home/alarm/pd/"] + n + ".pd", "w").close()
        open(self.dirs["/home/alarm/pd/"] + "x~.pd_linux", "w").close()
        for n in ["a_granularlooper", "b_oneshot", "c_synth", "d_effects", "e_testio"]:
            open(self.dirs["/home/alarm/QB_Nebulae_V2/Code/instr/"] + n + ".instr", "w").close()
        fh_mod = py2shim.load("filehandler")
        real = fh_mod.FileHandler
        dirs = self.dirs
        fh_mod.FileHandler = lambda d, ext, **kw: real(dirs.get(d, d), ext, **kw)
        pdsender.PdSend.sport = 1                                # nothing listens there
        ch_mod = py2shim.load("controlhandler")
        ui_mod = py2shim.load("ui")
        py2shim.FakeControlChannel.script = {}
        self.ch = ch_mod.ControlHandler(None, 0, None, instr="07_p", bank="puredata")
        self.ui = ui_mod.UserInterface(self.ch)
        self.ch.setInstrSelBank("puredata")                      # as nebulae.loadUI does
        self.ui.setCurrentInstr("07_p")

    def tearDown(self):
        pdsender.PdSend.sport = 3000
        shutil.rmtree(self.root)

    def tick(self, n=1):
        for _ in range(n):
            self.ch.updateAll()
            self.ui.update()

    def press(self, name, polls=3):
        py2shim.FakeControlChannel.script[name] = [1] * polls + [0]
        self.tick(polls + 2)

    def leds(self):
        b = py2shim.FakeLedDriver.last.buttons
        return [b[k] for k in ["record", "next", "source", "reset", "freeze"]]

    def pitch_colour(self):
        return py2shim.FakeLedDriver.last.rgb["pitch_pos"][:3]

    def test_boot_index_ge_5(self):
        self.assertEqual((self.ch.getInstrSelIdx(), self.ch.getInstrSelOffset()), (6, 5))

    def pitch_steps(self, n):
        py2shim.FakeEncoderWorker.steps[(17, 27)] = n
        self.tick(2)                                                 # LEDs are drawn before the encoders are read

    def test_pitch_pages_button_loads(self):
        self.ch.enterInstrSelMode()
        self.tick()
        self.assertEqual(self.leds(), [0.3, 1.0, 0.3, 0.3, 0.3])     # page 2 (6-10); 07 is running = bright
        self.assertEqual(self.pitch_colour(), (4095, 1100, 0))       # orange = page 2
        self.pitch_steps(4)                                          # one detent = one page
        self.assertEqual(self.ui.pager.page, 2)
        self.assertEqual(self.leds(), [0.3, 0.3, 0.0, 0.0, 0.0])     # 11, 12 available, 3 slots empty
        self.assertEqual(self.pitch_colour(), (4095, 3395, 0))       # yellow = page 3
        self.press("source_instr")                                   # empty slot: nothing happens
        self.assertFalse(self.ui.getReloadRequest())
        self.pitch_steps(8)
        self.assertEqual(self.ui.pager.page, 2)                      # clamped at the last page
        self.pitch_steps(-3)
        self.assertEqual(self.ui.pager.page, 2)                      # less than a detent: no change
        self.pitch_steps(-1)
        self.assertEqual(self.ui.pager.page, 1)
        self.pitch_steps(-8)
        self.assertEqual(self.ui.pager.page, 0)
        self.assertEqual(self.pitch_colour(), (4095, 4095, 4095))    # white = page 1
        self.assertFalse(self.ui.getReloadRequest())
        self.press("freeze_instr")                                   # 5th button on page 1 = 05
        self.assertTrue(self.ui.getReloadRequest())
        self.assertEqual(self.ui.getNewInstr(), "05_p")
        self.assertEqual(self.ch.getInstrSelBank(), "puredata")

    def test_each_button_is_its_slot(self):
        for slot, name in enumerate(["record_instr", "file_instr", "source_instr", "reset_instr", "freeze_instr"]):
            self.setUp()
            self.ch.enterInstrSelMode()
            self.tick()
            self.press(name)
            self.assertTrue(self.ui.getReloadRequest(), name)
            self.assertEqual(self.ui.getNewInstr(), self.pd[5 + slot], name)   # page 2 = files 6-10
            self.tearDown()
        self.setUp()

    def test_clicks_leave_without_loading(self):
        for pin in (26, 22):                                         # Speed click, then Pitch click
            self.ch.enterInstrSelMode()
            self.tick()
            self.assertEqual(self.ch.mode(), "instr selector")
            py2shim.FakeSwitch.held[pin] = True
            self.tick()
            py2shim.FakeSwitch.held[pin] = False
            self.tick()                                              # the release closes the selector (no more
                                                                     # ticks: stock normal mode uses py2's has_key)
            self.assertEqual(self.ch.mode(), "puredata", pin)
            self.assertFalse(self.ui.getReloadRequest(), pin)

    def test_bank_switch_and_hidden(self):
        self.ch.enterInstrSelMode()
        self.tick()
        self.assertEqual(self.ui.puredata_fhandle.getFileNames(), self.pd)   # _helper hidden, externals not listed
        py2shim.FakeEncoderWorker.steps[(6, 13)] = -8                # Speed CCW: puredata -> factory
        self.tick(2)
        self.assertEqual(self.ch.getInstrSelBank(), "factory")
        self.assertEqual(self.leds(), [0.3] * 5)                     # 5 factory instruments, none running
        self.assertEqual(self.pitch_colour(), (4095, 4095, 4095))    # page 1
        py2shim.FakeEncoderWorker.steps[(6, 13)] = -8                # factory -> user (empty)
        self.tick(2)
        self.assertEqual(self.ch.getInstrSelBank(), "user")
        self.assertEqual(self.leds(), [0.0] * 5)
        self.press("record_instr")
        self.assertFalse(self.ui.getReloadRequest())                 # nothing to load in an empty bank
        py2shim.FakeEncoderWorker.steps[(6, 13)] = 16                # back CW past factory to puredata
        self.tick(2)
        py2shim.FakeEncoderWorker.steps[(6, 13)] = 8
        self.tick(2)
        self.assertEqual(self.ch.getInstrSelBank(), "puredata")
        self.assertEqual(self.ui.pager.page, 1)                      # back on the running patch's page

    def test_past_25(self):
        # uf2_5: 40 patches = 8 pages; page 6 purple, page 7 white blinking slowly; a button on page 8 loads it
        for i in range(13, 41):
            open(self.dirs["/home/alarm/pd/"] + "%02d_p.pd" % i, "w").close()
        self.ch.enterInstrSelMode()
        self.tick()
        self.assertEqual(self.ui.pager.count, 40)
        self.pitch_steps(16)                                         # page 2 -> page 6
        self.assertEqual(self.ui.pager.page, 5)
        self.assertEqual(self.pitch_colour(), (511, 0, 4095))        # purple
        self.pitch_steps(4)
        self.assertEqual(self.ui.pager.page, 6)
        bright = []
        for now in (100, 600):                                       # slow blink: lit, then dark
            self.ui.now = now
            self.ui.set_pitch_leds("instr selector")
            bright.append(py2shim.FakeLedDriver.last.rgb["pitch_pos"][3])
        self.assertEqual(self.pitch_colour(), (4095, 4095, 4095))    # white again, blinking
        self.assertEqual(bright, [1.0, 0.0])
        self.pitch_steps(12)
        self.assertEqual(self.ui.pager.page, 7)                      # clamped at page 8 (36-40)
        self.press("freeze_instr")
        self.assertTrue(self.ui.getReloadRequest())
        self.assertEqual(self.ui.getNewInstr(), "40_p")

    def test_new_files_appear_on_open(self):
        open(self.dirs["/home/alarm/pd/"] + "13_new.pd", "w").close()
        self.ch.enterInstrSelMode()
        self.tick()
        self.assertEqual(self.ui.pager.count, 13)


class FakePdSock(object):
    def __init__(self):
        self.connected, self.sent, self.retries = True, [], 0

    def is_connected(self): return self.connected

    def retry(self):
        self.retries += 1
        self.connected = True
        return True

    def send(self, msgs): self.sent.append(list(msgs))

    def connect(self): self.connected = True

    def close(self): self.connected = False


class TestPdMode(unittest.TestCase):
    """controlhandler's Pd stream: stock messages every pass; alts once per connection only when enabled."""

    def make(self, alts_option):
        pdsender.PdSend.sport = 1
        real_get = nebopts.get
        nebopts.get = lambda key, *a: (1.0 if alts_option else 0.0) if key == "pd_alts_at_load" else real_get(key, *a)
        try:
            ch_mod = py2shim.load("controlhandler")
            py2shim.FakeControlChannel.script = {}
            ch = ch_mod.ControlHandler(None, 0, None, instr="x", bank="puredata")
        finally:
            nebopts.get = real_get
            pdsender.PdSend.sport = 3000
        ch.pdSock = FakePdSock()
        ch.enterPureDataMode()
        return ch

    def names(self, batch):
        return [m.split()[0] for m in batch]

    def test_default_is_stock_stream(self):
        ch = self.make(False)
        for _ in range(3):
            ch.updateAll()
        primary = [c.name for c in ch.channels]
        self.assertEqual([self.names(b) for b in ch.pdSock.sent], [primary] * 3)

    def test_restore_alt_to_default(self):
        ch = self.make(False)
        for chn in ch.altchannels:
            chn.setValue(0.77)
        ch.restoreAltToDefault()
        got = dict((c.name, c.getValue()) for c in ch.altchannels)
        self.assertEqual(got["speed_alt"], 23)                       # input gain back to 0 dB
        self.assertEqual(set(v for k, v in got.items() if k != "speed_alt"), {0})

    def test_alts_once_per_connection(self):
        ch = self.make(True)
        for _ in range(3):
            ch.updateAll()
        alts = [c.name for c in ch.altchannels]
        primary = [c.name for c in ch.channels]
        self.assertEqual([self.names(b) for b in ch.pdSock.sent], [alts + primary, primary, primary])
        ch.pdSock.connected = False                       # connection lost -> retried -> alts again
        ch.updateAll()
        self.assertEqual(ch.pdSock.retries, 1)
        self.assertEqual(self.names(ch.pdSock.sent[-1]), alts + primary)


class FakeResetInput(object):
    def __init__(self, gate=0, button=0):
        self.gate, self.button, self.ignore_gate, self.ignore_button = gate, button, False, False

    def getRawValues(self, kind, skip_update=False):
        assert skip_update                                  # this pass's update has already read them
        return (self.gate, 0) if kind == "gate" else (self.button, 0)


class TestScResetGate(unittest.TestCase):
    """uf2_16: SuperCollider gets Reset's gate level as resetgate (the reset channel is a 10 ms pulse)."""

    def make(self, bank):
        ch_mod = py2shim.load("controlhandler")
        py2shim.FakeControlChannel.script = {}
        ch = ch_mod.ControlHandler(None, 0, None, instr="x", bank=bank)
        ch.pdSock = FakePdSock()
        ch.enterPureDataMode()
        return ch

    def test_level_follows_jack_and_button(self):
        ch = self.make("supercollider")
        inp = FakeResetInput()
        ch.channeldict["reset"].input = inp
        got = []
        for gate, button in [(0, 0), (1, 0), (1, 0), (0, 0), (0, 1), (1, 1), (0, 0)]:
            inp.gate, inp.button = gate, button
            ch.updateAll()
            got.append(ch.pdSock.sent[-1][-3])              # uf2_17 / uf2_18: speedsteps, pitchsteps follow it
        self.assertEqual(got, ["resetgate 0", "resetgate 1", "resetgate 1", "resetgate 0", "resetgate 1",
                               "resetgate 1", "resetgate 0"])
        inp.gate, inp.ignore_gate = 1, True                 # an ignored jack doesn't count
        ch.updateAll()
        self.assertEqual(ch.pdSock.sent[-1][-3], "resetgate 0")

    def test_last_in_the_bundle_and_sc_only(self):
        ch = self.make("supercollider")
        ch.channeldict["reset"].input = FakeResetInput(gate=1)
        ch.updateAll()
        names = [m.split()[0] for m in ch.pdSock.sent[-1]]
        self.assertEqual(names[-3:], ["resetgate", "speedsteps", "pitchsteps"])   # uf2_17 / uf2_18 after it
        self.assertLess(names.index("pitch"), names.index("resetgate"))
        pd = self.make("puredata")
        pd.channeldict["reset"].input = FakeResetInput(gate=1)
        pd.updateAll()
        self.assertFalse(any(m.startswith("resetgate") for m in pd.pdSock.sent[-1]))

    def test_never_raises(self):
        ch = self.make("supercollider")
        ch.channeldict["reset"].input = None               # no input object at all
        self.assertEqual(ch.reset_gate_level(), 0)

    def test_speedsteps(self):
        """uf2_17: the Speed encoder's raw steps since the last pass, SuperCollider only, last in the bundle."""
        ch = self.make("supercollider")
        ch.updateAll()
        self.assertEqual(ch.pdSock.sent[-1][-3:-1], ["resetgate 0", "speedsteps 0"])
        ch.add_speed_steps(3)
        ch.add_speed_steps(-1)
        ch.updateAll()
        self.assertEqual(ch.pdSock.sent[-1][-2], "speedsteps 2")
        ch.updateAll()                                      # sent once, then empty
        self.assertEqual(ch.pdSock.sent[-1][-2], "speedsteps 0")
        ch.add_speed_steps(-40)                             # unclamped either way
        ch.updateAll()
        self.assertEqual(ch.pdSock.sent[-1][-2], "speedsteps -40")
        ch.add_speed_steps(None)                            # never raises
        pd = self.make("puredata")
        pd.add_speed_steps(5)
        pd.updateAll()
        self.assertFalse(any(m.startswith("speedsteps") for m in pd.pdSock.sent[-1]))
        self.assertEqual(pd.speed_steps, 0)                 # Pd / Csound never pile them up


class FakeGateInput(object):
    """uf2_18: a button's input; records whether the gate was read with an update (an ignored jack must be)."""
    def __init__(self, gate=0, ignore_gate=False):
        self.gate, self.ignore_gate, self.ignore_button, self.updates = gate, ignore_gate, False, []

    def getRawValues(self, kind, skip_update=False):
        self.updates.append(not skip_update)
        return (self.gate, 0) if kind == "gate" else (0, 0)


class Cfg(dict):
    """A config dict as Python 2 sees it (controlhandler.py calls has_key)."""
    def has_key(self, k):
        return k in self


class TestScPitchStepsGates(unittest.TestCase):
    """uf2_18: pitchsteps (the Pitch encoder's raw steps), a patch's nebconfig chunk (scconfig.py), gate levels."""

    def make(self, bank, cfg=None):
        ch_mod = py2shim.load("controlhandler")
        py2shim.FakeControlChannel.script = {}
        ch = ch_mod.ControlHandler(None, 0, Cfg(cfg) if cfg is not None else None, instr="x", bank=bank)
        ch.pdSock = FakePdSock()
        ch.enterPureDataMode()
        return ch

    def test_pitchsteps(self):
        ch = self.make("supercollider")
        ch.updateAll()
        self.assertEqual(ch.pdSock.sent[-1][-3:], ["resetgate 0", "speedsteps 0", "pitchsteps 0"])
        ch.add_pitch_steps(5)
        ch.add_pitch_steps(-2)
        ch.updateAll()
        self.assertEqual(ch.pdSock.sent[-1][-1], "pitchsteps 3")
        ch.updateAll()                                      # sent once, then empty
        self.assertEqual(ch.pdSock.sent[-1][-1], "pitchsteps 0")
        ch.add_pitch_steps(-77)                             # unclamped
        ch.updateAll()
        self.assertEqual(ch.pdSock.sent[-1][-1], "pitchsteps -77")
        ch.add_pitch_steps("x")                             # never raises
        pd = self.make("puredata")
        pd.add_pitch_steps(5)
        pd.updateAll()
        self.assertFalse(any(m.startswith("pitchsteps") for m in pd.pdSock.sent[-1]))
        self.assertEqual(pd.pitch_steps, 0)

    def test_no_chunk_no_change(self):
        ch = self.make("supercollider")
        self.assertFalse(ch.pitch_hold)
        self.assertEqual(ch.gate_levels, [])
        ch.updateAll()
        self.assertFalse(any(m.split()[0].endswith("gate") and m.split()[0] not in ("resetgate", "sourcegate")
                             for m in ch.pdSock.sent[-1]))

    def test_gatelevels(self):
        cfg = {"ignoregate": ["record"], "gatelevels": ["record", "file", "bogus"], "pitchsteps": ["hold"]}
        ch = self.make("supercollider", cfg)
        self.assertTrue(ch.pitch_hold)
        self.assertEqual(ch.gate_levels, ["record", "file"])
        rec, fil = FakeGateInput(ignore_gate=True), FakeGateInput()
        ch.channeldict["record"].input, ch.channeldict["file"].input = rec, fil
        got = []
        for r, f in [(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)]:
            rec.gate, fil.gate = r, f
            ch.updateAll()
            got.append(ch.pdSock.sent[-1][-2:])
        self.assertEqual(got, [["recordgate 0", "filegate 0"], ["recordgate 1", "filegate 0"],
                               ["recordgate 1", "filegate 1"], ["recordgate 0", "filegate 1"],
                               ["recordgate 0", "filegate 0"]])
        self.assertTrue(all(rec.updates))                   # ignored jack: read with an update
        self.assertFalse(any(fil.updates))                  # its channel already read it this pass
        ch.channeldict["file"].input = None                 # never raises
        self.assertEqual(ch.gate_level("file"), 0)
        self.assertEqual(ch.gate_level("nothing"), 0)

    def test_scconfig(self):
        sc = py2shim.load("scconfig")
        txt = ["/*", "a comment", "*/", "// nebconfigbegin", "//ignoregate,record", "// pitchsteps, hold",
               "// gatelevels,record,file", "// nebconfigend", "// junk,after"]
        self.assertEqual(sc.parse(txt), {"ignoregate": ["record"], "pitchsteps": ["hold"],
                                         "gatelevels": ["record", "file"]})
        self.assertIsNone(sc.parse(["// nothing here", "x = 1;"]))
        self.assertEqual(sc.parse(["// nebconfigbegin", "// a,b", "x = 1;", "// c,d"]), {"a": ["b"]})  # ends at code
        self.assertIsNone(sc.parse(["x"] * sc.MAX_LINES + ["// nebconfigbegin", "// a,b"]))   # header only
        d = tempfile.mkdtemp()
        try:
            p = os.path.join(d, "p.scd")
            open(p, "w").write("\n".join(txt) + "\n")
            self.assertEqual(sc.read(p)["pitchsteps"], ["hold"])
            self.assertIsNone(sc.read(os.path.join(d, "missing.scd")))
        finally:
            shutil.rmtree(d)

    def test_clockwork_declares_it(self):
        sc = py2shim.load("scconfig")
        root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        cfg = sc.read(os.path.join(root, "sc", "22_sc_clockwork.scd"))
        self.assertEqual(cfg, {"ignoregate": ["record"], "pitchsteps": ["hold"], "gatelevels": ["record", "file"]})


class TestPitchHold(unittest.TestCase):
    """uf2_18: with pitchsteps,hold the Pitch encoder no longer moves the pitch value (the click's 0.6 + the jack);
    its raw steps go out as pitchsteps. Without it, Pitch moves as always and its steps go out too."""

    def setUp(self):
        TestSelector.setUp(self)

    def tearDown(self):
        TestSelector.tearDown(self)

    def build(self, cfg):
        ch_mod = py2shim.load("controlhandler")
        ui_mod = py2shim.load("ui")
        py2shim.FakeControlChannel.script = {}
        self.ch = ch_mod.ControlHandler(None, 0, Cfg(cfg) if cfg is not None else None, instr="x", bank="supercollider")
        self.ch.pdSock = FakePdSock()
        self.ch.enterPureDataMode()
        self.ch.getEditFunctionFlag = lambda name: False         # (stock has_key, Python 2 only): no animation
        self.ui = ui_mod.UserInterface(self.ch)
        self.ch.setValue("pitch", 0.8)

    def turn(self, n):
        py2shim.FakeEncoderWorker.steps[(17, 27)] = n
        for _ in range(3):
            self.ch.updateAll()
            self.ui.update()
            py2shim.FakeEncoderWorker.steps[(17, 27)] = 0
        return sum(int(m.split()[1]) for b in self.ch.pdSock.sent for m in b if m.startswith("pitchsteps"))

    def test_hold(self):
        self.build({"pitchsteps": ["hold"]})
        self.assertEqual(self.turn(4), 4)
        self.assertAlmostEqual(self.ch.getValue("pitch"), 0.6)    # at the click, not moved by the turn
        self.assertEqual(self.turn(-9), 4 - 9)
        self.assertAlmostEqual(self.ch.getValue("pitch"), 0.6)

    def test_no_hold(self):
        self.build(None)
        self.assertEqual(self.turn(4), 4)
        self.assertNotAlmostEqual(self.ch.getValue("pitch"), 0.6)  # moved as always


class TestSpeedHold(unittest.TestCase):
    """uf2_20: with speedsteps,hold the Speed encoder no longer moves the speed value (held at 0.5), its raw steps
    still go out as speedsteps, and the jack alone goes out as speedcv. Without it nothing changes."""

    def setUp(self):
        TestSelector.setUp(self)

    def tearDown(self):
        TestSelector.tearDown(self)

    def build(self, cfg):
        ch_mod = py2shim.load("controlhandler")
        ui_mod = py2shim.load("ui")
        py2shim.FakeControlChannel.script = {}
        self.ch = ch_mod.ControlHandler(None, 0, Cfg(cfg) if cfg is not None else None, instr="x", bank="supercollider")
        self.ch.pdSock = FakePdSock()
        self.ch.enterPureDataMode()
        self.ch.getEditFunctionFlag = lambda name: False
        self.ch.channeldict["speed"].staticVal = 0.8       # (the fake's stored position)
        self.ui = ui_mod.UserInterface(self.ch)
        self.ch.setValue("speed", 0.8)

    def turn(self, n):
        py2shim.FakeEncoderWorker.steps[(6, 13)] = n
        for _ in range(3):
            self.ch.updateAll()
            self.ui.update()
            py2shim.FakeEncoderWorker.steps[(6, 13)] = 0
        return sum(int(m.split()[1]) for b in self.ch.pdSock.sent for m in b if m.startswith("speedsteps"))

    def cvs(self):
        return [m for b in self.ch.pdSock.sent for m in b if m.startswith("speedcv")]

    def test_hold(self):
        self.build({"speedsteps": ["hold"]})
        self.assertEqual(self.turn(4), 4)
        self.assertAlmostEqual(self.ch.getValue("speed"), 0.5)    # held, not moved by the turn
        self.assertEqual(self.turn(-9), 4 - 9)
        self.assertAlmostEqual(self.ch.getValue("speed"), 0.5)
        self.assertTrue(self.cvs() and abs(float(self.cvs()[-1].split()[1])) < 1e-6)   # held, no jack: 0

    def test_no_hold(self):
        self.build(None)
        self.assertEqual(self.turn(4), 4)
        self.assertNotAlmostEqual(self.ch.getValue("speed"), 0.5)  # moved as always
        self.assertEqual(self.cvs(), [])                            # and no speedcv


class FakeLogger(object):
    usb_status = False

    def spill_basic_info(self): pass

    def mount_usb(self): pass

    def unmount_usb(self): pass


class TestFlatLoop(unittest.TestCase):
    """nebulae.py's main loop over many instrument switches: constant stack depth, Pd waited for."""

    def test_switches(self):
        state = {"switches": 0, "depths": [], "pd_alive": 0, "max_switches": 400}

        class HasKeyDict(dict):
            def has_key(self, k): return k in self

        class Csound(object):
            def setOption(self, o): pass
            def compileOrc(self, o): return 0
            def readScore(self, s): pass
            def start(self): pass
            def cleanup(self): pass
            def reset(self): pass
            def csound(self): return None

        class PerfThread(object):
            def __init__(self, c): self.stopped = False
            def play(self): pass
            def stop(self): self.stopped = True
            def join(self): pass
            def status(self):
                return 1 if self.stopped or state["switches"] >= state["max_switches"] else 0

        class CH(object):
            def __init__(self, *a, **k):
                state["depths"].append(len(inspect.stack()))
                self.instr_sel_idx, self.bank = 0, "factory"
                self.pd, self.restores = k.get("bank") == "puredata", 0
                state.setdefault("handlers", []).append(self)
            def setCsoundPerformanceThread(self, p): pass
            def enterPureDataMode(self): pass
            def updateAll(self): pass
            def restoreAltToDefault(self): self.restores += 1
            def printAllControls(self): pass
            def getInstrSelBank(self): return self.bank
            def setInstrSelBank(self, b): self.bank = b

        class UI(object):
            def __init__(self, ch):
                self.controlhandler, self.reload_flag, self.calls = ch, False, 0
            def update(self):
                self.calls += 1
                if self.calls % 2 == 0 and state["switches"] < state["max_switches"]:
                    state["switches"] += 1
                    self.reload_flag = True
                    self.controlhandler.bank = "puredata" if state["switches"] % 2 else "factory"
            def getReloadRequest(self): return self.reload_flag
            def getNewInstr(self): return "x%d" % state["switches"]
            def clearAllLEDs(self): pass
            def setCurrentInstr(self, i): pass

        class Popen(object):
            def __init__(self, cmd, **k):
                state["pd_alive"] += 1
                self.rc = None
            def poll(self): return self.rc
            def terminate(self):
                self.rc = 0
                state["pd_alive"] -= 1
            def kill(self): pass
            def wait(self): return self.rc

        py2shim.stub("ctcsound", Csound=Csound, CsoundPerformanceThread=PerfThread)
        py2shim.stub("controlhandler", ControlHandler=CH)
        py2shim.stub("conductor", Conductor=lambda: type("C", (), {
            "generate_orc": lambda s, i, b: None, "getConfigDict": lambda s: HasKeyDict(), "numFiles": lambda s: 0,
            "refreshFileHandler": lambda s: None, "curOrc": "", "curSco": ""})())
        py2shim.stub("ui", UserInterface=UI)
        py2shim.stub("fileloader", FileLoader=lambda: type("F", (), {"reload": lambda s: None})())
        py2shim.stub("logger", NebLogger=FakeLogger)
        py2shim.stub("neb_globals", remount_fs=False)
        py2shim.stub("ufmigrate", migrate=lambda: ["ok"])
        py2shim.stub("bootguard", on_app_start=lambda: False, mark_healthy=lambda: True, LIMIT=2, HEALTHY_S=20.0)
        cw = {"arms": [], "beats": 0, "disarms": 0, "states": []}

        class Dog(object):
            def __init__(self, report=None, **k): pass
            def start(self): return True
            def arm(self, engine, bank, instr, progress=None): cw["arms"].append((engine, bank, instr))
            def beat(self): cw["beats"] += 1
            def disarm(self): cw["disarms"] += 1
        py2shim.stub("crashwatch", app_start=lambda: None, Watchdog=Dog, HEARTBEAT="/x",
                     start_last_resort=lambda: cw.setdefault("lr", 0),
                     set_state=lambda st, e="", b="", i="": cw["states"].append(st))
        real_popen, real_system, real_sleep = subprocess.Popen, os.system, time.sleep
        subprocess.Popen, os.system, time.sleep = Popen, (lambda c: 0), (lambda s: None)
        try:
            with self.assertRaises(SystemExit):
                py2shim.load("nebulae", register=False)
        finally:
            subprocess.Popen, os.system, time.sleep = real_popen, real_system, real_sleep
        d = state["depths"]
        print("\n  %d switches, stack depth at each start: min %d max %d" % (state["switches"], min(d), max(d)))
        self.assertEqual(state["switches"], state["max_switches"])
        self.assertEqual(len(d), state["max_switches"] + 2)     # + the safe instrument after Csound stopped
        self.assertEqual(min(d), max(d))
        self.assertEqual(state["pd_alive"], 0)
        pd = [h for h in state["handlers"] if h.pd]
        self.assertEqual(len(pd), state["max_switches"] // 2)
        self.assertTrue(all(h.restores == 1 for h in pd))           # every Pd load starts with alts at defaults
        # uf2_9: every run loop arms the watchdog, beats each pass and disarms on the way out; the session ends "exit"
        self.assertEqual(len(cw["arms"]), len(d))
        self.assertGreaterEqual(cw["disarms"], len(d))
        self.assertGreaterEqual(cw["beats"], len(d))
        self.assertEqual(sorted(set(e for e, b, i in cw["arms"])), ["csound", "puredata"])
        self.assertEqual(cw["states"].count("loading"), len(d))
        self.assertEqual(cw["states"].count("running"), len(d))
        self.assertEqual(cw["states"][-1], "exit")


class TestScSender(unittest.TestCase):
    def test_osc_bytes(self):
        m = scsender.osc_message("/neb/pitch", 0.6)
        self.assertEqual(m[:12], b"/neb/pitch\0\0")
        self.assertEqual(m[12:16], b",f\0\0")
        self.assertEqual(len(m), 20)
        import struct
        self.assertAlmostEqual(struct.unpack(">f", m[16:])[0], 0.6, places=6)
        b = scsender.osc_bundle([m, m])
        self.assertEqual(b[:8], b"#bundle\0")
        self.assertEqual(struct.unpack(">Q", b[8:16])[0], 1)
        self.assertEqual(struct.unpack(">i", b[16:20])[0], 20)
        self.assertEqual(len(b), 16 + 2 * 24)
        self.assertEqual(len(scsender.osc_message("/neb/abcdefg", 1)) % 4, 0)    # 12 chars + NUL padding

    def test_change_and_resend(self):
        s = scsender.ScSend()
        try:
            msgs = ["pitch 0.6", "reset 0", "size 0.5"]
            self.assertEqual([n for n, v in s.select(msgs, 0)], ["pitch", "reset", "size"])   # first pass: all
            self.assertEqual(s.select(msgs, 100), [])                                     # nothing changed
            self.assertEqual(s.select(["pitch 0.7", "reset 0", "size 0.5"], 200), [("pitch", 0.7)])
            self.assertEqual([n for n, v in s.select(["pitch 0.7", "reset 0", "size 0.5"], 1100)],
                             ["pitch", "size"])                       # once a second all again, but not the trigger
            self.assertEqual(s.select(["pitch 0.7", "reset 1", "size 0.5"], 1200), [("reset", 1.0)])
            self.assertEqual(s.select(["garbage", "x y z", "pitch nan?"], 1300), [])
        finally:
            s.close()

    def test_step_counts_every_pass(self):
        # uf2_19: a steady turn sends the same count every pass; each one is new steps, so none may be dropped
        s = scsender.ScSend()
        try:
            got = []
            seq = [0, 2, 2, 2, -1, -1, 0, 0, 3]
            for i, n in enumerate(seq):
                pairs = s.select(["pitch 0.6", "speedsteps %d" % n, "pitchsteps %d" % -n], 10 + i * 5.3)
                got.append([p for p in pairs if p[0] != "pitch"])
            self.assertEqual(sum(v for p in got for n, v in p if n == "speedsteps"), sum(seq))
            self.assertEqual(sum(v for p in got for n, v in p if n == "pitchsteps"), -sum(seq))
            self.assertEqual(got[2], [("speedsteps", 2.0), ("pitchsteps", -2.0)])     # repeated: sent again
            self.assertEqual(got[6], [("speedsteps", 0.0), ("pitchsteps", 0.0)])      # stop: one zero
            self.assertEqual(got[7], [])                                              # then quiet
            self.assertEqual(len(s.select(["pitch 0.6", "speedsteps 0", "pitchsteps 0"], 100)), 2)   # after the 3
            self.assertEqual(s.select(["pitch 0.6", "speedsteps 0", "pitchsteps 0"], 105), [])
        finally:
            s.close()

    def test_udp_delivery(self):
        rx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        rx.bind(("127.0.0.1", 0))
        rx.settimeout(2)
        s = scsender.ScSend()
        s.sport = rx.getsockname()[1]
        try:
            s.send(["pitch 0.6", "freeze 1"])
            data = rx.recv(2048)
            self.assertTrue(data.startswith(b"#bundle\0"))
            self.assertIn(b"/neb/pitch\0", data)
            self.assertIn(b"/neb/freeze\0", data)
            s.close()
            s.send(["pitch 0.1"])                   # closed: nothing, no error
        finally:
            rx.close()


class TestBootGuard(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.p = os.path.join(self.d, "boot_guard.txt")

    def tearDown(self):
        shutil.rmtree(self.d)

    def test_two_failed_starts_then_safe(self):
        self.assertFalse(bootguard.on_app_start(self.p))     # 1st start
        self.assertFalse(bootguard.on_app_start(self.p))     # crash -> 2nd start
        self.assertTrue(bootguard.on_app_start(self.p))      # crash again -> safe instrument
        self.assertFalse(bootguard.on_app_start(self.p))     # the safe start counts as 1
        bootguard.mark_healthy(self.p)
        self.assertFalse(bootguard.on_app_start(self.p))
        self.assertFalse(bootguard.on_app_start(self.p))

    def test_healthy_run_resets(self):
        for _ in range(10):
            self.assertFalse(bootguard.on_app_start(self.p))
            bootguard.mark_healthy(self.p)

    def test_garbage_and_unwritable(self):
        with open(self.p, "w") as f:
            f.write("nonsense")
        self.assertFalse(bootguard.on_app_start(self.p))
        self.assertFalse(bootguard.on_app_start(os.path.join(self.d, "no", "dir", "x.txt")))   # never raises


class FakeProc(object):
    def __init__(self, rc=None):
        self.rc, self.terminated = rc, False

    def poll(self): return self.rc

    def terminate(self):
        self.terminated = True
        self.rc = 0

    def kill(self): self.rc = -9

    def wait(self): return self.rc


class TestScEngine(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp().replace("\\", "/") + "/"
        self.rt = self.d + "rt/"
        for rel in ("bin/sclang", "bin/scsynth", "lib/libscsynth.so.1"):
            os.makedirs(os.path.dirname(self.rt + rel), exist_ok=True)
            open(self.rt + rel, "w").close()
        os.makedirs(self.rt + "share/SCClassLibrary")
        self.patch = self.d + "p.scd"
        open(self.patch, "w").close()
        self.now = [0.0]
        self.procs = []

    def tearDown(self):
        shutil.rmtree(self.d)

    def engine(self, jackd_rc=None, sclang_rc=None):
        def popen(cmd, **k):
            p = FakeProc(jackd_rc if cmd[0] == "jackd" else sclang_rc)
            p.cmd, p.kw = cmd, k
            self.procs.append(p)
            return p

        def sleep(t):
            self.now[0] += t
        return scengine.ScEngine(self.patch, 256, 2, runtime=self.rt, work=self.d + "w/", popen=popen,
                                 clock=lambda: self.now[0], sleep=sleep)

    def test_commands_env_files(self):
        e = self.engine()
        self.assertEqual(e.start(), "starting")
        jack, sclang = self.procs
        self.assertEqual(jack.cmd, ["jackd", "-R", "-P75", "-dalsa", "-dhw:0", "-p256", "-n2", "-s", "-r48000"])
        self.assertEqual(jack.kw["env"]["JACK_NO_AUDIO_RESERVATION"], "1")
        self.assertEqual(sclang.cmd, ["sclang", "-D", "-l", self.d + "w/sclang_conf.yaml", self.patch])
        env = sclang.kw["env"]
        self.assertEqual(env["LD_LIBRARY_PATH"], self.rt + "lib")
        self.assertTrue(env["PATH"].startswith(self.rt + "bin:"))
        self.assertEqual(env["SC_JACK_DEFAULT_OUTPUTS"], "system:playback_1,system:playback_2")
        with open(self.d + "w/home/.config/SuperCollider/startup.scd") as f:
            startup = f.read()
        self.assertIn('ugenPluginsPath = "%splugins"' % self.rt, startup)
        self.assertIn("openUDPPort(3000)", startup)
        self.assertIn('File.use("%sw/ready"' % self.d, startup)
        with open(self.d + "w/sclang_conf.yaml") as f:
            self.assertIn("- %sshare/SCClassLibrary" % self.rt, f.read())

    def test_ready_then_crash_and_stop(self):
        e = self.engine()
        e.start()
        self.assertEqual(e.poll(), "starting")
        open(self.d + "w/ready", "w").close()        # the startup file's ServerBoot action
        self.now[0] += 1
        self.assertEqual(e.poll(), "ready")
        self.procs[1].rc = 1                          # sclang dies: the patch stopped
        self.assertEqual(e.poll(), "failed")
        self.assertIn("sclang exited", e.reason)
        real = os.system
        os.system = lambda c: 0
        try:
            e.stop()
        finally:
            os.system = real
        self.assertTrue(self.procs[0].terminated)     # jackd stopped too

    def test_ready_from_log_and_timeout(self):
        e = self.engine()
        e.start()
        with open(self.d + "w/sclang.log", "w") as f:
            f.write("blah\nSuperCollider 3 server ready.\n")
        self.now[0] += 1
        self.assertEqual(e.poll(), "ready")
        e2 = self.engine()
        e2.start()
        os.remove(self.d + "w/sclang.log")
        self.now[0] += scengine.START_TIMEOUT + 1
        self.assertEqual(e2.poll(), "failed")
        self.assertIn("did not start the server", e2.reason)

    def test_start_failures(self):
        self.assertEqual(self.engine(jackd_rc=1).start(), "failed")            # jackd can't open the device
        shutil.rmtree(self.rt + "bin")
        e = self.engine()
        self.assertEqual(e.start(), "failed")
        self.assertIn("runtime missing", e.reason)

    def test_install_from_usb(self):
        import tarfile
        src = self.d + "bundle/"
        for rel in ("bin/sclang", "bin/scsynth", "lib/libscsynth.so.1", "share/SCClassLibrary/Object.sc"):
            os.makedirs(os.path.dirname(src + rel), exist_ok=True)
            with open(src + rel, "w") as f:
                f.write(rel)
        tgz = self.d + "sc_runtime.tgz"
        with tarfile.open(tgz, "w:gz") as t:
            for name in ("bin", "lib", "share"):
                t.add(src + name, arcname=name)
        dest = self.d + "installed/"
        self.assertIsNone(scengine.install_from_usb(self.d + "nothing.tgz", dest))
        self.assertIn("installed", scengine.install_from_usb(tgz, dest))
        self.assertTrue(scengine.runtime_ok(dest))
        self.assertIn("up to date", scengine.install_from_usb(tgz, dest))
        with tarfile.open(self.d + "bad.tgz", "w:gz") as t:
            t.add(src + "bin", arcname="bin")
        self.assertIn("incomplete", scengine.install_from_usb(self.d + "bad.tgz", dest))
        self.assertTrue(scengine.runtime_ok(dest))      # the good install is kept


class TestFailover(unittest.TestCase):
    """nebulae.py's uf2 fallbacks, through the real main loop: every failure lands on factory/a_granularlooper."""

    def run_app(self, script, sc_behaviour=None, guard=False, compile_rc=0, plugin_on_load=None):
        """script: one entry per UI pass: None (idle), ("load", bank, instr), "csound_stop", "pd_die".
        When the script runs out, everything stops, so the app ends on the safe instrument."""
        state = {"script": list(script), "loads": [], "csound_stop": False, "pd_die": False, "sc_stops": 0,
                 "pd": [], "csounds": 0}
        sc_behaviour = sc_behaviour or {}

        class HasKeyDict(dict):
            def has_key(self, k): return k in self

        class Csound(object):
            def __init__(self): state["csounds"] += 1
            def setOption(self, o): pass
            def compileOrc(self, o): return compile_rc if state.get("orc") == "broken" else 0
            def readScore(self, s): pass
            def start(self): pass
            def cleanup(self): pass
            def reset(self): pass
            def csound(self): return None

        class PerfThread(object):
            def __init__(self, c): self.stopped = False
            def play(self): pass
            def stop(self): self.stopped = True
            def join(self): pass
            def status(self):
                if state["csound_stop"]:
                    state["csound_stop"] = False
                    return 1
                return 1 if self.stopped or (not state["script"] and state["loads"][-1] == SAFE) else 0

        class CH(object):
            def __init__(self, *a, **k):
                self.bank, self.instr_sel_idx, self.next = k.get("bank"), 0, None
                state["loads"].append((k.get("bank"), a[3]))
            def setCsoundPerformanceThread(self, p): pass
            def enterPureDataMode(self): pass
            def updateAll(self): pass
            def restoreAltToDefault(self): pass
            def printAllControls(self): pass
            def getInstrSelBank(self): return self.next[0] if self.next else self.bank
            def setInstrSelBank(self, b): pass

        class UI(object):
            def __init__(self, ch):
                self.controlhandler, self.reload_flag = ch, False
            def update(self):
                if not state["script"]:
                    state["pd_die"] = True
                    return
                step = state["script"].pop(0)
                if step == "csound_stop":
                    state["csound_stop"] = True
                elif step == "pd_die":
                    state["pd_die"] = True
                elif step is not None:
                    self.controlhandler.next = step[1:]
                    state["next_instr"] = step[2]
                    self.reload_flag = True
            def getReloadRequest(self): return self.reload_flag
            def getNewInstr(self): return self.controlhandler.next[1]
            def clearAllLEDs(self): pass
            def setCurrentInstr(self, i): pass

        class Popen(object):
            def __init__(self, cmd, **k):
                self.rc = None
                state["pd"].append(self)
            def poll(self):
                if state["pd_die"] and self.rc is None:
                    state["pd_die"] = False
                    self.rc = 1
                return self.rc
            def terminate(self): self.rc = 0
            def kill(self): pass
            def wait(self): return self.rc

        class Engine(object):
            def __init__(self, patch, period, nperiods):
                self.name = os.path.basename(patch)[:-4]
                self.mode = sc_behaviour.get(self.name, "ok")
                self.reason, self.polls = "", 0
            def start(self):
                if self.mode == "fail_start":
                    self.reason = "runtime missing"
                    return "failed"
                return "starting"
            def poll(self):
                self.polls += 1
                if self.mode == "fail_start":
                    return "failed"
                if self.mode == "die" and self.polls > 2:
                    self.reason = "sclang exited"
                    return "failed"
                if not state["script"]:
                    self.reason = "end of test"
                    return "failed"
                return "ready"
            def stop(self): state["sc_stops"] += 1
            def report(self): return "report for " + self.name

        py2shim.stub("ctcsound", Csound=Csound, CsoundPerformanceThread=PerfThread)
        py2shim.stub("controlhandler", ControlHandler=CH)
        py2shim.stub("conductor", Conductor=lambda: type("C", (), {
            "generate_orc": lambda s, i, b: state.__setitem__("orc", i), "getConfigDict": lambda s: HasKeyDict(), "numFiles": lambda s: 0,
            "refreshFileHandler": lambda s: None, "curOrc": "", "curSco": ""})())
        py2shim.stub("ui", UserInterface=UI)

        def reload(_self):
            # a plugin installed from the stick while loading `plugin_on_load`
            if plugin_on_load and state.get("next_instr") == plugin_on_load and not state.get("installed"):
                state["installed"] = True
                csplugins.generation += 1
        py2shim.stub("fileloader", FileLoader=lambda: type("F", (), {"reload": reload})())
        py2shim.stub("logger", NebLogger=FakeLogger)
        py2shim.stub("neb_globals", remount_fs=False)
        py2shim.stub("ufmigrate", migrate=lambda: [])
        py2shim.stub("bootguard", on_app_start=lambda: guard, mark_healthy=lambda: True, LIMIT=2, HEALTHY_S=20.0)
        py2shim.stub("scengine", ScEngine=Engine, PATCH_DIR="/home/alarm/sc/")
        real = subprocess.Popen, os.system, time.sleep
        subprocess.Popen, os.system, time.sleep = Popen, (lambda c: 0), (lambda s: None)
        import contextlib
        out = io.StringIO()
        try:
            with contextlib.redirect_stdout(out), self.assertRaises(SystemExit):
                py2shim.load("nebulae", register=False)
        finally:
            subprocess.Popen, os.system, time.sleep = real
        state["notes"] = [l for l in out.getvalue().splitlines() if l.startswith("uf2:")]
        return state

    def test_pd_crash(self):
        st = self.run_app([("load", "puredata", "p1"), None, "pd_die", None])
        self.assertEqual(st["loads"], [SAFE, ("puredata", "p1"), SAFE])
        self.assertTrue(any("puredata/p1 failed (Pd exited" in n for n in st["notes"]), st["notes"])

    def test_sc_start_failure_and_crash(self):
        st = self.run_app([("load", "supercollider", "bad"), None, ("load", "supercollider", "dies"), None, None,
                           None], sc_behaviour={"bad": "fail_start", "dies": "die"})
        self.assertEqual(st["loads"], [SAFE, ("supercollider", "bad"), SAFE, ("supercollider", "dies"), SAFE])
        self.assertTrue(any("supercollider/bad failed (runtime missing)" in n for n in st["notes"]), st["notes"])
        self.assertTrue(any("supercollider/dies failed (sclang exited)" in n for n in st["notes"]), st["notes"])
        self.assertEqual(st["sc_stops"], 2)

    def test_sc_normal_switch(self):
        st = self.run_app([("load", "supercollider", "good"), None, None, ("load", "puredata", "p1"), None])
        self.assertEqual(st["loads"][:3], [SAFE, ("supercollider", "good"), ("puredata", "p1")])
        self.assertEqual(st["sc_stops"], 1)
        self.assertFalse(any("supercollider/good failed" in n for n in st["notes"]))

    def test_csound_compile_failure_and_stop(self):
        st = self.run_app([("load", "user", "broken"), None], compile_rc=-1)
        self.assertEqual(st["loads"][:2], [SAFE, SAFE])           # the broken one never got a ControlHandler
        self.assertTrue(any("user/broken failed (the Csound orchestra did not compile)" in n for n in st["notes"]))
        st = self.run_app([("load", "user", "stops"), "csound_stop", None])
        self.assertEqual(st["loads"][:3], [SAFE, ("user", "stops"), SAFE])
        self.assertTrue(any("user/stops failed (Csound stopped)" in n for n in st["notes"]), st["notes"])

    def test_boot_guard(self):
        st = self.run_app([None], guard=True)
        self.assertEqual(st["loads"][0], SAFE)
        self.assertTrue(any(n.startswith("uf2: boot guard") for n in st["notes"]), st["notes"])

    def test_new_plugin_new_csound(self):
        st = self.run_app([("load", "user", "pearls"), None, "csound_stop", None], plugin_on_load="pearls")
        self.assertEqual(st["loads"][:2], [SAFE, ("user", "pearls")])
        self.assertEqual(st["csounds"], 2)          # the boot one, then a fresh one after the install

    def test_safe_instrument_failing_stops(self):
        st = self.run_app([])          # the safe instrument stops at once: no endless reloading
        self.assertEqual(st["loads"], [SAFE])
        self.assertTrue(any("it is the safe instrument, stopping" in n for n in st["notes"]), st["notes"])


class TestStickFolders(unittest.TestCase):
    """uf2_4: the stick's radio/ folder mirrored to /home/alarm/radio at every load, copying only what changed."""

    def setUp(self):
        self.d = tempfile.mkdtemp().replace("\\", "/") + "/"
        self.usb, self.home = self.d + "usb/", self.d + "home/"
        os.makedirs(self.usb)
        os.makedirs(self.home)

    def tearDown(self):
        shutil.rmtree(self.d)

    def put(self, name, data, when=1600000000):
        path = self.usb + "radio/" + name
        if not os.path.isdir(self.usb + "radio"):
            os.makedirs(self.usb + "radio")
        with open(path, "w") as f:
            f.write(data)
        os.utime(path, (when, when))

    def run_copy(self, free=lambda p: 10 ** 12):
        return stickfolders.copy_from_usb(self.usb, self.home, free=free)

    def card(self):
        return sorted(os.listdir(self.home + "radio")) if os.path.isdir(self.home + "radio") else None

    def test_no_folder_leaves_card_alone(self):
        self.assertEqual(self.run_copy(), [])
        self.assertIsNone(self.card())
        os.makedirs(self.home + "radio")
        open(self.home + "radio/old.wav", "w").close()
        self.assertEqual(self.run_copy(), [])
        self.assertEqual(self.card(), ["old.wav"])

    def test_copies_audio_only_then_nothing_until_changed(self):
        self.put("a.wav", "aaaa")
        self.put("B.FLAC", "bb")
        self.put("notes.txt", "x")
        log = self.run_copy()
        self.assertEqual(sorted(log), ["radio/: copied B.FLAC", "radio/: copied a.wav"])
        self.assertEqual(self.card(), ["B.FLAC", "a.wav"])
        self.assertEqual(self.run_copy(), [])                     # second load: nothing copied
        self.put("a.wav", "aaaa", when=1700000000)                # same size, new date
        self.assertEqual(self.run_copy(), ["radio/: copied a.wav"])
        self.put("a.wav", "changed!", when=1700000000)            # new size
        self.assertEqual(self.run_copy(), ["radio/: copied a.wav"])
        with open(self.home + "radio/a.wav") as f:
            self.assertEqual(f.read(), "changed!")

    def test_removed_from_stick_removed_from_card(self):
        self.put("a.wav", "a")
        self.put("b.wav", "b")
        self.run_copy()
        os.remove(self.usb + "radio/a.wav")
        self.assertEqual(self.run_copy(), ["radio/: removed a.wav"])
        self.assertEqual(self.card(), ["b.wav"])
        os.remove(self.usb + "radio/b.wav")                       # an empty folder empties the copy
        self.run_copy()
        self.assertEqual(self.card(), [])

    def test_low_space_refused(self):
        self.put("big.wav", "x" * 1000)
        log = stickfolders.copy_from_usb(self.usb, self.home, free=lambda p: 1500, min_free=1000)
        self.assertIn("NOT copied big.wav", log[0])
        self.assertEqual(self.card(), [])
        log = stickfolders.copy_from_usb(self.usb, self.home, free=lambda p: 2500, min_free=1000)
        self.assertEqual(log, ["radio/: copied big.wav"])

    def test_words_folder_mirrored_too(self):
        """uf2_10: words/ (murmur's banks) is mirrored the same way, beside radio/."""
        self.assertIn(("words", "words"), stickfolders.FOLDERS)
        self.put("st.wav", "s")
        os.makedirs(self.usb + "words")
        for n in ("murmur_1_voice.wav", "murmur_1_data.wav", "murmur_1_words.txt"):
            with open(self.usb + "words/" + n, "w") as f:
                f.write(n)
        log = self.run_copy()
        self.assertEqual(sorted(log), ["radio/: copied st.wav", "words/: copied murmur_1_data.wav",
                                       "words/: copied murmur_1_voice.wav"])
        self.assertEqual(sorted(os.listdir(self.home + "words")), ["murmur_1_data.wav", "murmur_1_voice.wav"])
        self.assertEqual(self.run_copy(), [])

    def test_records_folder_mirrored_too(self):
        """uf2_12: records/ (the turntable's records) is mirrored the same way, beside radio/ and words/."""
        self.assertIn(("records", "records"), stickfolders.FOLDERS)
        os.makedirs(self.usb + "records")
        for n in ("break.wav", "notes.txt"):
            with open(self.usb + "records/" + n, "w") as f:
                f.write(n)
        log = self.run_copy()
        self.assertEqual(log, ["records/: copied break.wav"])
        self.assertEqual(os.listdir(self.home + "records"), ["break.wav"])
        self.assertEqual(self.run_copy(), [])

    def put_display(self, name, data="x", when=1600000000):
        path = self.usb + "display/" + name
        if not os.path.isdir(os.path.dirname(path)):
            os.makedirs(os.path.dirname(path))
        with open(path, "w") as f:
            f.write(data)
        os.utime(path, (when, when))

    def card_tree(self):
        return stickfolders.files_in(self.home + "display") if os.path.isdir(self.home + "display") else None

    def test_display_mirrored_whole(self):
        """uf2_11: display/ (a program) is mirrored whole: subfolders, any file type; one summary line."""
        self.assertIn(("display", "display"), stickfolders.TREES)
        for n in ("start.sh", "nebdisplay.py", "nicknames.txt", "fonts/bold22.bin", "info/veil.map.txt",
                  "info/veil.help.txt", "__pycache__/nd_fb.cpython-311.pyc", "nd_fb.pyc", ".DS_Store"):
            self.put_display(n)
        self.assertEqual(self.run_copy(), ["display/: copied 6 files"])
        self.assertEqual(self.card_tree(), ["nebdisplay.py", "nicknames.txt", "start.sh", "fonts/bold22.bin",
                                            "info/veil.help.txt", "info/veil.map.txt"])
        self.assertEqual(self.run_copy(), [])                                 # unchanged: nothing copied
        self.put_display("info/veil.map.txt", "new", when=1700000000)
        self.assertEqual(self.run_copy(), ["display/: copied 1 file"])
        with open(self.home + "display/info/veil.map.txt") as f:
            self.assertEqual(f.read(), "new")

    def test_display_removals(self):
        """Files gone from the stick's display/ go from the card, with folders left empty and cut-short copies."""
        for n in ("start.sh", "fonts/a.bin", "info/x.map.txt"):
            self.put_display(n)
        self.run_copy()
        open(self.home + "display/info/y.map.txt.part", "w").close()          # a copy cut short by a power-off
        os.remove(self.usb + "display/fonts/a.bin")
        os.remove(self.usb + "display/info/x.map.txt")
        self.assertEqual(self.run_copy(), ["display/: removed 3 files"])
        self.assertEqual(self.card_tree(), ["start.sh"])
        self.assertEqual(sorted(os.listdir(self.home + "display")), ["start.sh"])
        shutil.rmtree(self.usb + "display")                                   # no display/ on the stick: kept
        self.assertEqual(self.run_copy(), [])
        self.assertEqual(self.card_tree(), ["start.sh"])

    def test_display_low_space(self):
        self.put_display("start.sh", "x" * 1000)
        log = stickfolders.copy_from_usb(self.usb, self.home, free=lambda p: 1500, tree_min_free=1000)
        self.assertEqual(len(log), 1)
        self.assertIn("display/: NOT copied start.sh", log[0])

    def test_display_low_space_one_line(self):
        # uf2_14: many files the card has no room for make one summary line (the module logged ~180 a load)
        for i in range(40):
            self.put_display("info/f%02d.txt" % i, "x" * 1000)
        log = stickfolders.copy_from_usb(self.usb, self.home, free=lambda p: 1500, tree_min_free=1000)
        self.assertEqual(log, ["display/: NOT copied 40 files (0 MB): the card would have less than 0 MB free"])

    def test_display_keeps_a_smaller_reserve(self):
        # uf2_14: display/ needs only TREE_MIN_FREE (50 MB) left, not the 300 MB kept for the audio folders
        self.put_display("start.sh", "x" * 1000)
        self.put("a.wav", "a" * 1000)
        mb = 1024 * 1024
        log = stickfolders.copy_from_usb(self.usb, self.home, free=lambda p: 100 * mb)
        self.assertIn("display/: copied 1 file", log)
        self.assertTrue(any(l.startswith("radio/: NOT copied a.wav") for l in log), log)
        self.assertEqual((stickfolders.MIN_FREE, stickfolders.TREE_MIN_FREE), (300 * mb, 50 * mb))

    def test_samples_tree(self):
        # uf2_15: samples/<instrument>/ mirrored whole, audio files only, keeping MIN_FREE (not the display's 50 MB)
        def put_s(rel, data="x"):
            path = self.usb + "samples/" + rel
            if not os.path.isdir(os.path.dirname(path)):
                os.makedirs(os.path.dirname(path))
            with open(path, "w") as f:
                f.write(data)
            os.utime(path, (1600000000, 1600000000))
        for rel in ("clarinet/C4_v1.wav", "clarinet/C4_v2.wav", "clarinet/notes.txt", "piano/A0.FLAC", ".hidden.wav"):
            put_s(rel)
        log = stickfolders.copy_from_usb(self.usb, self.home, free=lambda p: 10 ** 12)
        self.assertIn("samples/: copied 3 files", log)
        got = sorted(os.path.relpath(os.path.join(r, f), self.home + "samples").replace(os.sep, "/")
                     for r, ds, fs in os.walk(self.home + "samples") for f in fs)
        self.assertEqual(got, ["clarinet/C4_v1.wav", "clarinet/C4_v2.wav", "piano/A0.FLAC"])
        self.assertFalse(any(l.startswith("samples/") for l in
                             stickfolders.copy_from_usb(self.usb, self.home, free=lambda p: 10 ** 12)))  # unchanged
        shutil.rmtree(self.usb + "samples/piano")                                  # an instrument gone
        log = stickfolders.copy_from_usb(self.usb, self.home, free=lambda p: 10 ** 12)
        self.assertIn("samples/: removed 1 file", log)
        self.assertFalse(os.path.isdir(self.home + "samples/piano"))
        put_s("clarinet/D4_v1.wav", "y" * 1000)                                   # short of room: the audio reserve
        mb = 1024 * 1024
        log = stickfolders.copy_from_usb(self.usb, self.home, free=lambda p: 100 * mb)
        self.assertTrue(any(l.startswith("samples/: NOT copied clarinet/D4_v1.wav") and "300 MB" in l for l in log), log)

    def test_midi_tree(self):
        # uf2_17: midi/ (sc_mainspring's MIDI files) mirrored whole, .mid / .midi only, keeping TREE_MIN_FREE
        self.assertIn(("midi", "midi"), stickfolders.MIDI_TREES)
        def put_m(rel, data="MThd"):
            path = self.usb + "midi/" + rel
            if not os.path.isdir(os.path.dirname(path)):
                os.makedirs(os.path.dirname(path))
            with open(path, "w") as f:
                f.write(data)
            os.utime(path, (1600000000, 1600000000))
        for rel in ("waltz.mid", "Song.MIDI", "notes.txt", "a.wav", "set2/b.mid", ".hidden.mid"):
            put_m(rel)
        log = stickfolders.copy_from_usb(self.usb, self.home, free=lambda p: 10 ** 12)
        self.assertIn("midi/: copied 3 files", log)
        got = sorted(os.path.relpath(os.path.join(r, f), self.home + "midi").replace(os.sep, "/")
                     for r, ds, fs in os.walk(self.home + "midi") for f in fs)
        self.assertEqual(got, ["Song.MIDI", "set2/b.mid", "waltz.mid"])
        self.assertFalse(any(l.startswith("midi/") for l in
                             stickfolders.copy_from_usb(self.usb, self.home, free=lambda p: 10 ** 12)))  # unchanged
        os.remove(self.usb + "midi/waltz.mid")
        log = stickfolders.copy_from_usb(self.usb, self.home, free=lambda p: 10 ** 12)
        self.assertIn("midi/: removed 1 file", log)
        mb = 1024 * 1024
        put_m("c.mid", "y" * 1000)                          # 100 MB free is plenty for MIDI (the 50 MB reserve)
        log = stickfolders.copy_from_usb(self.usb, self.home, free=lambda p: 100 * mb)
        self.assertIn("midi/: copied 1 file", log)

    def test_never_raises(self):
        self.put("a.wav", "a")
        open(self.d + "blocker", "w").close()             # home is a file: the copy cannot make its folder
        log = stickfolders.copy_from_usb(self.usb, self.d + "blocker", free=lambda p: 10 ** 12)
        self.assertIn("copy failed", log[0])
        self.assertTrue(all(isinstance(l, str) for l in log))

    def test_fileloader_calls_it(self):
        with open(os.path.join(py2shim.SRC, "fileloader.py")) as f:
            src = f.read()
        self.assertIn("import stickfolders", src)
        self.assertIn("stickfolders.copy_from_usb()", src)


class TestCsPlugins(unittest.TestCase):
    """The private Csound plugin folder. Links are faked as small files holding their target (no symlinks on the
    Windows test machine)."""

    def setUp(self):
        self.d = tempfile.mkdtemp().replace("\\", "/") + "/"
        self.stock, self.farm, self.usb = self.d + "stock/", self.d + "farm/", self.d + "usb/"
        for d in (self.stock, self.usb):
            os.makedirs(d)
        for n in ("libstdopcod.so", "librtalsa.so"):
            open(self.stock + n, "w").close()
        os.makedirs(self.farm)
        self.checks = []

    def tearDown(self):
        shutil.rmtree(self.d)

    def link(self, target, path):
        with open(path, "w") as f:
            f.write(target)

    def readlink(self, path):
        with open(path) as f:
            return f.read()

    def put_usb(self, name, data):
        with open(self.usb + name, "w") as f:
            f.write(data)

    def check_ok(self, path):
        self.checks.append(os.path.basename(path))
        return True, "OK: fine"

    def install(self, check=None):
        return csplugins.install_from_usb(self.usb, self.farm, self.stock, check or self.check_ok, self.link,
                                          self.readlink)

    def test_nothing_installed_keeps_stock(self):
        env = {"OPCODE6DIR64": "left over"}
        self.assertFalse(csplugins.activate(self.stock, self.farm, env, self.readlink))
        self.assertNotIn("OPCODE6DIR64", env)
        self.assertEqual(self.install(), [])            # no csound_plugins folder content on the stick

    def test_install_links_and_activate(self):
        self.put_usb("libpearls.so", "v1")
        g = csplugins.generation
        log = self.install()
        self.assertEqual(self.checks, ["libpearls.so"])
        self.assertEqual(csplugins.generation, g + 1)
        self.assertIn("installed", log[0])
        self.assertEqual(self.readlink(self.farm + "libstdopcod.so"), self.stock + "libstdopcod.so")
        self.assertEqual(self.readlink(self.farm + "libpearls.so"), self.farm + "extra/libpearls.so")
        env = {}
        self.assertTrue(csplugins.activate(self.stock, self.farm, env, self.readlink))
        self.assertEqual(env["OPCODE6DIR64"], self.farm)
        self.assertEqual(self.install(), [])            # same file again: not re-checked
        self.assertEqual(self.checks, ["libpearls.so"])

    def test_failed_check_not_retried_until_changed(self):
        self.put_usb("libpearls.so", "bad")
        log = self.install(lambda p: (self.checks.append("x") or False, "FAIL: no output"))
        self.assertIn("NOT installed", log[0])
        self.assertFalse(os.path.exists(self.farm + "extra/libpearls.so"))
        self.assertFalse(csplugins.activate(self.stock, self.farm, {}, self.readlink))
        self.assertEqual(self.install(lambda p: (self.checks.append("x") or False, "FAIL")), [])
        self.assertEqual(self.checks, ["x"])            # not retried
        self.put_usb("libpearls.so", "fixed")
        self.assertIn("installed", self.install()[0])

    def test_incomplete_farm_is_not_used(self):
        self.put_usb("libpearls.so", "v1")
        self.install()
        open(self.stock + "libnew.so", "w").close()     # a stock plugin the farm doesn't link yet
        self.assertFalse(csplugins.activate(self.stock, self.farm, {}, self.readlink))
        csplugins.build_farm(self.stock, self.farm, self.link, self.readlink)
        self.assertTrue(csplugins.activate(self.stock, self.farm, {}, self.readlink))
        os.remove(self.stock + "librtalsa.so")          # a stale link is removed
        csplugins.build_farm(self.stock, self.farm, self.link, self.readlink)
        self.assertFalse(os.path.exists(self.farm + "librtalsa.so"))


class FakeComm(object):
    def __init__(self, state=0.0):
        self.state = state

    def update(self): pass

    def getState(self): return self.state


class TestPearlsHooks(unittest.TestCase):
    """Pearls' controlhandler config keys and LED feedback, in the real controlhandler.py / ui.py."""

    class Cfg(dict):
        def has_key(self, k): return k in self

    def make(self, cfg):
        py2shim.load("filehandler")
        ch_mod = py2shim.load("controlhandler")
        ui_mod = py2shim.load("ui")
        pdsender.PdSend.sport = 1
        py2shim.FakeControlChannel.script = {}
        try:
            ch = ch_mod.ControlHandler(object(), 0, cfg, instr="pearls", bank="user")
        finally:
            pdsender.PdSend.sport = 3000
        return ch, ui_mod.UserInterface(ch)

    def test_config_keys(self):
        ch, _ = self.make(self.Cfg({"ignoregate": ["freeze", "reset"], "ignorealtgate": ["reset", "file"],
                                    "eol": ["engine"], "ui": ["pearls"]}))
        self.assertTrue(ch.channeldict["freeze"].ignore_gate)
        self.assertTrue(ch.channeldict["reset"].ignore_gate)
        self.assertFalse(getattr(ch.channeldict["record"], "ignore_gate", False))
        self.assertTrue(ch.altchanneldict["reset_alt"].ignore_gate)
        self.assertTrue(ch.altchanneldict["file_alt"].ignore_gate)
        self.assertTrue(ch.eol_from_engine)
        self.assertIsNotNone(ch.pearls_quality_comm)
        ch.eol_comm = None                       # would raise if handleEndOfLoop touched it
        ch.handleEndOfLoop()

    def test_inactive_for_other_instruments(self):
        ch, ui = self.make(self.Cfg({}))
        self.assertFalse(ch.eol_from_engine)
        self.assertIsNone(ch.pearls_quality_comm)
        ui.update_pearls_leds()                  # no-op

    def test_leds(self):
        ch, ui = self.make(self.Cfg({"ui": ["pearls"]}))
        for name, state in (("quality", 2), ("seedled", 0.5), ("frozen", 1), ("clock", 1), ("io", 3), ("scale", 0)):
            setattr(ch, "pearls_%s_comm" % name, FakeComm(state))
        ui.now = 100000
        ui.update_pearls_leds()
        led = py2shim.FakeLedDriver.last
        self.assertEqual(led.buttons["reset"], 0.15)           # seed LED dim: locked and idle
        self.assertEqual(led.buttons["freeze"], 1.0)
        self.assertEqual(led.buttons["record"], 1.0)
        self.assertEqual(led.rgb["pitch_pos"][:3], (0, 0, 4095))   # io 3 = saved: blue


SAFE = ("factory", "a_granularlooper")

class CaptureSend(displaysender.DisplaySend):
    """The real sender, with the UDP send captured and decoded by the display's parser."""

    def __init__(self, **kw):
        displaysender.DisplaySend.__init__(self, **kw)
        self.t = 1000.0
        self.clock = lambda: self.t
        self.packets = []

    def send(self, messages):
        if messages and self.enabled:
            self.packets.append(nd_status.parse(displaysender.bundle(messages)))

    def got(self):
        out = {}
        for p in self.packets:
            for addr, args in p:
                out[addr] = args
        self.packets = []
        return out


class TestDisplaySender(unittest.TestCase):
    """uf2_6: status messages for the companion display, from the real controlhandler + ui (stubbed hardware)."""

    def setUp(self):
        TestSelector.setUp(self)
        self.ch.pdSock = FakePdSock()
        self.ch.enterPureDataMode()
        self.ch.getEditFunctionFlag = lambda name: False
        py2shim.FakeControlChannel.script = {}
        py2shim.FakeControlChannel.pickup = {}
        self.s = CaptureSend()

    def tearDown(self):
        py2shim.FakeControlChannel.pickup = {}
        TestSelector.tearDown(self)

    def tick(self, n=1):
        TestSelector.tick(self, n)

    def test_osc_matches_the_display(self):
        m = displaysender.osc("/fw/instr", ["puredata", "07_p"])
        self.assertEqual(nd_status.parse(m), [("/fw/instr", ["puredata", "07_p"])])
        m = displaysender.osc("/fw/select", ["user", 2, -1, "a", "b"])
        self.assertEqual(nd_status.parse(m), [("/fw/select", ["user", 2, -1, "a", "b"])])
        st = nd_status.State()
        st.apply(nd_status.parse(displaysender.osc("/fw/main", [0.5] * 24)), now=1.0)
        self.assertEqual(st.main["blend"], (0.5, 0.5, 0.5))

    def test_first_tick_sends_everything(self):
        self.s.tick(self.ch, self.ui)
        got = self.s.got()
        self.assertEqual(got["/fw/instr"], ["puredata", "07_p"])
        self.assertEqual(got["/fw/layer"], ["main"])
        self.assertEqual(len(got["/fw/main"]), 24)
        self.assertEqual(len(got["/fw/alt"]), 16)
        self.assertEqual(got["/fw/held"], [""])
        self.assertEqual(len(got["/fw/leds"]), 5)
        self.assertEqual(got["/fw/wait"], [0] * 16)
        self.assertNotIn("/fw/select", got)

    def test_throttle_changes_and_refresh(self):
        self.s.tick(self.ch, self.ui)
        self.s.got()
        self.s.t += 0.05
        self.assertEqual(self.s.tick(self.ch, self.ui), 0)                 # within 0.1 s: nothing read or sent
        self.s.t += 0.06
        self.assertEqual(self.s.tick(self.ch, self.ui), 0)                 # nothing changed: nothing sent
        self.ch.channeldict["size"].setValue(0.9)
        self.s.t += 0.1
        self.s.tick(self.ch, self.ui)
        got = self.s.got()
        self.assertEqual(list(got), ["/fw/main"])                          # only what changed
        self.assertAlmostEqual(got["/fw/main"][3 * 3], 0.9, places=5)      # size = the 4th knob, effective
        self.s.t += 1.0
        self.s.tick(self.ch, self.ui)
        self.assertEqual(len(self.s.got()), 7)                             # the 1 s refresh: everything

    def test_layers_and_leds(self):
        self.ch.enterSecondaryMode()
        self.s.tick(self.ch, self.ui)
        self.assertEqual(self.s.got()["/fw/layer"], ["alt"])
        self.ch.altchanneldict["speed_alt"].setValue(16)
        self.s.t += 0.2
        self.s.tick(self.ch, self.ui)
        self.assertEqual(self.s.got()["/fw/alt"][2], 0.5)                  # input gain 16 of 32 -> 0.5
        self.ch.enterPureDataMode()
        self.ch.channeldict["freeze"].setValue(1)
        self.s.t += 0.2
        self.s.tick(self.ch, self.ui)
        got = self.s.got()
        self.assertEqual(got["/fw/layer"], ["main"])
        self.assertEqual(got["/fw/leds"][4], 1.0)                          # Freeze latched

    def test_selector(self):
        self.ch.enterInstrSelMode()
        self.tick()
        self.s.tick(self.ch, self.ui)
        got = self.s.got()
        self.assertEqual(got["/fw/layer"], ["selector"])
        self.assertEqual(got["/fw/select"][:3], ["puredata", 1, 6])        # page 2 (0-based 1), 07_p is index 6
        self.assertEqual(got["/fw/select"][3:], self.pd)                   # every name, _helper hidden
        py2shim.FakeEncoderWorker.steps[(17, 27)] = 4                      # one page on
        self.tick(2)
        self.s.t += 0.2
        self.s.tick(self.ch, self.ui)
        self.assertEqual(self.s.got()["/fw/select"][1], 2)

    def test_held_is_the_knob_turned_last(self):
        t = self.s.t
        py2shim.FakeControlChannel.pickup = {"size": (t - 0.3, -0.2, 0.0), "start": (t - 0.1, 0.1, 0.0),
                                             "blend": (t - 0.05, None, 0.0)}    # blend: not held
        self.s.tick(self.ch, self.ui)
        self.assertEqual(self.s.got()["/fw/held"], ["start"])
        py2shim.FakeControlChannel.pickup = {"start": (t - 2.0, 0.1, 0.0)}      # stopped turning long ago
        self.s.t += 0.2
        self.s.tick(self.ch, self.ui)
        self.assertEqual(self.s.got()["/fw/held"], [""])

    def test_disabled_and_broken_never_raise(self):
        off = CaptureSend(enabled=False)
        off.tick(self.ch, self.ui)
        off.event("user", "x", "loading")
        self.assertEqual(off.packets, [])

        class Broken(object):
            def mode(self):
                raise RuntimeError("boom")
        self.assertEqual(self.s.tick(Broken(), None), 0)                   # swallowed
        real = displaysender.DisplaySend()
        real.sock = object()                                               # sendto would fail
        real.send([displaysender.osc("/fw/layer", ["main"])])              # swallowed

    def test_events(self):
        self.s.event("user", "025_tangle", "loading")
        self.assertEqual(self.s.got(), {"/fw/instr": ["user", "025_tangle"], "/fw/state": ["loading"]})

    def test_ui_update_calls_the_sender(self):
        calls = []
        keep = displaysender._instance
        displaysender._instance = type("S", (), {"tick": lambda self, ch, ui: calls.append(ui)})()
        try:
            self.tick(3)
        finally:
            displaysender._instance = keep
        self.assertEqual(len(calls), 3)
        self.assertIs(calls[0], self.ui)

    def test_real_udp(self):
        rx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        rx.bind(("127.0.0.1", 0))
        rx.settimeout(2)
        s = displaysender.DisplaySend(ports=(rx.getsockname()[1],))
        s.tick(self.ch, self.ui)
        msgs = nd_status.parse(rx.recv(65536))
        rx.close()
        s.sock.close()
        self.assertIn("/fw/main", [a for a, _ in msgs])


    def test_end_to_end_with_the_display(self):
        # the real firmware sender (real controlhandler + ui) -> the real display program on a fake screen. The
        # hardware stubs replace numpy; the display needs the real one, so it is loaded with it, then put back
        import importlib
        stub = sys.modules.pop("numpy", None)
        try:
            importlib.import_module("numpy")
            for m in ("nd_font", "nd_canvas", "nd_fb", "nd_pages", "nebdisplay"):
                sys.modules.pop(m, None)
            import nebdisplay
            import nd_fb
        finally:
            real = sys.modules.get("numpy")
            if stub is not None:
                sys.modules["numpy"] = stub
        nebdisplay.LOG = os.path.join(self.root, "display_log.txt")

        class NoBoot(object):
            def check(self):
                return None
        fb = nd_fb.ArrayFB()
        app = nebdisplay.App(fb, running=NoBoot(), dirs={})
        def feed():
            for p in self.s.packets:
                app.state.apply(p, now=self.s.t)
            self.s.packets = []
            app.step(self.s.t)
        self.s.event("puredata", "07_p", "running")
        self.s.tick(self.ch, self.ui)
        feed()
        self.assertEqual((app.state.bank, app.state.instr), ("puredata", "07_p"))
        self.assertEqual(app.page[0], "knob")
        self.assertEqual(len(app.state.main), 8)
        self.ch.enterInstrSelMode()
        self.tick()
        self.s.t += 0.2
        self.s.tick(self.ch, self.ui)
        feed()
        self.assertEqual(app.page[0], "select")
        self.assertEqual(app.state.select[3], self.pd)
        self.assertNotEqual(int(fb.pixels[30, 40]), 0)

    def test_a_broken_display_module_cannot_stop_the_firmware(self):
        # nebulae.py, ui.py and fileloader.py import displaysender inside try/except and call it guarded
        for name in ("nebulae", "ui", "fileloader"):
            with open(os.path.join(py2shim.SRC, name + ".py")) as f:
                src = f.read()
            lines = src.split(chr(10))
            k = lines.index("    import displaysender        # uf2_6: the companion display")
            self.assertEqual(lines[k - 1], "try:", name)
            self.assertIn("    displaysender = None", src, name)
        with open(os.path.join(py2shim.SRC, "nebulae.py")) as f:
            src = f.read()
        body = src[src.index("def display_event"):src.index("class Nebulae")]
        self.assertIn("displaysender.get().event(", body)                  # not itself
        self.assertEqual(src.count("displaysender.get()"), 1)              # every other call goes through it

    def test_a_still_panel_sends_nothing(self):
        # the pot and the raw CV wobble by a step: rounded to whole percent, they don't make packets
        start = self.ch.channeldict["start"]
        wobble = [0.401, 0.402, 0.399, 0.4]
        cvs = [0.001, -0.002, 0.0, 0.002]
        start.getPotValue = lambda: wobble[0]
        start.getCVValue = lambda: cvs[0]
        self.s.tick(self.ch, self.ui)
        self.s.got()
        for i in range(1, 4):
            wobble[0], cvs[0] = wobble[i], cvs[i]
            self.s.t += 0.15
            self.assertEqual(self.s.tick(self.ch, self.ui), 0)
        start.getCVValue = lambda: 0.25                                    # a real CV: sent
        self.s.t += 0.15
        self.s.tick(self.ch, self.ui)
        self.assertEqual(self.s.got()["/fw/main"][2 * 3 + 2], 0.25)       # start = 3rd knob, its cv

    def test_wait_flags(self):
        self.ch.channeldict["start"].isResisting = lambda: True            # held after a layer change
        self.ch.altchanneldict["blend_alt"].isResisting = lambda: True     # an alt knob not yet picked up
        self.s.tick(self.ch, self.ui)
        wait = self.s.got()["/fw/wait"]
        self.assertEqual(wait[2], 1)                                       # main start (3rd knob)
        self.assertEqual(wait[8 + 7], 1)                                   # alt blend (8th)
        self.assertEqual(sum(wait), 2)

    def test_a_short_press_is_remembered(self):
        self.s.tick(self.ch, self.ui)
        self.s.got()
        reset = self.ch.channeldict["reset"]
        self.s.t += 0.02
        reset.setValue(1)                                                  # a 10 ms trigger between packets
        self.s.tick(self.ch, self.ui)
        reset.setValue(0)
        self.s.t += 0.02
        self.s.tick(self.ch, self.ui)
        self.s.t += 0.08
        self.s.tick(self.ch, self.ui)                                      # the packet: Reset was lit
        self.assertEqual(self.s.got()["/fw/leds"][3], 1.0)
        self.s.t += 0.11
        self.s.tick(self.ch, self.ui)                                      # and off again in the next
        self.assertEqual(self.s.got()["/fw/leds"][3], 0.0)

    def test_a_waiting_alt_knob_sends_its_held_value(self):
        # after a load: the alt channel's reading is stale (it showed ~100 %), but it holds its reset default; the
        # sender reports that (knob + gap, as the LED guide), and the knob position for the ball
        size = self.ch.altchanneldict["size_alt"]
        size.setValue(0.97)                                                # the stale reading
        size.getPotValue = lambda: 0.6                                     # the knob
        size.pickupState = lambda: (self.s.t - 0.2, -0.6, 0.0)            # held 0.6 below the knob: at 0
        self.s.tick(self.ch, self.ui)
        alt = self.s.got()["/fw/alt"]
        self.assertAlmostEqual(alt[3 * 2], 0.0, places=3)                  # size = 4th knob: its held value
        self.assertAlmostEqual(alt[3 * 2 + 1], 0.6, places=2)              # and where the knob is
        size.pickupState = lambda: (self.s.t, None, self.s.t)              # picked up: its own value again
        size.setValue(0.6)
        self.s.t += 0.2
        self.s.tick(self.ch, self.ui)
        self.assertAlmostEqual(self.s.got()["/fw/alt"][3 * 2], 0.6, places=3)

class TestDisplayLaunch(unittest.TestCase):
    def setUp(self):
        self.usb = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.usb, "display"))
        self.calls = []

    def tearDown(self):
        shutil.rmtree(self.usb)

    def run_(self, code):
        def run(cmd, **kw):
            self.calls.append(cmd)
            return code
        return run

    def script(self):
        open(os.path.join(self.usb, "display", "start.sh"), "w").close()

    def test_no_folder_or_option_off(self):
        self.assertEqual(displaysender.launch_from_usb(self.usb, True, self.run_(0), False), [])   # no start.sh
        self.script()
        self.assertEqual(displaysender.launch_from_usb(self.usb, False, self.run_(0), False), [])  # display = 0
        self.assertEqual(self.calls, [])

    def test_already_running(self):
        self.script()
        self.assertEqual(displaysender.launch_from_usb(self.usb, True, self.run_(0), True), [])
        self.assertEqual(self.calls, [])

    def test_starts_it_bounded(self):
        self.script()
        lines = displaysender.launch_from_usb(self.usb, True, self.run_(0), False)
        self.assertEqual(lines, ["display: started (display_report.txt on the stick)"])
        cmd = self.calls[0]
        self.assertEqual(cmd[:2], ["timeout", "40"])
        self.assertIn("M=0", cmd[-1])                                      # the stick stays mounted for the loader
        self.assertIn("/dev/shm/nd_start.sh", cmd[-1])

    def test_failure_is_a_log_line(self):
        self.script()
        lines = displaysender.launch_from_usb(self.usb, True, self.run_(124), False)
        self.assertIn("did not start, exit 124", lines[0])

    def test_is_running_asks_systemd(self):
        self.assertTrue(displaysender.is_running(self.run_(0)))
        self.assertFalse(displaysender.is_running(self.run_(3)))
        self.assertEqual(self.calls[0], ["systemctl", "is-active", "-q", "nebdisplay"])

    def test_option(self):
        self.assertEqual(nebopts.get("display", "/nonexistent"), 1.0)


class TestDisplayLaunchCard(unittest.TestCase):
    """uf2_11: without display/ on the stick (or without the stick) the card's copy starts, once per boot."""

    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.usb = os.path.join(self.d, "usb") + "/"
        self.card = os.path.join(self.d, "card") + "/"
        os.makedirs(self.usb)
        os.makedirs(self.card)
        self.calls = []
        displaysender._card_tried[0] = False

    def tearDown(self):
        shutil.rmtree(self.d)
        displaysender._card_tried[0] = False

    def run_(self, code):
        def run(cmd, **kw):
            self.calls.append(cmd)
            return code
        return run

    def make(self, where):
        if not os.path.isdir(os.path.join(where, "display")) and where == self.usb:
            os.makedirs(os.path.join(where, "display"))
        open(os.path.join(where, "display", "start.sh") if where == self.usb else
             os.path.join(where, "start.sh"), "w").close()

    def launch(self, mounted, code=0, running=False, enabled=True):
        return displaysender.launch(mounted, self.usb, self.card, enabled, self.run_(code), running)

    def test_stick_copy_first(self):
        self.make(self.usb)
        self.make(self.card)
        lines = self.launch(True)
        self.assertEqual(lines, ["display: started (display_report.txt on the stick)"])
        self.assertIn(os.path.join(self.usb, "display/start.sh"), self.calls[0][-1])
        self.assertFalse(displaysender._card_tried[0])

    def test_no_stick_card_copy(self):
        self.make(self.card)
        lines = self.launch(False)
        self.assertEqual(lines, ["display: started from the card's copy (report: /dev/shm/display_report.txt)"])
        cmd = self.calls[0]
        self.assertEqual(cmd[:2], ["timeout", "40"])
        self.assertIn("cp '%sstart.sh' /dev/shm/nd_start.sh" % self.card, cmd[-1])
        self.assertIn("SRC='%s'" % self.card.rstrip("/"), cmd[-1])
        self.assertIn("USB=/dev/shm", cmd[-1])                 # an older start.sh fails in RAM, not on the card
        self.assertIn("OUT='/dev/shm/display_report.txt'", cmd[-1])
        self.assertIn("M=0", cmd[-1])

    def test_stick_without_display_folder(self):
        """A stick with no display/: the card's copy, and the report goes to the stick."""
        self.make(self.card)
        lines = self.launch(True)
        self.assertIn("started from the card's copy", lines[0])
        self.assertIn("OUT='%s'" % os.path.join(self.usb, "display_report.txt"), self.calls[0][-1])

    def test_once_per_boot(self):
        self.make(self.card)
        self.assertIn("did not start, exit 1", self.launch(False, code=1)[0])
        self.assertEqual(self.launch(False), [])               # nothing can change without the stick
        self.assertEqual(len(self.calls), 1)
        self.make(self.usb)                                    # the stick comes back: tried again from it
        self.assertEqual(self.launch(True), ["display: started (display_report.txt on the stick)"])

    def test_already_running_or_off_or_missing(self):
        self.assertEqual(self.launch(False), [])               # no card copy
        self.assertFalse(displaysender._card_tried[0])
        self.make(self.card)
        self.assertEqual(self.launch(False, enabled=False), [])
        self.assertEqual(self.launch(False, running=True), [])
        self.assertTrue(displaysender._card_tried[0])          # running: no need to ask systemd at every load
        self.assertEqual(self.calls, [])

    def test_never_raises(self):
        self.make(self.card)
        def boom(cmd, **kw):
            raise OSError("no sh")
        lines = displaysender.launch(False, self.usb, self.card, True, boom, False)
        self.assertIn("launcher error", lines[0])

    def test_fileloader_calls_it_both_ways(self):
        with open(os.path.join(py2shim.SRC, "fileloader.py")) as f:
            src = f.read()
        self.assertIn("displaysender.launch(True)", src)
        self.assertIn("displaysender.launch(False)", src)
        self.assertNotIn("launch_from_usb()", src)


class FakeClock(object):
    def __init__(self, t=1000.0):
        self.t = t

    def __call__(self):
        return self.t


class TestCrashWatch(unittest.TestCase):
    """uf2_9: crash and freeze reports (crashwatch.py)."""

    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.s = os.path.join(self.d, "neb_session.txt")
        self.stick = os.path.join(self.d, "stick")
        os.mkdir(self.stick)

    def tearDown(self):
        shutil.rmtree(self.d)

    def test_session_tells_a_crash_from_a_clean_switch(self):
        self.assertIsNone(crashwatch.app_start(self.s))                 # first start of a boot: nothing before
        crashwatch.set_state("loading", "csound", "user", "020_somnus", path=self.s)
        crashwatch.set_state("running", "csound", "user", "020_somnus", path=self.s)
        prev = crashwatch.app_start(self.s)                              # the app died while running
        self.assertEqual((prev["state"], prev["bank"], prev["instr"]), ("running", "user", "020_somnus"))
        crashwatch.set_state("loading", "puredata", "puredata", "03_gloop", path=self.s)
        self.assertEqual(crashwatch.app_start(self.s)["state"], "loading")   # died while loading
        crashwatch.set_state("exit", path=self.s)
        self.assertIsNone(crashwatch.app_start(self.s))                  # a clean exit
        crashwatch.set_state("watchdog", path=self.s)
        self.assertIsNone(crashwatch.app_start(self.s))                  # the watchdog reported it already
        self.assertEqual(crashwatch.read_session(self.s)["starts"], "5")
        self.assertEqual(crashwatch.read_session(self.s)["state"], "starting")
        died = crashwatch.app_start(self.s)                              # died during its own start
        self.assertEqual(crashwatch.doing(died), "starting up")
        self.assertIn("CRASH: the app died while starting up ?/? (?)", crashwatch.crash_report(died, runner=lambda c: ""))

    def test_set_state_keeps_the_instrument(self):
        crashwatch.app_start(self.s)
        crashwatch.set_state("running", "csound", "user", "007_morph", path=self.s)
        crashwatch.set_state("watchdog", path=self.s)
        d = crashwatch.read_session(self.s)
        self.assertEqual((d["state"], d["instr"], d["engine"]), ("watchdog", "007_morph", "csound"))

    def test_unwritable_never_raises(self):
        bad = os.path.join(self.d, "no", "such", "dir", "s.txt")
        self.assertIsNone(crashwatch.app_start(bad))
        self.assertFalse(crashwatch.set_state("running", "csound", "user", "x", path=bad))
        self.assertEqual(crashwatch.read_session(bad), {})

    def test_crash_report(self):
        clock = FakeClock(5000.0)
        prev = {"state": "running", "engine": "csound", "bank": "user", "instr": "020_somnus", "since": "4880"}
        cmds = []
        text = crashwatch.crash_report(prev, clock, lambda c: cmds.append(c) or "OUT(%s)\n" % c)
        self.assertIn("CRASH: the app died while running user/020_somnus (csound) (120 s since then)", text)
        self.assertIn("OUT(%s)" % crashwatch.JOURNAL_CMD, text)
        self.assertIn("OUT(%s)" % crashwatch.KERNEL_CMD, text)
        self.assertIn("journalctl -u nebulae", cmds[0])
        self.assertTrue(all(ord(ch) < 128 for ch in text))

    def test_write_report_appends_and_trims(self):
        calls = []
        for i in range(3):
            ok = crashwatch.write_report("\n" + "=" * 78 + "\nreport %d\n" % i + "x" * 100,
                                         lambda: calls.append("m"), lambda: calls.append("u"), self.stick, keep=10000)
            self.assertTrue(ok)
        with open(os.path.join(self.stick, crashwatch.REPORT_NAME)) as f:
            data = f.read()
        self.assertEqual([("report %d" % i) in data for i in range(3)], [True] * 3)
        self.assertEqual(calls, ["m", "u"] * 3)
        for i in range(3, 40):                                           # old reports go, whole ones are kept
            crashwatch.write_report("\n" + "=" * 78 + "\nreport %d\n" % i + "x" * 100, None, None, self.stick, keep=1000)
        with open(os.path.join(self.stick, crashwatch.REPORT_NAME)) as f:
            data = f.read()
        self.assertLessEqual(len(data), 1000)
        self.assertIn("report 39", data)
        self.assertNotIn("report 3\n", data)
        self.assertTrue(data.startswith("\n" + "=" * 78))

    def test_write_report_without_stick(self):
        self.assertFalse(crashwatch.write_report("x", None, None, os.path.join(self.d, "nostick")))

    def test_write_report_needs_the_stick_mounted(self):
        # /mnt/memory is an empty folder on the card without a stick: never write there
        old = crashwatch.STICK_DIR
        crashwatch.STICK_DIR = self.stick
        try:
            self.assertFalse(crashwatch.write_report("x", None, None, self.stick))
            self.assertFalse(os.path.exists(os.path.join(self.stick, crashwatch.REPORT_NAME)))
        finally:
            crashwatch.STICK_DIR = old

    def test_run_never_raises(self):
        out = crashwatch.run("this-command-does-not-exist-xyz")
        self.assertTrue(isinstance(out, str))

    def dog(self, clock, reports, exits, **k):
        return crashwatch.Watchdog(report=reports.append, exit=exits.append, clock=clock, stall_s=10.0,
                                   runner=lambda c: "", cpu=lambda: "  (cpu)", session=self.s,
                                   engine_stall_s=k.pop("engine_stall_s", 10.0), **k)

    def test_watchdog_control_loop_stall(self):
        clock, reports, exits = FakeClock(), [], []
        w = self.dog(clock, reports, exits)
        self.assertIsNone(w.check())                                     # not armed: never
        clock.t += 100
        self.assertIsNone(w.check())
        w.arm("puredata", "puredata", "03_gloop")
        for _ in range(50):                                              # a loop beating every 5 ms... or 2 s
            clock.t += 2.0
            w.beat()
            self.assertIsNone(w.check())
        clock.t += 9.9
        self.assertIsNone(w.check())
        clock.t += 0.2
        self.assertIn("control loop stopped", w.check())
        w.disarm()
        self.assertIsNone(w.check())                                     # disarmed (a switch): never

    def test_watchdog_engine_clock(self):
        clock, reports, exits = FakeClock(), [], []
        pos = [0]
        w = self.dog(clock, reports, exits)
        w.arm("csound", "user", "007_morph", progress=lambda: pos[0])
        for _ in range(30):                                              # 60 s at time 0: the stick's files loading
            clock.t += 2.0
            w.beat()
            self.assertIsNone(w.check())
        for _ in range(30):                                              # running
            clock.t += 2.0
            pos[0] += 96000
            w.beat()
            self.assertIsNone(w.check())
        for _ in range(5):                                               # the clock stops; the loop runs on
            clock.t += 2.0
            w.beat()
            self.assertIsNone(w.check())
        clock.t += 2.0
        w.beat()
        self.assertIn("audio engine's clock stopped at sample %d" % pos[0], w.check())

    def test_engine_default_allows_a_long_init(self):
        # the factory looper reads every file's right channel in instr 1 at 1 s: the clock has moved, then stops
        clock, pos = FakeClock(), [0]
        w = crashwatch.Watchdog(report=None, exit=lambda c: None, clock=clock, runner=lambda c: "",
                                cpu=lambda: "", session=self.s)
        self.assertEqual(w.engine_stall_s, 60.0)
        w.arm("csound", "factory", "a_granularlooper", progress=lambda: pos[0])
        for _ in range(3):
            clock.t += 0.5
            pos[0] += 24000
            w.beat()
            w.check()
        for _ in range(29):                                              # 58 s of loading files at i-time
            clock.t += 2.0
            w.beat()
            self.assertIsNone(w.check())
        clock.t += 3.0
        w.beat()
        self.assertIn("audio engine's clock stopped", w.check())

    def test_heartbeat_is_touched_while_healthy(self):
        hb = os.path.join(self.d, "hb")
        w = crashwatch.Watchdog(report=None, exit=lambda c: None, period=0.02, runner=lambda c: "", cpu=lambda: "",
                                session=self.s, heartbeat=hb)
        w.arm("csound", "user", "x")
        w.start()
        t0 = time.time()
        while time.time() - t0 < 0.5:
            w.beat()
            time.sleep(0.01)
        self.assertTrue(os.path.isfile(hb))
        self.assertLess(time.time() - os.path.getmtime(hb), 2.0)
        w.disarm()

    def test_start_last_resort(self):
        calls = []
        script = os.path.join(self.d, "lr.sh")
        p = crashwatch.start_last_resort(1234, script, os.path.join(self.d, "hb"), self.s, 30, "/mnt/memory", True,
                                         lambda args, **k: calls.append((args, k)) or "proc")
        self.assertEqual(p, "proc")
        self.assertEqual(calls[0][0], ["sh", script, "1234", os.path.join(self.d, "hb"), self.s, "30", "/mnt/memory",
                                       "1"])
        self.assertTrue(calls[0][1].get("close_fds"))
        with open(script) as f:
            sh = f.read()
        self.assertTrue(sh.startswith("#!/bin/sh"))
        self.assertTrue(all(ord(ch) < 128 for ch in sh))
        self.assertNotIn("[[", sh)                                       # no bash-only syntax
        self.assertIsNone(crashwatch.start_last_resort(1, os.path.join(self.d, "no", "dir", "x.sh")))

    @unittest.skipUnless(shutil.which("wsl"), "needs WSL")
    def test_last_resort_script_for_real(self):
        # the real script in WSL's sh against a dummy app (sleep): heartbeat stale -> report on the 'stick', killed
        script = os.path.join(self.d, "lr.sh")
        with open(script, "w", newline="\n") as f:
            f.write(crashwatch.LAST_RESORT_SH)
        wsl = "/mnt/" + script[0].lower() + script[2:].replace("\\", "/")
        # (a file, not sh -c: wsl.exe hands a command line to the default shell, which expands $P, $D)
        harness = os.path.join(self.d, "harness.sh")
        with open(harness, "w", newline="\n") as f:
            f.write('D=$(mktemp -d); sleep 300 & P=$!; printf "state=running\\ninstr=007_morph\\n" > $D/ses; '
                    'mkdir $D/stick; sh %s $P $D/hb $D/ses 1 $D/stick 0; wait $P; echo "EXIT=$?"; '
                    'cat $D/stick/neb_crash.txt; cat $D/stick/neb_log.txt; cat $D/ses; rm -rf $D\n' % wsl)
        hwsl = "/mnt/" + harness[0].lower() + harness[2:].replace("\\", "/")
        out = subprocess.run(["wsl", "-u", "andy", "--", "sh", hwsl], capture_output=True, text=True,
                             timeout=60).stdout
        self.assertIn("EXIT=137", out)                                   # killed with -9
        self.assertIn("FREEZE (last resort)", out)
        self.assertIn("instr=007_morph", out)
        self.assertIn("--- threads", out)
        self.assertIn("sleep", out)                                      # the dummy app's thread
        self.assertIn("uf2: freeze: the whole app stopped", out)
        self.assertIn("state=watchdog", out)

    def test_watchdog_progress_error_is_not_a_freeze(self):
        clock = FakeClock()
        w = self.dog(clock, [], [])

        def boom():
            raise RuntimeError("csound gone")
        w.arm("csound", "user", "x", progress=boom)
        for _ in range(20):
            clock.t += 2.0
            w.beat()
            self.assertIsNone(w.check())

    def test_fire_reports_marks_and_exits(self):
        clock, reports, exits = FakeClock(), [], []
        crashwatch.app_start(self.s)
        crashwatch.set_state("running", "csound", "user", "007_morph", path=self.s)
        w = self.dog(clock, reports, exits)
        w.arm("csound", "user", "007_morph")
        clock.t += 30
        w.fire(w.check())
        self.assertEqual(exits[0], crashwatch.EXIT_CODE)
        self.assertIn("FREEZE: user/007_morph (csound), armed 30 s: the control loop stopped", reports[0])
        self.assertIn("(cpu)", reports[0])
        self.assertIn("MainThread", reports[0])                          # where each Python thread is
        self.assertIsNone(w.check())                                     # fires once
        self.assertEqual(crashwatch.read_session(self.s)["state"], "watchdog")
        self.assertIsNone(crashwatch.app_start(self.s))                  # the restart is not a second report

    def test_watchdog_thread_end_to_end(self):
        reports, done = [], threading.Event()

        def exit_(code):
            done.set()
        w = crashwatch.Watchdog(report=reports.append, exit=exit_, stall_s=0.3, period=0.05,
                                runner=lambda c: "", cpu=lambda: "", session=self.s)
        w.arm("csound", "user", "x")
        self.assertTrue(w.start())
        self.assertTrue(done.wait(5.0))
        self.assertIn("FREEZE", reports[0])
        self.assertIn("crashwatch", reports[0])                          # its own thread's stack is in the report

    def test_backstop_exits_when_the_report_hangs(self):
        exits, gate = [], threading.Event()
        old = crashwatch.REPORT_TIMEOUT_S
        crashwatch.REPORT_TIMEOUT_S = 0.2
        try:
            w = crashwatch.Watchdog(report=lambda t: gate.wait(3.0), exit=exits.append, runner=lambda c: "",
                                    cpu=lambda: "", session=self.s)
            th = threading.Thread(target=w.fire, args=("test",))
            th.daemon = True
            th.start()
            time.sleep(0.6)
            self.assertEqual(exits, [crashwatch.EXIT_CODE])              # the backstop, while the report hangs
            gate.set()
            th.join(3.0)
        finally:
            crashwatch.REPORT_TIMEOUT_S = old

    def test_thread_cpu_reads_proc(self):
        task = os.path.join(self.d, "task")
        ticks = {"100": [10, 10], "101": [500, 550]}
        for tid in ticks:
            os.makedirs(os.path.join(task, tid))
            with open(os.path.join(task, tid, "wchan"), "w") as f:
                f.write("futex_wait" if tid == "100" else "0")

        def write(i):
            for tid, (a, b) in ticks.items():
                ut = (a, b)[i]
                rest = ["S" if tid == "100" else "R"] + ["0"] * 10 + [str(ut), "0"] + ["0"] * 30
                name = "python2" if tid == "100" else "csound perf"
                with open(os.path.join(task, tid, "stat"), "w") as f:
                    f.write("%s (%s) %s\n" % (tid, name, " ".join(rest)))
        write(0)
        txt = crashwatch.thread_cpu(task, 0.5, lambda s: write(1))
        lines = txt.splitlines()
        self.assertIn("tid 100 python2", lines[0])
        self.assertIn("state S cpu   0", lines[0])
        self.assertIn("futex_wait", lines[0])
        self.assertIn("tid 101 csound perf", lines[1])
        self.assertIn("cpu  50", lines[1])
        self.assertIn("BUSY", lines[1])
        self.assertNotIn("BUSY", lines[0])

    def test_option(self):
        self.assertEqual(nebopts.get("crash_watch", "/nonexistent"), 1.0)

    def test_nebulae_guards_every_call(self):
        # nebulae.py imports crashwatch inside try/except and calls it only through guarded helpers
        with open(os.path.join(py2shim.SRC, "nebulae.py")) as f:
            src = f.read()
        self.assertIn("try:\n    import crashwatch", src)
        body = src.split("def crash_check(self):")[1].split("\n    def watch_beat")[0]
        self.assertIn("except Exception:", body)
        for line in src.splitlines():
            if "crashwatch." in line and "import" not in line and not line.strip().startswith("#"):
                self.assertTrue(line.startswith("            ") or line.startswith("                "), line)


class TestBootClock(unittest.TestCase):
    """uf2_13 (experimental): neb_clock.txt sets /boot/config.txt's arm_freq, every load (the stock boot resets it)."""

    STOCK = os.path.join(os.path.dirname(py2shim.SRC), "localfiles", "config.txt")

    def setUp(self):
        self.d = tempfile.mkdtemp().replace("\\", "/") + "/"
        self.card, self.boot, self.usb = self.d + "neb_clock.txt", self.d + "config.txt", self.d + "usb/"
        os.makedirs(self.usb)
        shutil.copy(self.STOCK, self.boot)
        self.calls = []
        self.booted = 1200                      # the clock this boot started with

    def tearDown(self):
        shutil.rmtree(self.d)

    def put(self, path, text):
        with open(path, "w") as f:
            f.write(text)

    def run_vc(self, *args):
        self.calls.append(args)
        return {"measure_clock": "frequency(48)=%d" % (self.booted * 1000000 + 398464),
                "measure_temp": "temp=58.4'C", "get_throttled": "throttled=0x0",
                "get_config": "arm_freq=%d" % self.booted}[args[0]]

    def apply(self):
        return bootclock.apply(self.card, self.boot, self.STOCK, self.run_vc)

    def boot_text(self):
        with open(self.boot) as f:
            return f.read()

    def test_setting(self):
        self.assertEqual(bootclock.setting(self.card), (None, ""))     # no file: stock, silently
        for text, want in [("arm_freq = 1500\n", 1500), ("# try\narm_freq=900  # cooler\n", 900),
                           ("ARM_FREQ = 1300.0", 1300)]:
            self.put(self.card, text)
            self.assertEqual(bootclock.setting(self.card), (want, ""), text)
        self.put(self.card, "arm_freq = 2000")
        val, note = bootclock.setting(self.card)
        self.assertEqual(val, 1500)
        self.assertIn("outside 600-1500", note)
        self.put(self.card, "arm_freq = 300")
        self.assertEqual(bootclock.setting(self.card)[0], 600)
        self.put(self.card, "arm_freq = fast")
        self.assertEqual(bootclock.setting(self.card)[0], None)
        self.put(self.card, "#arm_freq = 1500\n")
        val, note = bootclock.setting(self.card)
        self.assertEqual(val, None)
        self.assertIn("no arm_freq", note)

    def test_only_the_arm_freq_line_changes(self):
        stock = self.boot_text()
        self.assertEqual(bootclock.boot_mhz(stock), 1200)
        new = bootclock.with_mhz(stock, 1500)
        diff = [(a, b) for a, b in zip(stock.splitlines(), new.splitlines()) if a != b]
        self.assertEqual(diff, [("arm_freq=1200", "arm_freq=1500")])
        self.assertEqual(len(stock.splitlines()), len(new.splitlines()))
        for keep in ("core_freq=400", "gpu_freq=75", "over_voltage=0", "#force_turbo=1"):
            self.assertIn(keep, new)
        self.assertEqual(bootclock.with_mhz("#arm_freq=1\ngpu_mem=16", 900), "#arm_freq=1\ngpu_mem=16\narm_freq=900\n")

    def test_set_hold_and_back_to_stock(self):
        self.assertEqual(self.apply(), [])                              # stock and no file: nothing at all
        self.assertEqual(self.calls, [])                                # (not even vcgencmd)
        self.put(self.card, "arm_freq = 1500\n")
        lines = self.apply()
        self.assertEqual(lines, ["clock: 1500 MHz written to %s (EXPERIMENTAL), from the next power-on" % self.boot,
                                 "clock: asked 1500 MHz, booted at 1200 MHz, running 1200 MHz, 58.4 C, no throttling"])
        self.assertEqual(bootclock.boot_mhz(self.boot_text()), 1500)
        self.assertFalse(os.path.exists(self.boot + ".neb"))
        self.assertEqual(len(self.apply()), 2)                          # same boot: still news
        self.booted = 1500                                              # power-on ...
        shutil.copy(self.STOCK, self.boot)                              # ... and the stock boot's reset
        lines = self.apply()                                            # written again without a word
        self.assertEqual(lines, ["clock: asked 1500 MHz, booted at 1500 MHz, running 1500 MHz, 58.4 C, no throttling"])
        self.assertEqual(bootclock.boot_mhz(self.boot_text()), 1500)
        self.assertEqual(len(self.apply()), 1)
        os.remove(self.card)
        lines = self.apply()
        self.assertEqual(lines, ["clock: no neb_clock.txt: stock 1200 MHz back in %s, from the next power-on" % self.boot])
        with open(self.STOCK) as f:
            self.assertEqual(self.boot_text(), f.read())                # byte for byte
        self.assertEqual(self.apply(), [])

    def test_bad_file_means_stock(self):
        self.put(self.boot, bootclock.with_mhz(self.boot_text(), 1500))
        self.put(self.card, "arm_freq = lots\n")
        lines = self.apply()
        self.assertIn("isn't a number", lines[0])
        self.assertIn("stock 1200 MHz back", lines[1])
        self.assertEqual(bootclock.boot_mhz(self.boot_text()), 1200)

    def test_never_raises(self):
        self.put(self.card, "arm_freq = 1500\n")
        lines = bootclock.apply(self.card, self.d + "nofolder/config.txt", self.STOCK, self.run_vc)
        self.assertIn("can't read", lines[-1])
        def boom(*a):
            raise RuntimeError("vc")
        lines = bootclock.apply(self.card, self.boot, self.STOCK, boom)
        self.assertIn("failed", lines[-1])

    def test_throttle_words(self):
        self.assertEqual(bootclock.throttle_words("0x0"), "")
        self.assertEqual(bootclock.throttle_words("0x50005"),
                         "under-voltage now, throttled now, under-voltage since boot, throttled since boot")
        self.assertEqual(bootclock.running(lambda *a: ""), "running clock unknown")
        self.assertIn("throttled 0x20000: clock capped since boot",
                      bootclock.running(lambda *a: "throttled=0x20000" if a[0] == "get_throttled" else ""))
        self.assertEqual(bootclock.booted_mhz(lambda *a: "arm_freq=1500"), 1500)
        self.assertEqual(bootclock.booted_mhz(lambda *a: ""), None)

    def test_mirror_from_stick(self):
        self.assertEqual(bootclock.copy_from_usb(self.usb, self.card, self.STOCK), [])
        self.assertFalse(os.path.exists(self.card))
        self.put(self.usb + "neb_clock.txt", "arm_freq = 1400\n")
        self.assertEqual(bootclock.copy_from_usb(self.usb, self.card, self.STOCK), [])
        self.assertEqual(bootclock.setting(self.card)[0], 1400)
        os.remove(self.usb + "neb_clock.txt")                           # deleted from the stick
        self.assertEqual(bootclock.copy_from_usb(self.usb, self.card, self.STOCK),
                         ["clock: neb_clock.txt gone from the stick: stock 1200 MHz from the next power-on"])
        self.assertFalse(os.path.exists(self.card))
        self.assertEqual(bootclock.copy_from_usb(self.usb, self.card, self.STOCK), [])     # said once

    def test_wired_in(self):
        with open(os.path.join(py2shim.SRC, "fileloader.py")) as f:
            src = f.read()
        self.assertEqual(src.count("bootclock.apply()"), 2)             # with and without the stick
        self.assertEqual(src.count("lines.extend(bootclock.copy_from_usb())"), 1)
        self.assertIn("config/neb_clock.txt", ufmigrate.CARRY)
        self.assertEqual((bootclock.MIN_MHZ, bootclock.MAX_MHZ), (600, 1500))


if __name__ == "__main__":
    unittest.main(verbosity=2)
