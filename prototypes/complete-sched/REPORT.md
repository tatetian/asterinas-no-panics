# Round 3: scheduler conditional completion

## Result against A1–A8

**Zero diagnostics under the listed assumptions and exclusions**: the final unfiltered whole-crate run reports **0 scheduler primary-span diagnostics and 0 scheduler-owned diagnostics**, including macro-generated ownership. This is not a claim that the scheduler cannot panic.

| Criterion | Result | Evidence and scope |
|---|---|---|
| A1 | Met | `logs/p2-final-full.log.gz` and structured raw diagnostics; no filter, `no-panic = true`, `check-overflow = "lazy"`. Both scheduler counts are zero. Whole-crate exit is 101 with 17,824 errors elsewhere. |
| A2 | Met with 2 crash exclusions | Only `ClassScheduler::{mut_local_rq_with,local_rq_with}` retain `trusted`/`ignore`. Each now has one executable forwarding line. Private helpers are checked under their declared callback effect. |
| A3 | Scheduler boundary inventoried and source-reviewed | `trust-ledger.json` has 640 records; the MIR-derived `ledger-scheduler.json` has 145 relevant records, all marked source-reviewed. This is source review, not library verification; 482 unrelated inherited inventory records remain unreviewed. Conditions, CFG and A3 are explicit. |
| A4 | Met conditionally | Local range, index, divisor, field and atomic-domain obligations have no diagnostics under those contracts. The three behavior-changing proposals below remain separate from proof-only edits. The four debug lifecycle assertions are absent under P1, not proved. |
| A5 | Met within this scope | 0 INV records, 0 open scheduler diagnostics. The two capacity sites close under P2; four debug assertion sites close under P1. `logs/pass2-resolutions.json` retains the old obligations and their resolutions. |
| A6 | Met | Kernel toolchain `nightly-2026-11-16`, ordinary `cargo check -p asterinas`, exit 0; `logs/p2-normal-kernel.log`. No boot/concurrency test was performed. |
| A7 | Met | Nine seeded defects and six independent `assert!(false)` probes were rejected, one mutation at a time, after the clean unfiltered run. All use scheduler-filtered runs and are restored. |
| A8 | Reported | Annotation/code churn, all round-3 runs, wall seconds, ledger categories/tiers, source hashes, patches and all 152 starting diagnostic mappings are retained. Discharge attribution is accounting, not individual ablation evidence. |

## What the scheduler’s panic freedom rests on

These are the dependencies in the scheduler-specific ledger. Exclusions are displayed separately from GEN so the table does not double-count them. Types/traits supporting function signatures are retained explicitly; the ledger is not a list of checked library bodies.

| Category | Records | Meaning |
|---|---:|---|
| LIB | 86 | Declared library value, range and collection semantics; argument preconditions still apply. |
| OSTD | 23 | Source-reviewed OSTD accessor and guard semantics. |
| CTX | 11 | Initialization, stable CPU topology, singleton and lock/registration context conditions. |
| FMT | 10 | Formatting implementations and sink do not panic or invent errors. |
| GEN | 9 | Generic callback, conversion, iterator and destruction conditions not fully expressible as effects. |
| A3 | 3 | Allocation and one-element amortised-growth capacity failures excluded by P2. |
| CFG | 1 | Release-image assertion configuration from P1. |
| INV | 0 | Unproved kernel state invariants accepted as assumptions. |
| exclusions | 2 | Unchecked dynamic callback adapters retained for reproduced Flux crashes. |

| Tier | Scheduler records | Full inventory records |
|---|---:|---:|
| 1 | 28 | 28 |
| 2 | 36 | 37 |
| 3 | 81 | 575 |

Tier 1 denotes an unindexed unconditional declaration; tier 2 an explicit condition; tier 3 an indexed signature/result. Tier 3 does not erase conditions in `condition_not_modelled`. There are 0 unreviewed records in the scheduler set. 35 inherited records were newly source-reviewed in this pass; the two smaller exclusions were also inspected.

The full inventory category counts, including unrelated declarations, are: LIB=580, A3=3, GEN=9, CTX=11, FMT=11, OSTD=23, exclusions=2, CFG=1.

## P1: release assertion configuration

`aster-exp7/Cargo.toml` now sets `[profile.dev] debug-assertions = false`. Cargo Flux derives its profile from dev. Captured compiler arguments contain `-C debug-assertions=off` **and** `-C overflow-checks=on`; there is no opt-level override (unoptimised dev). The Flux configuration remains `check-overflow = "lazy"`. Only the release image’s assertion setting is modeled, not a fully optimized release build.

Two probes were inserted separately in `Nice::value`: `debug_assert!(false)` produced zero scheduler diagnostics; `assert!(false)` produced a rejection. Both were restored. Evidence: `supplemental/p2-cfg-debug_assert.json`, `supplemental/p2-cfg-assert.json`, their patches and logs. One CFG ledger record contains this mechanism and evidence.

Crate-wide errors changed from 18,427 in pass 1 to 17,824 in the final run. In particular, 215 first-pass errors had a `debug_assert!`, `debug_assert_eq!` or `debug_assert_ne!` expansion chain; the second-pass whole-crate run has zero such errors (`logs/config-crate-effects.json`). The overall difference also includes P2 and the helper refactoring, so it is not an isolated causal count for P1. The intermediate unfiltered run had 17,826 errors, including two missing `current_cpu` contracts exposed by moving excluded logic into helpers.

## P2: abundant memory

The `BinaryHeap::push`, `VecDeque::push_back` and `Vec::push` contracts are unconditional with respect to capacity under A3 and retain their indexed length postconditions. Each has its own A3 record. The removed sufficient bound was:

```text
n < 18446744073709551615 && (n + 1) * T::size_of() <= 4611686018427387903
```

The ledger also records the exact growth-path conditions: on full-buffer growth, the ZST overflow branch must not be taken, checked `len + 1` must succeed, and the layout for `max(2*capacity, len+1, min_non_zero_cap(element_size))` must fit the allowed layout/isize byte bound. Allocation failure is excluded by P2. Nonpanicking custom allocator operations and heap comparisons are separate recorded generic conditions, not consequences of abundant memory.

Sources: toolchain `library/alloc/src/collections/binary_heap/mod.rs:745–750`; `vec/mod.rs:998–1013`; `collections/vec_deque/mod.rs:2405–2414,2911–2921`; `raw_vec/mod.rs:512–575,925–930`. The generic ZST length-overflow edge is recorded explicitly; the scheduler’s heap items, task/thread pairs and runqueue locks are non-ZST. No explicit-size request contract (`with_capacity`, `reserve`, `resize`, repetition) was strengthened or made unconditional. P2 closes the two growth sites; it does not prove a queue-size invariant.

## Fix proposals

1. **Correct the TSC ratio GCD.** The old loop stopped at remainder 1 and used the previous divisor. With frequency 1,000,000,001 it returned `(1, 1)` instead of `(1,000,000,000, 1,000,000,001)`; frequency 1 returned `(1, 0)` instead of `(1,000,000,000, 1)`. The new helper uses ordinary Euclid iteration and a bounded positive divisor. Nonzero calibrated frequency is CTX (`ostd::arch::tsc_freq`). Flux checks the stated range/division conditions; the exact ratio identity is tested separately, not a Flux postcondition.
2. **Widen fair time-slice arithmetic to u128.** The numerator product and weight sum are widened before division. This prevents a wrapping u64 sum from becoming a zero divisor and changes results at overflow boundaries. The weight is locally nonzero under its checked atomic domain. This does not prove that the scheduler's accumulated weight equals the mathematical sum of all queued weights.
3. **Recover from stale bitmap entries.** The real-time queue pop loop clears out-of-range padding or a bit whose queue is empty, and continues or returns None. This removes the bitmap-implies-nonempty unwrap. Valid-state queue order is preserved; inconsistent-state behavior changes from panic to recovery. No bitmap/queue agreement invariant is assumed.

Host validation extracted the old and new clock bodies and checked 10,002 positive frequencies, reproducing both old counterexamples. All 40 Nice-table values matched the old formula. A finite model compared 4,096 CPU traversal cases. These are in `supplemental/functional-results.json`; the CPU model is not an OS execution test. No kernel boot or concurrency test was performed.

## Smaller crash exclusions

The excluded scheduler methods now contain only:

```rust
self.with_local_rq_mut(|rq| f(rq))
self.with_local_rq(|rq| f(rq))
```

The two private generic helpers perform IRQ disabling, CPU ID lookup, array indexing, lock acquisition and invocation under `#[flux::no_panic_if(F::no_panic())]`. They use `CpuId::current_racy()` while the IRQ guard remains live; `PinCurrentCpu::current_cpu` is exactly that forwarding call in `ostd/src/cpu/id.rs:128–130`. No new OSTD contract was introduced for the helper. Both helpers have rejection probes, and the final full run has no helper diagnostics.

What remains unchecked is **2 executable lines total**, one callback forwarding line per excluded method (6 lines including signatures and closing braces, plus 4 exclusion attributes). The adapter closures on those lines are part of the exclusions. The previous bodies had 5 executable lines. The callback’s no-panic effect is assumed at this dyn interface; it is not proved by checking the generic helper.

Crash evidence is retained in `logs/prior-11-unexclude.log.gz` and `logs/prior-12-workaround.log.gz`: `crates/flux-infer/src/infer.rs:1107:17`, assertion `left == right` failed comparing `dyn FnMut`/`LocalRunQueue` predicates. This pass did not retry removal of the crashing dyn signatures. `logs/scheduler-exclusions.json` contains the exact final bodies.

## Scheduler ledger derivation and audit

The final tree was compiled with a scheduler filter and a diagnostic-only `-Zdump-mir=analysis & sched` capture. `logs/mir-final/` holds unoptimised analysis MIR. `scripts/pass2_dependencies.py` extracts direct calls, prunes literal false configuration branches, resolves concrete generic spellings to external declaration families and uses trait declarations where the concrete callee has no more-specific specification. `logs/scheduler-callee-mapping.json` retains every matched call with its MIR file/line, and separately retains unmatched calls rather than treating them as trusted extern contracts.

The scheduler ledger has 123 directly used function/trait-method records, 19 supporting type/trait records, 1 configuration record and 2 exclusions. It does not import all 517 unaudited declarations from pass 1. The highest-use inherited contracts were reviewed first: Deref’s default predicate, Option discriminants and combinators, Result/Try routing, slice iteration, and Vec construction. `source_reviewed` records actual source inspection; `call_sites` records MIR calls and is distinct from the inherited `used_by` diagnostic-accounting credit.

This is the requested direct extern-contract boundary, not a complete transitive proof of every callee, destructor, compiler intrinsic or OSTD implementation. Calls with no extern contract are listed separately; they may be local checked bodies, compiler-modeled operations, inferred library bodies or dynamic/generic effects. Inherited exclusions outside the scheduler remain in `logs/inherited-exclusions.json`. Source review is not a proof of library soundness, and the declared FMT/GEN/CTX/A3 conditions remain assumptions.

## Negative controls on the clean module

All controls below were run after A1 on the final source/specification configuration. Only one mutation was present at a time; each was restored before the next. Filter: `glob:**/sched/**`, scoped to aster-core only. Unrelated eager diagnostics can appear outside the filter; success here means a new scheduler-owned diagnostic, not merely Cargo exit 101.

| Control | Scheduler diagnostics | Result |
|---|---:|---|
| `p2-mut-priority-off-by-one` | 1 | Rejected |
| `p2-mut-weight-index` | 1 | Rejected |
| `p2-mut-cpu-bound` | 1 | Rejected |
| `p2-mut-removed-validation` | 1 | Rejected |
| `p2-mut-checked-to-unwrap` | 1 | Rejected |
| `p2-mut-zero-divisor` | 1 | Rejected |
| `p2-mut-weakened-field` | 2 | Rejected |
| `p2-mut-atomic-store-range` | 1 | Rejected |
| `p2-probe-nice` | 1 | Rejected |
| `p2-probe-weight` | 1 | Rejected |
| `p2-probe-rt` | 1 | Rejected |
| `p2-probe-clock` | 1 | Rejected |
| `p2-probe-rq-helper` | 1 | Rejected |
| `p2-probe-rq-read-helper` | 1 | Rejected |
| `p2-mut-cpu-index` | 1 | Rejected |

The nine defects cover priority +1 against the 100-entry array, weight table index +1, CPU construction bound made inclusive, CPU runqueue array index +1, removed bitmap-index validation, checked Option propagation replaced by unwrap, zero divisor, widened Nice atomic field invariant, and an out-of-domain atomic store. The six assertion probes cover Nice access, weight lookup, real-time construction, clock GCD and both runqueue helpers. Detailed spans/owners and exact patches are in `supplemental/a7-results.json` and `supplemental/p2-*.patch`. `p2-restored-clean` has zero scheduler diagnostics; the final whole-crate source hash snapshot still matches the restored tree.

## What a kernel developer would have to review

Review the three fix proposals above, the one-line dyn callback exclusions, and the following CTX assumptions. There are no INV assumptions. Also review the existing round-3 changes to retained Thread Arcs/queue footprint, narrowed atomic API, manual Debug output, and dense CPU scanning; these preserve intended scheduling behavior but are not claims of identical performance or reference-count timing.

| CTX item | Condition |
|---|---|---|
| `ostd::sync::SpinLock<T, G>::lock` | CPU-local state is initialized, preemption-guard nesting does not wrap, and G::guard/read_guard plus guard destruction do not panic. These spin locks do not sleep; no not-in-atomic-mode condition is imposed. |
| `ostd::task::scheduler::inject_scheduler` | SCHEDULER is neither initialized nor poisoned, including by implicit FIFO scheduler access; this injection is the unique initialization. |
| `spin::once::Once<T, R>::get` | Every use of this strengthened get contract occurs after that Once completed initialization. In this module it is the SCHEDULER_STATS singleton. |
| `ostd::cpu::num_cpus` | CPU enumeration is complete before scheduler construction and NUM_CPUS remains fixed, as required by OSTD initialization; cpu_count() denotes that fixed count. |
| `ostd::cpu::CpuId::current_racy` | CPU-local CURRENT_CPU has been initialized to a valid CPU ID; CPU topology is fixed. The IS_CURRENT_CPU_INITED assertion itself is absent under P1, but valid initialization still underlies the returned range. Scheduler selection and local runqueue helpers keep the IRQ guard live while using the ID. |
| `spin::once::Once<T, R>::call_once` | The Once is not poisoned; initializer no-panic is a checked F effect. |
| `ostd::timer::register_callback_on_cpu` | CPU-local callback storage is initialized and unborrowed; registration is outside a timer callback. Internal Vec::push allocation and amortised-growth capacity failure are excluded by project A3/P2 (see alloc::vec::Vec<T, A>::push), not proved from callback count. Stored callbacks must obey timer callback context rules and not panic. |
| `ostd::task::scheduler::enable_preemption_on_cpu` | CPU-local callback storage is initialized and unborrowed; registration is outside a timer callback. Internal Vec::push allocation and amortised-growth capacity failure are excluded by project A3/P2 (see alloc::vec::Vec<T, A>::push), not proved from callback count. Stored callbacks must obey timer callback context rules and not panic. |
| `ostd::arch::tsc_freq` | TSC calibration has completed successfully and its stored frequency is nonzero. |
| `ostd::sync::RwLock<T, G>::write` | CPU-local state is initialized, preemption-guard nesting does not wrap, and G::guard/read_guard plus guard destruction do not panic. These spin locks do not sleep; no not-in-atomic-mode condition is imposed. |
| `ostd::sync::RwLock<T, G>::read` | CPU-local state is initialized, preemption-guard nesting does not wrap, and G::guard/read_guard plus guard destruction do not panic. These spin locks do not sleep; no not-in-atomic-mode condition is imposed. |

The lock records concern CPU-local guardian state; these spin locks do not sleep. Review FMT sinks and callbacks, allocator/comparator/destructor conditions and P1/P2 as part of the declared trust boundary. Lazy overflow checking is not a proof of arithmetic accuracy. No theorem is established for allocator exhaustion, arbitrary panicking destructors, undefined behavior, stack exhaustion, deadlock, or debug images.

## Total round-3 cost

Counts below cover both passes against the original exp5 starting tree. Annotation counts are physical lines containing each Flux annotation kind, not proof obligations.

| Scheduler annotation kind | Starting | Final |
|---|---:|---:|
| field | 0 | 10 |
| ignore | 2 | 2 |
| no_panic_if | 4 | 5 |
| sig | 6 | 17 |
| spec | 0 | 2 |
| trusted | 2 | 2 |

New/changed kernel annotation lines across all changed clone files: field=10, sig=13, spec=2, no_panic_if=2.

| Executable line churn | Added | Removed |
|---|---:|---:|
| Behavior-preserving edits | 349 | 178 |
| Three fix proposals | 35 | 24 |
| Total | 384 | 202 |

Line churn excludes blank/comment/attribute lines, includes signatures/imports/braces, and is not an AST statement count. The configuration line and three growth contract changes are reported separately as CFG/A3. `logs/change-cost.json` contains per-file counts.

| Check cost, both passes | Runs | Subprocess wall seconds |
|---|---:|---:|
| Flux, including failed attempts and controls | 57 | 2117.182 |
| Of those, unfiltered whole-crate runs | 3 | 1273.782 |
| Ordinary kernel/core checks | 3 | 65.102 |

Final unfiltered run: 426.783 seconds. This pass elapsed approximately 26.5 minutes from its recorded start through artifact collection. Pass 1 did not record total development wall time; its measured subprocess wall time is included above. No invented full-round development-time estimate is given. `logs/runs.json` enumerates all recorded invocations.

Final target size: 2,545,716,089 bytes apparent size (`du -sh`: 2.5G), below 3 GB. Each full run checked `free -g` and required at least 9 GiB available; availability is recorded in `logs/full-runs.json`. Runs in this clone were sequential.

The 152 starting diagnostic instances are accounted for as follows; the six first-pass residual entries became eight diagnostics, now closed under P1/P2:

| Closure technique | Starting instances |
|---|---:|
| Declared lock/guardian context | 10 |
| Clock context plus bounded GCD fix | 5 |
| FMT family and explicit equivalent Debug implementations | 30 |
| Widen fair time-slice arithmetic (fix proposal) | 1 |
| A3/P2 amortised-growth assumption | 2 |
| Carry checked Task/Thread pairs in queues | 4 |
| Source-cited library/OSTD contract | 24 |
| Proved nonzero atomic weight domain | 1 |
| CFG/P1 release assertions | 4 |
| Length-indexed bitvec contracts and bitmap recovery fix | 15 |
| Proved atomic priority range | 1 |
| Equivalent explicit comparison/loop/refined combinator | 8 |
| CPU-count refinements and explicit bounded traversal | 19 |
| Bounded scalar load-average arithmetic | 5 |
| Declared singleton/registration context | 4 |
| Narrow atomic API and prove stable admissible values | 18 |
| Expose lock guard; invoke callback in its effect scope | 1 |

## Reproduction and integrity

Clone: `/root/no-panic-tools/aster-exp7`; target: `/root/no-panic-tools/target-flux7`. The original exp5 starting clone was hash-checked and remains unchanged. The main kernel worktree was not edited outside this output directory. No network, package installation, stash, commit or push was used.

Final command, from the clone’s `kernel/` directory:

```sh
cargo +nightly-2026-11-23 flux check -p aster-core --target x86_64-unknown-none --message-format short
```

```text
CARGO_TARGET_DIR=/root/no-panic-tools/target-flux7
VDSO_LIBRARY_DIR=/root/linux_vdso
CARGO_NET_OFFLINE=true
CARGO_INCREMENTAL=0
CARGO_UNSTABLE_BUILD_STD=core,alloc,compiler_builtins
CARGO_UNSTABLE_BUILD_STD_FEATURES=compiler-builtins-mem
RUSTFLAGS=--check-cfg cfg(ktest) -C no-redzone=y -C relocation-model=static -C target-feature=+ermsb
FLUXFLAGS=-Fcatch-bugs -Fsummary -Ftimings -Ffixpoint-timeout=20
FLUX_DRIVER=/root/Workspace/asterinas-no-panic/no-panic/prototypes/complete-sched/scripts/capture.py
STOIC_RUN_LABEL=p2-final-full
```

No include or `--only-check` filter was active. `STOIC_DUMP_MIR` was unset in the final full run. The transparent capture wrapper retains JSON diagnostics. Exact invocation, status and flags: `logs/p2-final-full-invocation.json`, `logs/final-run.json`, `logs/p2-final-full.log.gz`, `logs/p2-final-full-raw.jsonl.gz`.

Ordinary final build command used the same target/environment with:

```sh
cargo +nightly-2026-11-16 check -Zbuild-std=core,alloc,compiler_builtins -Zbuild-std-features=compiler-builtins-mem -p asterinas --target x86_64-unknown-none --message-format short
```

It exited 0 in 37.154 seconds, with warnings. This is a compile check.

`patches/kernel-and-wiring.patch` is against the original exp5 starting tree, `patches/specs.patch` against the previous scheduler experiment’s specs, and `patches/pass2.patch` against this pass’s saved starting snapshot. The first two passed `git apply --check` without modifying their baseline trees. `REPORT-pass1.md` and `logs/pass1/` preserve the previous conclusions.

`logs/final-source-sha256.txt` inventories every changed clone source/config file and the spec sources/manifests. `logs/p2-final-full-source-sha256.json` proves the final unfiltered source/spec snapshot was restored after every control. `logs/source-integrity.json` records verification. Run `sha256sum -c logs/final-source-sha256.txt` from this output directory.

The established result is **zero diagnostics under the listed assumptions and exclusions**.
