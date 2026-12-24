#!/bin/bash
# Usage: run.sh <tree> <label>
# Builds the kernel of <tree> in release mode with the kernel's own tool chain and runs the
# regression test suite under QEMU/KVM with 4 CPUs. Sources are not modified.
set -u
TREE=$1; LABEL=$2
OUT=/root/no-panic-tools/boot-test/$LABEL; mkdir -p $OUT
export VDSO_LIBRARY_DIR=/root/linux_vdso
export PATH=/nix/store/45vw46wrjpz3nnq4vcr2am24caydwls0-qemu-10.2.1/bin:$TREE/target/private-osdk/bin:$PATH
export OVMF_PATH=/root/ovmf/release
cd $TREE || exit 2
( OSDK_LOCAL_DEV=1 cargo install cargo-osdk --path osdk --root target/private-osdk ) > $OUT/osdk-install.log 2>&1 || { echo "osdk install failed"; exit 3; }
mkdir -p test/initramfs/build
# A directory with a prebuilt initramfs image and data-disk images, e.g. the
# test/initramfs/build directory of a checkout in which `make initramfs` has been run.
SRC=${INITRAMFS_BUILD_DIR:?set INITRAMFS_BUILD_DIR}
ln -sfn $(readlink -f $SRC/initramfs.cpio.gz) test/initramfs/build/initramfs.cpio.gz
for img in ext2.img exfat.img ltp_dev.img nvme0n1.img; do rm -f test/initramfs/build/$img; cp --sparse=always $SRC/$img test/initramfs/build/$img; done
( timeout 2700 make -o initramfs run_kernel AUTO_TEST=regression SMP=4 RELEASE=1 CARGO_OSDK=$TREE/target/private-osdk/bin/cargo-osdk ) > $OUT/run.log 2>&1
echo "exit: $?" >> $OUT/run.log
cp qemu.log $OUT/qemu.log 2>/dev/null
tail -n 100 $OUT/qemu.log 2>/dev/null | grep -q "^All regression tests passed." && echo PASS > $OUT/verdict || echo FAIL > $OUT/verdict
git status --short kernel ostd | sha256sum > $OUT/source-status.sha256
du -sh target 2>/dev/null | tee $OUT/target-size.txt
