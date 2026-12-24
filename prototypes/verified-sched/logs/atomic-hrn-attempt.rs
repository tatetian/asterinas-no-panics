use flux_attrs::*;
use core::sync::atomic::{AtomicU8, AtomicI8, AtomicU64, Ordering};
// Rust library/core/src/sync/atomic.rs: Ordering is reflected exactly.
#[extern_spec(core::sync::atomic)]
#[reflect]
enum Ordering { Relaxed, Release, Acquire, AcqRel, SeqCst }
// Rust library/core/src/sync/atomic.rs: stable admissible values, not a snapshot.
// Every modeled mutator must preserve p. Unmodeled RMW APIs remain proof obligations.
#[extern_spec(core::sync::atomic)]
#[refined_by(hrn p: int -> bool)]
struct Atomic<T: core::sync::atomic::AtomicPrimitive>;

macro_rules! atomic_specs {
    ($atom:ident, $int:ident) => {
        #[extern_spec]
        impl $atom {
            // Rust library/core/src/sync/atomic.rs: atomic_int! new initializes UnsafeCell.
            #[no_panic]
            #[sig(fn[hrn p: int -> bool]($int{v: p(v)}) -> $atom[|v| p(v)])]
            fn new(v: $int) -> $atom;
            // Rust library/core/src/sync/atomic.rs: atomic_load rejects Release and AcqRel.
            #[no_panic]
            #[sig(fn(&$atom[@p], Ordering{o: o != Ordering::Release && o != Ordering::AcqRel}) -> $int{v: p(v)})]
            fn load(&self, order: Ordering) -> $int;
            // Rust library/core/src/sync/atomic.rs: atomic_store rejects Acquire and AcqRel.
            #[no_panic]
            #[sig(fn(&$atom[@p], $int{v: p(v)}, Ordering{o: o != Ordering::Acquire && o != Ordering::AcqRel}))]
            fn store(&self, val: $int, order: Ordering);
            // Rust library/core/src/sync/atomic.rs: atomic_add supports all orderings; wraps.
            #[no_panic]
            #[sig(fn(&$atom[|v| true], $int, Ordering) -> $int)]
            fn fetch_add(&self, val: $int, order: Ordering) -> $int;
            // Rust library/core/src/sync/atomic.rs: atomic_max supports all orderings.
            #[no_panic]
            #[sig(fn(&$atom[|v| true], $int, Ordering) -> $int)]
            fn fetch_max(&self, val: $int, order: Ordering) -> $int;
        }
    };
}
atomic_specs!(AtomicU8, u8);
atomic_specs!(AtomicI8, i8);
atomic_specs!(AtomicU64, u64);
