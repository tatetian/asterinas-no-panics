#![allow(unconditional_panic, unused)]
pub fn bx<T>(x: Box<dyn Iterator<Item = T>>) -> Option<T> { let mut x = x; x.next() }
pub fn bad_box_iter(x: Box<dyn Iterator<Item = usize>>) -> usize { let a = [0u8; 3]; match bx(x) { Some(v) => a[v] as usize, None => 0 } }
pub struct H<'a, T> { it: &'a mut dyn Iterator<Item = T> }
impl<'a, T> H<'a, T> { pub fn n(&mut self) -> Option<T> { self.it.next() } }
pub fn bad_field(x: &mut dyn Iterator<Item = usize>) -> usize { let a = [0u8; 3]; let mut h = H { it: x }; match h.n() { Some(v) => a[v] as usize, None => 0 } }
pub fn first<I: Iterator>(mut i: I) -> Option<I::Item> { i.next() }
pub fn cb<T>(f: &dyn Fn(usize) -> T) -> T { f(1) }
pub fn bad_cb(f: &dyn Fn(usize) -> usize) -> usize { let a = [0u8; 3]; a[cb(f)] as usize }
