#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
// callables inside containers, opaque types, stored pointers
pub trait Jb { fn jb(&self) -> usize; }
pub struct K<F>(F);
impl<F: Fn(usize) -> usize> Jb for K<F> { //@ no_panic_if(F::no_panic())
 fn jb(&self) -> usize { (self.0)(9) } }
impl<F: Fn(usize) -> usize> Jb for Option<F> { fn jb(&self) -> usize { match self { Some(f) => f(9), None => 0 } } }
impl<F: Fn(usize) -> usize> Jb for [F; 1] { fn jb(&self) -> usize { (self[0])(9) } }
impl<F: Fn(usize) -> usize> Jb for (F, u8) { fn jb(&self) -> usize { (self.0)(9) } }
pub fn dj(d: &dyn Jb) -> usize { d.jb() }
pub fn bad_opt() -> usize { dj(&Some(|x: usize| { let a = [0u8; 3]; a[x] as usize })) }
pub fn bad_arr() -> usize { dj(&[|x: usize| { let a = [0u8; 3]; a[x] as usize }]) }
pub fn bad_tup() -> usize { dj(&(|x: usize| { let a = [0u8; 3]; a[x] as usize }, 1u8)) }
pub fn mk() -> impl Fn(usize) -> usize { |x| { let a = [0u8; 3]; a[x] as usize } }
pub fn bad_mk() -> usize { dj(&K(mk())) }
#[cfg_attr(flux, no_panic_if(F::no_panic()))]
#[cfg_attr(flux, sig(fn(F) -> impl Fn(usize) -> u32))]
pub fn mk2<F: Fn(usize) -> u32>(f: F) -> impl Fn(usize) -> u32 { move |x| f(x) }
pub fn bad_mk2() -> u32 { mk2(usize::ilog2)(0) }
pub fn bad_ret_pre() -> usize { fn m() -> impl Fn(Option<usize>) -> usize { Option::unwrap } m()(None) }
pub fn bad_ret_ilog() -> u32 { fn m() -> impl Fn(usize) -> u32 { usize::ilog2 } m()(0) }
pub struct P { f: fn(usize) -> usize }
pub fn getp(n: bool) -> fn(usize) -> usize { fn g(x: usize) -> usize { let a = [0u8; 3]; a[x] as usize } fn h(x: usize) -> usize { x } if n { g } else { h } }
impl Jb for P { fn jb(&self) -> usize { (self.f)(9) } }
pub fn bad_p() -> usize { dj(&P { f: |x| { let a = [0u8; 3]; a[x] as usize } }) }
