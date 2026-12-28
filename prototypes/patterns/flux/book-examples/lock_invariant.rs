// expect: accepted. The divisor is not zero, by the invariant of the content of the lock.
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
    pub fn blocks(&self, bytes: usize) -> usize {
        let g = self.inner.lock();
        bytes / g.block_size
    }
}
