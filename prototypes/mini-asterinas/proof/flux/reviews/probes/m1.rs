#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
pub trait Poke { fn poke(&mut self); }
pub struct D<T>(T);
impl Poke for D<&mut usize> { fn poke(&mut self) { *self.0 = 100; } }
pub fn bad_mut_ref_field() -> usize { let a = [0u8; 3]; let mut i = 1usize; { let mut d = D(&mut i); let o: &mut dyn Poke = &mut d; o.poke(); } a[i] as usize }
pub fn bad_direct() -> usize { let a = [0u8; 3]; let mut i = 1usize; { let mut d = D(&mut i); d.poke(); } a[i] as usize }
pub struct C<F>(pub F);
impl<F: Fn(usize) -> usize + Clone> Clone for C<F> {
    fn clone(&self) -> Self { let _ = (self.0)(9); C(self.0.clone()) } }
pub fn dup<T: Clone>(t: &T) -> usize { let _ = t.clone(); 0 }
pub fn bad_clone_closure() -> usize { let c = C(|x: usize| { let a = [0u8; 3]; a[x] as usize }); let g = move || { let _ = &c; 0usize }; dup(&g) }
