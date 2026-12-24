use flux_attrs::*;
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
