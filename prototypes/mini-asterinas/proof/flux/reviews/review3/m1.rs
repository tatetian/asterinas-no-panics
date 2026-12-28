#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
// effects: conditions, default bodies, closures in conditional functions
#[cfg_attr(flux, assoc(fn ok() -> bool { false }))]
pub trait Tb {
    fn v(&self) -> usize;
    #[cfg_attr(flux, no_panic_if(Self::ok()))]
    #[cfg_attr(flux, sig(fn(&Self) -> u32))]
    fn dflt(&self) -> u32 { self.v().ilog2() }
    #[cfg_attr(flux, no_panic_if(Self::ok()))]
    #[cfg_attr(flux, sig(fn(&Self) -> u32))]
    fn dflt2(&self) -> u32 { self.v() as u32 } }
pub struct A(usize);
#[cfg_attr(flux, assoc(fn ok() -> bool { true }))]
impl Tb for A { fn v(&self) -> usize { self.0 } }
pub fn bad_default_body() -> u32 { A(0).dflt() }
pub struct A2(usize);
#[cfg_attr(flux, assoc(fn ok() -> bool { true }))]
impl Tb for A2 { fn v(&self) -> usize { self.0 }
    #[cfg_attr(flux, no_panic_if(false))]
    #[cfg_attr(flux, sig(fn(&Self) -> u32))]
    fn dflt2(&self) -> u32 { self.0.ilog2() } }
pub fn bad_override() -> u32 { A2(0).dflt2() }
pub fn gtb<T: Tb>(t: &T) -> u32 { t.dflt2() }
pub fn bad_gtb() -> u32 { gtb(&A2(0)) }
#[cfg_attr(flux, no_panic_if(<T as Tb>::ok()))]
#[cfg_attr(flux, sig(fn(&T) -> u32))]
pub fn gtc<T: Tb>(t: &T) -> u32 { t.dflt2() }
pub fn bad_gtc() -> u32 { gtc(&A2(0)) }
#[cfg_attr(flux, no_panic_if(false))]
#[cfg_attr(flux, sig(fn(usize) -> u32))]
pub fn mayp(x: usize) -> u32 { let f = |y: usize| y.ilog2(); f(x) }
pub fn bad_mayp() -> u32 { mayp(0) }
#[cfg_attr(flux, no_panic_if(false))]
#[cfg_attr(flux, sig(fn() -> fn(usize) -> u32))]
pub fn mkp() -> fn(usize) -> u32 { |y: usize| y.ilog2() }
#[cfg_attr(flux, no_panic_if(false))]
#[cfg_attr(flux, sig(fn(usize) -> usize))]
pub fn idx(x: usize) -> usize { let a = [0u8; 3]; let g = |y: usize| a[y] as usize; g(x) }
pub fn bad_rec() -> u32 { rec(3) }
#[cfg_attr(flux, no_panic_if(false))]
#[cfg_attr(flux, sig(fn(usize) -> u32))]
pub fn rec(x: usize) -> u32 { if x == 0 { 0usize.ilog2() } else { rec(x - 1) } }
pub mod md { pub fn plain(x: usize) -> u32 { super::rec(x) } }
pub fn bad_md() -> u32 { md::plain(0) }
