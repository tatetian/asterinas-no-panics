#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
// last checks: Rem and IndexMut as values, code after an impossible push, resize alone
use core::ops::*;
#[cfg_attr(flux, no_panic_if(G::no_panic()))]
#[cfg_attr(flux, sig(fn(G, X, Y) -> R))]
pub fn app2<X, Y, R, G: FnOnce(X, Y) -> R>(g: G, x: X, y: Y) -> R { g(x, y) }
pub fn bad_rem() -> u64 { app2(Rem::rem, &1u64, 0u64) }
pub fn bad_idxmut() -> u8 { let mut v = Vec::new(); v.push(1u8); *app2(IndexMut::index_mut, &mut v, 9usize) }
pub fn bad_after_push() -> u8 { let a = [0u8; 3]; let mut v = alloc::vec![(); usize::MAX]; v.push(()); a[9usize.wrapping_add(v.len())] }
pub fn bad_after_push2(i: usize) -> u8 { let a = [0u8; 3]; let mut v = alloc::vec![(); usize::MAX]; v.push(()); let _n = v.len(); a[i] }
pub fn ok_resize() -> usize { let mut v: Vec<()> = Vec::new(); v.resize(usize::MAX, ()); v.len() }
