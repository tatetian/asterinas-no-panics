#!/usr/bin/env python3
from pathlib import Path
OUT=Path(__file__).resolve().parents[1]; S=OUT/'specs'
p=S/'stoic-core-specs/src/lib.rs';p.write_text(p.read_text().replace('feature(allocator_api)','feature(allocator_api, generic_atomic, atomic_internals)')+'#[cfg(flux)] mod conditional;\n')
s='''use flux_attrs::*;
use core::{sync::atomic::*,time::Duration};
// T-cond. Source: rust/library/core/src/sync/atomic.rs; the five Ordering discriminants.
#[extern_spec(core::sync::atomic)]
#[reflect]
enum Ordering { Relaxed, Release, Acquire, AcqRel, SeqCst }
'''
for typ,prim in [('AtomicU8','u8'),('AtomicU16','u16'),('AtomicU32','u32'),('AtomicU64','u64'),('AtomicUsize','usize'),('AtomicI8','i8'),('AtomicI16','i16'),('AtomicI32','i32'),('AtomicI64','i64'),('AtomicIsize','isize'),('AtomicBool','bool')]:
 s+=f'''// T-cond. Source: rust/library/core/src/sync/atomic.rs:4299,4315; load/store reject incompatible ordering, no value-stability assumption.
#[extern_spec]
impl {typ} {{
 #[no_panic_if(o != Ordering::Release && o != Ordering::AcqRel)]
 #[sig(fn(&{typ}, Ordering[@o]) -> {prim})]
 fn load(&self, order: Ordering) -> {prim};
 #[no_panic_if(o != Ordering::Acquire && o != Ordering::AcqRel)]
 #[sig(fn(&{typ}, {prim}, Ordering[@o]))]
 fn store(&self, value: {prim}, order: Ordering);
}}
'''
s+='''// T-cond. Source: rust/library/core/src/slice/mod.rs:4355; Copy avoids Clone/Drop callbacks, equal lengths required.
#[extern_spec(core::slice)]
impl<T: Copy> [T] {
 #[no_panic]
 #[sig(fn(&mut [T][@n], &[T][n]))]
 fn copy_from_slice(&mut self, src: &[T]);
}
'''
# Reuse tested exact Duration representation and signatures, with source citations per extern block.
old=(OUT.parent/'patterns/flux/p18_time_arithmetic.rs').read_text();part=old[old.index('#[extern_spec(std::time)]'):].replace('std::','core::').replace('#[flux::','#[rflux::')
part=part.replace('#[rflux::','#[')
part=part.replace('#[extern_spec','// T-cond. Source: rust/library/core/src/time.rs; normalized nanoseconds, checked carry/add/sub; exact u64-second maximum.\n#[extern_spec')
s+=part
(S/'stoic-core-specs/src/conditional.rs').write_text(s)
# Add panic effects to existing generic Vec index contracts: SliceIndex is sealed and bounds are already required.
p=S/'flux-alloc/src/vec/mod.rs';s=p.read_text()
for name in ['index','index_mut']:
 s=s.replace(f'    fn {name}(',f'    // T-cond. Source: rust/library/alloc/src/vec/mod.rs; delegates to sealed slice index under the preceding bounds precondition.\n    #[no_panic]\n    fn {name}(')
p.write_text(s)
# Copy only length models and cursor operations; omit allocator assumptions.
old=(OUT.parent/'verified-modules/specs/stoic-ostd-specs/src/lib.rs').read_text()
body=old[old.index('    // Trusted representation:'):old.index('    #[extern_spec]\n    impl FrameAllocOptions')]
(S/'stoic-ostd-specs/src/conditional.rs').write_text('use flux_attrs::*;\nuse ostd::mm::{VmReader,VmWriter};\nuse ostd::mm::io::Fallible;\n// T-cond: exact remaining-byte preconditions; allocator contracts deliberately absent.\n'+body)
p=S/'stoic-ostd-specs/src/lib.rs';p.write_text(p.read_text()+'#[cfg(flux)] mod conditional;\n')
