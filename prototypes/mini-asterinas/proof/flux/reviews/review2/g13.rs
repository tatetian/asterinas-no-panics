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
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
#[cfg_attr(flux, sig(fn(x: usize{x < 3}) -> usize))]
pub fn pre(x: usize) -> usize { let a = [0u8; 3]; a[x] as usize }
pub trait Mk { type O;
    fn mk(self) -> Self::O; }
pub struct M<T>(T);
impl<T> Mk for M<T> { type O = T; fn mk(self) -> T { self.0 } }
#[cfg_attr(flux, trusted)]
pub fn viao<I: Mk>(i: I) -> usize where I::O: Job { i.mk().run() }
pub fn bad_proj_clo() -> usize { viao(M(J(|x: usize| { let a = [0u8; 3]; a[x] as usize }))) }
pub fn bad_proj_item() -> usize { viao(M(J(pre))) }
#[cfg_attr(flux, trusted)]
pub fn iter_run<I: IntoIterator>(i: I) -> usize where I::Item: Job { let mut n = 0; for j in i { n = j.run(); } n }
pub fn bad_iter_clo() -> usize { iter_run(Some(J(|x: usize| { let a = [0u8; 3]; a[x] as usize }))) }
pub fn bad_iter_item() -> usize { iter_run(Some(J(pre))) }
// a closure inside a closure given to a library adapter
pub fn bad_inner() -> usize { Some(9usize).map(|n| Some(n).map(|x| { let a = [0u8; 3]; a[x] as usize }).unwrap()).unwrap() }
pub fn bad_captured_job() -> usize { let j = J(|x: usize| { let a = [0u8; 3]; a[x] as usize }); Some(0usize).map(move |_| go(j)).unwrap() }
// impl Trait in argument position, caller's where clause
pub fn argpos(j: impl Job) -> usize { trust(&j) }
#[cfg_attr(flux, trusted)]
pub fn trust<T: Job>(j: &T) -> usize { j.run() }
pub fn bad_argpos() -> usize { argpos(J(|x: usize| { let a = [0u8; 3]; a[x] as usize })) }
pub fn fwd<T: Job>(j: T) -> usize { argpos(j) }
pub fn bad_fwd() -> usize { fwd(J(|x: usize| { let a = [0u8; 3]; a[x] as usize })) }
// trait with a parameter that is the callable
pub trait With<F> { fn with(&self, f: F) -> usize; }
impl<F: Fn(usize) -> usize> With<F> for u8 {
    #[cfg_attr(flux, trusted)]
    fn with(&self, f: F) -> usize { f(9) } }
#[cfg_attr(flux, trusted)]
pub fn gow<F, W: With<F>>(w: W, f: F) -> usize { w.with(f) }
pub fn bad_with() -> usize { gow(1u8, |x: usize| { let a = [0u8; 3]; a[x] as usize }) }
pub fn bad_with_direct() -> usize { 1u8.with(|x: usize| { let a = [0u8; 3]; a[x] as usize }) }
