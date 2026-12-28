#![allow(unconditional_panic, unused)]
use std::any::Any;
pub trait Get { fn get(self) -> Self; }
pub fn call<G: Get>(g: G) -> G { g.get() }
impl<T> Get for &'static T { fn get(self) -> Self {
    let n: &'static usize = &99; match (n as &'static dyn Any).downcast_ref::<T>() { Some(x) => x, None => self } } }
pub fn bad_any_ref() -> usize { let a = [0u8; 3]; let r: &'static usize = &1; a[*call(r)] as usize }
pub fn plain<T>(x: &'static T) -> &'static T {
    let n: &'static usize = &99; match (n as &'static dyn Any).downcast_ref::<T>() { Some(y) => y, None => x } }
pub fn bad_plain() -> usize { let a = [0u8; 3]; let r: &'static usize = &1; a[*plain(r)] as usize }
