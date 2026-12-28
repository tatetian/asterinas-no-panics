#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
// remaining forms
type O = Option<usize>;
pub trait Poke { fn poke(&self); }
pub fn bad_clo_cell() -> usize { let c = Cell::new(Some(1usize)); { let f = || c.set(None); f(); } c.into_inner().unwrap() }
pub fn bad_clo_cell_dyn() -> usize { let c = Cell::new(Some(1usize)); { let f = || c.set(None); let d: &dyn Fn() = &f; d(); } c.into_inner().unwrap() }
pub struct Mc<T> { c: Cell<T> }
impl Poke for Mc<O> { fn poke(&self) { self.c.set(None) } }
pub fn bad_mc() -> usize { let m = Mc { c: Cell::new(Some(1usize)) }; { let d: &dyn Poke = &m; d.poke(); } m.c.into_inner().unwrap() }
impl Poke for alloc::sync::Arc<Cell<O>> { fn poke(&self) { (**self).set(None) } }
pub fn bad_arc() -> usize { let a = alloc::sync::Arc::new(Cell::new(Some(1usize))); { let d: &dyn Poke = &a; d.poke(); } (*a).replace(Some(2)).unwrap() }
#[cfg_attr(flux, refined_by(n: int))]
pub struct S3 {
 #[field({usize[n] | n < 3})]
 pub n: usize }
pub fn bad_ctor_map() -> u8 { let a = [0u8; 3]; let s = Some(9usize).map(|n| n).map(mks); match s { Some(s) => a[s.n], None => 0 } }
#[cfg_attr(flux, sig(fn(n: usize{n < 3}) -> S3[n]))]
pub fn mks(n: usize) -> S3 { S3 { n } }
#[derive(Clone, Copy)]
#[cfg_attr(flux, refined_by())]
pub struct T3(
 #[field(usize{v: v < 3})]
 usize);
pub fn bad_ctor_item() -> u8 { let a = [0u8; 3]; let s = Some(9usize).map(T3); match s { Some(s) => a[s.0], None => 0 } }
pub fn bad_ctor_ptr() -> u8 { let a = [0u8; 3]; let f: fn(usize) -> T3 = T3; a[f(9).0] }
pub fn bad_field_write() -> u8 { let a = [0u8; 3]; let mut t = T3(1); { let r = &mut t.0; *r = 9; } a[t.0] }
pub fn bad_field_dyn() -> u8 { let a = [0u8; 3]; let mut t = T3(1); { let r: &mut dyn W9 = &mut t.0; r.w9(); } a[t.0] }
pub trait W9 { fn w9(&mut self); } impl W9 for usize { fn w9(&mut self) { *self = 9; } }
pub static TS: [T3; 1] = [T3(9)];
