# Task: second pass on MiniAsterinas

The kernel in `kernel/src` (4,623 lines, 142 system calls) boots and passes 57 of 72 regression tests and
34 of 331 LTP tests. Read `briefs/phase1-kernel.md` (all its rules still hold: safe Rust, `asterinas/` is read-only,
at most 6,000 non-blank non-comment lines, never special-case a test, do not commit) and `NOTES-phase1.md`.
The test list and fixtures were corrected since then (arguments for `fdatasync`, `/etc/passwd`, `/ext2`);
`build/*.cpio` are rebuilt.

Do this, in this order:

1. **Replace busy waiting by blocking.** Pipes, FIFOs, eventfd, poll, futexes, wait4/waitid, vfork, stop/continue,
   sleeps, `pause`, `rt_sigsuspend`, `rt_sigtimedwait` spin on `yield_now` today. Use OSTD's `WaitQueue`/`Waiter`/`Waker` as
   Asterinas does, with a timer queue driven by the timer interrupt for timeouts and interval timers, and wake a blocked thread
   when a signal arrives. No lost wake-ups: register before you check. The interrupt handler must not take sleeping locks.
2. **Name the constants.** Replace raw numbers such as `0o100000`, `0x200000`, `flags & 0x40` by named constants, enums or
   `bitflags` types, as Asterinas does (`InodeType`, `StatusFlags`, `AccessMode`, `MmapFlags`, `VmPerms`, `CloneFlags`,
   `SigNum`, ...). Put a blank line between items and give modules, types and non-obvious functions a doc comment.
3. **A small `/proc`** (about 200 lines): `/proc/meminfo` (true values from OSTD's memory information), `/proc/cpuinfo`, `/proc/mounts` and `/proc/self/mountinfo` (the ramfs),
   `/proc/self` and `/proc/thread-self` (links), `/proc/[pid]/{stat,status,comm,cmdline,exe,cwd,maps,fd/}`,
   `/proc/sys/kernel/{pid_max,tainted,threads-max}`, `/proc/sys/vm/mmap_min_addr`. Contents are generated
   from the kernel's state when the file is opened. The LTP harness needs `/proc/meminfo` first; 285 tests stop there.
4. **Work through the failing tests**, the regression suite first, then LTP, cheapest fix per line first: errno and argument
   checks, `mremap`, `sigaltstack`, child subreaper, `rt_sigtimedwait`, `CLONE_FS`, supplementary groups, resource limits (`RLIMIT_NOFILE`, `RLIMIT_FSIZE`),
   sticky directories and link counts, CPU time in `getrusage`/`times`, unlinked open directories, `timer_create` if it is cheap.
   POSIX record locks (`fcntl` `F_SETLK`) and `flock` only if lines remain. Expect most LTP tests to pass.
   Leave out: epoll, sockets, capabilities, pseudo-terminals, cgroups, `/sys`.
5. `cargo fmt`; build without warnings; rewrite `NOTES-phase1.md` as a short document (at most 150 lines): module map with
   line counts, system calls, results, the failing tests with reasons, deviations from Linux, unfinished work.

Measure lines with: `find kernel/src -name '*.rs' | xargs cat | grep -v '^\s*$' | grep -v '^\s*//' | wc -l`.
Keep the total at or below 6,000; if you reach it, stop adding features. Commands for building and testing are in the first
brief. The suites may be run together (`--shards 4` each).
