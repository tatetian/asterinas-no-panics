Read-only review of the supplied chapter, appendix, artifacts, kernel sources, and `pr.diff`. No builds or boots were performed. I recalculated the benchmark summaries from the saved logs and inspected existing ELF headers and the initramfs prologues. These checks do not validate the original build environment or establish runtime safety.

Paths below use **A** = `/root/Workspace/asterinas-no-panic/no-panic`, **K** = `/root/Workspace/asterinas-no-panic`, **B** = `/root/Workspace/asterinas-remove-oops`, and **E** = `A/prototypes/unwind-recovery`. **RUST** = `/root/.rustup/toolchains/nightly-2026-11-16-x86_64-unknown-linux-gnu/lib/rustlib/src/rust`, **RUSTC** = the same toolchain's `lib/rustlib/rustc-src/rust/compiler`, and **UNW** = `/root/.cargo/registry/src/index.crates.io-1949cf8c6b5b557f/unwinding-0.2.11`. Line numbers refer to the supplied trees, not diff offsets.

1. **must fix — A: the argument compares recovery with an already completed proof.**

   Location: [chapter:10–15](/root/Workspace/asterinas-no-panic/no-panic/src/background/recover-or-prevent.md:10), 116–128, 182–185; `A/src/motivation.md:25–46`; `A/src/discussion/alternatives.md:175–183`.

   “If recovery were good enough, the effort this book proposes would be wasted” and “Only prevention lets the request that would have panicked complete” create a false choice. Prevention and containment address different consequences and can coexist. Panic freedom alone does not imply successful completion; the request can return an error or fail to terminate. Conversely, reviewed recovery can preserve unrelated services, or permit an operation-specific failure/retry without killing its caller.

   The strongest unanswered objection is **selective containment during the years before proof coverage is complete**, especially for a noncritical service on a machine whose critical services must remain alive. Killing that service and powering off the machine are not equivalent failures. State the intended availability/safety requirements and compare those outcomes. Reason 3 establishes that recovery cannot meet a zero-failure specification; it does not establish that recovery has no value. Keep removal of the current mechanism separate from rejection of future recovery designs.

2. **must fix — A: Linux does not perform the Rust cleanup described here.**

   Location: [motivation:26–27](/root/Workspace/asterinas-no-panic/no-panic/src/motivation.md:26); `A/src/background/recover-or-prevent.md:10–12,116–121`.

   “Unwind the stack, end the thread or process that panicked, and keep the kernel running, as Linux does for an ‘oops’” conflates mechanisms. Linux's fatal x86 oops path can discard the execution stack and enter task exit; it does not walk abandoned C frames executing Rust-like destructors or generally release their locks/references. Continuation is best effort, with possible leaks and inconsistent state. Interrupt-context failures and attempts to kill idle are fatal; `panic_on_oops` makes oopses fatal by policy. `oops_limit` bounds repeated oopses, and an oops taints the kernel.

   Explain Linux as an availability/diagnostics tradeoff, not evidence of reliable rollback or of unwinding's cost. Its configurable policy is precisely the counterexample to treating one fail-stop policy as universally preferable. Evidence: [x86 `oops_end`, lines 375–408](https://codebrowser.dev/linux/linux/arch/x86/kernel/dumpstack.c.html#375), [`make_task_dead`, lines 1017–1074](https://codebrowser.dev/linux/linux/kernel/exit.c.html#1017), [sysctl documentation](https://docs.kernel.org/admin-guide/sysctl/kernel.html#panic-on-oops), [taint documentation](https://docs.kernel.org/admin-guide/tainted-kernels.html).

3. **should fix — A: describe the improved implementation as a boundary-repair prototype, not a test of recovery designed for consistency.**

   Location: [chapter:34–40](/root/Workspace/asterinas-no-panic/no-panic/src/background/recover-or-prevent.md:34); `A/src/appendix/unwinding.md:158–166`; `E/fault-injection/kernel.patch:181–258`.

   “The one we would expect a serious design to start from” is defensible as a starting point; treating its remaining failures as representative of a serious recovery design is not. The patch repairs POSIX exit and introduces catches, but deliberately supplies no consistency policy. A recovery advocate would first identify recoverable domains, preserve queue ownership across failed work, use reviewed rollback or prepare/commit updates, and terminate on failures outside those domains. Poisoning would need an explicit quarantine/error policy; marking a lock alone is not repair.

   These changes affect the results: per-item catching already changes the batch result from zero to two completions; a consistency-preserving rename could retain the old namespace state, while a fail-closed rename domain would stop instead of expose damage. The failed timer still needs an owner-notification/cancellation policy. The double-panic case still terminates if the second panic escapes cleanup. The experiment is useful against **catch-and-continue alone**, but is not a best-effort implementation of these alternatives. Make that distinction in the chapter, not only its appendix limits.

4. **should fix — A: the injection set is a set of constructed counterexamples, not nine independent tests of likely kernel panics.**

   Location: [appendix:143–170](/root/Workspace/asterinas-no-panic/no-panic/src/appendix/unwinding.md:143); chapter's repeated “six/four/of nine” summaries.

   Four scenarios reuse the same new `getppid` panic, and the double-panic scenario adds an artificial destructor to that same site (`kernel.patch:85–119`). The rename inserts a new panic after removal (`kernel.patch:20–27`; `K/kernel/core/src/fs/fs_impls/ramfs/fs.rs:1505–1506`), without establishing an existing reachable panic there. The batch panic runs **before** `TimerCallback::call`, not inside an actual sleeper callback (`kernel.patch:217–225`); the real method performs cancellation/rearming before dispatch (`K/kernel/core/src/time/core/timer.rs:267–288`).

   Keep these as demonstrations of distinct failure mechanisms. Do not use their counts as recovery coverage or likelihood. For representativeness, map examples to existing panic-capable operations and distinguish invariant failures, ordinary allocation failure, and arbitrary callback failure. Include favorable existing rollback/construct-then-publish patterns in the comparison. The appendix's sampling disclaimer should accompany the headline counts.

5. **should fix — A: the timer experiment does not measure meeting deadlines or isolate the precise execution context.**

   Location: [chapter:61–69](/root/Workspace/asterinas-no-panic/no-panic/src/background/recover-or-prevent.md:61), 100–103; `A/src/appendix/unwinding.md:181–192`; `E/fault-injection/fi.c:169–195,210–234`.

   “Two of the three processes woke up on time” is unsupported: the deadline is about 400 ms after setup, but the parent first polls completion after an additional 100 ms plus 1,500 ms. Children record no wake timestamp. Say “two completed by the first check”; timestamp wakeups before claiming deadline compliance.

   Likewise, “The only difference was what the CPU was doing when the interrupt arrived” is an interpretation of two different workloads, not a controlled context comparison. The logs identify “a kernel thread,” not which thread or the complete dispatch path. Record task identity/interrupt level and distinguish timer softirq execution in a daemon, on guard drop, and under kernel-trap dispatch. One run cannot establish deterministic context selection. The observed starvation and fatal paths remain evidence of those specific runs.

6. **should fix — A: repeatability is being promoted to causal attribution.**

   Location: [appendix:129–137](/root/Workspace/asterinas-no-panic/no-panic/src/appendix/unwinding.md:129); `E/bench/series.sh:13–16`; `E/environment.txt`.

   “So the result is not noise” and “The larger stack alone costs 1.0%” go beyond the design. The runs use a fixed order, one host, one binary per variant, and no recorded CPU affinity, SMT-sibling isolation, frequency policy, host load, or timing-source/calibration details. The 68.10/73.25 ns medians describe these images; tight scatter does not exclude systematic bias or layout effects.

   Demand randomized/counterbalanced paired runs, controlled host scheduling/frequency, exact LMbench binary/options, and uncertainty estimates before attributing a stable percentage to the flag. Inspect the syscall path for changes in inlining, spills, alignment and instruction/cache behavior. These are part of the build's total effect, but not proof that landing pads execute on normal calls. Both variants already receive `force-unwind-tables=yes` (`K/osdk/src/commands/build/mod.rs:226–227`), so that flag is not an asymmetric confound here. A general performance claim also needs representative workloads.

7. **should fix — A: the stack-growth hypothesis misstates lifetime reuse, and the stack minimum is not a safety bound.**

   Location: [chapter:152–158](/root/Workspace/asterinas-no-panic/no-panic/src/background/recover-or-prevent.md:152); `A/src/appendix/unwinding.md:63–99`; `E/stack/frames.py:8–25`.

   “Temporary values which are not alive at the same time normally share stack space, and cannot when cleanup code may still have to destroy them” is too categorical even as a hypothesis. Values with nonoverlapping liveness on **all** control-flow paths can still share storage. Exceptional paths can change liveness, but altered inlining, return slots, aggregate copies, scalar replacement and stack coloring are other explanations. `K/kernel/core/src/fs/initramfs.rs:193–207` constructs a boxed decompressor; source-level heap allocation does not guarantee elimination of large construction temporaries.

   Preserve 10,824/54,120 as observed prologue reservations and the failed/successful boots. Remove the suggested mechanism unless supported by compiler IR/stack-slot evidence. Archive the relevant prologues. The script is a heuristic, keys entries by demangled name, and sums different function populations; its total is not runtime stack demand. Before recommending a stack size, account for caller depth, interrupt nesting and the panic/unwinder/destructor peak at a deep panic site. Booting with 16 pages does not establish adequate recovery headroom.

8. **should fix — A: the published measurement artifacts do not fully identify or regenerate the measured images.**

   Location: [benchmark summarizer:29–35](/root/Workspace/asterinas-no-panic/no-panic/prototypes/unwind-recovery/bench/summarize.py:29); `E/README.md:63–95`; `E/bench/bench.sh:16–19`; `E/environment.txt:28`.

   Section sizes, image sizes and load sizes are hard-coded in the summarizer. The archive lacks the corresponding ELF hashes, raw section/program-header dumps, exact compiler invocations, and raw frame inventory. The environment record ends at “QEMU invocation” without supplying it. Moreover, `bench.sh` copies `qemu.log` after an unsuccessful build/run without first ensuring it belongs to this invocation; the summarizer checks for a latency line, not run provenance.

   Save build/configuration and initramfs hashes, tool versions, complete flags/QEMU command, raw extraction output and run status; reject stale or incomplete logs. Define “loaded bytes” as the sum of `PT_LOAD.p_memsz`—the supplied totals match that metric in the retained images—not total kernel RAM consumption. It excludes dynamically allocated task stacks and other runtime storage, and differs from page-rounded mapping/reservation size. No rerun is needed merely to archive existing evidence.

9. **minor — A: separate unwind metadata, exceptional control flow, and destructor bodies.**

   Location: [panics-in-rust:44–46](/root/Workspace/asterinas-no-panic/no-panic/src/background/panics-in-rust.md:44); `A/src/appendix/unwinding.md:21–23`; `A/src/background/recover-or-prevent.md:146–150`.

   “They take 565 KB … and cost nothing at run time” refers to `.eh_frame`, but 565,820 is the **combined** `.eh_frame`/`.eh_frame_hdr` size; `.eh_frame` alone is 481,784 (`E/bench/results.json:122–133`). Say the metadata requires no per-call interpreter work on the nonpanic path, not that forcing its generation has proven zero performance impact.

   Cleanup is reached on exceptional edges, not a mandatory extra sequence executed “after every call.” Several edges can share cleanup. The 6,140 resume-call count is not 6,140 independent handwritten recovery algorithms; destructor bodies also execute on normal exits. Use it as a code-size observation. The untested risk is exceptional ordering/state, not necessarily wholly untested destructor implementations.

10. **should fix — A: qualify the memory-safety claim and discuss the actual catch API.**

    Location: [panics-in-rust:34](/root/Workspace/asterinas-no-panic/no-panic/src/background/panics-in-rust.md:34); `A/src/background/recover-or-prevent.md:47–75,179–181`.

    “Unwinding preserves memory safety” requires the unsafe substrate to uphold its contracts during unwinding. It is not an unconditional property of a kernel containing unsafe OSTD code. The `GlobalAlloc` restriction already mentioned in the chapter is one counterexample to that unqualified sentence.

    Also explain that OSTD reexports `unwinding::panic::catch_unwind`, whose signature has only `FnOnce`, with **no `UnwindSafe` bound** (`K/ostd/src/panic.rs:77`; `UNW/src/panic.rs:66`). Standard Rust's `UnwindSafe`/`RefUnwindSafe` are advisory checks, not transaction proofs; adding a bound would not prove recovery sound. Thus “no tool checks it” is too absolute, while the absence of a check in this implementation is material. Describe the required unsafe-code audit, logical exception safety, and poisoning separately. Evidence: [unwind-safety contract](https://doc.rust-lang.org/std/panic/trait.UnwindSafe.html), [`GlobalAlloc` safety](https://doc.rust-lang.org/core/alloc/trait.GlobalAlloc.html#safety).

11. **should fix — A: omit neither deliberate abort guards nor non-lock state from Reason 2.**

    Location: [chapter:82–107](/root/Workspace/asterinas-no-panic/no-panic/src/background/recover-or-prevent.md:82); `A/src/appendix/unwinding.md:250–291`.

    The source survey contains a stronger, concrete restriction than the “44 destructors” count: `PanicGuard::drop` directly aborts, without a second panic (`K/ostd/src/panic.rs:46–74`). Page-table splitting uses it to prevent double-dropping partially transferred ownership (`K/ostd/src/mm/page_table/node/entry.rs:180–201`); `RcuDrop::into_inner` requires it to prevent premature destruction (`K/ostd/src/sync/rcu/mod.rs:484–501`). A successful outer catch cannot override those safety decisions.

    Recovery also needs interrupt-level/acknowledgment and deferred-work accounting, not just RAII locks: `K/ostd/src/irq/level.rs:92–96` decrements only on normal return; `irq/top_half.rs:196–201` acknowledges after callbacks; `kernel/core/comps/softirq/src/lock.rs:38–58` runs callbacks inside a destructor before restoring its counter. Discuss these restrictions and possible cleanup obligations explicitly. Device commands, outstanding DMA and already-published I/O need separate lifetime/quiescence contracts; stack unwinding does not reverse external effects. Nor does stopping establish filesystem crash consistency. Keep the all-architecture, partly debug-only destructor inventory as an audit list, not a measure of double-panic probability.

12. **should fix — A: distinguish this runtime's resource requirements from intrinsic limits of recovery.**

    Location: [chapter:105–107](/root/Workspace/asterinas-no-panic/no-panic/src/background/recover-or-prevent.md:105); `A/src/appendix/unwinding.md:282–285`.

    “A panic caused by exhausted memory, or one that happens early, has no recovery” needs “in this implementation.” The current allocation-error handler directly logs and aborts (`K/ostd/src/mm/heap/mod.rs:81–90`); OOM is not ordinarily a catchable panic here. The oops handler allocates a message and payload, and the unwinding crate separately allocates its exception wrapper (`thread/oops.rs:83–90`; `UNW/src/panic.rs:38–43`). Removing message allocation alone is insufficient.

    A different runtime can reserve emergency exception storage; early boot could have an explicit boundary where continuation is meaningful. Neither would make arbitrary OOM or bootstrap state recoverable. Present these as unimplemented engineering requirements, alongside the genuinely restrictive allocator contract and escaping cleanup panic. Account for their cost when comparing designs.

13. **should fix — A: the selective-recovery rebuttal asserts costs and fault scope that were not established.**

    Location: [chapter:175–185](/root/Workspace/asterinas-no-panic/no-panic/src/background/recover-or-prevent.md:175).

    “The size, time and stack costs above are paid in full, however few panics are recovered” does not follow from the measurement. Compiling the present kernel globally for unwinding has broad costs; choosing fewer catches alone will not make code generation selective. But a deliberately isolated recovery domain, different implementation or optimizer-visible nonpanicking callees need not reproduce this image's exact costs. Mixed panic strategies also require respecting Rust's compilation/linking constraints; this is not solved by sprinkling catches or `extern "C-unwind"`.

    “After one of those, the state of the kernel cannot be trusted at all” similarly overgeneralizes proof-assumption violations. Their affected scope must be analyzed; incomplete proof coverage, a local device failure and widespread memory corruption are different cases. Replace both universal claims with the current build's limitations and the specific residual faults for which system-wide stop is required. Narrow containment can remain valuable without challenging the goal of panic freedom.

14. **minor — A: the oops limit is off by one.**

    Location: [panics-in-rust:26–27](/root/Workspace/asterinas-no-panic/no-panic/src/background/panics-in-rust.md:26).

    “Until 10 000 oopses have occurred” is not the implementation's stopping point. `fetch_add` returns the old count, and the comparison is `count >= MAX_OOPS_COUNT` (`K/kernel/core/src/thread/oops.rs:57–58,72–74`). Starting at zero, the first 10,000 catches return; the 10,001st aborts. Correct the historical description. The deleting PR need not repair the deleted counter.

15. **must fix — B: the new module documentation turns a policy into an impossibility claim.**

    Location: [new panic module:5–19](/root/Workspace/asterinas-remove-oops/kernel/core/src/panic.rs:5).

    “Such a recovery cannot be made reliable” is not established. “A panic cannot unwind out of an interrupt or exception handler” confuses a handler's purpose with its ABI and call path: the relevant x86 kernel-trap entry is `extern "sysv64"` (`B/ostd/src/arch/x86/trap/mod.rs:155`); ordinary Rust callbacks can unwind to an inner catch. An unwind-capable ABI permits propagation but does not supply missing assembly-frame metadata or interrupt-state repair. Also, “A second panic raised by a destructor … aborts” must say **escapes a destructor running as cleanup**; it may be caught within that destructor.

    Replace the categorical paragraph with the actual production policy and its rationale: the current kernel does not maintain the invariants/protocols needed for general panic recovery. Explicitly exempt the ktest handler. Evidence: [Rust ABI rules](https://doc.rust-lang.org/reference/items/functions.html#unwinding); `RUSTC/rustc_mir_transform/src/abort_unwinding_calls.rs:78–83,124–134`; `rustc_mir_build/src/builder/scope.rs:421–425`; `RUST/library/core/src/panicking.rs:346–365`. Do not change trap ABIs as part of this PR.

16. **should fix — B: supply an accurate before/after behavior account with the PR.**

    Location: removed `thread/oops.rs`, [kernel-thread wrapper](/root/Workspace/asterinas-remove-oops/kernel/core/src/thread/kernel_thread.rs:99), [user-task wrapper](/root/Workspace/asterinas-remove-oops/kernel/core/src/thread/task.rs:125).

    Describe this as removal of dormant recovery, not a newly fatal production policy. Before the patch, `PANIC_ON_OOPS` was initialized true with no writer, so ordinary panics already reported and aborted **before stack cleanup**, even in an unwind-compiled image. Afterward, that remains the production path; the diagnostic prefix changes from “Uncaught panic” to “Kernel panic.” Normal-return destructors still run.

    For the hypothetical old enabled mode, distinguish the two wrappers. A kernel-thread panic unwound owned locals, then set `Thread::is_exited` and returned to scheduler exit. A user-task panic unwound locals and returned to scheduler exit **without** POSIX exit, parent/futex notifications or process-owned resource teardown. Ending execution did not drop all owners. Evidence: `K/kernel/core/src/thread/kernel_thread.rs:99–104`, `thread/task.rs:125–135`, `thread/mod.rs:138–139`; `K/ostd/src/task/mod.rs:201–223`; `K/kernel/core/src/process/posix_thread/exit.rs:63–124`. The new handler performs neither path after a panic. This distinction matters when discussing destructors and migration behavior.

17. **should fix — A/B: “report and stop” is not yet a robust fail-stop implementation. This is inherited, not introduced by the PR.**

    Location: [new handler:29–57](/root/Workspace/asterinas-remove-oops/kernel/core/src/panic.rs:29); `A/src/background/recover-or-prevent.md:77–80,194–208`; `A/src/background/panics-in-rust.md:24–25`.

    The handler disables preemption, not interrupts, and has no recursion guard. It formats through the normal logger and then takes the backtrace lock before reaching `abort`. Those paths can reenter formatting or wait on locks retained by the panicking stack: `B/kernel/core/comps/logger/src/console.rs:21–39`, `B/ostd/src/console/mod.rs:12–26`, `B/ostd/src/panic.rs:93–96`. The weak OSTD handler's recursion guard is bypassed by the strong override (`panic.rs:13–33`; `ostd-macros/src/lib.rs:313–317`). Very early panics also precede usable CPU-local state, and the all-CPU halt fallback itself carries a may-panic TODO (`B/ostd/src/power.rs:116–124`).

    Qualify the book's guaranteed-poweroff language. Track a dedicated hardening change for minimal reentrant reporting and an allocation-independent emergency stop path, including SMP behavior. Do not claim this PR establishes reliable system-wide fail-stop merely by deleting catches; diagnostic failure can prevent reaching the stop operation. A watchdog/standby argument needs those external mechanisms and their timing stated.

18. **should fix — B: `can_unwind()` is not a backtrace-availability test.**

    Location: [new handler:51–54](/root/Workspace/asterinas-remove-oops/kernel/core/src/panic.rs:51); `B/kernel/core/src/lib.rs:17`.

    This inherited condition suppresses a trace for non-unwinding panics without explaining why. `PanicInfo::can_unwind` describes permission to propagate an exception, not whether a read-only stack walk is possible (`RUST/library/core/src/panic/panic_info.rs:110–123`). OSTD uses `_Unwind_Backtrace`, which does not execute cleanup (`B/ostd/src/panic.rs:82–137`).

    Either document this as a conservative policy for secondary panics, or separate trace/reentrancy policy from unwind permission. Do not blindly make tracing unconditional: recursive tracing can deadlock on its own lock. As submitted, `#![feature(panic_can_unwind)]` is still used and must not be called dead code; remove it from `aster-core` only if this use is removed. The test kernel independently still needs it.

19. **should fix — B: reconcile panic profile settings and obsolete build explanations.**

    Location: [workspace profiles:302–319](/root/Workspace/asterinas-remove-oops/Cargo.toml:302); `B/Makefile:181–185`; `B/osdk/src/commands/test.rs:115`.

    Dev/release still say `panic = "unwind"`, and the release-LTO comment claims LTO can only be enabled with abort. That is not a general rustc restriction. The manifest is also misleading evidence of the effective bare-metal strategy: OSDK copies it (`osdk/src/base_crate/mod.rs:299–323`), but Cargo omits `-C panic=unwind` for its default unwind value ([Cargo compiler argument construction](https://doc.rust-lang.org/stable/nightly-rustc/src/cargo/compiler/mod.rs.html#1396-1398)); the pinned target defaults to abort (`RUSTC/rustc_target/src/spec/targets/x86_64_unknown_none.rs:27`). Explicit OSDK rustflags change that, as the experiment demonstrates.

    Correct the comments and document production versus ktest code-generation policy. If enforcing abort explicitly, scope it to production kernel builds and preserve the test command's effective unwind override; do not indiscriminately change host tools/tests. Revisit the RISC-V “unwinding” stack-size explanation separately from changing its size. Do **not** sweep away the `unwinding` dependency/features, OSTD panic exports, linker unwind sections, `PanicGuard`, or `force-unwind-tables`: ktest, backtraces and OSTD safety contracts still consume them (`Cargo.toml:287`; `ostd/Cargo.toml:52–72`; `ostd/src/panic.rs:46–87`; `osdk/src/commands/build/mod.rs:226–227`).

20. **should fix — B: update the remaining oops example and state the limit of ktest isolation.**

    Location: [coding-guideline example:43–49](/root/Workspace/asterinas-remove-oops/book/src/to-contribute/coding-guidelines/for-maintainability/rust-specific/naming.md:43); [page-cache test helper:28–43](/root/Workspace/asterinas-remove-oops/kernel/core/src/vm/page_cache/tests/base/mod.rs:28).

    The guideline still teaches `oops::catch_panics_as_oops`; change it to the new direct `task_fn()` call. The test helper promises completion “including after a panic,” but its spawned thread has no local catch. The runner's catch is on another stack. Before this PR the oops wrapper was not a valid ktest bridge either: it downcast to `OopsInfo`, whereas the test handler throws `ostd::ktest::PanicInfo` (`K/kernel/core/src/thread/oops.rs:53`; `B/osdk/deps/test-kernel/src/lib.rs:70–78`). Do not describe this as newly working or newly broken child-thread isolation. Correct that comment, or implement explicit test-only panic forwarding as a separate test-framework change.

    The relevant pre-merge validation is a caught failing test followed by another test, plus expected-panic handling and an explicit decision about spawned-thread failures. The production-handler macro suppresses its exported override under `ktest` (`B/ostd/libs/ostd-macros/src/lib.rs:313–321`); the test runner retains its own handler and per-test catch (`B/osdk/deps/test-kernel/src/lib.rs:56–83,157–159`). That establishes source-level separation, not an executed regression result. Do not retain the production oops wrappers to solve the test-helper problem.

**Verdict A:** Revise before publication. Reason 1 is strongest against indiscriminate catch-and-continue. Reason 2 establishes real limits and audit obligations, not the uselessness of partial recovery. Reason 3 is the weakest comparison with fail-stop. Reason 4 supports a cost claim for these builds, not a universal cost or mechanism. Removing the unfinished implementation follows as a maintenance decision; permanently excluding reviewed recovery does not follow from these experiments.

**Verdict B:** Request changes to the module rationale and stale documentation/build explanations. The supplied diff does not expose a new production panic-path correctness regression; it preserves the already-fatal default. The ktest runner's own unwinding path remains separate, but spawned-thread isolation must not be promised. Keep the required unwind/backtrace infrastructure. Build and runtime regression checks remain outstanding by the review's no-build/no-boot constraint.
