from pathlib import Path
import json,gzip,re,subprocess,difflib,sys
O=Path(__file__).resolve().parent.parent;R=Path('/root/no-panic-tools/aster-exp7/kernel/core/src/sched')
def diagnostics(label):
 rows=[]
 for l in gzip.open(O/'logs'/f'{label}-raw.jsonl.gz','rt'):
  try:d=json.loads(l)
  except:continue
  if d.get('level')!='error':continue
  notes='\n'.join(x.get('message','') for x in d.get('children',[]));m=re.search(r"--only-check='def:(.*?)'",notes);owner=m[1] if m else None
  primary=any('kernel/core/src/sched/' in s.get('file_name','') for s in d.get('spans',[]) if s.get('is_primary'));owned=bool(owner and owner.startswith(('sched::','<sched::')))
  if primary or owned:rows.append(dict(owner=owner,primary=primary,owned=owned,message=d['message'],spans=d.get('spans',[])))
 return rows
def run(label,file,old,new,expected=True):
 p=R/file;s=p.read_text();assert s.count(old)==1,(file,old,s.count(old));t=s.replace(old,new)
 (O/'supplemental'/f'{label}.patch').write_text(''.join(difflib.unified_diff(s.splitlines(True),t.splitlines(True),fromfile='a/'+file,tofile='b/'+file)))
 try:
  p.write_text(t);subprocess.run(['python3',str(O/'scripts/check.py'),label,'sched'],check=True)
  rows=diagnostics(label)
  result=dict(label=label,file=file,expected_rejection=expected,rejected=bool(rows),diagnostics=rows)
  (O/'supplemental'/f'{label}.json').write_text(json.dumps(result,indent=2));print(label, 'scheduler diagnostics',len(rows),flush=True)
 finally:p.write_text(s)
 return result
if __name__=='__main__':
 if sys.argv[1]=='cfg':
  for macro in ['debug_assert','assert']:
   run('p2-cfg-'+macro,'nice.rs','    pub(crate) const fn value(&self) -> &NiceValue {','    pub(crate) const fn value(&self) -> &NiceValue {\n        '+macro+'!(false);',macro=='assert')
 if sys.argv[1]=='a7':
  results=[]
  mutants=[
   ('priority-off-by-one','sched_class/real_time.rs','let queue = &mut self.queue[usize::from(prio)];','let queue = &mut self.queue[usize::from(prio) + 1];'),
   ('weight-index','sched_class/fair.rs','nice_to_weight[(nice.value().get() + 20) as usize]','nice_to_weight[(nice.value().get() + 21) as usize]'),
   ('cpu-bound','sched_class/mod.rs','while id < count {\n            rqs.push','while id <= count {\n            rqs.push'),
   ('cpu-index','sched_class/mod.rs','let mut rq = self.rqs[u32::from(cpu) as usize].lock();','let mut rq = self.rqs[u32::from(cpu) as usize + 1].lock();'),
   ('removed-validation','sched_class/real_time.rs','if prio >= self.queue.len() {','if false {'),
   ('checked-to-unwrap','sched_class/real_time.rs','fn pop(&mut self) -> Option<super::SchedEntity> {\n        loop {\n            let prio = self.map.iter_ones().next()?;','fn pop(&mut self) -> Option<super::SchedEntity> {\n        loop {\n            let prio = self.map.iter_ones().next().unwrap();'),
   ('zero-divisor','sched_class/fair.rs','let delta = delta * WEIGHT_0 / weight;','let delta = delta * WEIGHT_0 / (weight - weight);'),
   ('weakened-field','nice.rs','flux::field(AtomicI8[|v| -20 <= v && v <= 19])','flux::field(AtomicI8[|v| -20 <= v && v <= 20])'),
   ('atomic-store-range','nice.rs','.store(value.value().get(), core::sync::atomic::Ordering::Relaxed);','.store(20, core::sync::atomic::Ordering::Relaxed);'),
  ]
  for label,file,a,b in mutants:results.append(run('p2-mut-'+label,file,a,b))
  probes=[
   ('nice','nice.rs','pub(crate) const fn value(&self) -> &NiceValue {'),
   ('weight','sched_class/fair.rs','fn nice_to_weight(nice: Nice) -> u64 {'),
   ('rt','sched_class/real_time.rs','pub(crate) fn new(prio: u8, policy: RealTimePolicy) -> Self {'),
   ('clock','sched_class/time.rs','fn compute_tsc_factors(freq: u64) -> (u64, u64) {'),
   ('rq-helper','sched_class/mod.rs','fn with_local_rq_mut<T, F: FnOnce(&mut PerCpuClassRqSet) -> T>(&self, f: F) -> T {'),
   ('rq-read-helper','sched_class/mod.rs','fn with_local_rq<T, F: FnOnce(&PerCpuClassRqSet) -> T>(&self, f: F) -> T {'),
  ]
  for label,file,a in probes:results.append(run('p2-probe-'+label,file,a,a+'\n        assert!(false);'))
  (O/'supplemental/a7-results.json').write_text(json.dumps(results,indent=2)+'\n')
