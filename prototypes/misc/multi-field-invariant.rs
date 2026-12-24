#![allow(unused)]
extern crate flux_core;
#[flux::refined_by(len: int, cap: int)]
#[flux::invariant(len <= cap)]
pub struct Buf {
    #[flux::field(usize[len])] len: usize,
    #[flux::field(usize[cap])] cap: usize,
}
impl Buf {
    // (1) weak &mut, no branch
    pub fn grow1(&mut self) { self.len = 1; self.cap = 2; }
    // (1b) weak, order that temporarily breaks: cap first lowered
    pub fn reset(&mut self) { self.cap = 0; self.len = 0; }
    pub fn reset_bad(&mut self) { self.cap = 0; }
    // (2) weak &mut with a branch
    pub fn grow2(&mut self, n: usize) {
        if n < 1000 && self.cap < 1000 { self.len = self.len + n; self.cap = self.cap + n; }
    }
    // (3) strong reference
    #[flux::sig(fn(self: &strg Buf[@b], n: usize) ensures self: Buf)]
    pub fn grow3(&mut self, n: usize) {
        if n < 1000 && self.cap < 1000 { self.len = self.len + n; self.cap = self.cap + n; }
    }
    // (4) whole-struct assignment
    pub fn grow4(&mut self, n: usize) {
        if n < 1000 && self.cap < 1000 { *self = Buf { len: self.len + n, cap: self.cap + n }; }
    }
}
// unrefined-index style: invariant via field refinement only
pub struct Buf2 {
    len: usize,
    #[flux::field(usize{v: v > 0})] cap: usize,
}
impl Buf2 {
    pub fn set(&mut self, c: usize) { if c > 0 { self.cap = c; } self.len = 3; }
}
