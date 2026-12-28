#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
// contracts: text-only conditions and zero-sized items
use core::time::Duration; use core::cell::RefCell;
pub fn bad_sum_dur() -> Duration { [Duration::MAX, Duration::MAX].iter().sum::<Duration>() }
pub fn bad_push_zst() -> usize { let mut v = alloc::vec![(); usize::MAX]; v.push(()); v.len() }
pub fn bad_resize_zst() -> usize { let mut v: Vec<()> = Vec::new(); v.resize(usize::MAX, ()); v.push(()); 0 }
pub fn bad_ext_zst() -> usize { let mut v = alloc::vec![(); usize::MAX]; v.extend_from_slice(&[()]); 0 }
pub fn bad_refcell_ne() -> bool { let a = RefCell::new(1); let b = RefCell::new(2); let _g = a.borrow_mut(); a != b }
pub fn bad_refcell_clone() -> bool { let a = Some(RefCell::new(1)); if let Some(c) = &a { let _g = c.borrow_mut(); let b = a.clone(); return b.is_some(); } false }
pub struct Er; impl core::fmt::Display for Er { fn fmt(&self, _f: &mut core::fmt::Formatter) -> core::fmt::Result { Err(core::fmt::Error) } }
pub fn bad_to_string() -> usize { Er.to_string().len() }
pub fn bad_format() -> usize { alloc::format!("{}", Er).len() }
use alloc::string::ToString;
pub fn bad_iter_zst() -> usize { let z = [(); usize::MAX]; z.iter().map(|_| 1u64).collect::<Vec<u64>>().len() }
pub fn bad_split_clo() -> usize { "abc".split(|c: char| { let a = [0u8; 3]; a[c as usize] == 0 }).count() }
pub fn bad_split_fn() -> usize { fn p(c: char) -> bool { (c as u32 - 97).ilog2() > 0 } "abc".contains(p) as usize }
pub fn bad_split_lib() -> usize { "abc".contains(|c: char| c.to_digit(99).is_some()) as usize }
