# MiniAsterinas

A small Linux-compatible kernel in safe Rust on OSTD, written to try the design of this book on a
whole kernel that runs real programs. It is a much smaller rewrite of Asterinas.

* **Size**: 5,949 lines of Rust at the end of Phase 1 and 6,435 at the end of Phase 3 (third attempt), without blank and comment lines (6,979 with them).
  No `unsafe`, except for the entry point that a macro of OSTD generates.
* **Interface**: 151 x86-64 system calls: files, directories, links, pipes, FIFOs, eventfd, record locks, memory
  mappings with demand paging and copy-on-write, processes, threads, futexes, signals, timers,
  credentials, sessions, a small `/proc`. It runs static and dynamically linked ELF programs.
* **Left out**: networking, block devices, on-disk file systems, mounts, namespaces, capabilities,
  terminals, epoll, start-up of further processors.

| Test suite | Pass | Fail | Skipped by the test | Total |
|---|---:|---:|---:|---:|
| Asterinas regression programs, unmodified | 64 | 8 | 0 | 72 |
| LTP system-call tests | 304 | 24 | 3 | 331 |

The regression list has the programs that concern features of this kernel; a few of them also test
things it lacks, and those fail. The LTP list has every test of the implemented system calls that
Asterinas itself enables. The results are the same in three runs, and the same after Phase 3. `NOTES-phase1.md` gives the
reason for each failure as its author understood it. Its numbers are from before the last round of Phase 1 (63 and 302 passed).

## The experiment

1. **Phase 1**: write the kernel. The brief (`briefs/phase1-kernel.md`) asks for ordinary kernel code
   and does not mention panics.
2. **Phase 2**: find and fix panics by review and by random testing.
3. **Phase 3**: prove with the design of this book that no panic is left, and record what the proof finds that Phase 2 missed.
   `proof/README.md` has the result and what it assumes.

`panics/` has the record of every bug and the rules for counting them.

## Building and running

```
scripts/setup.sh                       # fetches the pinned Asterinas tree and builds cargo-osdk
LTP_DIR=<LTP installation> scripts/build_tests.sh    # without LTP_DIR, only the regression suite is built
export PATH=$PWD/.osdk/bin:$PATH VDSO_LIBRARY_DIR=<checkout of asterinas/linux_vdso>
(cd kernel && cargo osdk build --release)
scripts/run.py regression --expect tests/regression.expected
scripts/run.py ltp --expect tests/ltp.expected
```

`run.py` needs `qemu-system-x86_64` (10.2.1 was used). It uses KVM if it is available and splits a suite over several
virtual machines; each suite takes about 25 seconds.
