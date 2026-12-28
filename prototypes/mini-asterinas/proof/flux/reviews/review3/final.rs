#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
use core::ops::Div;
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
type O = Option<usize>;
// O1: a shared reference that hides interior mutability
pub trait Poke { fn poke(&self); }
impl Poke for &Cell<O> { fn poke(&self) { self.set(None) } }
pub fn bad_o1() -> usize { let c = Cell::new(Some(1usize)); { let r = &c; let d: &dyn Poke = &r; d.poke(); } c.into_inner().unwrap() }
// O2: a callable in a field of a constant
pub struct Ops { pub read: fn(usize) -> u8 }
pub const OPS: Ops = Ops { read: |x| { let a = [0u8; 3]; a[x] } };
pub fn bad_o2() -> u8 { (OPS.read)(9) }
// O3: a constant that breaks an invariant or a field type
#[cfg_attr(flux, refined_by(n: int))]
#[cfg_attr(flux, invariant(n < 3))]
pub struct Ix {
 #[field(usize[n])]
 pub n: usize }
impl Ix {
    #[cfg_attr(flux, sig(fn(usize[@n]) -> Ix[n] requires n < 3))]
    pub const fn new(n: usize) -> Ix { Ix { n } } }
pub const NINE: Ix = Ix::new(9);
pub fn bad_o3() -> u8 { let a = [0u8; 3]; let b = NINE; a[b.n] }
#[cfg_attr(flux, refined_by())]
pub struct Rf {
 #[field(usize{v: v < 3})]
 pub n: usize }
pub const RF: Rf = Rf { n: 9 };
pub fn bad_o3b() -> u8 { let a = [0u8; 3]; let b = RF; a[b.n] }
// O4: drop glue has no effect check
pub struct E(usize);
impl Drop for E {
    #[cfg_attr(flux, no_panic_if(false))]
    #[cfg_attr(flux, sig(fn(&mut Self)))]
    fn drop(&mut self) { let _ = self.0.ilog2(); } }
pub fn bad_o4() -> usize { let _d = E(0); 0 }
pub struct G<F: Fn(usize) -> u32>(F);
impl<F: Fn(usize) -> u32> Drop for G<F> {
    #[cfg_attr(flux, no_panic_if(F::no_panic()))]
    #[cfg_attr(flux, sig(fn(&mut Self)))]
    fn drop(&mut self) { let _ = (self.0)(0); } }
pub fn bad_o4b() -> usize { let _d = G(usize::ilog2); 0 }
// O5: the Fn clause of an impl method is not compared with that of the trait
pub trait With {
    #[cfg_attr(flux, no_panic_if(F::no_panic()))]
    #[cfg_attr(flux, sig(fn(&Self, F) -> u8 where F: FnOnce(usize{v: v < 3}) -> u8))]
    fn with<F: FnOnce(usize) -> u8>(&self, f: F) -> u8; }
pub struct X;
impl With for X {
    #[cfg_attr(flux, no_panic_if(F::no_panic()))]
    #[cfg_attr(flux, sig(fn(&Self, F) -> u8 where F: FnOnce(usize) -> u8))]
    fn with<F: FnOnce(usize) -> u8>(&self, f: F) -> u8 { f(9) } }
pub fn gn<T: With>(t: &T) -> u8 { t.with(|x| { let a = [0u8; 3]; a[x] }) }
pub fn bad_o5() -> u8 { gn(&X) }
// O6: 'static through an associated type
pub trait Proj { type Out; }
pub struct W<T>(T);
impl<T: 'static> Proj for W<T> { type Out = &'static T; }
pub fn forge<T>(_c: Option<<W<T> as Proj>::Out>, mut y: T) -> T { if let Some(r) = (&mut y as &mut dyn Any).downcast_mut::<usize>() { *r = 99; } y }
pub fn bad_o6() -> u8 { let a = [0u8; 3]; a[forge(None, 1usize)] }
// O7: a trait method as a value, whose impl has a precondition
#[cfg_attr(flux, no_panic_if(H::no_panic()))]
#[cfg_attr(flux, sig(fn(H, X, Y) -> R))]
pub fn app2<X, Y, R, H: Fn(X, Y) -> R>(g: H, x: X, y: Y) -> R { g(x, y) }
pub fn bad_o7() -> u64 { app2(Div::div, &1u64, 0u64) }
// O8: a full vector of zero-sized items
pub fn bad_o8() -> usize { let mut v = alloc::vec![(); usize::MAX]; v.push(()); 0 }
