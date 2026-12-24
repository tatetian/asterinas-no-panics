#!/usr/bin/env python3
import os, subprocess, sys, time, shutil, json, resource
from pathlib import Path
OUT=Path(__file__).resolve().parent.parent
ROOT=Path('/root/no-panic-tools/aster-exp8')
TARGET=Path('/root/no-panic-tools/target-flux8')
label=sys.argv[1]; mode=sys.argv[2] if len(sys.argv)>2 else 'filtered'
if shutil.disk_usage('/').free < 8*1024**3: sys.exit('STOP: free space below 8 GiB')
if TARGET.exists() and int(subprocess.check_output(['du','-sb',str(TARGET)]).split()[0]) >= 3_000_000_000: sys.exit('STOP: target >= 3 GB')
if mode == 'full' and (OUT/'logs/HOLD_FINAL').exists(): sys.exit('HOLD: final coverage audit pending')
if mode == 'full':
 mem=Path('/proc/meminfo').read_text(); avail=int(mem.split('MemAvailable:')[1].split()[0])*1024
 if avail < 9*1024**3: sys.exit('WAIT: available memory below 9 GiB')
env=os.environ.copy();env.update(CARGO_TARGET_DIR=str(TARGET),CARGO_UNSTABLE_BUILD_STD='core,alloc,compiler_builtins',CARGO_UNSTABLE_BUILD_STD_FEATURES='compiler-builtins-mem',VDSO_LIBRARY_DIR='/root/linux_vdso',CARGO_NET_OFFLINE='true',CARGO_INCREMENTAL='0',RUSTFLAGS='--check-cfg cfg(ktest) -C no-redzone=y -C relocation-model=static -C target-feature=+ermsb')
flags='-Fcatch-bugs -Fsummary -Ftimings -Ffixpoint-timeout=20 -Flog-dir='+str(OUT/'logs'/label)
flags += ' ' + os.environ.get('FLUX8_EXTRA_FLAGS', '')
config=ROOT/'kernel/.flux/config.toml'
config.parent.mkdir(exist_ok=True)
config.write_text('[package.aster-core]\nfluxflags = ["-Finclude=def:ipc::", "-Finclude=def:syscall::semget::", "-Finclude=def:syscall::semop::", "-Finclude=def:syscall::semctl::"]\n' if mode == 'filtered' else '')
env['FLUX_DRIVER']=str(OUT/'scripts/driver-capture.py')
if mode == 'filtered' and os.environ.get('FLUX8_INCLUDE'):
 config.write_text('[package.aster-core]\nfluxflags = ['+json.dumps('-Finclude=def:'+os.environ['FLUX8_INCLUDE'])+']\n')
if mode == 'full':
 flags += ' -Fflux-verbose'
 env['FLUX_DRIVER']=str(OUT/'scripts/driver-capture.py')
env['FLUXFLAGS']=flags
cmd=['cargo','+nightly-2026-11-16','check','-Zbuild-std=core,alloc,compiler_builtins','-Zbuild-std-features=compiler-builtins-mem'] if mode=='normal' else ['cargo','+nightly-2026-11-23','flux','check']
cmd+=['-p','aster-core','--target','x86_64-unknown-none','--message-format','short']+sys.argv[3:]
(ROOT/'kernel/core/src/lib.rs').touch()
start=time.monotonic()
with (OUT/'logs'/f'{label}.log').open('w') as f:
 f.write('COMMAND: '+repr(cmd)+'\nFLUXFLAGS: '+flags+'\nCONFIG: '+config.read_text()+'\n');f.flush()
 p=subprocess.run(cmd,cwd=ROOT/'kernel',env=env,stdout=f,stderr=subprocess.STDOUT)
 elapsed=time.monotonic()-start
 f.write(f'\nEXIT: {p.returncode}\nELAPSED_SECONDS: {elapsed:.3f}\n')
(OUT/'logs'/f'{label}-metrics.json').write_text(json.dumps({'label':label,'mode':mode,'command':cmd,'flags':flags,'config':config.read_text(),'exit_code':p.returncode,'wall_seconds':elapsed,'max_rss_kib':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,'disk_free_bytes':shutil.disk_usage('/').free,'target_bytes':int(subprocess.check_output(['du','-sb',str(TARGET)]).split()[0])},indent=2))
print(f'{label}: exit={p.returncode}, seconds={elapsed:.3f}',flush=True)
