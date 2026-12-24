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
#[sig(fn() -> u64{v: v > 0})]
fn tsc_freq() -> u64;

#[extern_spec(ostd::cpu)]
// ostd/src/cpu/id.rs:66-72,215-220: read u32 NUM_CPUS, initialized to 1, updates assert >=1.
#[no_panic]
#[sig(fn() -> usize{n: n == crate::cpu_count() && 1 <= n && n <= 4294967295})]
fn num_cpus() -> usize;

use ostd::task::{AtomicCpuId, Task};
use ostd::task::scheduler::info::{TaskScheduleInfo, CommonSchedInfo};
use ostd::cpu::CpuId;
#[extern_spec]
impl AtomicCpuId {
    #[no_panic]
    fn set_if_is_none(&self, cpu_id: CpuId) -> Result<(), CpuId>;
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
#[invariant(0 <= id && id < crate::cpu_count() && id <= 4294967295)]
struct CpuId;

#[extern_spec(ostd::cpu)]
impl From<CpuId> for u32 {
    // ostd/src/cpu/id.rs:40-44: copies the stored u32 ID.
    #[no_panic]
    #[sig(fn(CpuId[@id]) -> u32[id])]
    fn from(cpu_id: CpuId) -> u32;
}

// CTX: guardian creation and destruction operate in initialized CPU-local context;
// no overflowing preemption nesting. Generic G must have nonpanicking guard methods.
#[extern_spec]
impl<T: ?Sized, G: SpinGuardian> SpinLock<T, G> {
    #[no_panic]
    fn lock(&self) -> SpinLockGuard<'_, T, G>;
}
#[extern_spec]
impl<T: ?Sized, G: SpinGuardian> ostd::sync::RwLock<T, G> {
    #[no_panic]
    fn read(&self) -> ostd::sync::RwLockReadGuard<'_, T, G>;
    #[no_panic]
    fn write(&self) -> ostd::sync::RwLockWriteGuard<'_, T, G>;
}
#[extern_spec(ostd::irq)]
#[no_panic]
fn disable_local() -> ostd::irq::DisabledLocalIrqGuard;

#[extern_spec(ostd::task::scheduler)]
#[no_panic]
fn inject_scheduler(scheduler: &'static dyn ostd::task::scheduler::Scheduler<Task>);
#[extern_spec(ostd::task::scheduler)]
#[no_panic]
fn enable_preemption_on_cpu();
#[extern_spec(ostd::timer)]
#[no_panic]
fn register_callback_on_cpu<F: Fn() + Sync + Send + 'static>(func: F);

#[extern_spec]
impl CpuId {
    #[no_panic]
    #[sig(fn(u32[@id]) -> CpuId[id] requires id < crate::cpu_count())]
    fn new(raw_id: u32) -> CpuId;
}
mod cpu_current {
    use super::*;
    #[extern_spec]
    impl CpuId {
        #[no_panic]
        fn current_racy() -> CpuId;
    }
}
#[extern_spec]
impl<I: ostd::util::id_set::Id> ostd::util::id_set::IdSet<I> {
    #[no_panic]
    fn contains(&self, id: I) -> bool;
}
#[extern_spec]
impl<I: ostd::util::id_set::Id> ostd::util::id_set::AtomicIdSet<I> {
    #[no_panic]
    #[sig(fn(&Self, core::sync::atomic::Ordering{o: o != core::sync::atomic::Ordering::AcqRel}) -> ostd::util::id_set::IdSet<I>)]
    fn load(&self, ordering: core::sync::atomic::Ordering) -> ostd::util::id_set::IdSet<I>;
}
