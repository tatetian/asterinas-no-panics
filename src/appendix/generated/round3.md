Round 2 asked agents to assume nothing, and they stopped at their callees.
Round 3 asks the question the design actually poses: **can a module be brought to zero
open obligations when everything outside it is a *declared* contract — cited, categorised,
and counted — and everything inside it is proved?**
This is the unit of work of the rollout ([Rollout and CI](../design/rollout.md), which
defines the statuses *clean*, *closed relative to its ledger*, and *closed without debt*):
a module's obligations are closed relative to a trust ledger whose entries are then
discharged elsewhere — library contracts by proof or validation, context conditions by
the ghost-context analysis, OSTD contracts by OSTD's own verification.

The acceptance criteria were written into the brief before each pass
(`prototypes/briefs/r3-common.md`): zero diagnostics for the module in an unfiltered
whole-crate run; no trusted kernel bodies except where the tool crashes; every assumption
a ledger record with category, tier, verbatim contract, source citation, and the
conditions the contract leaves unmodelled; kernel facts proved, and any that cannot be
proved isolated and counted as `INV`; behaviour-changing edits listed separately as fix
proposals; and, on the clean module, at least eight seeded defects and five
`assert!(false)` probes, each of which must be rejected.

Each module took two passes, and the second pass changed the rules in ways that must be
stated, because they were decided after seeing what the first pass left over:

| Module | After the first pass | What the second brief added |
|---|---|---|
| Scheduler | 8 diagnostics at six sites | two project assumptions the first pass had not been given: the release configuration (debug assertions off), which removes four `debug_assert!` sites, and the precise form of A3, which makes single-element `push` unconditional and closes two sites |
| IPC | 97 diagnostics (174 with generated code) | a new exclusion category, `DERIVE`, for `unsafe` bodies emitted by the `Pod` derive; permission to record the derive-formatting helpers' argument conditions as unmodelled conditions instead of proving them; guidance per residual group |

So obligations disappeared in four different ways — a fact was proved; code was changed
so that the fact is not needed; the configuration was changed; an assumption or an
exclusion was accepted — and the tables below keep them apart.

### Result

**Both modules are clean.** We re-counted the diagnostics in the agents'
final whole-crate logs ourselves, and so did an independent reviewer: none in either
module's files or in generated code owned by them, with no-panic mode and lazy overflow
checking on and no filter.

| | Scheduler (`sched/`) | System V IPC (`ipc/`, three system calls) |
|---|---:|---:|
| Open diagnostics: start of round 2 → start of round 3 → end | 257 → 152 → **0** | 204 → 142 → **0** (227 → 0 counting generated code) |
| Kernel invariants assumed (`INV`) | **0** | **2** |
| Kernel bodies excluded from checking | 2 one-line forwarding methods (tool crash on `&mut dyn FnMut`) | 0 hand-written; 53 bodies emitted by the `Pod` derive with raw-pointer code; 1 generated conversion helper (the first `INV`) |
| Seeded defects detected in the clean module | 9 of 9 | 9 of 9 |
| `assert!(false)` probes rejected | 6 of 6 | 5 of 5 |
| Kernel annotation lines (final) | 34, plus 4 exclusion attributes | 47 |
| Executable lines changed, classified by the agent as behaviour-preserving | +349 / −178 | +61 / −38 |
| Fix proposals (behaviour-changing) | 3 (+35 / −24) | 1 (+5) |
| Ledger records | 145 for the contracts the module calls directly, all reviewed against source; 640 in the active specification environment, 482 of them unreviewed | 699 active (most inherited from Flux's library) |
| Verifier runs (whole-crate) | 57 (3) | 60 (3) |
| Agent wall time, two passes | 43 + 30 min | 25 + 47 min |
| Ordinary build of the modified tree | passes | passes |

What "zero" means, exactly: the verifier reports no undischarged panic obligation for
the module's bodies — hand-written and macro-generated — given the ledger and the
exclusions. In the terms of [Rollout and CI](../design/rollout.md) the modules are
*clean*. They are not *closed relative to their ledgers*, let alone a theorem:

* the verifier does not generate obligations for drop glue and calls through function
  pointers ([Hardening](../design/hardening.md)), so absence of diagnostics is not
  absence of sinks;
* the scheduler's two excluded bodies and IPC's 54 (53 `DERIVE`, one conversion helper)
  are not checked;
* the ledgers are assumed, not discharged, and the scheduler's 145-record ledger is an
  inventory of *direct* callees: the specification environment the verifier actually
  loaded has 640 records, among them the iterator model that
  [B.5](flux-trial.md) found to be incorrect — nothing shows the scheduler proofs
  used it, and nothing shows they did not;
* the two modules were verified in different specification environments and under
  different assertion configurations, so their results do not compose as they stand;
* the runs excluded function bodies elsewhere in the core kernel on which Flux fails, 587 records in the case of IPC. A call to such a body is accepted on trust. The scheduler calls two functions
  outside its module, and neither is excluded. For IPC we have not checked this. More generally, each result assumes that the rest of the kernel keeps its signatures;
* the scheduler proof contains at least one closure (`class_rq`) whose body Flux [does not really check](../design/hardening.md#gap-5-closures-that-are-not-passed-to-anyone);
* the specification crates contain 30 `assume_parametric` attributes, each a trusted
  statement about a library function, and neither ledger lists them
  ([Hardening](../design/hardening.md#refinement-layer-probes));
* the seeded defects were chosen by the agent that wrote the proof and were run under an
  include filter, which trusts what it excludes; mechanically derived mutants in
  unfiltered runs would measure more;
* "behaviour-preserving" is the agent's classification of its own changes. After the
  review we booted both modified trees and ran the kernel's regression suite on 4 CPUs
  (`prototypes/boot-test/`): 208 test cases complete, with 1,752 checks passed and none
  failed, identical to the unmodified kernel's results. The evidence is thin. The suite stops at the
  same test in all three runs, the unmodified kernel included; it has seven programs
  for scheduler system calls and none for System V semaphores; and the conformance
  suite was not run.

### What the results rest on

| Category | Scheduler | IPC | Meaning | Discharged by |
|---|---:|---:|---|---|
| `LIB` | 86 | 563 | semantics of `core`, `alloc`, third-party functions | contract-library validation |
| `OSTD` | 23 | 14 | semantics of OSTD functions | OSTD's verification |
| `CTX` | 11 | 6 | context facts | ghost-context analysis |
| `FMT` | 10 | 22 | user `fmt` implementations and sinks neither panic nor invent errors | effect bound on formatting traits |
| `GEN` | 9 | 39 | effect bounds on generic parameters: comparison, conversion, iteration, destruction | effect bounds on the traits |
| `A3` | 3 | — | amortised-growth capacity checks of `push` (abundant memory) | project assumption |
| `CFG` | 1 | — | debug assertions are off, as in the release image | manifest |
| `DERIVE` | — | 53 | `unsafe` bodies generated by a trusted crate's derive macro | that crate's trust |
| `INV` | **0** | **2** | facts about the module's own state that could not be proved | — |
| `EXCL` | 2 | — | hand-written bodies not checked because the tool crashes (the scheduler's ledger files them under `GEN`) | tool fixes |

The scheduler column (145 records) is the set of contracts its bodies call directly,
derived from MIR; the IPC column (699) is the whole active specification crate.
The two are therefore not comparable, and neither is a verifier-reported dependency set.

The **context records** are short and concrete. For the scheduler: the scheduler
singleton and its statistics are initialised before use; the TSC frequency is calibrated
and non-zero; the CPU count is fixed after enumeration; per-CPU state is initialised when
a spin lock is taken; timer-callback registration happens outside a callback.
For IPC: `Mutex`/`RwMutex` are taken where blocking is permitted; a current task exists
when a waiter is created; the scheduler is initialised when a waker fires.
Every one of them is a fact of the kind the ghost-context analysis computes
([Appendix E](ctx-prototype.md)); together they are a precise work order for it.

The two **IPC invariants** that had to be assumed:

1. *An atomic status word holds only encodings of valid states.* The generated wrapper
   decodes with `try_from(..).unwrap()`. This is the atomic-invariant rule of
   [Concurrency](../design/concurrency.md); the scheduler agent proved the same property
   for its atomics by narrowing the wrapper's API and giving the atomic a value domain,
   the IPC agent did not.
2. *An identifier passed to the allocator's `free` is currently allocated.* It guards a
   `debug_assert!` in the allocator, so under the release configuration (which only the
   scheduler pass applied) the condition disappears; under debug assertions it is a
   genuine relational fact between a map and a bit set.

So neither is a limit of the method, but both were left as assumptions and are counted
as such.

### A first comparison of the context records with the context analysis

The design says context conditions are discharged by the ghost-context analysis. Both
exist as prototypes, so we compared them. The comparison is partial in two ways that
limit what it shows: the analysis ran on the *unmodified* kernel, not on the modified
trees the module proofs were made on; and a ledger record bundles several conditions, of
which the analysis addresses at most one.

| Ledger record (and the condition compared) | What the whole-image analysis says |
|---|---|
| IPC: `Mutex::lock`, `RwMutex::read`, `RwMutex::write` — *the caller may block* | Of the 133 call sites the analysis leaves flagged for sleeping in atomic mode, none is in IPC code and none has a call chain through it. No violation is reported under this protocol. The records' other conditions (a current task exists; the scheduler is initialised; scheduler callbacks do not panic) remain assumed. |
| Scheduler: `SCHEDULER_STATS` *is initialised before* `Once::get` | The one reader, `nr_queued_and_running`, is among the reads the analysis discharges. |
| Scheduler: *callbacks registered with the timer obey the timer's context rules* | The analysis objected: the load-average callback, an atomic-context entry point, calls `SchedulerStats::nr_queued_and_running` through a trait object with no declared effect bound. Declaring the bound (must not sleep) and re-running took 82 seconds: the report disappears, and no implementation violates the bound — the only one takes spin locks. |
| Per-CPU state is initialised when a lock is taken; a current task exists when a waiter is created; the CPU count is fixed; the TSC frequency is non-zero | Not covered: the prototype has no per-CPU or task-existence component, and the last is an environment fact. |

The analysis also reports something neither ledger contains: the destructor of an IPC
semaphore set relies on a global (`APIC_TYPE`) that the default bound for `Drop` does not
grant — one of the 855 interface-bound reports of [Appendix E](ctx-prototype.md).

This is not yet the assume–guarantee structure working end to end; it is the first
contact between its two halves, on real code, and it behaved as intended in the one case
where they disagreed: a module proof emitted an assumption, an independent whole-image
analysis demanded a declaration that a person can read in a line, and the analysis then
checked the declaration against every implementation. Calling a record *discharged*
needs a closed analysis of the same sources and configuration as the module proof, and a
ledger that lists conditions one by one.

### How the obligations were closed

Scheduler, all 152 by technique:

| Technique | Diagnostics |
|---|---:|
| Formatting contract family; hand-written `Debug` in place of derives | 30 |
| Source-cited library and OSTD contracts | 24 |
| CPU count as a refinement; explicit bounded traversal of the run-queue array | 19 |
| Atomic wrappers narrowed to the operations used; stored values proved in range | 18 |
| Length-indexed `bitvec` contracts; bitmap pop that tolerates a stale bit (fix proposal) | 15 |
| Declared lock context (`CTX`) | 10 |
| Explicit comparison or loop in place of a combinator chain | 8 |
| Clock: context fact for the calibrated frequency; bounded GCD (fix proposal) | 5 |
| Bounded arithmetic in the load average | 5 |
| Queues carry `(task, thread)` pairs: "a queued task is a thread" is established once | 4 |
| Declared singleton and registration context (`CTX`) | 4 |
| Weight and priority ranges proved through the atomics; callback effect; widened arithmetic (fix proposal) | 4 |
| Release configuration: four `debug_assert!`s | 4 |
| A3: two `push` sites | 2 |

IPC, the 227 records including generated code:

| Technique | Records |
|---|---:|
| `DERIVE`: generated `unsafe` bodies excluded | 59 |
| Generic effect bounds (`GEN`) | 38 |
| Formatting contracts (`FMT`), including derive helpers with their preconditions stated | 37 |
| Library contracts (`LIB`), including indexed cursor results | 27 |
| Context contracts (`CTX`) | 17 |
| Unused generated API removed | 13 |
| Loops and pattern matches in place of combinators | 10 |
| Atomic ordering preconditions proved at constant call sites; round trip assumed (`INV`) | 5 |
| Callback effects made checkable by refactoring | 5 |
| Queue index below the semaphore count, carried by element types | 3 |
| Allocator model: capacity, reserved zero, fresh state | 3 |
| Other (bit-flag bounds, string comparison, OSTD contract, allocation membership `INV`) | 10 |

### What this shows

**The kernel facts that round 2 left open were closed without assuming them** — with the
two exceptions above. Each went the way the [catalog](../design/catalog.md) prescribes:

* *"The CPU id indexes the run-queue array"* became a refinement tied to the CPU count
  (J4, given one context fact).
* *"A queued task is a thread"*, a membership fact (J7), was removed by a typed
  refactoring: the queue stores the pair.
* *"A set bit means a non-empty queue"*, a relation between two collections (J5) beyond
  the logic's reach, was not proved; the code was changed so that it does not need it —
  a stale bit is cleared and the scan continues.
* *"Every queued operation's semaphore index is below the array length"* (J5) is carried
  by the element type through a vector, two linked lists, and a lock.
* *"The total weight is not zero"* became a positive-weight type plus widened arithmetic.

**Much of the work is not about the module.** Of the scheduler's 152 obligations, about
half were closed by contracts for callees, context facts, and configuration, and half by
reasoning about the scheduler's own data. Of the IPC's 227 records, about 30 concern IPC
logic. A contract library and a context analysis are therefore not accelerators for
module verification; they are a large part of it, and they are shared between modules.

**Generated code is where the volume is.** Derives, bit flags, and atomic wrappers account
for most IPC records. One change to one macro (narrowing the atomic wrapper, a contract
for a derive helper, an exclusion for the `Pod` derive) closes dozens at a time.

**The code changes are real.** The scheduler proof changed about a fifth of the module's
lines. Some of that is the tool's weakness (combinator chains rewritten as loops;
hand-written `Debug` to avoid an uncited derive helper) and would shrink with a better
library. Some is the proof making structure explicit, which a maintainer may or may not
want: queues holding pairs, a positive-weight type, a narrower atomic API.
All of it needs review; none of it was reviewed by a kernel developer.

**Proof pressure finds defects that are not panics.** The routine that reduces the
TSC-to-nanosecond ratio is not a correct GCD: it stops when a remainder reaches 1 and
returns the previous divisor. We reproduced it; for realistic frequencies the resulting
ratio is off by at most about 2·10⁻⁵, so it is an inaccuracy. The fair class's time-slice
computation can wrap in `u64` before dividing. An IPC table accepts an identifier beyond
its own capacity.

**Negative controls were real ones this time.** With the module clean, a seeded defect
produces a diagnostic where there was none: off-by-one priority, weight-table, and CPU
indices; removed validations; `?` replaced by `unwrap`; a zero divisor; a weakened field
invariant; an out-of-range atomic store; a queue index allowed to equal the array length;
a removed capacity guard. All 18 were caught, and all 11 `assert!(false)` probes were
rejected, which is evidence that the contracts are not contradictory at those points.

**What it does not show.** Two modules of about 1,500 lines each, chosen because they are
value-dominated. A ledger whose `LIB` entries were reviewed by the agent that wrote them,
or (for IPC) largely inherited. Context conditions that are assumed here, and compared
with the ghost-context prototype only in part. No measurement of what happens when
the module changes. And about two hours of agent time per module across the
three rounds, with the brief for each round written by us after reading the previous
round's failure — the orchestration that the design assigns to a deterministic loop was,
in this experiment, a person, who also changed the allowances between passes.
