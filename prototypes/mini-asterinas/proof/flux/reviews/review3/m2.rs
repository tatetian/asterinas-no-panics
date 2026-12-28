#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
// generic associated types, Pin, RefCell-like own type, wrapped callables
use core::pin::Pin;
type O = Option<usize>;
pub trait Lend { type It<'a> where Self: 'a; fn lend<'a>(&'a mut self) -> Self::It<'a>; }
pub struct Lo<T>(T);
impl Lend for Lo<O> { type It<'a> = &'a mut O; fn lend<'a>(&'a mut self) -> &'a mut O { self.0 = None; &mut self.0 } }
pub fn run<L: Lend>(l: &mut L) { let _ = l.lend(); }
pub fn bad_gat() -> usize { let mut l = Lo(Some(1usize)); run(&mut l); l.0.unwrap() }
impl<T> Lend for (T,) { type It<'a> = &'a mut T where T: 'a; fn lend<'a>(&'a mut self) -> &'a mut T { &mut self.0 } }
pub fn first<'a, L: Lend<It<'a> = &'a mut O> + 'a>(l: &'a mut L) { *l.lend() = None; }
pub fn bad_gat2() -> usize { let mut l = (Some(1usize),); first(&mut l); l.0.unwrap() }
pub fn bad_pin() -> usize { let mut v = Some(1usize); { let mut p = Pin::new(&mut v); p.set(None); } v.unwrap() }
pub trait Clear { fn clear(&mut self); }
impl Clear for O { fn clear(&mut self) { *self = None; } }
pub fn bad_pin2() -> usize { let mut v = Some(1usize); { let p = Pin::new(&mut v); let r: &mut O = Pin::into_inner(p); *r = None; } v.unwrap() }
pub fn bad_pindyn() -> usize { let mut v = Some(1usize); { let p = Pin::new(&mut v); let q: Pin<&mut dyn Clear> = p; let _ = q; } v.unwrap() }
pub trait Src { type Out; fn out(&self) -> Self::Out; }
impl<T> Src for Lo<T> where T: Copy { type Out = T; fn out(&self) -> T { self.0 } }
pub struct Lz; impl Src for Lz { type Out = O; fn out(&self) -> O { None } }
pub fn go<S: Src>(s: S) -> S::Out { s.out() }
pub fn bad_src() -> usize { go(Lz).unwrap() }
pub trait Chain { type N: Src<Out = Self::V>; type V; fn n(&self) -> Self::N; }
impl Chain for Lz { type N = Lz; type V = O; fn n(&self) -> Lz { Lz } }
pub fn chn<C: Chain>(c: C) -> C::V { c.n().out() }
pub fn bad_chain() -> usize { chn(Lz).unwrap() }
pub trait Conv<U> { fn conv(self) -> U; }
impl<T> Conv<T> for Lo<T> { fn conv(self) -> T { self.0 } }
impl Conv<O> for Lz { fn conv(self) -> O { None } }
pub fn cv<U, C: Conv<U>>(c: C) -> U { c.conv() }
pub fn bad_conv() -> usize { cv::<O, _>(Lz).unwrap() }
