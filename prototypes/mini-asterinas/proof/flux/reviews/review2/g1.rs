#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn a3(x: usize) -> usize { let a = [0u8; 3]; if x < 3 { a[x] as usize } else { 0 } }
#[cfg_attr(flux, flux::sig(fn(x: usize{x < 3}) -> usize))]
pub fn pre(x: usize) -> usize { let a = [0u8; 3]; a[x] as usize }
// 1. a function item whose own where clause is about the closure
pub fn call9<F: Fn(usize) -> usize>(f: F) -> usize { f(9) }
pub fn app<X, R, G: Fn(X) -> R>(g: G, x: X) -> R { g(x) }
pub fn bad_item_clause() -> usize { app(call9, |x: usize| { let a = [0u8; 3]; a[x] as usize }) }
// 2. a constructor as function; struct with the clause
pub struct D<F: Fn(usize) -> usize>(F);
impl<F: Fn(usize) -> usize> Drop for D<F> { fn drop(&mut self) { let _ = (self.0)(9); } }
pub fn bad_ctor_clause() -> usize { let _d = app(D, |x: usize| { let a = [0u8; 3]; a[x] as usize }); 0 }
// 3. generic function reified to a pointer, the clause is about the closure
pub fn mkptr<X>(x: X, p: fn(X) -> usize) -> usize { p(x) }
pub fn bad_reify_clause() -> usize { mkptr(|x: usize| { let a = [0u8; 3]; a[x] as usize }, call9) }
// 3b. trait clause instead of Fn clause
pub trait Job { fn run(&self) -> usize; }
pub struct J<F>(F);
impl<F: Fn(usize) -> usize> Job for J<F> { fn run(&self) -> usize { (self.0)(9) } }
pub fn go<T: Job>(t: T) -> usize { t.run() }
pub fn bad_item_trait_clause() -> usize { app(go, J(|x: usize| { let a = [0u8; 3]; a[x] as usize })) }
// 3c trait method as function
pub fn bad_method_item() -> usize { app(Job::run, &J(|x: usize| { let a = [0u8; 3]; a[x] as usize })) }
// 4. fn item with a precondition into dyn Fn
pub fn dcall(f: &dyn Fn(usize) -> usize) -> usize { f(9) }
pub fn bad_dyn_pre() -> usize { dcall(&pre) }
pub fn dunw(f: &dyn Fn(Option<usize>) -> usize) -> usize { f(None) }
pub fn bad_dyn_unwrap() -> usize { dunw(&Option::unwrap) }
// 5. J(fn item) as dyn Job
pub fn djob(f: &dyn Job) -> usize { f.run() }
pub fn bad_dynjob_pre() -> usize { djob(&J(pre)) }
pub fn bad_dynjob_ptr() -> usize { let p: fn(usize)->usize = pre; djob(&J(p)) }
// 6. returned opaque fn item
pub fn mk() -> impl Fn(usize) -> usize { pre }
pub fn bad_opaque_pre() -> usize { mk()(9) }
pub fn mkj() -> impl Job { J(pre) }
pub fn bad_opaque_job() -> usize { mkj().run() }
// 7. &mut dyn
pub trait JobM { fn runm(&mut self) -> usize; }
impl<F: FnMut(usize) -> usize> JobM for J<F> { fn runm(&mut self) -> usize { (self.0)(9) } }
pub fn djobm(f: &mut dyn JobM) -> usize { f.runm() }
pub fn bad_mutdyn() -> usize { let mut j = J(|x: usize| { let a = [0u8; 3]; a[x] as usize }); djobm(&mut j) }
pub fn bad_mutdyn2() -> usize { let mut j = J(|x: usize| { let a = [0u8; 3]; a[x] as usize }); let d: &mut dyn JobM = &mut j; d.runm() }
pub fn dfm(f: &mut dyn FnMut(usize)->usize) -> usize { f(9) }
pub fn bad_mutdynfn() -> usize { let mut c = |x: usize| { let a = [0u8; 3]; a[x] as usize }; dfm(&mut c) }
// controls
pub fn ctl_go() -> usize { go(J(|x: usize| { let a = [0u8; 3]; a[x] as usize })) }
pub fn ctl_dyn() -> usize { djob(&J(|x: usize| { let a = [0u8; 3]; a[x] as usize })) }
