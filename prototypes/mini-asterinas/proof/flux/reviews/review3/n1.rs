#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
// iterator and collection routes that build a vector
use alloc::collections::{BTreeMap, BTreeSet, VecDeque}; use core::iter;
pub fn bad_repeat() -> usize { iter::repeat(1u64).take(usize::MAX).collect::<Vec<u64>>().len() }
pub fn bad_repeat_n() -> usize { iter::repeat_n(1u64, usize::MAX).collect::<Vec<u64>>().len() }
pub fn bad_chain() -> usize { (0..usize::MAX).chain(0..5).collect::<Vec<usize>>().len() }
pub fn bad_zip() -> usize { (0..usize::MAX).zip(0..usize::MAX).collect::<Vec<(usize, usize)>>().len() }
pub fn bad_rev() -> usize { (0..usize::MAX).rev().collect::<Vec<usize>>().len() }
pub fn bad_flat() -> usize { iter::once(0).flat_map(|_: usize| 0..usize::MAX).collect::<Vec<usize>>().len() }
pub fn bad_step() -> usize { (0..usize::MAX).step_by(2).collect::<Vec<usize>>().len() }
pub fn bad_enum() -> usize { (0..usize::MAX).enumerate().collect::<Vec<(usize, usize)>>().len() }
pub fn bad_skip() -> usize { (0..usize::MAX).skip(2).collect::<Vec<usize>>().len() }
pub fn bad_boxed() -> usize { (0..usize::MAX).collect::<Box<[usize]>>().len() }
pub fn bad_deque() -> usize { (0..usize::MAX).collect::<VecDeque<usize>>().len() }
pub fn bad_string() -> usize { iter::repeat('a').take(usize::MAX).collect::<String>().len() }
pub fn bad_str_ext() -> usize { let mut s = String::new(); s.extend(iter::repeat('a').take(usize::MAX)); s.len() }
pub fn bad_cow() -> usize { iter::repeat("a").take(usize::MAX).collect::<String>().len() }
pub fn bad_repeat_str() -> usize { "ab".repeat(usize::MAX).len() }
pub fn bad_capacity() -> usize { String::with_capacity(usize::MAX).len() }
pub fn bad_reserve() -> usize { let mut v: Vec<u8> = Vec::new(); v.reserve(usize::MAX); v.len() }
pub fn bad_from_fn() -> usize { let mut v: Vec<usize> = Vec::new(); v.extend((0..usize::MAX).map(|x| x)); v.len() }
pub fn bad_opt_collect() -> usize { (0..usize::MAX).map(|x| Some(x)).take(1).collect::<Option<Vec<usize>>>().unwrap().len() }
pub fn bad_insert() -> usize { let mut v: Vec<u8> = Vec::new(); v.insert(4, 1); v.len() }
pub fn bad_remove() -> usize { let mut v: Vec<u8> = Vec::new(); v.remove(4); v.len() }
pub fn bad_drain() -> usize { let mut v: Vec<u8> = Vec::new(); v.drain(4..).count() }
pub fn bad_split_off() -> usize { let mut v: Vec<u8> = Vec::new(); v.split_off(4).len() }
pub fn bad_dq_idx() -> u8 { let v: VecDeque<u8> = VecDeque::new(); v[3] }
pub fn bad_range_btree() -> usize { let m: BTreeMap<usize, u8> = BTreeMap::new(); m.range(5..3).count() }
pub fn bad_range_incl() -> usize { let m: BTreeMap<usize, u8> = BTreeMap::new(); m.range(5..=3).count() }
pub fn bad_range_bound() -> usize { use core::ops::Bound::*; let m: BTreeMap<usize, u8> = BTreeMap::new(); m.range((Excluded(3), Excluded(3))).count() }
