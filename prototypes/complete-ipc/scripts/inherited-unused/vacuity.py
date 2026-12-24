#!/usr/bin/env python3
from pathlib import Path
import subprocess,difflib,json,re
OUT=Path(__file__).resolve().parent.parent
ROOT=Path('/root/no-panic-tools/aster-exp8')
cases=[('V1-count-invariant','kernel/core/src/ipc/semaphore/system_v/sem_set.rs','''pub(crate) fn num_sems(&self) -> usize {
        self.num_sems''','''pub(crate) fn num_sems(&self) -> usize {
        assert!(false);
        self.num_sems'''),
('V2-id-invariant','kernel/core/src/syscall/semop.rs','''    if nsops == 0 {''','''    assert!(false);
    if nsops == 0 {''')]
results=[]
for name,rel,old,new in cases:
 p=ROOT/rel;original=p.read_text();assert original.count(old)==1
 changed=original.replace(old,new,1);line=changed[:changed.index('assert!(false)')].count('\n')+1
 (OUT/'logs'/f'{name}.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True),changed.splitlines(True),fromfile='a/'+rel,tofile='b/'+rel)))
 try:
  p.write_text(changed)
  subprocess.run(['python3',str(OUT/'scripts/check.py'),name,'filtered'],check=True)
  text=(OUT/'logs'/f'{name}.log').read_text()
  found=[x for x in text.splitlines() if x.startswith(f'{rel}:{line}:') and 'error' in x]
  results.append({'name':name,'assertion_line':line,'diagnostics':found,'rejected_at_assertion':bool(found),'baseline':'F12','baseline_has_other_errors':True})
  (OUT/'logs/vacuity.json').write_text(json.dumps(results,indent=2))
  print(name,bool(found),flush=True)
 finally:p.write_text(original)
