# The 20 kernel panic patterns (shared list)

Each pattern is a recurring way in which Asterinas kernel code (`kernel/core/src`, crate `aster_core`,
all *safe* Rust, `#![no_std]`, concurrent, built in release mode so integer overflow wraps silently)
contains a potential panic that the developers believe cannot fire. The "why it cannot fire"
(justification) is what a verifier must be able to establish.
Paths are relative to `/root/Workspace/asterinas-no-panic/`.

| ID | Name | Real code to study | Justification class |
|----|------|--------------------|---------------------|
| P01 | Guarded index / slice | `kernel/core/src/syscall/mod.rs` (`$args[i]` on `[u64; 6]`), `kernel/core/src/fs/initramfs.rs:255-275` (gzip header parsing `buf[pos]`, `buf[pos..]`) | local control flow (guards on input length) |
| P02 | Newtype range invariant → array index | `kernel/core/src/process/signal/sig_num.rs` (`SigNum`, `from_u8` panics, `TryFrom<u8>`), `kernel/core/src/process/signal/sig_disposition.rs` (`map[num_to_idx(num)]`, `COUNT_ALL_SIGS`) | value invariant of a private field of a newtype |
| P03 | Loop with index arithmetic | `kernel/core/src/fs/fs_impls/exfat/bitmap.rs:190-220`, `kernel/core/src/fs/fs_impls/ext2/inode/block_manager/block_ptr_tree.rs` (`path.slots[level]`, `block_ptrs[idx]`) | loop invariant + struct invariant relating fields (`len`, `depth`) |
| P04 | Division / modulo / `ilog2` by a "nonzero by construction" value | search `kernel/core/src/fs/fs_impls/ext2/` for `/ ` and `% ` with `blocks_per_group`, `block_size`, `inodes_per_group`; `kernel/core/src/vm` for `/ PAGE_SIZE` | value invariant established at construction (validated superblock) or a constant |
| P05 | `Option` field as lifecycle state | `kernel/core/src/process/posix_thread/thread_local.rs:140-175` (`file_table.as_ref().unwrap()` after `remove_file_table`), `kernel/core/src/process/posix_thread/ptrace/mod.rs:628` | typestate / temporal: "not yet torn down" |
| P06 | Dynamic type: `downcast_ref::<T>().unwrap()` | `kernel/core/src/process/posix_thread/posix_thread_ext.rs` (`as_posix_thread().unwrap()` is used ~150 times), `kernel/core/src/fs/fs_impls/procfs/template/file.rs:34` (`fs.downcast_ref::<ProcFs>().unwrap()`), `kernel/core/src/fs/fs_impls/cgroupfs/controller/mod.rs:461` | dynamic type tag of a `dyn Any` / trait object is known from how the object was built |
| P07 | `Weak::upgrade().unwrap()` | self-weak made by `Arc::new_cyclic`: `kernel/core/src/fs/vfs/path/dentry.rs:286-289` (`fn this(&self)`); back-pointer to owner: `kernel/core/src/fs/fs_impls/devpts/slave.rs:150` | ownership structure: referent is alive whenever `&self` exists / child never outlives parent |
| P08 | Init-once global: `ONCE.get().unwrap()` | `kernel/core/src/device/misc/hwrng.rs:39` (`MISC_MAJOR.get().unwrap()`), `kernel/core/src/time/clocks/system_wide.rs:282` | boot phase: global was initialised before any code that reads it can run (monotonic fact) |
| P09 | Execution-context fact: `Task::current().unwrap()` | `kernel/core/src/process/posix_thread/robust_list.rs:145`, `kernel/core/src/fs/fs_impls/cgroupfs/fs.rs:69` (`as_thread_local().unwrap()`) | ambient context: code runs in task context / in a POSIX thread |
| P10 | `RefCell` dynamic borrow | `kernel/core/src/process/posix_thread/thread_local.rs` (`self.fs.borrow()`, `borrow_mut()`), callers in `kernel/core/src/fs` and `kernel/core/src/syscall` | no overlapping (re-entrant) borrow of the same cell on this thread |
| P11 | Collection invariant behind a lock | `kernel/core/src/process/process/timer_manager.rs:185-210` (`timers[timer_id]` under a mutex), `kernel/core/src/vm/page_cache/vmo/mod.rs:895-905` (`page_batch.last().unwrap()`) | invariant on lock-protected data (non-empty, id < len) that every critical section preserves |
| P12 | OSTD API precondition | `kernel/libs/ring-buffer/src/lib.rs:300-340, 390-430` (`segment.write_slice(off, ..).unwrap()`, `reader.read_val().unwrap()`), OSTD docs `# Panics` sections e.g. in `ostd/src/mm/io.rs`, `ostd/src/mm/frame/segment.rs` | contract of a function in another crate (offset/len within the segment) |
| P13 | Explicit `assert!` of a caller obligation | `kernel/core/src/process/execve.rs:290-300` (`assert!(tasks.has_exited_main())`), `kernel/core/src/fs/fs_impls/ramfs/fs.rs:480-490` (`assert!(idx >= NUM_SPECIAL_ENTRIES)`) | function precondition that every caller must establish |
| P14 | `unreachable!()` / fallible conversion known to succeed | `kernel/core/src/device/tty/vt/manager/mod.rs:300-312` (`VtIndex::new((i + 1) as u8).unwrap()` inside a bounded loop); `match x & 0b11 { 0..=3 => .., _ => unreachable!() }` style code (grep `unreachable!` in `kernel/core/src`) | arithmetic range facts |
| P15 | Trait-object dispatch | calls through `Arc<dyn Inode>`, `&dyn FileLike`, `dyn FileSystem` (`kernel/core/src/fs/vfs/inode.rs`, `kernel/core/src/fs/file/file_like.rs`) | every implementation of the trait method satisfies the trait-level panic contract |
| P16 | Closures and iterator adaptors | `kernel/core/src/fs/initramfs.rs:270` (`buf[pos..].iter().position(|&b| b == 0).unwrap()`), `.iter().map(|i| table[*i])`, `for i in 0..n { v[i] }` | higher-order: contract of closure + iterator library spec |
| P17 | Integer / slice→array conversions | grep `try_into().unwrap()` and `try_from(..).unwrap()` in `kernel/core/src` (e.g. `buf[0..4].try_into().unwrap()`, `usize::try_from(x).unwrap()`) | length/range facts |
| P18 | Time arithmetic | grep `Duration` in `kernel/core/src/time` and `kernel/core/src/process` : `a - b` on `Duration` panics on underflow *even in release*; `checked_sub(..).unwrap()`, `Duration::new(secs, nanos)` | ordering facts (monotonic clock: `now >= start`) |
| P19 | Strings and formatting | `format!`, `to_string()`, `alloc::fmt::format` (panics if a `Display` impl returns `Err`), `&s[..n]` on `str` (char boundary), `str::from_utf8(..).unwrap()` | library contracts; `Display` impls never fail |
| P20 | Sleep in atomic context | OSTD panics if a function that may sleep is called while preemption is disabled / a spin lock is held: see `ostd/src/task/atomic_mode.rs` (`might_sleep`), `ostd/src/sync/` (`SpinLock`, `Mutex`, `WaitQueue`) | ambient context effect: "may sleep" must not be called with a nonzero preemption-guard count |

Assumptions of the overall project (apply to every pattern):
* no undefined behaviour (kernel code is safe Rust on top of a sound `ostd`);
* release build: `+`, `-`, `*` on integers **wrap silently** (no overflow panic) — so a verifier must
  not assume `a + 1 > a`; but `/` and `%` by zero, out-of-bounds indexing, `unwrap` on `None`, etc. do panic;
* memory allocation never fails; no stack overflow.
