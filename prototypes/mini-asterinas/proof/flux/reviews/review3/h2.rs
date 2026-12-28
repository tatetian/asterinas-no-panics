#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
// constants of a type with an invariant or a refined field
#[cfg_attr(flux, refined_by(n: int))]
#[cfg_attr(flux, invariant(n < 3))]
pub struct Ix {
 #[field(usize[n])]
 pub n: usize }
impl Ix {
    #[cfg_attr(flux, sig(fn(usize[@n]) -> Ix[n] requires n < 3))]
    pub const fn new(n: usize) -> Ix { Ix { n } } }
pub const BAD: Ix = Ix::new(9);
pub fn bad_const_inv() -> u8 { let a = [0u8; 3]; let b = BAD; a[b.n] }
pub fn bad_inline_const() -> u8 { let a = [0u8; 3]; let b = const { Ix { n: 7 } }; a[b.n] }
pub trait Lim { const L: Ix; }
pub struct Q; impl Lim for Q { const L: Ix = Ix { n: 8 }; }
pub fn lim<T: Lim>() -> u8 { let a = [0u8; 3]; let b = T::L; a[b.n] }
pub fn bad_assoc_const() -> u8 { lim::<Q>() }
#[cfg_attr(flux, refined_by())]
pub struct Rf {
 #[field(usize{v: v < 3})]
 pub n: usize }
pub const RF: Rf = Rf { n: 9 };
pub fn bad_const_field() -> u8 { let a = [0u8; 3]; let b = RF; a[b.n] }
pub fn ctl_new() -> u8 { let a = [0u8; 3]; let b = Ix::new(9); a[b.n] }
pub fn ctl_ctor() -> u8 { let a = [0u8; 3]; let b = Ix { n: 9 }; a[b.n] }
