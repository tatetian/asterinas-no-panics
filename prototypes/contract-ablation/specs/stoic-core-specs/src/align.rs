#![cfg_attr(flux, flux::defs {
 fn pow2(a: int) -> bool { a > 0 && bv_and(bv_int_to_bv64(a), bv_sub(bv_int_to_bv64(a), bv_int_to_bv64(1))) == bv_int_to_bv64(0) }
})]
use flux_attrs::*;
use align_ext::AlignExt;
// T-cond. Source: ostd/libs/align_ext/src/lib.rs:51,57; assert power-of-two >=2, checked_add for up only (including release).
#[extern_spec]
impl AlignExt for u8 {
 #[no_panic_if(a >= 2 && pow2(a) && x + a - 1 <= u8::MAX)]
 #[sig(fn(x: u8, a: u8) -> u8)]
 fn align_up(self, align: u8) -> u8;
 #[no_panic_if(a >= 2 && pow2(a))]
 #[sig(fn(x: u8, a: u8) -> u8)]
 fn align_down(self, align: u8) -> u8;
}
// T-cond. Source: ostd/libs/align_ext/src/lib.rs:51,57; assert power-of-two >=2, checked_add for up only (including release).
#[extern_spec]
impl AlignExt for u16 {
 #[no_panic_if(a >= 2 && pow2(a) && x + a - 1 <= u16::MAX)]
 #[sig(fn(x: u16, a: u16) -> u16)]
 fn align_up(self, align: u16) -> u16;
 #[no_panic_if(a >= 2 && pow2(a))]
 #[sig(fn(x: u16, a: u16) -> u16)]
 fn align_down(self, align: u16) -> u16;
}
// T-cond. Source: ostd/libs/align_ext/src/lib.rs:51,57; assert power-of-two >=2, checked_add for up only (including release).
#[extern_spec]
impl AlignExt for u32 {
 #[no_panic_if(a >= 2 && pow2(a) && x + a - 1 <= u32::MAX)]
 #[sig(fn(x: u32, a: u32) -> u32)]
 fn align_up(self, align: u32) -> u32;
 #[no_panic_if(a >= 2 && pow2(a))]
 #[sig(fn(x: u32, a: u32) -> u32)]
 fn align_down(self, align: u32) -> u32;
}
// T-cond. Source: ostd/libs/align_ext/src/lib.rs:51,57; assert power-of-two >=2, checked_add for up only (including release).
#[extern_spec]
impl AlignExt for u64 {
 #[no_panic_if(a >= 2 && pow2(a) && x + a - 1 <= u64::MAX)]
 #[sig(fn(x: u64, a: u64) -> u64)]
 fn align_up(self, align: u64) -> u64;
 #[no_panic_if(a >= 2 && pow2(a))]
 #[sig(fn(x: u64, a: u64) -> u64)]
 fn align_down(self, align: u64) -> u64;
}
// T-cond. Source: ostd/libs/align_ext/src/lib.rs:51,57; assert power-of-two >=2, checked_add for up only (including release).
#[extern_spec]
impl AlignExt for usize {
 #[no_panic_if(a >= 2 && pow2(a) && x + a - 1 <= usize::MAX)]
 #[sig(fn(x: usize, a: usize) -> usize)]
 fn align_up(self, align: usize) -> usize;
 #[no_panic_if(a >= 2 && pow2(a))]
 #[sig(fn(x: usize, a: usize) -> usize)]
 fn align_down(self, align: usize) -> usize;
}
