#![allow(dead_code)]
#![flux::defs { fn boundary(s: str, n: int) -> bool; }]
extern crate flux_alloc;
extern crate flux_attrs;
extern crate flux_core;
use std::{
    ops::{Index, RangeTo},
    slice::SliceIndex,
};

use flux_attrs::extern_spec;
// ASSUMPTION: boundary(s,n) denotes a valid UTF-8 byte boundary within s.
#[extern_spec]
impl str {
    #[flux::no_panic]
    #[flux::sig(fn(&str[@s], n: usize) -> bool[boundary(s,n)])]
    fn is_char_boundary(&self, index: usize) -> bool;
}
#[extern_spec]
#[flux::assoc(fn in_bounds(r: Self, s: str) -> bool { boundary(s, r.end) })]
impl SliceIndex<str> for RangeTo<usize> {}
#[extern_spec]
#[flux::assoc(fn in_bounds(s: str, i: I) -> bool { <I as SliceIndex<str>>::in_bounds(i,s) })]
impl<I: SliceIndex<str>> Index<I> for str {
    #[flux::no_panic]
    #[flux::sig(fn(&str[@s], i: I{<I as SliceIndex<str>>::in_bounds(i,s)}) -> &I::Output)]
    fn index(&self, index: I) -> &I::Output;
}
pub fn prefix(text: &str, end: usize) -> Option<&str> {
    if !text.is_char_boundary(end) {
        return None;
    }
    Some(&text[..end])
}
#[cfg(counterexample)]
pub fn byte_prefix(text: &str, end: usize) -> Option<&str> {
    if end > text.len() {
        return None;
    }
    Some(&text[..end])
}
