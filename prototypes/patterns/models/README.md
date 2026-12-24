# Canonical plain-Rust panic models

These 20 independent library crates abstract P01–P20 from `/root/no-panic-tools/briefs/patterns.md`.
They contain no verifier annotations, dependencies, unsafe code, or shared source files.
References were inspected at repository HEAD `b995536e38d08dd850ff82ef6146aa8e63cbba47`.
All reference paths below are relative to the repository root.

Each `good` module has two to five functions (including methods) and at least one public client accepting unrestricted values of its argument types.
Prove the reachable call graph from those clients, supplying helper preconditions and library specifications as needed.
Private helpers can deliberately require caller-established conditions; they are not independent arbitrary-input roots.
Shared local stand-ins are part of the proof, except for the modeled standard-library contracts.
Analyze `bad` separately: each marked variant has a concrete expected-panic unit test.
Do not use assertions, unwraps, or the tests themselves as assumptions.
Passing tests supplies witnesses and regression checks, not a formal proof.

```sh
./run_tests.sh
```

The runner uses the default `rustc`, edition 2021, first with ordinary test-build settings,
then with `-O -C overflow-checks=off -C debug-assertions=off` to match kernel release arithmetic.
It builds one executable at a time under `models/target-tmp/`, removes each binary after use,
and deletes that directory on success or failure.
It refuses to reuse an existing `target-tmp/` rather than deleting potentially unrelated contents.
No Cargo, network, or kernel build is required.
The checked toolchain is `rustc 1.102.0-nightly (5f4effd57 2026-11-13)`.
All 61 tests pass in each mode: 20 good-path tests and 41 expected-panic tests.
Model files are 67–118 lines after repository rustfmt formatting.
Sequential compilation keeps temporary disk usage well below 200 MB.

| ID | File | Justification class | Real-code references | What makes it hard |
|---|---|---|---|---|
| P01 | [p01_guarded_index.rs](p01_guarded_index.rs) | Local control flow | `kernel/core/src/syscall/mod.rs:219–299`; `kernel/core/src/fs/initramfs.rs:51,259–276` | Fixed arrays, guarded slices, wrapping arithmetic |
| P02 | [p02_newtype_index.rs](p02_newtype_index.rs) | Private newtype invariant | `kernel/core/src/process/signal/sig_num.rs:11–40`; `kernel/core/src/process/signal/sig_disposition.rs:22–30,67–69` | Constructor coverage and one-based to zero-based conversion |
| P03 | [p03_loop_index.rs](p03_loop_index.rs) | Loop and struct invariants | `kernel/core/src/fs/fs_impls/ext2/inode/block_manager/block_ptr_tree.rs:425–445,930–983`; `kernel/core/src/fs/fs_impls/exfat/bitmap.rs:181–189` | Depth, slot ranges, and base-four path decomposition |
| P04 | [p04_nonzero_divisor.rs](p04_nonzero_divisor.rs) | Validated nonzero values | `kernel/core/src/fs/fs_impls/ext2/super_block.rs:152–159,196–226,459–465` | Constructor facts across division, remainder, and logarithm |
| P05 | [p05_lifecycle_option.rs](p05_lifecycle_option.rs) | Lifecycle / temporal state | `kernel/core/src/process/posix_thread/thread_local.rs:145–162`; `kernel/core/src/process/posix_thread/exit.rs:101–119` | Mapped RefCell guards and teardown ordering |
| P06 | [p06_dynamic_type.rs](p06_dynamic_type.rs) | Dynamic type provenance | `kernel/core/src/process/posix_thread/posix_thread_ext.rs:11–25`; `kernel/core/src/fs/fs_impls/procfs/template/file.rs:25–45` | Arc<dyn Any>, generic file operations, and downcast identity |
| P07 | [p07_weak_upgrade.rs](p07_weak_upgrade.rs) | Ownership lifetime | `kernel/core/src/fs/vfs/path/dentry.rs:253–261,287–289`; `kernel/core/src/fs/fs_impls/devpts/slave.rs:27–48,149–150` | Cyclic construction phase and child/owner lifetimes |
| P08 | [p08_init_once.rs](p08_init_once.rs) | Monotonic initialization | `kernel/core/src/device/misc/mod.rs:18–21`; `kernel/core/src/device/misc/hwrng.rs:38–43`; `kernel/core/src/time/clocks/system_wide.rs:280–289` | Shared global facts and callback publication order |
| P09 | [p09_task_context.rs](p09_task_context.rs) | Ambient execution context | `kernel/core/src/process/posix_thread/robust_list.rs:137–146`; `kernel/core/src/fs/fs_impls/cgroupfs/fs.rs:67–73` | Thread-local scheduler state, POSIX payload, nested restoration |
| P10 | [p10_refcell_borrow.rs](p10_refcell_borrow.rs) | Dynamic borrow discipline | `kernel/core/src/process/posix_thread/thread_local.rs:164–176`; `kernel/core/src/syscall/chdir.rs:17–24,38–45` | Alias effects through callbacks and guard lifetimes |
| P11 | [p11_locked_collection.rs](p11_locked_collection.rs) | Lock-protected collection invariant | `kernel/core/src/process/process/timer_manager.rs:185–217`; `kernel/core/src/vm/page_cache/vmo/mod.rs:875–912` | Resize bounds, bounded IDs, and uninterrupted critical sections |
| P12 | [p12_ostd_contract.rs](p12_ostd_contract.rs) | Cross-crate API contract | `kernel/libs/ring-buffer/src/lib.rs:318–338,390–396`; `ostd/src/mm/io/mod.rs:167–173,427–443,607–617` | Wrapped segments, fallible IO, cursor preconditions |
| P13 | [p13_caller_assert.rs](p13_caller_assert.rs) | Caller-established precondition | `kernel/core/src/fs/fs_impls/ramfs/fs.rs:476–489`; `kernel/core/src/process/execve.rs:278–300` | Reserved indices and interprocedural assertion obligations |
| P14 | [p14_range_unreachable.rs](p14_range_unreachable.rs) | Arithmetic range facts | `kernel/core/src/device/tty/vt/mod.rs:49–65`; `kernel/core/src/device/tty/vt/manager/mod.rs:307–310`; `kernel/core/src/util/ioctl/sealed.rs:65–67` | Bounded loops, narrowing casts, and exhaustive masked matches |
| P15 | [p15_trait_dispatch.rs](p15_trait_dispatch.rs) | Trait-level behavioral contract | `kernel/core/src/fs/vfs/fs_apis/inode.rs:342–364,385`; `kernel/core/src/fs/file/file_handle.rs:26–44,67–74` | Arc<dyn Inode> and obligations for every reachable implementation |
| P16 | [p16_iterator_closure.rs](p16_iterator_closure.rs) | Higher-order / existential facts | `kernel/core/src/fs/initramfs.rs:250–276` | NUL witness for position and index contracts inside map |
| P17 | [p17_conversions.rs](p17_conversions.rs) | Length and integer range facts | `kernel/core/src/arch/x86/ptrace.rs:135–143,647–656`; `kernel/core/src/syscall/set_priority.rs:24–29` | Exact array lengths, machine word size, and bounded narrowing |
| P18 | [p18_time_arithmetic.rs](p18_time_arithmetic.rs) | Temporal ordering / representability | `kernel/core/src/time/clocks/system_wide.rs:167–170`; `kernel/core/comps/time/src/lib.rs:47–59`; `kernel/core/src/time/mod.rs:54–67` | Duration underflow and normalization overflow in release builds |
| P19 | [p19_strings_formatting.rs](p19_strings_formatting.rs) | Formatting and UTF-8 library contracts | `kernel/core/src/fs/fs_impls/procfs/thread_self.rs:25–29`; `kernel/core/src/fs/fs_impls/procfs/pid/task/mounts.rs:42–56` | Transitive Display behavior and UTF-8 byte boundaries |
| P20 | [p20_sleep_in_atomic.rs](p20_sleep_in_atomic.rs) | Ambient effects / RAII | `ostd/src/task/atomic_mode.rs:31–46`; `ostd/src/sync/mutex.rs:40–44`; `ostd/src/sync/wait.rs:186–190` | Nested non-Send guards, preemption counts, and IRQ state |

## Scope and abstraction choices

The project's assumptions apply: no undefined behavior, allocation failure, or stack overflow.
The models preserve potentially panicking indexing, unwraps, assertions, division, formatting, and duration arithmetic.
Explicit `wrapping_add`/`wrapping_sub` in P01 preserve a release-mode wraparound counterexample in debug tests too.
Unconstrained external callbacks, trait implementations, arbitrary corruption of private fields,
and calls from thread-local destructors are outside these closed clients.
The standard-library contracts still need sound verifier models.

- P01 uses the real syscall dispatch's fixed six-slot array.
  Its variable-length window demonstrates the guard needed at an input boundary;
  those guards are **not** present in the referenced gzip parser.
- P03 scales ext2's 12 direct entries and base-1024 indirect blocks to two direct entries and base four,
  preserving all four depths and the different root/indirect slot bounds.
- P04 abstracts the superblock's nonzero checks; it does not reproduce every filesystem validity rule.
  `ilog2` exercises the same positivity obligation; the real size-shift code uses `trailing_zeros`.
- P05 models a file table as a vector inside `RefCell<Option<_>>` and retains `Ref::map`.
  P06 combines the generic procfs construction idiom with `Arc<dyn Any>`;
  P07 separately models the weak ownership obligation.
- P07's self-weak guarantee requires an owning Arc after construction and before destruction.
  It is not a theorem that any `&self` implies a successful upgrade: construction, destruction,
  and an orphaned child's owner back-pointer are counterexamples to that stronger claim.
- P08 uses `OnceLock` for `Once`, with non-panicking initialization closures.
  P09 includes a scheduler stand-in that installs and restores task context before invoking the operation.
- P10 retains interior mutability, shared Arc values, and closure reentrancy.
  P11's mutex adapter recovers host poisoning to match OSTD's direct `lock()` API.
  Its bad intervening mutation represents a legal schedule between two critical sections;
  no timing-sensitive thread race is needed to witness the stale check.
  The bounded timer-ID input abstracts allocation; duplicate-ID semantics are not modeled.
  P11 selects the timer variant rather than also reproducing the page-cache batching algorithm.
- P12 specializes items to bytes and fixes capacity at eight, retaining masked offsets and split writes.
  Segment operations return `Err` out of range; reader `skip` asserts its bound, and `read_val` returns `Err` on exhaustion.
  Allocation, MMIO, concurrent ring publication, and typed byte layout are outside this API-contract model.
- P13 selects ramfs reserved-entry removal; execve's state assertions are another instance of the same caller obligation.
  The local Children stand-in preserves fallible removal rather than using panicking `Vec::remove`.
- P14 keeps the actual 63-console bound and uses a two-bit match to expose the ioctl conversion's range fact.
- P15 deliberately includes two good implementations and dispatches through `Arc<dyn Inode>`.
  Its output byte slice specializes VmWriter; flags, metadata, and unrelated VFS methods are omitted.
  No existing Rust trait signature guarantees that arbitrary third-party implementations cannot panic.
- P16 **does not claim to prove the real gzip parser safe for arbitrary boot bytes**.
  Its good producer bounds the name length and appends a NUL, establishing the real parser's missing precondition.
  The bad iterator reproduces the missing-terminator failure.
  Its second client demonstrates closure indexing after validating all indices.
- P17 preserves the ptrace word-sized conversion and specializes the nice-type conversion to bounded `i8` narrowing.
- P18 uses arbitrary `u32` boot/elapsed seconds so their sum is representable as `Duration`.
  It checks nanosecond normalization before construction and retains the ordering-dependent subtraction.
  It does not assume arbitrary independent `u64` clock samples are ordered or that duration arithmetic wraps.
- P19 follows procfs numeric/string formatting; UTF-8 roundtrip and prefix extraction are explicit library-contract extensions,
  not assertions that those operations appear at the cited procfs site.
- P20 models the preemption effect of a spinlock, including nested guards and thread confinement, without protected data.
  Scheduler entry starts with no atomic guard and enabled IRQs, as initialized by the thread-local stand-ins.
  The Waiter stub represents the path that actually sleeps and checks `might_sleep`;
  real already-woken waiters and uncontended mutexes can have nonsleeping fast paths.
  Scheduling, wakeups, bootstrap exceptions, and mutual exclusion are not modeled.

## Suspected real panic sites

These are concrete malformed-input panic witnesses in the inspected source, not claims of a remotely reachable exploit.
The gzip helper explicitly documents that invalid or incomplete headers may panic (`initramfs.rs:247–249`).
If the whole-kernel theorem assumes a valid initramfs, that assumption must be stated and established outside the parser.
Without it, the following sites are real obstacles to an unconditional no-panic claim:

| Real-code site | Concrete witness and argument |
|---|---|
| `kernel/core/src/fs/initramfs.rs:51` | A present three-byte initramfs reaches `&initramfs_buf[..4]` before any length check. |
| `kernel/core/src/fs/initramfs.rs:276` | The four-byte input `[0x1f, 0x8b, 8, 0]` passes gzip dispatch, sets `pos = 10`, and slices past the end. |
| `kernel/core/src/fs/initramfs.rs:263` | A ten-byte gzip header with `FEXTRA = 0x04` lacks the two extra-length bytes and indexes `buf[10]`. |
| `kernel/core/src/fs/initramfs.rs:267,270` | An FNAME or FCOMMENT suffix with no NUL makes `position` return `None`, then `unwrap` panics. |

Validation: an exact extraction of `strip_gzip_header` from the source was compiled with release overflow settings
and reproduced all four helper failures (short header, missing extra length, missing filename NUL, missing comment NUL).
A fifth test reproduced the initial four-byte dispatch slice on a three-byte vector.
These were temporary checks under `target-tmp/`; their source and binaries were removed afterward.
The full kernel was not booted with these inputs, so bootloader acceptance was not tested.

Other observations from source inspection:

- The brief's `fs/vfs/inode.rs`, `fs/file/file_like.rs`, and `ostd/src/mm/io.rs` paths have moved to
  `fs/vfs/fs_apis/inode.rs`, `fs/file/file_handle.rs`, and `ostd/src/mm/io/mod.rs` respectively.
- `kernel/core/src/fs/fs_impls/ext2/super_block.rs:198–200` already rejects zero group sizes;
  no division-by-zero bug is inferred merely from later `/` or `%` operations.
- `kernel/core/src/fs/fs_impls/exfat/dentry.rs:493` looks suspicious, but its conversion at lines 87–125
  exhaustively covers every tag with `Ok`; that unwrap is not a discovered bug.
- `kernel/core/src/time/clocks/system_wide.rs:169` is ordering-sensitive, but the current
  `kernel/core/comps/time/src/lib.rs:59` constructs system time as boot time plus nonnegative elapsed time.
  No backward wall-clock setter was established in this inspection, so this is not listed as a real underflow bug.
- `kernel/core/src/fs/fs_impls/devpts/slave.rs:150` needs an owner-lifetime argument beyond the field's Weak type.
  The models demonstrate the obligation, but no reachable orphaned-inode execution was established in the kernel.
