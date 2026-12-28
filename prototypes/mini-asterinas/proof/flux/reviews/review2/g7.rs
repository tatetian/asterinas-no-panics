#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn ctl_oob() -> usize { let a = [0u8; 3]; let i = 7usize; a[i] as usize }
#[cfg_attr(flux, sig(fn(x: usize{x < 3}) -> usize))]
pub fn pre(x: usize) -> usize { let a = [0u8; 3]; a[x] as usize }
// 1. a trait object forgets the refinements of the arguments, also behind &mut and Cell
pub trait Poke { fn poke(&mut self); }
pub struct D<T>(T);
impl Poke for D<usize> { fn poke(&mut self) { self.0 = 100; } }
pub fn poke_dyn(d: &mut dyn Poke) { d.poke() }
pub fn poke_gen<P: Poke>(d: &mut P) { d.poke() }
pub fn bad_mut_dyn_data() -> usize { let a = [0u8; 3]; let mut d = D(1usize); poke_dyn(&mut d); a[d.0] as usize }
pub fn bad_mut_dyn_data2(d: &mut D<usize>) -> usize { let a = [0u8; 3]; d.0 = 1; poke_dyn(d); a[d.0] as usize }
pub fn bad_mut_dyn_usize() -> usize { let a = [0u8; 3]; let mut d = 1usize; poke_dyn(&mut d); a[d] as usize }
impl Poke for usize { fn poke(&mut self) { *self = 100; } }
pub fn ctl_gen() -> usize { let a = [0u8; 3]; let mut d = D(1usize); poke_gen(&mut d); a[d.0] as usize }
pub fn ctl_direct() -> usize { let a = [0u8; 3]; let mut d = D(1usize); d.poke(); a[d.0] as usize }
pub trait PokeS { fn pokes(&self); }
impl PokeS for D<Cell<usize>> { fn pokes(&self) { self.0.set(100); } }
impl PokeS for Cell<usize> { fn pokes(&self) { self.set(100); } }
pub fn pokes_dyn(d: &dyn PokeS) { d.pokes() }
pub fn bad_cell_dyn() -> usize { let a = [0u8; 3]; let c = Cell::new(1usize); pokes_dyn(&c); a[c.get()] as usize }
pub fn bad_cell_dyn2() -> usize { let a = [0u8; 3]; let c = D(Cell::new(1usize)); pokes_dyn(&c); a[c.0.get()] as usize }
pub fn bad_cell_any() -> usize { let a = [0u8; 3]; let c = Cell::new(1usize); if let Some(k) = (&c as &dyn Any).downcast_ref::<Cell<usize>>() { k.set(100); } a[c.get()] as usize }
pub fn bad_mut_any() -> usize { let a = [0u8; 3]; let mut c = 1usize; if let Some(k) = (&mut c as &mut dyn Any).downcast_mut::<usize>() { *k = 100; } a[c] as usize }
pub fn ctl_cell() -> usize { let a = [0u8; 3]; let c = Cell::new(1usize); c.pokes(); a[c.get()] as usize }
// 2. a pointer with a precondition inside a struct that becomes an object
pub trait Job { fn run(&self) -> usize; }
pub struct J<F>(F);
impl Job for J<fn(usize) -> usize> { fn run(&self) -> usize { (self.0)(9) } }
pub fn djob(f: &dyn Job) -> usize { f.run() }
pub fn bad_dynjob_ptr() -> usize { let p: fn(usize)->usize = pre; let j = J(p); djob(&j) }
pub fn bad_dynjob_ptr2() -> usize { djob(&J(pre as fn(usize) -> usize)) }
pub fn go<T: Job>(t: T) -> usize { t.run() }
pub fn bad_go_ptr() -> usize { go(J(pre as fn(usize) -> usize)) }
pub fn ctl_ptr_direct() -> usize { J(pre as fn(usize) -> usize).run() }
// 3. closures with captured state behind dyn FnMut
pub fn call_dm(f: &mut dyn FnMut()) { f() }
pub fn bad_captured() -> usize { let a = [0u8; 3]; let mut i = 1usize; { let mut c = || { i = 100; }; call_dm(&mut c); } a[i] as usize }
pub fn call_gm<F: FnMut()>(mut f: F) { f() }
pub fn ctl_captured() -> usize { let a = [0u8; 3]; let mut i = 1usize; { let mut c = || { i = 100; }; c(); } a[i] as usize }
