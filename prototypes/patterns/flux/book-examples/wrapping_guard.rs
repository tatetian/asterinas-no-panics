// expect: rejected. The addition can wrap, so the guard does not protect the index.
#![crate_type = "lib"]
#![allow(dead_code)]
extern crate flux_core;
extern crate flux_rs;
use flux_rs::attrs::*;

pub fn at(a: usize, v: &[u8]) -> u8 {
    let i = a + 1;
    if i < v.len() { v[i - 1] } else { 0 }
}
