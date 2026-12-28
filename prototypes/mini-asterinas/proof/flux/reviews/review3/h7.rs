#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
// Drop with a precondition
#[cfg_attr(flux, refined_by(n: int))]
pub struct G {
 #[field(usize[n])]
 pub n: usize }
impl Drop for G {
    #[cfg_attr(flux, sig(fn(&mut G[@n]) requires n < 3))]
    fn drop(&mut self) { let a = [0u8; 3]; let _x = a[self.n]; } }
pub fn bad_drop_pre() -> usize { let _d = G { n: 9 }; 0 }
