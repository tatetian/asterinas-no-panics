#!/usr/bin/env python3
"""Resource-guarded, offline stage runner; optional --include is exploration only."""
import argparse,json,os,pathlib,shutil,subprocess,time
OUT=pathlib.Path(__file__).resolve().parents[1]
ROOT=pathlib.Path('/root/no-panic-tools/aster-exp4'); TARGET=pathlib.Path('/root/no-panic-tools/target-flux4')
a=argparse.ArgumentParser();a.add_argument('stage');a.add_argument('--include');a.add_argument('--normal',action='store_true');a.add_argument('--mir',action='store_true');args=a.parse_args()
if shutil.disk_usage('/').free < 8*1024**3: raise SystemExit('STOP: disk below 8 GiB')
if TARGET.exists() and int(subprocess.check_output(['du','-sb',str(TARGET)]).split()[0])>=4_000_000_000: raise SystemExit('STOP: target >=4 GB')
subprocess.run(['free','-g'],check=True)
mem=int(next(l.split()[1] for l in pathlib.Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))*1024
if not args.include and not args.normal and mem<9*1024**3: raise SystemExit('WAIT: available memory below 9 GiB; retry later')
d=OUT/'results'/args.stage
if d.exists() and (d/'time.json').exists(): raise SystemExit('Refusing to overwrite a completed measurement; choose a fresh stage label')
d.mkdir(exist_ok=True)
# Retain the exact library state for each measurement.
subprocess.run(['tar','-czf',str(d/'specs.tar.gz'),'-C',str(OUT),'specs'],check=True)
env=os.environ.copy();env.update(CARGO_TARGET_DIR=str(TARGET),CARGO_UNSTABLE_BUILD_STD='core,alloc,compiler_builtins',CARGO_UNSTABLE_BUILD_STD_FEATURES='compiler-builtins-mem',VDSO_LIBRARY_DIR='/root/linux_vdso',CARGO_NET_OFFLINE='true',CARGO_INCREMENTAL='0',RUSTFLAGS='--check-cfg cfg(ktest) -C no-redzone=y -C relocation-model=static -C target-feature=+ermsb'+(' -Zalways-encode-mir' if args.mir else ''))
env['FLUX_DRIVER']=str(OUT/'scripts/driver-capture.py')
env['FLUXFLAGS']=f'-Fcatch-bugs -Fflux-verbose -Fsummary -Ftimings -Ffixpoint-timeout=20 -Flog-dir={d}'+(f' -Finclude={args.include}' if args.include else '')
cmd=['cargo','+nightly-2026-11-16','check','-Zbuild-std=core,alloc,compiler_builtins','-Zbuild-std-features=compiler-builtins-mem'] if args.normal else ['cargo','+nightly-2026-11-23','flux','check']
cmd+=(['--features','flux-specs'] if not args.normal else [])
cmd+=['-p','aster-core','--target','x86_64-unknown-none','--message-format','short']
(ROOT/'kernel/core/src/lib.rs').touch()
(d/'command.json').write_text(json.dumps(dict(command=cmd,fluxflags=env['FLUXFLAGS'],rustflags=env['RUSTFLAGS'],full=not args.include,available_memory=mem),indent=2))
with (d/'run.log').open('w') as f:
 p=subprocess.Popen(['python3',str(OUT/'scripts/timed.py'),str(d/'time.json')]+cmd,cwd=ROOT/'kernel',env=env,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
 while p.poll() is None:
  time.sleep(5)
  size=int(subprocess.check_output(['du','-sb',str(TARGET)]).split()[0]) if TARGET.exists() else 0
  if size>=4_000_000_000 or shutil.disk_usage('/').free<8*1024**3:
   import signal
   os.killpg(p.pid,signal.SIGTERM);raise SystemExit('STOP: resource limit reached')
import gzip
for file in d.iterdir():
 if file.suffix in ['.log','.jsonl'] or file.name.endswith('-timings.json'):
  with file.open('rb') as src,gzip.open(str(file)+'.gz','wb') as dst:shutil.copyfileobj(src,dst)
  file.unlink()
print(args.stage,'exit',p.returncode,flush=True)
raise SystemExit(p.returncode)
