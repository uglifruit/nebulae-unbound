#!/bin/sh
R=$HOME/cs611root
cd /mnt/c/Users/andyu/Documents/NebulaePD/firmware/dist/morph611
NAME=${1:-boot}
date
/usr/bin/time -v timeout 7200 qemu-arm-static -L $R -E OPCODE6DIR64=$HOME/emptyplug $R/usr/bin/csound -d -W -f -i noise_in.wav -o $NAME.wav $NAME.csd > $NAME.out 2>&1
echo "exit $?"
date
tail -25 $NAME.out
