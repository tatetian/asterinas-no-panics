#![allow(unconditional_panic, unused)]
// dyn types: subtyping compares only the names of the traits.
pub trait Src<T> { fn get(&self) -> T; }
pub struct K(usize);
impl Src<usize> for K { fn get(&self) -> usize { self.0 } }
pub fn take<T>(x: &dyn Src<T>) -> T { x.get() }
pub fn bad_dyn_arg(k: &K) -> usize {
    let a = [0u8; 3];
    let d: &dyn Src<usize> = k;
    a[take(d)] as usize
}
