#!/bin/bash
# Usage: run-fi.sh <scenario> [kill|item]
# Boots the fault-injection kernel once and runs one scenario as the init process.
set -u
S=$1; M=${2:-asis}
TREE=/root/no-panic-tools/aster-fi
OUT=/root/no-panic-tools/unwind-bench/fi/runs/$S-$M${TAG:-}; mkdir -p $OUT
export VDSO_LIBRARY_DIR=/root/linux_vdso
export PATH=/nix/store/45vw46wrjpz3nnq4vcr2am24caydwls0-qemu-10.2.1/bin:$TREE/target/private-osdk/bin:$PATH
export OVMF_PATH=/root/ovmf/release
cd $TREE || exit 2
if [ ! -x target/private-osdk/bin/cargo-osdk ]; then
  ( OSDK_LOCAL_DEV=1 cargo install cargo-osdk --path osdk --root target/private-osdk ) > $OUT/osdk-install.log 2>&1 || { echo "osdk install failed"; exit 3; }
fi
B="$S"; [ "$M" != asis ] && B="$S $M"
( timeout ${TMO:-600} make -o initramfs run_kernel BENCHMARK="$B" RELEASE=1 OSTD_TASK_STACK_SIZE_IN_PAGES=16 CARGO_OSDK=$TREE/target/private-osdk/bin/cargo-osdk ) > $OUT/run.log 2>&1
echo "exit: $?" >> $OUT/run.log
cp qemu.log $OUT/qemu.log 2>/dev/null
grep -a -E "SCENARIO|RESULT|DONE|Oops|panic|sanity|reaped|after|poll|kill\(|before|creating|main thread|this process|sleepers" $OUT/qemu.log | cut -c1-200
tail -n 1 $OUT/run.log
