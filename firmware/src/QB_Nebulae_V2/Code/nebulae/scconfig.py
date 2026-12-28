# uf2_18: a SuperCollider patch's own config chunk.
# A Csound instrument declares firmware options in a nebconfigbegin / nebconfigend chunk (instrparser.py), and
# controlhandler.py reads them (ignoregate, ...). A .scd file had no such thing (start_supercollider passed None), so
# an SC patch can now carry the same chunk as comment lines near its top:
#
#   // nebconfigbegin
#   // ignoregate,record
#   // pitchsteps,hold
#   // gatelevels,record,file
#   // nebconfigend
#
# Same shape as instrparser's dict: {"ignoregate": ["record"], ...}. Only the first MAX_LINES lines are read (the
# chunk belongs in the header). A patch without a chunk gets None, exactly as before. Never raises.
MAX_LINES = 120


def parse(lines):
    """{key: [values]} from the chunk in these lines, or None when there is none."""
    out = None
    inside = False
    for n, raw in enumerate(lines):
        if n >= MAX_LINES:
            break
        line = raw.strip()
        if not line.startswith("//"):
            if inside:
                break                   # the chunk ends at the first line that isn't a comment
            continue
        body = line[2:].strip()
        if body == "nebconfigbegin":
            inside = True
            out = {}
            continue
        if not inside:
            continue
        if body == "nebconfigend":
            break
        parts = [p.strip() for p in body.split(",")]
        if parts and parts[0]:
            out[parts[0]] = [p for p in parts[1:] if p]
    return out


def read(path):
    """The chunk of the .scd at path, or None (no chunk, no file, unreadable). Never raises."""
    try:
        with open(path, "r") as f:
            lines = []
            for _ in range(MAX_LINES):
                ln = f.readline()
                if not ln:
                    break
                lines.append(ln)
        return parse(lines)
    except Exception:
        return None
