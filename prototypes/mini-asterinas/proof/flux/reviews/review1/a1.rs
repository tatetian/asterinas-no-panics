#![allow(unconditional_panic, unused)]
// Type parameter of an impl that is fixed only by an ignored Fn clause.
use std::marker::PhantomData;
pub fn first<I: Iterator>(mut i: I) -> Option<I::Item> { i.next() }
pub struct Gen<B, F> { f: F, last: Option<B> }
impl<B, F: FnMut() -> B> Iterator for Gen<B, F> { type Item = B; fn next(&mut self) -> Option<B> { Some((self.f)()) } }
pub fn bad_gen(s: usize) -> usize {
    let a = [0u8; 3];
    let g = Gen { f: || 100usize, last: None };
    match first(g) { Some(v) => a[v] as usize, None => 0 }
}
pub struct Gen2<B, F> { f: F, p: PhantomData<B> }
impl<B, F: FnMut() -> B> Iterator for Gen2<B, F> { type Item = B; fn next(&mut self) -> Option<B> { Some((self.f)()) } }
pub fn bad_gen2(s: usize) -> usize {
    let a = [0u8; 3];
    let g = Gen2 { f: || 100usize, p: PhantomData };
    match first(g) { Some(v) => a[v] as usize, None => 0 }
}
pub fn bad_gen_some(s: usize) -> usize {
    let a = [0u8; 3];
    let g = Gen { f: || 100usize, last: Some(1) };
    match first(g) { Some(v) => a[v] as usize, None => 0 }
}
pub fn control() -> usize {
    let a = [0u8; 3];
    let v: usize = 100;
    a[v] as usize
}
