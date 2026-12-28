#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
// implied 'static through projections and other routes
pub trait Proj { type Out; }
pub struct W<T>(T);
impl<T: 'static> Proj for W<T> { type Out = &'static T; }
pub fn forge<T>(_c: Option<<W<T> as Proj>::Out>, mut y: T) -> T { if let Some(r) = (&mut y as &mut dyn Any).downcast_mut::<usize>() { *r = 99; } y }
pub fn bad_proj() -> u8 { let a = [0u8; 3]; a[forge(None, 1usize)] }
pub fn ctl_any<T: 'static>(mut y: T) -> T { if let Some(r) = (&mut y as &mut dyn Any).downcast_mut::<usize>() { *r = 99; } y }
pub fn ctl_bad() -> u8 { let a = [0u8; 3]; a[ctl_any(1usize)] }
