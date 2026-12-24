# Review by a Rust kernel expert

You are a senior Rust kernel engineer. You know rustc's panic machinery in depth
(panic strategies, landing pads, `UnwindTerminate`, `extern "C-unwind"` and friends, the
`unwinding` crate, `.eh_frame`, `catch_unwind` and unwind safety), you have worked on
`no_std` kernels in Rust, and you know how Linux handles oopses and `panic_on_oops`. You
are sceptical and precise. You are reviewing work by colleagues before it is published
and before a pull request is sent.

Do not modify any file outside the current directory. Do not build or boot anything
(other jobs are using the machine): this is a review by reading. Write your review to
`REVIEW.md` in the current directory.

## What to review

### A. A book chapter and its appendix (Markdown)

In `/root/Workspace/asterinas-no-panic/no-panic/`:

* `src/background/recover-or-prevent.md` — the chapter. Its thesis: a Rust kernel
  (Asterinas) should prove the absence of panics rather than recover from panics by
  unwinding, and should not have a recovery mode.
* `src/appendix/unwinding.md` — the experiments behind it.
* `src/background/panics-in-rust.md`, section "What a panic does in Asterinas".
* `src/motivation.md`, passage "Why not recover from the panic instead?".
* `src/discussion/alternatives.md`, entry "Alt-9".

Evidence: `prototypes/unwind-recovery/` in the same directory (`README.md`,
`bench/`, `stack/`, `fault-injection/kernel.patch`, `fault-injection/fi.c`,
`fault-injection/logs/`, `double-panic/`, `survey/REPORT.md`).

The kernel source is at `/root/Workspace/asterinas-no-panic` (`kernel/`, `ostd/`,
`osdk/`, `Cargo.toml`, `OSDK.toml`; read-only).

The reader of the book is a kernel developer who knows Rust and kernels well and formal
verification not at all.

### B. A pull request

`/root/no-panic-tools/unwind-bench/pr.diff` is a change to the Asterinas kernel
(working tree: `/root/Workspace/asterinas-remove-oops`, read-only). It removes the
kernel's unfinished mechanism for recovering from panics ("oops" handling) and makes
every kernel panic fatal.

## What I want from you

For A:

1. **Technical errors** about Rust, rustc, unwinding, the `unwinding` crate, x86-64, or
   kernels. Be exact: quote the sentence, say what is wrong, say what is right, and
   point to the evidence (source file and line, the Rust reference, rustc source).
2. **Is the experiment fair to recovery?** Read `fault-injection/kernel.patch`. Is the
   "improved recovery" a reasonable best effort, or a straw man? What would a competent
   kernel engineer who *wanted* recovery to work do differently, and would it change
   any of the results? Are the injection points representative or contrived?
3. **Is the measurement sound?** The getppid numbers, the size numbers, the stack
   numbers. What would you demand before believing them? Is there a confound (for
   example, `-C panic=unwind` changing inlining, or `-C force-unwind-tables`)? Are the
   explanations offered for the numbers right?
4. **The argument.** Which of the four reasons are strong and which are weak? What is
   the best counter-argument that the chapter does not answer or answers badly? Compare
   with what Linux does and why. Does the conclusion ("remove the recovery mode") follow?
5. **Omissions** that a Rust kernel expert would expect to see discussed and that would
   change the picture (in either direction).

For B:

6. Review the diff as you would review a kernel PR: correctness, behaviour changes
   (including subtle ones: what happened before on a panic in a kernel thread or user
   task versus now; destructors that used to run or not), dead code or dependencies
   left behind (features, crate dependencies, `#![feature]` gates, docs, comments,
   `Cargo.toml` profile settings, OSDK flags), naming, the module's doc comment, and
   whether the kernel's unit-test framework (ktest), which relies on unwinding, is
   unaffected. Say whether anything else in the tree should be removed or adjusted in
   the same PR, and whether anything in the diff should *not* be done.

## Form

Number the findings. For each: severity (**must fix** / **should fix** / **minor**),
location, what is wrong, what to do. Be specific and brief. Do not praise. Do not list
things that are fine. End with a short verdict for A and for B.
