// expect: rejected. The check and the access use values of two critical sections.
#![crate_type = "lib"]
#![allow(dead_code)]
extern crate flux_core;
extern crate flux_rs;
use flux_rs::attrs::*;
use std::ops::{Deref, DerefMut};

pub struct SpinLock<T>(std::cell::UnsafeCell<T>);
pub struct Guard<'a, T>(&'a mut T);

impl<T> SpinLock<T> {
    // A stand-in for the lock of OSTD: it returns the content, under exclusive access.
    #[trusted]
    #[no_panic]
    pub fn lock(&self) -> Guard<'_, T> { Guard(unsafe { &mut *self.0.get() }) }
}
impl<T> Deref for Guard<'_, T> {
    type Target = T;
    fn deref(&self) -> &T { self.0 }
}
impl<T> DerefMut for Guard<'_, T> {
    fn deref_mut(&mut self) -> &mut T { self.0 }
}

pub struct Table {
    #[flux::field(usize{v: v > 0})]
    block_size: usize,
}
pub struct Shared { inner: SpinLock<Table> }

impl Shared {
    pub fn toctou_bad(&self, v: &[u8]) -> u8 {
        let n = { let g = self.inner.lock(); g.block_size };
        let g = self.inner.lock();
        if n < v.len() { v[g.block_size] } else { 0 }
    }
}
