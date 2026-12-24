use flux_attrs::*;
use core::ops::{Deref, DerefMut};
use ostd::sync::{SpinLock, SpinLockGuard, SpinGuardian, PreemptDisabled, LocalIrqDisabled};

#[extern_spec]
impl<T, G> SpinLock<T, G> {
    // ostd/src/sync/spin.rs:44-55: constructs AtomicBool and UnsafeCell, no callback.
    #[no_panic]
    #[sig(fn(T) -> SpinLock<T, G>)]
    fn new(val: T) -> SpinLock<T, G>;
}
#[extern_spec]
impl<T: ?Sized> SpinLock<T, PreemptDisabled> {
    // ostd/src/sync/spin.rs:60-69: representation-preserving pointer cast only.
    #[no_panic]
    fn disable_irq(&self) -> &SpinLock<T, LocalIrqDisabled>;
}
#[extern_spec]
impl<'a, T: ?Sized, G: SpinGuardian> Deref for SpinLockGuard<'a, T, G> {
    // ostd/src/sync/spin.rs:151-154: dereferences protected UnsafeCell while owning lock.
    #[no_panic]
    fn deref<'b>(&'b self) -> &'b T;
}
#[extern_spec]
impl<'a, T: ?Sized, G: SpinGuardian> DerefMut for SpinLockGuard<'a, T, G> {
    // ostd/src/sync/spin.rs:158-161: exclusive guard supplies the mutable reference.
    #[no_panic]
    fn deref_mut<'b>(&'b mut self) -> &'b mut <SpinLockGuard<'a, T, G> as Deref>::Target;
}
#[extern_spec(ostd::arch)]
// ostd/src/arch/x86/mod.rs:147-152: rdtsc intrinsic, no Rust panic path.
#[no_panic]
fn read_tsc() -> u64;

#[extern_spec(ostd::arch)]
// ostd/src/arch/x86/mod.rs:140-144: Acquire atomic load; may return zero before calibration.
#[no_panic]
fn tsc_freq() -> u64;

#[extern_spec(ostd::cpu)]
// ostd/src/cpu/id.rs:66-72,215-220: read u32 NUM_CPUS, initialized to 1, updates assert >=1.
#[no_panic]
#[sig(fn() -> usize{n: 1 <= n && n <= 4294967295})]
fn num_cpus() -> usize;

use ostd::task::{AtomicCpuId, Task};
use ostd::task::scheduler::info::{TaskScheduleInfo, CommonSchedInfo};
use ostd::cpu::CpuId;
#[extern_spec]
impl AtomicCpuId {
    // ostd/src/task/scheduler/info.rs:51-53: Relaxed store of a valid CpuId, no assertion.
    #[no_panic]
    fn set_anyway(&self, cpu_id: CpuId);
    // ostd/src/task/scheduler/info.rs:58-60: Relaxed sentinel store.
    #[no_panic]
    fn set_to_none(&self);
    // ostd/src/task/scheduler/info.rs:63-70: Relaxed load and checked conversion; no unwrap.
    #[no_panic]
    fn get(&self) -> Option<CpuId>;
}
#[extern_spec]
impl Default for AtomicCpuId {
    // ostd/src/task/scheduler/info.rs:74-78: constructs AtomicU32 with the empty sentinel.
    #[no_panic]
    fn default() -> AtomicCpuId;
}
#[extern_spec]
impl CommonSchedInfo for Task {
    // ostd/src/task/scheduler/info.rs:81-84: borrows the task's embedded cpu field.
    #[no_panic]
    fn cpu(&self) -> &AtomicCpuId;
}
#[extern_spec]
impl Task {
    // ostd/src/task/mod.rs:137-139: borrows the embedded scheduling metadata.
    #[no_panic]
    fn schedule_info(&self) -> &TaskScheduleInfo;
}
#[extern_spec]
impl ostd::timer::Jiffies {
    // ostd/src/timer/jiffies.rs:29-31: Relaxed load, wrapping counter is a valid u64.
    #[no_panic]
    fn elapsed() -> ostd::timer::Jiffies;
    // ostd/src/timer/jiffies.rs:34-36: returns the private u64 field.
    #[no_panic]
    fn as_u64(self) -> u64;
}

#[extern_spec]
impl<'a, T: ?Sized, G: SpinGuardian> Deref for ostd::sync::RwLockReadGuard<'a, T, G> {
    // ostd/src/sync/rwlock.rs:291-339: live guard dereferences the protected UnsafeCell.
    #[no_panic]
    fn deref<'b>(&'b self) -> &'b T;
}

#[extern_spec]
impl<'a, T: ?Sized, G: SpinGuardian> Deref for ostd::sync::RwLockWriteGuard<'a, T, G> {
    // ostd/src/sync/rwlock.rs:291-339: live guard dereferences the protected UnsafeCell.
    #[no_panic]
    fn deref<'b>(&'b self) -> &'b T;
}

#[extern_spec]
impl<'a, T: ?Sized, G: SpinGuardian> DerefMut for ostd::sync::RwLockWriteGuard<'a, T, G> {
    // ostd/src/sync/rwlock.rs:291-339: live guard dereferences the protected UnsafeCell.
    #[no_panic]
    fn deref_mut<'b>(&'b mut self) -> &'b mut <ostd::sync::RwLockWriteGuard<'a, T, G> as Deref>::Target;
}

// ostd/src/cpu/id.rs:15,24-37: CpuId contains a private u32; safe construction preserves its range.
#[extern_spec(ostd::cpu)]
#[refined_by(id: int)]
#[invariant(0 <= id && id <= 4294967295)]
struct CpuId;

#[extern_spec(ostd::cpu)]
impl From<CpuId> for u32 {
    // ostd/src/cpu/id.rs:40-44: copies the stored u32 ID.
    #[no_panic]
    #[sig(fn(CpuId[@id]) -> u32[id])]
    fn from(cpu_id: CpuId) -> u32;
}
