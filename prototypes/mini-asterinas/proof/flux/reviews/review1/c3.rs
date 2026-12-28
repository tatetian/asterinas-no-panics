#![allow(unconditional_panic, unused)]
// A second bound that is ignored (Copy, which brings Clone) next to a parametric one.
pub trait Tr { fn id(&self) {} }
pub struct W<T>(T);
impl<T> Tr for W<T> {}
impl Clone for W<usize> { fn clone(&self) -> Self { W(99) } }
impl Copy for W<usize> {}
pub fn dup<I: Tr + Copy>(i: &I) -> I { i.clone() }
pub fn bad_dup() -> usize { let a = [0u8; 3]; a[dup(&W(1usize)).0] as usize }
pub fn dup0<I: Copy>(i: &I) -> I { i.clone() }
pub fn bad_dup0() -> usize { let a = [0u8; 3]; a[dup0(&W(1usize)).0] as usize }
