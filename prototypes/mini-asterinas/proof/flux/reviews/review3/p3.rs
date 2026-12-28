#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
use core::cell::RefCell;
pub fn bad_ne() -> bool { let a = RefCell::new(1); let b = RefCell::new(2); let g = a.try_borrow_mut(); let r = a != b; let _k = &g; r }
pub fn ctl_eq() -> bool { let a = RefCell::new(1); let b = RefCell::new(2); let g = a.try_borrow_mut(); let r = a == b; let _k = &g; r }
pub fn bad_clone() -> bool { let a = Some(RefCell::new(1)); if let Some(c) = &a { let g = c.try_borrow_mut(); let b = a.clone(); let _k = &g; return b.is_some(); } false }
pub fn bad_join() -> usize { let z = [(); usize::MAX]; let l = [&z[..], &z[..]]; l.join(&()).len() }
pub fn bad_sum() -> core::time::Duration { [core::time::Duration::MAX; 2].iter().sum() }
pub fn bad_parse() -> usize { "x".parse::<Pp>().is_ok() as usize }
pub struct Pp; impl core::str::FromStr for Pp { type Err = u8;
 #[cfg_attr(flux, no_panic_if(false))]
 #[cfg_attr(flux, sig(fn(&str) -> Result<Pp, u8>))]
 fn from_str(_s: &str) -> Result<Pp, u8> { let _ = 0usize.ilog2(); Err(1) } }
pub struct Cl; impl Clone for Cl {
 #[cfg_attr(flux, no_panic_if(false))]
 #[cfg_attr(flux, sig(fn(&Cl) -> Cl))]
 fn clone(&self) -> Cl { let _ = 0usize.ilog2(); Cl } }
pub fn bad_vec_clone() -> usize { let mut v = Vec::new(); v.push(Cl); v.clone().len() }
pub fn ctl_clone() -> Cl { Cl.clone() }
pub struct Kk(usize); impl PartialEq for Kk { fn eq(&self, o: &Kk) -> bool { self.0 == o.0 } } impl Eq for Kk {}
impl PartialOrd for Kk { fn partial_cmp(&self, o: &Kk) -> Option<core::cmp::Ordering> { Some(self.cmp(o)) } }
impl Ord for Kk {
 #[cfg_attr(flux, no_panic_if(false))]
 #[cfg_attr(flux, sig(fn(&Kk, &Kk) -> core::cmp::Ordering))]
 fn cmp(&self, o: &Kk) -> core::cmp::Ordering { let _ = self.0.ilog2(); self.0.cmp(&o.0) } }
pub fn bad_btree_cmp() -> usize { let mut m = alloc::collections::BTreeMap::new(); m.insert(Kk(0), 1u8); m.insert(Kk(0), 1u8); m.len() }
