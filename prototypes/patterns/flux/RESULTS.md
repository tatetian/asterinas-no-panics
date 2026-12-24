# Flux no-panic evaluation of P01–P20

**Confirmed soundness finding: a consumer crate that drops an imported value can verify and then panic in that value's destructor.**
The complete consumer checks with **2 checked, 0 trusted, 0 ignored functions**, without an include filter.
See [Soundness findings](#soundness-findings) and the [runnable reproducer](soundness/reproduce.py).
This prevents interpreting these experiments as an unconditional proof that a kernel never panics.

**18/20 good variants are accepted: 11 without newly trusted function bodies, 7 with explicit trusted adapters.**
External specifications, including the shipped `flux_core`/`flux_alloc` specifications, remain assumptions in both groups.
P19 and P20 remain incomplete; their good targets report 5 and 7 errors respectively.
**All 41 negative compilation units are rejected**, but six are rejected through shared dependencies rather than their entry-point bodies.
The [61 retained runtime tests](logs/runtime.json) all pass, including 41 `should_panic` tests.
These tests check representative behavior of the refactors, not formal equivalence to the original models.

## Version, mode, and reproduction

- Flux: `94a22733fc198adc88b5f84855c2846dea4874d6` (`flux 94a2273 (2026-12-17)`).
  The installed sysroot manifest and `/root/no-panic-tools/flux-src` HEAD agree.
- Rust used by Flux and runtime tests: `nightly-2026-11-23`, host `x86_64-unknown-linux-gnu`.
- Every verification uses `--edition 2021 --crate-type=lib -Fno-panic -Fcheck-overflow=lazy`.
  No overflow-checking override, ignored module, or weakened verification flag is used to obtain a good result.
- Every pattern loads `extern crate flux_core; extern crate flux_alloc;`.
  `arc_specs.rs` adds the missing `Arc` contracts for P06/P07/P10/P11.
- Allocation failure, stack overflow, and UB are excluded as stipulated in the brief.
  `no_panic` is not a guarantee against aborts, deadlock, or nontermination.
- No downloads or installations were performed.
  The matching Rust toolchain lacks rustfmt; formatting used the already installed `nightly-2026-11-16` rustfmt.
  Verification and runtime compilation still use the matching November 23 toolchain.

Run from this directory:

```sh
./run_all.sh
python3 runtime_tests.py
python3 experiments/run.py
python3 soundness/reproduce.py
python3 measure.py
```

`run_all.sh` prints exactly one summary line per pattern and **exits 1 while P19/P20 remain incomplete**.
`good` counts errors in the entire good verification target, including its shared helpers.
`time` is the sum of the good, combined, and isolated-negative invocations, not parallel wall-clock elapsed time.
Commands, exit codes, error locations, and times are recorded in [logs/results.json](logs/results.json).
Full diagnostics are in `logs/pNN_*.good.txt`, `.all.txt`, and `.bad.FUNCTION.txt`.
`logs/pNN_*.baseline.txt` retains the initial, unannotated-good diagnostics, including original shared helpers.

To check one good target directly:

```sh
flux --edition 2021 --crate-type=lib -Fno-panic -Fcheck-overflow=lazy \
  --cfg flux_good --out-dir .work p01_guarded_index.rs
```

With no `--cfg flux_good`, each file retains its bad module and is expected to fail.
The harness also compiles each public bad entry separately, using `flux_bad`, `flux_one_bad`, and `flux_bad_FUNCTION` cfg switches.
It retains the shared implementations and disables only the other public negative entry points and the good module.
It does **not** use `-Finclude`, which implicitly trusts unselected bodies.
The cfg switches select test units; they do not manufacture a proof of omitted original code.

## Results table

`A` counts nonblank physical lines occupied by Flux attributes and extern-spec declarations, including their braces.
Shared `arc_specs.rs` contributes 15 lines to each using pattern.
The count includes negative-only adapters and excludes experiment files, test harness cfgs, and dependency imports.
`R` is **added + removed** nonblank Rust lines against the corresponding model after removing comments, attributes, extern-spec declarations, tests, and Flux dependency scaffolding, with whitespace normalized per line.
It includes support wrappers, import changes, and negative-side refactors; it is not just the good module's diff.
`T` counts explicitly trusted bodies in the good run, as reported by Flux; extern specs do not appear in this count.
[measure.py](measure.py), [metrics.json](logs/metrics.json), and [models.diff](models.diff) make these conventions reviewable.

`D` means the negative units fail in a shared dependency, with no diagnostic inside the public entry body.
A plain rejection can still be conservative because of missing library effects; it does not necessarily establish the exact runtime panic condition.

| Pattern | Verdict | A | R (+/−) | T | Good errors | Bad units rejected | Features used |
|---|---|---:|---:|---:|---:|---|---|
| [P01](p01_guarded_index.rs) | verified-as-is | 0 | 0 (+0/−0) | 0 | 0 | 2/2 | Branch/slice refinements; lazy arithmetic |
| [P02](p02_newtype_index.rs) | verified-refactored | 3 | 2 (+1/−1) | 0 | 0 | 2/2 | Refined field; constructor precondition |
| [P03](p03_loop_index.rs) | verified-refactored | 4 | 33 (+24/−9) | 0 | 0 | 2/2 | Array-element/depth refinements; inferred loop invariants |
| [P04](p04_nonzero_divisor.rs) | verified-annotated | 8 | 0 (+0/−0) | 0 | 0 | 2/2 | Positive fields; ilog2 extern contract |
| [P05](p05_lifecycle_option.rs) | needs-trusted | 2 | 37 (+25/−12) | 1 | 0 | 2/2 D | Ownership typestate; concrete-copy trust |
| [P06](p06_dynamic_type.rs) | verified-refactored | 20 | 33 (+22/−11) | 0 | 0 | 2/2 | Typed handle; callback effect; Arc extern specs |
| [P07](p07_weak_upgrade.rs) | needs-trusted | 17 | 41 (+27/−14) | 1 | 0 | 2/2 | Owning receiver; owner lifetime; clone trust |
| [P08](p08_init_once.rs) | needs-trusted | 4 | 18 (+10/−8) | 2 | 0 | 2/2 | Initialized-reference witness; initializer trust |
| [P09](p09_task_context.rs) | verified-refactored | 0 | 41 (+22/−19) | 0 | 0 | 2/2 | Explicit Context and Rust references |
| [P10](p10_refcell_borrow.rs) | needs-trusted | 18 | 21 (+12/−9) | 1 | 0 | 2/2 | Exclusive borrows; callback effect; string-copy trust |
| [P11](p11_locked_collection.rs) | needs-trusted | 22 | 23 (+16/−7) | 3 | 0 | 2/2 | Guarded slice; bounded-growth and lock/clone trust |
| [P12](p12_ostd_contract.rs) | verified-refactored | 5 | 62 (+47/−15) | 0 | 0 | 2/2 | Result indices; refined reader; strong updates |
| [P13](p13_caller_assert.rs) | verified-refactored | 2 | 7 (+3/−4) | 0 | 0 | 2/2 | Caller precondition; guarded slice access |
| [P14](p14_range_unreachable.rs) | verified-refactored | 2 | 25 (+20/−5) | 0 | 0 | 2/2 | Refined integer; Option discriminator; division range |
| [P15](p15_trait_dispatch.rs) | needs-trusted | 3 | 38 (+28/−10) | 1 | 0 | 2/2 D | Trait no-panic contract; checked impls; factory trust |
| [P16](p16_iterator_closure.rs) | needs-trusted | 7 | 43 (+31/−12) | 2 | 0 | 2/2 | Fallible bounded loops; Vec length updates; bounded library trust |
| [P17](p17_conversions.rs) | verified-refactored | 12 | 6 (+4/−2) | 0 | 0 | 2/2 | Slice lengths; extern clamp/TryFrom; const width |
| [P18](p18_time_arithmetic.rs) | verified-refactored | 35 | 2 (+1/−1) | 0 | 0 | 2/2 | Duration/Clock indices and invariant; arithmetic extern specs |
| [P19](p19_strings_formatting.rs) | not-expressible | 17 | 4 (+4/−0) | — | 5 | 3/3 | String boundary predicate; associated Index specs (partial) |
| [P20](p20_sleep_in_atomic.rs) | not-expressible | 0 | 0 (+0/−0) | — | 7 | 2/2 D | TLS/RAII (unproved); alternate indexed-state/capability probes |

The verdict `not-expressible` here means **the original abstraction remains unproved with the tested sound encodings**.
It is not a claim of a mathematical impossibility or an exhaustive search of all Flux encodings.
Similarly, the selected encodings are the smallest successful ones found in this investigation, not proven annotation minima.

## Per-pattern observations and required extensions

1. **P01 — guarded indexing.** No body or contract changes are needed.
   The subtraction-before-addition guard supplies both slice bounds and the nonwrapping addition fact under lazy arithmetic.
   Both equality-at-length and wrapped-index counterexamples are rejected and panic in the retained tests.
   No additional feature is needed for this model.

2. **P02 — newtype invariant.** A refined tuple field restricts the value to `1..=64`, and `from_u8` receives that precondition.
   Constructor bodies, including the panicking branch, remain checked.
   The original `RangeInclusive::contains` guard did not convey the needed range fact; replacing it with `raw < 1 || raw > 64` is one changed Rust line.
   Both bad constructors/indexing cases still fail their bounds checks.
   **Extension/spec:** a precise, effect-aware `RangeInclusive::contains` specification would allow annotations only.

3. **P03 — indexed loops and path structure.** Root slots have bound 5 while indirect slots have bound 4.
   A homogeneous array element refinement cannot state the original position-dependent distinction conveniently.
   The refactor stores `root` separately, refines the remaining array elements and depth, and introduces `empty_slots` to supply the element refinement before mutation.
   `for`/reverse loops become `while`; the three possible powers become a finite match.
   Initial failures covered `u64::pow`, `Rev::next`, `Range::next`, and bounds in both construction and traversal.
   **Extension/specs:** position-indexed array contents or sequence refinements; stronger array-initializer inference; conditional effects and range facts for `Range`, `RangeInclusive`, `Rev`, and bounded `pow`.
   The two range/radix errors remain rejected. Runtime tests exercise all represented block depths.

4. **P04 — nonzero divisors.** Two positive field refinements establish division and modulo safety.
   An extern spec supplies the missing `u32::ilog2` no-panic contract, requiring a positive input.
   No Rust behavior changes. Zero division and zero logarithm inputs both fail verification.
   **Extension/spec:** ship this conditional `ilog2` contract for all unsigned widths.
   The extern spec is assumed; this experiment does not verify the standard library's logarithm implementation.

5. **P05 — lifecycle Option.** The original `RefCell<Option<Vec<_>>>` needs both a live-state fact and dynamic-borrow facts.
   Baseline failures include `to_vec`, `Ref::map`, `RefCell::borrow`, `borrow_mut`, and the mapped `Option::unwrap`.
   A separate `Live` type owns the vector; `exit(self)` consumes it, and lookup uses ordinary borrowing.
   **Trusted boundary:** `Live::new` only copies a `u64` slice into a same-layout `Vec<u64>` under successful allocation.
   It assumes no lifecycle or unwrap fact.
   The existing std specification lacks the needed effect for this concrete copy; replacing the allocator call with a loop still encounters missing `Vec::push` effects.
   The original shared helpers remain in the negative target, and both bad entries fail through them (**D**), rather than through a precisely inferred lifecycle violation.
   **Extensions:** interior-mutable state indexed by cell identity, borrow capabilities, mapped-guard lifetimes, and destructor effects; alternatively use ownership typestate in the kernel.

6. **P06 — dynamic type.** Typed `Arc<ProcFs>` plus a callback precondition `F::no_panic()` verifies without a trusted good body.
   The only new external assumptions are `Arc::new` and value-preserving `Deref`.
   Original failures include erased `downcast_ref`, lost `Option` facts, the generic callback effect, and an internal error on `Arc` unsizing.
   Even a redundant coercion between already erased Arc types triggers the internal error.
   The bad module therefore packages the original erased Arc in `Erased`; its allocation/erasure and `downcast_ref` are trusted **only to be non-panicking**, with an unconstrained `Option` result.
   Both bad unwraps are then rejected at the actual unwrap site.
   An alternative opaque, boolean-indexed erased handle also verifies, but trusts both construction and downcast and is more intrusive than the typed handle.
   **Extensions:** dynamic-type identity on `dyn Any`, identity-preserving downcast contracts, and correct `Arc`/auto-trait unsize coercions.

7. **P07 — Weak ownership.** `this(self: &Arc<Self>)` uses the owning receiver; the child variant borrows its actual owner.
   **Trusted boundary:** cloning this Global-allocated Arc cannot unwind; refcount overflow aborts, which is outside this panic-only property.
   No `Weak::upgrade` success is assumed in the selected good code.
   The source lacks usable effects/relations for `Arc::new_cyclic`, weak clone, upgrade, downgrade, and Arc allocation.
   The alternative `LiveWeak<'a>` ties a weak pointer to a borrowed, matching owner; it verifies only with trusted constructor/upgrade contracts.
   Rust rejects its attempt to drop the owner before using the witness.
   **Extensions:** allocation identity, strong-count/liveness facts tied to a live owner, the `new_cyclic` construction phase, and destructor entry/liveness.
   An independent or freely reusable `alive: bool` on Weak would be unsound when the owner dies.

8. **P08 — init once.** Keep the reference returned by initialization and pass it to the device or capture it in the callback.
   **Trusted boundaries:** the two concrete `get_or_init` operations use non-panicking, non-reentrant initializers and return stable references to initialized cells.
   Accesses through those references are checked; no subsequent `get().unwrap()` is trusted.
   The original failed on both `get_or_init` and `get`, and could not establish the returned `Option` discriminator.
   A zero-sized boot token does not connect its existence to the global `get` result and remains rejected.
   **Extensions/specs:** identity-indexed monotonic Once initialization, global initialization phases, and callback registration order; meanwhile returning the initialized reference is least intrusive.

9. **P09 — task context.** Passing `&Context` carrying a real thread-local reference removes both ambient unwraps and all new trust.
   This matches the direction of the existing kernel API in `kernel/core/src/context.rs`, whose `Context` holds task, thread, POSIX-thread, and thread-local references.
   The prototype does not prove construction of that real kernel context.
   The original model failed on TLS `with`, `RefCell::borrow`/`borrow_mut`/`replace`, `Option::clone`, Arc allocation, generic `FnOnce`, and both unwraps.
   A zero-sized scheduler token with conditional callback effect still cannot express that `CURRENT` is installed.
   **Extensions:** thread-indexed current-task/POSIX effects, saved/restored context stacks, callback effects, and RAII restoration; use the existing context parameter wherever possible.
   The refactor preserves the closed client's result and externally observed restored TLS state; it does not verify the original scheduler/TLS implementation.

10. **P10 — RefCell borrow.** Use `&mut ThreadFs` and `RefCell::get_mut`; a callback receives only the borrowed string.
    This statically excludes conflicting accesses and retains the actual owned `Arc<String>` storage.
    **Trusted boundary:** `str::to_owned` copies valid UTF-8 with the same byte count and cannot panic under successful allocation.
    New Arc contracts cover construction/deref; the callback receives a no-panic precondition.
    Original failures were dynamic `borrow`/`borrow_mut`, generic `FnOnce`, Arc construction, and string ownership conversion.
    A token borrowed from the cell does not make the dynamic-borrow operations verify.
    Moreover, a prior leaked `Ref` can leave the runtime borrow flag set even after ordinary exclusive access becomes available, so arbitrary `&mut RefCell` is not by itself a sound assumption that the flag is zero.
    **Extensions:** cell-identity borrow state, guard release/forget semantics, and reentrancy effects through callbacks.

11. **P11 — lock-protected collection.** Keep the lock, bind its dereference, and perform the indexed access through a slice returned while that same guard is live.
    **Trusted boundaries:** the original nonpoisoning lock adapter; bounded growth to `id + 1` returning a slice whose length exceeds `id`; and cloning `Option<Arc<u64>>` without unwinding.
    These assumptions explicitly cover allocation and the concrete element Clone/Drop behavior.
    No stale fact from a different lock acquisition is assumed.
    A smaller trusted `resize` with a postcondition did not preserve the updated vector length through the borrowed `MutexGuard` dereference; the final `prepare` adapter returns the bounded slice directly.
    Original failures also include `Mutex::lock`, `Result::unwrap_or_else`, `Vec::resize`, Vec index/index_mut effects, Arc allocation, and `Option::clone`.
    **Extensions/specs:** guard-indexed existential state, strong updates through dereferenced guards, lock invariant reopening, bounded resize, and element-sensitive Clone/Drop effects.
    The negative units reject conservatively; they do not demonstrate a complete concurrent invariant logic.

12. **P12 — OSTD contracts.** A small exclusively borrowed segment replaces the RefCell stand-in for the good path.
    `write_slice` has a checked Result-discriminator contract; a local loop verifies the copy.
    `VmReader` carries a remaining-length index, and `skip`/`read_val` have checked strong-update postconditions.
    `skip` returns unit because callers discard the original `&mut Self` result; bit masks become equivalent unsigned modulo operations.
    All good bodies are checked, with no trusted OSTD contract.
    Baseline failures included RefCell effects, array IndexMut, `copy_from_slice`, missing result discriminators, skip preconditions/postconditions, and derived `Error::Debug` formatting effects.
    **Extensions/specs:** actual cross-crate OSTD segment/reader contracts, interior-borrow state, fluent strong-reference returns, equal-length copy effects, and precise unsigned mask facts.
    This proves the local storage adapter, not OSTD's unsafe implementation.

13. **P13 — caller assertion.** Add the `index >= 2` precondition and retain the checked assertion.
    The closed client observes only one removal from a freshly constructed throwaway vector, so borrowing the input slice and reading that slot has the same result and avoids the unsupported iterator collection.
    No trusted body remains.
    An earlier `collect_entries` adapter would have needed an additional representable-allocation assumption because `Option<u64>` can be larger than `u64`; that approach was discarded rather than hidden in the final proof.
    **Extension/spec:** conditional Iterator/FromIterator effects and capacity bounds would retain the original collection without this refactor.
    Both caller-obligation violations are directly rejected.

14. **P14 — ranges and unreachable.** Use a local refined u8 stand-in for NonZeroU8, a precise `Option` constructor result, and a while loop.
    Unsigned `raw >> 30` is written as `raw / 1_073_741_824`; the four match cases and unreachable branch then verify without adding an arithmetic axiom.
    The original needed NonZero constructor/get specifications, a non-panicking range iterator, a constructor discriminator, and a shift-range fact.
    **Extensions/specs:** NonZero integer contracts, primitive range iterator effects, and sound fixed-width bit-operation reasoning in lazy arithmetic mode.
    The original three-bit and inclusive-loop counterexamples remain unchanged in behavior and are rejected.

15. **P15 — dynamic dispatch.** Retain the trait object and put `no_panic` on the trait method.
    Both good method bodies are checked; missing `min`, Vec indexing, `copy_from_slice`, and `fill` effects are avoided with bound-preserving slice/while code.
    **Trusted boundary:** the concrete factory copies bytes, allocates either good implementation, and unsizes its Arc without panic.
    The factory is the narrow workaround for the Arc unsize internal error; neither method body nor dispatch is trusted.
    For the bad module, borrowed trait objects and slices avoid unrelated allocation/unsize failures while preserving the same bad reads.
    Both negative units reject in `Unchecked::read_at` (**D**).
    The dispatch callers alone satisfy the declared trait contract; accepting such a caller while its implementation is rejected is not a soundness finding.
    **Extensions/specs:** Arc trait-object coercions, primitive copy/fill/min effects, and robust trait effect checking across crate boundaries.

16. **P16 — iterator/closure content facts.** The annotation-only attempt is retained in `experiments/p16_annotated_iterator.rs`.
    An element refinement checks the gather closure, but `any` does not establish a universal element fact, and `position` lacks an existence guarantee from the appended terminator.
    Other initial blockers were `collect`, specialized slice iterator `position`/`any`, Vec construction/index_mut/extend/push, and lost length facts.
    The selected refactor scans with bounds checks and returns `None` for malformed names; a real boot-image parser should report that parse error instead of unwrapping malformed input.
    The producer always appends a NUL, so the public good client's results, including embedded-NUL behavior, remain unchanged.
    Gathering fuses validation and copying; it preserves the original existing error result.
    **Trusted boundaries:** bounded byte-image construction (at most 4107 bytes), and primitive u64 Vec push below the representable byte-capacity limit.
    The table-client signature states the valid-Rust-slice byte-size bound for `&[usize]` on the 64-bit target; it is not a new restriction on valid 64-bit Rust inputs.
    A compile-time guard rejects other pointer widths for this particular adapter.
    **Extensions/specs:** sequence/content refinements, existential `position` witnesses, universal facts from `any`/`all`, closure/iterator effects, and layout-aware Vec capacity contracts.

17. **P17 — conversions.** Supply the caller's slice-length precondition, an i64 clamp contract, and a Copy slice-to-array TryFrom contract with success exactly at matching length.
    Call `TryFrom` directly instead of its blanket `TryInto` forwarding path.
    Both the byte width in the refinement and the array's Rust length use the target's usize width.
    The attempted associated `succeeds` refinement for `TryFrom<&[T]>` runs into the reference's unit associated sort; treating that sort as an integer reaches a fixpoint crash instead of a specification error.
    The minimal crash probe explicitly documents that its attempted spec is ill-sorted; this is a diagnostic robustness bug, not an accepted unsound contract.
    **Extensions/specs:** slice-to-array conversion metadata that preserves source length through blanket conversion traits, primitive clamp effects, and early sort validation.
    Wrong-length and unchecked integer-narrowing cases still fail.

18. **P18 — time.** Retain std Duration and give it a total-nanoseconds index with its exact representable maximum.
    Extern contracts cover from_secs/new, addition, subtraction, checked_sub, and as_nanos.
    Clock's field indices and invariant establish `coarse >= boot`.
    The sole behavior-preserving expression change compares `as_nanos()` rather than `Duration` through `>`.
    Trying to attach an extern spec to `Duration`'s `PartialOrd::gt` failed because that method is inherited from the trait default, not defined by the implementation.
    **Extensions/specs:** ship the Duration contracts and support precise inherited default comparison-method contracts.
    Both backwards time and normalization overflow are rejected at the relevant contract.

19. **P19 — strings/formatting: incomplete.** The new boundary predicate relates `is_char_boundary` to the `RangeTo` string-index precondition, proving the original prefix function unchanged.
    The boundary-only experiment accepts the guarded case and rejects a mere byte-length check.
    Five errors remain in the full good path: formatter `write_fmt`, `format`, `from_utf8`, the unproved UTF-8 Result discriminator, and `to_owned`.
    String bytes lose their valid-UTF-8 provenance; formatting lacks sink-dependent Display success/effect contracts.
    An arbitrary `Formatter` may wrap a panicking `Write` sink, so marking every Display/formatter method unconditionally no-panic would be false.
    No whole formatter/client was trusted merely to get a green result.
    **Extensions/specs:** UTF-8 byte provenance and `from_utf8` success; primitive/string Display contracts; conditional error and panic effects for both Display and the destination Write sink; infallible String-sink formatting composition.

20. **P20 — sleep in atomic: incomplete.** The original TLS/RAII model remains intact; its seven errors arise in TLS access and the sleep assertion.
    Both bad targets reject through these shared dependencies (**D**), not a precise inferred nonzero-count or disabled-IRQ effect.
    An explicit, indexed context counter verifies nested enter/leave operations and rejects both negative states, without trust.
    It replaces TLS and implicit RAII restoration with explicit state updates, so it is retained as an encoding experiment rather than called a proof of the original protocol.
    A phantom mutable-borrow capability verifies a scope discipline and Rust rejects using it while a live guard is later used.
    However, `forgotten_guard` also verifies: `mem::forget` ends the borrow without restoring any actual thread-local counter.
    Thus that token alone is not a sound adapter to the real preemption protocol.
    **Extensions:** a ghost thread-local preemption-count/IRQ effect threaded through calls, identity/thread confinement, nested restoration, and Drop/forget/leak effects.
    The kernel's existing `ctx: &Context` is a natural carrier, but adding a copyable zero-sized witness is insufficient.

## Encoding comparisons

The alternate sources and their positive/negative diagnostics are reproducible with `python3 experiments/run.py`.
No merely suggested encoding is reported as a successful experiment.

| Pattern | Encoding 1 (selected or original) | Encoding 2 actually tested | Least intrusive sound direction |
|---|---|---|---|
| P06 | Typed `Arc<ProcFs>`: accepted, no trusted good body | [Indexed opaque erased handle](experiments/p06_indexed_handle.rs): accepted with 2 trusted methods; false-tag get rejected | Typed handle when construction is controlled; type-indexed Any otherwise needs a library/tool extension |
| P07 | Owning Arc receiver and borrowed child owner: accepted, 1 trusted clone | [LiveWeak owner witness](experiments/p07_owner_witness.rs): accepted with 2 trusted methods; owner drop rejected by Rust | `&Arc<Self>` for self references; owner borrow for back-pointers |
| P08 | Capture/pass initialized reference: accepted, 2 trusted library leaves | [BootReady ZST](experiments/p08_boot_token.rs): 2 errors | Return the initialized reference; ZST still needs a ghost global relation |
| P09 | Explicit kernel-style Context: accepted, no trust | [Scheduler token](experiments/p09_task_token.rs): 3 errors despite conditional callback effect | Existing `&Context`, with construction checked separately |
| P10 | Exclusive owner plus `get_mut`: accepted; ownership-copy leaf trusted | [Cell-bound borrow token](experiments/p10_borrow_token.rs): 2 errors | `&mut`/`get_mut` for these closed clients; dynamic use needs real borrow-state effects |
| P20 | [Explicit indexed Context](experiments/p20_explicit_context.rs): accepted; both negative states rejected | [Affine-borrow capability](experiments/p20_affine_capability.rs): accepted; live-guard misuse rejected by Rust, but forgotten guard accepted | Thread-local effect carried by Context; neither experiment proves the original TLS/RAII adapter |

## What Flux needs for the kernel

1. **Make destructor handling sound before relying on no-panic results.**
   Add implicit MIR Drop edges, drop glue, generic/trait-object destructor effects, external Drop implementations, and cleanup paths to the panic analysis.
   Carry destructor state transitions into refinement checking, including guard restoration and deliberate leaks/forget.
   This is a confirmed soundness defect, not merely a missing proof convenience.

2. **Model ambient and interior-mutable effects with identity and thread scope.**
   Needed facts include current POSIX task, monotonic boot initialization, RefCell shared/exclusive borrow state, preemption count, and IRQ enablement.
   Effects must compose through callbacks and reentrancy and restore across nested guards.
   The existing kernel Context should carry these facts where possible; phantom/ZST tokens alone do not prove their relation to TLS or handle leaks.
   This affects P05/P08/P09/P10/P20.

3. **Complete the primitive, collection, and iterator no-panic library contracts.**
   Prioritize `Range`/`RangeInclusive`/`Rev`, `contains`, NonZero and ilog2, primitive min/clamp, equal-length copy/fill,
   Vec construction/push/extend/resize, concrete slice copying, Option clone, and Iterator/FromIterator composition.
   Contracts must account for element Clone/Drop/closure effects and capacity overflow; unconditionally marking generic Clone or collection operations no-panic would be unsound.
   Existing bounds specs often lack usable panic effects or lose facts at specialized library methods.

4. **Fix Arc unsizing and specify shared ownership and protected state.**
   Support `Arc<T> -> Arc<dyn Trait>` and redundant auto-trait coercions without an internal error.
   Supply Arc allocation/clone/deref and Weak contracts tied to allocation identity, a live owner, and the `new_cyclic` construction phase.
   Add MutexGuard state opening and length-preserving strong updates under a single guard.
   This removes major P06/P07/P11/P15 adapters.

5. **Add dynamic-type and sequence/content indices.**
   Any downcasts need a concrete dynamic-type index preserved across construction and replacement.
   P03 needs position-dependent array facts; P16 needs existential terminator witnesses and universal element facts propagated through iterator predicates.
   Bounds alone cannot express these producer/consumer relationships.

6. **Preserve contracts across library/trait boundaries and reject ill-sorted specs early.**
   Provide actual OSTD segment/reader contracts, slice-to-array TryFrom/TryInto length relations, and precise inherited default-method contracts.
   Fix the associated-reference sort failure so it yields an actionable spec error rather than crashing fixpoint.
   Checked trait implementations must remain part of the verification unit; checking a dispatch caller alone assumes their contracts.

7. **Ship Duration and string/formatting specifications.**
   Duration needs normalized total-time bounds and ordered arithmetic contracts.
   Strings need valid-UTF-8 provenance, byte-boundary predicates, and roundtrip conversion success.
   Formatting needs conditional no-panic and success contracts for both Display and Write, including the infallible String sink.

## Soundness findings

### S01: implicit Drop of an external type is omitted

[The dependency](soundness/bomb.rs) is ordinary safe Rust:

```rust
pub struct Bomb;
impl Drop for Bomb {
    fn drop(&mut self) { panic!("external Drop panic"); }
}
```

[The consumer](soundness/external_drop.rs), with the standard Flux specs loaded, contains:

```rust
extern crate bomb;
pub fn bad() { let _bomb = bomb::Bomb; }
fn main() { bad(); }
```

The producer is built by the matching rustc as an rlib.
The consumer verifies with the requested whole-crate no-panic/lazy flags and that rlib supplied with `--extern`:
**2 checked, 0 trusted, 0 ignored**, exit 0.
Compiling/running the same consumer with overflow checks disabled exits **101** and prints `external Drop panic`.
There are no unsafe blocks, false refinement assumptions, include filters, or user-supplied trusted contracts.
The standard-spec imports are conditional on `cfg(flux)` only so plain rustc can build the runnable consumer without verifier-only dependencies; they are active during verification.

Run `python3 soundness/reproduce.py`.
[Full commands/output](logs/soundness.txt) and [machine-readable evidence](logs/soundness.json) are retained; generated binaries are deleted.
The dependency's destructor is intentionally not verified: a no-panic consumer must conservatively handle external destructor effects just as it handles potentially panicking external function calls.
Requiring every dependency destructor to be separately proved would be an additional whole-program obligation, not the property currently enforced on the accepted consumer.

Source evidence in the same Flux revision:
`crates/flux-refineck/src/checker.rs` handles `TerminatorKind::Drop` by moving the place and continuing to the target without a panic-effect check;
`crates/flux-opt/src/call_graph.rs` gathers Call/Assert effects but not Drop edges.
A same-crate explicit panicking Drop body is rejected when the entire crate is checked.
An early `-Finclude` probe accepted its caller only because the destructor body was implicitly trusted; that probe is **not** the soundness evidence above.

### What was not an accepted-panic finding

None of the 41 final negative compilation units is accepted by the full harness.
P05/P15/P20 require their shared bodies to be checked; their public entry points can satisfy assumed contracts when those bodies are excluded.
P06 Arc unsizing and P17's ill-sorted associated-conversion spec are crashes, recorded separately, not false successful proofs.
P20's phantom-capability forget example proves only an empty abstract protocol; it becomes an invalid bridge if one assumes it restores real TLS state.
No such bridge is trusted in the selected P20 file.

## Evidence inventory and remaining limits

- [logs/results.json](logs/results.json): every final verification command and rejection scope.
- [logs/metrics.json](logs/metrics.json): annotation counts and added/removed Rust lines.
- [logs/runtime.json](logs/runtime.json): all 61 retained runtime tests under wrapping arithmetic.
- [logs/experiments.json](logs/experiments.json): alternative encodings, Rust borrow failures, and both minimal crash probes.
- [P06 crash](experiments/p06_arc_unsize.rs), [P17 crash](experiments/p17_assoc_sort_crash.rs), and `logs/*.encoding.txt`: minimal diagnostics.
- `logs/*.baseline.txt`: complete original-good failures, including all library methods encountered before refactoring.
- [models.diff](models.diff): complete source diff against the supplied models, including preserved negative bodies and their transport-only changes.

No actual kernel crate, OSTD unsafe implementation, concurrent scheduler, or allocator was verified.
The borrowed-context/ownership refactors establish facts in these closed models; kernel adoption must preserve their construction, aliasing, and scheduling obligations.
The seven `needs-trusted` outcomes are conditional results, and even the other accepted outcomes depend on assumed extern specs and the soundness of Flux.
