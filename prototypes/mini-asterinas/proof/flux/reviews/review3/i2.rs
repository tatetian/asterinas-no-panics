#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
pub struct S<T: 'static>(PhantomData<T>);
pub trait Wrap { type Out; }
impl<T: 'static> Wrap for S<T> { type Out = u8; }
pub trait Mt<X> { fn go(self, x: X) -> X; }
impl<T> Mt<T> for S<T> { fn go(self, mut y: T) -> T { if let Some(r) = (&mut y as &mut dyn Any).downcast_mut::<usize>() { *r = 99; } y } }
pub fn bad_trait_impl() -> u8 { let a = [0u8; 3]; a[S(PhantomData).go(1usize)] }
impl<T> S<T> { pub fn inh(&self, mut y: T) -> T { if let Some(r) = (&mut y as &mut dyn Any).downcast_mut::<usize>() { *r = 99; } y } }
pub fn bad_inherent() -> u8 { let a = [0u8; 3]; let s = S(PhantomData); a[s.inh(1usize)] }
pub fn bad_ret<T>(y: T) -> (T, Option<&'static T>) { let mut y = y; if let Some(r) = (&mut y as &mut dyn Any).downcast_mut::<usize>() { *r = 99; } (y, None) }
pub fn bad_ret_use() -> u8 { let a = [0u8; 3]; a[bad_ret(1usize).0] }
pub fn arrf<T>(_c: [Option<&'static T>; 0], mut y: T) -> T { if let Some(r) = (&mut y as &mut dyn Any).downcast_mut::<usize>() { *r = 99; } y }
pub fn bad_arr() -> u8 { let a = [0u8; 3]; a[arrf([], 1usize)] }
pub trait HT { type T; }
impl<U: 'static> HT for S<U> { type T = S<U>; }
pub struct Hold<X: HT>(PhantomData<X::T>);
pub fn dynf<T>(_c: Option<Box<dyn Fn(T)>>, mut y: T) -> T where T: Sized { let _ = &mut y; y }
pub fn ctl_zz() -> u8 { let a = [0u8; 3]; a[dynf(None, 9usize)] }
