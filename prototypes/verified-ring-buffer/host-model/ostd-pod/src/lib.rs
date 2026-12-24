//! Stand-in for `ostd-pod`: the marker trait only.
#![no_std]

/// Plain old data: any bit pattern is a valid value, and the value has no padding.
///
/// # Safety
///
/// The type must be valid for every bit pattern.
pub unsafe trait Pod: Copy + Sized + 'static {}

macro_rules! pod { ($($t:ty),*) => { $(unsafe impl Pod for $t {})* } }
pod!((), u8, u16, u32, u64, i32, usize);
unsafe impl<const N: usize> Pod for [u8; N] {}
