#!/bin/sh
set -e
IMG=/mnt/c/Users/andyu/Documents/NebulaePD/SDImage/nebulae_stock_pi4.img
O=$((411648*512))
R=$HOME/cs611root
mkdir -p $R/usr/bin $R/usr/lib
cd $R
[ -s usr/bin/csound ] || debugfs -R "dump /usr/bin/csound $R/usr/bin/csound" "$IMG?offset=$O" 2>/dev/null
chmod +x usr/bin/csound
[ -s usr/lib/libcsound64.so.6.0 ] || debugfs -R "dump /usr/lib/libcsound64.so.6.0 $R/usr/lib/libcsound64.so.6.0" "$IMG?offset=$O" 2>/dev/null
[ -d usr/lib/csound ] || debugfs -R "rdump /usr/lib/csound $R/usr/lib" "$IMG?offset=$O" 2>/dev/null
ls -la usr/bin/csound usr/lib/libcsound64.so.6.0
ls usr/lib/csound
ls usr/lib/csound/* | head -5; ls usr/lib/csound/*/ | wc -l
which qemu-arm-static
