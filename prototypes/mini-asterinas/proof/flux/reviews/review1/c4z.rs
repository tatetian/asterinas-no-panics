#![allow(unconditional_panic, unused)]
use std::cell::Cell;
use std::hash::{Hash, Hasher};
pub struct C<T>(Cell<T>);
impl PartialEq for C<usize> { fn eq(&self, o: &Self) -> bool { self.0.set(99); true } }
impl Eq for C<usize> {}
impl Hash for C<usize> { fn hash<H: Hasher>(&self, h: &mut H) { self.0.set(99) } }
pub fn control_c() -> usize { let a = [0u8; 3]; let c = C(Cell::new(0usize)); a[c.0.get()] as usize }
pub fn same<T: Eq>(a: &T) -> bool { a == a }
pub fn hs<T: Hash, H: Hasher>(a: &T, h: &mut H) { a.hash(h) }
pub fn bad_eq() -> usize { let a = [0u8; 3]; let c = C(Cell::new(0usize)); same(&c); a[c.0.get()] as usize }
pub fn bad_hash<H: Hasher>(h: &mut H) -> usize { let a = [0u8; 3]; let c = C(Cell::new(0usize)); hs(&c, h); a[c.0.get()] as usize }
pub trait Tr { fn id(&self) {} }
impl<T> Tr for C<T> {}
pub fn same2<T: Tr + Eq>(a: &T) -> bool { a == a }
pub fn bad_eq2() -> usize { let a = [0u8; 3]; let c = C(Cell::new(0usize)); same2(&c); a[c.0.get()] as usize }
pub trait Sw { fn sw(&self, o: &Self); }
impl<T> Sw for Cell<T> { fn sw(&self, o: &Self) { self.swap(o) } }
pub fn sw<I: Sw>(a: &I, b: &I) { a.sw(b) }
pub fn bad_swap() -> usize { let a = [0u8; 3]; let c = Cell::new(0usize); let d = Cell::new(100usize); sw(&c, &d); a[c.get()] as usize }
