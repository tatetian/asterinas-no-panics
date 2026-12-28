#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
// the same writes through a generic bound instead of a trait object; join
pub trait Poke { fn poke(&self); }
type O = Option<usize>;
impl Poke for &Cell<O> { fn poke(&self) { self.set(None) } }
pub fn g<T: Poke>(t: &T) { t.poke() }
pub fn bad_gen_cell() -> usize { let c = Cell::new(Some(1usize)); { let r = &c; g(&r); } c.into_inner().unwrap() }
pub trait Tk { fn tk(&self); }
impl<T> Tk for &Cell<Option<T>> { fn tk(&self) { self.set(None) } }
pub fn h<T: Tk>(t: T) { t.tk() }
pub fn bad_gen_cell2() -> usize { let c = Cell::new(Some(1usize)); h(&c); c.into_inner().unwrap() }
pub fn ok_join(l: &[&str]) -> usize { l.join("/").len() }
pub fn bad_deref_cell() -> usize { let c = Cell::new(Some(1usize)); { let v = [&c]; let d: &dyn Pk2 = &v; d.pk(); } c.into_inner().unwrap() }
pub trait Pk2 { fn pk(&self); } impl Pk2 for [&Cell<O>; 1] { fn pk(&self) { self[0].set(None) } }
