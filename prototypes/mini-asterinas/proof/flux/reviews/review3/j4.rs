#![no_std]
#![allow(unconditional_panic, unused)]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] use flux_attrs::*;
use core::{any::Any, marker::PhantomData, cell::Cell};
use alloc::{vec::Vec, string::String, boxed::Box};
pub fn ctl_oob(i: usize) -> usize { let a = [0u8; 3]; a[i] as usize }
// arithmetic that panics in a release build, slices, patterns
pub fn dv(a: i32, b: i32) -> i32 { if b != 0 { a / b } else { 0 } }
pub fn bad_min_div() -> i32 { dv(i32::MIN, -1) }
pub fn rm(a: i32, b: i32) -> i32 { if b != 0 { a % b } else { 0 } }
pub fn bad_min_rem() -> i32 { rm(i32::MIN, -1) }
pub fn bad_div_assign() -> usize { let mut x = 5usize; let z = [0usize; 1]; x /= z[0]; x }
pub fn bad_rem_ref() -> usize { let z = [0usize; 1]; let r = &z[0]; 5 % r }
pub fn bad_shl() -> usize { let a = [0u8; 3]; let s = 65u32; a[1usize << s] as usize }
pub fn bad_wrap() -> u8 { let a = [0u8; 3]; let x = usize::MAX; let y = x + 5; a[y] }
pub fn bad_cast() -> u8 { let a = [0u8; 3]; let x = 259u32; a[x as u8 as usize] }
pub fn bad_neg_cast() -> u8 { let a = [0u8; 3]; let x = -1i32; a[x as usize] }
pub fn bad_const_sub() -> u8 { let a = [0u8; 3]; let x = 0usize; a[x - 1] }
pub fn bad_pow() -> usize { 5usize.rem_euclid(0) }
pub fn bad_midx() -> u8 { let a = [[0u8; 3]; 2]; let i = 1; a[i][i + 2] }
pub fn bad_char() -> u32 { char::from_digit(1, 99).map(|c| c as u32).unwrap_or(0) }
pub fn bad_slice_str() -> usize { let s = "héllo"; s[0..2].len() }
pub fn bad_split() -> usize { let v = [1u8, 2]; v.chunks(0).count() }
pub fn bad_step() -> usize { (0..5usize).step_by(0).count() }
pub fn bad_copy() -> usize { let mut a = [0u8; 3]; let b = [0u8; 2]; a[..].copy_from_slice(&b); 0 }
pub fn bad_swap() -> usize { let mut a = [0u8; 3]; a.swap(0, 7); 0 }
pub fn bad_rotate() -> usize { let mut a = [0u8; 3]; a.rotate_left(7); 0 }
pub fn bad_i64() -> i64 { let v = [i64::MIN, -1]; let (a, b) = (v[0], v[1]); if b != 0 { a / b } else { 0 } }
