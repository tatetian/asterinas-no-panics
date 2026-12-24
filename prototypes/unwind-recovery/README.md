# Recovering from panics by unwinding: measurements

Would a kernel that recovers from panics be good enough, so that proving panic freedom
is unnecessary? This directory holds the experiments behind the book chapter "Recover
from Panics, or Prevent Them?" and Appendix J.

Kernel: Asterinas at commit `b995536e3`, release build, tool chain `nightly-2026-11-16`,
QEMU 10.2.1 with KVM, one virtual CPU. Host: 8-CPU Intel Xeon E3-1270 v6.

## Results in brief

| Question | Result |
|---|---|
| Is a release kernel built with unwinding today? | No. Its image has no cleanup code (`.gcc_except_table` is empty). |
| Does the kernel boot when built with unwinding? | Not with the release stack size of 8 pages. It boots with 16 and not with 14 (15 was not tried). The kernel without unwinding boots with 4. |
| Why the larger stack? | `aster_core::fs::initramfs::init_in_first_kthread` reserves 54,120 bytes of stack instead of 10,824. |
| How much slower is `getppid`? | 4.5 to 5.2 ns (6.5 to 7.6%) in two pairs of builds: 73.25 against 68.10 ns with the kernels built in different directories, 72.55 against 68.10 ns with both built in one. The same sources built in two directories differ by 0.7 to 1.0 ns. |
| How much larger is the kernel? | Code +16.6%; everything loaded into memory +20.1% (6.23 MB to 7.48 MB). |
| What does recovery as written do with a panic? | Of nine injected panics: five leave a thread that neither runs nor exits, one stops a kernel thread, three power the machine off. |
| What does an improved recovery do? | Of the nine: four end with one process killed cleanly, two with no effect the test can see. A rename leaves a file in neither directory; a panic in the first of three expired timers leaves all three sleepers asleep past their deadline; a panic escaping a destructor during unwinding powers the machine off. |

## Layout

| Path | Content |
|---|---|
| `bench/` | `bench.sh` (build one kernel, run the benchmark once), `series.sh` (twelve interleaved rounds), `summarize.py`, `results.md`, `results-same-directory.md`, `results.json`, `enable-unwinding.patch`, cleaned serial logs of every run in `logs/`, and in `images/` the section and segment tables and checksums of the measured kernel images |
| `stack/` | `frames.py` (stack reservation of every function, read from two kernel images), `frames-output.txt`, `frames-summary.json`, `prologues.txt` (first instructions of the function with the largest growth, in both images) |
| `fault-injection/` | `kernel.patch` (injection points and the improved recovery), `fi.c` (test program), `pack.sh`, `run-fi.sh`, one cleaned serial log per scenario and mode in `logs/` |
| `double-panic/` | A host program that panics in a destructor during unwinding, and its output |
| `survey/` | The brief given to a second AI system (OpenAI Codex) and its report on what recovery would and would not cover, with a file and line for every claim |
| `review/` | Two independent reviews of the chapter and appendix (a fact-check against the artefacts, and a review by a "Rust kernel expert" persona), each with the brief it was given. The published text is the one corrected after them |
| `clean_log.py` | Strips terminal escape sequences and the boot logo from a serial log |
| `environment.txt` | CPU, host kernel, QEMU and tool-chain versions of the machine, recorded after the runs |

## The three kernels

| Label in the logs | Sources | Build |
|---|---|---|
| `abort8` | unmodified | `make run_kernel RELEASE=1`: aborts on panic, 8-page kernel stacks |
| `abort16` | unmodified | the same with `OSTD_TASK_STACK_SIZE_IN_PAGES=16` |
| `unwind16` | `bench/enable-unwinding.patch` (four lines in `OSDK.toml`) | compiled with `-C panic=unwind`, 16-page kernel stacks |

Setting `RUSTFLAGS` in the environment does not work: OSDK ignores it for the kernel that
`cargo osdk run` builds. The logs `flag-ignored-*.txt` are two such builds; their images
contain no cleanup code.

## The benchmark

`lat_syscall null` from LMbench, which the kernel's benchmark suite calls
`lmbench/process_getppid_lat`. Each run boots the kernel and runs it once.

First series (`bench/series.sh`; logs `abort8-*`, `abort16-*`, `unwind16-*`): three
kernels in three directories, twelve interleaved rounds.

| Kernel | Runs | Median | Lowest | Highest |
|---|--:|--:|--:|--:|
| `abort8` | 12 | 67.40 ns | 67.2 ns | 67.9 ns |
| `abort16` | 12 | 68.10 ns | 67.8 ns | 68.7 ns |
| `unwind16` | 12 | 73.25 ns | 72.9 ns | 74.0 ns |

In every round `unwind16` was between 4.7 and 5.7 ns slower than `abort16`.

Second series (logs `sd-*`): the three configurations built one after the other in the
directory of `abort16`, six runs each, every run followed by a run of the `abort8` kernel
of the first series as a reference (`sd-ref1-*`, `sd-ref2-*`, `sd-ref3-*`).

| Kernel, built in one directory | Runs | Median | Lowest | Highest | Reference in the same rounds |
|---|--:|--:|--:|--:|--:|
| aborts, 8 pages (`sd-pristine8`) | 6 | 68.60 ns | 68.3 ns | 69.3 ns | 67.75 ns |
| aborts, 16 pages (`sd-abort16`) | 6 | 68.10 ns | 67.7 ns | 68.4 ns | 67.40 ns |
| unwinds, 16 pages (`sd-unwind16`) | 6 | 72.55 ns | 72.3 ns | 72.7 ns | 67.45 ns |

So unwinding costs 4.45 ns (6.5%) within one directory and 5.15 ns (7.6%) across two.
The build directory alone accounts for 0.7 to 1.0 ns: `sd-pristine8` and `abort8` are
the same sources and the same configuration. The stack size has no measurable cost.

A side measurement: the `release-lto` profile (full link-time optimisation, aborts on
panic; logs `lto8-*`) gave 68.7 ns against 67.3 ns for the release profile run alongside
it (`abort8b-*`), eight rounds each, in two directories. Given the above, that
difference is too small to interpret.

## Image sections

| | `abort16` | `unwind16` |
|---|--:|--:|
| `.text` | 4,579,015 | 5,339,725 |
| `.eh_frame` + `.eh_frame_hdr` | 565,820 | 752,120 |
| `.gcc_except_table` | 0 | 303,444 |
| Sum of the memory sizes of the loadable segments | 6,225,304 | 7,478,334 |
| Image file | 8,561,928 | 10,356,368 |
| Calls to `_Unwind_Resume` | 0 | 6,140 |
| Call instructions | 52,300 | 83,017 |

## Stack

`stack/frames.py` reads, for every function, the stack reservation in its first
instructions, including stack probes. It stops at the first instruction it does not
recognise, so a function that reserves its stack later is counted with less than it uses
or with zero. The numbers compare two images by one rule; they are not exact frame sizes.

| | Without unwinding | With unwinding |
|---|--:|--:|
| `init_in_first_kthread` | 10,824 | 54,120 |
| `NvmeBlockDevice::init` | 8,376 | 28,808 |
| `do_execve_no_return` | 4,328 | 6,440 |
| `clone_child` | 3,672 | 5,736 |
| Functions reserving 16 KB or more | 7 | 12 |
| Sum over all functions | 1,022,423 | 1,259,840 |

Boot results by stack size are in `bench/logs/abort-stack{4,6}.txt` and
`bench/logs/unwind-stack{12,13-b,14-b,16,64}.txt`, and `unwind-build.txt` for 8 pages.
With 13 pages or fewer the unwinding kernel stops before `init_in_first_kthread` prints
its first message; with 14 it stops after that message. This matches a frame of 54,120
bytes (13.2 pages).

## Fault injection

`kernel.patch` adds, to a kernel built with unwinding and with `PANIC_ON_OOPS` off:

* five injection points, armed from user space through an otherwise unused `prctl`
  option and firing once: in `getppid`; between the two steps of a cross-directory
  rename in ramfs; in the timer softirq handler; in the first of three or more timers
  that expire together; and in a destructor on the stack of `getppid`;
* a recovery level, set the same way:
  * 0: the kernel's source as it is;
  * 1: a panic in a system call is caught at the system call and the process is killed
    with `do_exit_group`; the timer softirq handler runs under a catch point;
  * 2: in addition, every expired timer runs under its own catch point;
* a log line that names the thread a caught panic was charged to.

`fi.c` runs one scenario per boot as the init process and prints a `RESULT` line.

| Scenario | Level 0 | Level 1 | Level 2 |
|---|---|---|---|
| `s_none` (no panic) | ok | ok | ok |
| `s_wait` | parent never notified | child killed, parent notified | as level 1 |
| `s_vfork` | parent stuck, `SIGKILL` has no effect | parent resumes | as level 1 |
| `s_thread` | process can no longer exit | whole process killed | as level 1 |
| `s_pipe` | no end-of-file | end-of-file | as level 1 |
| `s_rename` | caller abandoned; file in neither listing, lookup by name still succeeds | caller killed; same file state | as level 1 |
| `s_timer_victim` | charged to a kernel thread, which stops; the computing process survives | caught; the computing process survives | as level 1 |
| `s_timer_idle` | machine powers off | caught; the check at the end passes | as level 1 |
| `s_batch` | machine powers off | 0 of 3 sleepers wake up on time; all three can be killed | 2 of 3 wake up on time |
| `s_double` | machine powers off | machine powers off | machine powers off |

All 30 combinations were run once with the kernel built from `kernel.patch`; `s_batch`
was run three times at levels 1 and 2 (logs `-r2`, `-r3`) with the same result. The
check at the end of every scenario creates a process, lets it call `getppid` and exit,
and reaps it.

## Commands

The scripts contain the paths of the machine the experiments ran on (`/root/no-panic-tools/...`,
a QEMU in the Nix store, a vDSO directory, an OVMF directory). Adjust them first.

```sh
# 1. Three copies of the kernel tree at commit b995536e3
git -C <asterinas> archive b995536e3 | tar -x -C <abort-tree>      # likewise <unwind-tree>, <fi-tree>
git -C <unwind-tree> apply bench/enable-unwinding.patch             # (git init first, or use patch -p1)
git -C <fi-tree> apply fault-injection/kernel.patch

# 2. An initramfs with LMbench, built once and shared
make -C <abort-tree> initramfs BENCHMARK=lmbench/process_getppid_lat

# 3. The benchmark: one build and one boot per call
bench/bench.sh <abort-tree> abort8-1
STACK=16 bench/bench.sh <abort-tree> abort16-1
STACK=16 bench/bench.sh <unwind-tree> unwind16-1
bench/series.sh                      # twelve interleaved rounds of the three
python3 bench/summarize.py           # results.md and results.json from logs/

# 4. Sections and stack reservations of the two images
readelf -SW <tree>/target/x86_64-unknown-none/release/asterinas-osdk-bin
python3 stack/frames.py <abort-image> <unwind-image>

# 5. Fault injection: the test program goes into the initramfs as /fi
fault-injection/pack.sh
fault-injection/run-fi.sh s_rename        # level 0
fault-injection/run-fi.sh s_rename kill   # level 1
fault-injection/run-fi.sh s_batch item    # level 2

# 6. A second panic during unwinding, on the host
rustc -O double-panic/double_panic.rs -o /tmp/dp && { /tmp/dp single; /tmp/dp double; }
```

Do not run two kernels at once: they lock the same disk images.

## Not done

* Longer system calls and whole applications were not measured.
* The deepest stack the kernel reaches at run time was not measured.
* The reason for the larger stack reservation was not traced inside the compiler.
* The injection points were chosen by hand; they are not a sample of the kernel's panic
  sites.
* The survey in `survey/` was checked only for the claims the book repeats.
* A recovery design that recovers only at reviewed places and stops elsewhere was not
  built.
