#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
// uninterpreted in_bounds for index types without a refinement; items of trait methods
use core::ops::*;
pub fn bad_rti(s: &[u8]) -> usize { if s.get(..=0).is_some() { s[..=99].len() } else { 0 } }
pub fn bad_rti_run() -> usize { bad_rti(&[1u8, 2, 3]) }
pub fn bad_bounds() -> usize { let v = [1u8, 2, 3]; let s = &v[..]; if s.get((Bound::Included(0usize), Bound::Excluded(1usize))).is_some() { s[(Bound::Included(5usize), Bound::Excluded(9usize))].len() } else { 0 } }
pub fn bad_vec_rti() -> usize { let mut v = Vec::new(); v.push(1u8); if v.get(..=0).is_some() { v[..=9].len() } else { 0 } }
pub fn ctl_rti(s: &[u8]) -> usize { s[..=99].len() }
#[cfg_attr(flux, no_panic_if(G::no_panic()))]
#[cfg_attr(flux, sig(fn(G, X, Y) -> R))]
pub fn app2<X, Y, R, G: Fn(X, Y) -> R>(g: G, x: X, y: Y) -> R { g(x, y) }
pub fn bad_item_div() -> u64 { app2(Div::div, &1u64, 0u64) }
pub fn bad_item_idx() -> u8 { let mut v = Vec::new(); v.push(1u8); *app2(Index::index, &v, 9usize) }
pub fn bad_item_idx_sl() -> u8 { let v = [1u8, 2]; *app2(<[u8] as Index<usize>>::index, &v[..], 9usize) }
pub fn bad_item_map() -> u8 { let m: alloc::collections::BTreeMap<usize, u8> = alloc::collections::BTreeMap::new(); *app2(Index::index, &m, &9usize) }
pub fn ctl_item_split() -> usize { app2(<[u8]>::split_at, &[1u8][..], 9usize).0.len() }
