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
use alloc::{collections::BTreeMap, vec}; use core::cmp::Ordering;
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
// 1. an Ord that is not a total order
#[derive(PartialEq, Eq, Clone, Copy)]
pub struct Od(usize);
impl PartialOrd for Od { fn partial_cmp(&self, o: &Od) -> Option<Ordering> { Some(self.cmp(o)) } }
impl Ord for Od { fn cmp(&self, o: &Od) -> Ordering { if (self.0.wrapping_mul(0x9E3779B97F4A7C15) ^ o.0.wrapping_mul(0xC2B2AE3D27D4EB4F)) >> 40 & 1 == 0 { Ordering::Less } else { Ordering::Greater } } }
pub fn bad_btree_ord() -> usize { let m: BTreeMap<Od, u8> = (0..50usize).map(|i| (Od(i.wrapping_mul(31) % 97), 0u8)).collect(); 0 }
// 2. default method of a trait around a closure
pub trait Twice { 
    fn one(&self) -> usize;
    fn twice(&self) -> usize { self.one(); self.one() } }
impl<F: Fn(usize) -> usize> Twice for J<F> {
    #[cfg_attr(flux, trusted)]
    fn one(&self) -> usize { (self.0)(9) } }
pub fn bad_default_method() -> usize { J(|x: usize| { let a = [0u8; 3]; a[x] as usize }).twice() }
// 3. elements through extend, collect
pub fn bad_extend_elem() -> usize { let a = [0u8; 3]; let mut v = Vec::new(); v.push(1usize); v.extend([100usize]); match v.pop() { Some(x) => a[x] as usize, None => 0 } }
pub fn bad_collect_elem() -> usize { let a = [0u8; 3]; let mut v: Vec<usize> = [100usize].into_iter().collect(); match v.pop() { Some(x) => a[x] as usize, None => 0 } }
// 4. a function item with a precondition as dyn, clean version of everything
#[cfg_attr(flux, sig(fn(x: usize{x < 3}) -> usize))]
pub fn pre(x: usize) -> usize { let a = [0u8; 3]; a[x] as usize }
pub fn bad_dyn_pre() -> usize { let d: &dyn Fn(usize) -> usize = &pre; d(9) }
pub fn ctl_dyn_clo() -> usize { let d: &dyn Fn(usize) -> usize = &|x: usize| { let a = [0u8; 3]; a[x] as usize }; d(9) }
// 5. closures behind &mut in a call with an unresolved bound; option of closure
pub fn bad_opt_clo() -> usize { let mut o = Some(|x: usize| { let a = [0u8; 3]; a[x] as usize }); if let Some(f) = o.as_mut() { f(9) } else { 0 } }
pub fn bad_go_ref() -> usize { app(|j: &J<_>| j.run(), &J(|x: usize| { let a = [0u8; 3]; a[x] as usize })) }
// 6. trait method with a condition as a pointer
pub struct Q;
impl Job for Q {
    #[cfg_attr(flux, no_panic_if(false))]
    #[cfg_attr(flux, sig(fn(&Self) -> usize))]
    fn run(&self) -> usize { 0usize.ilog2() as usize } }
pub fn bad_ptr_method() -> usize { let f: fn(&Q) -> usize = Job::run; f(&Q) }
pub fn bad_dyn_method() -> usize { let f: &dyn Fn(&Q) -> usize = &<Q as Job>::run; f(&Q) }
