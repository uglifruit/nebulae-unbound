#!/bin/sh
pkill -f "cs611root/usr/bin/csound" 2>/dev/null
R=$HOME/cs611root
mkdir -p $HOME/emptyplug
cd /mnt/c/Users/andyu/Documents/NebulaePD/firmware/dist/morph611
timeout 120 qemu-arm-static -L $R -E OPCODE6DIR64=$HOME/emptyplug $R/usr/bin/csound --version 2>&1 | head -3
