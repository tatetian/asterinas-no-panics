# Rechecks of the earlier module proofs with the fixed verifier

The scheduler and System V IPC proofs (`prototypes/complete-sched`, `prototypes/complete-ipc`)
were made before the defect described in `LEDGER.md`, section 6, was known. They were
run again with the fixed verifier, on the trees those proofs left behind.

| Run | Build flags | Diagnostics in the module | File |
|---|---|---:|---|
| Scheduler | release (no debug assertions, no overflow checks, also in `core`) | 0 | `sched-patched-release.diagnostics.gz` |
| IPC | release | 1: `Vec` index at `ipc/semaphore/system_v/sem.rs:79` | `ipc-patched-release.diagnostics.gz` |
| IPC, with `#[no_panic]` added to the contract of `Vec`'s `index` (`ipc-vec-index.patch`) | release | 0 | `ipc-patched-release-fixed.diagnostics.gz` |
| Scheduler | as in the original proof (overflow checks on in `core`) | 4, all `fmt::Arguments::from_str` | `sched-patched-dev-flags.module-diagnostics.txt` |
| IPC | as in the original proof | 4: the `Vec` index and 3 × `fmt::Arguments::from_str` | `ipc-patched-dev-flags.module-diagnostics.txt` |

"Diagnostics in the module" counts lines under `kernel/core/src/sched/` and
`kernel/core/src/ipc/`. Each run reports thousands of diagnostics elsewhere in the core
kernel, as the original runs did.

The `from_str` reports come from a check that cannot fail: the body contains `len << 1`,
and with overflow checks on the compiler emits a test that the shift amount is in range.
The fixed verifier counts every built-in check in a library body without asking whether it
can fail. In a release build the check does not exist.

The contract file changed for the third row was restored afterwards; the committed
prototype is as it was.
