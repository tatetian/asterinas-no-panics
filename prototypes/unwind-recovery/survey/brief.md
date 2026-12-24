# Task: what would "unwind and continue" actually recover from in this kernel?

You are reviewing the source tree of the Asterinas kernel (Rust, a "framekernel": `ostd/` is the
small trusted base with `unsafe`, `kernel/` is safe Rust). The tree is at
`/root/no-panic-tools/aster-pu` (read-only for you; do NOT build it, do NOT run QEMU, do NOT run
anything CPU-heavy — a timing benchmark is running on this machine). Write your report to
`/root/no-panic-tools/unwind-bench/codex-survey/REPORT.md`.

## Background

A Rust panic in this kernel ends in `panic_handler` in `kernel/core/src/thread/oops.rs`.
Today every panic powers the machine off. The handler also contains a second path, currently
never enabled: if `PANIC_ON_OOPS` is false and the kernel is compiled with `-C panic=unwind`,
it raises an unwinding exception (`ostd::panic::begin_panic`), which is caught by
`catch_panics_as_oops` (`panic::catch_unwind`), an "oops" is counted, and the kernel carries
on. Someone proposes to simply enable that path and call the problem of kernel panics solved.

I want a factual, evidence-based assessment of how much that would solve. Be even-handed:
say where recovery WOULD work as well as where it would not. Every claim needs a
`path:line` reference that I can check. Mark anything you infer rather than read as
"inference". If something cannot be decided from the source, say so.

## Questions

1. **Catch boundaries.** Where is `catch_panics_as_oops` / `catch_unwind` installed? What
   exactly happens after a caught panic at each site (read the code after the call): does the
   thread or process exit through the normal exit path (exit status, waking a waiting parent,
   releasing files/memory/signals, robust futexes, `vfork` completion, …) or is it just
   abandoned? What would user space observe?

2. **Code outside every catch boundary.** Enumerate the kinds of kernel code that run with
   no catch boundary beneath them, or where an unwind would have to cross a frame that cannot
   unwind (`extern "C"` functions, assembly trampolines, `#[unsafe(no_mangle)]` entry points).
   Consider at least: boot/init, the idle and scheduler paths, context switch, interrupt
   handlers and their top/bottom halves (softirq, taskless/work queues), timer callbacks,
   exception/page-fault handling taken while in kernel mode, callbacks injected into OSTD
   (scheduler hooks, page-fault handler, logger), and system calls. For each, say what a panic
   there would do under the proposal (recover, abort, or undefined), with the code path.
   Note that interrupt handlers run on the stack of whatever thread was interrupted.

3. **Second panic during unwinding.** What happens if a destructor panics while the stack is
   being unwound? Trace it through rustc's behaviour (cleanup blocks, `panic_in_cleanup`,
   `panic_nounwind`), the `unwinding` crate as configured in `Cargo.toml`, and
   `panic_handler` (`info.can_unwind()`). Then list destructors (`impl Drop`) in `kernel/` and
   `ostd/` whose bodies contain an operation that can panic (`unwrap`, `expect`, `assert!`,
   indexing, `RefCell` borrows, explicit `panic!`, arithmetic that panics, calls that take a
   lock that may sleep, …). Give a count and the ten most relevant with `path:line`.
   Also look for guards whose destructor deliberately aborts (for example `PanicGuard` in
   `ostd/src/panic.rs`): where are they used, and what does that imply for unwinding through
   those regions?

4. **State left behind.** Do OSTD's locks (`SpinLock`, `Mutex`, `RwLock`, `RwMutex`, RCU,
   and anything else) have poisoning or any other way to tell later users that the holder
   panicked? When a guard is dropped by unwinding, what do later lock users see? Find at
   least five concrete places in `kernel/core/src` where a multi-step update is performed
   under a lock (or between paired operations such as increment/decrement, insert-into-two-
   tables, reserve/commit) and a panic-capable operation sits between the steps, so that an
   unwind at that point leaves shared state inconsistent. For each: `path:line`, the two
   steps, the panic-capable operation between them, and the consequence for later callers.
   Prefer examples where the consequence is concrete (leak, deadlock, wrong accounting,
   stale entry, another thread's later panic).
   Also consider state that is not protected by a lock guard at all: reference counts,
   preempt/IRQ-disable counters, per-CPU data, a task's "current" pointers.

5. **The handler's own requirements.** What does the recovery path itself need in order to
   work (heap allocation for `format!`/`Box`, `Thread::current()`, the unwinder reading
   `.eh_frame`, locks taken while printing)? In which states of the kernel are those not
   available, and what happens then?

6. **Anything that speaks for the proposal.** Cases where unwinding plus killing the thread
   is a perfectly good outcome, and how common you judge them to be from the code.

## Output format

Markdown. One section per question, short paragraphs and lists, every claim with `path:line`.
End with a section "What I could not determine". Do not editorialise beyond the evidence.
