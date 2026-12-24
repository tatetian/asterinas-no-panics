use core::ops::Deref;
use alloc::{alloc::Allocator, sync::Arc};
use flux_attrs::*;

#[extern_spec]
impl<T> Arc<T> {
    // Rust library/alloc/src/rcs/arc.rs:438: allocates fixed-sized ArcInner<T>; assumes abundant memory.
    #[no_panic]
    fn new(value: T) -> Arc<T>;
}
#[extern_spec]
impl<T: ?Sized, A: Allocator> Deref for Arc<T, A> {
    // Rust library/alloc/src/rcs/arc.rs:2563: dereferences owned data, no callbacks.
    #[no_panic]
    fn deref(&self) -> &T;
}

#[extern_spec]
impl<T: ?Sized, A: core::alloc::AllocatorClone> Clone for Arc<T, A> {
    // GEN: allocator clone must not panic. Reference-count overflow aborts, rather than panicking.
    #[no_panic]
    #[assume_parametric(T)]
    fn clone(&self) -> Arc<T, A>;
}
