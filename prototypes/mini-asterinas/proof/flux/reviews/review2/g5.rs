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
// A
pub struct C<F>(F);
impl<F: Fn(usize) -> usize + Copy> Clone for C<F> {
    #[cfg_attr(flux, no_panic_if(F::no_panic()))]
    #[cfg_attr(flux, sig(fn(&Self) -> Self))]
    fn clone(&self) -> Self { let _ = (self.0)(9); C(self.0) } }
pub fn bad_clone_closure() -> usize { let c = C(|x: usize| { let a = [0u8; 3]; a[x] as usize }); let g = move || { let _ = &c; 0usize }; let s = Some(g); let _ = s.clone(); 0 }
pub fn bad_clone_tuple() -> usize { let s = Some((C(|x: usize| { let a = [0u8; 3]; a[x] as usize }), 1u8)); let _ = s.clone(); 0 }
pub fn ctl_clone() -> usize { let s = Some(C(|x: usize| { let a = [0u8; 3]; a[x] as usize })); let _ = s.clone(); 0 }
// B. fn items with a precondition where the implementation is not found
static ONE: usize = 1;
#[cfg_attr(flux, sig(fn(x: usize{x < 3}) -> &usize))]
pub fn pref(x: usize) -> &'static usize { let a = [0u8; 3]; let _ = a[x]; &ONE }
pub fn bad_copied_item() -> usize { (0usize..9).map(pref).copied().count() }
pub fn ctl_map_item() -> usize { (0usize..9).map(pref).count() }
pub fn bad_copied_clo() -> usize { (0usize..9).map(|x| { let a = [0u8; 3]; let _ = a[x]; &ONE }).copied().count() }
// C. collect with a large item
pub fn bad_big_item() -> usize { let v: Vec<[u8; 1048576]> = (0..140737488355328usize).map(|_| [0u8; 1048576]).collect(); v.len() }
// D. hidden callables
#[cfg_attr(flux, assoc(fn ok() -> bool { false }))]
pub trait Mk { type F;
    #[cfg_attr(flux, no_panic)]
    fn mk(self) -> Self::F; }
pub struct M<G>(G);
impl<G> Mk for M<G> { type F = G; fn mk(self) -> G { self.0 } }
#[cfg_attr(flux, trusted)]
#[cfg_attr(flux, no_panic)]
pub fn gomk<M: Mk>(m: M) -> usize where M::F: Fn(usize) -> usize { (m.mk())(9) }
pub fn bad_assoc_ty() -> usize { gomk(M(|x: usize| { let a = [0u8; 3]; a[x] as usize })) }
// E. constructor with a trait bound, used by Drop
pub struct DT<T: Job>(T);
#[cfg_attr(flux, no_panic)]
#[cfg_attr(flux, trusted)]
pub fn trust_run<T: Job>(t: &T) -> usize { t.run() }
impl<T: Job> Drop for DT<T> { fn drop(&mut self) { let _ = trust_run(&self.0); } }
pub fn bad_ctor_trait() -> usize { let _d = DT(J(|x: usize| { let a = [0u8; 3]; a[x] as usize })); 0 }
// F. callback mutates T
pub trait Step { fn step(&mut self); }
pub struct Acc<T, F> { v: T, f: F }
impl<T, F: FnMut(&mut T)> Step for Acc<T, F> {
    #[cfg_attr(flux, trusted)]
    #[cfg_attr(flux, no_panic)]
    fn step(&mut self) { (self.f)(&mut self.v) } }
pub fn dostep<S: Step>(s: &mut S) { s.step() }
pub fn steps<S: Step>(mut s: S) -> S { s.step(); s }
pub fn bad_mutcb() -> usize { let a = [0u8; 3]; let mut s = Acc { v: 1usize, f: |x: &mut usize| { *x = 100; } }; dostep(&mut s); a[s.v] as usize }
pub fn bad_mutcb2() -> usize { let a = [0u8; 3]; a[steps(Acc { v: 1usize, f: |x: &mut usize| { *x = 100; } }).v] as usize }
// G. trait object field that makes T
pub struct B<'a, T> { v: T, f: &'a dyn Fn(T) -> T }
pub trait St { fn st(self) -> Self; }
impl<'a, T> St for B<'a, T> { fn st(self) -> Self { let B { v, f } = self; B { v: f(v), f } } }
pub fn gost<S: St>(s: S) -> S { s.st() }
pub fn bad_dynfield() -> usize { let a = [0u8; 3]; let f = |_: usize| 100usize; let d: &dyn Fn(usize) -> usize = &f; a[gost(B { v: 1usize, f: d }).v] as usize }
pub struct BP<T> { v: T, f: fn(T) -> T }
impl<T> St for BP<T> { fn st(self) -> Self { let BP { v, f } = self; BP { v: f(v), f } } }
pub fn bad_ptrfield() -> usize { let a = [0u8; 3]; a[gost(BP { v: 1usize, f: |_| 100 }).v] as usize }
