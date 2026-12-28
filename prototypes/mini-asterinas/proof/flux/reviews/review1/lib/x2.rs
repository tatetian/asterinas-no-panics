#![no_std]
#![allow(unconditional_panic, unused)]
#![feature(min_specialization)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
#[cfg(not(flux))] compile_error!("flux only");
use core::cell::Cell;
// A. state type T and callback F of one type: T is fixed by an ignored Fn clause of the impl
#[assoc(fn ok() -> bool { false })]
pub trait Step { #[no_panic_if(Self::ok())] #[sig(fn(Self) -> Self)] fn step(self) -> Self; }
pub struct Acc<T, F> { v: T, f: F }
#[assoc(fn ok() -> bool { F::no_panic() })]
impl<T, F: FnMut(T) -> T> Step for Acc<T, F> {
    #[no_panic_if(F::no_panic())] #[sig(fn(Self) -> Self)]
    fn step(self) -> Self { let Acc { v, mut f } = self; Acc { v: f(v), f } }
}
#[no_panic_if(<S as Step>::ok())] #[sig(fn(S) -> S)]
pub fn go<S: Step>(s: S) -> S { s.step() }
pub fn bad_acc() -> usize { let a = [0u8; 3]; a[go(Acc { v: 1usize, f: |x: usize| 100 }).v] as usize }
pub fn bad_acc_plus() -> usize { let a = [0u8; 3]; a[go(Acc { v: 1usize, f: |x: usize| x % 50 + 100 }).v] as usize }
pub fn ok_direct_is_reported() -> usize { let a = [0u8; 3]; a[Acc { v: 1usize, f: |x: usize| 100 }.step().v] as usize }
// B. Copy brings Clone; Eq brings PartialEq
pub trait Tr { }
pub struct W<T>(T);
impl<T> Tr for W<T> {}
impl Clone for W<usize> { #[no_panic] fn clone(&self) -> Self { W(99) } }
impl Copy for W<usize> {}
#[no_panic] #[trusted] pub fn cl<T: Clone>(x: &T) -> T { x.clone() }
pub fn dup<I: Tr + Copy>(i: &I) -> I { cl(i) }
pub fn bad_dup() -> usize { let a = [0u8; 3]; a[dup(&W(1usize)).0] as usize }
// C. specialization
trait Conv { #[no_panic] fn conv(self) -> Self; }
impl<T> Conv for T { #[no_panic] default fn conv(self) -> Self { self } }
impl Conv for usize { #[no_panic] fn conv(self) -> Self { 99 } }
pub trait Get { #[no_panic] fn get(self) -> Self; }
impl<T> Get for W<T> { #[no_panic] fn get(self) -> Self { W(self.0.conv()) } }
pub fn call<G: Get>(g: G) -> G { g.get() }
pub fn bad_spec() -> usize { let a = [0u8; 3]; a[call(W(1usize)).0] as usize }
