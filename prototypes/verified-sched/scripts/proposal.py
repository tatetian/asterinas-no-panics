from pathlib import Path
import difflib,re
OUT=Path(__file__).resolve().parent.parent
SEED=Path('/root/no-panic-tools/aster-seed')
changes={}
for rel,ty,atom,value in [
 ('kernel/core/src/sched/nice.rs','AtomicNice','AtomicI8','Nice'),
 ('kernel/core/src/sched/sched_class/policy.rs','AtomicSchedPolicyKind','AtomicU8','SchedPolicyKind')]:
 original=(SEED/rel).read_text();text=original.replace('use atomic_integer_wrapper::define_atomic_version_of_integer_like_type;\n','')
 pat=re.compile(r'define_atomic_version_of_integer_like_type!\('+value+r', try_from = true, \{.*?\n\}\);',re.S)
 replacement=f'''// Keep this internal wrapper limited to the operations used by its callers.
#[derive(Debug)]
pub(crate) struct {ty}({atom});

impl {ty} {{
    pub(crate) fn new(value: {value}) -> Self {{
        Self({atom}::new(value.into()))
    }}

    pub(crate) fn load(&self) -> {value} {{
        self.0.load(core::sync::atomic::Ordering::Relaxed).try_into().unwrap()
    }}

    pub(crate) fn store(&self, value: {value}) {{
        self.0.store(value.into(), core::sync::atomic::Ordering::Relaxed);
    }}
}}'''
 text,n=pat.subn(replacement,text);assert n==1
 if value=='SchedPolicyKind':text=text.replace('self.kind.load(Relaxed)','self.kind.load()').replace('self.kind.store(policy.kind(), Relaxed)','self.kind.store(policy.kind())').replace('use core::sync::atomic::{AtomicU8, Ordering::Relaxed};','use core::sync::atomic::AtomicU8;')
 changes[rel]=(original,text)
for rel in ['kernel/core/src/syscall/get_priority.rs','kernel/core/src/syscall/set_priority.rs','kernel/core/src/process/clone.rs','kernel/core/src/fs/fs_impls/procfs/pid/task/stat.rs']:
 original=(SEED/rel).read_text();text=original.replace('.nice().load(Ordering::Relaxed)', '.nice().load()').replace('.nice().store(new_nice, Ordering::Relaxed)', '.nice().store(new_nice)');assert text!=original
 changes[rel]=(original,text)
patch=''.join(''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile='a/'+rel,tofile='b/'+rel)) for rel,(a,b) in changes.items())
(OUT/'proposals/limited-atomic-api.patch').write_text(patch)
