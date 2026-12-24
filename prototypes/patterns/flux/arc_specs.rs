//! External contracts, assumed rather than verified here.
//! Arc::new uses Global and allocation is assumed to succeed. Deref never panics.
//! The inner value index is preserved; no claim is made about Weak or dyn unsizing.
use std::{
    alloc::{Allocator, Global},
    sync::Arc,
};

use flux_attrs::extern_spec;
#[extern_spec(std::sync)]
#[flux::refined_by(inner: T)]
struct Arc<T: ?Sized, A: Allocator = Global>;
#[extern_spec]
impl<T> Arc<T> {
    #[flux::no_panic]
    #[flux::sig(fn(T[@v]) -> Arc<T>[v])]
    fn new(value: T) -> Arc<T>;
}
#[extern_spec]
impl<T: ?Sized, A: Allocator> std::ops::Deref for Arc<T, A> {
    #[flux::no_panic]
    #[flux::sig(fn(&Arc<T, A>[@v]) -> &T[v])]
    fn deref(&self) -> &T;
}
