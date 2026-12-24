#!/usr/bin/env python3
import subprocess,json,difflib,re,shutil,sys
from pathlib import Path
OUT=Path(__file__).resolve().parent.parent
ROOT=Path('/root/no-panic-tools/aster-exp5')
BASE=ROOT/'kernel/core/src/sched'
CASES=[
 ('S1-nice-offset','sched_class/fair.rs','(nice.value().get() + 20) as usize','(nice.value().get() + 21) as usize','Nice=19 indexes 40 in a 40-element table.'),
 ('S2-active-index','sched_class/real_time.rs','self.array[usize::from(self.index)]','self.array[usize::from(self.index) + 1]','index=true indexes 2 in a two-element array.'),
 ('S3-inactive-index','sched_class/real_time.rs','self.array[usize::from(!self.index)]','self.array[usize::from(!self.index) + 1]','index=false indexes 2 in a two-element array.'),
 ('S4-nice-constructor','nice.rs','NiceValue::new(0)','NiceValue::new(20)','Nice::default constructs out-of-range nice=20.'),
 ('S5-wrong-divisor','sched_class/fair.rs','let delta = delta * WEIGHT_0 / weight;','let delta = delta * WEIGHT_0 / delta;','delta=0, weight=1024 causes division by zero.'),
 ('S6-empty-idle','sched_class/idle.rs','self.entity.take()','Some(self.entity.take().unwrap())','Calling pick_next on IdleClassRq::new unwraps None.'),
 ('S7-atomic-order','sched_class/real_time.rs','self.prio.store(prio, Relaxed);','self.prio.store(prio, if prio == 1 { core::sync::atomic::Ordering::Acquire } else { Relaxed });','update(1, Fifo) uses Acquire on an atomic store.'),
]
results=json.loads((OUT/'seeded-bugs/results.json').read_text()) if '--resume' in sys.argv else []
for label,rel,old,new,witness in CASES:
 if any(r['case']==label for r in results): continue
 p=BASE/rel;original=p.read_text();assert original.count(old)==1,(label,original.count(old))
 mutated=original.replace(old,new);line=mutated[:mutated.index(new)].count('\n')+1
 patch=''.join(difflib.unified_diff(original.splitlines(True),mutated.splitlines(True),fromfile='a/kernel/core/src/sched/'+rel,tofile='b/kernel/core/src/sched/'+rel))
 (OUT/'seeded-bugs'/f'{label}.patch').write_text(patch)
 try:
  p.write_text(mutated)
  subprocess.run(['python3',str(OUT/'scripts/check.py'),label,'sched'],check=True)
 finally:p.write_text(original)
 log=OUT/'logs'/f'{label}.log';text=log.read_text();shutil.move(log,OUT/'seeded-bugs'/log.name)
 matches=[l for l in text.splitlines() if 'kernel/core/src/sched/'+rel+':' in l and 'error' in l and abs(int(re.search(re.escape(rel)+r':(\d+)',l)[1])-line)<=1]
 results.append(dict(case=label,file=rel,line=line,witness=witness,diagnostics=matches,detected=bool(matches)))
 (OUT/'seeded-bugs/results.json').write_text(json.dumps(results,indent=2)+'\n')
 print(label, 'DETECTED' if matches else 'NOT DETECTED', flush=True)
