use flux_attrs::*;
use core::sync::atomic::{AtomicU8, AtomicI8, AtomicU64, Ordering};
// Rust library/core/src/sync/atomic.rs: Ordering is reflected exactly.
#[extern_spec(core::sync::atomic)]
#[reflect]
enum Ordering { Relaxed, Release, Acquire, AcqRel, SeqCst }
#[extern_spec(core::sync::atomic)]
#[refined_by(p: int -> bool)]
struct Atomic<T: core::sync::atomic::AtomicPrimitive>;
        #[extern_spec]
        impl AtomicI8 {
            // Rust library/core/src/sync/atomic.rs: atomic_int! new initializes UnsafeCell.
            #[no_panic]
            #[sig(fn(v: i8{v: -20 <= v && v <= 19}) -> AtomicI8[|v| -20 <= v && v <= 19])]
            fn new(v: i8) -> AtomicI8;
            // Rust library/core/src/sync/atomic.rs: atomic_load rejects Release and AcqRel.
            #[no_panic]
            #[sig(fn(&AtomicI8[@p], Ordering{o: o != Ordering::Release && o != Ordering::AcqRel}) -> i8{v: p(v)})]
            fn load(&self, order: Ordering) -> i8;
            // Rust library/core/src/sync/atomic.rs: atomic_store rejects Acquire and AcqRel.
            #[no_panic]
            #[sig(fn(&AtomicI8[@p], i8{v:p(v)}, Ordering{o: o != Ordering::Acquire && o != Ordering::AcqRel}))]
            fn store(&self, val: i8, order: Ordering);
            // Rust library/core/src/sync/atomic.rs: atomic_add supports all orderings; wraps.
            #[no_panic]
            #[sig(fn(&AtomicI8[|v| true], i8, Ordering) -> i8)]
            fn fetch_add(&self, val: i8, order: Ordering) -> i8;
            // Rust library/core/src/sync/atomic.rs: atomic_max supports all orderings.
            #[no_panic]
            #[sig(fn(&AtomicI8[|v| true], i8, Ordering) -> i8)]
            fn fetch_max(&self, val: i8, order: Ordering) -> i8;
        }
        #[extern_spec]
        impl AtomicU8 {
            // Rust library/core/src/sync/atomic.rs: atomic_int! new initializes UnsafeCell.
            #[no_panic]
            #[sig(fn(v: u8{v: 0 <= v && v <= 3}) -> AtomicU8[|v| 0 <= v && v <= 3])]
            fn new(v: u8) -> AtomicU8;
            // Rust library/core/src/sync/atomic.rs: atomic_load rejects Release and AcqRel.
            #[no_panic]
            #[sig(fn(&AtomicU8[@p], Ordering{o: o != Ordering::Release && o != Ordering::AcqRel}) -> u8{v: p(v)})]
            fn load(&self, order: Ordering) -> u8;
            // Rust library/core/src/sync/atomic.rs: atomic_store rejects Acquire and AcqRel.
            #[no_panic]
            #[sig(fn(&AtomicU8[@p], u8{v:p(v)}, Ordering{o: o != Ordering::Acquire && o != Ordering::AcqRel}))]
            fn store(&self, val: u8, order: Ordering);
            // Rust library/core/src/sync/atomic.rs: atomic_add supports all orderings; wraps.
            #[no_panic]
            #[sig(fn(&AtomicU8[|v| true], u8, Ordering) -> u8)]
            fn fetch_add(&self, val: u8, order: Ordering) -> u8;
            // Rust library/core/src/sync/atomic.rs: atomic_max supports all orderings.
            #[no_panic]
            #[sig(fn(&AtomicU8[|v| true], u8, Ordering) -> u8)]
            fn fetch_max(&self, val: u8, order: Ordering) -> u8;
        }
        #[extern_spec]
        impl AtomicU64 {
            // Rust library/core/src/sync/atomic.rs: atomic_int! new initializes UnsafeCell.
            #[no_panic]
            #[sig(fn(v: u64{v: true}) -> AtomicU64[|v| true])]
            fn new(v: u64) -> AtomicU64;
            // Rust library/core/src/sync/atomic.rs: atomic_load rejects Release and AcqRel.
            #[no_panic]
            #[sig(fn(&AtomicU64[@p], Ordering{o: o != Ordering::Release && o != Ordering::AcqRel}) -> u64{v: p(v)})]
            fn load(&self, order: Ordering) -> u64;
            // Rust library/core/src/sync/atomic.rs: atomic_store rejects Acquire and AcqRel.
            #[no_panic]
            #[sig(fn(&AtomicU64[@p], u64{v:p(v)}, Ordering{o: o != Ordering::Acquire && o != Ordering::AcqRel}))]
            fn store(&self, val: u64, order: Ordering);
            // Rust library/core/src/sync/atomic.rs: atomic_add supports all orderings; wraps.
            #[no_panic]
            #[sig(fn(&AtomicU64[|v| true], u64, Ordering) -> u64)]
            fn fetch_add(&self, val: u64, order: Ordering) -> u64;
            // Rust library/core/src/sync/atomic.rs: atomic_max supports all orderings.
            #[no_panic]
            #[sig(fn(&AtomicU64[|v| true], u64, Ordering) -> u64)]
            fn fetch_max(&self, val: u64, order: Ordering) -> u64;
        }

#[extern_spec]
impl From<u8> for AtomicU8 {
    #[no_panic]
    #[sig(fn(u8{v: 1 <= v && v <= 99}) -> AtomicU8[|v| 1 <= v && v <= 99])]
    fn from(v: u8) -> AtomicU8;
}

#[extern_spec]
impl From<u64> for AtomicU64 {
    #[no_panic]
    #[sig(fn(u64{w: 0 < w && w < 9223372036854775808}) -> AtomicU64[|v| (0 < v && v < 9223372036854775808) || v > 9223372036854775808])]
    fn from(v: u64) -> AtomicU64;
}
