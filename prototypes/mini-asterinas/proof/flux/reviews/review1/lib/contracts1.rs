#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
use alloc::{vec::Vec, string::String};
pub fn ok_collect(n: usize) -> usize {
    let v: Vec<usize> = (0..n).map(|i| i % 7).collect();
    if n > 0 { v[n - 1] } else { 0 }
}
pub fn bad_collect(n: usize) -> usize {
    let v: Vec<usize> = (0..n).map(|i| i % 7).collect();
    v[n]
}
pub fn bad_capacity() -> usize { let v: Vec<usize> = (0..usize::MAX).map(|i| i).collect(); v[5] }
pub fn bad_with_capacity(n: usize) -> usize { let v: Vec<usize> = Vec::with_capacity(n); v.len() }
pub fn bad_accent() -> usize { let a = [0u8; 2]; a["é".len()] as usize }
pub fn bad_escape() -> usize { "\\x2f".rsplit_once('/').unwrap().0.len() }
pub fn ok_slash() -> usize { "a/b".rsplit_once('/').unwrap().0.len() }
pub fn bad_slash() -> usize { "ab".rsplit_once('/').unwrap().0.len() }
