# P10: in-place System V IPC panic-freedom experiment

**Incomplete: the requested zero-diagnostic proof was not achieved.**
The final unfiltered whole-crate run completed with **142 raw-primary-span diagnostics** in scope: **130 in `kernel/core/src/ipc/` and 12 in the three sem syscall files**. There are additionally **85 diagnostics owned by target definitions whose primary spans are outside those files**, principally generated macro code. These are also unresolved; the raw-primary-span count must not be mistaken for the total proof obligations of the module.

Counting conventions matter. The supplied census uses raw JSON primary spans: independently recounting its baseline gives 204, matching 191 IPC + 13 syscalls. In the final run, attributing macro-generated records to their kernel call sites/definition owners gives **227 records (212 IPC + 15 syscalls)**. Cargo deduplicates identical rendered messages at shared macro sites and displays **163 distinct lines (148 IPC + 15 syscalls)**. All three final counts are retained in `logs/counting-conventions.json`; none is zero.

The main changes compile with ordinary `nightly-2026-11-16`. All seven isolated mutation tests produced an additional diagnostic at the seeded access/unwrap or constructor obligation. These are differential detections against a failing positive module, **not seven clean whole-module negative proofs**. Both false-assertion vacuity probes were rejected. No syscall-reachable panic in the unmodified implementation was established.

## Final evidence and scope

| Check | Result | Wall seconds |
|---|---|---:|
| Unfiltered `aster-core`, no-panic, lazy overflow | Completed with residual diagnostics; exit 101 | 625.787 |
| Filtered IPC plus sem syscall iteration, F16 | 243 compiler-reported errors including generated spans outside the requested files; no caught internal failures | 78.061 |
| Ordinary cargo check, nightly-2026-11-16 | PASS, exit 0 | 45.221 |
| Isolated seeded mutations | 7/7 new diagnostics | See individual logs |
| Vacuity probes | 2/2 false assertions rejected | See `logs/vacuity.json` |

`logs/FINAL/invocation.json` records the actual driver invocation: `-Fverify=on`, `-Ffull-compilation=on`, `-Fno-panic=true`, `-Fcheck-overflow=lazy`; **no include/only-check/trust filter**. `kernel/.flux/config.toml` was empty for the final run. The runner touches the crate root to force checking. Only one unfiltered whole-crate run was launched. An earlier planned launch was held before invoking Cargo while the macro coverage audit was resolved.

Final peak child RSS: 6997576 KiB. At launch, `free -g` showed 17 GiB available; the runner separately enforces at least 9 GiB. Target size at completion: 1.562 GB; free filesystem space: 17.00 GiB. No network, package installation, seed modification, or main-worktree changes outside this output directory were made.

The filtered run includes the eight IPC files and `syscall/semget.rs`, `semop.rs` (including semtimedop), and `semctl.rs`. Flux conservatively includes some external macro expansions outside that scope. Filtered runs are iteration evidence only: excluded local bodies and their effects are assumed.

All original syscall inputs remain unrestricted. No refined preconditions were added to syscall entry points. The signed nsems and semnum conversions, user memory reads, blocking behavior, table-lock scope and error paths remain unchanged in the main patch.

| File | Final raw-primary-span diagnostics |
|---|---:|
| `ipc/ipc_ids.rs` | 29 |
| `ipc/ipc_ns.rs` | 5 |
| `ipc/mod.rs` | 3 |
| `ipc/semaphore/mod.rs` | 0 |
| `ipc/semaphore/posix/mod.rs` | 0 |
| `ipc/semaphore/system_v/mod.rs` | 1 |
| `ipc/semaphore/system_v/sem.rs` | 57 |
| `ipc/semaphore/system_v/sem_set.rs` | 35 |
| `syscall/semget.rs` | 0 |
| `syscall/semop.rs` | 7 |
| `syscall/semctl.rs` | 5 |


Every remaining source-location diagnostic, with a reason, is in [logs/final-residuals.md](logs/final-residuals.md). Machine-readable records are in `logs/final-diagnostics.json`; generated-owner residuals are in `logs/final-owner-extra-diagnostics.json`. `logs/final-target-residuals.md` lists all 227 attributed records, including their rendered locations and reasons.

## Coverage and exclusions

The baseline HIR inventory contains **450 functions plus one static** in the target definition namespaces: **443 IPC functions plus one static, and seven syscall functions**. Of these, 66 are source-written functions; the rest are generated definitions. Nested closures are checked with their owners, not independently counted here.

The final timing inventory contains **451 target bodies** (444 IPC bodies including the static). See `logs/final-checked-target-bodies.json` and `logs/target-inventory-baseline.json`. There are **zero explicit trusted/ignored target items** after the macro workaround. This is coverage, not acceptance: checked bodies can still fail.

Eight inherited exclusions were hidden by file-based searching because their locations pointed into the bitflags macro. They were `insert`, `remove`, `toggle`, and `set`, for each of `IpcFlags` and `PermissionMode`. The inherited reason was an associated `PublicFlags::Internal` type mismatch under mutable projection.

The direct-field replacement attempt F15 reproduced six caught failures at `flux-refineck/src/type_env/place_ty.rs:917:47`, with `incompatible base types: InternalBitFlags - <... as PublicFlags>::Internal`. It omitted those bodies from the timing list even though the compiler error count remained 243. Therefore error count alone was not used as proof coverage. F16 replaces the wrapper via `mem::replace` and deliberately forgets the old wrapper, preserving the original mutator's lack of Drop on the receiver. `set` delegates to the checked mutators. All eight methods then appear in the checked list without internal failures.

The workaround is in the private vendored macro and affects its other expansions too. It removes 356 inherited macro-exclusion inventory entries across the crate; 589 other inherited exclusion entries remain outside this task. They are retained in `logs/active-inherited-exclusions.json`, with their original reasons. No new kernel exclusion was introduced. The final whole-crate run also caught six internal failures and reported three solver timeouts outside IPC/syscall scope; they were left visible, not converted into new exclusions. See `logs/final-caught-internal-failures.txt`, `logs/final-internal-errors.json` and the raw log. The inherited trusted `flux_alloc::string::mk_string` spec helper remains part of the copied upstream spec crate, not a kernel exclusion.

## Diagnostic root causes and justification classes

The given source-location baseline was **191 IPC + 13 syscall = 204 diagnostics**. Importing stronger library refinements changes some may-panic diagnostics into value preconditions and can introduce newly visible obligations, so subtraction alone is not a count of proved sites.

The following conservative table accounts for source-reviewed discharged baseline obligations. `logs/diagnostic-classification.json` records all 204 baseline entries, line mapping, status and class; ambiguous changes remain explicitly unclassified rather than being counted as a proof.

| Baseline diagnostics | Root cause | Technique | Class |
|---:|---|---|---|
| 2 | Arc allocation/dereference contracts | source-audited extern contract or ported standard-library spec | J3 |
| 4 | conditional atomic ordering contracts | source-audited extern contract or ported standard-library spec | J3 |
| 2 | generic callback effect | no_panic_if(F::no_panic()) with checked callback callers still required | J2 |
| 5 | guard/reference contract | source-audited extern contract or ported standard-library spec | J3 |
| 21 | guard/reference or constructor contract | source-audited extern contract or ported standard-library spec | J3 |
| 3 | iterator/index control flow | explicit bounded loop | J1 |
| 3 | lossless primitive conversion contract | source-audited extern contract or ported standard-library spec | J3 |
| 13 | ported slice/iterator contracts | source-audited extern contract or ported standard-library spec | J3 |
| 9 | ranged ID representation and accessor contracts | source-audited extern contract or ported standard-library spec | J3 |


J1 covers local control flow in the rewritten loops. J2 is conditional callback effect reasoning: the callback must itself be panic-free, and the caller obligation remains checked. J3 covers cited callee contracts and the ported library specs. The new semaphore-count invariant is J4, but no baseline shared-state obligation is claimed discharged merely by adding it. No J5, J6, J7 or J8 proof was completed. J9 applies to the internal-API panic conditions described below, not to every unresolved diagnostic.

The remaining work is substantial:

* **Queued indices versus the locked array (J5):** `PendingOp::new` validates each sem_num, but the proof does not preserve that universal element fact through the Vec, PendingOp, both linked lists, the Mutex content and later wakeup paths. The unwrap in `blocker`, the wakeup lookup and the compiler bounds check in `perform_atomic_semop` remain. No blanket bounds contract was introduced.
* **Table membership and allocator state (J5/J7):** IpcId's global numeric range does not describe an individual IdAlloc's capacity or allocated bits. The initial alloc_specific(0) success, allocated IDs and free operations need a state model. The existing table lookup handles None while holding the map lock; no removal-race unwrap was found in that lookup.
* **Cursor correlations (J7):** current() returning Some must imply remove_current_as_list() returns a nonempty list, and front() must succeed. These relations are missing from the library model; the unwraps remain visible.
* **Blocking/context (J6):** Mutex/RwMutex acquisition, SpinLock guardians, waiter creation, wakeups, clocks and scheduling are not proved here. No context fact was disguised as a scalar refinement and no unconditional context contract was added.
* **Library effects (J3/J8):** Vec capacity/growth, LinkedList methods, BTreeMap comparisons, residual conversions and VM I/O need honest effect/size/callback contracts. Abundant memory does not eliminate capacity-overflow panics.
* **Formatting and generated APIs:** formatting can call a supplied writer or formatter. In particular, the prior census's `callee-total` classification of Formatter::debug_struct is too strong: Rust `library/core/src/fmt/builders.rs:118-122` calls `fmt.write_str(name)` during builder construction. No total spec was added. Generated atomic APIs also accept invalid orderings and arbitrary conversion/update callbacks.

## Invariants and refactors in plain language

`SemaphoreSet.count` equals its stored `num_sems`, and lies in **1..=32000**. Its existing constructor checks establish this fact; the accessor returns the same number. This invariant says **nothing yet about the length of the locked array** or the validity of every pending operation. Those stronger relations are explicitly unfinished.

The external `RangedU32<MIN, MAX>` model says its value lies within those constants. Its constructor asserts the range, its setter enforces the same range, and TryFrom returns Err on invalid values. This is a source-audited external assumption, not verification of aster-util. The atomic specs model ordering restrictions only; they make no claim about the value retained by shared storage or successive loads.

The duplicate-operation slow scan now uses bounded while loops, preserving the same pair ordering, short-circuit return and fast-mask fallback. The alteration predicate uses an explicit slice loop. `SemaphoreSet::get` now accepts FnOnce instead of a function pointer; the two existing syscall callbacks behave identically, and Flux can track their effect rather than falling through its known function-pointer gap.

Six callback-taking APIs have `no_panic_if(F::no_panic())`. In the final run this discharges the direct callback obligations in with/remove; callback obligations still remain in insert_auto, insert_at and the nested namespace callback. This condition does not assume arbitrary callbacks are safe and does not prove other effects inside those bodies; their residual diagnostics remain.

## Seeded bugs

Each patch was applied alone to the working source, checked, then restored in a finally block. No mutated kernel was executed or deployed. The six required seeds are M1-M6; M7 additionally exercises the count invariant. All had a new assertion/precondition diagnostic at the indicated site (M7 at constructor folding). The positive control F12 still failed elsewhere; later macro work did not change these functions or the index/ID contracts used by the tests.

| Seed | Mutation / reachable panic condition in the mutant | Observed diagnostic |
|---|---|---|
| M1 | Outer slow-scan bound `<` becomes `<=`; distinct semaphore numbers colliding in the fast mask reach the end of the slow scan | sem.rs:306, out-of-bounds assertion |
| M2 | Inner slow-scan bound `<` becomes `<=`; the same collision path reaches j == len | sem.rs:310, out-of-bounds assertion |
| M3 | Replace setval's checked get_mut with unwrap; an out-of-range semnum on an existing set reaches None | sem_set.rs:176, unwrap precondition |
| M4 | Replace get's checked lookup with unwrap; an out-of-range semnum reaches None | sem_set.rs:209, unwrap precondition |
| M5 | Replace semop's fallible ID validation with unwrap; an invalid ID reaches Err | syscall/semop.rs:59, unwrap precondition |
| M6 | Replace semctl's fallible ID validation with unwrap; an invalid ID reaches Err | syscall/semctl.rs:22, unwrap precondition |
| M7 | Remove the constructor's maximum-count validation; sufficiently large cast user counts reach Vec capacity overflow | sem_set.rs:260, constructor invariant/precondition |

See `seeded-bugs/results.json`, the seven patches and the corresponding complete Flux outputs. This is **7/7 differential detection**, not a claim that the already-failing module is validated by failure alone.

## Vacuity

V1 inserts `assert!(false)` into the actual num_sems accessor under the count invariant. V2 inserts it in the actual semop helper after successful IpcId validation. Flux rejects both at the assertion, demonstrating that these two invariant-bearing contexts do not make false provable. The original constructor introduces no count-invariant failure in the positive control, while M7 does. These checks do not establish consistency or soundness of every imported library spec. No stronger queue/array invariant was introduced whose consistency could be claimed.

## Source-traced panic findings and unapplied proposals

No QEMU execution or original-syscall exploit witness is claimed. Two **internal API** panic conditions are established from source:

1. A table created with a small max_id can receive a globally valid IpcId greater than that table's capacity through IpcIds::insert_at. IdAlloc::alloc_specific indexes its bitset without a bounds guard (`ostd/libs/id-alloc/src/lib.rs:136-137`). The current namespace callers derive IDs within their configured bound, so this is not a demonstrated syscall panic. `proposals/ipc-id-capacity-check.patch` stores the upper ID and returns EINVAL for the misuse case.
2. The generated AtomicStatus load/store methods accept arbitrary Ordering values. A load with Release/AcqRel, or a store with Acquire/AcqRel, reaches the standard-library ordering panic. Existing IPC callers use Relaxed. `proposals/atomic-status-fixed-ordering.patch` narrows the private wrapper to the actually used operations and fixes their ordering to Relaxed; it also removes unused generic conversion/update entry points.

These are separate behavior/API-changing proposals and are **not applied**. Their patches pass an applicability check, but were not built or Flux-verified. Their current legitimate callers do not provide witnesses of those misuse cases. Arbitrary callbacks/formatters may also panic; conditional effects, rather than pretending these callbacks are total, are required.

## Annotation and change cost

| Kind | New kernel lines |
|---|---:|
| Signatures | 7 |
| Conditional panic effects | 6 |
| Refined-by schema | 1 |
| Field refinement | 1 |
| Type invariant | 1 |
| Trait-level annotations | 0 |
| **Total** | **16** |

Source-diff nonblank Rust lines, excluding proof attributes and comments: **kernel +18/−9**, vendored macro **+17/−7**. Counts use unified-diff physical lines, so braces repositioned by the diff count as changes. The macro also removes four attribute lines, corresponding to eight target expansions. Wiring (two manifest dependencies and four cfg-gated extern-crate lines) is separate. Proposal changes are excluded from these counts.

There are **24 new extern function contracts: core 6, alloc 2, OSTD 13, aster-util 3**, plus the RangedU32 type model. Each has a source citation; [specs/IPC-CONTRACTS.md](specs/IPC-CONTRACTS.md) catalogs them. Three inherited AtomicU8 contracts were revised to remove the signal-only value assumption, and seven unrelated OSTD memory/frame contracts were removed from the active spec crate. Copied upstream contracts are additional trusted content, not included in the 24 new-contract count.

New CTX-ASSUMPTIONs: **0**. New kernel trusted/ignored items: **0**. Remaining target exclusions: **0**, subject to the explicit final checked-body evidence above. Existing exclusions outside the target are inherited and listed separately.

## Flux limitations and trust boundary

* Global include filters also filtered the spec crates, producing missing-spec diagnostics. The runner now scopes filters with `[package.aster-core]`; spec crates are checked without include filters. F00/F02 are not evidence of module verification.
* Extern guard dereference signatures had to match the exact associated-return form used by OSTD; normal Rust's type equivalence was insufficient for several Flux annotations. Failed integration attempts are retained.
* Flux rejected a Global-only Arc::clone spec because it did not match the allocator-generic original implementation. No false blanket claim about custom allocator Clone was substituted.
* Mutable associated-type projection causes the caught bitflags failures described above. Whole-value replacement with no receiver Drop is the retained workaround.
* No general shared lock/queue/cursor model or context-effect proof was completed. Missing effects are not assumed safe solely because the kernel uses safe Rust.
* The installed revision has previously reproduced omissions for external Drop, function pointers and async panic effects. See `../flux-census/soundness-probes/RESULTS.md` and `../patterns/flux/RESULTS.md`. The get callback refactor avoids one local function-pointer gap; it does not repair Flux or establish global soundness.

The only defensible result is partial progress with measured residuals. Even an eventual zero count would be conditional on trusted extern contracts, the stated no-UB/abundant-memory/no-stack-overflow assumptions, inherited crash exclusions outside scope, and the verifier's soundness. Release arithmetic is modeled by lazy overflow; the Cargo Flux invocation follows the supplied command and can still expose debug assertions from its build profile. Ordinary Cargo checking establishes compilation compatibility, not execution safety.

## Reproduction and artifacts

Worktree: `/root/no-panic-tools/aster-exp6`; target: `/root/no-panic-tools/target-flux6`. The seed remains untouched. `patches/ipc.patch` contains only kernel changes relative to the seed's working state, not its Git HEAD. Apply `patches/bitflags-workaround.patch` and `patches/cargo-lock.patch` too to reproduce this exact private tree. `specs/ipc-specs.patch` records differences from the copied prior spec seed.

```
python3 scripts/check.py RECHECK filtered
python3 scripts/check.py ORDINARY normal
python3 scripts/check.py FINAL-RECHECK full
```

The runner enforces disk and full-run memory limits, uses offline Cargo and the stipulated target/env variables, and records commands, exits, timing, RSS and sizes. `scripts/negative.py` and `scripts/vacuity.py` restore their edits. `scripts/analyze.py` generates source-relative patches and final counts; `scripts/classify.py` preserves conservative per-baseline diagnostic accounting. Raw final diagnostics are gzip-compressed as they are captured. Large remaining logs are compressed before handoff; summaries remain readable JSON/Markdown.
