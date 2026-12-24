use core::ops::Deref;
use alloc::{
    alloc::{Allocator, AllocatorClone, Global},
    rc::Rc,
};

use flux_attrs::*;

// Source: rust/library/alloc/src/rcs/rc.rs; inherited Flux 94a2273 schema; panic conditions are the explicit preconditions/effects below.
#[extern_spec]
#[refined_by(inner: T)]
struct Rc<T, A: Allocator = Global>;

// Source: rust/library/alloc/src/rcs/rc.rs; inherited Flux 94a2273 schema; panic conditions are the explicit preconditions/effects below.
#[extern_spec]
impl<T, A: Allocator> Deref for Rc<T, A> {
    #[spec(fn (&Self[@me]) -> &T[me.inner])]
    fn deref(&self) -> &T;
}

// Source: rust/library/alloc/src/rcs/rc.rs; inherited Flux 94a2273 schema; panic conditions are the explicit preconditions/effects below.
#[extern_spec]
impl<T, A: AllocatorClone> Clone for Rc<T, A> {
    #[spec(fn (&Self[@me]) -> Self[me.inner])]
    fn clone(&self) -> Self;
}

// Source: rust/library/alloc/src/rcs/rc.rs; inherited Flux 94a2273 schema; panic conditions are the explicit preconditions/effects below.
#[extern_spec]
impl<T> Rc<T> {
    #[spec(fn(T[@a]) -> Self[a])]
    fn new(value: T) -> Self;
}
