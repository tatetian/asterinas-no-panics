#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
// constants whose type hides a callable in a struct field
pub struct Ops { pub read: fn(usize) -> u8 }
pub const OPS: Ops = Ops { read: |x| { let a = [0u8; 3]; a[x] } };
pub fn bad_const_ops() -> u8 { (OPS.read)(9) }
pub const OPSL: Ops = Ops { read: rd };
fn rd(x: usize) -> u8 { if x > 3 { (x as u32 - 9).ilog2() as u8 } else { 0 } }
pub fn bad_const_ops_lib() -> u32 { pub struct L { f: fn(usize) -> u32 } const K: L = L { f: usize::ilog2 }; (K.f)(0) }
pub trait HasOps { const O: Ops; }
pub struct Dev;
impl HasOps for Dev { const O: Ops = Ops { read: |x| { let a = [0u8; 3]; a[x] } }; }
pub fn gen_ops<T: HasOps>(_t: &T) -> u8 { (T::O.read)(9) }
pub fn bad_assoc_ops() -> u8 { gen_ops(&Dev) }
pub struct Dy { d: &'static (dyn Fn(usize) -> u8 + Sync) }
pub const DYC: Dy = Dy { d: &|x| { let a = [0u8; 3]; a[x] } };
pub fn bad_const_dyn_field() -> u8 { (DYC.d)(9) }
pub fn ctl_direct() -> u8 { let o = Ops { read: |x| { let a = [0u8; 3]; a[x] } }; (o.read)(9) }
