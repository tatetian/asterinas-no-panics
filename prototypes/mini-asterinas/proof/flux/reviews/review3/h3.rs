#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
// interior mutability behind a Freeze type; Option facts, into_inner has no bound
pub trait Poke { fn poke(&self); }
type O = Option<usize>;
impl Poke for &Cell<O> { fn poke(&self) { self.set(None) } }
impl Poke for Cell<O> { fn poke(&self) { self.set(None) } }
impl Poke for Vec<Cell<O>> { fn poke(&self) { if self.len() > 0 { self[0].set(None) } } }
impl Poke for (&Cell<O>, u8) { fn poke(&self) { self.0.set(None) } }
pub struct Sh<'a, T>(&'a Cell<T>);
impl<'a> Poke for Sh<'a, O> { fn poke(&self) { self.0.set(None) } }
impl Poke for Box<Cell<O>> { fn poke(&self) { (**self).set(None) } }
pub fn ok_plain() -> usize { let c = Cell::new(Some(1usize)); c.into_inner().unwrap() }
pub fn bad_ref_cell() -> usize { let c = Cell::new(Some(1usize)); { let r = &c; let d: &dyn Poke = &r; d.poke(); } c.into_inner().unwrap() }
pub fn bad_sh() -> usize { let c = Cell::new(Some(1usize)); { let s = Sh(&c); let d: &dyn Poke = &s; d.poke(); } c.into_inner().unwrap() }
pub fn bad_tuple_cell() -> usize { let c = Cell::new(Some(1usize)); { let t = (&c, 1u8); let d: &dyn Poke = &t; d.poke(); } c.into_inner().unwrap() }
pub fn bad_vec_cell() -> usize { let mut v = Vec::new(); v.push(Cell::new(Some(1usize))); { let d: &dyn Poke = &v; d.poke(); } match v.pop() { Some(c) => c.into_inner().unwrap(), None => 0 } }
pub fn bad_box_cell() -> usize { let b = Box::new(Cell::new(Some(1usize))); { let d: &dyn Poke = &b; d.poke(); } let c = *b; c.into_inner().unwrap() }
pub fn ctl_cell() -> usize { let c = Cell::new(Some(1usize)); { let d: &dyn Poke = &c; d.poke(); } c.into_inner().unwrap() }
pub fn ctl_set() -> usize { let c = Cell::new(Some(1usize)); c.set(None); c.into_inner().unwrap() }
