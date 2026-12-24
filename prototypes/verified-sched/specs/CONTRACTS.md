# New active extern function contracts

All are trusted source-audited assumptions. Macro expansions are counted separately. Upstream imported specifications are additional assumptions.

| Crate | Implementation / function | Spec location | Source citation |
|---|---|---|---|
| core | `impl AtomicU8 { new` | specs/stoic-sched-specs/src/atomics.rs:13 | Rust library/core/src/sync/atomic.rs: atomic_int! new initializes UnsafeCell. |
| core | `impl AtomicI8 { new` | specs/stoic-sched-specs/src/atomics.rs:13 | Rust library/core/src/sync/atomic.rs: atomic_int! new initializes UnsafeCell. |
| core | `impl AtomicU64 { new` | specs/stoic-sched-specs/src/atomics.rs:13 | Rust library/core/src/sync/atomic.rs: atomic_int! new initializes UnsafeCell. |
| core | `impl AtomicU8 { load` | specs/stoic-sched-specs/src/atomics.rs:17 | Rust library/core/src/sync/atomic.rs: atomic_load rejects Release and AcqRel. |
| core | `impl AtomicI8 { load` | specs/stoic-sched-specs/src/atomics.rs:17 | Rust library/core/src/sync/atomic.rs: atomic_load rejects Release and AcqRel. |
| core | `impl AtomicU64 { load` | specs/stoic-sched-specs/src/atomics.rs:17 | Rust library/core/src/sync/atomic.rs: atomic_load rejects Release and AcqRel. |
| core | `impl AtomicU8 { store` | specs/stoic-sched-specs/src/atomics.rs:21 | Rust library/core/src/sync/atomic.rs: atomic_store rejects Acquire and AcqRel. |
| core | `impl AtomicI8 { store` | specs/stoic-sched-specs/src/atomics.rs:21 | Rust library/core/src/sync/atomic.rs: atomic_store rejects Acquire and AcqRel. |
| core | `impl AtomicU64 { store` | specs/stoic-sched-specs/src/atomics.rs:21 | Rust library/core/src/sync/atomic.rs: atomic_store rejects Acquire and AcqRel. |
| core | `impl AtomicU8 { fetch_add` | specs/stoic-sched-specs/src/atomics.rs:24 | Rust library/core/src/sync/atomic.rs: atomic_add supports all orderings; wraps. |
| core | `impl AtomicI8 { fetch_add` | specs/stoic-sched-specs/src/atomics.rs:24 | Rust library/core/src/sync/atomic.rs: atomic_add supports all orderings; wraps. |
| core | `impl AtomicU64 { fetch_add` | specs/stoic-sched-specs/src/atomics.rs:24 | Rust library/core/src/sync/atomic.rs: atomic_add supports all orderings; wraps. |
| core | `impl AtomicU8 { fetch_max` | specs/stoic-sched-specs/src/atomics.rs:27 | Rust library/core/src/sync/atomic.rs: atomic_max supports all orderings. |
| core | `impl AtomicI8 { fetch_max` | specs/stoic-sched-specs/src/atomics.rs:27 | Rust library/core/src/sync/atomic.rs: atomic_max supports all orderings. |
| core | `impl AtomicU64 { fetch_max` | specs/stoic-sched-specs/src/atomics.rs:27 | Rust library/core/src/sync/atomic.rs: atomic_max supports all orderings. |
| alloc | `impl<T, A: Allocator> BinaryHeap<T, A> { len` | specs/stoic-sched-specs/src/collections.rs:8 | Rust library/alloc/src/collections/binary_heap/mod.rs:1444; Vec guarantees <= isize::MAX bytes for non-ZSTs. |
| alloc | `impl<T, A: Allocator> BinaryHeap<T, A> { is_empty` | specs/stoic-sched-specs/src/collections.rs:11 | Rust library/alloc/src/collections/binary_heap/mod.rs:1469: reads Vec length only. |
| alloc | `impl<T, A: Allocator> BinaryHeap<T, A> { peek` | specs/stoic-sched-specs/src/collections.rs:14 | Rust library/alloc/src/collections/binary_heap/mod.rs:1147: checked first-element access, no Ord callback. |
| ostd | `impl<T, G> SpinLock<T, G> { new` | specs/stoic-sched-specs/src/ostd.rs:10 | ostd/src/sync/spin.rs:44-55: constructs AtomicBool and UnsafeCell, no callback. |
| ostd | `impl<T: ?Sized> SpinLock<T, PreemptDisabled> { disable_irq` | specs/stoic-sched-specs/src/ostd.rs:16 | ostd/src/sync/spin.rs:60-69: representation-preserving pointer cast only. |
| ostd | `impl<'a, T: ?Sized, G: SpinGuardian> Deref for SpinLockGuard<'a, T, G> { deref` | specs/stoic-sched-specs/src/ostd.rs:22 | ostd/src/sync/spin.rs:151-154: dereferences protected UnsafeCell while owning lock. |
| ostd | `impl<'a, T: ?Sized, G: SpinGuardian> DerefMut for SpinLockGuard<'a, T, G> { deref_mut` | specs/stoic-sched-specs/src/ostd.rs:28 | ostd/src/sync/spin.rs:158-161: exclusive guard supplies the mutable reference. |
| ostd | `free function read_tsc` | specs/stoic-sched-specs/src/ostd.rs:33 | ostd/src/arch/x86/mod.rs:147-152: rdtsc intrinsic, no Rust panic path. |
| ostd | `free function tsc_freq` | specs/stoic-sched-specs/src/ostd.rs:38 | ostd/src/arch/x86/mod.rs:140-144: Acquire atomic load; may return zero before calibration. |
| ostd | `free function num_cpus` | specs/stoic-sched-specs/src/ostd.rs:44 | ostd/src/cpu/id.rs:66-72,215-220: read u32 NUM_CPUS, initialized to 1, updates assert >=1. |
| ostd | `impl AtomicCpuId { set_anyway` | specs/stoic-sched-specs/src/ostd.rs:53 | ostd/src/task/scheduler/info.rs:51-53: Relaxed store of a valid CpuId, no assertion. |
| ostd | `impl AtomicCpuId { set_to_none` | specs/stoic-sched-specs/src/ostd.rs:56 | ostd/src/task/scheduler/info.rs:58-60: Relaxed sentinel store. |
| ostd | `impl AtomicCpuId { get` | specs/stoic-sched-specs/src/ostd.rs:59 | ostd/src/task/scheduler/info.rs:63-70: Relaxed load and checked conversion; no unwrap. |
| ostd | `impl Default for AtomicCpuId { default` | specs/stoic-sched-specs/src/ostd.rs:65 | ostd/src/task/scheduler/info.rs:74-78: constructs AtomicU32 with the empty sentinel. |
| ostd | `impl CommonSchedInfo for Task { cpu` | specs/stoic-sched-specs/src/ostd.rs:71 | ostd/src/task/scheduler/info.rs:81-84: borrows the task's embedded cpu field. |
| ostd | `impl Task { schedule_info` | specs/stoic-sched-specs/src/ostd.rs:77 | ostd/src/task/mod.rs:137-139: borrows the embedded scheduling metadata. |
| ostd | `impl ostd::timer::Jiffies { elapsed` | specs/stoic-sched-specs/src/ostd.rs:83 | ostd/src/timer/jiffies.rs:29-31: Relaxed load, wrapping counter is a valid u64. |
| ostd | `impl ostd::timer::Jiffies { as_u64` | specs/stoic-sched-specs/src/ostd.rs:86 | ostd/src/timer/jiffies.rs:34-36: returns the private u64 field. |
| ostd | `impl<'a, T: ?Sized, G: SpinGuardian> Deref for ostd::sync::RwLockReadGuard<'a, T, G> { deref` | specs/stoic-sched-specs/src/ostd.rs:93 | ostd/src/sync/rwlock.rs:291-339: live guard dereferences the protected UnsafeCell. |
| ostd | `impl<'a, T: ?Sized, G: SpinGuardian> Deref for ostd::sync::RwLockWriteGuard<'a, T, G> { deref` | specs/stoic-sched-specs/src/ostd.rs:100 | ostd/src/sync/rwlock.rs:291-339: live guard dereferences the protected UnsafeCell. |
| ostd | `impl<'a, T: ?Sized, G: SpinGuardian> DerefMut for ostd::sync::RwLockWriteGuard<'a, T, G> { deref_mut` | specs/stoic-sched-specs/src/ostd.rs:107 | ostd/src/sync/rwlock.rs:291-339: live guard dereferences the protected UnsafeCell. |
| ostd | `impl From<CpuId> for u32 { from` | specs/stoic-sched-specs/src/ostd.rs:121 | ostd/src/cpu/id.rs:40-44: copies the stored u32 ID. |
| core | `impl From<u8> for usize { from` | specs/stoic-sched-specs/src/primitive.rs:7 | Rust library/core/src/convert/num.rs: infallible widening cast. |
| core | `impl From<u32> for u64 { from` | specs/stoic-sched-specs/src/primitive.rs:14 | Rust library/core/src/convert/num.rs: infallible widening cast. |
| core | `impl From<bool> for usize { from` | specs/stoic-sched-specs/src/primitive.rs:21 | Rust library/core/src/convert/num.rs: bool converts to 0 or 1. |
| core | `impl From<bool> for u32 { from` | specs/stoic-sched-specs/src/primitive.rs:28 | Rust library/core/src/convert/num.rs: bool converts to 0 or 1. |
| core | `free function swap` | specs/stoic-sched-specs/src/primitive.rs:35 | Rust library/core/src/mem/mod.rs: swap exchanges two valid referenced values without Drop. |
| core | `impl Ord for u64 { max` | specs/stoic-sched-specs/src/primitive.rs:42 | Rust library/core/src/cmp.rs: primitive maximum compares and selects two u64 values. |
| core | `impl Ord for u64 { min` | specs/stoic-sched-specs/src/primitive.rs:46 | Rust library/core/src/cmp.rs: primitive minimum compares and selects two u64 values. |
| core | `impl usize { ilog2` | specs/stoic-sched-specs/src/primitive.rs:54 | Rust library/core/src/num/uint_macros.rs: ilog2 panics exactly on zero. |
| aster-util | `impl<const MIN: i8, const MAX: i8> RangedI8<MIN, MAX> { new` | specs/stoic-sched-specs/src/ranged.rs:15 | kernel/libs/aster-util/src/ranged_integer.rs:18-21: asserts the inclusive range. |
| aster-util | `impl<const MIN: i8, const MAX: i8> RangedI8<MIN, MAX> { set` | specs/stoic-sched-specs/src/ranged.rs:19 | kernel/libs/aster-util/src/ranged_integer.rs:23-26: asserts range before assignment. |
| aster-util | `impl<const MIN: i8, const MAX: i8> RangedI8<MIN, MAX> { get` | specs/stoic-sched-specs/src/ranged.rs:23 | kernel/libs/aster-util/src/ranged_integer.rs:28-30: copies the private primitive. |
| aster-util | `impl<const MIN: i8, const MAX: i8> From<RangedI8<MIN, MAX>> for i8 { from` | specs/stoic-sched-specs/src/ranged.rs:30 | kernel/libs/aster-util/src/ranged_integer.rs:33-36: copies the private primitive. |
| aster-util | `impl<const MIN: i8, const MAX: i8> TryFrom<i8> for RangedI8<MIN, MAX> { try_from` | specs/stoic-sched-specs/src/ranged.rs:37 | kernel/libs/aster-util/src/ranged_integer.rs:39-48: returns Err outside MIN..=MAX. |
| aster-util | `impl<const MIN: u8, const MAX: u8> RangedU8<MIN, MAX> { new` | specs/stoic-sched-specs/src/ranged.rs:51 | kernel/libs/aster-util/src/ranged_integer.rs:18-21: asserts the inclusive range. |
| aster-util | `impl<const MIN: u8, const MAX: u8> RangedU8<MIN, MAX> { set` | specs/stoic-sched-specs/src/ranged.rs:55 | kernel/libs/aster-util/src/ranged_integer.rs:23-26: asserts range before assignment. |
| aster-util | `impl<const MIN: u8, const MAX: u8> RangedU8<MIN, MAX> { get` | specs/stoic-sched-specs/src/ranged.rs:59 | kernel/libs/aster-util/src/ranged_integer.rs:28-30: copies the private primitive. |
| aster-util | `impl<const MIN: u8, const MAX: u8> From<RangedU8<MIN, MAX>> for u8 { from` | specs/stoic-sched-specs/src/ranged.rs:66 | kernel/libs/aster-util/src/ranged_integer.rs:33-36: copies the private primitive. |
| aster-util | `impl<const MIN: u8, const MAX: u8> TryFrom<u8> for RangedU8<MIN, MAX> { try_from` | specs/stoic-sched-specs/src/ranged.rs:73 | kernel/libs/aster-util/src/ranged_integer.rs:39-48: returns Err outside MIN..=MAX. |
