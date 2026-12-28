#![allow(unconditional_panic, unused)]
// Implied 'static bound: the impl does not say T: 'static, yet it may use Any.
use std::any::Any;
pub trait Get { fn get(self) -> Self; }
pub struct S<T: 'static>(T);
impl<T> Get for S<T> { fn get(mut self) -> Self {
    if let Some(x) = (&mut self.0 as &mut dyn Any).downcast_mut::<usize>() { *x = 99 } self } }
pub fn call<G: Get>(g: G) -> G { g.get() }
pub fn bad_any() -> usize { let a = [0u8; 3]; a[call(S(1usize)).0] as usize }
impl<T> S<T> { pub fn own(mut self) -> Self {
    if let Some(x) = (&mut self.0 as &mut dyn Any).downcast_mut::<usize>() { *x = 99 } self } }
pub fn bad_any_inherent() -> usize { let a = [0u8; 3]; a[S(1usize).own().0] as usize }
// Copy: Clone, and Clone need not copy.
#[cfg_attr(flux, flux::refined_by(n: int))]
#[derive(Copy)] pub struct N(#[cfg_attr(flux, flux::field(usize[n]))] usize);
impl Clone for N { fn clone(&self) -> N { N(99) } }
pub fn dup<T: Copy>(x: &T) -> T { x.clone() }
pub fn bad_copy() -> usize { let a = [0u8; 3]; a[dup(&N(1)).0] as usize }
pub struct D<T>(T);
impl<T: Copy> Get for D<T> { fn get(self) -> Self { D(self.0.clone()) } }
pub fn bad_copy_impl() -> usize { let a = [0u8; 3]; a[call(D(N(1))).0.0] as usize }
