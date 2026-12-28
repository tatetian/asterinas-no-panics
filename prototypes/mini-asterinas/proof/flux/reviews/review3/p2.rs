#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
// refined callables that are not plain parameters
pub trait Jb { fn jb(&self) -> u8; }
pub struct K<F>(F);
impl<F: Fn(usize) -> u8> Jb for K<F> {
 #[cfg_attr(flux, no_panic_if(F::no_panic()))]
 #[cfg_attr(flux, sig(fn(&Self) -> u8))]
 fn jb(&self) -> u8 { (self.0)(9) } }
pub trait HasF { type F; fn f(self) -> Self::F; }
pub struct Y;
#[cfg_attr(flux, sig(fn(t: T) -> u8 where <T as HasF>::F: Fn(usize{v: v < 3}) -> u8))]
pub fn alias_dyn<T: HasF>(t: T) -> u8 where T::F: Fn(usize) -> u8 { let k = K(t.f()); let d: &dyn Jb = &k; d.jb() }
