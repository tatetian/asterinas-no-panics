#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
// Drop: effects and preconditions
pub struct D<F: Fn(usize) -> u32>(F);
impl<F: Fn(usize) -> u32> Drop for D<F> {
    #[cfg_attr(flux, no_panic_if(F::no_panic()))]
    #[cfg_attr(flux, sig(fn(&mut Self)))]
    fn drop(&mut self) { let _ = (self.0)(0); } }
pub fn bad_drop_effect() -> usize { let _d = D(usize::ilog2); 0 }
pub struct E(usize);
impl Drop for E {
    #[cfg_attr(flux, no_panic_if(false))]
    #[cfg_attr(flux, sig(fn(&mut Self)))]
    fn drop(&mut self) { let _ = self.0.ilog2(); } }
pub fn bad_drop_false() -> usize { let _d = E(0); 0 }
pub struct H(usize);
impl Drop for H {
    fn drop(&mut self) { let _ = self.0.ilog2(); } }
pub fn ctl_drop_plain() -> usize { let _d = H(0); 0 }
pub fn ctl_call() -> u32 { let f = E(0); f.0.ilog2() }
pub fn bad_drop_vec() -> usize { let mut v = Vec::new(); v.push(E(0)); v.clear(); 0 }
