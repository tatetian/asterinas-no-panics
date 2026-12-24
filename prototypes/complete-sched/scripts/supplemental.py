#!/usr/bin/env python3
from pathlib import Path
import subprocess,json,difflib,re
O=Path(__file__).resolve().parent.parent;R=Path('/root/no-panic-tools/aster-exp7/kernel/core/src/sched');D=O/'supplemental';D.mkdir(exist_ok=True)
# These are consistency probes in clean functions of a module with six residuals, NOT A7 controls.
probes=[('atomic_nice','nice.rs','    pub(crate) fn load(&self) -> Nice {'),('rt_update','sched_class/real_time.rs','    pub(crate) fn update(&self, prio: u8, policy: RealTimePolicy) {'),('vruntime','sched_class/fair.rs','    fn update_vruntime(&self, delta: u64, weight: u64) -> u64 {'),('tsc','sched_class/time.rs','fn compute_tsc_factors(freq: u64) -> (u64, u64) {'),('cpu','sched_class/mod.rs','    fn consider_cpu(&self, candidate: CpuId, minimum_load: &mut u32, selected: &mut CpuId) {')]
results=[]
for name,file,needle in probes:
 p=R/file;original=p.read_text();assert original.count(needle)==1,(name,needle)
 mutated=original.replace(needle,needle+'\n        assert!(false);',1)
 (D/(name+'.patch')).write_text(''.join(difflib.unified_diff(original.splitlines(True),mutated.splitlines(True),fromfile='a/kernel/core/src/sched/'+file,tofile='b/kernel/core/src/sched/'+file)))
 line=mutated[:mutated.index('        assert!(false);')].count('\n')+1
 try:
  p.write_text(mutated)
  subprocess.run(['python3',str(O/'scripts/check.py'),'probe-'+name],check=True)
  log=(O/'logs'/('probe-'+name+'.log')).read_text()
  diagnostics=[l for l in log.splitlines() if f'kernel/core/src/sched/{file}:{line}:' in l and 'error[E0999]' in l]
  results.append(dict(probe=name,file=file,line=line,rejected=bool(diagnostics),diagnostics=diagnostics,qualifies_for_A7=False))
 finally:p.write_text(original)
 (D/'results.json').write_text(json.dumps(results,indent=2))
