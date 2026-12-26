# Task: write MiniAsterinas, a small Linux-compatible kernel on OSTD

You are in the directory of a new Rust kernel, **MiniAsterinas**. It is a much smaller rewrite of
Asterinas. Today `kernel/src/lib.rs` prints one line and powers off. Write the kernel.

* `asterinas/` is a read-only checkout of Asterinas. `asterinas/ostd` is the framework the kernel is
  built on; never change anything below `asterinas/`. `asterinas/kernel/core/src` is the full kernel:
  take its design, data structures and code and simplify them. Read it before you invent something.
* Write in the style of Asterinas: safe Rust only (`#![deny(unsafe_code)]`), `Result<T>` with an
  `Error`/`Errno`, `return_errno!`, small modules, doc comments on non-obvious items, SPDX header.
  Write it as an experienced Asterinas developer would write ordinary kernel code.
* **Size**: at most 6,000 lines of Rust under `kernel/src`, not counting blank and comment lines.
  Aim for 5,000–5,500. Do not compress the code to meet the target (rustfmt decides the layout);
  leave features out instead.
* Dependencies: `ostd` and the small crates from the Asterinas tree or already used by it
  (`bitflags`, `align_ext`, `ostd-pod`, `int-to-c-enum`, `spin`, ...). Prefer few. No hashbrown: use `BTreeMap`.
* Single CPU is enough at run time, but the code must be correct under preemption and must use
  proper locking (`SpinLock`, `Mutex`, `RwMutex`), as if there were several CPUs.

## What the kernel supports

* Boot: multiboot information from OSTD. The command line is `init=/init -- arg1 arg2 ...`; unpack
  the cpio (newc) initramfs into the ramfs, start `/init` as process 1 with its arguments, stdin,
  stdout and stderr on the console (output through OSTD's console; input returns end of file).
  When process 1 exits, power off with `ExitCode::Success` if its status is 0, else `Failure`.
* Memory: VMAs in a `BTreeMap`, demand paging, copy-on-write fork, anonymous memory, private and
  shared file mappings (ramfs files keep their pages, so shared mappings work across processes),
  `mprotect`, `munmap`, `mremap`, `brk`, stack growth or a fixed large stack. A bad access becomes SIGSEGV
  (or SIGBUS beyond the end of a file).
* Programs: static and dynamic (`PT_INTERP`) ELF64, PIE and non-PIE, auxiliary vector, `#!` scripts.
* Processes and threads: `clone` with the flags that glibc's pthread uses, `clone3` in the same
  subset, `fork`, `vfork`, `execve`, `execveat`, `exit`, `exit_group`, `wait4`, `waitid`, process
  groups and sessions, futexes (wait, wake, requeue, bitset; private and shared), robust list and
  `clear_child_tid`, orphans adopted by process 1.
* Signals: actions, masks, queues, `SA_SIGINFO`, `SA_RESTART`, `SA_NODEFER`, `SA_RESETHAND`,
  `SA_ONSTACK`, stop and continue, `sigreturn` with the floating-point state, faults
  as signals, `rt_sigpending`, `rt_sigsuspend`, `rt_sigtimedwait` if it is cheap.
* Files: an in-memory file system (regular files, directories, symbolic links, FIFOs), with `/dev/null`,
  `/dev/zero`, `/dev/full`, `/dev/tty` or `/dev/console`, `/dev/random`, `/dev/urandom`; permission checks for owner, group and others with
  uid, gid, effective ids; `O_APPEND`, `O_TRUNC`, `O_EXCL`, `O_DIRECTORY`, `O_NOFOLLOW`, `O_CLOEXEC`,
  `O_NONBLOCK`; pipes; `eventfd`; `poll`; file times.
* Time: `clock_gettime` for the usual clocks, `nanosleep`, `clock_nanosleep`, `alarm`, `setitimer(ITIMER_REAL)`.

System calls to implement (about 110; leave out what does not fit, last ones first):
read write open openat close stat fstat lstat newfstatat statx lseek mmap mprotect munmap brk mremap
madvise msync rt_sigaction rt_sigprocmask rt_sigreturn rt_sigpending rt_sigsuspend sigaltstack ioctl
pread64 pwrite64 readv writev access faccessat faccessat2 pipe pipe2 poll ppoll dup dup2 dup3 fcntl
sched_yield nanosleep clock_nanosleep clock_gettime clock_getres gettimeofday time times getrusage
getpid getppid gettid getuid geteuid getgid getegid setuid setgid setresuid setresgid setreuid
setregid getresuid getresgid setpgid getpgid getpgrp setsid getsid clone clone3 fork vfork execve execveat exit exit_group wait4 waitid
kill tkill tgkill pause alarm setitimer getitimer uname sysinfo getrlimit setrlimit prlimit64 umask
getcwd chdir fchdir mkdir mkdirat rmdir creat link linkat unlink unlinkat symlink symlinkat readlink
readlinkat rename renameat renameat2 chmod fchmod fchmodat chown fchown lchown fchownat truncate ftruncate getdents64 fsync
fdatasync sync futex set_tid_address set_robust_list arch_prctl getrandom eventfd eventfd2
prctl(PR_SET_NAME, PR_GET_NAME, PR_SET_PDEATHSIG, PR_GET_PDEATHSIG) getcpu personality.
Any other number returns ENOSYS.

Left out on purpose: networking, block devices, any on-disk file system, mounts, namespaces, cgroups, ptrace,
capabilities, `/proc`, `/sys`, epoll, terminals, System V IPC, SMP start-up. (A tiny `/proc/self/exe`-like
link is acceptable only if a dynamic program needs it.)

## Suggested layout (adapt it if you have a reason)

`lib.rs`, `error.rs`, `prelude.rs`, `syscall/` (dispatch, plus files grouped by topic, not one per call),
`process/` (process, thread, clone, exec, elf, exit/wait, credentials, pid table), `signal/`,
`vm/` (vmar, page fault, user-space access), `fs/` (ramfs, path lookup, file table, cpio, pipe, devices, eventfd),
`time.rs`, `futex.rs`, `sched.rs` (inject a simple round-robin or multi-level scheduler: see
`asterinas/kernel/core/src/sched` and OSTD's `task::scheduler`).

## Building and testing

```
export PATH=$PWD/.osdk/bin:/nix/store/45vw46wrjpz3nnq4vcr2am24caydwls0-qemu-10.2.1/bin:$PATH
export VDSO_LIBRARY_DIR=/root/linux_vdso CARGO_NET_OFFLINE=true
(cd kernel && cargo osdk build --release)
scripts/run.py regression --shards 6 --timeout 120        # all regression tests
scripts/run.py regression --filter process/wait4 -v       # one test, with its output
scripts/run.py ltp --shards 6 --timeout 250
```

You have no KVM, so `run.py` uses software emulation; a boot takes less than a second.
`tests/regression.list` holds unmodified programs of the Asterinas regression suite (sources in
`asterinas/test/initramfs/src/regression`), `tests/ltp.list` LTP tests that Asterinas passes.
`build/*.cpio` are already built; do not change the tests, the lists or the scripts (tell me if you find a bug in them).
The network is off. Keep temporary files out of the source tree.

Work in stages and keep the kernel booting after each: (1) boot, ramfs, exec and output of
`hello_world/in_c/hello`; (2) memory and fork/wait; (3) files; (4) signals and threads; (5) the rest.
Then work through the failing regression tests, then the LTP tests, in the order of what is
cheapest per line of code. Tests that need a left-out feature may fail. Never special-case a test.
Run `cargo fmt` at the end; the build must have no warnings.

Do not commit. You have a lot of time: do not stop at the first working version. Before you
finish, write `NOTES-phase1.md` with: the module map with line counts, the list of implemented system calls,
test results (which tests fail and why), known deviations from Linux, and anything unfinished.
