#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
// a trait's default for an associated refinement, seen through dyn / opaque types
#[cfg_attr(flux, assoc(fn ok() -> bool { true }))]
pub trait Jo {
    #[cfg_attr(flux, no_panic_if(Self::ok()))]
    #[cfg_attr(flux, sig(fn(&Self, usize) -> u32))]
    fn run(&self, x: usize) -> u32; }
pub struct A1;
#[cfg_attr(flux, assoc(fn ok() -> bool { false }))]
impl Jo for A1 {
    #[cfg_attr(flux, no_panic_if(false))]
    #[cfg_attr(flux, sig(fn(&Self, usize) -> u32))]
    fn run(&self, x: usize) -> u32 { x.ilog2() } }
pub fn bad_dyn_default() -> u32 { let d: &dyn Jo = &A1; d.run(0) }
pub fn ctl_dyn_default() -> u32 { A1.run(0) }
#[cfg_attr(flux, assoc(fn pre(x: int) -> bool { true }))]
pub trait Pr {
    #[cfg_attr(flux, sig(fn(&Self, x: usize{<Self as Pr>::pre(x)}) -> u8))]
    fn at(&self, x: usize) -> u8; }
#[cfg_attr(flux, assoc(fn pre(x: int) -> bool { x < 3 }))]
impl Pr for A1 {
    #[cfg_attr(flux, sig(fn(&Self, x: usize{x < 3}) -> u8))]
    fn at(&self, x: usize) -> u8 { [0u8; 3][x] } }
pub fn bad_dyn_pre() -> u8 { let d: &dyn Pr = &A1; d.at(9) }
pub fn ctl_dyn_pre() -> u8 { A1.at(9) }
pub fn mk() -> impl Pr { A1 }
pub fn bad_opaque_pre() -> u8 { mk().at(9) }
pub fn mk2() -> impl Jo { A1 }
pub fn bad_opaque_eff() -> u32 { mk2().run(0) }
