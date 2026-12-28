#![allow(unconditional_panic, unused)]
// Eq through &mut content: the unknown of an ignored bound, without a library type
pub trait Tr { fn id(&self) {} }
pub struct W<T>(T);
impl<T> Tr for W<T> {}
// Fn* bound next to a parametric one: the output is fixed by the clause
pub struct Two<A, B>(A, B);
impl<A, B> Tr for Two<A, B> {}
pub fn both<I: Tr, F: Fn(I) -> I>(i: I, f: F) -> I { f(i) }
pub fn bad_both() -> usize { let a = [0u8; 3]; a[both(W(1usize), |w: W<usize>| W(w.0 + 100)).0] as usize }
pub fn bad_both_arg() -> usize { let a = [0u8; 3]; both(W(100usize), |w: W<usize>| { let z = [0u8; 3]; let _ = z[w.0]; w }).0 }
