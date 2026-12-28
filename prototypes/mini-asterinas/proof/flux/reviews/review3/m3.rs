#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
// refined callable parameters that escape
#[cfg_attr(flux, sig(fn(f: F) -> u8 where F: Fn(usize{v: v < 3}) -> u8))]
pub fn deref_param<F: Fn(usize) -> u8>(f: F) -> u8 { f(1) }
pub trait Jb { fn jb(&self) -> u8; }
pub struct K<F>(F);
impl<F: Fn(usize) -> u8> Jb for K<F> {
 #[cfg_attr(flux, no_panic_if(F::no_panic()))]
 #[cfg_attr(flux, sig(fn(&Self) -> u8))]
 fn jb(&self) -> u8 { (self.0)(9) } }
#[cfg_attr(flux, no_panic_if(T::no_panic()))]
#[cfg_attr(flux, sig(fn(T) -> u8))]
pub fn useit<T: Jb>(t: T) -> u8 { t.jb() }
#[cfg_attr(flux, no_panic_if(F::no_panic()))]
#[cfg_attr(flux, sig(fn(f: F) -> u8 where F: Fn(usize{v: v < 3}) -> u8))]
pub fn outer_k<F: Fn(usize) -> u8>(f: F) -> u8 { let d = K(f); gj(d) }
#[cfg_attr(flux, no_panic_if(false))]
#[cfg_attr(flux, sig(fn(T) -> u8))]
pub fn gj<T: Jb>(t: T) -> u8 { t.jb() }
#[cfg_attr(flux, no_panic_if(F::no_panic()))]
#[cfg_attr(flux, sig(fn(f: F) -> u8 where F: Fn(usize{v: v < 3}) -> u8))]
pub fn outer_call<F: Fn(usize) -> u8>(f: F) -> u8 { K(f).jb() }
pub fn bad_outer_call() -> u8 { outer_call(|x| { let a = [0u8; 3]; a[x] }) }
#[cfg_attr(flux, no_panic_if(F::no_panic()))]
#[cfg_attr(flux, sig(fn(f: F) -> u8))]
pub fn plain9<F: Fn(usize) -> u8>(f: F) -> u8 { f(9) }
#[cfg_attr(flux, no_panic_if(F::no_panic()))]
#[cfg_attr(flux, sig(fn(f: F) -> u8 where F: Fn(usize{v: v < 3}) -> u8))]
pub fn outer_pass<F: Fn(usize) -> u8>(f: F) -> u8 { plain9(f) }
pub fn bad_outer_pass() -> u8 { outer_pass(|x| { let a = [0u8; 3]; a[x] }) }
#[cfg_attr(flux, no_panic_if(F::no_panic()))]
#[cfg_attr(flux, sig(fn(f: F) -> u8 where F: Fn(usize{v: v < 3}) -> u8))]
pub fn outer_ref<F: Fn(usize) -> u8>(f: F) -> u8 { plain9(&f) }
pub fn bad_outer_ref() -> u8 { outer_ref(|x| { let a = [0u8; 3]; a[x] }) }
#[cfg_attr(flux, no_panic_if(F::no_panic()))]
#[cfg_attr(flux, sig(fn(f: F) -> impl Fn(usize) -> u8 where F: Fn(usize{v: v < 3}) -> u8))]
pub fn outer_ret<F: Fn(usize) -> u8>(f: F) -> impl Fn(usize) -> u8 { f }
pub fn ok_param() -> u8 { deref_param(|x| { let a = [0u8; 3]; a[x] }) }
#[cfg_attr(flux, sig(fn(f: fn(usize{v: v < 3}) -> u8) -> u8))]
pub fn refined_ptr(f: fn(usize) -> u8) -> u8 { plain9(f) }
#[cfg_attr(flux, no_panic_if(F::no_panic()))]
#[cfg_attr(flux, sig(fn(f: F) -> u8 where F: Fn(usize{v: v < 3}) -> u8))]
pub fn outer_retcall<F: Fn(usize) -> u8>(f: F) -> u8 { outer_ret(f)(9) }
pub fn bad_ret() -> u8 { outer_retcall(|x| { let a = [0u8; 3]; a[x] }) }
