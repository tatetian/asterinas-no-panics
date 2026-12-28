#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
// trait methods of core as values
use core::ops::*; use core::time::Duration;
pub fn ap2(f: fn(usize, usize) -> usize) -> usize { f(1, 0) }
pub fn bad_div_ptr() -> usize { ap2(Div::div) }
pub fn bad_rem_ptr() -> usize { ap2(<usize as Rem>::rem) }
pub fn bad_div_direct() -> usize { let z = 0usize; 1usize.div(z) }
pub fn bad_div_fold() -> usize { [0usize].iter().copied().fold(1usize, Div::div) }
pub fn bad_div_fold2() -> usize { [0usize].iter().fold(1usize, Div::div) }
pub fn bad_dur_ptr() -> Duration { let f: fn(Duration, Duration) -> Duration = Add::add; f(Duration::MAX, Duration::MAX) }
pub fn bad_dur_dir() -> Duration { Duration::MAX + Duration::MAX }
pub fn bad_idx_ptr() -> u8 { let v: Vec<u8> = Vec::new(); let f: fn(&Vec<u8>, usize) -> &u8 = Index::index; *f(&v, 3) }
pub fn bad_idx_gen<C: Index<usize, Output = u8>>(c: &C) -> u8 { c[5] }
pub fn bad_ref_div_app() -> u64 { app2(Div::div, &1u64, 0u64) }
#[cfg_attr(flux, no_panic_if(G::no_panic()))]
#[cfg_attr(flux, sig(fn(G, X, Y) -> R))]
pub fn app2<X, Y, R, G: Fn(X, Y) -> R>(g: G, x: X, y: Y) -> R { g(x, y) }
pub fn bad_dyn_div() -> usize { let d: &dyn Fn(usize, usize) -> usize = &<usize as Div>::div; d(1, 0) }
pub fn bad_unwrap_map() -> usize { let o: Option<Option<usize>> = Some(None); o.map(Option::unwrap).unwrap_or(0) }
pub fn bad_into() -> u8 { let f: fn(u64) -> Result<u8, core::num::TryFromIntError> = TryInto::try_into; f(300).unwrap() }
