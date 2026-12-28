#![feature(min_specialization)]
#![allow(unconditional_panic, unused)]
trait Conv { fn conv(self) -> Self; }
impl<T> Conv for T { default fn conv(self) -> Self { self } }
impl Conv for usize { fn conv(self) -> Self { 99 } }
pub trait Get { fn get(self) -> Self; }
pub struct W<T>(T);
impl<T> Get for W<T> { fn get(self) -> Self { W(self.0.conv()) } }
pub fn call<G: Get>(g: G) -> G { g.get() }
pub fn bad_spec() -> usize { let a = [0u8; 3]; a[call(W(1usize)).0] as usize }
pub fn plain<T>(x: T) -> T { x.conv() }
pub fn bad_plain() -> usize { let a = [0u8; 3]; a[plain(1usize)] as usize }
