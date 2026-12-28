#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
// where clauses of a trait method against those of the impl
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
pub fn bad_impl_clause() -> u8 { gn(&X) }
pub fn ctl_direct_clause() -> u8 { X.with(|x| { let a = [0u8; 3]; a[x] }) }
pub trait Wo {
    #[cfg_attr(flux, no_panic_if(F::no_panic()))]
    #[cfg_attr(flux, sig(fn(&Self, F) -> u8 where F: FnOnce(usize) -> usize))]
    fn wo<F: FnOnce(usize) -> usize>(&self, f: F) -> u8; }
impl Wo for X {
    #[cfg_attr(flux, no_panic_if(F::no_panic()))]
    #[cfg_attr(flux, sig(fn(&Self, F) -> u8 where F: FnOnce(usize) -> usize{v: v < 3}))]
    fn wo<F: FnOnce(usize) -> usize>(&self, f: F) -> u8 { let a = [0u8; 3]; a[f(1)] } }
pub fn gw<T: Wo>(t: &T) -> u8 { t.wo(|_x| 9) }
pub fn bad_impl_clause_out() -> u8 { gw(&X) }
pub fn ctl_direct_clause_out() -> u8 { X.wo(|_x| 9) }
