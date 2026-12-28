#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
pub trait MyFn: Fn(usize) -> u32 {}
impl<F: Fn(usize) -> u32> MyFn for F {}
#[cfg_attr(flux, no_panic_if(F::no_panic()))]
#[cfg_attr(flux, sig(fn(F) -> u32 where F: Fn(usize{v: v < 3}) -> u32))]
pub fn outer<F: Fn(usize) -> u32>(f: F) -> u32 { let d: &dyn MyFn = &f; d(9) }
pub fn bad_outer() -> u32 { outer(|x: usize| { let a = [0u32; 3]; a[x] }) }
// a mutable dyn FnMut
pub fn dfm(f: &mut dyn FnMut(usize) -> u32) -> u32 { f(9) }
pub fn bad_mutdynfn() -> u32 { dfm(&mut |x: usize| { let a = [0u32; 3]; a[x] }) }
pub fn bad_mutdynfn2() -> u32 { let mut c = |x: usize| { let a = [0u32; 3]; a[x] }; let d: &mut dyn FnMut(usize) -> u32 = &mut c; d(9) }
// fmt::Write as a trait object: the text is changed
pub fn put(w: &mut dyn core::fmt::Write) { let _ = w.write_str("xyz"); }
pub fn bad_fmt() -> usize { let a = [0u8; 3]; let mut s = String::from("ab"); put(&mut s); a[s.as_bytes().len()] as usize }
impl<'a> core::fmt::Write for Sink<'a> { fn write_str(&mut self, _s: &str) -> core::fmt::Result { *self.0 = 100; Ok(()) } }
pub struct Sink<'a>(&'a mut usize);
// iterator as a trait object
pub fn eat(i: &mut dyn Iterator<Item = &u8>) { let _ = i.next(); }
pub fn bad_iter_dyn(v: &[u8]) -> usize { let a = [0u8; 3]; let mut it = [1u8, 2].iter(); eat(&mut it); match it.next() { Some(_) => { it.next().unwrap(); 0 } None => 0 } }
pub fn bad_iter_dyn0() -> usize { let v = [1u8]; let mut it = v.iter(); eat(&mut it); *it.next().unwrap() as usize }
pub fn bad_extend_deq() -> usize { let mut v: Vec<u8> = Vec::new(); v.extend(0..=usize::MAX as u8); 0 }
