# P9: in-place scheduler no-panic experiment

## Result

**The zero-diagnostic target was not achieved.** The final unfiltered aster-core
run reports **152 diagnostics located in `kernel/core/src/sched/`**, versus
the supplied 257-instance census. It checks 157 scheduler function/static
owners, including **152 functions and five static initializers**; two of the
154 functions remain excluded for reproduced Flux failures. The original
`SchedPolicyState::set` exclusion was removed. No new kernel trusted/ignore
annotation was added.

The ordinary `nightly-2026-11-16` cargo check **passed**. All seven isolated
mutations were rejected at their changed sites. Positive ranged-value
construction probes have no probe diagnostics, and a false assertion under the
three modeled type invariants is rejected. These are partial verification
results, not a panic-free scheduler or kernel theorem.

Seven executable API-level panic witnesses were reproduced using the unchanged
aster-seed Nice source, its actual atomic-wrapper macro, and the actual ranged
integer source: invalid load/store/compare-exchange orderings; panicking Into,
update, and try_update callbacks; and a panicking formatting sink. The host
witness disables both overflow checks and debug assertions. It does **not** show
a panic during the kernel's normal scheduler execution. The unconstrained API
claim is false; the operational claim additionally requires caller, context,
shared-state, and object-membership obligations that remain unproved.

## Reproducibility and scope

Private clone: `/root/no-panic-tools/aster-exp5`, copied from aster-seed. Target:
`/root/no-panic-tools/target-flux5`. The seed and main kernel worktree were not
modified. No network, packages, or main-worktree commits were used.

Apply `patches/sched.patch` and `patches/wiring.patch` to a fresh copy of the
seed. Both are git-generated diffs against the seed's **working-tree state**,
not against its HEAD (which would incorrectly include the census exclusions).
The copied specs have intentional absolute local paths. `scripts/check.py`
reproduces checks; mode `full` has no include/only-check filter. Mode `sched`
sets the include pattern only in the aster-core manifest, restoring it after
checking, so the spec crates themselves are checked unfiltered.

The active dependency is `stoic-sched-specs`, importing the copied `flux-core`
and `flux-alloc` no_std ports. The old `stoic-core-specs` and `stoic-ostd-specs`
are retained reference copies, **not linked**. In particular, their specialized
signal atomic model and frame allocator assumptions are not active.

The final command, flags, status and timing are in `logs/final-full.log.gz`.
The frozen kernel source hashes are in `logs/final-source-sha256.json`; active
spec-source hashes are in `logs/final-spec-sha256.json`. Temporary
mutants and vacuity probes were restored before this run. Complete residuals,
with a reason and the required justification class for each, are in
`logs/residual-diagnostics.md` and `.json`. The whole crate remains red outside
the scheduler as well: 19852 compiler-reported errors.

The supplied Cargo/Flux profile retains debug assertions. Lazy overflow models
the requested wrapping arithmetic, but does not remove explicit debug_assert
calls. Their extra obligations are retained and identified in the residual
list, not silently counted as release-runtime bugs. The seven host API witnesses
are independently confirmed with debug assertions disabled.

| Evidence | Result | Wall seconds |
|---|---|---:|
| Final unfiltered aster-core check | 152 scheduler diagnostics; exit 101 | 452.134 |
| Filtered scheduler check, final implementation (`21-helper`) | 152 scheduler diagnostics | 24.518 |
| Ordinary pinned-toolchain check | passed | 11.593 |
| Full runs launched | 2 (never concurrent with another P9 full run) | |

Filtered checks include some external-macro generated bodies outside the module.
This spillover is not evidence about those unrelated modules. Neither the
filtered result nor any selected probe is used as the final module proof. There were 37 recorded check invocations, including
configuration/specification failures, seven mutants, two vacuity controls, two
full runs, two ordinary builds, and additional closure/helper coverage controls. Their summed measured subprocess time is
1986.790 seconds; this is not a measurement of human development time.
Before each full run the runner checked `free -g` and MemAvailable. The final
run began with 29016412160 bytes available; both launches exceeded 9 GiB. Final target size: 1.5G.
Final artifact size: 9.3M. Final disk free: 15.65 GiB.

## Coverage and diagnostic accounting

The original census inventories 150 checked scheduler functions and five checked
static initializers. Adding the three original excluded functions gives 153
functions / 158 function-or-static owners. The main patch adds one consider_cpu
helper and no static, giving 154 functions / 159 owners. It removes one exclusion,
so 152 functions plus five statics are checked and two functions remain excluded. Final per-owner timings are in
`logs/checked-sched-bodies.json`. Flux processes nested closures within their owners;
there is no independently measured closure-body coverage count, and the coverage
probe below demonstrates a diagnostic gap within an already-failing owner.

A lower diagnostic count is not automatically that many discharged obligations.
Short-format diagnostics can coalesce generated-macro instances; the table counts
rendered diagnostic instances and retains the complete log for inspection.
Imported value contracts can replace a transitive-panic warning with a refinement
precondition, and removing an exclusion exposes additional obligations. The
257-entry `logs/baseline-ledger.json` maps baseline locations through the actual
source diff. It conservatively treats every baseline diagnostic at a location
still reporting an error as remaining/replaced. It explicitly treats the two
new leaf preconditions as relocations, not completed end-to-end proofs.
The mapping yields 63 instances with no final diagnostic at the mapped site (proposed classes: {'J3': 62, 'J4': 1}), 191 remaining/replaced instances, and 3 relocated precondition instances. The moved CPU-candidate obligations are explicitly mapped to the new helper and retained as unresolved.

| File | Baseline file-location diagnostics | Final |
|---|---:|---:|
| mod.rs | 0 | 0 |
| nice.rs | 39 | 14 |
| sched_class/fair.rs | 29 | 11 |
| sched_class/idle.rs | 0 | 3 |
| sched_class/mod.rs | 61 | 39 |
| sched_class/policy.rs | 47 | 28 |
| sched_class/real_time.rs | 52 | 38 |
| sched_class/stop.rs | 0 | 3 |
| sched_class/time.rs | 6 | 5 |
| stats/loadavg.rs | 19 | 7 |
| stats/mod.rs | 0 | 0 |
| stats/scheduler_stats.rs | 4 | 4 |

The supplied census also has 11 additional records explicitly attributed to a
scheduler function whose file field is outside this file-filter population. For
example, its Idle/Stop fmt and enqueue owners already report errors even though
the file-filter table shows zero. A zero in that baseline column does not mean
the file was proved panic-free. These owner-only entries are retained separately
in `logs/baseline-owner-only-diagnostics.json`; the requested 257-instance
comparison and ledger are explicitly file-based.

| Diagnostic root cause | Technique / result | Justification class |
|---|---|---|
| Missing primitive, integer conversion, OSTD accessor effects | Source-cited extern contracts; concrete accessors replace two generic Nice conversions | J3 |
| Nice-to-weight table bound | RangedI8's private value is always -20..=19; get preserves the value, so index is 0..39 | J4 |
| Active/inactive array indices | bool-to-usize returns exactly 0 or 1 | J3 |
| Fair virtual-time-slice divisor `len + 1` | A non-ZST BinaryHeap has at most isize::MAX elements, so addition cannot wrap to zero | J3 |
| Atomic operations with literal valid orderings | Model Ordering faithfully and require load/store's real valid-ordering conditions | J3 (caller fact is local) |
| Generic callback effects | Conditional no_panic_if(F::no_panic()) on four kernel APIs; nested capture propagation remains incomplete | J2 |
| PrioArray enqueue bound; vruntime divisor | Add explicit range / nonzero leaf preconditions; callers still cannot establish them from atomic state | J2, unresolved J5 |
| Bitmap bit implies queue nonempty; queue tasks are Threads | No fictitious contract introduced; remain unresolved | J5 / J7 |
| CPU ID indexes this scheduler's runqueues | Integer representation alone is insufficient; allocation/membership relation remains unresolved | J7 |
| Initialized globals, calibrated clock, lock guardian context | No context fact was asserted as a fake scalar invariant; remain unresolved | J6 |
| Invalid atomic ordering; arbitrary callbacks and formatting sinks | Executable API witnesses; optional API-narrowing proposal | J9 |

The proposed justification class is recorded for each baseline instance with no
final diagnostic at its mapped site. Because some containing owners still fail,
this absence alone is not an independent proof that every such obligation was
checked; the ledger is diagnostic accounting, not an end-to-end theorem. No J5, J6, J7 or J8 obligation is reported discharged by an
unproved global invariant. The new CpuId invariant is only its u32 representation
range; it does not establish a runqueue bound.

## What the annotations mean

The new external RangedI8 and RangedU8 models carry their stored integer as a
logical index and require MIN <= value <= MAX. The library's private field,
asserting new/set methods, and checked TryFrom enforce this property. Constructor
and mutator contracts keep the actual range precondition; get and From preserve
the value. The model applies to const-generic ranges, including nice -20..=19 and
real-time priority 1..=99. It does not assume arbitrary raw integers are valid.

CpuId's model says only that the private representation is a u32. num_cpus
returns a positive u32-sized count, because its initial value is 1 and its sole
initialization update asserts positivity. These do not express that the scheduler
allocated exactly one queue per CPU or that a particular CPU belongs to it.

The Atomic model in the final candidate contains **no shared value invariant**.
Its contracts describe panic effects and valid memory orderings only. The
attempted stable allowed-value predicate hit a fixpoint constructor failure;
ordinary predicate parameters were undetermined. Those attempted specifications
and field refinements were removed. A last-loaded value is not assumed stable
across concurrent accesses.

The two helper preconditions document the obligations that remain: a queue
priority is 1..=99, and a vruntime weight is nonzero. They make the leaf operations
checkable but leave their callers red. The full unfiltered run observes those
caller failures. No postcondition was invented asserting that arbitrary atomic
loads already satisfy the requirements.

Callback effect annotations make the intended conditional property explicit.
They do not claim a scheduler API invoking an arbitrary closure cannot panic.
In particular, the nested closure in SchedAttr::update_policy still reports an
unresolved call to its captured F.

## Cost

| Category | Added |
|---|---:|
| Kernel Flux signature attribute lines | 6 |
| Kernel conditional panic-effect attribute lines | 4 |
| Kernel field refinements / invariants / trait-level annotations | 0 / 0 / 0 |
| New extern function contracts: core / alloc / aster-util / OSTD | 23 / 3 / 10 / 19 (55 total) |
| New extern struct invariants | 3 (two ranged integers and CpuId) |
| New external enum model | Ordering, reflected exactly |
| CTX-ASSUMPTION annotations introduced | 0 |
| Refactored nonblank Rust lines | +30 / -20 |
| Added / removed explicit kernel exclusions | 0 / 1 function |
| Remaining scheduler exclusions | 2 functions, each trusted + ignore |

The new extern-spec source has 24 physical signature-attribute lines, 45 no_panic
lines, 35 extern_spec markers, 3 refined_by lines, 3 invariant lines,
0 field-refinement lines, and 1 reflect line. The atomic macro repeats its
physical attributes over three types; the 55-contract count expands those repetitions.
Copied upstream spec attributes are not counted as newly written annotations.

The refactor count includes changed Rust signatures and delimiters, excludes
comments, blanks and Flux attributes, and counts changed lines on both sides.
The complete physical scheduler diff is +42 / -23 lines. Wiring is separate:
a dependency, cfg-gated extern linkage, and Cargo.lock entries. The ported upstream
specification corpus is additional trusted library content, not included in the
55 newly written contracts. Every new function contract and its source citation
is catalogued in `specs/CONTRACTS.md` / `logs/extern-contracts.json`.

This is an **incomplete** annotation cost, not the cost sufficient to verify the
scheduler or an annotation-density estimate for the kernel.

## Seeded bugs

Each patch was applied alone, checked, and restored in a finally block. The
mutated files and active contract signatures are unchanged by the subsequent
CPU-helper extraction; that extraction was checked in the second full run. `scripts/seeded.py`, `seeded-bugs/*.patch`, their logs, and
`seeded-bugs/results.json` retain the evidence. The original target bodies have
no diagnostics in the baseline filtered module run; the module itself is red.
Thus these are differential detections with clean target bodies, not seven
clean whole-module positive/negative pairs. All reported failures are Flux
E0999 at the changed operation, not a rustc syntax error or verifier crash.

| Seed | Mutation and reachable witness | Observed rejection |
|---|---|---|
| S1 | Nice table offset +20 -> +21; Nice=19 indexes 40 | Bounds at fair.rs:68 |
| S2 | Active array index +1; index=true indexes 2 | Bounds at real_time.rs:176 |
| S3 | Inactive array index +1; index=false indexes 2 | Bounds at real_time.rs:180 |
| S4 | Nice default constructor receives 20 | Constructor precondition at nice.rs:42 |
| S5 | Divide runtime by delta instead of weight; delta=0, weight=1024 | Division by zero at fair.rs:154 |
| S6 | Unwrap idle queue take; freshly constructed queue is empty | Option precondition at idle.rs:54 |
| S7 | Priority 1 selects Acquire for store | Atomic ordering precondition at real_time.rs:84 |

An initial S5 harness attempt matched its code and a documentation formula, so
it stopped before mutation. The selector was narrowed to the actual let statement
and S5-S7 were rerun; no harness failure was counted as a detected seed.

Vacuity controls: `vacuity-positive` constructs NiceValue(0) and RealTimePriority(1)
and verifies their exact getters. `vacuity-negative` takes both ranged types and
CpuId, then asserts false; Flux rejects that assertion. All three type invariants
are therefore in scope in the negative check. These test consistency in the
verifier model, not independent correctness of the trusted external specs. The
containing crate still reports unrelated external-macro errors in both runs.


A coverage audit after the first full run inserted a false assertion in the
CPU-selection closure. No new diagnostic appeared at that site in the already
failing iterator owner. This is **not** an accepted-program soundness
counterexample, but it invalidates treating a missing diagnostic there as a
discharged obligation. The candidate evaluation was therefore extracted into
`consider_cpu`. Its queue-index obligation is now visible, and the same false
assertion is rejected in the helper. The final full run and ordinary build were
repeated on that formulation. `logs/coverage-probes.json` and the two patches in
`repros/` retain both controls. Nested closure coverage elsewhere is not claimed
independently from owner processing.

## Exclusion retries and limitations

| Item / issue | Retry and outcome |
|---|---|
| SchedPolicyState::set | Original enum-place crash at place_ty.rs:267 reproduced. Reconstructing the Copy enum instead of mutably destructuring it avoids the crash; body now checked, lock obligation remains. |
| Scheduler::mut_local_rq_with | Original infer.rs:1107 trait-object predicate assertion reproduced; explicitly binding the dyn LocalRunQueue reference does not fix it. Original trusted+ignore retained. |
| Scheduler::local_rq_with | Same trait-object predicate assertion and failed explicit-reference workaround; original trusted+ignore retained. |
| ClassScheduler::select_cpu | New fixpoint int/ADT sort failure with imported specs. For loops remove the crash, but a subsequent scope probe shows the red iterator owner does not report a deliberately panicking candidate closure. The final patch extracts consider_cpu as an independently checked helper; the original missing bound is now reported, and an inserted false assertion is rejected there. |
| Atomic constructor with stable predicate | Abstract predicate causes unexpected expr $k0(a2) in fixpoint; non-abstract predicate cannot be determined. Model removed. |
| Include scope | Bare sched:: was treated as a file glob and checked no scheduler bodies. Global include flags excluded spec declarations too. The final harness filters only the kernel manifest with **/sched/**; early invalid attempts are retained and not counted as evidence. |
| Callback closure capture | F's conditional effect is not successfully propagated into the nested update_policy closure. |
| Formatting and generated APIs | Generic formatting sinks and conversion/callback APIs have real panic cases; blanket no_panic contracts would be false. |

Retry logs and original bodies are described in `repros/README.md`. No independent
minimal compiler repro was completed. There are no additional timeouts/crashes
silently converted to exclusions. Broader inherited seed exclusions remain
unchanged; their original catalogue is copied to `logs/inherited-exclusions.json`.

## Assumptions and remaining work

Assumptions include no UB, abundant memory (allocation failure excluded), no stack
overflow, and the requested wrapping-arithmetic model. They include the 55 new
source-audited external contracts, the imported Flux spec corpus, and the seed's
explicit compiler-crash/timeout exclusions. Dependency implementations were not
verified by this run. In particular, allocation failure being out of scope does
not imply capacity overflow, comparisons, callbacks or element destructors cannot
panic.

**No new execution-context assumption was introduced.** Boot initialization,
clock calibration, CPU-local validity and guardian state remain required facts,
not facts proved or assumed here. The bitmap/queue relationship, Task-to-Thread
membership, current/queued weight accounting, and stable atomic priority domains
remain open. These are J5/J6/J7 obligations, not scalar ranges already established
by this patch.

The installed Flux revision has documented gaps for external implicit Drop,
function pointers and async bodies in the prerequisite census/pattern probes.
The imported generic specifications also inherit the implicit-Drop limitation.
A zero-error result at this revision would still require those gaps and trusted
contract assumptions to be addressed before claiming formal panic freedom.

`proposals/limited-atomic-api.patch` offers a separate, uncompiled API-narrowing
change: expose only the concrete new/load/store operations actually used by the
two scheduler atomic wrappers, fix ordering to Relaxed, and migrate callers. It
removes invalid-ordering and arbitrary conversion/callback entry points in these
wrappers. It neither proves their stored-domain invariant nor addresses all other
callbacks and formatters. It was not applied to the main proof candidate.
