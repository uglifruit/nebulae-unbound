#!/bin/sh
R=$HOME/cs611root
cd /mnt/c/Users/andyu/Documents/NebulaePD/firmware/dist/tabla611
timeout 3600 qemu-arm-static -L $R -E OPCODE6DIR64=$HOME/emptyplug $R/usr/bin/csound -d -W -f -i silence.wav -o /tmp/t611.wav t611.csd > t611.out 2>&1
echo "exit $?"
grep -a -o "free(): invalid pointer\|double free\|corrupted[^\n]*\|Segmentation\|Score finished\|INIT ERROR[^\n]*\|PERF ERROR[^\n]*\|overall amps[^\n]*\|real: [0-9.]*s, CPU: [0-9.]*s" t611.out | sort | uniq -c
