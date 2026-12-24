use flux_attrs::*;
use core::{sync::atomic::*,time::Duration};
// T-cond. Source: rust/library/core/src/sync/atomic.rs; the five Ordering discriminants.
#[extern_spec(core::sync::atomic)]
#[reflect]
enum Ordering { Relaxed, Release, Acquire, AcqRel, SeqCst }
// T-cond. Source: rust/library/core/src/sync/atomic.rs:4299,4315; load/store reject incompatible ordering, no value-stability assumption.
#[extern_spec]
impl AtomicU8 {
 #[no_panic_if(o != Ordering::Release && o != Ordering::AcqRel)]
 #[sig(fn(&AtomicU8, Ordering[@o]) -> u8)]
 fn load(&self, order: Ordering) -> u8;
 #[no_panic_if(o != Ordering::Acquire && o != Ordering::AcqRel)]
 #[sig(fn(&AtomicU8, u8, Ordering[@o]))]
 fn store(&self, value: u8, order: Ordering);
}
// T-cond. Source: rust/library/core/src/sync/atomic.rs:4299,4315; load/store reject incompatible ordering, no value-stability assumption.
#[extern_spec]
impl AtomicU16 {
 #[no_panic_if(o != Ordering::Release && o != Ordering::AcqRel)]
 #[sig(fn(&AtomicU16, Ordering[@o]) -> u16)]
 fn load(&self, order: Ordering) -> u16;
 #[no_panic_if(o != Ordering::Acquire && o != Ordering::AcqRel)]
 #[sig(fn(&AtomicU16, u16, Ordering[@o]))]
 fn store(&self, value: u16, order: Ordering);
}
// T-cond. Source: rust/library/core/src/sync/atomic.rs:4299,4315; load/store reject incompatible ordering, no value-stability assumption.
#[extern_spec]
impl AtomicU32 {
 #[no_panic_if(o != Ordering::Release && o != Ordering::AcqRel)]
 #[sig(fn(&AtomicU32, Ordering[@o]) -> u32)]
 fn load(&self, order: Ordering) -> u32;
 #[no_panic_if(o != Ordering::Acquire && o != Ordering::AcqRel)]
 #[sig(fn(&AtomicU32, u32, Ordering[@o]))]
 fn store(&self, value: u32, order: Ordering);
}
// T-cond. Source: rust/library/core/src/sync/atomic.rs:4299,4315; load/store reject incompatible ordering, no value-stability assumption.
#[extern_spec]
impl AtomicU64 {
 #[no_panic_if(o != Ordering::Release && o != Ordering::AcqRel)]
 #[sig(fn(&AtomicU64, Ordering[@o]) -> u64)]
 fn load(&self, order: Ordering) -> u64;
 #[no_panic_if(o != Ordering::Acquire && o != Ordering::AcqRel)]
 #[sig(fn(&AtomicU64, u64, Ordering[@o]))]
 fn store(&self, value: u64, order: Ordering);
}
// T-cond. Source: rust/library/core/src/sync/atomic.rs:4299,4315; load/store reject incompatible ordering, no value-stability assumption.
#[extern_spec]
impl AtomicUsize {
 #[no_panic_if(o != Ordering::Release && o != Ordering::AcqRel)]
 #[sig(fn(&AtomicUsize, Ordering[@o]) -> usize)]
 fn load(&self, order: Ordering) -> usize;
 #[no_panic_if(o != Ordering::Acquire && o != Ordering::AcqRel)]
 #[sig(fn(&AtomicUsize, usize, Ordering[@o]))]
 fn store(&self, value: usize, order: Ordering);
}
// T-cond. Source: rust/library/core/src/sync/atomic.rs:4299,4315; load/store reject incompatible ordering, no value-stability assumption.
#[extern_spec]
impl AtomicI8 {
 #[no_panic_if(o != Ordering::Release && o != Ordering::AcqRel)]
 #[sig(fn(&AtomicI8, Ordering[@o]) -> i8)]
 fn load(&self, order: Ordering) -> i8;
 #[no_panic_if(o != Ordering::Acquire && o != Ordering::AcqRel)]
 #[sig(fn(&AtomicI8, i8, Ordering[@o]))]
 fn store(&self, value: i8, order: Ordering);
}
// T-cond. Source: rust/library/core/src/sync/atomic.rs:4299,4315; load/store reject incompatible ordering, no value-stability assumption.
#[extern_spec]
impl AtomicI16 {
 #[no_panic_if(o != Ordering::Release && o != Ordering::AcqRel)]
 #[sig(fn(&AtomicI16, Ordering[@o]) -> i16)]
 fn load(&self, order: Ordering) -> i16;
 #[no_panic_if(o != Ordering::Acquire && o != Ordering::AcqRel)]
 #[sig(fn(&AtomicI16, i16, Ordering[@o]))]
 fn store(&self, value: i16, order: Ordering);
}
// T-cond. Source: rust/library/core/src/sync/atomic.rs:4299,4315; load/store reject incompatible ordering, no value-stability assumption.
#[extern_spec]
impl AtomicI32 {
 #[no_panic_if(o != Ordering::Release && o != Ordering::AcqRel)]
 #[sig(fn(&AtomicI32, Ordering[@o]) -> i32)]
 fn load(&self, order: Ordering) -> i32;
 #[no_panic_if(o != Ordering::Acquire && o != Ordering::AcqRel)]
 #[sig(fn(&AtomicI32, i32, Ordering[@o]))]
 fn store(&self, value: i32, order: Ordering);
}
// T-cond. Source: rust/library/core/src/sync/atomic.rs:4299,4315; load/store reject incompatible ordering, no value-stability assumption.
#[extern_spec]
impl AtomicI64 {
 #[no_panic_if(o != Ordering::Release && o != Ordering::AcqRel)]
 #[sig(fn(&AtomicI64, Ordering[@o]) -> i64)]
 fn load(&self, order: Ordering) -> i64;
 #[no_panic_if(o != Ordering::Acquire && o != Ordering::AcqRel)]
 #[sig(fn(&AtomicI64, i64, Ordering[@o]))]
 fn store(&self, value: i64, order: Ordering);
}
// T-cond. Source: rust/library/core/src/sync/atomic.rs:4299,4315; load/store reject incompatible ordering, no value-stability assumption.
#[extern_spec]
impl AtomicIsize {
 #[no_panic_if(o != Ordering::Release && o != Ordering::AcqRel)]
 #[sig(fn(&AtomicIsize, Ordering[@o]) -> isize)]
 fn load(&self, order: Ordering) -> isize;
 #[no_panic_if(o != Ordering::Acquire && o != Ordering::AcqRel)]
 #[sig(fn(&AtomicIsize, isize, Ordering[@o]))]
 fn store(&self, value: isize, order: Ordering);
}
// T-cond. Source: rust/library/core/src/sync/atomic.rs:4299,4315; load/store reject incompatible ordering, no value-stability assumption.
#[extern_spec]
impl AtomicBool {
 #[no_panic_if(o != Ordering::Release && o != Ordering::AcqRel)]
 #[sig(fn(&AtomicBool, Ordering[@o]) -> bool)]
 fn load(&self, order: Ordering) -> bool;
 #[no_panic_if(o != Ordering::Acquire && o != Ordering::AcqRel)]
 #[sig(fn(&AtomicBool, bool, Ordering[@o]))]
 fn store(&self, value: bool, order: Ordering);
}
// T-cond. Source: rust/library/core/src/slice/mod.rs:4355; Copy avoids Clone/Drop callbacks, equal lengths required.
#[extern_spec(core::slice)]
impl<T: Copy> [T] {
 #[no_panic]
 #[sig(fn(&mut [T][@n], &[T][n]))]
 fn copy_from_slice(&mut self, src: &[T]);
}
// T-cond. Source: rust/library/core/src/time.rs; normalized nanoseconds, checked carry/add/sub; exact u64-second maximum.
#[extern_spec(core::time)]
#[refined_by(ns: int)]
#[invariant(0 <= ns && ns <= 18446744073709551615999999999)]
struct Duration;
// T-cond. Source: rust/library/core/src/time.rs; normalized nanoseconds, checked carry/add/sub; exact u64-second maximum.
#[extern_spec]
impl Duration {
    #[no_panic]
    #[sig(fn(&Duration[@n]) -> u128[n])]
    fn as_nanos(&self) -> u128;
    #[no_panic]
    #[sig(fn(s: u64) -> Duration[s * 1000000000])]
    fn from_secs(secs: u64) -> Duration;
    #[no_panic]
    #[sig(fn(s: u64, n: u32) -> Duration[s * 1000000000 + n] requires s * 1000000000 + n <= 18446744073709551615999999999)]
    fn new(secs: u64, nanos: u32) -> Duration;
    #[no_panic]
    #[sig(fn(Duration[@a], Duration[@b]) -> Option<Duration[a-b]>[b <= a])]
    fn checked_sub(self, rhs: Duration) -> Option<Duration>;
}
// T-cond. Source: rust/library/core/src/time.rs; normalized nanoseconds, checked carry/add/sub; exact u64-second maximum.
#[extern_spec]
impl core::ops::Add for Duration {
    #[no_panic]
    #[sig(fn(Duration[@a], Duration[@b]) -> Duration[a+b] requires a+b <= 18446744073709551615999999999)]
    fn add(self, rhs: Duration) -> Duration;
}
// T-cond. Source: rust/library/core/src/time.rs; normalized nanoseconds, checked carry/add/sub; exact u64-second maximum.
#[extern_spec]
impl core::ops::Sub for Duration {
    #[no_panic]
    #[sig(fn(Duration[@a], Duration[@b]) -> Duration[a-b] requires b <= a)]
    fn sub(self, rhs: Duration) -> Duration;
}
