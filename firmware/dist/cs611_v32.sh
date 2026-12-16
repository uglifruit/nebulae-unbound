#!/bin/sh
R=$HOME/cs611root
cd /mnt/c/Users/andyu/Documents/NebulaePD/firmware/dist/morph611
for n in v1_novoc_32 v2_nomincer_32 v3_noverb_32 v4_noscale_32 v5_notablewa_32; do
  ( timeout 3000 qemu-arm-static -L $R -E OPCODE6DIR64=$HOME/emptyplug $R/usr/bin/csound -d -W -f -i noise_in.wav -o $n.wav $n.csd > $n.out 2>&1; echo "$n exit $?" >> variants_result.txt ) &
done
wait
