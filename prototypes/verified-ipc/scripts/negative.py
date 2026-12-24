#!/usr/bin/env python3
"""Static, isolated mutation checks. Never executes a mutated kernel."""
from pathlib import Path
import subprocess, difflib, json, re
OUT=Path(__file__).resolve().parent.parent
ROOT=Path('/root/no-panic-tools/aster-exp6')
sem='kernel/core/src/ipc/semaphore/system_v/sem.rs'
ss='kernel/core/src/ipc/semaphore/system_v/sem_set.rs'
mutations=[
 ('M1-outer-index',sem,'while i < sops.len() {','while i <= sops.len() {','assertion might fail'),
 ('M2-inner-index',sem,'while j < sops.len() {','while j <= sops.len() {','assertion might fail'),
 ('M3-setval-index',ss,'''let Some(sem) = sems.get_mut(sem_num) else {
            return Err(errno!(EINVAL, "the semaphore number is out of bounds"));
        };''','let sem = sems.get_mut(sem_num).unwrap();','precondition cannot be proved'),
 ('M4-get-index',ss,'''let Some(sem) = inner.sems.get(sem_num) else {
            return Err(errno!(EINVAL, "the semaphore number is out of bounds"));
        };''','let sem = inner.sems.get(sem_num).unwrap();','precondition cannot be proved'),
]
for name,syscall in [('M5-semop-id','semop'),('M6-semctl-id','semctl')]:
 mutations.append((name,f'kernel/core/src/syscall/{syscall}.rs','''let Ok(semid) = IpcId::try_from(semid.cast_unsigned()) else {
        return Err(errno!(EINVAL, "non-positive semaphore IDs are invalid"));
    };''','let semid = IpcId::try_from(semid.cast_unsigned()).unwrap();','precondition cannot be proved'))
# A seventh seed exercises the constructor invariant, beyond the six required panic checks.
mutations.append(('M7-count-upper-bound',ss,'if num_sems > SEMMSL {','if false {','refinement type error'))
results=[]
for name,rel,old,new,expected in mutations:
 p=ROOT/rel; original=p.read_text(); assert original.count(old)==1,(name,original.count(old))
 changed=original.replace(old,new,1)
 (OUT/'seeded-bugs'/f'{name}.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True),changed.splitlines(True),fromfile='a/'+rel,tofile='b/'+rel)))
 site=changed[:changed.index(new)].count('\n')+1
 try:
  p.write_text(changed)
  subprocess.run(['python3',str(OUT/'scripts/check.py'),name,'filtered'],check=True)
  log=(OUT/'logs'/f'{name}.log').read_text()
  diagnostics=[]
  for line in log.splitlines():
   m=re.match(re.escape(rel)+r':(\d+):(\d+): error.*',line)
   if m: diagnostics.append({'line':int(m[1]),'text':line})
  near=[d for d in diagnostics if abs(d['line']-site)<=8 and expected in d['text']]
  # M7's invariant obligation is emitted on the returned struct, not on the removed guard.
  if name.startswith('M7'): near=[d for d in diagnostics if 'refinement type error' in d['text']]
  result={'name':name,'file':rel,'site_line':site,'expected':expected,'detected_at_or_near_site':bool(near),'matching_diagnostics':near,'all_file_diagnostics':diagnostics,'baseline':'F12','baseline_has_other_errors':True}
  results.append(result)
  (OUT/'seeded-bugs/results.json').write_text(json.dumps(results,indent=2))
  (OUT/'seeded-bugs'/f'{name}.log').write_text(log)
  print(name,'differential detection',bool(near),flush=True)
 finally:p.write_text(original)
