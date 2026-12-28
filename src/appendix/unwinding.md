# J. Experiment: Recovering from Panics by Unwinding

This appendix holds the measurements behind the chapter
[Recover from Panics, or Prevent Them?](../background/recover-or-prevent.md).
The question is whether a kernel that *recovers* from panics could stand in for a kernel
that is proved to have none. We built such a kernel from Asterinas, measured what it costs
when nothing goes wrong, and made panics happen in it to see what recovery achieves.

The experiment tests one kind of recovery: catch the panic, end the thread or process,
carry on. It does not test a design that recovers only inside regions prepared for it.
Its situations are constructed, and its measurements come from one machine and a handful
of kernel images. The section [Limits](#limits) lists what follows from that.

All artefacts are under `prototypes/unwind-recovery/`. The kernel is commit `b995536e3`,
built in release mode with its own tool chain, and run under QEMU 10.2.1 with KVM on one
virtual CPU. The host is an 8-CPU Intel Xeon E3-1270 v6
(`prototypes/unwind-recovery/environment.txt`).

## Terms

**Unwinding.** When a panic occurs, the run-time system walks back up the call stack. In
each function it runs the destructors of the values that are still alive, which is how a
lock guard releases its lock. It stops at a *catch point*, and the code after the catch
point decides what happens next.

**Cleanup code.** To make this possible the compiler adds, for every call that might
panic while a value with a destructor is alive, a path that runs those destructors if
the call panics. Several calls can share one such path. The path is taken only when a
panic passes through; the destructors it calls also run when the function returns
normally.

**Abort.** The alternative: a panic goes straight to the panic handler, and no destructor
runs. This is what a release build of Asterinas does today.

## The three kernels

| Name | Built how |
|---|---|
| Today's kernel | the release build as it is: aborts on panic, 8-page kernel stacks |
| Unwinding kernel | the same sources, compiled with `-C panic=unwind`, 16-page kernel stacks |
| Fault-injection kernel | the unwinding kernel, with recovery switched on, panics that can be triggered from a test program, and an improved recovery design that can be selected at run time |

The first two are built from identical sources. The only difference is four lines in
`OSDK.toml` that pass the compiler flag.

Two things had to be found out before the unwinding kernel ran at all.

*The flag is easy to get wrong.* Setting `RUSTFLAGS` in the environment has no effect on
the kernel that `cargo osdk run` builds: OSDK appends it to a part of its configuration
that this command does not use. A kernel built that way contains no cleanup code, and nothing
warns about it. The flag has to go into `OSDK.toml`.

*The unwinding kernel does not boot with the release stack size.* With 8-page kernel
stacks it stops silently just after "Spawn the first kernel thread". The next section
explains why.

## Cost when nothing panics

### Stack

| Kernel stack size | Today's kernel | Unwinding kernel |
|---|---|---|
| 4 pages | boots, runs the benchmark | — |
| 6 pages | boots, runs the benchmark | — |
| 8 pages (the release setting) | boots, runs the benchmark | stops at "Spawn the first kernel thread" |
| 12 and 13 pages | — | stops at the same point |
| 14 pages | — | stops while unpacking the initramfs |
| 16 pages | boots, runs the benchmark | boots, runs the benchmark |

One function explains the failures up to 13 pages.
`aster_core::fs::initramfs::init_in_first_kthread`, which unpacks the initramfs, reserves
10,824 bytes of stack in today's kernel and 54,120 bytes in the unwinding kernel. The
figures are read from the function's first instructions in the two images. 54,120 bytes
is more than 13 pages, so with 13 pages or fewer the function runs off the stack before
it prints its first message. With 14 pages it prints that message and stops later, which
is what one expects if the functions it calls need the rest; we did not examine that
failure further. We did not try 15 pages.

We did not find out why the compiler reserves so much more. Different decisions about
inlining, about copies of large values, and about which values may share a stack slot
are all possible, and we have no evidence for any one of them. The first instructions of
the function in both images are saved in `stack/prologues.txt`.

The kernel's own `Makefile` gives RISC-V release builds 16-page stacks and blames unwinding. That build has no cleanup code either,
so it is a different effect.

The function is not alone, although it is the extreme case:

| | Today's kernel | Unwinding kernel |
|---|--:|--:|
| Functions examined | 10,815 | 12,909 |
| Functions that reserve 4 KB of stack or more | 27 | 27 |
| Functions that reserve 8 KB of stack or more | 15 | 14 |
| Functions that reserve 16 KB of stack or more | 7 | 12 |
| Largest reservation | 35,448 bytes | 54,120 bytes |
| Sum of all reservations | 1,055,951 bytes | 1,323,672 bytes |

Of the 8,227 functions whose name occurs exactly once in both images, 1,297 reserve more stack in the unwinding
kernel and 653 reserve less. Other large increases are in `NvmeBlockDevice::init` (8,376
to 28,808 bytes), `do_execve_no_return` (4,328 to 6,440) and `clone_child` (3,672 to
5,736).

These figures come from a script that reads the instructions at the start of each
function and stops at the first one it does not recognise. A function that reserves its
stack later is counted with less than it uses, or with zero. The table therefore
compares the two images by one rule and is not an exact measurement of either. The
figures are per function, and the sums are over different sets of functions. We did not
measure the deepest stack that the kernel reaches while running. That the unwinding
kernel boots and runs our tests with 16 pages does not show that 16 pages are enough:
that would need the deepest call chain, nested interrupts, and the stack that the
unwinder and the destructors need when a panic strikes at the deepest point.

A single function can be rewritten to need less stack. The general point remains: with
unwinding, how much stack a function needs depends on what the compiler manages to do
with its cleanup code, and a kernel has small, fixed stacks.

### Size

| | Today's kernel | Unwinding kernel | Change |
|---|--:|--:|--:|
| Code (`.text`) | 4,579,015 bytes | 5,339,725 bytes | +16.6% |
| Tables that describe stack frames (`.eh_frame`, `.eh_frame_hdr`) | 565,820 bytes | 752,120 bytes | +32.9% |
| Tables that locate cleanup code (`.gcc_except_table`) | 0 | 303,444 bytes | new |
| The image as loaded into memory | 6,225,304 bytes | 7,478,334 bytes | +20.1% |
| Image file | 8,561,928 bytes | 10,356,368 bytes | +21.0% |

Both columns are for kernels with 16-page stacks, so that the stack setting does not
enter the comparison. "The image as loaded" is the sum of the sizes in memory of the
image's loadable segments. It is not the memory the running kernel uses, which also
includes the kernel stacks and everything allocated at run time. The section and segment
tables of both images, and their checksums, are in `bench/images/`.

The code alone is 16.6% larger. The kernel as loaded is
20% larger, about 1.25 MB, of which 0.76 MB is code and 0.49 MB is tables.

What the extra code is: the unwinding kernel contains 6,140 places where cleanup code
hands the panic on to the next function (calls to `_Unwind_Resume`); the kernel without
unwinding contains none. This counts exits of cleanup code, not pieces of it: several
pieces can share one exit. The number of call instructions rises from 52,300 to 83,017.
6,784 of the additional calls go to `panic_in_cleanup`, the function that stops the kernel when a destructor lets a panic out during
unwinding, and 60 to `panic_cannot_unwind`. The kernel without unwinding has neither. We did not classify the rest; cleanup code
consists largely of calls to destructors.

### Speed

The benchmark is LMbench's `lat_syscall null`, which Asterinas uses as its `getppid`
benchmark. Each run boots the kernel and runs the benchmark once.

**First series.** Three kernels, run in turn for twelve rounds. The unwinding kernel was
built in one directory, the two others in two further directories.

{{#include generated/unwind-getppid.md}}

The unwinding kernel is 5.15 ns slower than the kernel without unwinding and with the
same stack size (medians 73.25 and 68.10 ns), which is 7.6%. The difference was between
4.7 and 5.7 ns in each of the twelve rounds.

**Second series.** The first series has a flaw that we noticed afterwards. The two
kernels with 8-page and 16-page stacks are built from the same sources and differ by
0.7 ns, and we first put that down to the stack size. The
build directory matters as well. So we built all three configurations in *one* directory, one
after the other, six runs each. Every run was followed by a run of a fixed reference
kernel (the 8-page kernel of the first series), to see whether the machine drifted. It
did, a little: the median of the reference was 67.75 ns during the first block and 67.4 to 67.45 ns during the other two.

{{#include generated/unwind-getppid-same-directory.md}}

We therefore compare each run with the reference run that followed it. The median differences are 0.95 ns for 8 pages, 0.65 ns for
16 pages, and 5.15 ns for unwinding. In one directory, unwinding costs 4.5 ns, which is 6.5%.

**What the two series say together.**

* Unwinding made `getppid` slower by 4.5 to 5.2 ns, or 6.5 to 7.6%, in two independent
  pairs of builds.
* The same sources built in two directories differ by 0.7 to 0.95 ns, or 1 to 1.4%. The likely reason is the layout of the code. Cargo
  puts a hash of the directory into every symbol name, and symbol names influence how the compiler groups and orders functions. So a
  difference of about 1 ns between two builds means nothing by itself. The effect of unwinding is several times larger, but two
  pairs of builds are too few to give it an error bar.
* The stack size has no cost that we can measure: 0.3 ns, which is within the spread of single runs.

What the benchmark does not show: `getppid` does almost nothing, so nearly all of the
measured time is spent on the way into and out of the kernel. We did not find out which
instructions account for the difference, and we did not measure longer system calls or
whole applications. The runs were made on one host, without pinning the virtual CPU to a
host CPU and without control over the host's frequency scaling; each kernel
configuration was built once per directory.

## What recovery achieves when a panic occurs

### Method

The fault-injection kernel has five places where a test program can make a panic happen
once. Four of them are used singly: the body of a plain system call (`getppid`); between
the two steps of a rename across directories in the in-memory file system; the handler
that runs expired timers after a timer interrupt; and the first of three timers that
expire together. The fifth is a destructor on the stack of the system call, used together
with the first.

Each scenario boots the kernel afresh, triggers one panic, and then observes the kernel
from user space. At the end it checks that a new process can still be created, run and
reaped.

The kernel can recover in three ways, chosen by the test program:

* **As written.** What the kernel's source does when its recovery path is enabled: the
  panic unwinds to the top of the thread, and the thread stops.
* **Improved.** Catch and continue, done properly at the process level. A panic in a
  system call is caught at the system call and kills the whole process through the
  normal exit path. A panic in the timer handler is caught where the handler is called.
* **Improved, one catch per timer.** In addition, each expired timer runs under its own
  catch point.

The improved design is about forty lines. It is a starting point, not a finished design,
and it is not what somebody who set out to make recovery *consistent* would build. It
recovers wherever it can and does not tell safe places from unsafe ones. It has no code
that undoes half-finished work, no rule for work that a panic interrupts (who is told
that a timer was lost?), and no marking of data that a panic left behind. A design with
those would change some results below: scenario 5 could keep the old directory state or
stop the kernel instead of exposing the damage, and scenario 8 already improves with one
catch per timer. Scenario 9 would not change.

The injected panics are not existing panics. In scenario 5 we inserted a panic between
two statements where the source has none. In scenario 8 the panic fires in the loop just
before the first timer's callback is called, not inside a callback of the kernel. The
scenarios show what a panic at such a place would do; they do not show that one can
occur there.

The nine scenarios use the five injection points as follows: scenarios 1 to 4 and 9 the
system call (9 together with the destructor), scenario 5 the rename, scenarios 6 and 7
the timer handler, scenario 8 the batch of timers.

### Results

| # | Where the panic is made to happen | Recovery as written | Improved recovery |
|---|---|---|---|
| 1 | A system call of a child process; the parent waits for the child | The parent is never told. The child neither runs nor has exited. | The child is killed; the parent is told. |
| 2 | A system call of the child of a `vfork` | The parent stays blocked and cannot be killed with `SIGKILL`. | The parent resumes. |
| 3 | A system call of one thread of a two-thread process | The process can no longer exit: its exit waits for the stopped thread. | The whole process is killed. |
| 4 | A system call of a process that holds the write end of a pipe | The reader never sees end-of-file. | End-of-file arrives. |
| 5 | Between the two steps of a rename | The calling process is abandoned. The file is in neither directory listing, yet a lookup by name still finds it. The kernel carries on. | The calling process is killed cleanly. **The file-system state is the same.** |
| 6 | The timer handler, while a process computes | The panic is charged to a kernel thread, which stops. The test sees no effect on user processes. | Caught at the handler. The test sees no effect. |
| 7 | The timer handler, while nothing runs | **The machine powers off** ("panic in a function that cannot unwind"). | Caught at the handler. The test sees no effect. |
| 8 | The first of three timers that expire together | **The machine powers off.** | **None of the three sleeping processes has woken up** when the test first looks, about 1.2 s after the deadline. With one catch per timer, two of three have. |
| 9 | A system call, and then a destructor while that panic unwinds | **The machine powers off** ("panic in a destructor during cleanup"). | **The machine powers off.** |

Every scenario was run once in each of the three recovery modes with the final
fault-injection kernel, and scenario 8 three times in each of the two improved modes,
with the same result each time. With one catch per timer, scenarios 1 to 7 and 9 end as
with the improved recovery. One run per configuration cannot show that an outcome is
independent of timing. Scenario 8 in particular needs three timers to expire in the same
timer interrupt, which the test arranges by letting three processes sleep until the same
instant.

What the table shows is listed below. The counts are counts of our scenarios. They are
not estimates of how often a panic in the kernel would end in each way.

* **Recovery as written is not usable.** In scenarios 1 to 4 it leaves a thread that
  neither runs nor exits, and everything that waits for it waits for ever. The source
  says as much: a comment at the catch point reads "we should kill the entire process
  rather than just ending the thread".
* **Improved recovery handles a panic that strikes before anything shared was changed.**
  Scenarios 1 to 4 then end with one process killed and everything that waited for it
  told. In scenarios 6 and 7 the test program sees no effect. (That is all it can say:
  it checks that the other process survives and that a new process can be created, run
  and reaped, not the whole state of the kernel.)
* **It does not repair what was half done.** In scenario 5 the first step of the rename
  had already removed the file from its directory. Unwinding released the locks, which
  made the damaged directory available to everyone else. The lookup by name still succeeds. The likely reason is an older copy of the
  answer in a cache; the test does not check this.
* **A loop that panics part-way leaves the rest of its work undone.** In scenario 8 the
  kernel takes all expired timers off its list and then runs them one after another. The
  panic in the first discards the other two. Their timeouts are gone: the processes
  sleep past their deadline, and did so until the test ended their wait 4.2 seconds later.
  A signal can still reach them, and `SIGKILL` ended all three. A catch point around each
  timer saves the other two, and the first is still lost. (The test does not record when
  a sleeper wakes. "Woken" means that it had exited when the test looked.)
* **A panic that escapes a destructor during unwinding cannot be recovered.** This is a
  rule of the language, described below.

### A second panic during unwinding

Rust does not let a second panic propagate while the first is being unwound. If a panic
escapes a destructor that runs as part of unwinding, the compiler-generated code calls a
function that must not unwind, and the program is terminated. A small program on the
host shows it (`double-panic/`): with one panic it prints "recovered"; when a destructor panics during
the unwinding it is aborted with "panic in a destructor during cleanup", and the
remaining destructors never run. Scenario 9 shows the same in the kernel, in every
recovery mode. The check is emitted by the compiler, so the kernel cannot switch it off.
A destructor can catch a panic that arises inside it, so the kernel can avoid the
termination by making sure that no destructor lets a panic out. None of the destructors
in the survey below does so.

A destructor that panics when no other panic is in flight is an ordinary first panic and
can be caught.

How exposed is the kernel? The compiler gives an upper bound: at 6,784 places in the unwinding kernel it could not show that a destructor
called during cleanup does not panic. A survey of the source (next section) counted 111 destructors
written by hand in the kernel and OSTD, over all architectures and including test code.
In 44 of them the survey found an operation that could panic, either in the destructor's
body or in a function it calls: an `unwrap`, an assertion, taking a lock that may sleep,
an arithmetic check. Some exist only in debug builds. This is a list of places to
examine, not a measure of risk: nobody has determined which of them can fail, and many
cannot in a correct kernel.

## What the source says about the cases we did not run

We asked a second AI system (OpenAI Codex) to read the kernel and OSTD and report, with a
file and line for every claim, where recovery would work and where it would not. It was
told to be even-handed. Its report is in `survey/REPORT.md`. We checked the claims we
rely on below against the source, and scenarios 1 to 4 and 7 to 9 confirm predictions it
made before those runs.

**Catch points.** There are two: around the whole of a user thread, and around the whole
of a kernel thread. Nothing is caught per system call, per interrupt, per timer or per
work item. The setting that chooses between stopping and recovering (`PANIC_ON_OOPS`) is
fixed to "stop" where it is defined, and nothing in the source changes it.

**Code that cannot be unwound through.**

* The function that handles an interrupt or a fault taken while the kernel is running is
  declared in a way that forbids unwinding (`extern "sysv64"`). A panic in anything it
  calls terminates the kernel unless a catch point sits in between. Interrupt handlers,
  the handlers that run after them, and timers run there whenever the interrupt arrives
  while kernel code is running. When it arrives while user code is running they are
  called on another path, and the deferred part of the work can also run in a kernel
  thread of its own. On those paths a panic can reach the catch point of the thread.
  Scenarios 6 and 7 inject the same panic under two workloads and end differently. The
  log names the victim in scenario 6 only as "a kernel thread"; we did not record which
  thread it was or by which of these paths the handler had been called.
* Boot, the bring-up of further CPUs, and the first and last steps of every thread run
  outside any catch point.
* Rust forbids unwinding out of the memory allocator: it is undefined behaviour, not a
  clean termination. OSTD's allocator hook carries a note that this is not enforced.
* OSTD aborts on purpose where unwinding would be unsound. `PanicGuard` is a value whose
  destructor stops the kernel. OSTD holds one while it splits a huge page-table entry
  into small ones, so that a panic cannot free the same memory twice, and requires one
  when a value is taken out of RCU protection, so that a panic cannot free it too early.
  A catch point further out does not get to decide.

**State that no destructor restores.** OSTD keeps a per-CPU count of how deeply the CPU
is nested in interrupt handling. It raises the count, calls the handler, and lowers the
count with an ordinary statement, which an unwind skips. In the same way the interrupt
is acknowledged to the hardware after the handlers have returned. The guard that
disables deferred interrupt work runs the pending work inside its own destructor, before
it lowers its counter. A recovery design has to put all of this right by hand at each
catch point. What has already been sent to a device (a command, a buffer handed over for
DMA) cannot be undone by unwinding at all.

**Memory safety.** Unwinding keeps safe Rust code memory-safe only if the unsafe code
underneath stays sound when a panic passes through it. For OSTD nobody has checked that.
The allocator and the two `PanicGuard` uses above are the places where its authors
thought about it.

**No check at the catch point.** Rust's standard library lets a catch point demand that
the closure it runs is marked `UnwindSafe`, as a reminder that shared data may be left
half updated. The marker is advisory and proves nothing. The catch function that OSTD
re-exports from the `unwinding` crate does not ask for it.

**Locks.** None of OSTD's locks records that its holder panicked. `SpinLock`, `Mutex`,
`RwLock` and `RwMutex` release on unwinding and hand the data, in whatever state it is,
to the next thread. (Rust's standard library marks such a lock as "poisoned" for this
reason.)

**Updates in several steps.** The survey lists seven places in the core kernel where a
step that can panic sits between two steps of one update, among them the registration of
a process in the process table, the replacement of a thread's identity during `execve`,
a change of mount propagation, and the loop over expired timers that scenario 8 uses.
These are places where an unwind would leave shared data inconsistent. Whether the
panics can occur is a separate matter; most are checks that hold in a correct kernel.

**What the recovery path itself needs.** As implemented, the handler allocates memory for
the panic message and for the object it throws, the `unwinding` crate allocates again
for its own wrapper, a current thread is needed, and the tables that describe stack
frames are read. A panic before the first thread exists is not recovered. Memory could
be set aside in advance in another implementation. A failed allocation is not a panic
that could be caught in the first place: OSTD's allocation-error handler stops the
kernel directly.

**What speaks for recovery.** The survey also found code written with interruption in
mind: a guard that rolls back an unfinished write-back of a cached page, one that returns
an unused charge to a resource controller, one that frees blocks that were allocated and
not yet linked. It found places that build a new value privately and publish it in one
step. For a panic at such a place, ending the thread is a clean outcome.

## How this appendix was checked

Two reviews were made by a second AI system (OpenAI Codex) with no part in the
experiment, and both are kept in `review/`. The first compared every statement of the
chapter and of this appendix with the logs, the patch and the kernel source. It found
22 problems, among them counts that did not add up, "never woke up" where the test had
only waited four and a half seconds, and a miscounted `_Unwind_Resume`. The second read
the work as a Rust kernel engineer. It found 20, among them a wrong account of what
Linux does on an oops, a false choice between recovery and prevention, and conclusions
about recovery in general drawn from an experiment that tests only catch-and-continue.
The text above is the corrected one. The second series of the speed measurement, and
the rerun of all scenarios with one kernel, were made in response.

## Limits

* One benchmark, a system call that does almost nothing, on one machine and one virtual
  CPU, without pinning to host CPUs or control of the host's frequency scaling.
* The panics were placed by us at five chosen points and observed in nine scenarios.
  They are not a sample of the kernel's panic sites, and none is a bug in the kernel.
* Each scenario looks at what one test program can see from user space. "No effect"
  means no effect on that.
* The improved recovery is forty lines written for this experiment. A production design
  would have more catch points and would differ in detail. We did not build a design
  that recovers only at reviewed places and stops elsewhere.
* The stack figures are read from the start of each function by a simple rule and are
  not exact. They say nothing about how much stack a recovery needs at run time.
* The survey's count of destructors covers all architectures and test code.
* The survey is a reading of the source by an AI system. We checked the claims this
  appendix repeats, and not the whole report.
* We did not trace inside the compiler why the stack reservation grows.

## Reproducing

`prototypes/unwind-recovery/README.md` gives the commands. The scripts contain the paths
of the machine the experiments ran on. In short: `bench/bench.sh`
builds a kernel and runs the benchmark once; `bench/series.sh` runs the twelve rounds;
`stack/frames.py` compares stack reservations in two images; and
`fault-injection/run-fi.sh <scenario> [kill|item]` boots the fault-injection kernel,
after `fault-injection/kernel.patch` has been applied and `fault-injection/pack.sh` has
put the test program into the initramfs.
