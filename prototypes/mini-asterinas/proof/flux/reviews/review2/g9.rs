#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
// 1. dyn of a local subtrait of Fn
pub trait MyFn: Fn(usize) -> u32 {}
impl<F: Fn(usize) -> u32> MyFn for F {}
pub fn bad_dyn_sub() -> u32 { let d: &dyn MyFn = &usize::ilog2; d(0) }
pub fn bad_dyn_up() -> u32 { let d: &dyn MyFn = &usize::ilog2; let e: &dyn Fn(usize) -> u32 = d; e(0) }
#[cfg_attr(flux, sig(fn(x: usize{x < 3}) -> u32))]
pub fn pre(x: usize) -> u32 { let a = [0u32; 3]; a[x] }
pub fn bad_dyn_sub_pre() -> u32 { let d: &dyn MyFn = &pre; d(9) }
// 2. generic code over dyn / fn pointers
pub fn apd<T>(f: &dyn Fn(T) -> T, x: T) -> T { f(x) }
pub fn bad_apd() -> usize { let a = [0u8; 3]; a[apd(&|_: usize| 100usize, 1usize)] as usize }
pub fn app<T>(f: fn(T) -> T, x: T) -> T { f(x) }
pub fn hundred(_x: usize) -> usize { 100 }
pub fn bad_app() -> usize { let a = [0u8; 3]; a[app(|_: usize| 100usize, 1usize)] as usize }
pub fn bad_app2() -> usize { let a = [0u8; 3]; a[app(hundred, 1usize)] as usize }
pub trait Src<T> { fn get(&self) -> T; }
pub trait Sub<T>: Src<T> {}
pub struct K(usize);
impl Src<usize> for K { fn get(&self) -> usize { self.0 } }
impl Sub<usize> for K {}
pub fn takes<T>(x: &dyn Sub<T>) -> T { x.get() }
pub fn takev<T>(x: &(dyn Src<T> + Send)) -> Option<T> { Some(x.get()) }
pub fn bad_sub() -> usize { let a = [0u8; 3]; let d: &dyn Sub<usize> = &K(7); a[takes(d)] as usize }
pub fn bad_send() -> usize { let a = [0u8; 3]; let d: &(dyn Src<usize> + Send) = &K(7); match takev(d) { Some(v) => a[v] as usize, None => 0 } }
// 3. Downcast against the folded struct: mutation, then sharing, then capture
#[derive(Clone, Copy)]
#[cfg_attr(flux, flux::refined_by(n: int))]
pub struct S { 
    #[cfg_attr(flux, flux::field(usize[n]))]
    pub n: usize }
#[cfg_attr(flux, flux::refined_by(m: int))]
pub struct T2 { 
    #[cfg_attr(flux, flux::field(S[m]))]
    pub s: S }
#[cfg_attr(flux, sig(fn(&S[@n]) -> usize requires n < 3))]
pub fn useit(s: &S) -> usize { let a = [0u8; 3]; a[s.n] as usize }
pub fn bad_down1() -> usize { let mut s = S { n: 1 }; s.n = 100; let r = &s; let c = || useit(r); let _k = r.n; c() }
pub fn bad_down2() -> usize { let mut t = T2 { s: S { n: 1 } }; t.s.n = 100; let r = &t; let _k = r.s.n; let c = || useit(&r.s); c() }
pub fn bad_down3(b: bool) -> usize { let mut t = T2 { s: S { n: 1 } }; if b { t.s.n = 100; } let r = &t.s; if b { let _ = r.n; } useit(r) }
pub fn bad_down4() -> usize { let mut t = T2 { s: S { n: 1 } }; let m = &mut t; m.s.n = 100; let r = &*m; let _k = r.s.n; let c = || useit(&r.s); c() }
pub fn bad_down5() -> usize { let mut s = S { n: 1 }; let m = &mut s; m.n = 100; let r: &S = &*m; let q = &r; let _k = q.n; let c = || useit(r); c() }
// 4. more implied bounds: a method of an impl for a struct that declares T: 'static
pub struct Reg<T: 'static> { p: PhantomData<T> }
impl<T> Reg<T> { pub fn forge(&self, mut y: T) -> T { if let Some(r) = (&mut y as &mut dyn Any).downcast_mut::<usize>() { *r = 99; } y } }
pub fn bad_reg() -> usize { let a = [0u8; 3]; let g: Reg<usize> = Reg { p: PhantomData }; a[g.forge(1usize)] as usize }
pub fn bad_reg_inferred() -> usize { let a = [0u8; 3]; a[Reg { p: PhantomData }.forge(1usize)] as usize }
pub struct Ctx<T: 'static>(core::marker::PhantomData<fn(T)>);
pub fn seen<T>(c: Option<&Ctx<T>>, mut y: T) -> T { if let Some(r) = (&mut y as &mut dyn Any).downcast_mut::<usize>() { *r = 99; } y }
pub fn bad_seen() -> usize { let a = [0u8; 3]; a[seen(None, 1usize)] as usize }
