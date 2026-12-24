# Fact-check of a design-doc chapter and its appendix

You are an independent, sceptical reviewer. Do not modify any file outside the current
directory. Write your findings to `FINDINGS.md` in the current directory.

## What to check

In `/root/Workspace/asterinas-no-panic/no-panic/`:

1. `src/background/recover-or-prevent.md` (a chapter)
2. `src/appendix/unwinding.md` (its appendix)
3. the passage "Why not recover from the panic instead?" in `src/motivation.md`
4. the two passages about recovery/unwinding in `src/README.md`
5. the entry "Alt-9" in `src/discussion/alternatives.md`
6. the last row of `src/appendix/generated/status-table.md`
7. `prototypes/unwind-recovery/README.md`

## Evidence to check against

* `prototypes/unwind-recovery/` in that directory: `bench/results.json`, `bench/results.md`,
  `bench/logs/*.txt` (serial logs; the benchmark line is "Simple syscall: X microseconds"),
  `stack/frames-output.txt`, `stack/frames-summary.json`, `fault-injection/kernel.patch`,
  `fault-injection/fi.c`, `fault-injection/logs/*.txt` (one per scenario and mode; `asis` =
  recovery as written, `kill` = improved, `item` = improved with one catch per timer),
  `double-panic/`, `survey/REPORT.md`.
* The kernel source, read-only: `/root/Workspace/asterinas-no-panic` (directories `kernel/`,
  `ostd/`, `osdk/`, `Cargo.toml`, `OSDK.toml`, `Makefile`). Never modify it.
* Two kernel images, for `readelf`/`objdump`:
  without unwinding `/root/no-panic-tools/aster-pa16/target/x86_64-unknown-none/release/asterinas-osdk-bin`,
  with unwinding `/root/no-panic-tools/aster-pu/target/x86_64-unknown-none/release/asterinas-osdk-bin`.

## What to report

For every factual claim in the texts (every number, every statement of what a run showed,
every statement about the kernel source or about Rust's semantics), decide whether the
evidence supports it. Report:

* **Errors**: claims that the evidence contradicts. Quote the claim, give file and line,
  give the evidence.
* **Unsupported**: claims for which you find no evidence either way, or that go further
  than the evidence (for example a causal explanation that was not tested, or a
  generalisation from one run).
* **Inconsistencies** between the seven texts (a number that differs, a count of
  scenarios that does not add up).
* **Logic**: steps in the chapter's argument that do not follow, or counter-arguments
  that the chapter ignores and a critical kernel developer would raise.

In particular, recount from the logs: how many of the nine scenarios end how, under each
recovery mode, and compare with every sentence that states such a count. Recompute the
percentages. Check the claims about `extern "sysv64"`, the two catch points, the lack of
lock poisoning, `PANIC_ON_OOPS`, the claim that OSDK ignores the `RUSTFLAGS` environment
variable for run builds, the claim that the kernel's test runner needs unwinding, and
the claim that a release build has no cleanup code.

Be specific and brief. Do not praise. Number the findings. If a claim is correct, do not
list it. End with a one-paragraph verdict on whether the chapter's conclusion follows
from its evidence.
