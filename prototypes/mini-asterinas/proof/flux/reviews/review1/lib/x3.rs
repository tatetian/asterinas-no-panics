#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
use alloc::{vec::Vec, string::String};
pub fn bad_ref_iter() -> usize { let a = [0u8; 3]; let f = |x: &usize| a[*x + 9] as usize; let mut n = 0; for v in [1usize, 2].iter().map(&f) { n += v; } n }
pub fn bad_unwrap(k: Option<usize>) -> usize { let f: fn(Option<usize>) -> usize = Option::unwrap; f(k) }
pub fn bad_ptr_noncontract(k: &str) -> usize { let f: fn(&str, usize) -> (&str, &str) = str::split_at; f(k, 9).0.len() }
pub fn ctl_noncontract(k: &str) -> usize { k.split_at(9).0.len() }
pub fn bad_next_multiple(a: usize) -> usize { a.next_multiple_of(0) }
pub fn bad_vec_range(v: Vec<u8>) -> usize { v[1..3].len() }
pub fn bad_vec_len(v: Vec<()>) -> usize { let a = [0u8; 0]; if v.len() > 281474976710656 { a[0] as usize } else { 0 } }
pub fn bad_filter(o: Option<usize>) -> usize { Some(3usize).filter(|x| *x > 5).unwrap() }
pub fn bad_enum_map(n: usize) -> usize { let a = [0u8; 3]; let mut t = 0; for (i, _) in (0..n).map(|x| x % 3).enumerate() { t += a[i] as usize; } t }
pub fn bad_rev(n: usize) -> usize { let mut m = (0..n).map(|x| x % 3); m.next_back(); let v: Vec<usize> = m.collect(); if n > 0 { v[n - 1] } else { 0 } }
