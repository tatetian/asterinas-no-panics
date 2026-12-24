#!/bin/bash
# Rebuilds the driver and the initramfs that contains it.
set -e
cd /root/no-panic-tools/unwind-bench/fi
musl-gcc -static -O1 -Wall -o fi fi.c
rm -rf root && mkdir root && cd root
zcat /root/no-panic-tools/aster-pa/test/initramfs/build/initramfs.cpio.gz | cpio -idm 2>/dev/null
cp ../fi ./fi && chmod 755 fi
rm -f benchmark/common/bench_runner.sh
printf '#!/bin/sh\n# Experiment: run one fault-injection scenario.\nexec /fi "$1" "$2"\n' > benchmark/common/bench_runner.sh
chmod 755 benchmark/common/bench_runner.sh
find . | cpio -o -H newc 2>/dev/null | gzip -1 > ../initramfs-fi.cpio.gz
cd .. && rm -rf root
cp initramfs-fi.cpio.gz /root/no-panic-tools/aster-fi/test/initramfs/build/initramfs.cpio.gz
