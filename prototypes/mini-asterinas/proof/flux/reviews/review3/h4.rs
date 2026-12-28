#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
// Copy brings Clone; the compiler's Copy of a tuple
pub struct C<F>(F);
impl<F: Fn(usize) -> usize + Copy> Clone for C<F> { //@ no_panic_if(F::no_panic())
 fn clone(&self) -> Self { let _ = (self.0)(9); C(self.0) } }
impl<F: Fn(usize) -> usize + Copy> Copy for C<F> {}
pub fn dup<T: Copy>(t: &T) -> T { t.clone() }
pub fn bad_copy_tuple() -> usize { let _ = dup(&(C(|x: usize| { let a = [0u8; 3]; a[x] as usize }), 1u8)); 0 }
pub fn bad_copy_array() -> usize { let _ = dup(&[C(|x: usize| { let a = [0u8; 3]; a[x] as usize })]); 0 }
pub fn bad_copy_clo() -> usize { let c = C(|x: usize| { let a = [0u8; 3]; a[x] as usize }); let g = move || { let _k = &c; 1usize }; let _ = dup(&g); 0 }
pub fn ctl_copy_plain() -> usize { let _ = dup(&C(|x: usize| { let a = [0u8; 3]; a[x] as usize })); 0 }
