#!/usr/bin/env python3
"""Tests of the companion display's help/mapping files (tools/nebinfo.py, display/infofiles.py).

  python tools/nebinfo_tests.py
"""
import os
import re
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "display"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import infofiles as reader        # noqa: E402  display/infofiles.py
import importlib.util             # noqa: E402

_spec = importlib.util.spec_from_file_location("nebinfo_gen", os.path.join(ROOT, "tools", "nebinfo.py"))
gen = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gen)

INFO = os.path.join(ROOT, "display", "info")

# Every instrument on the stick on 2026-12-08 (nebulae_banks.txt), as the firmware names them
STICK = ["002_avalon", "003_bowed_drone", "004_mars_affects", "005_realms_v1.0", "006_stretch", "007_morph",
         "008_scan", "009_pulsar", "010_tanpura", "011_chorale", "012_radiate", "013_gurdy", "014_plates",
         "015_veil", "016_register", "017_hex", "018_cauldron", "019_quartet", "020_somnus", "021_avalanche",
         "022_lattice", "023_horizon", "024_prism", "025_tangle", "pearls",
         "a_granularlooper", "b_oneshot", "c_synth", "d_effects", "e_testio",
         "A_durm", "B_Plasma_Membrane", "C_ReconetC", "D_rhythmic_chords", "E_echo", "F_glitch", "G_spectral",
         "H_topo", "I_shimmer", "J_resonator", "K_chop", "L_vocoder", "M_topokits", "N_shift", "O_partials",
         "P_bounce",
         "02_sc_drift", "03_sc_strike", "04_sc_cloud", "05_sc_pattern", "06_sc_follow", "07_sc_mosaic",
         "08_sc_space", "09_sc_swarm", "10_sc_snap", "11_sc_radio", "12_sc_series", "13_sc_west"]


def load(key):
    return reader.read_map(os.path.join(INFO, key + ".map.txt"))


class TestKeys(unittest.TestCase):
    def test_key_of(self):
        cases = {"015_veil": "veil", "J_resonator": "resonator", "005_realms_v1.0": "realms",
                 "a_granularlooper": "a_granularlooper", "02_sc_drift": "sc_drift", "03_gloop": "gloop",
                 "B_Plasma_Membrane": "plasma_membrane", "bt_storyteller": "bt_storyteller",
                 "veil.instr": "veil", "999_fw_backup": "fw_backup"}
        for name, key in cases.items():
            self.assertEqual(reader.key_of(name), key, name)

    def test_every_stick_instrument_found(self):
        idx = reader.Index(INFO)
        missing = [n for n in STICK if idx.find(n) is None]
        self.assertEqual(missing, [])

    def test_aliases(self):
        idx = reader.Index(INFO)
        self.assertEqual(idx.find("E_echo"), "gloop")       # gloop is E_echo on the stick
        self.assertEqual(idx.find("03_gloop"), "gloop")     # and 03_gloop in the repo
        self.assertEqual(idx.find("nothing_here"), None)

    def test_every_map_has_help(self):
        for fn in os.listdir(INFO):
            if fn.endswith(".map.txt"):
                self.assertTrue(os.path.isfile(os.path.join(INFO, fn[:-8] + ".help.txt")), fn)


class TestContent(unittest.TestCase):
    def test_veil(self):
        m = load("veil")
        self.assertEqual(m["engine"], "Csound")
        self.assertEqual(m["bank"], "user")
        want = {"start": "OVERTONES", "size": "FORMANT", "density": "SPREAD", "window": "CROSS-MOD",
                "record": "SHIMMER", "file": "ALGORITHM", "source": "INPUT", "reset": "RANDOMISE",
                "freeze": "HOLD", "pitch": "NOTE, 1V/oct"}
        for c, label in want.items():
            self.assertEqual(m["main"][c][0], label, c)
        self.assertEqual(m["alt"]["start"][0], "Stereo width")
        self.assertEqual(m["extra_alt"]["blend.default"], "0 dB")
        self.assertEqual(m["extra_main"]["freeze.led"], "on = held")
        self.assertEqual(m["extra_main"]["file.values"], "Swarm, Choir, Overtone stack, FM pair, Ring, Resonant noise, "
                         "Chord, Partials, Phase scan, Drive, Comb swarm, Grains, Dispersor, Metal")   # two banks
        self.assertTrue(m["about"].endswith("Window = cross-mod."), m["about"])
        self.assertNotIn(";;", m["about"])
        self.assertTrue(load("tangle")["extra_main"]["file.values"].startswith("Classic, Stereo"))

    def test_nicknames(self):
        self.assertEqual(load("tangle")["nickname"], "BENJOLIN")         # display/nicknames.txt
        self.assertEqual(load("lattice")["nickname"], "PLEXIPHON")       # what it is modelled on
        self.assertEqual(load("durm")["nickname"], "DURM")               # not listed: the name in capitals
        self.assertEqual(load("veil")["alt"]["speed"][0], "Input gain")

    def test_resonator_alt_and_bold_labels(self):
        m = load("resonator")
        self.assertEqual(m["alt"]["window"][0], "Offset")
        self.assertEqual(m["main"]["reset"][0], "Strike")
        self.assertEqual(m["main"]["file"][0], "V/oct mode")
        self.assertIn("held", m["main"]["file"][1])             # both File rows kept

    def test_button_rows(self):
        self.assertEqual(load("gloop")["alt"]["record"][0], "CLEAR")
        self.assertEqual(load("gloop")["main"]["freeze"][0], "HEAD bit2")       # not "(hold Source = alt layer)"
        pr = load("prism")
        self.assertEqual(pr["main"]["record"][0], "SCALE ROTATION")              # two label lines
        self.assertEqual(pr["main"]["file"][0], "SCALE")                         # "(11)" under it is a note
        self.assertEqual(pr["extra_main"]["file.note"], "11")
        la = load("lattice")
        self.assertEqual(la["main"]["freeze"][0], "SEND")
        self.assertEqual(la["extra_main"]["freeze.note"], "held: nothing new goes in")   # across two lines
        self.assertEqual(load("plates")["extra_main"]["record.note"], "hold")
        av = load("avalon")
        self.assertEqual(av["main"]["record"][0], "NO MORPH Y")                  # a word up to the next bracket
        self.assertEqual(av["main"]["file"][0], "NEXT BANK")
        self.assertNotIn("reset", av["main"])
        self.assertEqual(av["alt"]["record"][0], "X")                            # "(alt: X)"

    def test_panel_continuation_is_not_a_label(self):
        self.assertEqual(load("plasma_membrane")["main"]["size"][0], "bank 2 RATIO num / den")
        self.assertEqual(load("sc_snap")["main"]["size"][0], "GLIDE")

    def test_alt_not_a_label(self):
        for key in ("scan", "vocoder"):
            self.assertEqual(load(key)["alt"]["pitch"][0], "Not used", key)
        self.assertEqual(load("chop")["alt"]["speed"][0], "Not used")     # alt Pitch = gaps since 2026-12-31
        self.assertEqual(load("chop")["alt"]["pitch"][0], "Gaps")

    def test_all_knobs_where_there_is_a_panel_map(self):
        for key, engine, bank, src, aliases in gen.INSTRUMENTS:
            if "## Panel map" not in gen.load(src):
                continue
            m = load(key)
            for knob in reader.KNOBS:
                self.assertIn(knob, m["main"], "%s %s" % (key, knob))

    def test_labels_short_and_present(self):
        for fn in os.listdir(INFO):
            if not fn.endswith(".map.txt"):
                continue
            m = reader.read_map(os.path.join(INFO, fn))
            for layer in ("main", "alt"):
                for c, (label, desc) in m[layer].items():
                    self.assertIn(c, reader.CONTROLS, fn)
                    self.assertTrue(label, "%s %s %s" % (fn, layer, c))
                    self.assertLessEqual(len(label), gen.LABEL_MAX + 3, "%s %s %s" % (fn, layer, c))
                    self.assertFalse(label.startswith("("), "%s %s %s" % (fn, layer, c))


class TestModeLists(unittest.TestCase):
    """2026-12-19, the owner: every control that changes mode (a scale, an algorithm) listed on the quick-reference
    card; "see below" there points nowhere."""

    def test_heading_control(self):
        self.assertEqual(gen.heading_control("Ecosystems (File)"), ("main", "file"))
        self.assertEqual(gen.heading_control("Harmony (alt Window)"), ("alt", "window"))
        self.assertEqual(gen.heading_control("The programs (File) and what Density does in each"), ("main", "file"))
        self.assertEqual(gen.heading_control("The shared effect (Speed; choose with alt Window)"), ("alt", "window"))
        self.assertEqual(gen.heading_control("V/oct mode (File short press)"), ("main", "file"))
        self.assertIsNone(gen.heading_control("Alt layer (hold Source)"))
        self.assertIsNone(gen.heading_control("Some settings"))

    def test_tables(self):
        self.assertEqual(gen.table_values(["#", "Mode", "Left"], [["1", "**Classic**", "a"], ["2", "**Stereo**", "b"]],
                                          ("main", "file")), ["Classic", "Stereo"])
        # no bold: the names' column; a bold word in another column isn't a name (quartet's "open at noon")
        self.assertEqual(gen.table_values(["#", "Program", "Density"], [["1", "Unison (at load)", "x"],
                                                                         ["9", "DJ filter", "**open at noon**"]],
                                          ("main", "file")), ["Unison", "DJ filter"])
        # a position column is skipped: the names are in the next one
        self.assertEqual(gen.table_values(["alt Window", "The jack fires on"],
                                          [["first sixth", "every event"], ["2nd", "the first object (centre)"]],
                                          ("alt", "window")), ["every event", "the first object"])
        self.assertEqual(gen.table_values(["Control", "Does"], [["**size**", "x"], ["**density**", "y"]],
                                          ("main", "source")), [])                  # a knob table names no modes

    def test_descriptions(self):
        self.assertEqual(gen.desc_values("Scale, six zones: raw (free), chromatic, pentatonic, major, minor, just"),
                         ["raw", "chromatic", "pentatonic", "major", "minor", "just"])
        self.assertEqual(gen.desc_values("Skew, three settings in turn: off → inverse (apart) → tandem (same)"),
                         ["off", "inverse", "tandem"])
        self.assertEqual(gen.desc_values("Tape type, in turn: reel-to-reel (clean, wide), cassette, VHS (dull)"),
                         ["reel-to-reel", "cassette", "VHS"])
        self.assertIsNone(gen.desc_values("Pattern length: 4 to 32 steps (16 at about a third)"))
        self.assertIsNone(gen.desc_values("Tone: dark → bright"))

    def test_strip_refs(self):
        self.assertEqual(gen.strip_refs("Output mode (below): a press = the next one"), "Output mode: a press = the next one")
        self.assertEqual(gen.strip_refs("The program: a press steps on (eleven go round, see below); hold 1 s"),
                         "The program: a press steps on (eleven go round); hold 1 s")
        self.assertEqual(gen.strip_refs("Next ecosystem (the six below). Hold 1 s = back to Rain"),
                         "Next ecosystem. Hold 1 s = back to Rain")
        self.assertEqual(gen.strip_refs("Overtones: the timbre scan (see the table)"), "Overtones: the timbre scan")
        self.assertEqual(gen.strip_refs("Coupled → Res only → Exc only → Coupled. See below. It starts on Coupled"),
                         "Coupled → Res only → Exc only → Coupled. It starts on Coupled")
        self.assertEqual(gen.strip_refs("a sine an octave below the note"), "a sine an octave below the note")

    def test_no_references_left_on_the_card(self):
        ref = re.compile(r"\((?:see [^)]*|below|above|table (?:above|below)|the \w+ below|[^)]*, below)\)|"
                         r"\bsee (?:below|above|the table)\b|All of the above", re.I)
        for fn in sorted(os.listdir(INFO)):
            if fn.endswith(".map.txt"):
                for layer in ("main", "alt"):
                    for c, (lab, desc) in load(fn[:-8])[layer].items():
                        self.assertIsNone(ref.search(lab + " " + desc), "%s %s.%s: %s" % (fn, layer, c, desc))

    def test_lists(self):
        self.assertEqual(load("tangle")["extra_alt"]["start.values"], "low-pass, band-pass, high-pass")
        self.assertEqual(load("contour")["extra_alt"]["window.values"], "Weighting, Modal, Fifths, Neo-Riemannian")
        self.assertEqual(load("drip")["extra_main"]["file.values"], "Rain, Tap, Bounce, Contagion, Chorus, Weather")
        q = load("quartet")["extra_main"]["file.values"].split(", ")
        self.assertEqual(len(q), 11)
        self.assertIn("DJ filter", q)
        self.assertEqual(load("durm")["extra_alt"]["window.values"].split(", ")[0], "Trigger randomiser")
        self.assertEqual(load("sc_acid")["extra_main"]["file.values"].count(","), 16)    # 17 scales
        self.assertEqual(load("topokits")["alt"]["pitch"][0], "Kit")                   # a label from modelists.txt
        n = sum(1 for fn in os.listdir(INFO) if fn.endswith(".map.txt") and
                any(k.endswith(".values") for m in (load(fn[:-8]),) for k in list(m["extra_main"]) + list(m["extra_alt"])))
        self.assertGreaterEqual(n, 50)

    def test_curated_items_are_in_the_guides(self):
        cur = gen.curated_lists()
        guides = dict((i[0], i[3]) for i in gen.INSTRUMENTS)
        for k, items in cur.items():
            if len(k) == 3:
                self.assertEqual(gen.unmatched_items(gen.load(guides[k[0]]), items), [], k)

    def test_source_combo_rows_are_alt_buttons(self):
        """"| **Source + Record** | ... |" is alt Record (it was filed under Source: "Source + Source" on the card)."""
        for key in ("chop", "partials", "shift", "vocoder"):
            m = load(key)
            self.assertIn("record", m["alt"], key)
            self.assertTrue(m["alt"]["record"][1].startswith("Every alt setting back to"), key)
            self.assertNotIn("All of the above", m["alt"].get("source", ("", ""))[1], key)


class TestFiles(unittest.TestCase):
    def test_up_to_date(self):
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "nebinfo.py"), "--check"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_readme_gallery_up_to_date(self):
        """The README's "Every instrument on the display" section matches display/info/ and every render exists
        (tools/display_gallery.py; rerun it after nebinfo.py)."""
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "display_gallery.py"), "--check"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_reader_is_plain_python2_source(self):
        # the module runs Python 2.7: ASCII source, no f-strings
        with open(os.path.join(ROOT, "display", "infofiles.py"), "rb") as f:
            src = f.read()
        self.assertTrue(all(b < 128 for b in src))
        self.assertNotIn(b'f"', src)

    def test_files_are_utf8(self):
        for fn in os.listdir(INFO):
            with open(os.path.join(INFO, fn), "rb") as f:
                f.read().decode("utf-8")


if __name__ == "__main__":
    unittest.main(verbosity=1)
