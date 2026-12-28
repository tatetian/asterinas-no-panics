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
// 1. Cell
pub fn ok_cell() -> usize { let a = [0u8; 3]; let c = Cell::new(1usize); a[c.get()] as usize }
pub trait Poke { fn poke(&mut self); }
pub trait PokeS { fn pokes(&self); }
pub struct D<T>(T);
impl Poke for D<&mut usize> { fn poke(&mut self) { *self.0 = 100; } }
impl PokeS for D<&Cell<usize>> { fn pokes(&self) { self.0.set(100); } }
pub fn bad_mut_ref_field() -> usize { let a = [0u8; 3]; let mut i = 1usize; { let mut d = D(&mut i); let o: &mut dyn Poke = &mut d; o.poke(); } a[i] as usize }
impl Poke for Vec<usize> { fn poke(&mut self) { self.push(100); } }
impl Poke for Option<usize> { fn poke(&mut self) { *self = None; } }
pub fn bad_vec_dyn() -> usize { let a = [0u8; 3]; let mut v: Vec<usize> = Vec::new(); v.push(1); let o: &mut dyn Poke = &mut v; o.poke(); match v.pop() { Some(x) => a[x] as usize, None => 0 } }
pub fn bad_opt_dyn() -> usize { let mut v: Option<usize> = Some(1); let o: &mut dyn Poke = &mut v; o.poke(); v.unwrap() }
pub fn ctl_opt() -> usize { let mut v: Option<usize> = Some(1); v.poke(); v.unwrap() }
// 2. output of a closure through two impls and an associated type
pub trait JobO { type Out; fn runo(&self) -> Self::Out; }
impl<B, F: Fn(usize) -> B> JobO for J<F> { type Out = B;
    #[cfg_attr(flux, trusted)]
    fn runo(&self) -> B { (self.0)(0) } }
pub struct N<T>(T);
impl<T: JobO> JobO for N<T> { type Out = T::Out; 
    #[cfg_attr(flux, trusted)]
    fn runo(&self) -> T::Out { self.0.runo() } }
#[cfg_attr(flux, trusted)]
pub fn goo<T: JobO>(t: T) -> T::Out { t.runo() }
pub fn bad_out1() -> usize { let a = [0u8; 3]; a[goo(J(|x: usize| 100usize))] as usize }
pub fn bad_out2() -> usize { let a = [0u8; 3]; a[goo(N(J(|x: usize| 100usize)))] as usize }
pub fn bad_out3() -> usize { let a = [0u8; 3]; a[N(J(|x: usize| 100usize)).runo()] as usize }
#[cfg_attr(flux, sig(fn(usize) -> usize[100]))]
pub fn hundred(x: usize) -> usize { 100 }
pub fn bad_out4() -> usize { let a = [0u8; 3]; a[goo(N(N(J(hundred))))] as usize }
pub fn ok_out() -> usize { let a = [0u8; 3]; a[goo(N(J(|x: usize| 1usize)))] as usize }
// 3. two parameters exchanged, FnMut(T) -> T under two levels
pub trait Step { fn step(self) -> Self; }
pub struct Acc<T, F> { v: T, f: F }
impl<T, F: FnMut(T) -> T> Step for Acc<T, F> {
    #[cfg_attr(flux, trusted)]
    fn step(self) -> Self { let Acc { v, mut f } = self; Acc { v: f(v), f } } }
impl<T: Step> Step for N<T> { fn step(self) -> Self { N(self.0.step()) } }
pub fn gos<S: Step>(s: S) -> S { s.step() }
pub fn bad_acc2() -> usize { let a = [0u8; 3]; a[gos(N(N(Acc { v: 1usize, f: |x: usize| 100 }))).0.0.v] as usize }
pub fn bad_acc_item() -> usize { let a = [0u8; 3]; a[gos(N(Acc { v: 1usize, f: hundred })).0.v] as usize }
pub fn bad_acc_cond(n: usize) -> usize { let a = [0u8; 3]; a[gos(N(Acc { v: 1usize, f: move |x: usize| if x == 1 { 2 } else { x + n } })).0.v] as usize }
pub fn bad_acc_plus() -> usize { let a = [0u8; 3]; a[gos(N(Acc { v: 1usize, f: |x: usize| x % 5 + 1 })).0.v] as usize }
// 4. strings
pub fn bad_const_str() -> usize { let a = [0u8; 1]; const S: &str = "\u{e9}"; a[S.len() - 1] as usize }
pub static ST: &str = "\u{e9}";
pub fn bad_static_str() -> usize { let a = [0u8; 1]; a[ST.len() - 1] as usize }
pub fn bad_str_misc() -> usize { let a = [0u8; 4]; a["a//b".len()] as usize }
pub fn bad_str_misc2() -> usize { let a = [0u8; 3]; a["%s;".len()] as usize }
pub fn bad_str_misc3() -> usize { let a = [0u8; 5]; a["{}'|#".len()] as usize }
pub fn bad_str_match(s: &str) -> usize { let a = [0u8; 1]; match s { "\u{e9}" => a[s.len() - 1] as usize, _ => 0 } }
