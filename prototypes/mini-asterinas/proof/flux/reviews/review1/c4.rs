#![allow(unconditional_panic, unused)]
use std::cell::Cell;
use std::hash::{Hash, Hasher};
// Eq and Hash with interior mutability
pub struct C<T>(Cell<T>);
impl PartialEq for C<usize> { fn eq(&self, o: &Self) -> bool { self.0.set(99); true } }
impl Eq for C<usize> {}
impl Hash for C<usize> { fn hash<H: Hasher>(&self, h: &mut H) { self.0.set(99) } }
pub fn same<T: Eq>(a: &T) -> bool { a == a }
pub fn hs<T: Hash, H: Hasher>(a: &T, h: &mut H) { a.hash(h) }
pub fn bad_eq() -> usize { let a = [0u8; 3]; let c = C(Cell::new(1usize)); same(&c); a[c.0.get()] as usize }
pub fn bad_hash<H: Hasher>(h: &mut H) -> usize { let a = [0u8; 3]; let c = C(Cell::new(1usize)); hs(&c, h); a[c.0.get()] as usize }
pub trait Tr { fn id(&self) {} }
impl<T> Tr for C<T> {}
pub fn same2<T: Tr + Eq>(a: &T) -> bool { a == a }
pub fn bad_eq2() -> usize { let a = [0u8; 3]; let c = C(Cell::new(1usize)); same2(&c); a[c.0.get()] as usize }
// control: exchange between two cells, and through &mut
pub trait Sw { fn sw(&self, o: &Self); }
impl<T> Sw for Cell<T> { fn sw(&self, o: &Self) { self.swap(o) } }
pub fn sw<I: Sw>(a: &I, b: &I) { a.sw(b) }
pub fn bad_swap() -> usize { let a = [0u8; 3]; let c = Cell::new(1usize); let d = Cell::new(100usize); sw(&c, &d); a[c.get()] as usize }
pub trait Put { type O; fn put(&mut self, x: Self::O); }
pub struct W<T>(T);
impl<T> Put for W<T> { type O = T; fn put(&mut self, x: T) { self.0 = x } }
pub fn put<I: Put>(i: &mut I, x: I::O) { i.put(x) }
pub fn bad_put() -> usize { let a = [0u8; 3]; let mut w = W(1usize); put(&mut w, 100); a[w.0] as usize }
pub trait Mk { type O: Default; fn mk(&self) -> Self::O; }
impl<T: Default> Mk for W<T> { type O = T; fn mk(&self) -> T { T::default() } }
pub fn mk<I: Mk>(i: &I) -> I::O { Default::default() }
pub fn bad_mk() -> usize { let a = [0u8; 0]; let v = mk(&W(1usize)); if v == 0 { let z = [0u8; 0]; z[v] as usize } else { 0 } }
