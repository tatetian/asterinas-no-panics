from pathlib import Path
import re
R=Path('/root/no-panic-tools/aster-exp7/kernel/core/src/sched/sched_class')
impls={
'policy.rs':{
'SchedPolicy':'''match self {
            Self::Stop => f.write_str("Stop"),
            Self::RealTime { rt_prio, rt_policy } => f.debug_struct("RealTime").field("rt_prio", rt_prio).field("rt_policy", rt_policy).finish(),
            Self::Fair(nice) => f.debug_tuple("Fair").field(nice).finish(),
            Self::Idle => f.write_str("Idle"),
        }''',
'LinuxSchedPolicy':'''f.write_str(match self {
            Self::Normal => "Normal", Self::Fifo => "Fifo", Self::RoundRobin => "RoundRobin",
            Self::Batch => "Batch", Self::Iso => "Iso", Self::Idle => "Idle",
            Self::Deadline => "Deadline", Self::Ext => "Ext",
        })''',
'SchedPolicyKind':'''f.write_str(match self {
            Self::Stop => "Stop", Self::RealTime => "RealTime", Self::Fair => "Fair", Self::Idle => "Idle",
        })''',
},
'real_time.rs':{'RealTimePolicy':'''match self {
            Self::Fifo => f.write_str("Fifo"),
            Self::RoundRobin { base_slice_factor } => f.debug_struct("RoundRobin").field("base_slice_factor", base_slice_factor).finish(),
        }'''}}
for filename,items in impls.items():
 p=R/filename;s=p.read_text()
 for ty,body in items.items():
  pattern=r'#\[derive\(([^)]*)\)\](\s*pub(?:\([^)]*\))?\s+enum '+ty+r'\b)'
  def repl(m):return '#[derive('+', '.join(t.strip() for t in m[1].split(',') if t.strip()!='Debug')+')]'+m[2]
  s,n=re.subn(pattern,repl,s);assert n==1,(ty,n)
  s+='\nimpl core::fmt::Debug for '+ty+' {\n    fn fmt(&self, f: &mut core::fmt::Formatter<\'_>) -> core::fmt::Result {\n        '+body+'\n    }\n}\n'
 p.write_text(s)
