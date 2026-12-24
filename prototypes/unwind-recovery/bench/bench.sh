#!/bin/bash
# Usage: [STACK=<pages>] bench.sh <tree> <label> [extra rustflags]
# Builds the kernel of <tree> in release mode (plus the extra compiler flags, if any) and runs
# LMbench's getppid benchmark (lat_syscall null) once under QEMU/KVM. Sources are not modified.
set -u
TREE=$1; LABEL=$2; EXTRA=${3:-}
OUT=/root/no-panic-tools/unwind-bench/runs/$LABEL; mkdir -p $OUT
export VDSO_LIBRARY_DIR=/root/linux_vdso
export PATH=/nix/store/45vw46wrjpz3nnq4vcr2am24caydwls0-qemu-10.2.1/bin:$TREE/target/private-osdk/bin:$PATH
export OVMF_PATH=/root/ovmf/release
[ -n "$EXTRA" ] && export RUSTFLAGS="$EXTRA"
cd $TREE || exit 2
if [ ! -x target/private-osdk/bin/cargo-osdk ]; then
  ( OSDK_LOCAL_DEV=1 cargo install cargo-osdk --path osdk --root target/private-osdk ) > $OUT/osdk-install.log 2>&1 || { echo "osdk install failed"; exit 3; }
fi
rm -f qemu.log   # so that a failed run cannot leave the log of an earlier one behind
( timeout 1800 make -o initramfs run_kernel BENCHMARK=${BENCH:-lmbench/process_getppid_lat} RELEASE=1 ${STACK:+OSTD_TASK_STACK_SIZE_IN_PAGES=$STACK} ${PROFILE_ARGS:-} CARGO_OSDK=$TREE/target/private-osdk/bin/cargo-osdk ) > $OUT/run.log 2>&1
echo "exit: $?" >> $OUT/run.log
cp qemu.log $OUT/qemu.log 2>/dev/null
grep -a "Simple syscall" $OUT/qemu.log $OUT/run.log 2>/dev/null | head -3
