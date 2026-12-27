# uf2_4: audio folders on the stick, copied to the card for the instruments that read them. Python 2 and 3 compatible.
#
# The stock loader copies only the audio files in the stick's root (to /home/alarm/audio, where every Csound
# instrument loads them all into memory). An instrument with its own set of files keeps them in a stick folder
# instead: radio/ -> /home/alarm/radio/ (sc/11_sc_radio's stations); uf2_10: words/ -> /home/alarm/words/ (murmur's
# word banks, which no other instrument should load); uf2_12: records/ -> /home/alarm/records/ (sc/16_sc_turntable's
# records, kept out of the root so the Csound instruments don't load them).
# uf2_11: display/ -> /home/alarm/display/ (the companion display, docs/DISPLAY.md), so it starts without the stick.
# That one is a program, so it is mirrored whole (TREES: every file, subfolders too, but no __pycache__, .pyc or
# hidden files) and its log is one summary line, not a line per file.
#
# Runs at every instrument load (fileloader.reload, stick mounted, card writable), so it copies only what changed:
#   - a stick folder that is there is mirrored: new or changed files (size or date) are copied, files gone from it are
#     removed from the card (an empty folder empties the card's copy);
#   - a stick folder that isn't there leaves the card's copy alone (as the stock loader does for the root);
#   - a file is not copied if it would leave less than MIN_FREE bytes on the card (it has about 1.3 GB free).
# uf2_14: a TREE (display/, 1.5 MB of program and text) keeps only TREE_MIN_FREE free, not the 300 MB kept for the
# big audio folders, and the files it can't copy make one summary line, not one each (the card ran down to 47 MB in
# 2026-12, and every load logged ~180 "NOT copied" lines).
# uf2_15: samples/ -> /home/alarm/samples/ (sc/19_sc_multisample's instruments, one subfolder each): mirrored whole
# like display/ (subfolders, one summary line) but only its audio files, and keeping the audio folders' MIN_FREE.
# uf2_17: midi/ -> /home/alarm/midi/ (sc/21_sc_mainspring's MIDI files, subfolders too): mirrored like samples/ but
# only .mid / .midi files, keeping TREE_MIN_FREE (they are tiny).
# Never raises; returns log lines only when something changed.
import os
import shutil

USB = "/mnt/memory/"
HOME = "/home/alarm/"
FOLDERS = [("radio", "radio"), ("words", "words"), ("records", "records")]   # (stick folder, under /home/alarm)
TREES = [("display", "display")]                        # mirrored whole (uf2_11)
AUDIO_TREES = [("samples", "samples")]                  # mirrored whole, audio files only (uf2_15)
MIDI_TREES = [("midi", "midi")]                         # mirrored whole, MIDI files only (uf2_17)
MIDI = (".mid", ".midi")
AUDIO = (".wav", ".aif", ".aiff", ".flac")
MIN_FREE = 300 * 1024 * 1024
TREE_MIN_FREE = 50 * 1024 * 1024                        # uf2_14: what a TREE leaves free


def audio_in(folder):
    try:
        return sorted(n for n in os.listdir(folder)
                      if n.lower().endswith(AUDIO) and not n.startswith(".") and os.path.isfile(os.path.join(folder, n)))
    except Exception:
        return []


def free_bytes(path):
    try:
        st = os.statvfs(path)
        return st.f_bavail * st.f_frsize
    except Exception:
        return None


def same(a, b):
    try:
        sa, sb = os.stat(a), os.stat(b)
    except Exception:
        return False
    return sa.st_size == sb.st_size and int(sa.st_mtime) == int(sb.st_mtime)


def copy_one(s, d, name, free, min_free):
    """Copy s to d unless it is unchanged. Returns "copied", None (unchanged) or a NOT copied line."""
    if same(s, d):
        return None
    size = os.path.getsize(s)
    have = free(os.path.dirname(d))
    old = os.path.getsize(d) if os.path.isfile(d) else 0
    if have is not None and have + old - size < min_free:
        return ("NOT copied %s (%d MB): the card would have less than %d MB free" %
                (name, size // (1024 * 1024), min_free // (1024 * 1024)))
    tmp = d + ".part"
    shutil.copyfile(s, tmp)
    shutil.copystat(s, tmp)                     # the date, so the next load sees it unchanged
    try:
        os.rename(tmp, d)                       # Linux replaces d in one step
    except OSError:
        os.remove(d)                            # Windows (the tests) won't rename onto a file
        os.rename(tmp, d)
    return "copied"


def mirror(src, dst, free=free_bytes, min_free=MIN_FREE):
    """Mirror the audio files of folder src into dst. Returns log lines."""
    log = []
    if not os.path.isdir(src):
        return log
    if not os.path.isdir(dst):
        os.makedirs(dst)
    names = audio_in(src)
    for name in audio_in(dst):
        if name not in names:
            os.remove(os.path.join(dst, name))
            log.append("removed " + name)
    for name in names:
        r = copy_one(os.path.join(src, name), os.path.join(dst, name), name, free, min_free)
        if r == "copied":
            log.append("copied " + name)
        elif r:
            log.append(r)
    return log


def skip(name, parts=False):
    if name.endswith(".part"):
        return not parts
    return name.startswith(".") or name == "__pycache__" or name.endswith(".pyc")


def files_in(folder, parts=False, only=None):
    """Every file under folder (relative paths with /), without __pycache__, .pyc or hidden files (and without
    .part files, a copy cut short, unless parts: the card's leftovers are removed). only: just these extensions."""
    out = []
    for root, dirs, files in os.walk(folder):
        dirs[:] = sorted(d for d in dirs if not skip(d))
        rel = os.path.relpath(root, folder).replace(os.sep, "/")
        for name in sorted(files):
            if not skip(name, parts) and (only is None or name.endswith(".part") or name.lower().endswith(only)):
                out.append(name if rel == "." else rel + "/" + name)
    return out


def mirror_tree(src, dst, free=free_bytes, min_free=MIN_FREE, only=None):
    """Mirror the whole folder src into dst (every file, subfolders too; only = just these extensions). Returns
    summary log lines."""
    if not os.path.isdir(src):
        return []
    names = files_in(src, only=only)
    if not os.path.isdir(dst):
        os.makedirs(dst)
    wanted = set(names)
    removed = 0
    for name in files_in(dst, parts=True, only=only):
        if name not in wanted:
            os.remove(os.path.join(dst, name))
            removed += 1
    for root, dirs, files in os.walk(dst, topdown=False):      # folders left empty
        if root != dst and not os.listdir(root):
            os.rmdir(root)
    copied, log, short, short_bytes = 0, [], [], 0
    for name in names:
        d = os.path.join(dst, name)
        if not os.path.isdir(os.path.dirname(d)):
            os.makedirs(os.path.dirname(d))
        r = copy_one(os.path.join(src, name), d, name, free, min_free)
        if r == "copied":
            copied += 1
        elif r:
            short.append(r)
            short_bytes += os.path.getsize(os.path.join(src, name))
    if len(short) == 1:
        log.append(short[0])
    elif short:                                                 # uf2_14: one line, not one per file
        log.append("NOT copied %d files (%d MB): the card would have less than %d MB free" %
                   (len(short), short_bytes // (1024 * 1024), min_free // (1024 * 1024)))
    if copied:
        log.insert(0, "copied %d file%s" % (copied, "" if copied == 1 else "s"))
    if removed:
        log.insert(0, "removed %d file%s" % (removed, "" if removed == 1 else "s"))
    return log


def mirror_audio_tree(src, dst, free=free_bytes, min_free=MIN_FREE):
    """uf2_15: a whole folder of audio (subfolders too), nothing else."""
    return mirror_tree(src, dst, free, min_free, only=AUDIO)


def mirror_midi_tree(src, dst, free=free_bytes, min_free=TREE_MIN_FREE):
    """uf2_17: a whole folder of MIDI files (subfolders too), nothing else."""
    return mirror_tree(src, dst, free, min_free, only=MIDI)


def copy_from_usb(usb=USB, home=HOME, folders=None, free=free_bytes, min_free=MIN_FREE, trees=None,
                  tree_min_free=TREE_MIN_FREE, audio_trees=None, midi_trees=None):
    """Mirror each stick folder. Returns log lines ("radio: copied x.wav", ...). Never raises."""
    out = []
    jobs = [(f, mirror, min_free) for f in (folders if folders is not None else FOLDERS)]
    jobs += [(t, mirror_tree, tree_min_free) for t in (trees if trees is not None else TREES)]
    jobs += [(t, mirror_audio_tree, min_free) for t in (audio_trees if audio_trees is not None else AUDIO_TREES)]
    jobs += [(t, mirror_midi_tree, tree_min_free) for t in (midi_trees if midi_trees is not None else MIDI_TREES)]
    for (stick, card), fn, keep in jobs:
        try:
            for line in fn(os.path.join(usb, stick), os.path.join(home, card), free, keep):
                out.append(stick + "/: " + line)
        except Exception as e:
            out.append(stick + "/: copy failed: " + str(e))
    return out
