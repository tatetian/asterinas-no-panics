#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
#[cfg_attr(flux, no_panic_if(F::no_panic()))]
#[cfg_attr(flux, sig(fn(F) -> usize))]
pub fn call9<F: Fn(usize) -> usize>(f: F) -> usize { f(9) }
#[cfg_attr(flux, no_panic_if(G::no_panic()))]
#[cfg_attr(flux, sig(fn(G, X) -> R))]
pub fn app<X, R, G: Fn(X) -> R>(g: G, x: X) -> R { g(x) }
#[cfg_attr(flux, assoc(fn ok() -> bool { false }))]
pub trait Job {
    #[cfg_attr(flux, no_panic_if(Self::ok()))]
    #[cfg_attr(flux, sig(fn(&Self) -> usize))]
    fn run(&self) -> usize; }
pub struct J<F>(F);
#[cfg_attr(flux, assoc(fn ok() -> bool { F::no_panic() }))]
impl<F: Fn(usize) -> usize> Job for J<F> {
    #[cfg_attr(flux, no_panic_if(F::no_panic()))]
    #[cfg_attr(flux, sig(fn(&Self) -> usize))]
    fn run(&self) -> usize { (self.0)(9) } }
#[cfg_attr(flux, no_panic_if(<T as Job>::ok()))]
#[cfg_attr(flux, sig(fn(T) -> usize))]
pub fn go<T: Job>(t: T) -> usize { t.run() }
#[cfg_attr(flux, sig(fn(x: usize{x < 3}) -> usize))]
pub fn pre(x: usize) -> usize { let a = [0u8; 3]; a[x] as usize }
// 1. a function that says it may panic
#[cfg_attr(flux, no_panic_if(false))]
#[cfg_attr(flux, sig(fn(usize) -> u32))]
pub fn may(x: usize) -> u32 { x.ilog2() }
pub fn bad_declared_may() -> u32 { may(0) }
pub struct Q;
impl Job for Q {
    #[cfg_attr(flux, no_panic_if(false))]
    #[cfg_attr(flux, sig(fn(&Self) -> usize))]
    fn run(&self) -> usize { 0usize.ilog2() as usize } }
pub fn bad_trait_may() -> usize { go(Q) }
pub fn bad_trait_may_direct() -> usize { Q.run() }
// 2. nested wrappers beyond the depth limit, with a function item
pub struct N<T>(T);
#[cfg_attr(flux, assoc(fn ok() -> bool { <T as Job>::ok() }))]
impl<T: Job> Job for N<T> {
    #[cfg_attr(flux, no_panic_if(<T as Job>::ok()))]
    #[cfg_attr(flux, sig(fn(&Self) -> usize))]
    fn run(&self) -> usize { self.0.run() } }
pub fn bad_depth_item() -> usize { go(N(N(N(N(N(N(N(N(N(N(J(pre)))))))))))) }
pub fn ctl_depth_item() -> usize { go(N(N(N(J(pre))))) }
pub fn ctl_depth_clo() -> usize { go(N(N(N(N(N(N(N(N(N(N(J(|x: usize| { let a = [0u8; 3]; a[x] as usize })))))))))))) }
// 3. the caller's own parameter
#[cfg_attr(flux, no_panic_if(F::no_panic()))]
#[cfg_attr(flux, sig(fn(F) -> usize where F: Fn(usize{v: v < 3}) -> usize))]
pub fn outer<F: Fn(usize) -> usize>(f: F) -> usize { go(J(f)) }
pub fn bad_param() -> usize { outer(|x: usize| { let a = [0u8; 3]; a[x] as usize }) }
#[cfg_attr(flux, no_panic_if(F::no_panic()))]
#[cfg_attr(flux, sig(fn(F) -> usize where F: Fn(usize{v: v < 3}) -> usize))]
pub fn outer2<F: Fn(usize) -> usize>(f: F) -> usize { djob(&J(f)) }
pub fn bad_param2() -> usize { outer2(|x: usize| { let a = [0u8; 3]; a[x] as usize }) }
pub fn djob(f: &dyn Job) -> usize { f.run() }
#[cfg_attr(flux, no_panic_if(F::no_panic()))]
#[cfg_attr(flux, sig(fn(F) -> usize where F: Fn(usize{v: v < 3}) -> usize))]
pub fn outer3<F: Fn(usize) -> usize>(f: F) -> usize { let d: &dyn Fn(usize) -> usize = &f; d(9) }
pub fn bad_param3() -> usize { outer3(|x: usize| { let a = [0u8; 3]; a[x] as usize }) }
// 4. closures as arguments of closures
pub fn bad_clo_arg() -> usize { Some(|x: usize| { let a = [0u8; 3]; a[x] as usize }).map(|g| g(9)).unwrap() }
pub fn bad_clo_arg2() -> usize { let h = |g: &dyn Fn(usize) -> usize| g(9); h(&|x: usize| { let a = [0u8; 3]; a[x] as usize }) }
pub fn bad_clo_ret() -> usize { let mk = || |x: usize| { let a = [0u8; 3]; a[x] as usize }; let g = mk(); g(9) }
pub fn bad_clo_ret2() -> usize { let mk = |n: usize| move |x: usize| { let a = [0u8; 3]; a[x + n] as usize }; let g = mk(1); g(2) }
pub fn bad_clo_go() -> usize { let c = |g| call9(g); c(|x: usize| { let a = [0u8; 3]; a[x] as usize }) }
// 5. union / MaybeUninit / other containers
pub fn bad_vec_of_clo() -> usize { let mut v = Vec::new(); v.push(|x: usize| { let a = [0u8; 3]; a[x] as usize }); match v.pop() { Some(f) => f(9), None => 0 } }
pub fn bad_vec_of_job() -> usize { let mut v = Vec::new(); v.push(J(|x: usize| { let a = [0u8; 3]; a[x] as usize })); let mut n = 0; for j in v.iter() { n = go(J(|y: usize| j.run())); } n }
// 6. operators, Deref, Index, Debug, PartialEq, Ord, Hash
use core::{ops::{Add, Deref, Index}, fmt};
impl<F: Fn(usize) -> usize> Add<usize> for J<F> { type Output = usize;
    #[cfg_attr(flux, trusted)]
    fn add(self, o: usize) -> usize { (self.0)(o) } }
pub fn bad_add() -> usize { J(|x: usize| { let a = [0u8; 3]; a[x] as usize }) + 9 }
impl<F: Fn(usize) -> usize> Deref for J<F> { type Target = F;
    #[cfg_attr(flux, trusted)]
    fn deref(&self) -> &F { let _ = (self.0)(9); &self.0 } }
pub fn bad_deref() -> usize { let j = J(|x: usize| { let a = [0u8; 3]; a[x] as usize }); let _f = &*j; 0 }
impl<F: Fn(usize) -> usize> fmt::Display for J<F> {
    #[cfg_attr(flux, trusted)]
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result { let _ = (self.0)(9); Ok(()) } }
pub fn bad_display() -> usize { let s = alloc::format!("{}", J(|x: usize| { let a = [0u8; 3]; a[x] as usize })); 0 }
impl<F: Fn(usize) -> usize> PartialEq for J<F> {
    #[cfg_attr(flux, trusted)]
    fn eq(&self, o: &Self) -> bool { (self.0)(9) == 0 } }
pub fn bad_eq() -> usize { let j = J(|x: usize| { let a = [0u8; 3]; a[x] as usize }); if &j == &j { 1 } else { 0 } }
pub fn bad_eq_tuple() -> usize { let j = (J(|x: usize| { let a = [0u8; 3]; a[x] as usize }), 1u8); if j == j { 1 } else { 0 } }
pub fn bad_eq_assert() -> usize { let j = J(|x: usize| { let a = [0u8; 3]; a[x] as usize }); if Some(&j) == Some(&j) { 1 } else { 0 } }
