#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
pub trait Poke { fn poke(&mut self); }
pub struct D<T>(T);
impl Poke for D<&mut usize> { fn poke(&mut self) { *self.0 = 100; } }
pub fn v1() -> usize { let a = [0u8; 3]; let mut i = 1usize; { let mut d = D(&mut i); let o: &mut dyn Poke = &mut d; o.poke(); } a[i] as usize }
pub fn v2() -> usize { let a = [0u8; 3]; let mut i = 1usize; { let mut d = D(&mut i); let o: &mut dyn Poke = &mut d; } a[i] as usize }
pub fn v3() -> usize { let a = [0u8; 3]; let mut i = 1usize; { let r = &mut i; let mut d = D(r); let o: &mut dyn Poke = &mut d; o.poke(); } a[i] as usize }
pub fn gener<T>(t: &mut T) {}
pub fn v4() -> usize { let a = [0u8; 3]; let mut i = 1usize; { let mut d = D(&mut i); gener(&mut d); } a[i] as usize }
pub fn v5() -> usize { let a = [0u8; 3]; let mut i = 1usize; { let mut d = D(&mut i); let o: &mut dyn Poke = &mut d; o.poke(); let _ = a[*d.0]; } 0 }
