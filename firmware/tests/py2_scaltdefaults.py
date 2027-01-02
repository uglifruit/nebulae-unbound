# The alt starting values SC patches declare (tools/sc_altdefaults.py), read the way the firmware reads them at a load,
# under the module's own Python 2.7: scconfig.read(patch) -> SettingManager(config).populateDefaultDict(the stock
# defaultnebsettings.txt) -> getDefault(key), which restoreAltToDefault() gives each alt channel. tools/py2check.sh runs
# it as  python2.7 -B firmware/tests/py2_scaltdefaults.py <firmware/src/.../nebulae> <repo>. Python 2 syntax on purpose.
import glob, os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
import scconfig
import settings

ok = [0, 0]


def check(name, cond, detail=""):
    ok[0 if cond else 1] += 1
    if not cond:
        print "  FAIL %s %s" % (name, detail)


stock = os.path.join(sys.argv[1], "..", "config", "defaultnebsettings.txt")
deflines = open(stock).readlines()
POTS = ["start_alt", "size_alt", "density_alt", "overlap_alt", "window_alt", "blend_alt", "pitch_alt"]
n = 0
for path in sorted(glob.glob(os.path.join(sys.argv[2], "sc", "[0-9]*_sc_*.scd"))):
    cfg = scconfig.read(path)
    declared = {}
    for k in POTS:
        if cfg and k in cfg:
            declared[k] = float(cfg[k][0])
    sm = settings.SettingManager(cfg)
    sm.populateDefaultDict(deflines, sm.defaultDict)
    name = os.path.basename(path)
    for k in POTS:
        got = sm.getDefault(k)
        check("%s %s" % (name, k), isinstance(got, float) and abs(got - declared.get(k, 0.0)) < 1e-9,
              "firmware default %r, declared %r" % (got, declared.get(k, 0.0)))
    check("%s speed_alt" % name, sm.getDefault("speed_alt") == 23.0, "input gain %r" % sm.getDefault("speed_alt"))
    if declared:
        n += 1
# a patch's other chunk lines still work beside the alt lines (Helix: pitchsteps / speedsteps / ignoregate)
cfg = scconfig.read(os.path.join(sys.argv[2], "sc", "30_sc_helix.scd"))
check("helix keeps its other options", cfg.get("pitchsteps") == ["hold"] and cfg.get("ignoregate") == ["freeze"], cfg)
check("patches declaring alt starts", n >= 15, n)
print "  sc alt defaults: %d patches declare alt starts; %d passed, %d failed" % (n, ok[0], ok[1])
sys.exit(1 if ok[1] else 0)
