#![no_std]
#![cfg_attr(flux, feature(generic_atomic, atomic_internals, fmt_helpers_for_derive, core_intrinsics, discriminant_kind, sized_hierarchy))]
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
    use core::sync::atomic::{AtomicU8, AtomicU16, AtomicU64, AtomicUsize, Ordering};
    use flux_attrs::*;

    // Rust library/core/src/sync/atomic.rs: Ordering variants are reflected without strengthening them.
    #[extern_spec(core::sync::atomic)]
    #[reflect]
    enum Ordering { Relaxed, Release, Acquire, AcqRel, SeqCst }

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
    atomic_specs!(AtomicU8, u8);
    atomic_specs!(AtomicU16, u16);
    atomic_specs!(AtomicU64, u64);
    atomic_specs!(AtomicUsize, usize);
}

#[cfg(flux)]
mod ipc_integer {
    use flux_attrs::*;
    #[extern_spec(core::convert)]
    impl From<i16> for i32 {
        // Rust library/core/src/convert/num.rs: widening i16 to i32 is lossless, no callbacks.
        #[no_panic]
        #[sig(fn(i16[@v]) -> i32[v])]
        fn from(value: i16) -> i32;
    }
}

#[cfg(flux)]
mod ipc_replacement {
    use flux_attrs::*;
    #[extern_spec(core::mem)]
    // Rust library/core/src/mem/mod.rs: replace moves the old value out and writes the new one, no drop/callback.
    #[no_panic]
    fn replace<T>(dest: &mut T, src: T) -> T;
    #[extern_spec(core::mem)]
    // Rust library/core/src/mem/mod.rs: forget wraps its value in ManuallyDrop and never invokes Drop.
    #[no_panic]
    fn forget<T>(value: T);
}

#[cfg(flux)]
mod completion_formatting {
    use flux_attrs::*;
    use core::fmt::{Formatter, DebugStruct, Arguments, Debug, Result};
    // FMT: all invoked formatters and the sink are panic-free and do not invent errors.
    #[extern_spec]
    impl<'a> Formatter<'a> {
        #[no_panic]
        fn debug_struct_field1_finish<'b>(&'b mut self, names: &str, value1: &dyn Debug) -> Result;
        #[no_panic]
        fn debug_struct_field2_finish<'b>(&'b mut self, names: &str, value1: &dyn Debug, value2: &dyn Debug) -> Result;
        #[no_panic]
        fn debug_struct_field3_finish<'b>(&'b mut self, names: &str, value1: &dyn Debug, value2: &dyn Debug, value3: &dyn Debug) -> Result;
        #[no_panic]
        fn debug_struct_field4_finish<'b>(&'b mut self, names: &str, value1: &dyn Debug, value2: &dyn Debug, value3: &dyn Debug, value4: &dyn Debug) -> Result;
        #[no_panic]
        fn debug_struct_field5_finish<'b>(&'b mut self, names: &str, value1: &dyn Debug, value2: &dyn Debug, value3: &dyn Debug, value4: &dyn Debug, value5: &dyn Debug) -> Result;
        #[no_panic]
        fn debug_struct_fields_finish<'b>(&'b mut self, names: &str, values: &[&dyn Debug]) -> Result;
        #[no_panic]
        fn debug_c_like_enum_write_str<'b>(&'b mut self, names: &str, start_index: usize) -> Result;
        #[no_panic]
        fn debug_struct<'b>(&'b mut self, name: &str) -> DebugStruct<'b, 'a>;
        #[no_panic]
        fn write_str(&mut self, data: &str) -> Result;
        #[no_panic]
        fn write_fmt(&mut self, fmt: Arguments<'_>) -> Result;
    }
    #[extern_spec]
    impl<'a, 'b: 'a> DebugStruct<'a, 'b> {
        #[no_panic]
        fn field<'c>(&'c mut self, name: &str, value: &dyn Debug) -> &'c mut DebugStruct<'a, 'b>;
        #[no_panic]
        fn finish(&mut self) -> Result;
    }
}


#[cfg(flux)]
mod primitive_formatting_hash {
 use flux_attrs::*;
 use core::{fmt, hash::{Hash, Hasher}};
 #[extern_spec]
 impl fmt::Binary for u16 {
 #[no_panic]
 fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result;
 }
 #[extern_spec]
 impl fmt::Octal for u16 {
 #[no_panic]
 fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result;
 }
 #[extern_spec]
 impl fmt::LowerHex for u16 {
 #[no_panic]
 fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result;
 }
 #[extern_spec]
 impl fmt::UpperHex for u16 {
 #[no_panic]
 fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result;
 }
 #[extern_spec(core::hash)]
 impl Hash for u16 {
 #[no_panic]
 fn hash<H: Hasher>(&self, state: &mut H);
 }
 #[extern_spec]
 impl fmt::Binary for u32 {
 #[no_panic]
 fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result;
 }
 #[extern_spec]
 impl fmt::Octal for u32 {
 #[no_panic]
 fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result;
 }
 #[extern_spec]
 impl fmt::LowerHex for u32 {
 #[no_panic]
 fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result;
 }
 #[extern_spec]
 impl fmt::UpperHex for u32 {
 #[no_panic]
 fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result;
 }
 #[extern_spec(core::hash)]
 impl Hash for u32 {
 #[no_panic]
 fn hash<H: Hasher>(&self, state: &mut H);
 }
 #[extern_spec(core::str)]
 impl PartialEq for str {
 #[no_panic]
 fn eq(&self, other: &str) -> bool;
 }
}

#[cfg(flux)]
mod forwarding_effects {
 use flux_attrs::*;
 use core::marker::{PointeeSized, DiscriminantKind};
 #[extern_spec(core::intrinsics)]
 #[no_panic]
 fn discriminant_value<T>(v: &T) -> <T as DiscriminantKind>::Discriminant;
 #[extern_spec(core::convert)]
 impl<T, U> Into<U> for T where U: From<T> {
  #[no_panic]
  fn into(self) -> U;
 }
}
