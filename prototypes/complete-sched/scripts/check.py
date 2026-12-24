#!/usr/bin/env python3
import os,sys,time,subprocess,shutil,json,fcntl,gzip
from pathlib import Path
OUT=Path(__file__).resolve().parent.parent
ROOT=Path('/root/no-panic-tools/aster-exp7'); TARGET=Path('/root/no-panic-tools/target-flux7')
lock=open('/tmp/stoic-full-check.lock','w')
try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
except BlockingIOError: sys.exit('STOP: another P9 check is running')
label=sys.argv[1]; mode=sys.argv[2] if len(sys.argv)>2 else 'sched'
if shutil.disk_usage('/').free < 8*1024**3: sys.exit('STOP: <8 GiB disk free')
if TARGET.exists() and int(subprocess.check_output(['du','-sb',str(TARGET)]).split()[0])>=3*1024**3: sys.exit('STOP: target >=3 GiB')
if mode=='full':
 counter=OUT/'logs/full-runs.json'
 runs=json.loads(counter.read_text()) if counter.exists() else []
 if len(runs)>=20: sys.exit('STOP: six full runs already launched')
 subprocess.run(['free','-g'])
 available=int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))*1024
 if available<9*1024**3: sys.exit('WAIT: <9 GiB RAM available')
 runs.append(dict(label=label,available_bytes=available));counter.write_text(json.dumps(runs,indent=2))
env=os.environ.copy();env.update(CARGO_TARGET_DIR=str(TARGET),VDSO_LIBRARY_DIR='/root/linux_vdso',CARGO_NET_OFFLINE='true',CARGO_INCREMENTAL='0',CARGO_UNSTABLE_BUILD_STD='core,alloc,compiler_builtins',CARGO_UNSTABLE_BUILD_STD_FEATURES='compiler-builtins-mem',RUSTFLAGS='--check-cfg cfg(ktest) -C no-redzone=y -C relocation-model=static -C target-feature=+ermsb')
env['FLUX_DRIVER']=str(OUT/'scripts/capture.py');env['STOIC_RUN_LABEL']=label
env['FLUXFLAGS']='-Fcatch-bugs -Fsummary -Ftimings -Ffixpoint-timeout=20'
manifest=ROOT/'kernel/core/Cargo.toml'; original=manifest.read_text()
if '\ninclude =' in original: sys.exit('STOP: manifest already filtered; another check may be running')
if mode not in ('full','normal'): manifest.write_text(original+'\ninclude = ["'+('glob:**/sched/**' if mode=='sched' else mode)+'"]\n')
cmd=['cargo','+nightly-2026-11-16','check','-Zbuild-std=core,alloc,compiler_builtins','-Zbuild-std-features=compiler-builtins-mem'] if mode=='normal' else ['cargo','+nightly-2026-11-23','flux','check']
cmd+=['-p',os.environ.get('STOIC_CHECK_PACKAGE','aster-core'),'--target','x86_64-unknown-none','--message-format','short']
(ROOT/'kernel/core/src/lib.rs').touch()
start=time.monotonic()
logpath=OUT/'logs'/(f'{label}.log.gz' if mode=='full' else f'{label}.log')
with (gzip.open(logpath,'wt') if mode=='full' else logpath.open('w')) as f:
 f.write('MODE: '+mode+'\nMANIFEST_INCLUDE: '+('glob:**/sched/**' if mode=='sched' else ('NONE' if mode in ('full','normal') else mode))+'\nCOMMAND: '+repr(cmd)+'\nFLUXFLAGS: '+env['FLUXFLAGS']+'\n');f.flush()
 try:
  if mode=='full':
   p=subprocess.Popen(cmd,cwd=ROOT/'kernel',env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
   for line in p.stdout: f.write(line)
   p.wait()
  else:
   p=subprocess.run(cmd,cwd=ROOT/'kernel',env=env,stdout=f,stderr=subprocess.STDOUT)
 finally:
  manifest.write_text(original)
 timings=ROOT/'log/aster_core-timings.json'
 if mode!='normal' and timings.exists(): shutil.copyfile(timings,OUT/'logs'/f'{label}-timings.json')
 elapsed=time.monotonic()-start;f.write(f'\nEXIT: {p.returncode}\nELAPSED_SECONDS: {elapsed:.3f}\n')
print(json.dumps(dict(label=label,mode=mode,exit=p.returncode,seconds=elapsed)))
