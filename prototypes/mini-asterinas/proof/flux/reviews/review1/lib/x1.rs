#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
use alloc::{vec::Vec, string::String, boxed::Box};
// 1. trait object: the argument of the trait is not compared
pub trait Src<T> { #[cfg_attr(flux, flux::no_panic)] fn get(&self) -> T; }
pub struct K(usize);
impl Src<usize> for K { fn get(&self) -> usize { self.0 } }
pub fn take<T>(x: &dyn Src<T>) -> T { x.get() }
pub fn bad_dyn_arg(k: &K) -> usize { let a = [0u8; 3]; let d: &dyn Src<usize> = k; a[take(d)] as usize }
// 2. own iterator around a closure
pub struct MyIt<F> { n: usize, f: F }
#[cfg_attr(flux, flux::assoc(fn next_ok() -> bool { F::no_panic() }))]
impl<F: FnMut(usize) -> usize> Iterator for MyIt<F> {
    type Item = usize;
    #[cfg_attr(flux, flux::no_panic_if(F::no_panic()), flux::sig(fn(&mut Self) -> Option<usize>))]
    fn next(&mut self) -> Option<usize> { if self.n == 0 { None } else { self.n -= 1; Some((self.f)(self.n)) } }
}
pub fn bad_count() -> usize { let a = [0u8; 3]; MyIt { n: 10, f: |x: usize| a[x] as usize }.count() }
// 3. ref to closure, opaque closure
pub fn bad_map_ref(x: usize) -> usize { let a = [0u8; 3]; let f = |x: usize| x % 50 + 100; match Some(x).map(&f) { Some(v) => a[v] as usize, None => 0 } }
pub fn mk() -> impl Fn(usize) -> usize { |x| { let a = [0u8; 3]; a[x] as usize } }
pub fn bad_opaque_call() -> usize { mk()(5) }
pub fn mk2() -> impl Fn(usize) -> usize { |x| x % 50 + 100 }
pub fn bad_opaque_map(x: usize) -> usize { let a = [0u8; 3]; match Some(x).map(mk2()) { Some(v) => a[v] as usize, None => 0 } }
// 4. closure turned into a function pointer
pub fn hr(f: fn(usize) -> usize) -> usize { 0 }
pub fn bad_ptr_body() -> usize { hr(|x| { let a = [0u8; 3]; a[x] as usize }) }
pub fn call_ptr(f: fn(usize) -> usize) -> usize { f(7) }

// 5. a panicking library function called through a pointer
pub fn thru(f: fn(Option<usize>) -> usize) -> usize { f(None) }
pub fn bad_unwrap_ptr() -> usize { thru(Option::unwrap) }
pub fn ctl_unwrap() -> usize { let n: Option<usize> = None; n.unwrap() }
pub fn bad_fnptr_run() -> usize { call_ptr(|x| { let a = [0u8; 3]; a[x] as usize }) }
