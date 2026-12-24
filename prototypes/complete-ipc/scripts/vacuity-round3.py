#!/usr/bin/env python3
"""Supplementary non-vacuity probes. These do NOT meet A7's clean-module prerequisite."""
import os,subprocess,json,gzip,hashlib,difflib
from pathlib import Path
OUT=Path(__file__).resolve().parent.parent
ROOT=Path('/root/no-panic-tools/aster-exp8')
sem='kernel/core/src/ipc/semaphore/system_v/sem.rs'
ss='kernel/core/src/ipc/semaphore/system_v/sem_set.rs'
cases=[
 ('V1',sem,'    fn new(sops: Vec<SemBuf>', 'ipc::semaphore::system_v::sem::PendingOp::new'),
 ('V2',sem,'    pub(super) fn blocker(', 'ipc::semaphore::system_v::sem::PendingOp::blocker'),
 ('V3',sem,'fn perform_atomic_semop(', 'ipc::semaphore::system_v::sem::perform_atomic_semop'),
 ('V4',ss,'    pub(in crate::ipc) fn new(', 'ipc::semaphore::system_v::sem_set::SemaphoreSet::new'),
 ('V5',ss,'    pub(crate) fn num_sems(', 'ipc::semaphore::system_v::sem_set::SemaphoreSet::num_sems'),
]
results=[];(OUT/'vacuity').mkdir(exist_ok=True)
config=ROOT/'kernel/.flux/config.toml';original_config=config.read_bytes()
try:
 for label,rel,marker,owner in cases:
  p=ROOT/rel;old=p.read_text();start=old.index(marker);pos=old.index('{',start)+1
  new=old[:pos]+'\n        assert!(false);'+old[pos:]
  seed_line=new[:new.index('assert!(false);',pos)].count('\n')+1
  (OUT/'vacuity'/f'{label}.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/'+rel,tofile='b/'+rel)))
  try:
   p.write_text(new)
   env=os.environ.copy();env['FLUX8_INCLUDE']=owner
   ret=subprocess.run(['python3',str(OUT/'scripts/check.py'),label,'filtered'],env=env).returncode
   detected=[]
   with gzip.open(OUT/'logs'/label/'driver-stderr.jsonl.gz','rt') as f:
    for line in f:
     try:d=json.loads(line)
     except ValueError:continue
     if d.get('level')!='error':continue
     if 'assertion might fail' not in d.get('message','') and '::panicking::panic' not in d.get('message',''):continue
     if any(s.get('is_primary') and s['file_name']==rel and s['line_start']==seed_line for s in d.get('spans',[])):
      detected.append(d['message'])
  finally:p.write_text(old)
  results.append(dict(label=label,function=owner,file=rel,seed_line=seed_line,detected=bool(detected),diagnostics=detected,restored_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),prerequisite_clean_module=False))
  (OUT/'vacuity/results.json').write_text(json.dumps(results,indent=2)+'\n')
  print(label+': assertion rejected='+str(bool(detected)),flush=True)
finally:config.write_bytes(original_config)
