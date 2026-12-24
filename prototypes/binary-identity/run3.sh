#!/bin/bash
set -u
W=/root/no-panic-tools/binid; C=$W/tree; OUT=$W/out
export VDSO_LIBRARY_DIR=/root/linux_vdso PATH=$C/target/private-osdk/bin:$PATH RUSTC_WRAPPER=$W/rustc-noloc.sh
f=$C/kernel/core/src/process/signal/mod.rs
# insert one cfg-gated attribute line before the first function that logs (shifts line!() of the log statements)
python3 - "$f" <<'PY'
import sys,re
p=sys.argv[1]; s=open(p).read().split('\n')
i=next(k for k,l in enumerate(s) if 'debug!("Ignore signal' in l)
j=max(k for k in range(i) if re.match(r'\s*(pub(\(crate\))? )?fn ', s[k]))
s.insert(j, s[j][:len(s[j])-len(s[j].lstrip())] + '#[cfg_attr(flux, flux::spec(fn(..)))]')
open(p,'w').write('\n'.join(s))
PY
(cd $C/kernel && cargo osdk build --release --boot-method vmm-direct > $OUT/build-logline-noloc.log 2>&1); echo "logline $?" >> $OUT/status
cp $C/target/x86_64-unknown-none/release/asterinas-osdk-bin $OUT/logline-noloc.elf; echo done3 >> $OUT/status
