#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
// N1
pub trait Clear { fn clear(&mut self); }
impl Clear for Option<usize> { fn clear(&mut self) { *self = None; } }
pub fn wipe(c: &mut dyn Clear) { c.clear() }
pub fn bad_n1() -> usize { let mut v = Some(1usize); wipe(&mut v); v.unwrap() }
// N2
pub fn bad_n2() -> usize { let f: &dyn Fn(Option<usize>) -> usize = &Option::unwrap; f(None) }
// N3
pub fn call(f: &mut dyn FnMut(usize) -> u8) -> u8 { f(9) }
pub fn bad_n3() -> u8 { let a = [0u8; 3]; call(&mut |x| a[x]) }
// N4
#[cfg_attr(flux, no_panic_if(false))]
#[cfg_attr(flux, sig(fn(usize) -> u32))]
pub fn may_panic(x: usize) -> u32 { x.ilog2() }
pub fn bad_n4() -> u32 { may_panic(0) }
#[cfg_attr(flux, no_panic_if(F::no_panic()))]
#[cfg_attr(flux, sig(fn(F) -> u32))]
pub fn at0<F: Fn(usize) -> u32>(f: F) -> u32 { f(0) }
pub fn bad_n4b() -> u32 { at0(usize::ilog2) }
// N5
#[cfg_attr(flux, no_panic_if(F::no_panic()))]
#[cfg_attr(flux, sig(fn(F) -> u8))]
pub fn at9<F: Fn(usize) -> u8>(f: F) -> u8 { f(9) }
pub fn thru<X>(p: fn(X) -> u8, x: X) -> u8 { p(x) }
pub fn bad_n5() -> u8 { thru(at9, |x: usize| [0u8; 3][x]) }
pub struct D<F: Fn(usize) -> u8>(F);
impl<F: Fn(usize) -> u8> Drop for D<F> {
    #[cfg_attr(flux, no_panic_if(F::no_panic()))]
    #[cfg_attr(flux, sig(fn(&mut Self)))]
    fn drop(&mut self) { let _ = (self.0)(9); } }
pub fn bad_n5b() -> usize { let _d = Some(|x: usize| [0u8; 3][x]).map(D); 0 }
// N6
pub const TABLE: [fn(usize) -> u8; 1] = [|x| { let a = [0u8; 3]; a[x] }];
pub fn bad_n6() -> u8 { TABLE[0](9) }
pub const UNWRAP: fn(Option<usize>) -> usize = Option::unwrap;
pub fn bad_n6b() -> usize { UNWRAP(None) }
// N7
pub static LOG: fn(usize) -> u32 = usize::ilog2;
pub fn bad_n7() -> u32 { LOG(0) }
pub fn bad_n7b() -> u32 { let t: &'static [fn(usize) -> u32; 1] = &[usize::ilog2]; t[0](0) }
// N8
pub struct Ctx<T: 'static>(PhantomData<T>);
pub fn forge<T>(_c: Option<&Ctx<T>>, mut y: T) -> T { if let Some(r) = (&mut y as &mut dyn Any).downcast_mut::<usize>() { *r = 99; } y }
pub fn bad_n8() -> u8 { let a = [0u8; 3]; a[forge(None, 1usize)] }
