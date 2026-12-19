# bootclock.py (uf2_13, experimental CPU clock) under the module's own Python 2.7 on Linux (qemu-arm, from the SD
# image): tools/py2check.sh runs it as  python2.7 -B firmware/tests/py2_bootclock.py <firmware/src/.../nebulae>.
# On Linux the new boot file replaces the old one by rename (Windows, where test_firmware.py runs, can't), so this is
# where that path is exercised. Python 2 syntax on purpose.
import os, sys, shutil, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
import bootclock as bc

ok = [0, 0]


def check(name, cond, detail=""):
    ok[0 if cond else 1] += 1
    print "  %s %s %s" % ("PASS" if cond else "FAIL", name, detail)


booted = [1200]


def vc(*a):
    return {"measure_clock": "frequency(48)=1500398464", "measure_temp": "temp=58.4'C",
            "get_throttled": "throttled=0x50005", "get_config": "arm_freq=%d" % booted[0]}[a[0]]


d = tempfile.mkdtemp()
stock = os.path.join(sys.argv[1], "..", "localfiles", "config.txt")
boot, card, usb = os.path.join(d, "config.txt"), os.path.join(d, "neb_clock.txt"), os.path.join(d, "usb")
os.mkdir(usb)
shutil.copy(stock, boot)
stock_text = open(stock).read()

check("stock, no file: nothing", bc.apply(card, boot, stock, vc) == [])
open(os.path.join(usb, bc.USB_NAME), "w").write("arm_freq = 1500  # experiment\n")
bc.copy_from_usb(usb, card)
check("copied to the card", bc.setting(card) == (1500, ""), repr(bc.setting(card)))
ino = os.stat(boot).st_ino
lines = bc.apply(card, boot, stock, vc)
check("written", "1500 MHz written" in lines[0], repr(lines))
check("replaced by rename (new file)", os.stat(boot).st_ino != ino)
check("no temp left", not os.path.exists(boot + ".neb"))
check("one line changed", [l for l in open(boot).read().splitlines() if l not in stock_text.splitlines()]
      == ["arm_freq=1500"])
check("report", lines[1] == "clock: asked 1500 MHz, booted at 1200 MHz, running 1500 MHz, 58.4 C, throttled 0x50005: under-voltage now, "
      "throttled now, under-voltage since boot, throttled since boot", lines[1])
check("same boot: still news", len(bc.apply(card, boot, stock, vc)) == 2)
booted[0] = 1500
shutil.copy(stock, boot)                                     # next power-on: the stock boot's reset
lines = bc.apply(card, boot, stock, vc)
check("written again quietly after the reset", len(lines) == 1 and "booted at 1500" in lines[0]
      and bc.boot_mhz(open(boot).read()) == 1500, repr(lines))
os.remove(os.path.join(usb, bc.USB_NAME))
gone = bc.copy_from_usb(usb, card, stock)
check("gone from the card, said once", not os.path.exists(card) and len(gone) == 1
      and bc.copy_from_usb(usb, card, stock) == [], repr(gone))
lines = bc.apply(card, boot, stock, vc)
check("stock back", "stock 1200 MHz back" in lines[0] and open(boot).read() == stock_text, repr(lines))
check("real vcgencmd absent here: no crash", isinstance(bc.running(), str), bc.running())
shutil.rmtree(d)
print "bootclock: %d passed, %d failed (Python %s)" % (ok[0], ok[1], sys.version.split()[0])
sys.exit(1 if ok[1] else 0)
