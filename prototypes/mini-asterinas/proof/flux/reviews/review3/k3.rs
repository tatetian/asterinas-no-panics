#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
// closures called through other forms
pub fn id<F>(f: F) -> F { f }
pub fn bad_refcall() -> u8 { let a = [0u8; 3]; let f = |x: usize| a[x]; (&f)(9) }
pub fn bad_refref() -> u8 { let a = [0u8; 3]; let f = |x: usize| a[x]; (&&f)(9) }
pub fn bad_boxcall() -> u8 { let a = [0u8; 3]; let f = Box::new(move |x: usize| a[x]); f(9) }
pub fn bad_idcall() -> u8 { let a = [0u8; 3]; id(|x: usize| a[x])(9) }
pub fn bad_tupcall() -> u8 { let a = [0u8; 3]; let t = (|x: usize| a[x], 1); (t.0)(9) }
pub fn bad_optcall() -> u8 { let a = [0u8; 3]; let t = Some(|x: usize| a[x]); match t { Some(f) => f(9), None => 0 } }
pub fn bad_nested() -> u8 { let a = [0u8; 3]; let f = |x: usize| a[x]; let g = |y: usize| f(y + 7); g(2) }
pub fn bad_method() -> u8 { let a = [0u8; 3]; let f = |x: usize| a[x]; CallIt::call_it(&f) }
pub trait CallIt { fn call_it(&self) -> u8; }
impl<F: Fn(usize) -> u8> CallIt for F { //@ no_panic_if(F::no_panic())
 fn call_it(&self) -> u8 { self(9) } }
pub struct St<F> { f: F }
impl<F> St<F> { pub fn new(f: F) -> St<F> { St { f } } }
impl<F: Fn(usize) -> u8> St<F> { 
 #[cfg_attr(flux, no_panic_if(F::no_panic()))]
 #[cfg_attr(flux, sig(fn(&Self) -> u8))]
 pub fn go(&self) -> u8 { (self.f)(9) } }
pub fn bad_st() -> u8 { let a = [0u8; 3]; St::new(|x: usize| a[x]).go() }
pub fn bad_arr() -> u8 { let a = [0u8; 3]; let t = [|x: usize| a[x]]; t[0](9) }
pub fn bad_vecf() -> u8 { let mut t = Vec::new(); t.push(|x: usize| { let a = [0u8; 3]; a[x] }); if t.len() > 0 { t[0](9) } else { 0 } }
