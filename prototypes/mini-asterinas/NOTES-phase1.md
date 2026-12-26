<!-- SPDX-License-Identifier: MPL-2.0 -->
# MiniAsterinas: implementation notes at the end of Phase 1

Safe Rust only (`#![deny(unsafe_code)]`); no commits. The reference `asterinas/` tree, supplied tests, lists, scripts and fixtures were not edited.

## Build and size

- `cargo fmt --all --check`: passed.
- `(cd kernel && cargo osdk build --release)`: passed without warnings.
- **5,949 nonblank, noncomment Rust lines**, measured with the requested command; ceiling 6,000.
- Added the existing OSDK frame-allocator dependency to report actual free memory. Other direct dependencies remain OSTD, ostd-pod and spin.
- Final suite results: **regression 63 passed / 9 failed / 0 skipped (72 total); LTP 302 passed / 26 failed / 3 skipped (331 total)**. QEMU TCG, one CPU per VM, four shards per suite, regression timeout 120 s and LTP timeout 250 s.
- Validation archive: `/root/no-panic-tools/mini-runs/mini-asterinas-phase2-20261226`.

## Module map

| Module under kernel/src | Lines | Responsibility |
|---|---:|---|
| `abi.rs` | 76 | Named Linux ABI constants |
| `error.rs` | 60 | Errno and Result boundary |
| `fs/cpio.rs` | 58 | Checked newc unpacking and hard links |
| `fs/file.rs` | 231 | Open descriptions, descriptors, limits and devices |
| `fs/locks.rs` | 195 | POSIX record locks, deadlock checks and flock |
| `fs/mod.rs` | 335 | Ramfs nodes, namespace, path resolution and permissions |
| `fs/proc.rs` | 298 | Open-time proc snapshots, task/fd directories and magic links |
| `fs/stream.rs` | 218 | Pipes, FIFOs and event counters |
| `futex.rs` | 167 | Wait/wake/requeue/bitsets and robust-list cleanup |
| `lib.rs` | 33 | OSTD entry and boot task |
| `prelude.rs` | 18 | Shared imports |
| `process/elf.rs` | 291 | ELF64, interpreters, scripts, stack and auxiliary vector |
| `process/mod.rs` | 668 | Processes, threads, clone/exec, adoption, exit/wait, CLONE_FS |
| `sched.rs` | 105 | Round-robin queues and halting idle task |
| `signal.rs` | 518 | Masks, queues, delivery, restart and alternate-stack frames |
| `syscall/files.rs` | 763 | Metadata, directory enumeration and readiness |
| `syscall/misc.rs` | 254 | Credentials, groups, resource limits and compatibility calls |
| `syscall/mod.rs` | 555 | Dispatch, user I/O, VM and process entry points |
| `time.rs` | 413 | Interrupt deadlines, deferred timer delivery and CPU accounting |
| `vm/mod.rs` | 643 | VMAs, demand paging, COW, shared pages and remapping |
| `wait.rs` | 50 | Scoped waiter registrations and state notifications |
| **Total** | **5949** | |

## Implemented entry points

151 x86-64 syscall numbers; listed interfaces have the limitations below. Unsupported numbers return ENOSYS.

```text
read, write, open, close, stat, fstat, lstat, poll, lseek, mmap, mprotect, munmap, brk, rt_sigaction,
rt_sigprocmask, rt_sigreturn, ioctl, pread64, pwrite64, readv, writev, access, pipe, sched_yield, mremap, msync,
madvise, dup, dup2, pause, nanosleep, getitimer, alarm, setitimer, getpid, clone, fork, vfork, execve, exit, wait4,
kill, uname, fcntl, flock, fsync, fdatasync, truncate, ftruncate, getcwd, chdir, fchdir, rename, mkdir, rmdir,
creat, link, unlink, symlink, readlink, chmod, fchmod, chown, fchown, lchown, umask, gettimeofday, getrlimit,
getrusage, sysinfo, times, getuid, getgid, setuid, setgid, geteuid, getegid, setpgid, getppid, getpgrp, setsid,
setreuid, setregid, getgroups, setgroups, setresuid, getresuid, setresgid, getresgid, getpgid, getsid,
rt_sigpending, rt_sigtimedwait, rt_sigsuspend, sigaltstack, mknod, personality, statfs, fstatfs, prctl, arch_prctl,
setrlimit, sync, gettid, tkill, time, futex, getdents64, set_tid_address, timer_create, timer_settime,
timer_gettime, timer_getoverrun, timer_delete, clock_gettime, clock_getres, clock_nanosleep, exit_group, tgkill,
waitid, openat, mkdirat, mknodat, fchownat, newfstatat, unlinkat, renameat, linkat, symlinkat, readlinkat,
fchmodat, faccessat, ppoll, set_robust_list, utimensat, eventfd, eventfd2, dup3, pipe2, preadv, pwritev, prlimit64,
syncfs, getcpu, renameat2, getrandom, memfd_create, execveat, statx, clone3, faccessat2
```

## Blocking and ownership

Every blocking operation registers an OSTD Waker before inspecting its condition. Registrations are scoped and removed on return; signal delivery wakes registered sleepers. Pipes, FIFO open, eventfd, poll/ppoll, futexes, wait4/waitid, vfork, exec sibling draining, stopped threads, sleeps, pause and signal waits park through OSTD Waiter. Only the actual sched_yield syscall calls yield_now.

The event registry is deliberately global: unrelated state changes may wake a task, which rechecks its condition. This is correct but less scalable than per-object queues. Timeout registrations enter an ordered deadline map. Timer interrupts use IRQ-disabled spin locks, atomics and wakers; signal delivery and retired-waker destruction run in a WaitQueue-driven worker. The idle task uses OSTD halt_cpu, rather than leaving the scheduler retrying with no runnable task.

ITIMER_REAL/VIRTUAL/PROF and basic realtime/monotonic POSIX signal timers use the same timer machinery. CPU time is charged to the running thread/process in 1 ms ticks; idle time is separate. Process resource limits are inherited, NOFILE constrains descriptor allocation, and FSIZE limits writes/truncation with SIGXFSZ.

CLONE_FS shares cwd inode identity and umask. Supplementary groups participate in permission checks. Subreapers adopt orphan descendants. Nonleader exec takes the process's TID. Record locks are process-owned, split on replacement/unlock, released by close/exit, and support blocking plus wait-cycle detection. flock locks belong to open descriptions.

Procfs snapshots include the requested files plus uptime and task directories. meminfo uses OSTD's usable boot regions and the installed frame allocator's free-byte counter. The proc module is larger than the approximate 200-line suggestion because it also supplies task enumeration, descriptor magic links and status formatting. It remains within the overall ceiling.

## Failing regressions

| Test | Reason |
|---|---|
| `fs/empty_write/empty_write` | Requires excluded sysfs and cgroups. |
| `io/epoll/poll_err` | select is absent; poll checks pass. |
| `io/file_io/access_err` | fallocate and capability APIs are absent; directory SEEK_END semantics remain incomplete. |
| `io/file_io/iovec_err` | preadv2/pwritev2 are absent; socket message APIs are excluded. |
| `memory/mmap/mmap_and_mremap` | Missing `/bin/sh` fixture causes the failure-side-effect subtest to cascade; other remap subtests pass. Failure-side-effect semantics still need independent validation. |
| `memory/mmap/rev_map_tmpfs` | Truncation/reverse-mapping checks fail; this fixture expects the Asterinas SIGSEGV deviation after truncation, while MiniAsterinas sends Linux SIGBUS (exit 135). |
| `process/job_control` | Requires excluded pseudo-terminals. |
| `process/signal/fault_signals` | Stack-segment exception case expects SIGBUS; observed signal differs under QEMU. Unresolved. |
| `process/signal/syscall_restart` | Socketpair/setsockopt cases are excluded; pipe, poll and futex cases pass. |

## Failing and skipped LTP tests

| Tests | Reason |
|---|---|
| `access02`, `setrlimit04` | Missing executable fixtures: `/bin/sh` (script interpreter) and `/bin/true`, respectively. |
| `chdir01`, `chmod06`, `fchmod06`, `link08`, `rename01`, `rename03`, `rename04`, `rename05`, `rename06`, `rename07`, `rename08`, `rename10`, `rename12`, `rename13`, `rename15`, `unlink10` | Block-device/mount setup is outside the ramfs kernel's scope. |
| `close01`, `fsync03`, `ftruncate03`, `ftruncate03_64` | Require excluded sockets. |
| `clone304` | Requires unshare/namespaces. |
| `sysinfo01` | Requires `/proc/loadavg`, which is not implemented. |
| `fcntl14`, `fcntl14_64` | Harness timeout during 5,000 randomized fork/record-lock operations under TCG; both later print that all 5,000 operations passed. Performance and timeout cleanup remain unfinished. |

Skipped: `mremap07` (userfaultfd), `prctl02` (capget), `prctl07` (ambient capabilities).

No kernel panics occurred in the eight final shard logs. The supplied fixtures were left unchanged; missing `/bin/sh` and `/bin/true` are reported here for the harness maintainer.

## Linux deviations and unfinished work

- Excluded: sockets/networking, epoll, capabilities, PTYs, cgroups, sysfs, namespaces, block storage and real mounts. select, fallocate and preadv2/pwritev2 remain absent.
- The kernel is x86-64 only; AP startup and SMP execution were not tested. Shared state uses locks, but namespace traversal and concurrent rename/open semantics are still simpler than Linux dentries.
- Proc stat/status expose a subset of Linux accounting fields; unsupported stat fields are zero. Snapshot inodes do not have stable proc inode numbers, and proc access controls are incomplete. No loadavg, kernel config or oom_score_adj files. Generic cpuinfo identifies x86-64 and calibrated frequency rather than all CPUID fields.
- Realtime uses a fixed epoch plus monotonic time. CPU accounting has tick resolution; wait4's rusage output remains zero and full RSS/fault/I/O accounting is absent. CPU-clock nanosleep is unsupported. POSIX timers support SIGEV_SIGNAL/NONE on realtime/monotonic clocks; timer_getoverrun returns zero and SI_TIMER metadata is incomplete.
- Signal queues are bounded. Complete Linux autoreaping, SIGCHLD siginfo, realtime overflow reporting and all syscall restart classes remain unfinished. Futex PI, WAKE_OP and complete robust-list pending-operation recovery are absent.
- The VM keeps fixed ELF/interpreter/stack bases, no ASLR or vDSO, and an 8 MiB initial stack. Some mremap failure side effects, zero-length shared remap aliases, madvise and reverse-mapping edge cases remain incomplete.
- Ramfs paths are UTF-8. Cwd retains inode identity and detects unlink, but renamed directory descriptors still carry path strings; getdents uses an open-description snapshot. Timestamp accounting for mapped writes and some sticky/set-ID/permission edge cases are incomplete. memfd_create supports ordinary unsealed ramfs files, not sealing or huge pages.
- Only NOFILE and FSIZE resource limits are enforced; other limits are stored. Credentials and file tables are process-wide; cross-process shared signal actions/filesystem contexts are not fully unshared by exec.
- Console input is EOF, terminal ioctls are minimal, and random bytes require OSTD hardware RNG. A single syscall bounce buffer is limited to 1 MiB.

No behavior depends on a test name, executable name, argv or test-list entry. Missing fixtures were reported rather than synthesized in the kernel.
