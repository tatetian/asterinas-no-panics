#!/usr/bin/env python3
"""No expected Rust errors or compiler crashes count as successful negative probes."""
from pathlib import Path
import os,subprocess,json,re,sys
root=Path(__file__).resolve().parent.parent
os.chdir(root)
env=dict(os.environ,FLUX_SYSROOT=os.environ.get('FLUX_SYSROOT','/root/.flux-patched3/sysroot'),CARGO_UNSTABLE_BUILD_STD='core,alloc,compiler_builtins',CARGO_UNSTABLE_BUILD_STD_FEATURES='compiler-builtins-mem',VDSO_LIBRARY_DIR='/root/linux_vdso',CARGO_NET_OFFLINE='true',CARGO_INCREMENTAL='0',RUSTFLAGS='--check-cfg cfg(ktest) -C no-redzone=y -C relocation-model=static -C target-feature=+ermsb -C debug-assertions=off -C overflow-checks=off',FLUXFLAGS='-Fcatch-bugs -Fsummary -Ftimings -Ffixpoint-timeout=10',CARGO_TARGET_DIR=str(root/'target-probes'))
results={}
for mode in ['positive','negative']:
 src=(root/f'probes/{mode}/lib.rs').read_text()
 (root/'probes/active.rs').write_text(src)
 p=subprocess.run(['cargo','+nightly-2026-11-23','flux','check','--manifest-path','probes/Cargo.toml','--target','x86_64-unknown-none','--message-format','short','-j4'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
 (root/f'probes/{mode}.log').write_text(p.stdout)
 errors=re.findall(r'active.rs:(\d+):\d+: error\[E0999\]: (.*)',p.stdout)
 diagnosed=set()
 for lineno,msg in errors:
  before=src.splitlines()[:int(lineno)]
  names=re.findall(r'pub fn (\w+)', '\n'.join(before))
  if names:
   name=names[-1]
   if name.startswith('effect_') and ('call to ' not in msg or '::panicking::' in msg):continue
   diagnosed.add(name)
 cases=json.loads((root/'probes/cases.json').read_text())
 missed=[c['name'] for c in cases if c['name'] not in diagnosed] if mode=='negative' else []
 ok=(p.returncode==0 and 'Functions checked:' in p.stdout) if mode=='positive' else (p.returncode!=0 and not missed and not re.search(r': error(?!\[E0999\])|error\[E(?!0999)\d+\]|internal compiler error|panicked at',p.stdout))
 results[mode]=dict(ok=ok,exit=p.returncode,diagnosed=sorted(diagnosed),missing=missed)
 print(mode,json.dumps(results[mode]),flush=True)
(root/'probes/results.json').write_text(json.dumps(results,indent=2)+'\n')
(root/'probes/active.rs').write_text((root/'probes/positive/lib.rs').read_text())
sys.exit(not all(r['ok'] for r in results.values()))
