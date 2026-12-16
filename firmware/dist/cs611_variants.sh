#!/bin/sh
R=$HOME/cs611root
cd /mnt/c/Users/andyu/Documents/NebulaePD/firmware/dist/morph611
for n in v0_full v1_novoc v2_nomincer v3_noverb v4_noscale v5_notablewa; do
  ( timeout 3000 qemu-arm-static -L $R -E OPCODE6DIR64=$HOME/emptyplug $R/usr/bin/csound -d -W -f -i noise_in.wav -o $n.wav $n.csd > $n.out 2>&1; echo "$n exit $?" >> variants_result.txt ) &
done
wait
