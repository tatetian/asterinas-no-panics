use flux_attrs::*;
use core::sync::atomic::{AtomicU8, AtomicI8, AtomicU64, Ordering};
// Rust library/core/src/sync/atomic.rs: Ordering is reflected exactly.
#[extern_spec(core::sync::atomic)]
#[reflect]
enum Ordering { Relaxed, Release, Acquire, AcqRel, SeqCst }
#[extern_spec(core::sync::atomic)]
#[refined_by(lo: int, hi: int)]
struct Atomic<T: core::sync::atomic::AtomicPrimitive>;
macro_rules! atomic_specs {
    ($atom:ident, $int:ident, $min:expr, $max:expr) => {
        #[extern_spec]
        impl $atom {
            // Rust library/core/src/sync/atomic.rs: atomic_int! new initializes UnsafeCell.
            #[no_panic]
            #[sig(fn[lo:int, hi:int](v: $int{lo <= v && v <= hi}) -> $atom[lo, hi])]
            fn new(v: $int) -> $atom;
            // Rust library/core/src/sync/atomic.rs: atomic_load rejects Release and AcqRel.
            #[no_panic]
            #[sig(fn(&$atom[@lo, @hi], Ordering{o: o != Ordering::Release && o != Ordering::AcqRel}) -> $int{v: lo <= v && v <= hi})]
            fn load(&self, order: Ordering) -> $int;
            // Rust library/core/src/sync/atomic.rs: atomic_store rejects Acquire and AcqRel.
            #[no_panic]
            #[sig(fn(&$atom[@lo, @hi], v: $int{lo <= v && v <= hi}, Ordering{o: o != Ordering::Acquire && o != Ordering::AcqRel}))]
            fn store(&self, val: $int, order: Ordering);
            // Rust library/core/src/sync/atomic.rs: atomic_add supports all orderings; wraps.
            #[no_panic]
            #[sig(fn(&$atom[$min, $max], $int, Ordering) -> $int)]
            fn fetch_add(&self, val: $int, order: Ordering) -> $int;
            // Rust library/core/src/sync/atomic.rs: atomic_max supports all orderings.
            #[no_panic]
            #[sig(fn(&$atom[$min, $max], $int, Ordering) -> $int)]
            fn fetch_max(&self, val: $int, order: Ordering) -> $int;
        }
    };
}
atomic_specs!(AtomicU8, u8, 0, 255);
atomic_specs!(AtomicI8, i8, -128, 127);
atomic_specs!(AtomicU64, u64, 0, 18446744073709551615);
