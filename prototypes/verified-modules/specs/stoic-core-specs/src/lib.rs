#![no_std]
#![cfg_attr(flux, feature(generic_atomic, atomic_internals))]
extern crate alloc;
#[cfg(flux)]
extern crate flux_core;
#[cfg(flux)]
extern crate flux_alloc;

#[cfg(flux)]
mod specs {
    use flux_attrs::*;
    use core::{array::TryFromSliceError, ffi::{CStr, FromBytesWithNulError}, num::ParseIntError, str::Utf8Error};

    #[extern_spec(core::str)]
    // Rust 2026-11-23 library/core/src/str/converts.rs:89: invalid UTF-8 returns Err.
    #[no_panic]
    #[sig(fn(&[u8]) -> Result<&str, Utf8Error>)]
    fn from_utf8(v: &[u8]) -> Result<&str, Utf8Error>;

    #[extern_spec]
    impl u32 {
        // Rust library/core/src/num/uint_macros.rs: rotate_left uses the rotate intrinsic, any shift allowed.
        #[no_panic]
        #[sig(fn(u32, u32) -> u32)]
        fn rotate_left(self, n: u32) -> u32;
    }

    #[extern_spec]
    impl u32 {

        // Rust 2026-11-23 library/core/src/num/mod.rs:1700: only asserts radix in 2..=36.
        #[no_panic]
        #[sig(fn(&str, u32{r: 2 <= r && r <= 36}) -> Result<u32, ParseIntError>)]
        fn from_str_radix(src: &str, radix: u32) -> Result<u32, ParseIntError>;
    }

    #[extern_spec]
    impl usize {
        // Rust 2026-11-23 library/core/src/num/uint_macros.rs: is_power_of_two uses count_ones == 1.
        #[no_panic]
        #[sig(fn(n: usize) -> bool{b: b => n > 0})]
        fn is_power_of_two(self) -> bool;
    }

    #[extern_spec]
    impl CStr {
        // Rust 2026-11-23 library/core/src/ffi/c_str.rs:359: checks terminator, returns Err.
        #[no_panic]
        #[sig(fn(&[u8]) -> Result<&CStr, FromBytesWithNulError>)]
        fn from_bytes_with_nul(bytes: &[u8]) -> Result<&CStr, FromBytesWithNulError>;
        // Rust 2026-11-23 library/core/src/ffi/c_str.rs:634: delegates to checked from_utf8.
        #[no_panic]
        #[sig(fn(&CStr) -> Result<&str, Utf8Error>)]
        fn to_str(&self) -> Result<&str, Utf8Error>;
    }

    #[extern_spec(core::array)]
    impl<'a, T: Copy + 'a, const N: usize> TryFrom<&'a [T]> for [T; N] {
        // Rust 2026-11-23 library/core/src/array/mod.rs: TryFrom<&[T]> checks length and copies.
        #[no_panic]
        #[sig(fn(&[T][@n]) -> Result<[T; N], TryFromSliceError>[n == N])]
        fn try_from(slice: &'a [T]) -> Result<[T; N], TryFromSliceError>;
    }
}

#[cfg(flux)]
mod atomics {
    use core::sync::atomic::{AtomicU8, AtomicU64, AtomicUsize, Ordering};
    use flux_attrs::*;

    // Rust library/core/src/sync/atomic.rs: Ordering variants are reflected without strengthening them.
    #[extern_spec(core::sync::atomic)]
    #[reflect]
    enum Ordering { Relaxed, Release, Acquire, AcqRel, SeqCst }

    // Source: Rust library/core/src/sync/atomic.rs:384, Atomic<T> stores a primitive in UnsafeCell.
    // Stable bounds, not the current value: all modeled shared stores preserve this interval.
    // This model requires other mutating AtomicU8 APIs to be excluded or specified before use.
    #[extern_spec(core::sync::atomic)]
    #[refined_by(lo: int, hi: int)]
    #[invariant(0 <= lo && lo <= hi && hi <= 255)]
    struct Atomic<T: core::sync::atomic::AtomicPrimitive>;

    #[extern_spec]
    impl AtomicU8 {
        // Rust library/core/src/sync/atomic.rs: atomic_int! new initializes exactly its argument.
        // Sufficient contract specialized to the signal-number domain, not all valid u8 values.
        #[no_panic]
        #[sig(fn(u8{v: v <= 64}) -> AtomicU8[0, 64])]
        fn new(v: u8) -> AtomicU8;
        // Rust library/core/src/sync/atomic.rs: atomic_load rejects Release and AcqRel.
        #[no_panic]
        #[sig(fn(&AtomicU8[@lo, @hi], Ordering{o: o != Ordering::Release && o != Ordering::AcqRel}) -> u8{v: lo <= v && v <= hi})]
        fn load(&self, order: Ordering) -> u8;
        // Rust library/core/src/sync/atomic.rs: atomic_store rejects Acquire and AcqRel.
        #[no_panic]
        #[sig(fn(&AtomicU8[@lo, @hi], u8{v: lo <= v && v <= hi}, Ordering{o: o != Ordering::Acquire && o != Ordering::AcqRel}))]
        fn store(&self, val: u8, order: Ordering);
    }
    macro_rules! atomic_specs {
        ($atom:ident, $int:ident) => {
            #[extern_spec]
            impl $atom {
                // Rust library/core/src/sync/atomic.rs: atomic_int! new initializes an UnsafeCell.
                #[no_panic]
                #[sig(fn($int) -> $atom)]
                fn new(v: $int) -> $atom;
                // Rust library/core/src/sync/atomic.rs: atomic_load rejects Release and AcqRel.
                #[no_panic]
                #[sig(fn(&$atom, Ordering{o: o != Ordering::Release && o != Ordering::AcqRel}) -> $int)]
                fn load(&self, order: Ordering) -> $int;
                // Rust library/core/src/sync/atomic.rs: atomic_store rejects Acquire and AcqRel.
                #[no_panic]
                #[sig(fn(&$atom, $int, Ordering{o: o != Ordering::Acquire && o != Ordering::AcqRel}))]
                fn store(&self, val: $int, order: Ordering);
            }
        };
    }
    atomic_specs!(AtomicU64, u64);
    atomic_specs!(AtomicUsize, usize);
}
