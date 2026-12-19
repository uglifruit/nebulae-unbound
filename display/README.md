# display/: the companion display (program, fonts, help files)

The HDMI companion display ([`docs/DISPLAY.md`](../docs/DISPLAY.md)) shows the running instrument's knobs, buttons
and guide. This folder goes on the stick as it is (`display/` in the stick root, without `__pycache__`), with
`sc/14_display.scd` in the stick root. Firmware uf2_6+ runs `start.sh` at the first load after power-on (and
`14_display` restarts it): it copies the folder to RAM and starts `nebdisplay.py` (DISPLAY.md §7). Firmware uf2_11
also mirrors the folder to the card (`/home/alarm/display/`) at each load with the stick in, and starts that copy
when the stick has none, so the display works without the stick.

| File | What it is |
|---|---|
| `start.sh` | The launcher: copy to RAM (the stick's folder, or `SRC=` the card's copy), python2 check, report to `display_report.txt` on the stick (or `OUT=`), start at idle priority |
| `nebdisplay.py` | The display program (Python 2.7 + numpy on the module) |
| `nd_fb.py`, `nd_font.py`, `nd_canvas.py`, `nd_pages.py`, `nd_status.py` | Its screen, fonts, drawing, pages, and what it listens to |
| `infofiles.py` | Reads the help and mapping files below |
| `fonts/` | Bitmap fonts made by `tools/display_fonts.py` from DejaVu (free licence, `fonts/LICENSE.txt`) |
| `info/` | Help and mapping files, generated from the guides |
| `nicknames.txt` | Yours: the titles on screen |
| `modelists.txt` | What each mode-switching control chooses between, where the guide doesn't say it in a form `tools/nebinfo.py` finds by itself (see "Mode lists" below) |
| `mode.txt` | An HDMI mode for a screen whose preferred mode doesn't show or fit (`CEA 4`, `DMT 16`, …). Shipped with every line commented out = the screen's preferred mode. Read by `nd_fb.py` once per power-on (while HDMI is still off); a refused mode falls back to the preferred one |

Tests: `python tools/display_tests.py`, and `tools/display_launcher_test.sh` in WSL.

Every instrument's display files and screens are shown in the main README ("Every instrument on the display"),
made by `python tools/display_gallery.py` (renders in `docs/img/display/`; run it after `tools/nebinfo.py`).

## info/: one pair of files per instrument (59 so far)
| File | What it is |
|---|---|
| `<key>.map.txt` | The mapping: a short label and the full description for every knob and button, main and alt layer, plus defaults, LED meanings and File's states (`file.values`) where the guide gives them |
| `<key>.help.txt` | The whole guide as plain text (UTF-8, wrapped at 76 columns, panel maps kept as drawn) |

They are **generated** from the guides (`docs/manual/*.md`, `patches/*_README.md`, `docs/STORYTELLER.md`):
```
python tools/nebinfo.py            # rewrite display/info/
python tools/nebinfo.py --check    # are they up to date?
python tools/nebinfo.py --show veil
python tools/nebinfo_tests.py
```
Edit the guide, not the generated file. A new instrument gets a line in `INSTRUMENTS` in `tools/nebinfo.py`.

**Instruments without a pair:**
- `01_sctest`, the test patches and the utilities (no guide);
- third-party instruments that you add later.

The display shows the generic panel names for these. Anyone can write a `.map.txt` by hand in the same format.

## The key and finding a file
- `<key>` is the instrument's name without the stick's ordering prefix or a version (`infofiles.key_of`):
  - `015_veil` → `veil`;
  - `J_resonator` → `resonator`;
  - `005_realms_v1.0` → `realms`;
  - `02_sc_drift` → `sc_drift`.
- The factory names (`a_granularlooper`, …) start with a lower-case letter and are kept whole.
- So renumbering the stick doesn't break the lookup.
- An instrument with a different name on the stick lists it in its map file's `aliases` line. For example, gloop is
  `E_echo` on the stick, so `gloop.map.txt` has `aliases = echo`. `infofiles.Index(folder).find(name)` tries the
  name, its key, then the aliases.

## Mode lists (the quick-reference card's MODES)
Every control that switches between named modes (a scale, an algorithm, a program, a voice, a filter type) gets its
list in the map file as `<control>.values`. `tools/nebinfo.py` takes them, in this order:
1. **a table under a heading that names the control**: `## Ecosystems (File)`, `## Harmony (alt Window)`,
   `## The programs (File) and what Density does in each`, `## The shared effect (Speed; choose with alt Window)`.
   Each row's name is the bold name in its names' column, else that cell (a position column such as `#` or
   `alt Window` is skipped). A table of knobs (`| Control | Does |`) lists none;
2. **a description that lists them**: `Scale, 13 zones: major, minor, ...`, `Tape type, in turn: ...`,
   `Shimmer interval, six steps: ...`, `FM ratio, stepped: ...` (asides in brackets dropped);
3. **`display/modelists.txt`** for the rest, and to correct 1 or 2 (a line there wins):
   ```
   gurdy.file = major, mixolydian, dorian, minor
   contour.alt.overlap = 4, 5, 7, 8, 12, 16, 24, 32, 64 steps
   topokits.alt.pitch = Kit | ~kit 0 (synth only), ~kits 1 to 8      (a label, for a control its guide doesn't name)
   ```
   Every item must be in the guide as written (`tools/nebinfo_tests.py` checks it); `~` marks a summary in other
   words (not checked, not shown).

On the card the lists come after the buttons. When there are many, the buttons' text drops to one line and the
paragraph at the top goes, so the modes and the instrument's own holds always fit on the one screen.

Left out on purpose: two-way switches (their button text says both), continuous ranges with only their ends named
("dark → bright"), and lists nobody has named: rhythmic_chords' chord and wave types and plasma's waves (third-party
patches whose guides don't name them; the Pd source has no names either).

## Nicknames
`display/nicknames.txt` is yours to edit (`tangle = BENJOLIN`). Run `python tools/nebinfo.py` afterwards; the
nickname goes into the map file and becomes the title on the knob page (mock-ups: `tools/display_mock.py`).

## Map file format
```
name = veil
nickname = VEIL                     the title on screen: display/nicknames.txt (yours), else the name
engine = Csound                     Csound | Pd | SuperCollider
bank = user                         factory | user | puredata | supercollider
title = veil: a drone voice with fourteen algorithms, formants, overtones and motion
about = A Csound drone voice and effect. ...

[main]
start = OVERTONES | Overtones: the timbre scan
file = ALGORITHM | A tap: the next algorithm in this bank (bank 1 has six, bank 2 eight); the old one fades out
file.values = Swarm, Choir, Overtone stack, FM pair, Ring, Resonant noise
freeze = HOLD | Hold: the motion and the glide stop exactly where they are
freeze.led = on = held

[alt]
start = Stereo width | Stereo width
start.default = medium
```
- Controls: `pitch speed start size density overlap window blend record file source reset freeze`, plus `eol`.
- `label | description`. The label is the panel map's name where the guide has one, otherwise the start of the
  description.
- Extras: `.note` (the small print under a button in the panel map: "hold", "on/off"), `.default`, `.led`,
  `.values`.
- `.values` (any control, either layer): what a control that switches modes chooses between, in order. The
  quick-reference card lists them under MODES; they also name the numbers an instrument sends back
  (`/display/file 2` = Overtone stack, DISPLAY.md §5.5).
- The descriptions stand alone: "see below", "(see the table)" and the like are taken out (on the display there's
  nothing below; the full guide is on the help pages).
- `#` starts a comment.
- `display/infofiles.py` reads it. It is plain Python 2/3 for the module, and keeps unknown keys, so the format can
  grow.
