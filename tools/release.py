#!/usr/bin/env python3
"""Assemble a public GitHub release of Nebulae Unbound: firmware, instruments, display, SC runtime + its source.

  python tools/release.py            # -> firmware/dist/release/<VERSION>/ (the assets to upload + release_notes.md)
  python tools/release.py --check    # inputs and pins only

Every binary input is pinned by sha256, so a release can only be made from the builds that were played on hardware.
The assets:
  nebulae-unbound_<VERSION>_Pi4-only.zip   READ_ME_FIRST.txt, copy_to_stick/ (firmware, SC runtime,
                                       instruments, display, Pearls, murmur's words/), before_installing/ (firmware backup), stock_pi4_revert/,
                                       manual/, LICENSES/
  the SuperCollider runtime's corresponding source: SuperCollider 3.10.4, sc3-plugins 3.10.0 (upstream release
  archives, unchanged), avahi 0.8-5+deb11u2 (Debian source package), SC_RUNTIME_SOURCE.txt (what was built how)
Not included: the Bluetooth storyteller (BTstack's licence is for personal, non-commercial use), third-party
community instruments, test and probe patches.
Sources live in external/release_sources/ (gitignored); fetch them with the URLs in SOURCES.
"""
import argparse
import hashlib
import io
import os
import shutil
import sys
import tarfile
import zipfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERSION = "uf2_16"
NAME = "nebulae-unbound_%s_Pi4-only" % VERSION
OUT = os.path.join(REPO, "firmware", "dist", "release", VERSION)

PINNED = {  # repo-relative path -> sha256
    # uf2_16 as installed on the owner's module (2026-12-19; rebuilt from firmware/src 2026-12-27: identical)
    "firmware/dist/v2_1_2_uf2_16/neb_update.zip": "58c6e3d4c6289d370b497e4d6cec1e0c2f68588f007ef78c518623212048d220",
    # SpecSnap + SpecBands (2026-12-21), installed on the module ("runtime installed (efd1569cfd8c)"); sc_spectral
    # works on it
    "firmware/dist/stage_snap/sc_runtime.tgz": "efd1569cfd8c8eeb7beffcfae659b49a0d144bca359a30f77d912b4667ef8b8e",
    # murmur's bank (tools/murmur_bank.py), the files on the owner's stick
    "firmware/dist/stage_murmur/words/murmur_1_voice.wav": "c018f91db17403e53b1552a7e2a01851622c16ae7cd911a1c5987ae94c318aed",
    "firmware/dist/stage_murmur/words/murmur_1_data.wav": "c3c94cf421e9a56e642a9921a8c42421c6cdce3d10c4b6f05402db366be4db68",
    "firmware/dist/stage_murmur/words/murmur_1_words.txt": "132af85dbb5d8c3a23036883ec3291718e9085e18482efb153b22a6fd6e289c6",
    # the stock revert: tools/fwbuild.py --from base (Qu-Bit's Pi 4 tree without this unit's calibration, settings
    # and logs, which firmware/device_image/neb_update.zip carries)
    "firmware/dist/base/neb_update.zip": "ece43faecbf72321a47fe7e273408e07a25795499affa70840fcbd477f7c6fc2",
    "external/technobear_fw/neb_update (2).zip": "b7e37e11c954d00b2958124f1001ba61f61476636c4483324ec23d3316ed1416",
}
SOURCES = {  # file in external/release_sources -> (sha256, where it came from)
    "SuperCollider-3.10.4-Source.tar.bz2": (
        "ce5ae0b17e2ab1cbb167f2c4b3a923fe299b9ba753b1c07ed352bdae00031999",
        "https://github.com/supercollider/supercollider/releases/download/Version-3.10.4/SuperCollider-3.10.4-Source.tar.bz2"),
    "sc3-plugins-3.10.0-Source.tar.bz2": (
        "0dad5d87629909a59edf5bf7e02842f3ac5ccf050ea30ae27cdbe0b358ac8ac9",
        "https://github.com/supercollider/sc3-plugins/releases/download/Version-3.10.0/sc3-plugins-3.10.0-Source.tar.bz2"
        " (gzip data despite the .bz2 name, as published)"),
    "avahi_0.8-5+deb11u2.dsc": (
        "528c42b897303f3f8ecb3d287516356e535ff483474fbdbfc00ed7bff9ee5aeb",
        "http://deb.debian.org/debian/pool/main/a/avahi/avahi_0.8-5+deb11u2.dsc"),
    "avahi_0.8.orig.tar.gz": (
        "060309d7a333d38d951bc27598c677af1796934dbd98e1024e7ad8de798fedda",
        "http://deb.debian.org/debian/pool/main/a/avahi/avahi_0.8.orig.tar.gz (checksum in the .dsc)"),
    "avahi_0.8-5+deb11u2.debian.tar.xz": (
        "f3e78ee15b344828821e9c40545f87832731e5d164f9839ddbe6487a1e63d9c6",
        "http://deb.debian.org/debian/pool/main/a/avahi/avahi_0.8-5+deb11u2.debian.tar.xz (checksum in the .dsc)"),
}
SRC_DIR = os.path.join(REPO, "external", "release_sources")

# 05_spectral left out from uf2_16: it clicks on hardware; 20_sc_spectral replaces it
PD = ["01_drone", "02_echo", "03_gloop", "04_glitch", "06_topo", "07_shimmer", "08_resonator",
      "09_chop", "10_vocoder", "11_topokits", "12_shift", "13_partials", "14_bounce"]
CSOUND = ["stretch", "morph", "scan", "pulsar", "tanpura", "chorale", "radiate", "gurdy", "plates", "veil",
          "register", "hex", "cauldron", "quartet", "somnus", "avalanche", "lattice", "horizon", "prism", "tangle",
          "expanse", "drip", "contour", "flutter", "ricochet", "murmur", "mimic", "tabla", "mutual", "observatory",
          "tetrad"]
SC = ["02_sc_drift", "03_sc_strike", "04_sc_cloud", "05_sc_pattern", "06_sc_follow", "07_sc_mosaic", "08_sc_space",
      "09_sc_swarm", "10_sc_snap", "11_sc_radio", "12_sc_series", "13_sc_west", "15_sc_acid",
      "16_sc_turntable", "17_sc_tapedeck", "18_sc_cmdloop", "19_sc_multisample", "20_sc_spectral"]  # 14_display: uf2_11+
WORDS = ["murmur_1_voice.wav", "murmur_1_data.wav", "murmur_1_words.txt"]


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def check():
    bad = []
    for rel, want in PINNED.items():
        p = os.path.join(REPO, rel)
        if not os.path.exists(p) or sha(p) != want:
            bad.append(rel)
    for name, (want, url) in SOURCES.items():
        p = os.path.join(SRC_DIR, name)
        if not os.path.exists(p) or sha(p) != want:
            bad.append("external/release_sources/%s  (fetch: %s)" % (name, url.split(" ")[0]))
    for n in PD:
        bad += [] if os.path.exists(os.path.join(REPO, "patches", n + ".pd")) else ["patches/%s.pd" % n]
    for n in CSOUND:
        bad += [] if os.path.exists(os.path.join(REPO, "instr", n + ".instr")) else ["instr/%s.instr" % n]
    for n in SC:
        bad += [] if os.path.exists(os.path.join(REPO, "sc", n + ".scd")) else ["sc/%s.scd" % n]
    return bad


def pkg_member(pkgname, member):
    """A file from one of the Arch packages inside Technobear's firmware zip (a tar.gz)."""
    outer = tarfile.open(os.path.join(REPO, "external", "technobear_fw", "neb_update (2).zip"), "r:*")
    for m in outer.getmembers():
        if os.path.basename(m.name).startswith(pkgname + "-3.10") and m.name.endswith(".pkg.tar.xz"):
            inner = tarfile.open(fileobj=io.BytesIO(outer.extractfile(m).read()), mode="r:xz")
            return inner.extractfile(member).read()
    raise SystemExit("package %s not found" % pkgname)


def text(path, body):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\r\n") as f:   # CRLF: readable in Notepad
        f.write(body.lstrip("\n"))


def copy(src_rel, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(os.path.join(REPO, src_rel), dst)


def from_tar(archive, member, mode="r:*"):
    with tarfile.open(os.path.join(SRC_DIR, archive), mode) as t:
        return t.extractfile(member).read()


READ_ME_FIRST = """
NEBULAE UNBOUND %(v)s  -  FOR THE QU-BIT NEBULAE V2 WITH A RASPBERRY PI 4 ONLY
==============================================================================

STOP: check your Pi first.
  Take the module out of the case and look at the Raspberry Pi on the back:
    Pi 4 = a USB-C power socket and TWO micro-HDMI sockets   -> this release is for you
    Pi 3 = a micro-USB power socket and ONE full-size HDMI   -> do NOT install the firmware
  This firmware is built from Qu-Bit's own Pi 4 firmware (v2.1.2, Pi 4 build). It has been run on one
  Pi 4 unit only. It has never been run on a Pi 3. The instruments in copy_to_stick/ that are .pd or
  .instr files also run on stock firmware, on any Nebulae V2.

This is an unofficial, independent project. It is not made, supported or endorsed by Qu-Bit Electronix.
You install it at your own risk. Stock firmware is always one update away (see "Going back").

WHAT'S HERE
  copy_to_stick/        everything for the root of the Nebulae's USB stick
    neb_update.zip        the firmware %(v)s (installs at power-on, then deletes itself)
    sc_runtime.tgz        SuperCollider 3.10.4 + sc3-plugins + our SpecSnap and SpecBands UGens (installed
                          once, and again whenever the file changes)
    *.pd                  13 Pure Data instruments
    *.instr               31 Csound instruments + Pearls (Mutable Instruments Beads, XponentOneAudio's port)
    csound_plugins/       Pearls' plugin
    *.scd                 18 SuperCollider instruments
    words/                murmur's voice (1,123 words in 40 topics)
    display/              the HDMI companion display (starts by itself)
  before_installing/    999_fw_backup.instr: backs up YOUR module's own firmware to the stick
  stock_pi4_revert/     neb_update.zip: Qu-Bit's stock firmware v2.1.2 (Pi 4 build), to go back
  manual/               the illustrated manual (PDF): every instrument, the selector, the display
  LICENSES/             licences and notices (NOTICE.txt first)

INSTALL
  1. Back up first. Copy before_installing/999_fw_backup.instr to the stick root and boot. Load it from
     the Csound user bank: hold Speed ~2-3 s, turn Speed until only the left light is on, press the
     button for 999_fw_backup, click Speed. Audio passes through; every 4 s: three high beeps = done
     (one long low tone = failed: see inventory_*.txt). The stick now has neb_fwbackup/ with your
     module's own firmware. KEEP IT: it is the best way back.
  2. Copy everything in copy_to_stick/ to the stick root.
  3. UNPLUG EVERY CV AND GATE CABLE (the update recalibrates the CV inputs).
  4. Power on and wait for the update lights and a reboot. neb_log.txt on the stick says
     "Firmware updated to: v2_1_2_%(v)s".
  5. The first instrument load installs SuperCollider from sc_runtime.tgz. Leave it on the stick.

FOLDERS ON THE STICK (copied to the module at each load; changed files only)
  words/     murmur's word banks (included)
  radio/     sc_radio's stations: WAV, up to 10 minutes each
  records/   sc_turntable's records and sc_cmdloop's files (WAV)
  samples/   sc_multisample's instruments: one subfolder each, files named by note (see its guide)
  Audio files in the stick root are loaded by every Csound instrument, so keep big collections in these
  folders.

USING IT
  Hold Speed 1.5 s = the selector. Speed picks the bank: anticlockwise = Csound user, middle = factory,
  clockwise = Pure Data (green), clockwise again = SuperCollider (blue). Pitch picks the page of five
  (white, orange, yellow, blue, green, purple, then the colours blinking). A lit button loads at once.
  A Pitch or Speed click leaves. The manual has a guide for every instrument.
  Companion display: a screen with HDMI, switched on before the module, on the Pi's micro-HDMI port.
  display/mode.txt picks an HDMI mode if your screen stays blank.
  If an instrument crashes or freezes the module, neb_crash.txt on the stick says what happened.

GOING BACK TO STOCK
  Put neb_fwbackup/neb_update.zip (your own backup) in the stick root - or stock_pi4_revert/neb_update.zip -
  unplug every CV/gate cable and power on. Qu-Bit's "Nebulae v2 Pi 4 Disk Image"
  (qubitelectronix.com/alternate-firmware) restores a whole SD card; recalibrate V/oct afterwards
  (hold Pitch at power-on, nothing patched).

SOURCE AND HELP
  https://github.com/uglifruit/nebulae-unbound  (source, docs/FIRMWARE.md, issues)
"""

NOTICE = """
NOTICE - what is in this release and under which licence
========================================================

Nebulae Unbound (instruments, firmware changes, companion display, SpecSnap UGen, tools)
  Copyright (c) 2026 NebulaePD contributors. MIT licence: NebulaeUnbound-LICENSE.txt.
  Source: https://github.com/uglifruit/nebulae-unbound (the tag %(v)s).

Qu-Bit Electronix firmware (copy_to_stick/neb_update.zip, stock_pi4_revert/neb_update.zip)
  The firmware is Qu-Bit's QB_Nebulae_V2 tree as installed on Pi 4 units (v2.1.2, Pi 4 build), with our
  changes in Code/nebulae/. Copyright (c) 2019 Qu-Bit Electronix, Inc. MIT licence: QuBit-LICENSE.txt.
  Qu-Bit's tree contains third-party files, distributed by Qu-Bit as part of it and passed on unchanged:
  - Code/nebulae/ctcsound.py (Csound's Python API, Francois Pinot): LGPL 2.1 or later (LGPL-2.1.txt);
    the file is its own source.
  - Code/pdexternals/src/m_pd.h (Pure Data, Miller Puckette): BSD 3-clause, in the file.
  - Code/pdexternals/abl_link/abl_link~.pd_linux: a prebuilt Pd external (armv6) from
    https://github.com/libpd/abl_link (BSD), statically linking Ableton Link
    (https://github.com/Ableton/link, GPL 2 or later: GPL-2.0.txt). It was compiled by Qu-Bit; the exact
    source revision is not recorded in their tree. No Nebulae instrument uses it.
  - Code/pdexternals/tt_exts/: terminal tedium externals (mxmxmx), source only.

SuperCollider runtime (copy_to_stick/sc_runtime.tgz)
  - SuperCollider 3.10.4 (sclang, scsynth, libscsynth, core plugins, class library): GPL 3 or later
    (SuperCollider-COPYING.txt).
  - sc3-plugins 3.10.0: GPL 2 or later (GPL-2.0.txt); the Ambisonic Toolkit
    files carry their own licence (inside the bundle, share/Extensions/SC3plugins/ATK/LICENSE).
  - libavahi-client3 / libavahi-common3 0.8-5+deb11u2 (Debian 11): LGPL 2.1 or later (LGPL-2.1.txt).
  - SpecSnap and SpecBands (plugins/SpecSnap.so, plugins/SpecBands.so, share/Extensions/): ours, MIT;
    they include PFFFT (PFFFT-LICENSE.txt). Source: sc/ugens/specsnap in the repository.
  The SuperCollider and sc3-plugins binaries are armv7h packages built by Technobear in 2020 for his
  Nebulae firmware (supercollider-3.10.4-2, sc3-plugins-3.10.0-3). Their corresponding source is attached
  to this release, unchanged from upstream: see SC_RUNTIME_SOURCE.txt in the release assets.

Pearls (copy_to_stick/pearls.instr, copy_to_stick/csound_plugins/libpearls.so)
  XponentOneAudio's port of Mutable Instruments Beads, unmodified (Pearls 8, commit 635ce93,
  https://github.com/XponentOneAudio/QB_Nebulae_V2). MIT: Pearls-LICENSE.txt.

drip (copy_to_stick/drip.instr, in releases that include it)
  Its ecosystem models adapt BioMimicry (Andy Jenkinson's Workshop Computer card, CC BY 4.0). Between its
  DRIP SAMPLES markers it embeds short, filtered and resampled extracts of eight drip recordings from BioMimicry's
  samples, which are under the Pixabay Content License (https://pixabay.com/service/license-summary/), not MIT.

murmur's voice (copy_to_stick/words/)
  Our own word lists (tools/murmur_words.py), MIT, spoken by the Kokoro-82M text-to-speech model (voice
  bf_emma; Apache 2.0, https://huggingface.co/hexgrad/Kokoro-82M) and analysed by tools/murmur_bank.py.

Companion display fonts (copy_to_stick/display/fonts)
  Bitmaps made from the DejaVu fonts: DejaVu-fonts-LICENSE.txt.

Module and instrument names belong to their makers and only say what inspired an instrument.
"""

SC_SOURCE = """
SC_RUNTIME_SOURCE.txt - the corresponding source of sc_runtime.tgz
==================================================================

sc_runtime.tgz (sha256 %(rt)s) is built by tools/scbundle.py --specsnap in the
repository (https://github.com/uglifruit/nebulae-unbound). It repacks, without recompiling:

1. supercollider-3.10.4-2-armv7h.pkg.tar.xz and sc3-plugins-3.10.0-3-armv7h.pkg.tar.xz, Arch Linux ARM
   packages built on a Raspberry Pi by Technobear in March 2020 (makepkg; packager "Unknown Packager";
   build dirs /home/alarm/build/sc_pkg and /home/alarm/build/sc3plugins; PKGBUILD sha256
   eb07c2161e5a47f3163b52210f763ca35f3a932a2a15ddddaa605fa21c3a40df and
   053f332ce2ecf22fa20dcc02df06617721d1b438116e08a73f34c2a722af1650), shipped in his Nebulae firmware 2.2.2.
   A headless build: sclang without Qt, no IDE.
   Source attached, unchanged:
     SuperCollider-3.10.4-Source.tar.bz2  (upstream release archive)
     sc3-plugins-3.10.0-Source.tar.bz2     (upstream release archive; gzip data despite the name)
   Technobear's PKGBUILD files have been requested; they will be added to this release when received.
2. libavahi-client3 and libavahi-common3 0.8-5+deb11u2 (Debian 11, armhf), unchanged.
   Source attached (Debian source package): avahi_0.8-5+deb11u2.dsc, avahi_0.8.orig.tar.gz,
   avahi_0.8-5+deb11u2.debian.tar.xz.
3. SpecSnap and SpecBands (ours): sc/ugens/specsnap in the repository at this tag, built by
   tools/specsnap_build.sh.

sha256 of the attached files:
%(sums)s
"""


RELEASE_NOTES = """
> [!WARNING]
> **For the Qu-Bit Nebulae V2 with a Raspberry Pi 4 only.** Look at the Pi on the back of the module: a Pi 4 has a
> **USB-C** power socket and **two micro-HDMI** sockets. A Pi 3 (micro-USB power, one full-size HDMI) must **not**
> install this firmware. Unofficial, not made or supported by Qu-Bit Electronix; install at your own risk.

Custom firmware **%(v)s**, the instruments, the companion display and the manual, in one download:
**`%(name)s.zip`**. Unzip it and read `READ_ME_FIRST.txt` before anything else.

**On stock firmware?** [Why switch](https://github.com/uglifruit/nebulae-unbound/blob/main/docs/WHY_SWITCH.md)
shows, with pictures, what changes.

### What's new since uf2_8
- **Fixed:** `morph` and `stretch` no longer crash after a minute or two (a Csound 6.11 bug with recording buffers
  that aren't a power-of-two size; if you run them on stock firmware, replace your copies too). `quartet` no longer
  drops out while you turn knobs; `hex` and `cauldron` no longer glitch at the shortest Time.
- **New Csound instruments:** expanse, drip, contour, flutter, ricochet, murmur (speaks words: its voice is in
  `words/`), mimic, tabla, mutual, observatory, tetrad. `veil` has a second bank of eight algorithms (hold File).
- **New SuperCollider instruments:** sc_acid, sc_turntable, sc_tapedeck, sc_cmdloop, sc_multisample (bring your
  own samples: see its guide) and sc_spectral, Spectral Clouds+ on a new UGen, SpecBands. It replaces the Pd
  `05_spectral`, which clicked on hardware and is no longer in the release.
- **Firmware:**
  - crash and freeze reports: `neb_crash.txt` on the stick, and a frozen module restarts by itself;
  - the companion display starts without the stick (a copy is kept on the card);
  - stick folders copied to the module: `words/`, `records/`, `samples/` (with `radio/` as before);
  - Reset's gate length reaches SuperCollider instruments (held notes in sc_multisample);
  - experimental: `neb_clock.txt` in the stick root sets the CPU clock (stock 1200 MHz; nothing changes without
    the file; see docs/FIRMWARE.md).

### What's in it
- **Firmware %(v)s** (`copy_to_stick/neb_update.zip`), built from Qu-Bit's own Pi 4 firmware (v2.1.2):
  - the paged selector: Speed = one of four banks (Csound user, factory, Pure Data, SuperCollider), Pitch = a page
    of five, a lit button loads at once; no limit per bank;
  - SuperCollider as a third engine;
  - knob pickup after the alt layer, with the button LEDs showing which way to turn;
  - faster Pitch CV (less glide);
  - a failed load falls back to the granular looper, a boot guard stops boot loops, and crashes are reported;
  - a private Csound plugin folder (Pearls), stick folders for audio, and live values for the display.
- **The SuperCollider runtime** (`sc_runtime.tgz`): SC 3.10.4 + sc3-plugins + our SpecSnap and SpecBands UGens.
- **62 instruments:** 13 Pure Data, 31 Csound (+ Pearls, Mutable Instruments Beads in XponentOneAudio's port),
  18 SuperCollider. The `.pd` and `.instr` files also run on stock firmware, on any Nebulae V2.
- **The HDMI companion display**: a screen beside the rack shows what every knob and button does, live.
- **The manual** (PDF), a **firmware backup** instrument to run first, and **Qu-Bit's stock Pi 4 firmware** to go back.

Played on the author's Pi 4 module, firmware v2.1.2 then uf2_8 to %(v)s. One unit only so far. Reports are welcome
in the issues.

### Install (summary; the full steps are in READ_ME_FIRST.txt)
1. Back up: run `before_installing/999_fw_backup.instr` once and keep the `neb_fwbackup/` folder it writes.
2. Copy everything in `copy_to_stick/` to the stick root.
3. **Unplug every CV and gate cable**, power on, wait for the update and a reboot.
4. Going back: `neb_fwbackup/neb_update.zip` (or `stock_pi4_revert/neb_update.zip`) in the stick root, cables out,
   power on.

### Licences and source
Nebulae Unbound is MIT. The bundle's `LICENSES/NOTICE.txt` lists every third-party part. The SuperCollider runtime is
GPL software (SuperCollider: GPL 3; sc3-plugins: GPL 2; avahi: LGPL 2.1). Its corresponding source is attached
below, unchanged from upstream, with `SC_RUNTIME_SOURCE.txt` describing how the binaries were made. Our own source is
this tag's source code archive.

| Asset | sha256 |
|---|---|
%(sums)s
"""


def build():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    root = os.path.join(OUT, NAME)
    stick = os.path.join(root, "copy_to_stick")
    copy("firmware/dist/v2_1_2_uf2_8/neb_update.zip", os.path.join(stick, "neb_update.zip"))
    copy("firmware/dist/stage_snap/sc_runtime.tgz", os.path.join(stick, "sc_runtime.tgz"))
    for n in PD:
        copy("patches/%s.pd" % n, os.path.join(stick, n + ".pd"))
    for n in CSOUND:
        copy("instr/%s.instr" % n, os.path.join(stick, n + ".instr"))
    for n in SC:
        copy("sc/%s.scd" % n, os.path.join(stick, n + ".scd"))
    for n in WORDS:
        copy("firmware/dist/stage_murmur/words/" + n, os.path.join(stick, "words", n))
    copy("pearls/pearls.instr", os.path.join(stick, "pearls.instr"))
    copy("pearls/csound_plugins/libpearls.so", os.path.join(stick, "csound_plugins", "libpearls.so"))
    shutil.copytree(os.path.join(REPO, "display"), os.path.join(stick, "display"),
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    copy("instr/fw_backup.instr", os.path.join(root, "before_installing", "999_fw_backup.instr"))
    copy("firmware/dist/base/neb_update.zip", os.path.join(root, "stock_pi4_revert", "neb_update.zip"))
    copy("docs/manual/Nebulae instruments.pdf", os.path.join(root, "manual", "Nebulae Unbound manual.pdf"))

    lic = os.path.join(root, "LICENSES")
    copy("LICENSE", os.path.join(lic, "NebulaeUnbound-LICENSE.txt"))
    copy("upstream/UPSTREAM_LICENSE", os.path.join(lic, "QuBit-LICENSE.txt"))
    copy("pearls/LICENSE.txt", os.path.join(lic, "Pearls-LICENSE.txt"))
    copy("sc/ugens/specsnap/vendor/pffft/LICENSE.txt", os.path.join(lic, "PFFFT-LICENSE.txt"))
    copy("display/fonts/LICENSE.txt", os.path.join(lic, "DejaVu-fonts-LICENSE.txt"))
    with open(os.path.join(lic, "SuperCollider-COPYING.txt"), "wb") as f:
        f.write(pkg_member("supercollider", "usr/share/SuperCollider/COPYING"))
    with open(os.path.join(lic, "GPL-2.0.txt"), "wb") as f:   # sc3-plugins' license.txt is the GPL 2 text
        data = from_tar("sc3-plugins-3.10.0-Source.tar.bz2", "sc3-plugins-3.10.0-Source/license.txt", "r:gz")
        assert b"Version 2, June 1991" in data[:300]
        f.write(data)
    with open(os.path.join(lic, "LGPL-2.1.txt"), "wb") as f:
        data = from_tar("avahi_0.8.orig.tar.gz", "avahi-0.8/LICENSE")
        assert b"LESSER GENERAL PUBLIC LICENSE" in data[:300] and b"Version 2.1" in data[:300]
        f.write(data)
    text(os.path.join(lic, "NOTICE.txt"), NOTICE % {"v": VERSION})
    text(os.path.join(root, "READ_ME_FIRST.txt"), READ_ME_FIRST % {"v": VERSION})

    bundle = os.path.join(OUT, NAME + ".zip")
    with zipfile.ZipFile(bundle, "w", zipfile.ZIP_DEFLATED) as z:
        for d, dirs, files in os.walk(root):
            dirs.sort()
            for fn in sorted(files):
                p = os.path.join(d, fn)
                z.write(p, os.path.relpath(p, OUT))

    sums = []
    for name, (want, url) in SOURCES.items():
        shutil.copy2(os.path.join(SRC_DIR, name), os.path.join(OUT, name))
        sums.append("  %s  %s\n      from %s" % (want, name, url))
    text(os.path.join(OUT, "SC_RUNTIME_SOURCE.txt"),
         SC_SOURCE % {"rt": PINNED["firmware/dist/stage_snap/sc_runtime.tgz"], "sums": "\n".join(sums)})
    rows = ["| `%s` | `%s` |" % (fn, sha(os.path.join(OUT, fn))) for fn in sorted(os.listdir(OUT))
            if os.path.isfile(os.path.join(OUT, fn))]
    with open(os.path.join(REPO, "firmware", "dist", "release", "%s_release_notes.md" % VERSION), "w",
              encoding="utf-8", newline="\n") as f:   # outside OUT: not an asset
        f.write(RELEASE_NOTES.lstrip("\n") % {"v": VERSION, "name": NAME, "sums": "\n".join(rows)})
    return bundle


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    bad = check()
    if bad:
        print("missing or changed:\n  " + "\n  ".join(bad))
        sys.exit(1)
    print("inputs OK")
    if a.check:
        return
    bundle = build()
    print("built", bundle, "%.1f MB" % (os.path.getsize(bundle) / 1e6))
    for fn in sorted(os.listdir(OUT)):
        p = os.path.join(OUT, fn)
        if os.path.isfile(p):
            print("  %-45s %10d  %s" % (fn, os.path.getsize(p), sha(p)))


if __name__ == "__main__":
    main()
