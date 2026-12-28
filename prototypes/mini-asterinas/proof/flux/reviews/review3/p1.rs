#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
// generic constants instantiated with a callable type
pub trait Cc { type F; const V: Self::F; }
pub struct X;
impl Cc for X { type F = fn(usize) -> u8; const V: fn(usize) -> u8 = |x| { let a = [0u8; 3]; a[x] }; }
pub fn getv<T: Cc>() -> T::F { T::V }
pub fn bad_gen_const() -> u8 { getv::<X>()(9) }
pub fn getw<U, T: Cc<F = U>>(_t: T) -> U { T::V }
pub fn bad_gen_const2() -> u8 { getw(X)(9) }
pub struct Ops { pub read: fn(usize) -> u8 }
pub trait Drv { const TAB: &'static [Ops]; }
impl Drv for X { const TAB: &'static [Ops] = &[Ops { read: |x| { let a = [0u8; 3]; a[x] } }]; }
pub fn drive<D: Drv>(_d: D) -> u8 { match D::TAB.first() { Some(o) => (o.read)(9), None => 0 } }
pub fn bad_table() -> u8 { drive(X) }
pub static STAB: Ops = OPC;
pub const OPC: Ops = Ops { read: |x| { let a = [0u8; 3]; a[x] } };
pub fn bad_static_from_const() -> u8 { (STAB.read)(9) }
pub fn bad_const_opt() -> u8 { const N: Option<Ops> = Some(Ops { read: |x| { let a = [0u8; 3]; a[x] } }); match N { Some(o) => (o.read)(9), None => 0 } }
