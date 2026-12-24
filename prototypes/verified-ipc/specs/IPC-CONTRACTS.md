# IPC contract changes relative to verified-modules/specs

All citations are local, offline source audits. Rust paths start at
`/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/`.
OSTD and kernel-library paths start at `/root/no-panic-tools/aster-exp6/`.

| Callee crate | New contracts | Citation and actual condition |
|---|---:|---|
| ostd | Mutex::new | ostd/src/sync/mutex.rs:22; initializes unlocked state, empty queue and UnsafeCell. |
| ostd | Mutex::get_mut | ostd/src/sync/mutex.rs:62; exclusive reference into UnsafeCell. |
| ostd | RwMutex::new | ostd/src/sync/rwmutex.rs:112; initializes unlocked state and empty queues. |
| ostd | MutexGuard::deref, deref_mut | ostd/src/sync/mutex.rs:127,134; valid guard dereferences protected data, no callback. |
| ostd | RwMutexReadGuard::deref | ostd/src/sync/rwmutex.rs:251; valid guard dereferences protected data. |
| ostd | RwMutexWriteGuard::deref, deref_mut | ostd/src/sync/rwmutex.rs:312,319; valid exclusive guard dereferences protected data. |
| ostd | SpinLockGuard::deref, deref_mut | ostd/src/sync/spin.rs:151,158; dereferences protected data without calling the generic guardian. |
| ostd | log::max_level | ostd/src/log/logger.rs:191; Relaxed atomic load and clamped conversion. |
| ostd | LevelFilter::is_enabled | ostd/src/log/level.rs:136; compares integer discriminants. |
| ostd | Record::new | ostd/src/log/logger.rs:100; stores fields without invoking formatting or logging. |
| aster-util | RangedU32::new | kernel/libs/aster-util/src/ranged_integer.rs:17; requires MIN <= value <= MAX, exactly its assertion. |
| aster-util | RangedU32::get | kernel/libs/aster-util/src/ranged_integer.rs:27; returns the stored value. |
| aster-util | RangedU32::try_from | kernel/libs/aster-util/src/ranged_integer.rs:41; returns Err outside MIN..=MAX, never panics. |
| core | From<i16> for i32 | library/core/src/convert/num.rs; widening integer conversion, no callbacks. |
| core | AtomicU16::new/load/store | library/core/src/sync/atomic.rs; constructor stores a primitive. Load requires ordering other than Release/AcqRel; store requires ordering other than Acquire/AcqRel. No claim about the stored value or successive loads. |
| core | mem::replace, mem::forget | library/core/src/mem/mod.rs; replace moves values without Drop, forget suppresses Drop intentionally. Neither invokes a callback. |
| alloc | Arc::new | library/alloc/src/rcs/arc.rs:438; fixed-sized allocation under the task's abundant-memory assumption. |
| alloc | Arc::deref | library/alloc/src/rcs/arc.rs:2563; dereferences owned data without callbacks. |

Counts of new function contracts: **ostd 13, aster-util 3, core 6, alloc 2: 24 total**.
There is one new external type model: RangedU32's stored value lies in MIN..=MAX.
Its constructors and its unmodeled setter enforce the same range in the source.
Invalid MIN > MAX gives an uninhabited range; actual IpcId uses 1..=i32::MAX.

The inherited AtomicU8 interval model specialized to signal numbers was removed.
Its three methods now have plain value types plus the real ordering restrictions,
matching AtomicU16/U64/Usize. This avoids importing a signal-only value assumption
or making claims about shared values in the presence of unmodeled mutators.
The inherited seven OSTD frame-allocation and VmReader/VmWriter contracts/models
were removed from the active spec crate: they are unrelated to IPC and include
context assumptions that this experiment does not discharge. Original content
is recoverable from `verified-modules/specs` and the retained `ipc-specs.patch`.
The other inherited core specs and the no_std upstream ports remain dependencies.

No contract was added for lock acquisition, wakeup/scheduling, logger dispatch,
formatting callbacks, BTreeMap comparisons, LinkedList cursor correlations,
IdAlloc allocation-state transitions, generic error conversion, or Vec growth.
Those remain obligations. An attempted Global-only Arc::clone contract was
rejected because Flux requires the generic parameters of the original allocator-
generic implementation; a blanket allocator-clone contract would be false.

There are **zero new CTX-ASSUMPTION contracts**. The remaining lock/wakeup and
clock/context obligations have not been silently turned into total extern specs.
