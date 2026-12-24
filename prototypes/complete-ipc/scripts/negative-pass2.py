#!/usr/bin/env python3
"""A7: one static mutation at a time, always restoring source. No kernel execution."""
import os, subprocess, json, difflib, hashlib, importlib.util
from pathlib import Path
OUT=Path(__file__).resolve().parent.parent
ROOT=Path('/root/no-panic-tools/aster-exp8')
spec=importlib.util.spec_from_file_location('audit',OUT/'scripts/audit-results.py');audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
baseline=os.environ.get('IPC_CLEAN_BASELINE','P2-FULL1')
counts,_=audit.parse(baseline)
assert counts['owned']==counts['primary']==0 and not counts['caught_target_failures'],counts
assert json.loads((OUT/'logs'/f'{baseline}-metrics.json').read_text())['mode']=='full'
sem='kernel/core/src/ipc/semaphore/system_v/sem.rs';ss='kernel/core/src/ipc/semaphore/system_v/sem_set.rs';ids='kernel/core/src/ipc/ipc_ids.rs'
cases=[
('N1-outer-bound',sem,'while i < sops.len() {','while i <= sops.len() {','fn check_dup_sops('),
('N2-inner-bound',sem,'while j < sops.len() {','while j <= sops.len() {',None),
('N3-setval-unwrap',ss,'''let Some(sem) = sems.get_mut(sem_num) else {
            return Err(errno!(EINVAL, "the semaphore number is out of bounds"));
        };''','let sem = sems.get_mut(sem_num).unwrap();',None),
('N4-get-unwrap',ss,'''let Some(sem) = inner.sems.get(sem_num) else {
            return Err(errno!(EINVAL, "the semaphore number is out of bounds"));
        };''','let sem = inner.sems.get(sem_num).unwrap();',None),
('N5-semop-id','kernel/core/src/syscall/semop.rs', '''let Ok(semid) = IpcId::try_from(semid.cast_unsigned()) else {
        return Err(errno!(EINVAL, "non-positive semaphore IDs are invalid"));
    };''','let semid = IpcId::try_from(semid.cast_unsigned()).unwrap();',None),
('N6-count-limit',ss,'if num_sems > SEMMSL {','if false {',None),
('N7-queue-index',sem,'if op.sem_num as usize >= num_sems {','if op.sem_num as usize > num_sems {',None),
('N8-divisor',sem,'op.sem_num % 64','op.sem_num % op.sem_num',None),
('N9-allocator-capacity',ids,"if id.get() > self.max_id.get() {","if false {",'pub(super) fn insert_at'),
]
for label,rel,marker in [
 ('C1',sem,'    fn new(sops: Vec<SemBuf>'),
 ('C2',sem,'    pub(super) fn blocker('),
 ('C3',sem,'fn perform_atomic_semop('),
 ('C4',ss,'    pub(in crate::ipc) fn new('),
 ('C5',ss,'    pub(crate) fn num_sems('),
]:cases.append((label,rel,None,None,marker))
results=[];out=OUT/'negative-pass2';out.mkdir(exist_ok=True)
config=ROOT/'kernel/.flux/config.toml';original_config=config.read_bytes()
try:
 for label,rel,old,new,marker in cases:
  p=ROOT/rel;original=p.read_text();offset=original.index(marker) if marker else 0
  if old is None:
   pos=original.index('{',offset)+1;changed=original[:pos]+'\n        assert!(false);'+original[pos:];site=original[:pos].count('\n')+2
  else:
   pos=original.index(old,offset);changed=original[:pos]+new+original[pos+len(old):];site=original[:pos].count('\n')+1
  (out/f'{label}.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True),changed.splitlines(True),fromfile='a/'+rel,tofile='b/'+rel)))
  before=hashlib.sha256(original.encode()).hexdigest()
  try:
   p.write_text(changed)
   env=os.environ.copy();env.pop('FLUX8_INCLUDE',None);env.pop('FLUX8_EXTRA_FLAGS',None)
   subprocess.run(['python3',str(OUT/'scripts/check.py'),label,'filtered'],env=env,check=True)
   c,diags=audit.parse(label)
   # Value precondition failures may be at the affected folded value or a later access.
   relevant=[d for d in diags if d['file']==rel and ('refinement type error' in d['message'] or 'assertion might fail' in d['message'] or '::panicking::panic' in d['message'])]
   if label.startswith('C'):relevant=[d for d in relevant if d['line']==site]
   result=dict(label=label,kind='assert_false' if label.startswith('C') else 'seeded_defect',file=rel,site_line=site,baseline=baseline,prerequisite_clean_module=True,detected=bool(relevant),diagnostics=relevant,counts=c,source_before=before)
  finally:
   p.write_text(original)
  result['source_restored']=hashlib.sha256(p.read_bytes()).hexdigest();assert result['source_restored']==before
  results.append(result);(out/'results.json').write_text(json.dumps(results,indent=2)+'\n')
  print(label+': detected='+str(result['detected'])+'; restored='+str(before==result['source_restored']),flush=True)
finally:config.write_bytes(original_config)
