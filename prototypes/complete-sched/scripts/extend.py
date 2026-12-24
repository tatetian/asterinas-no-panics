from pathlib import Path
import shutil
O=Path(__file__).resolve().parent.parent; R=Path('/root/no-panic-tools/aster-exp7'); S=O/'specs/stoic-sched-specs/src'
shutil.copyfile(S/'atomics.rs',O/'logs/atomic-interval-attempt.rs')
shutil.copyfile(Path('/root/Workspace/asterinas-no-panic/no-panic/prototypes/verified-sched/specs/stoic-sched-specs/src/atomics.rs'),S/'atomics.rs')
for name in ['nice.rs','sched_class/policy.rs']:
 p=R/'kernel/core/src/sched'/name;s=p.read_text();import re;s=re.sub(r'#\[cfg_attr\(flux, flux::field\(Atomic(?:I8|U8)\[[^\]]+\]\)\)\] ', '',s);p.write_text(s)
# Conditional formatting sink/Debug contract family. No derive-helper name/index assumptions.
(S/'fmt.rs').write_text('''use flux_attrs::*;
use core::fmt::{Formatter, Arguments, Result, DebugStruct, DebugList, DebugTuple, Debug};
#[extern_spec]
impl<'a> Formatter<'a> {
    #[no_panic]
    fn write_fmt(&mut self, args: Arguments<'_>) -> Result;
    #[no_panic]
    fn write_str(&mut self, s: &str) -> Result;
    #[no_panic]
    fn debug_struct<'b>(&'b mut self, name: &str) -> DebugStruct<'b, 'a>;
    #[no_panic]
    fn debug_list<'b>(&'b mut self) -> DebugList<'b, 'a>;
    #[no_panic]
    fn debug_tuple<'b>(&'b mut self, name: &str) -> DebugTuple<'b, 'a>;
}
#[extern_spec]
impl<'a, 'b: 'a> DebugStruct<'a, 'b> {
    #[no_panic]
    fn field(&mut self, name: &str, value: &dyn Debug) -> &mut Self;
    #[no_panic_if(F::no_panic())]
    fn field_with<F: FnOnce(&mut Formatter<'_>) -> Result>(&mut self, name: &str, value_fmt: F) -> &mut Self;
    #[no_panic]
    fn finish(&mut self) -> Result;
}
#[extern_spec]
impl<'a, 'b: 'a> DebugTuple<'a, 'b> {
    #[no_panic]
    fn field(&mut self, value: &dyn Debug) -> &mut Self;
    #[no_panic]
    fn finish(&mut self) -> Result;
}
#[extern_spec]
impl<'a, 'b: 'a> DebugList<'a, 'b> {
    #[no_panic]
    fn entry(&mut self, value: &dyn Debug) -> &mut Self;
    #[no_panic]
    fn finish(&mut self) -> Result;
}
''')
p=S/'ostd.rs';s=p.read_text();s+='''
// CTX: guardian creation and destruction operate in initialized CPU-local context;
// no overflowing preemption nesting. Generic G must have nonpanicking guard methods.
#[extern_spec]
impl<T: ?Sized, G: SpinGuardian> SpinLock<T, G> {
    #[no_panic]
    fn lock(&self) -> SpinLockGuard<'_, T, G>;
}
#[extern_spec]
impl<T: ?Sized, G: SpinGuardian> ostd::sync::RwLock<T, G> {
    #[no_panic]
    fn read(&self) -> ostd::sync::RwLockReadGuard<'_, T, G>;
    #[no_panic]
    fn write(&self) -> ostd::sync::RwLockWriteGuard<'_, T, G>;
}
#[extern_spec(ostd::irq)]
#[no_panic]
fn disable_local() -> ostd::irq::DisabledLocalIrqGuard;
#[extern_spec]
impl ostd::util::id_set::Id for CpuId {
    #[no_panic]
    #[sig(fn(CpuId[@id]) -> usize[id])]
    fn as_usize(self) -> usize;
}
''';p.write_text(s)
# Replace Debug derives by equivalent explicit builders. Avoid hidden Rust derive helpers'
# panics on malformed field-name strings; no assumption about those arguments is required.
structs={'nice.rs':{'Nice':['0'],'AtomicNice':['0']},'sched_class/policy.rs':{'AtomicSchedPolicyKind':['0'],'SchedPolicyState':['kind','policy']},'sched_class/fair.rs':{'FairAttr':['weight','pending_weight','vruntime'],'FairClassRq':['cpu','entities','min_vruntime','total_weight']},'sched_class/real_time.rs':{'RealTimeAttr':['prio','time_slice'],'RealTimeClassRq':['cpu','index','array','nr_running']},'sched_class/mod.rs':{'SchedAttr':['policy','last_cpu','real_time','fair']}}
for filename,ss in structs.items():
 p=R/'kernel/core/src/sched'/filename;s=p.read_text()
 for name,fields in ss.items():
  pattern=r'#\[derive\(([^)]*)\)\](\s*pub(?:\([^)]*\))?\s+struct '+name+r'\b)'
  def repl(m):
   ds=[x.strip() for x in m[1].split(',') if x.strip()!='Debug'];return ('#[derive('+', '.join(ds)+')]' if ds else '')+m[2]
  s,n=re.subn(pattern,repl,s);assert n==1,(name,n)
  body='f.debug_tuple("'+name+'")'+''.join('.field(&self.'+x+')' for x in fields) if fields==['0'] else 'f.debug_struct("'+name+'")'+''.join('.field("'+x+'", &self.'+x+')' for x in fields)
  s+='\nimpl core::fmt::Debug for '+name+' {\n    fn fmt(&self, f: &mut core::fmt::Formatter<\'_>) -> core::fmt::Result {\n        '+body+'.finish()\n    }\n}\n'
 p.write_text(s)
p=S/'lib.rs';p.write_text(p.read_text()+'\n#[cfg(flux)]\nmod fmt;\n')
