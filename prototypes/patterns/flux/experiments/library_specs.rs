#![feature(allocator_api)]
extern crate flux_alloc;
extern crate flux_attrs;
extern crate flux_core;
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
pub fn test(v: u64) -> u64 {
    let a = Arc::new(v);
    *a
}
