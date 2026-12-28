#![allow(unused)]
extern crate alloc;
use alloc::vec::Vec;
use core::cell::Cell;
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
pub trait Clear { fn clear(&mut self); }
impl Clear for Vec<usize> { fn clear(&mut self) { for x in self.iter_mut() { *x = 0; } } }
fn wipe(c: &mut dyn Clear) { c.clear() }
#[flux::sig(fn(v: &mut Vec<usize{x: x > 0}>, n: usize) -> usize)]
pub fn bad_weak_mut(v: &mut Vec<usize>, n: usize) -> usize { wipe(v); match v.first() { Some(d) => n / *d, None => 0 } }
pub fn bad_weak_run() -> usize { let mut v = alloc::vec![1usize]; bad_weak_mut(&mut v, 1) }
pub trait Poke { fn poke(&self); }
impl Poke for Vec<Cell<usize>> { fn poke(&self) { for c in self.iter() { c.set(0) } } }
fn poke(p: &dyn Poke) { p.poke() }
#[flux::sig(fn(v: &Vec<Cell<usize{x: x > 0}>>, n: usize) -> usize)]
pub fn bad_weak_shr(v: &Vec<Cell<usize>>, n: usize) -> usize { poke(v); match v.first() { Some(d) => n / d.get(), None => 0 } }
pub trait Len { fn len2(&self) -> usize; }
impl Len for Vec<usize> { fn len2(&self) -> usize { self.len() } }
fn len_of(p: &dyn Len) -> usize { p.len2() }
pub fn ok_plain(v: &Vec<usize>) -> usize { len_of(v) }
