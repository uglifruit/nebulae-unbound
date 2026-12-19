# uf2_13 (EXPERIMENTAL): the Pi 4's CPU clock, chosen in neb_clock.txt on the USB stick.
# Python 2 and 3 compatible. Any problem falls back to the stock clock; nothing here can stop the firmware.
#
# Stock: /boot/config.txt holds arm_freq=1200 (the Pi 3-era Nebulae file, so this Pi 4 runs below its own 1500), and
# the stock boot (scripts/startup.sh, not ours to change) copies localfiles/config.txt over /boot/config.txt at every
# boot. So the clock only stays changed if something writes it again after that, every boot. This does, at each
# instrument load:
#   - a valid neb_clock.txt: the arm_freq line of /boot/config.txt becomes the chosen clock;
#   - none: the stock arm_freq line goes back.
# Nothing else in /boot/config.txt is touched (core_freq, gpu_freq, over_voltage stay stock: the SPI and I2C buses
# that read the knobs and drive the LEDs run off the core clock). The Pi reads /boot/config.txt only at power-on, so
# a change applies from the NEXT power-on. Delete neb_clock.txt from the stick, or revert the firmware, and the
# stock clock comes back by itself.
#
# neb_clock.txt goes in the stick's root. At each load with the stick in it's copied to CARD_PATH (so the clock holds
# without the stick too), and removed from the card when the stick has none: deleting it from the stick is the way
# back. Format: one line `arm_freq = 1500`, `#` starts a comment. 600-1500 MHz (1500 = the Pi 4's original factory
# clock); a value outside that is clamped.
#
# While a clock is chosen, every load logs what the Pi is actually running at, its temperature and any throttling or
# under-voltage (vcgencmd) to the stick's neb_log.txt: the data the experiment needs.
import os
import re
import subprocess

USB_NAME = "neb_clock.txt"
CARD_PATH = "/home/alarm/QB_Nebulae_V2/Code/config/neb_clock.txt"
BOOT_CONFIG = "/boot/config.txt"
STOCK_CONFIG = "/home/alarm/QB_Nebulae_V2/Code/localfiles/config.txt"
VCGENCMD = ["/opt/vc/bin/vcgencmd", "/usr/bin/vcgencmd"]
MIN_MHZ, MAX_MHZ = 600, 1500
STOCK_MHZ = 1200

SETTING_RE = re.compile(r"^\s*arm_freq\s*=\s*(\S+)\s*$", re.I)
BOOT_LINE_RE = re.compile(r"^arm_freq=.*$", re.M)          # config.txt's own lines (a commented one is left alone)
THROTTLE_BITS = [(0, "under-voltage now"), (1, "clock capped now"), (2, "throttled now"),
                 (3, "soft temperature limit now"), (16, "under-voltage since boot"),
                 (17, "clock capped since boot"), (18, "throttled since boot"),
                 (19, "soft temperature limit since boot")]


def read_text(path):
    try:
        with open(path, "r") as f:
            return f.read()
    except Exception:
        return None


def setting(path=CARD_PATH):
    """(MHz or None, note): the clock neb_clock.txt asks for, clamped to MIN_MHZ..MAX_MHZ; None = stock."""
    text = read_text(path)
    if text is None:
        return None, ""
    for line in text.splitlines():
        line = line.split("#", 1)[0]
        m = SETTING_RE.match(line)
        if not m:
            continue
        try:
            val = int(round(float(m.group(1))))
        except ValueError:
            return None, "%s: arm_freq = %s isn't a number: stock clock" % (USB_NAME, m.group(1))
        if val < MIN_MHZ or val > MAX_MHZ:
            fixed = max(MIN_MHZ, min(MAX_MHZ, val))
            return fixed, "%s: arm_freq = %d is outside %d-%d MHz: using %d" % (USB_NAME, val, MIN_MHZ, MAX_MHZ,
                                                                                 fixed)
        return val, ""
    return None, "%s has no arm_freq = <MHz> line: stock clock" % USB_NAME


def boot_mhz(text):
    """The arm_freq a config.txt text sets (the last uncommented line wins, as on the Pi), or None."""
    found = BOOT_LINE_RE.findall(text or "")
    if not found:
        return None
    try:
        return int(found[-1].split("=", 1)[1].split("#", 1)[0].strip())
    except ValueError:
        return None


def stock_mhz(path=STOCK_CONFIG):
    val = boot_mhz(read_text(path))
    return STOCK_MHZ if val is None else val


def with_mhz(text, mhz):
    """config.txt text with its arm_freq line(s) set to mhz; appended when there is none. Nothing else changes."""
    if BOOT_LINE_RE.search(text):
        return BOOT_LINE_RE.sub("arm_freq=%d" % mhz, text)
    if text and not text.endswith("\n"):
        text += "\n"
    return text + "arm_freq=%d\n" % mhz


def write_safely(path, text):
    """Write a new file beside it, flush it to the card, then rename it over: a power cut leaves one or the other."""
    tmp = path + ".neb"
    with open(tmp, "w") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    try:
        os.rename(tmp, path)                     # Linux (vfat too) replaces the old file in one step
    except OSError:                              # (Windows can't: the tests) write it in place instead
        with open(path, "w") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.remove(tmp)
    try:
        os.system("sync")
    except Exception:
        pass


def copy_from_usb(usb_dir="/mnt/memory", card_path=CARD_PATH, stock_path=STOCK_CONFIG):
    """Mirror the stick's neb_clock.txt to the card: copied when it's there (and changed), removed when it isn't.
    Returns the lines for the log (one, when it's just been removed)."""
    src = os.path.join(usb_dir, USB_NAME)
    try:
        if os.path.isfile(src):
            data = read_text(src)
            if data is not None and data != read_text(card_path):
                with open(card_path, "w") as f:
                    f.write(data)
        elif os.path.isfile(card_path):
            os.remove(card_path)
            # this boot's stock reset already put the stock line back, and nothing writes it again
            return ["clock: %s gone from the stick: stock %d MHz from the next power-on" % (USB_NAME,
                                                                                          stock_mhz(stock_path))]
    except Exception:
        pass
    return []


def vcgencmd(*args):
    for exe in VCGENCMD:
        if not os.path.isfile(exe):
            continue
        try:
            p = subprocess.Popen([exe] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            out = p.communicate()[0]
            if not isinstance(out, str):
                out = out.decode("ascii", "replace")
            return out.strip()
        except Exception:
            return ""
    return ""


def throttle_words(value):
    """get_throttled's flags in words ("" when none)."""
    try:
        flags = int(value, 16)
    except (TypeError, ValueError):
        return "throttle flags unreadable"
    words = [w for bit, w in THROTTLE_BITS if flags & (1 << bit)]
    return ", ".join(words)


def booted_mhz(run=vcgencmd):
    """The arm_freq this boot started with (the Pi firmware's own reading of config.txt), or None."""
    m = re.search(r"arm_freq=(\d+)", run("get_config", "arm_freq") or "")
    return int(m.group(1)) if m else None


def running(run=vcgencmd):
    """One line: the clock the Pi runs at now, its temperature and its throttle flags."""
    parts = []
    clock = run("measure_clock", "arm")                      # frequency(48)=1500398464
    m = re.search(r"=(\d+)", clock)
    parts.append("running %d MHz" % int(round(int(m.group(1)) / 1e6)) if m else "running clock unknown")
    temp = run("measure_temp")                               # temp=51.6'C
    m = re.search(r"=([\d.]+)", temp)
    if m:
        parts.append("%s C" % m.group(1))
    thr = run("get_throttled")                               # throttled=0x0
    m = re.search(r"=(0x[0-9a-fA-F]+)", thr)
    if m:
        words = throttle_words(m.group(1))
        parts.append(("throttled %s: %s" % (m.group(1), words)) if words else "no throttling")
    return ", ".join(parts)


def apply(card_path=CARD_PATH, boot_path=BOOT_CONFIG, stock_path=STOCK_CONFIG, run=vcgencmd):
    """Make /boot/config.txt's arm_freq match neb_clock.txt (or stock). Returns the lines for the log.

    The stock boot resets the file every boot, so with a clock chosen it's written again every boot; that's only
    news (logged) when this boot didn't already start at the chosen clock."""
    lines = []
    try:
        want, note = setting(card_path)
        if note:
            lines.append("clock: " + note)
        stock = stock_mhz(stock_path)
        target = want if want is not None else stock
        current = read_text(boot_path)
        if current is None:
            return lines + ["clock: can't read %s: nothing changed" % boot_path]
        changed = boot_mhz(current) != target
        if changed:
            write_safely(boot_path, with_mhz(current, target))
        if want is not None:
            booted = booted_mhz(run)
            if booted != want:
                lines.append("clock: %d MHz written to %s (EXPERIMENTAL), from the next power-on" % (want, boot_path))
            lines.append("clock: asked %d MHz, booted at %s MHz, %s" % (want, booted if booted else "?",
                                                                         running(run)))
        elif changed:
            lines.append("clock: no %s: stock %d MHz back in %s, from the next power-on" % (USB_NAME, stock,
                                                                                           boot_path))
    except Exception as e:
        lines.append("clock: failed (%s)" % e)
    return lines
