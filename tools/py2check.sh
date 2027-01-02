#!/bin/sh
# The firmware under the module's own Python 2.7.18, in WSL (qemu-arm-static), from the SD image:
#   MSYS_NO_PATHCONV=1 wsl -u andy -- sh /mnt/c/Users/andyu/Documents/NebulaePD/tools/py2check.sh
# 1. once: /usr/bin/python2.7 and /usr/lib/python2.7 out of SDImage/nebulae_stock_pi4.img (debugfs, read-only, no
#    mount) into ~/py2root, plus every library they need (tools/armroot.py);
# 2. compiles every firmware/src .../nebulae/*.py with it (compile() only: no .pyc written);
# 3. runs firmware/tests/py2_crashwatch.py with it (uf2_9's crash/freeze reports, the last-resort watcher included)
#    and firmware/tests/py2_bootclock.py (uf2_13's experimental CPU clock), and firmware/tests/py2_scaltdefaults.py
#    (the SC patches' alt starting values, read as a load reads them).
# Needs: debugfs (e2fsprogs), qemu-arm-static, arm-linux-gnueabihf-readelf (as armroot.py).
set -e
REPO=/mnt/c/Users/andyu/Documents/NebulaePD
IMG=$REPO/SDImage/nebulae_stock_pi4.img
OFF=$((411648 * 512))
R=${PY2ROOT:-$HOME/py2root}
SRC=$REPO/firmware/src/QB_Nebulae_V2/Code/nebulae
if [ ! -x "$R/usr/bin/python2.7" ] || [ ! -d "$R/usr/lib/python2.7" ]; then
    echo "extracting the module's Python 2.7 into $R"
    mkdir -p "$R/usr/bin" "$R/usr/lib"
    debugfs -R "dump /usr/bin/python2.7 $R/usr/bin/python2.7" "$IMG?offset=$OFF" 2>/dev/null
    chmod +x "$R/usr/bin/python2.7"
    debugfs -R "rdump /usr/lib/python2.7 $R/usr/lib" "$IMG?offset=$OFF" 2>/dev/null
    python3 "$REPO/tools/armroot.py" "$R" "$R/usr/bin/python2.7" "$R"/usr/lib/python2.7/lib-dynload/*.so | tail -2
fi
PY="qemu-arm-static -L $R $R/usr/bin/python2.7 -B"
cat > /tmp/neb_py2c.py <<'EOF'
import sys, glob
bad = 0
files = sorted(glob.glob(sys.argv[1] + "/*.py"))
for p in files:
    try:
        compile(open(p).read(), p, "exec")
    except SyntaxError as e:
        bad += 1
        print "SYNTAX ERROR", p, e
print "%d firmware files compiled with Python %s, %d errors" % (len(files), sys.version.split()[0], bad)
sys.exit(1 if bad else 0)
EOF
$PY /tmp/neb_py2c.py "$SRC"
$PY "$REPO/firmware/tests/py2_crashwatch.py" "$SRC" 2>/dev/null
$PY "$REPO/firmware/tests/py2_bootclock.py" "$SRC"
$PY "$REPO/firmware/tests/py2_scaltdefaults.py" "$SRC" "$REPO"
