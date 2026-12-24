#!/usr/bin/env python3
"""Conservative allocator Clone effect: default false; only Global is assumed total."""
from pathlib import Path
S=Path(__file__).resolve().parents[1]/'specs'
p=S/'flux-core/src/clone.rs';s=p.read_text().replace('    fn cloned(', '    fn clone_no_panic() -> bool { false }\n    fn cloned(',1).replace('    fn clone(&self)', '    // T-effect. Source: rust/library/core/src/clone.rs; false by default, must be established per implementation.\n    #[no_panic_if(Self::clone_no_panic())]\n    fn clone(&self)');p.write_text(s)
p=S/'stoic-core-specs/src/lib.rs';p.write_text(p.read_text()+'#[cfg(flux)] mod effects;\n')
(S/'stoic-core-specs/src/effects.rs').write_text('''use flux_attrs::*;
use alloc::{sync::Arc,alloc::Global};
use core::alloc::AllocatorClone;
// T-effect. Source: rust/library/alloc/src/alloc.rs: Global is a Copy zero-sized allocator with derived Clone.
#[extern_spec]
#[assoc(fn clone_no_panic() -> bool { true })]
impl Clone for Global {
 #[no_panic] fn clone(&self) -> Global;
}
// T-effect. Source: rust/library/alloc/src/rcs/arc.rs:2514; only user callback is allocator Clone; refcount exhaustion aborts.
#[extern_spec]
#[assoc(fn clone_no_panic() -> bool { <A as Clone>::clone_no_panic() })]
impl<T: ?Sized,A: AllocatorClone> Clone for Arc<T,A> {
 #[no_panic_if(<A as Clone>::clone_no_panic())]
 #[sig(fn(&Arc<T,A>) -> Arc<T,A>)]
 fn clone(&self) -> Arc<T,A>;
}
''')
