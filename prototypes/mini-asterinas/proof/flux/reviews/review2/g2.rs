#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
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
pub fn bad_item_clause() -> usize { app(call9, |x: usize| { let a = [0u8; 3]; a[x] as usize }) }
pub fn mkptr<X>(x: X, p: fn(X) -> usize) -> usize { p(x) }
pub fn bad_reify_clause() -> usize { mkptr(|x: usize| { let a = [0u8; 3]; a[x] as usize }, call9) }
pub fn bad_item_trait_clause() -> usize { app(go, J(|x: usize| { let a = [0u8; 3]; a[x] as usize })) }
pub fn bad_method_item() -> usize { app(Job::run, &J(|x: usize| { let a = [0u8; 3]; a[x] as usize })) }
// tuple Clone is built in: the impl behind the element is not looked at
pub struct C<F>(F);
impl<F: Fn(usize) -> usize> Clone for C<F> {
    #[cfg_attr(flux, no_panic)]
    #[cfg_attr(flux, trusted)]
    fn clone(&self) -> Self { let _ = (self.0)(9); panic!() } }
