#!/bin/bash
# Binary-identity experiment: do annotation-only changes leave the kernel image unchanged?
set -u
SRC=/root/Workspace/asterinas-no-panic
W=/root/no-panic-tools/binid
C=$W/tree
OUT=$W/out; mkdir -p $OUT
[ -d $C ] || { mkdir -p $C; (cd $SRC && tar cf - --exclude=./target --exclude=./.git --exclude=./no-panic --exclude=./task.md .) | (cd $C && tar xf -); }
cd $C
export VDSO_LIBRARY_DIR=/root/linux_vdso
[ -x $C/target/private-osdk/bin/cargo-osdk ] || OSDK_LOCAL_DEV=1 cargo install cargo-osdk --path osdk --root $C/target/private-osdk > $OUT/osdk-install.log 2>&1
export PATH=$C/target/private-osdk/bin:$PATH
ELF=$C/target/x86_64-unknown-none/release/asterinas-osdk-bin
build() { # $1 = label, $2 = extra rustflags
  (cd $C/kernel && RUSTFLAGS="$2" cargo osdk build --release --boot-method vmm-direct > $OUT/build-$1.log 2>&1)
  echo "build $1 exit $?" >> $OUT/status
  cp $ELF $OUT/$1.elf
  for s in .text .rodata .data .eh_frame .gcc_except_table; do
    objcopy -O binary --only-section=$s $OUT/$1.elf $OUT/$1$s.bin 2>/dev/null
    echo "$1 $s $(stat -c %s $OUT/$1$s.bin 2>/dev/null) $(sha256sum < $OUT/$1$s.bin | cut -c1-16)" >> $OUT/sections
  done
  echo "$1 whole $(sha256sum < $OUT/$1.elf | cut -c1-16)" >> $OUT/sections
}
annotate() { python3 $W/annotate.py $C; }
restore()  { cp $SRC/kernel/core/src/process/signal/sig_num.rs $C/kernel/core/src/process/signal/sig_num.rs
             cp $SRC/kernel/core/src/process/signal/sig_disposition.rs $C/kernel/core/src/process/signal/sig_disposition.rs; }
: > $OUT/sections; : > $OUT/status
build base ""
touch $C/kernel/core/src/process/signal/sig_num.rs
build base-again ""          # reproducibility of the build itself
annotate
build annotated ""
restore
build base-noloc "-Zlocation-detail=none"
annotate
build annotated-noloc "-Zlocation-detail=none"
restore
echo done >> $OUT/status
