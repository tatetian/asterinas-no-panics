#![allow(unconditional_panic, unused)]
pub trait Src<T> { fn get(&self) -> T; }
pub trait Tr { type Out; fn out(&self) -> Self::Out; }
pub struct Obj<'a, T>(&'a dyn Src<T>);
impl<'a, T> Tr for Obj<'a, T> { type Out = T; fn out(&self) -> T { self.0.get() } }
pub fn go<X: Tr>(x: &X) -> X::Out { x.out() }
pub fn bad_dyn_field(k: &dyn Src<usize>) -> usize {
    let a = [0u8; 3];
    a[go(&Obj(k))] as usize
}
