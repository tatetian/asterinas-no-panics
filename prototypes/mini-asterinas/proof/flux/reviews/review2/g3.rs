#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use alloc::{vec::Vec, string::String, boxed::Box};
// A. effect of a library function passed as a callback to a local function with a conditional effect
#[cfg_attr(flux, no_panic_if(F::no_panic()))]
#[cfg_attr(flux, sig(fn(F) -> u32))]
pub fn log0<F: Fn(usize) -> u32>(f: F) -> u32 { f(0) }
pub fn bad_effect_item() -> u32 { log0(usize::ilog2) }
pub fn ctl_effect_direct() -> u32 { usize::ilog2(0) }
// A2. unconditional: the generic function says nothing
pub fn log0u<F: Fn(usize) -> u32>(f: F) -> u32 { f(0) }
// B. constants and statics
pub const CP: fn(usize) -> usize = |x| { let a = [0u8; 3]; a[x] as usize };
pub fn bad_const_closure() -> usize { CP(9) }
pub const CU: fn(Option<usize>) -> usize = Option::unwrap;
pub fn bad_const_unwrap() -> usize { CU(None) }
pub static SU: fn(Option<usize>) -> usize = Option::unwrap;
pub fn bad_static_unwrap() -> usize { SU(None) }
pub static SC: [fn(usize) -> usize; 1] = [|x| { let a = [0u8; 3]; a[x] as usize }];
pub fn bad_static_closure() -> usize { SC[0](9) }
pub static SL: fn(usize) -> u32 = usize::ilog2;
pub fn bad_static_effect() -> u32 { SL(0) }
pub const CL: fn(usize) -> u32 = usize::ilog2;
pub fn bad_const_effect() -> u32 { CL(0) }
pub fn bad_local_effect() -> u32 { let f: fn(usize) -> u32 = usize::ilog2; f(0) }
pub struct Z;
pub trait HasF { const F: fn(usize) -> usize; }
impl HasF for Z { const F: fn(usize) -> usize = |x| { let a = [0u8; 3]; a[x] as usize }; }
pub fn viaf<T: HasF>() -> usize { (T::F)(9) }
pub fn bad_assoc_const() -> usize { viaf::<Z>() }
pub fn bad_inline_const() -> usize { let f: fn(usize) -> usize = const { |x| { let a = [0u8; 3]; a[x] as usize } }; f(9) }
// C. promoted
pub fn bad_promoted_ptr() -> u32 { let f: &'static fn(usize) -> u32 = &(usize::ilog2 as fn(usize) -> u32); f(0) }
pub fn bad_promoted_arr() -> u32 { let f: &'static [fn(usize) -> u32; 1] = &[usize::ilog2]; (f[0])(0) }
pub fn bad_promoted_dyn() -> usize { let f: &'static dyn Fn(usize) -> usize = &|x| { let a = [0u8; 3]; a[x] as usize }; f(9) }
pub fn bad_dyn_effect() -> u32 { let f: &dyn Fn(usize) -> u32 = &usize::ilog2; f(0) }
pub static SD: &(dyn Fn(usize) -> u32 + Sync) = &usize::ilog2;
pub fn bad_static_dyn() -> u32 { SD(0) }
pub static SDC: &(dyn Fn(usize) -> usize + Sync) = &|x: usize| { let a = [0u8; 3]; a[x] as usize };
pub fn bad_static_dync() -> usize { SDC(9) }
pub const CDC: &(dyn Fn(usize) -> usize + Sync) = &|x: usize| { let a = [0u8; 3]; a[x] as usize };
pub fn bad_const_dync() -> usize { CDC(9) }
// D. Box / Arc of dyn
pub fn bad_box_dyn() -> usize { let b: Box<dyn Fn(Option<usize>) -> usize> = Box::new(Option::unwrap); (*b)(None) }
pub fn bad_box_dync() -> usize { let b: Box<dyn Fn(usize) -> usize> = Box::new(|x| { let a = [0u8; 3]; a[x] as usize }); (*b)(9) }
pub fn bad_box_closure() -> usize { let b = Box::new(|x: usize| { let a = [0u8; 3]; a[x] as usize }); b(9) }
// E. const items with a panicking body
pub const fn cidx(x: usize) -> usize { let a = [0usize; 3]; a[x] }
pub fn bad_nested() -> usize { let f = |x: usize| { let a = [0u8; 3]; a[x] as usize }; let g = || f(9); g() }
pub fn bad_nested_move() -> usize { let f = |x: usize| { let a = [0u8; 3]; a[x] as usize }; let g = move |y: usize| f(y + 9); g(0) }
pub fn bad_ref_call() -> usize { let f = |x: usize| { let a = [0u8; 3]; a[x] as usize }; let r = &&f; r(9) }
pub fn bad_once_call() -> usize { let v = [0u8; 3]; let f = move |x: usize| { v[x] as usize }; let h = f; h(9) }
