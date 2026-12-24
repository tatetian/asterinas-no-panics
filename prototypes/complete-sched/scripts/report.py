from pathlib import Path
import json,collections,hashlib
O=Path(__file__).resolve().parent.parent
s=json.loads((O/'logs/final-summary.json').read_text());ledger=json.loads((O/'trust-ledger.json').read_text())
run=dict(cwd='/root/no-panic-tools/aster-exp7/kernel',command=['cargo','+nightly-2026-11-23','flux','check','-p','aster-core','--target','x86_64-unknown-none','--message-format','short'],environment=dict(CARGO_TARGET_DIR='/root/no-panic-tools/target-flux7',VDSO_LIBRARY_DIR='/root/linux_vdso',CARGO_NET_OFFLINE='true',CARGO_INCREMENTAL='0',CARGO_UNSTABLE_BUILD_STD='core,alloc,compiler_builtins',CARGO_UNSTABLE_BUILD_STD_FEATURES='compiler-builtins-mem',RUSTFLAGS='--check-cfg cfg(ktest) -C no-redzone=y -C relocation-model=static -C target-feature=+ermsb',FLUXFLAGS='-Fcatch-bugs -Fsummary -Ftimings -Ffixpoint-timeout=20',FLUX_DRIVER=str(O/'scripts/capture.py'),STOIC_RUN_LABEL='final-full'),manifest_flux_metadata={'enabled':True,'no-panic':True,'check-overflow':'lazy','include':None},exit_status=101,elapsed_seconds=s['full_seconds'],raw_primary_module_diagnostics=4,module_owned_diagnostics=8)
(O/'logs/final-run.json').write_text(json.dumps(run,indent=2)+'\n')
open_rows=[
 dict(id='fair-queue-capacity',file='sched_class/fair.rs',line=274,diagnostics=2,statement='Before every BinaryHeap::push, n < usize::MAX and (n+1)*size_of::<FairQueueItem>() <= isize::MAX/2.',reason='The mutable queue interface carries no upper bound or resource budget across enqueue operations. Finite current length does not establish spare capacity for another insertion.'),
 dict(id='rt-queue-capacity',file='sched_class/real_time.rs',line=128,diagnostics=2,statement='Before every VecDeque::push_back, n < usize::MAX and (n+1)*size_of::<SchedEntity>() <= isize::MAX/2.',reason='No queue-length bound is preserved across the trait and per-priority queue updates. Allocation failure and capacity overflow are different conditions; excluding OOM does not prove the explicit capacity precondition.'),
 dict(id='idle-slot-empty',file='sched_class/idle.rs',line=34,diagnostics=1,statement='IdleClassRq::enqueue is called only when self.entity is None.',reason='The SchedClassRq trait permits enqueue on arbitrary mutable receiver state. A trial refined precondition moved failures to trait compatibility and callers; it did not prove the scheduler lifecycle.'),
 dict(id='stop-slot-empty',file='sched_class/stop.rs',line=35,diagnostics=1,statement='StopClassRq::enqueue is called only when self.entity is None.',reason='The SchedClassRq trait does not expose the required slot typestate; scheduler scheduling transitions are not modeled relationally.'),
 dict(id='spawn-cpu-unassigned',file='sched_class/mod.rs',line=228,diagnostics=1,statement='If task.cpu().set_if_is_none fails, EnqueueFlags is not Spawn.',reason='This relates the enqueue flag to external task lifecycle and concurrent CPU-assignment state. Neither the Scheduler interface nor AtomicCpuId contract expresses it.'),
 dict(id='missing-last-cpu-means-spawn',file='sched_class/mod.rs',line=307,diagnostics=1,statement='If thread.sched_attr().last_cpu() is None at select_cpu entry, EnqueueFlags is Spawn.',reason='This is a relation between a shared optional field and an API argument across lifecycle transitions; the current local field refinements do not establish it.')]
for r in open_rows:r['status']='open_not_assumed';r['module_prefix']='kernel/core/src/sched/'
(O/'open-obligations.json').write_text(json.dumps(open_rows,indent=2)+'\n')
report='''# Scheduler conditional-completion experiment: incomplete

## Result against A1–A8

The scheduler did **not** reach conditional completion. The final unfiltered whole-crate Flux run has **4 diagnostics whose raw primary span is in scheduler files** and **8 diagnostics owned by scheduler definitions**, at **6 source sites**. The latter count includes macro-expanded assertions. No panic-free scheduler theorem is claimed.

| Criterion | Result | Evidence / limitation |
|---|---|---|
| A1: zero open diagnostics | **Not met** | 4 primary-span diagnostics; 8 module-owned diagnostics. Final whole-crate exit 101; 18,427 compiler-reported errors across the crate. |
| A2: no kernel exclusions except crashes | **Met with two inherited crash exclusions** | `ClassScheduler::mut_local_rq_with` and `local_rq_with`; prior crash evidence retained. No new module `trusted` or `ignore`. These bodies are excluded, not checked. |
| A3: complete, source-justified trust ledger | **Not met** | `trust-ledger.json` inventories 639 records. 120 external records are marked source-reviewed, 517 inherited records were not freshly audited, and 2 records describe exclusions. Unresolved inherited citations and side conditions remain explicit. This is not a complete audited trust boundary. |
| A4: prove kernel facts | **Partial** | Range, nonzero-weight, CPU-array and arithmetic obligations were addressed through refinements/refactoring under the declared external contracts. Six own-state obligation sites remain. Three behavior-changing fix proposals are separate below. |
| A5: isolate unproved invariants | **Not met; failures remain visible** | No accepted `INV` assumptions (0). Six unproved sites remain as actual diagnostics in `open-obligations.json`; the requested smallest isolated trusted preconditions were not completed. Zero `INV` does not mean all kernel invariants were proved. |
| A6: ordinary kernel build | **Met** | `cargo +nightly-2026-11-16 check -p asterinas` with build-std and the target/environment below passed, exit 0. The separate aster-core check also passed. |
| A7: clean-module negative controls | **Not met / blocked by A1** | No eight-defect suite on a clean module was possible. Five separate `assert!(false)` probes, plus a sixth in a formatting iterator closure, were rejected and restored; these are supplemental checks only. |
| A8: cost and starting-diagnostic accounting | **Reported, with attribution limitation** | Counts, all 34 Flux runs, two ordinary checks, patches, and all 152 starting diagnostics are recorded. Attribution records disappearance/replacement and supporting contracts, not independent ablation proofs of each discharge. |

## What remains and why work stopped

The remaining assertions were preserved. Neither an unconditional library no-panic contract nor an unrelated context assumption would justify these own-state facts. The queue interfaces need a resource bound; the singleton and enqueue assertions need lifecycle relations propagated through scheduler traits and shared task state. The current refinements do not supply those relations. A trial empty-slot precondition exposed new trait/caller failures rather than completing the proof (`logs/28-singleton-precondition.log`). This is a limitation of this implementation and proof attempt, not a claim that Flux can never express a suitable redesigned interface.

| Source relative to `kernel/core/src/sched/` | Errors | Unproved obligation |
|---|---:|---|
| `sched_class/fair.rs:274` | 2 | Heap length leaves room for another element and for amortized byte-capacity growth. |
| `sched_class/real_time.rs:128` | 2 | Deque length leaves room for another element and for amortized byte-capacity growth. |
| `sched_class/idle.rs:34` | 1 | The old idle slot is empty at enqueue. |
| `sched_class/stop.rs:35` | 1 | The old stop slot is empty at enqueue. |
| `sched_class/mod.rs:228` | 1 | A task already assigned to a CPU is not being enqueued with `Spawn`. |
| `sched_class/mod.rs:307` | 1 | A thread lacking `last_cpu` is being enqueued with `Spawn`. |

The capacity contracts require `n < 18446744073709551615` and `(n + 1) * T::size_of() <= 4611686018427387903`. The latter is a conservative half-isize bound allowing amortized doubling, not an assertion that all larger queues panic. These conditions are not proved at the two enqueue sites. Allocation success is separately assumed; it cannot substitute for a capacity-overflow proof. The four other diagnostics are explicit debug assertions retained by this build profile, not demonstrated failures in an ordinary scheduling execution.

The raw primary spans for those assertions are in Rust's macro definitions. Counting only `kernel/core/src/sched/` text in primary spans would miss them. `scripts/analyze.py` also parses Flux's definition-owner notes and macro-expansion locations. Full records are in `logs/residual-diagnostics.json` and `.md`. Flux timings list 153 scheduler-owned entries in `logs/checked-sched-bodies.json`; timing presence is not a claim that each entry completed successfully or that every nested closure has an independently checked coverage record.

## Proof changes and declared assumptions

The generated Nice and policy-kind atomic APIs were replaced with concrete constructors, loads and stores using Relaxed ordering. Existing kernel callers were updated and compile. The atomic external model preserves a stable allowed-value predicate, not a snapshot of a concurrent value. Fixed-domain constructors avoid the failed polymorphic-constructor inference. Stores must preserve the predicate. Priority values remain 1..=99; Nice values remain -20..=19; fair weights have a nonzero low component. The ordinary build verifies API compatibility for existing kernel callers, not for hypothetical downstream callers of the removed methods.

`nice_to_weight` uses the same 40 literal values as the previous computed table. A nominal positive `FairWeight` type and field refinements make the pending-weight lock and atomic paths carry nonzero values. Equivalent comparisons/addition/subtraction replace flag arithmetic that the solver could not use directly. The load-average calculation uses bounded integer multiplication/division with a checked assertion on the narrowed result.

Queues carry `(Arc<Task>, Arc<Thread>)` after the existing checked task-to-thread conversion, removing repeated membership unwraps. The policy callback is invoked directly while holding an exposed lock guard so its `no_panic_if(F::no_panic())` effect remains visible. Explicit CPU traversal and a refined runqueue slice connect every index to the fixed CPU count. The CPU count's stability and initialized CPU-local context are **assumed**, as recorded in the CTX entries; the allocation length and local bounds are checked under those assumptions.

Manual Debug implementations replace derives that call internal formatting helpers with additional hidden string preconditions. The FMT records form one contract family: user formatting and the sink must not panic or manufacture formatting errors. `DebugList::entries` additionally has a GEN bound on iterator operations/destruction. These contracts do not establish a theorem for arbitrary formatting implementations; the family conditions apply wherever the contracts are used.

The active specification crate is `specs/stoic-sched-specs`, importing the copied `flux-core` and `flux-alloc` ports. `stoic-core-specs` and `stoic-ostd-specs` are retained reference copies, not linked. The active atomic contracts are global external declarations, so their strengthened constructor domains can create obligations elsewhere in aster-core; this run does not verify the rest of that crate.

The ledger's required fields are present on every record. `audit_status` distinguishes source-reviewed contracts, inherited unaudited declarations, and excluded bodies. `used_by` counts credited supporting instances among the original 152 diagnostics; several contracts can support one instance. Zero means no credited closure in that population, not that the contract is unused. These counts are conservative accounting assignments, not measured individual causal effects. Inherited generic effects, unsafe-memory conditions and implicit destruction remain audit gaps. Consequently, absence of a final diagnostic is conditional evidence from Flux and must not be promoted to independently established library truth.

## Fix proposals

1. **Correct the TSC ratio GCD.** The old loop stopped at remainder 1 and used the previous divisor. With frequency 1,000,000,001 it returned `(1, 1)` instead of `(1,000,000,000, 1,000,000,001)`; frequency 1 returned `(1, 0)` instead of `(1,000,000,000, 1)`. The new helper uses ordinary Euclid iteration and a bounded positive divisor. Nonzero calibrated frequency is CTX (`ostd::arch::tsc_freq`). Flux checks the stated range/division conditions; the exact ratio identity is tested separately, not a Flux postcondition.
2. **Widen fair time-slice arithmetic to u128.** The numerator product and weight sum are widened before division. This prevents a wrapping u64 sum from becoming a zero divisor and changes results at overflow boundaries. The weight is locally nonzero under its checked atomic domain. This does not prove that the scheduler's accumulated weight equals the mathematical sum of all queued weights.
3. **Recover from stale bitmap entries.** The real-time queue pop loop clears out-of-range padding or a bit whose queue is empty, and continues or returns None. This removes the bitmap-implies-nonempty unwrap. Valid-state queue order is preserved; inconsistent-state behavior changes from panic to recovery. No bitmap/queue agreement invariant is assumed.

Host validation extracted the old and new clock bodies and checked 10,002 positive frequencies, reproducing both old counterexamples. All 40 Nice-table values matched the old formula. A finite model compared 4,096 CPU traversal cases. These are in `supplemental/functional-results.json`; the CPU model is not an OS execution test. No kernel boot or concurrency test was performed.

## What a kernel developer would have to review

Review the three fix proposals above and the six open obligations. There are no accepted INV entries to approve; the missing lifecycle/capacity proofs are still required. Review the additional Thread Arc retention and queue footprint, atomic API narrowing, manual Debug output, and dense CPU scanning cost for sparse affinities. These are classified as preserving intended scheduling behavior, not as a proof of identical allocation, reference-count timing, or performance.

The following CTX records require separate execution-context justification. They are assumptions, not checked whole-program facts:

| Ledger ID | Condition not modeled |
|---|---|
'''
for r in ledger:
 if r['category']=='CTX':report+=f"| `{r['id']}` | {r['condition_not_modelled']} |\n"
report+='''
The spin-lock conditions concern CPU-local guard state and generic guardian effects; these locks do not sleep. Callback registration also assumes storage is unborrowed and has growth room. That resource side condition needs explicit review rather than being mistaken for an unconditional OSTD property. Completing the 517 inherited contract audits and the generic allocator/comparator/Drop conditions is also necessary before claiming A3.

## Exclusions and model limits

Only these two scheduler methods retain `flux::trusted` and `flux::ignore`:

| Method | Prior reproduced crash |
|---|---|
| `<ClassScheduler as Scheduler>::mut_local_rq_with` | `crates/flux-infer/src/infer.rs:1107:17`, `assertion left == right failed`, comparing dyn FnMut/LocalRunQueue trait predicates. |
| `<ClassScheduler as Scheduler>::local_rq_with` | Same signature, on the immutable callback variant. |

The prior repro logs are copied as `logs/prior-11-unexclude.log.gz` and `logs/prior-12-workaround.log.gz`. The crashes were not re-run in this round. The exclusions have explicit GEN ledger records and `logs/scheduler-exclusions.json`; their bodies are not verified. Inherited exclusions outside the scheduler are inventoried in `logs/inherited-exclusions.json` and remain outside this module result.

The requested lazy-overflow mode does not prove arithmetic accuracy or exclude wrapping results; explicit debug assertions remain obligations. This is not a proof against undefined behavior, stack exhaustion, allocator failure, deadlock, or arbitrary panicking destructors. Source-reviewed external contracts still have the recorded allocator, generic-effect and context conditions. The incomplete inherited audit further limits the trust claim.

## Supplemental rejection controls

Each temporary mutation was applied alone and restored before the final full run. All five requested false-assertion shapes were rejected at the inserted site:

| Function | `assert!(false)` rejected |
|---|---|
| `AtomicNice::load` | Yes |
| `RealTimeAttr::update` | Yes |
| `FairAttr::update_vruntime` | Yes |
| `compute_tsc_factors` | Yes |
| `ClassScheduler::consider_cpu` | Yes |

A sixth false assertion inside the formatting iterator closure was also rejected. Patches, raw diagnostics and results are in `supplemental/` and `logs/probe-*`. These checks show rejection at those sites under the local assumptions; they do not establish global consistency of every contract. No off-by-one/removed-validation eight-defect suite qualifies for A7 because A1 was never achieved.

## Cost and accounting

Counts are against the exact starting working tree of `aster-exp5`, not its git HEAD. Fifteen clone files changed, including manifest/lock wiring and four callers outside the scheduler. The annotation counts below count physical attribute lines:

| Kernel annotation kind | Starting total | Final total | Added lines in diff |
|---|---:|---:|---:|
| `sig` | 6 | 15 | 11 |
| `field` | 0 | 10 | 10 |
| `spec` | 0 | 2 | 2 |
| `no_panic_if` | 4 | 3 | 0 |
| `trusted` | 2 | 2 | 0 |
| `ignore` | 2 | 2 | 0 |

Two old signature lines and one conditional-effect line were removed/replaced. There are no kernel type-level `invariant` attributes. Executable-line churn excludes blank lines, comments and attributes but includes signatures, imports and braces:

| Classification | Added | Removed |
|---|---:|---:|
| Intended behavior-preserving refactoring | 340 | 175 |
| Three fix proposals | 35 | 24 |
| Total | 375 | 199 |

This is physical line churn, not an AST statement count or an equivalence proof. Per-file and fix-region counts are in `logs/change-cost.json`.

| Ledger category | Records |
|---|---:|
'''
for k in ['LIB','OSTD','CTX','FMT','GEN','INV']:report+=f"| {k} | {s['ledger_by_category'].get(k,0)} |\n"
report+='''
| Ledger tier | Records |
|---|---:|
'''
for k in ['1','2','3']:report+=f"| {k} | {s['ledger_by_tier'].get(k,0)} |\n"
report+='''
These 639 inventory records include inherited type and function contracts and the two exclusions. They are not 639 completed source audits; tier/category labels on inherited records remain subject to that audit.

The previous report supplied 152 rendered diagnostic instances. Of those, 146 have no final diagnostic for the mapped starting obligation; six remain/reappear as eight errors because each collection enqueue now has two explicit capacity preconditions. These numbers are not 146 independently proved functions. The complete per-instance mapping, including supporting ledger IDs, is `logs/starting-diagnostic-accounting.json` / `.md`:

| Technique / outcome | Starting diagnostic instances |
|---|---:|
'''
for k,v in s['techniques'].items():report+=f'| {k} | {v} |\n'
report+=f'''
| Check cost | Count | Measured subprocess wall seconds |
|---|---:|---:|
| All Flux invocations, including failed specification attempts and probes | {s['flux_runs']} | {s['flux_seconds']:.3f} |
| Of those, final unfiltered full run | 1 | {s['full_seconds']:.3f} |
| Ordinary checks (aster-core and asterinas) | {s['normal_runs']} | {s['normal_seconds']:.3f} |

`logs/runs.json` enumerates every recorded check. Summed subprocess wall time is not total development time. Final target size: **1,766,875,905 bytes apparent size; `du -sh` 1.7G**, below 3 GB. Target: `/root/no-panic-tools/target-flux7`. Only one full run was launched. `free -g` and MemAvailable were checked first; the recorded availability exceeded 9 GiB (`logs/pre-full-memory.txt`, `logs/full-runs.json`).

## Reproduction and artifacts

Working copy: `/root/no-panic-tools/aster-exp7`, copied from `/root/no-panic-tools/aster-exp5`. The original clone's 3,091 inventoried source files still match their starting hashes. The main kernel worktree was not edited outside this output directory. No packages, network access, commits, stash or pushes were used.

The exact final command, from `/root/no-panic-tools/aster-exp7/kernel`, was:

```sh
cargo +nightly-2026-11-23 flux check -p aster-core --target x86_64-unknown-none --message-format short
```

The aster-core manifest has `enabled = true`, `no-panic = true`, and `check-overflow = "lazy"`. No include filter or `--only-check` was used in the final run. Environment:

```text
CARGO_TARGET_DIR=/root/no-panic-tools/target-flux7
VDSO_LIBRARY_DIR=/root/linux_vdso
CARGO_NET_OFFLINE=true
CARGO_INCREMENTAL=0
CARGO_UNSTABLE_BUILD_STD=core,alloc,compiler_builtins
CARGO_UNSTABLE_BUILD_STD_FEATURES=compiler-builtins-mem
RUSTFLAGS=--check-cfg cfg(ktest) -C no-redzone=y -C relocation-model=static -C target-feature=+ermsb
FLUXFLAGS=-Fcatch-bugs -Fsummary -Ftimings -Ffixpoint-timeout=20
```

`scripts/capture.py` was the transparent FLUX_DRIVER wrapper; its path and label are in `logs/final-run.json`. The captured compiler invocation is in `logs/invocations/aster_core.json`. Final exit status: **101**. `logs/final-full.log.gz` preserves the command, flags, output, status and elapsed time; `logs/final-full-raw.jsonl.gz` preserves structured diagnostics before Cargo's short rendering.

The ordinary final command used the same target/environment with the kernel's own toolchain:

```sh
cargo +nightly-2026-11-16 check -Zbuild-std=core,alloc,compiler_builtins -Zbuild-std-features=compiler-builtins-mem -p asterinas --target x86_64-unknown-none --message-format short
```

It exited **0** in **11.916 seconds**, with warnings (`logs/final-normal-kernel.log`). This is a compile check, not a boot test.

`patches/kernel-and-wiring.patch` applies to the starting exp5 working tree; `patches/specs.patch` applies to the previous output's spec directory structure. Both passed `git apply --check` without modifying those starting trees (`logs/patch-validation.json`). The copied specs contain intentional absolute paths to this experiment. `scripts/check.py LABEL sched` filters aster-core only and restores its manifest; `LABEL full` is unfiltered. Its printed/logged `exit` field is the compiler status; the Python script itself does not propagate a failed compiler exit code.

`logs/final-source-sha256.txt` is a sha256sum-format inventory of all changed clone files and the copied Rust/spec manifests and lockfiles (75 files). `logs/final-source-sha256.json` holds the same hashes. All match the frozen final source after the ordinary build and restored probes; `logs/source-integrity.json` records that check. Verify with:

```sh
sha256sum -c logs/final-source-sha256.txt
```

The report, ledger, open obligations, scripts, patches and logs are retained for review. This result is partial verification with explicit remaining failures, not the requested completed scheduler.
'''
(O/'REPORT.md').write_text(report)
print('Wrote report, final-run.json, and six open obligations')
