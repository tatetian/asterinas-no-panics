#!/usr/bin/env python3
import os, subprocess, sys, time, shutil
from pathlib import Path
OUT=Path(__file__).resolve().parent.parent
ROOT=Path(os.environ.get('EXPERIMENT_ROOT','/root/no-panic-tools/aster-exp2'))
TARGET=Path('/root/no-panic-tools/target-flux2')
if shutil.disk_usage('/').free < 10*1024**3: sys.exit('STOP: free space below 10 GiB')
if TARGET.exists():
 size=int(subprocess.check_output(['du','-sb',str(TARGET)]).split()[0])
 if size >= 5_000_000_000: sys.exit('STOP: target directory reached 5 GB')
pkg, label=sys.argv[1:3]
normal='--normal' in sys.argv
extra=[a for a in sys.argv[3:] if a!='--normal']
env=os.environ.copy();env.update(CARGO_TARGET_DIR=str(TARGET),CARGO_UNSTABLE_BUILD_STD='core,alloc,compiler_builtins',CARGO_UNSTABLE_BUILD_STD_FEATURES='compiler-builtins-mem',VDSO_LIBRARY_DIR='/root/linux_vdso',CARGO_NET_OFFLINE='true',CARGO_INCREMENTAL='0',RUSTFLAGS='--check-cfg cfg(ktest) -C no-redzone=y -C relocation-model=static -C target-feature=+ermsb')
cmd=['cargo','+nightly-2026-11-16','check','-Zbuild-std=core,alloc,compiler_builtins'] if normal else ['cargo','+nightly-2026-11-23','flux','check']
cmd+=['-p',pkg,'--target','x86_64-unknown-none','--message-format','short']+extra
# Each experiment enables only its target; unchecked dependencies remain ordinary Rust.
backups = {}
for rel, name in [('kernel/libs/cpio-decoder', 'cpio-decoder'), ('kernel/core', 'aster-core'), ('kernel/libs/ring-buffer', 'ring-buffer'), ('kernel/libs/jhash', 'jhash')]:
    manifest = ROOT/rel/'Cargo.toml'
    old = manifest.read_text()
    if '[package.metadata.flux]' in old:
        backups[manifest] = old
        manifest.write_text(old.replace('enabled = false', 'enabled = true') if name == pkg else old.replace('enabled = true', 'enabled = false'))
start=time.monotonic()
with (OUT/'logs'/f'{label}.log').open('w') as f:
 f.write('ROOT: '+str(ROOT)+'\nCOMMAND: '+' '.join(cmd)+'\nFLUXFLAGS: '+env.get('FLUXFLAGS', '')+'\n');f.flush()
 try:
  p=subprocess.run(cmd,cwd=ROOT/'kernel',env=env,stdout=f,stderr=subprocess.STDOUT)
 finally:
  for manifest, old in backups.items(): manifest.write_text(old)
 elapsed=time.monotonic()-start
 f.write(f'\nEXIT: {p.returncode}\nELAPSED_SECONDS: {elapsed:.3f}\n')
print(f'{label}: exit={p.returncode}, seconds={elapsed:.3f}',flush=True)
print('\n'.join(line for line in (OUT/'logs'/f'{label}.log').read_text().splitlines() if any(key in line for key in ('error', 'summary.', 'EXIT:', 'ELAPSED', 'bug caught')))[-14000:])

sys.exit(p.returncode)
