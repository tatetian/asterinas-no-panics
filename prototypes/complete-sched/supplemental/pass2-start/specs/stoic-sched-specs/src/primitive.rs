use flux_attrs::*;
// Rust library/core/src/convert/num.rs: infallible widening cast.
#[extern_spec(core::convert)]
impl From<u8> for usize {
    #[no_panic]
    #[sig(fn(u8[@v]) -> usize[v])]
    fn from(value: u8) -> Self;
}
// Rust library/core/src/convert/num.rs: infallible widening cast.
#[extern_spec(core::convert)]
impl From<u32> for u64 {
    #[no_panic]
    #[sig(fn(u32[@v]) -> u64[v])]
    fn from(value: u32) -> Self;
}
// Rust library/core/src/convert/num.rs: bool converts to 0 or 1.
#[extern_spec(core::convert)]
impl From<bool> for usize {
    #[no_panic]
    #[sig(fn(bool[@b]) -> usize[if b { 1 } else { 0 }])]
    fn from(value: bool) -> Self;
}
// Rust library/core/src/convert/num.rs: bool converts to 0 or 1.
#[extern_spec(core::convert)]
impl From<bool> for u32 {
    #[no_panic]
    #[sig(fn(bool[@b]) -> u32[if b { 1 } else { 0 }])]
    fn from(value: bool) -> Self;
}

// Rust library/core/src/mem/mod.rs: swap exchanges two valid referenced values without Drop.
#[extern_spec(core::mem)]
#[no_panic]
#[sig(fn(x: &strg T[@a], y: &strg T[@b]) ensures x: T[b], y: T[a])]
fn swap<T>(x: &mut T, y: &mut T);

#[extern_spec(core::cmp)]
impl Ord for u64 {
    // Rust library/core/src/cmp.rs: primitive maximum compares and selects two u64 values.
    #[no_panic]
    #[sig(fn(a: u64, b: u64) -> u64[if a > b { a } else { b }])]
    fn max(self, other: u64) -> u64;
    // Rust library/core/src/cmp.rs: primitive minimum compares and selects two u64 values.
    #[no_panic]
    #[sig(fn(a: u64, b: u64) -> u64[if a < b { a } else { b }])]
    fn min(self, other: u64) -> u64;
}

#[extern_spec]
impl usize {
    // Rust library/core/src/num/uint_macros.rs: ilog2 panics exactly on zero.
    #[no_panic]
    #[sig(fn(usize{n: n > 0}) -> u32{n: n < 64})]
    fn ilog2(self) -> u32;
}

#[extern_spec(core::convert)]
impl From<u64> for u128 {
    #[no_panic]
    #[sig(fn(u64[@v]) -> u128[v])]
    fn from(value: u64) -> Self;
}
