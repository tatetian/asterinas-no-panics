#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
// N1 variations
pub trait Clear { fn clear(&mut self); }
type O = Option<usize>;
impl Clear for O { fn clear(&mut self) { *self = None; } }
impl Clear for &mut O { fn clear(&mut self) { **self = None; } }
impl Clear for [O; 1] { fn clear(&mut self) { self[0] = None; } }
impl Clear for (O, u8) { fn clear(&mut self) { self.0 = None; } }
impl Clear for Vec<O> { fn clear(&mut self) { while let Some(_) = self.pop() {} self.push(None) } }
pub fn wipe(c: &mut dyn Clear) { c.clear() }
pub fn bad_field() -> usize { let mut t = (Some(1usize), 2u8); wipe(&mut t.0); t.0.unwrap() }
pub fn bad_whole() -> usize { let mut t = (Some(1usize), 2u8); wipe(&mut t); t.0.unwrap() }
pub fn bad_refref() -> usize { let mut v = Some(1usize); { let mut r = &mut v; wipe(&mut r); } v.unwrap() }
pub fn bad_reborrow() -> usize { let mut v = Some(1usize); { let r = &mut v; wipe(&mut *r); wipe(r); } v.unwrap() }
pub fn bad_arr() -> usize { let mut v = [Some(1usize)]; wipe(&mut v); let [x] = v; x.unwrap() }
pub fn bad_vec() -> usize { let mut v = Vec::new(); v.push(Some(1usize)); wipe(&mut v); match v.pop() { Some(x) => x.unwrap(), None => 0 } }
#[cfg_attr(flux, sig(fn(s: &strg O[true]) ensures s: O[true]))]
pub fn bad_strg(s: &mut O) { wipe(s) }
pub struct Un<T: ?Sized> { pub n: usize, pub x: T }
pub fn wipu(c: &mut Un<dyn Clear>) { c.x.clear() }
pub fn bad_unsized() -> usize { let mut u = Un { n: 0, x: Some(1usize) }; wipu(&mut u); u.x.unwrap() }
pub trait Sub: Clear {} impl Sub for O {}
pub fn bad_up() -> usize { let mut v = Some(1usize); { let s: &mut dyn Sub = &mut v; let c: &mut dyn Clear = s; c.clear(); } v.unwrap() }
pub fn bad_box() -> usize { let mut b = Box::new(Some(1usize)); { let r: &mut O = &mut b; wipe(r); } b.unwrap() }
pub fn bad_boxdyn() -> usize { let b: Box<dyn Fn(usize) -> usize> = Box::new(|x| { let a = [0u8; 3]; a[x] as usize }); b(9) }
pub fn bad_rcdyn() -> usize { let b: alloc::rc::Rc<dyn Fn(usize) -> usize> = alloc::rc::Rc::new(|x| { let a = [0u8; 3]; a[x] as usize }); b(9) }
pub fn bad_arcdyn() -> usize { let b: alloc::sync::Arc<dyn Fn(usize) -> usize> = alloc::sync::Arc::new(|x| { let a = [0u8; 3]; a[x] as usize }); b(9) }
pub fn bad_loop() -> usize { let mut v = Some(1usize); let mut i = 0; while i < 2 { if i == 1 { wipe(&mut v); } i += 1; } v.unwrap() }
pub fn bad_match() -> usize { let mut v = Some(1usize); if let Some(x) = &mut v { *x = 7; } { let c: &mut dyn Clear = &mut v; c.clear(); } v.unwrap() }
