#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
// impl clause conformance without annotations on the impl; reference wrapped in containers
pub trait With {
    #[cfg_attr(flux, no_panic_if(F::no_panic()))]
    #[cfg_attr(flux, sig(fn(&Self, F) -> u8 where F: FnOnce(usize{v: v < 3}) -> u8))]
    fn with<F: FnOnce(usize) -> u8>(&self, f: F) -> u8; }
pub struct X;
impl With for X { fn with<F: FnOnce(usize) -> u8>(&self, f: F) -> u8 { f(9) } }
pub fn gn<T: With>(t: &T) -> u8 { t.with(|x| { let a = [0u8; 3]; a[x] }) }
pub fn bad_impl_clause() -> u8 { gn(&X) }
type O = Option<usize>;
pub trait Clear { fn clear(&mut self); }
impl Clear for O { fn clear(&mut self) { *self = None; } }
pub fn wipe(c: &mut dyn Clear) { c.clear() }
pub fn bad_optref() -> usize { let mut v = Some(1usize); { let o = Some(&mut v); match o { Some(r) => wipe(r), None => {} } } v.unwrap() }
pub struct H<T>(T);
pub fn bad_structref() -> usize { let mut v = Some(1usize); { let h = H(&mut v); wipe(h.0); } v.unwrap() }
pub fn bad_vecref() -> usize { let mut v = Some(1usize); { let mut l = Vec::new(); l.push(&mut v); if let Some(r) = l.pop() { wipe(r) } } v.unwrap() }
pub fn bad_iterref() -> usize { let mut v = [Some(1usize)]; for r in v.iter_mut() { wipe(r) } let [x] = v; x.unwrap() }
pub fn bad_clo() -> usize { let mut v = Some(1usize); { let mut f = |b: bool| if b { wipe(&mut v) }; f(true); } v.unwrap() }
pub fn bad_clo2() -> usize { let mut v = Some(1usize); { let r = &mut v; let mut f = move || { *r = None; }; f(); } v.unwrap() }
pub fn bad_clo3() -> usize { let mut v = Some(1usize); { let mut f = || { v = None; }; let d: &mut dyn FnMut() = &mut f; d(); } v.unwrap() }
pub fn bad_swap() -> usize { let mut v = Some(1usize); let mut w = None; core::mem::swap(&mut v, &mut w); v.unwrap() }
pub fn bad_take() -> usize { let mut v = Some(1usize); let _ = core::mem::take(&mut v); v.unwrap() }
#[cfg_attr(flux, sig(fn(r: &mut O[true])))]
pub fn bad_mutref(r: &mut O) { wipe(r) }
pub fn ok_v() -> usize { let v = Some(1usize); v.unwrap() }
