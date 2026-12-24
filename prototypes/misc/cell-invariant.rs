#![allow(unused)]
#![feature(generic_atomic)]
extern crate flux_core;
extern crate flux_alloc;
use core::sync::atomic::{Atomic, AtomicUsize, Ordering};
use core::cell::Cell;

pub struct Cfg {
    #[flux::field(Cell<usize{v: v > 0}>)]
    bs: Cell<usize>,
}
impl Cfg {
    pub fn blocks(&self, n: usize) -> usize { n / self.bs.get() }          // ok?
    pub fn set(&self, b: usize) { if b > 0 { self.bs.set(b) } }             // ok?
    pub fn set_bad(&self, b: usize) { self.bs.set(b) }                      // BAD
    pub fn twice_bad(&self, v: &[u8]) -> u8 { if self.bs.get() < v.len() { v[self.bs.get()] } else { 0 } } // BAD
}

// multi-field invariant with temporary breakage
#[flux::refined_by(len: int, cap: int)]
#[flux::invariant(len <= cap)]
pub struct Buf {
    #[flux::field(usize[len])] len: usize,
    #[flux::field(usize[cap])] cap: usize,
}
impl Buf {
    #[flux::sig(fn(self: &mut Buf, n: usize))]
    pub fn grow(&mut self, n: usize) {
        if n < 1000 && self.cap < 1000 {
            self.len = self.len + n;      // temporarily len may exceed cap
            self.cap = self.cap + n;      // restored
        }
    }
    #[flux::sig(fn(self: &mut Buf, n: usize))]
    pub fn grow_bad(&mut self, n: usize) {
        if n < 1000 && self.len < 1000 { self.len = self.len + n; }   // BAD
    }
    pub fn free(&self) -> usize { self.cap - self.len }
    pub fn idx(&self, v: &[u8]) -> u8 { if self.cap <= v.len() && self.len > 0 { v[self.len - 1] } else { 0 } }
}
