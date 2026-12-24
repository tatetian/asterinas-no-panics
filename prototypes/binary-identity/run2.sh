#!/bin/bash
set -u
SRC=/root/Workspace/asterinas-no-panic; W=/root/no-panic-tools/binid; C=$W/tree; OUT=$W/out
export VDSO_LIBRARY_DIR=/root/linux_vdso PATH=$C/target/private-osdk/bin:$PATH
export RUSTC_WRAPPER=$W/rustc-noloc.sh
ELF=$C/target/x86_64-unknown-none/release/asterinas-osdk-bin
sig=$C/kernel/core/src/process/signal
cp $SRC/kernel/core/src/process/signal/sig_num.rs $sig/; cp $SRC/kernel/core/src/process/signal/sig_disposition.rs $sig/
rm -rf $C/target/x86_64-unknown-none $C/target/release $C/target/osdk
(cd $C/kernel && cargo osdk build --release --boot-method vmm-direct > $OUT/build-base-noloc.log 2>&1); echo "noloc base $?" >> $OUT/status; cp $ELF $OUT/base-noloc.elf
python3 $W/annotate.py $C
(cd $C/kernel && cargo osdk build --release --boot-method vmm-direct > $OUT/build-annotated-noloc.log 2>&1); echo "noloc annotated $?" >> $OUT/status; cp $ELF $OUT/annotated-noloc.elf
echo done2 >> $OUT/status
