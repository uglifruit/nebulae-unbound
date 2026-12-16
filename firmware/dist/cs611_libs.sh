#!/bin/sh
R=$HOME/cs611root
python3 /mnt/c/Users/andyu/Documents/NebulaePD/tools/armroot.py $R $R/usr/bin/csound $R/usr/lib/libcsound64.so.6.0 $R/usr/lib/csound/plugins64-6.0/*.so 2>&1 | tail -8
qemu-arm-static -L $R -E OPCODE6DIR64=$R/usr/lib/csound/plugins64-6.0 $R/usr/bin/csound --version 2>&1 | head -5
