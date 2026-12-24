# Verus panic-pattern benchmark

Measured 2026-12-23, x86-64, Verus **0.2026.12.20.7c69201**, Rust **1.100.1**.
Source checkout: `/root/no-panic-tools/verus-src`, commit
`7c69201dc9760da87be2306d74fc2f281a4fbf50`, shallow tag clone (47 MiB).
No packages were installed. Sources, logs, and scripts add under 2 MiB; temporary
Rust test binaries are deleted. All task output is within the two permitted directories.

**Outcome: 11/20 good models pass ordinary Verus verification: eight without
user-supplied trust, three with explicitly trusted library contracts. Nine retained
API models remain unsupported. These are NOT twenty completed panic-freedom proofs.**
All 41 named bad entry points were tested independently: **23 yield failed proof
obligations; 18 stop at the front end**. No benchmark bad entry point is accepted,
but front-end refusal does not establish that Verus detected its panic.
All 20 annotated files compile with plain Rust and their release-mode tests pass,
including all 41 `#[should_panic]` witnesses.

**Important accepted-panic probe:** ordinary verification accepts a caller that
implicitly drops a type with an unverified, panicking destructor, even with
`--no-cheating`. Plain Rust executes the panic. Unannotated code also gets a
successful **0 verified** result. Neither is a verifier soundness claim: default
contracts allow unwinding, and ignored code was never checked. They are decisive
pitfalls for interpreting “verification succeeded” as “kernel never panics.”
See [the destructor probe log](logs/probe_drop.log),
[its no-cheating run](logs/probe_drop_no_cheating.log), and
[its runtime witness](logs/probe_drop.runtime.log).

## Reproduction and interpretation

```bash
cd /root/Workspace/asterinas-no-panic/no-panic/prototypes/patterns/verus
./run_all.sh
python3 stability.py
python3 metrics.py
python3 report.py
```

`run_all.sh` prints one summary per pattern and supplementary encoding, saves
per-command logs, and exits nonzero for unexpected acceptance/failure. Expected
unsupported good cases are reported as such; an exit-zero harness does **not**
mean all models were proved. `VERUS` can override the executable path, but the
measurements and API claims in this report apply only to the pinned release.
No `--no-lifetime`, `--no-erasure-check`, `--no-check-drops`, or other weakening
flags are used. Eight successful primary files additionally pass `--no-cheating`.
The bundled, preverified/trusted vstd and Rust/SMT toolchain remain in the TCB.

By default a primary file includes its `good` module and shared helpers. To
select one negative, for example:

```bash
/root/no-panic-tools/verus/verus-x86-linux/verus --crate-type=lib --edition=2024 \
  --cfg bad_case --cfg bad_only --cfg bad_wrapped_guard p01_guarded_index.rs
```

`bad_only` removes `good` to avoid an unrelated unsupported good body masking the
negative. Shared helpers remain checked. In P15 the failing body is the reachable
`Unchecked::read_at` implementation, not the dispatch wrapper itself. `bad_all`
enables all bad functions; `rustc --test` also includes them. No bad function is
given a false precondition or hidden behind `external_body`.

Verification annotations use `cfg_attr(verus_keep_ghost, ...)`, with conditional
vstd imports and proof blocks. Plain `rustc +1.100.1` therefore needs no Verus
libraries, stub macros, or alternative executable bodies. The runner compiles
the **same file** with `--test -C opt-level=3 -C overflow-checks=off` and runs it.
Runtime tests are witnesses, not equivalence proofs for the refactors.

Verdicts describe the primary file:

- `verified-as-is`: no annotations or rewrites needed; **none** qualify.
- `verified-annotated`: only verification marking/contracts added.
- `verified-rewritten`: executable refactor, `verus!` specification dialect, or
  ghost proof code needed. P02 and P14 change zero executable Rust lines but use
  ghost code, so fall here rather than `verified-annotated`.
- `needs-trusted`: verification passes only with custom library assumptions.
- `not-expressible`: the retained APIs cannot be translated/verified with the
  supplied library coverage in this experiment. This is an operational result,
  **not** a claim that no possible trusted adapter or future Verus extension can
  express the program. These files intentionally preserve the failing attempt.

“Verified” here means ordinary Verus safety/precondition checks under the stated
library assumptions. It is not an established transitive `no_unwind` theorem.
The stronger mode has significant library-contract gaps described below.

## Measured results

Spec/proof lines count nonblank annotation and ghost-block lines in the entire
non-test primary file, including bad-case annotations and verification markers.
They exclude import/cfg plumbing and comments. Rust Δ is added + removed physical
executable lines against the model, **after stripping verification and formatting
both sides identically**. A replaced line counts twice; formatting-only edits
count zero. It includes shared helpers and preserved bad bodies, excludes tests,
and does not count separate supplementary encodings. `metrics.py` implements the
measurement. Unsupported rows are attempted annotation cost, not a successful
proof cost. Time is wall time for one complete Verus invocation, including
front-end/startup/SMT; unsupported times are time to failure, not proof time.

<!-- MEASURED_TABLE -->
| Pattern | Verdict | Spec/proof lines | Rust Δ (+/−) | rustc | Bad: proof/front end | Good time (s) | Features / blocker |
|---|---|---:|---:|:---:|:---:|---:|---|
| [P01](p01_guarded_index.rs) | verified-annotated | 7 | 0 (+0/−0) | yes | 2/0 | 0.992 | Attribute marking; branch-sensitive bounds |
| [P02](p02_newtype_index.rs) | verified-rewritten | 19 | 0 (+0/−0) | yes | 2/0 | 1.502 | TryFromSpecImpl; constructor/get contracts |
| [P03](p03_loop_index.rs) | verified-rewritten | 23 | 6 (+5/−1) | yes | 2/0 | 1.179 | Loop/field invariants; bounded pow replaced |
| [P04](p04_nonzero_divisor.rs) | needs-trusted | 10 | 0 (+0/−0) | yes | 2/0 | 0.870 | Constructor contracts; trusted ilog2 spec |
| [P05](p05_lifecycle_option.rs) | not-expressible | 12 | 0 (+0/−0) | yes | 0/2 | 0.663 | Blocked: RefCell and mapped Ref |
| [P06](p06_dynamic_type.rs) | not-expressible | 10 | 0 (+0/−0) | yes | 0/2 | 0.646 | Blocked: Any trait/type erasure |
| [P07](p07_weak_upgrade.rs) | not-expressible | 14 | 0 (+0/−0) | yes | 0/2 | 0.656 | Blocked: Weak; cyclic construction |
| [P08](p08_init_once.rs) | not-expressible | 8 | 0 (+0/−0) | yes | 0/2 | 0.649 | Blocked: static contract, OnceLock |
| [P09](p09_task_context.rs) | not-expressible | 15 | 0 (+0/−0) | yes | 0/2 | 0.687 | Blocked: TLS/RefCell; RAII context restoration |
| [P10](p10_refcell_borrow.rs) | not-expressible | 8 | 0 (+0/−0) | yes | 0/2 | 0.679 | Blocked: RefCell and borrow effects |
| [P11](p11_locked_collection.rs) | not-expressible | 11 | 0 (+0/−0) | yes | 0/2 | 0.660 | Blocked: std Mutex/MutexGuard |
| [P12](p12_ostd_contract.rs) | verified-rewritten | 20 | 23 (+10/−13) | yes | 2/0 | 1.295 | Exclusive Segment; Result and reader contracts; bit vectors |
| [P13](p13_caller_assert.rs) | verified-rewritten | 10 | 2 (+1/−1) | yes | 2/0 | 1.000 | Caller requires; map closure refactor |
| [P14](p14_range_unreachable.rs) | verified-rewritten | 13 | 0 (+0/−0) | yes | 2/0 | 1.886 | NonZero constructor; loop invariant; bit-vector proof |
| [P15](p15_trait_dispatch.rs) | verified-rewritten | 18 | 16 (+13/−3) | yes | 2/0 | 1.741 | Arc<dyn Inode>; verified trait impls; slice refactors |
| [P16](p16_iterator_closure.rs) | verified-rewritten | 29 | 12 (+7/−5) | yes | 2/0 | 1.354 | Closure requires/ensures; existential witness; iterator specs |
| [P17](p17_conversions.rs) | needs-trusted | 21 | 7 (+4/−3) | yes | 2/0 | 1.834 | Trusted byte/array conversions; native-width fact |
| [P18](p18_time_arithmetic.rs) | needs-trusted | 29 | 19 (+14/−5) | yes | 2/0 | 1.004 | Trusted Duration view and methods/operators |
| [P19](p19_strings_formatting.rs) | not-expressible | 13 | 0 (+0/−0) | yes | 1/2 | 0.793 | Blocked: formatting/UTF-8 coverage |
| [P20](p20_sleep_in_atomic.rs) | not-expressible | 21 | 0 (+0/−0) | yes | 0/2 | 0.811 | Blocked: TLS, Cell, guard Drop effects |
<!-- END_MEASURED_TABLE -->

Machine-readable evidence: [results](logs/results.json), [metrics](logs/metrics.json),
[solver-seed trials](logs/stability.json), [semantics probes](logs/semantics.json),
and [supplementary encodings](logs/encodings.json). Initial API-coverage failures
are also retained in [the first default pass](logs/default-initial.jsonl) and
[the follow-up pass](logs/second.jsonl).

## Per-pattern findings and limitations

- **P01:** executable Rust unchanged. Attribute marking suffices for constant
  array indices, short-circuit length guards, subtraction-before-addition and
  slice bounds. Both off-by-one and wrapping-guard negatives fail bounds checks.
  Adding `no_unwind` also demands an unwind contract on slice `Index::index`,
  absent from the bundled generic specification even when bounds are proved.
- **P02:** executable Rust unchanged. The custom `TryFrom` implementation must
  supply `TryFromSpecImpl`; otherwise its inherited trait postcondition is
  unprovable. `try_from_spec` is **closed** because the tuple constructor is
  private (an open definition exposed a private constructor and was rejected).
  The const constructor requires 1..=64 and ensures the stored value; `get`
  requires that range; every verified caller establishes it. This experiment
  uses constructor/get contracts, not a globally inferred private-field invariant.
- **P03:** `u64::pow` has no supplied specification. Replace the three bounded
  cases by 4/16/64; forward/reversed `for` loops remain. Constructor and walk
  contracts relate depth and slot bounds; inner-loop and traversal invariants
  preserve them. Attribute expansion on loops needs `proc_macro_hygiene` for
  Verus; the feature is conditional and unnecessary for plain Rust.
- **P04:** `ilog2` lacks a standard spec. The only new assumption says its
  receiver must be positive; its result is deliberately unspecified. Constructor
  postconditions and receiver preconditions propagate positivity. Division and
  `ilog2` negatives each fail the relevant obligation.
- **P05:** the retained `RefCell<Option<Vec<_>>>` is undeclared to Verus; therefore
  `Ref::map`, dynamic borrowing, teardown and lifetime relationships are not
  proved in the primary file. A permissioned alternative is described below.
- **P06:** `core::any::Any` is not declared to Verus. Ordinary trait-object support
  does not supply TypeId/downcast identity facts. No assertion that `downcast_ref`
  succeeds is assumed. The separate enum example changes the erased-type design.
- **P07:** `Weak` is unsupported by the supplied library. `Arc` itself works; this
  does not imply support for weak counts or `new_cyclic` construction phases.
  The separate bridge requires an actual live strong owner and trusts weak APIs.
- **P08:** the global first requires an explicit exec-static specification; a
  separate local-only [OnceLock probe](logs/probe_once.log) then confirms that
  `OnceLock` itself is unsupported. Merely annotating the global cannot prove
  initialization before callbacks. The alternative publishes an initialized handle.
- **P09:** TLS `LocalKey::with`, `LocalKey`, and `RefCell` are unsupported. The
  scheduler stand-in's save/restore `Drop` and closure effects are consequently
  unproved. The separate model passes a task-context permission explicitly.
- **P10:** `RefCell` coverage blocks both direct overlapping borrows and closure
  reentrancy analysis. The alternative changes dynamic access to tracked
  permission borrowing; its conflicting access fails the borrow checker.
- **P11:** std `Mutex`/`MutexGuard` have no supplied model here; the original
  nonpoisoning wrapper does not change that. A vstd invariant lock verifies the
  collection protocol, at the cost of a different lock API and explicit release.
- **P12:** replace the closed model's `RefCell<[u8;8]>` with `[u8;8]` and exclusive
  `&mut Segment` access. Bounds/Result contracts verify the actual write stub;
  no OSTD implementation is trusted in this primary file. Bit-vector proofs bound
  masked offsets. `skip` returns a mutable reference: its length fact is attached
  to the returned reference, so retain that return before `read_val`. Ignoring it
  initially lost the fact needed by unwrap. This is not a proof of the real OSTD
  unsafe I/O implementation, nor a general aliasing-preserving RefCell conversion.
- **P13:** explicit caller precondition proves the executable `assert!`. A data
  constructor used as a function value (`map(Some)`) is unsupported. Replacing it
  with a closure exposed missing `Copied` iterator support; use
  `entries.iter().map(|x| Some(*x))`. The rest stays unchanged.
- **P14:** constructor ensures `Some` iff 1..=63, a loop invariant bounds count,
  and a bit-vector lemma proves `raw >> 30 <= 3`. Executable code unchanged;
  `unreachable!` is actually discharged, not silently ignored. Both widened range
  negatives fail.
- **P15:** **Arc<dyn Inode> dispatch works in this release.** Both concrete methods
  are checked. `slice::fill` and `slice::to_vec` are missing here; replace them
  with a bounded fill loop and `Vec::extend_from_slice`. Mutable-slice length must
  be retained in the loop invariant. Trait implementations cannot add their own
  `no_unwind` clause; such a clause belongs on the trait declaration and would
  additionally require unwind-complete library specs.
- **P16:** `position`, `map`, `any`, `collect` and closures are usable with their
  contracts. A closure body is not automatically a relational specification.
  Add predicate ensures and index-closure requires, preserve the NUL witness,
  and instantiate its suffix index to prove `position` cannot return None.
  Attribute closure specs rejected destructured `|&b|` arguments (macro panic)
  and required explicit result/input types; use `|b: &u8| *b == 0`. Split the
  search expression into suffix/found locals for the proof. No trusted producer
  is introduced: the client actually appends the NUL and the solver checks it.
- **P17:** `from_ne_bytes` and slice-to-array conversion coverage are incomplete.
  Add an opaque `TryFromSliceError` declaration and trusted total byte-conversion
  and exact-length array-conversion specs. `assume_specification` signatures must
  match Rust lifetimes/generics exactly, including Copy and the elided method
  borrow lifetime. The blanket `TryInto` contract did not expose the added
  concrete success condition; use direct array `TryFrom` calls. Existing integer
  conversion/clamp specs suffice. Native word size is explicitly 8 bytes; this
  result is x86-64-specific, not an all-target proof.
- **P18:** opaque `Duration` type support exists, but the used operations lack
  contracts. Add a total-nanosecond view and trusted constructors/checked_sub;
  wrap `+`, `-`, and `>` with explicitly trusted domain/value contracts. Direct
  operator `assume_specification` cannot add requires to a trait implementation;
  specifying provided `PartialOrd::gt` is also rejected. Replace ZERO use with
  `from_secs(0)`. Ordering/normalization conditions are then proved at callers.
  All Duration implementation semantics remain in the explicit trust boundary.
- **P19:** `Formatter::write_fmt`, `String::as_bytes`, `str::from_utf8`, and
  `Utf8Error` lack usable coverage for the full good model. Constructing
  `fmt::Error` in the failing Display is rejected because the supplied type is
  opaque. That helper is conditionally absent for unrelated negative runs:
  `byte_prefix` then gets a genuine bounds/boundary proof failure, while
  `unchecked_utf8` still hits the front end. No formatter is assumed infallible.
- **P20:** TLS/Cell calls block the retained ambient-state implementation. Guard
  RAII and nested effects are not inferred. The separate context-permission model
  verifies nesting and IRQ obligations with explicit lock/unlock operations.
  It assumes scheduler entry at zero guards with IRQs enabled; it does not prove
  a scheduler or constrain actual TLS state. Counter overflow has to be excluded
  for the ordinary `+` implementation, even though release Rust would wrap.

## Every negative, separately

`REJECTED` means a failed SMT proof obligation. `UNSUPPORTED` and `FRONTEND_ERROR`
mean translation/type/API refusal, not successful panic detection. All links
contain the actual selected command and diagnostic.

<!-- NEGATIVE_TABLE -->
| Pattern | Independently selected bad functions | Outcome |
|---|---|---|
| P01 | [`off_by_one`](logs/p01_guarded_index.bad.off_by_one.log), [`wrapped_guard`](logs/p01_guarded_index.bad.wrapped_guard.log) | off_by_one: REJECTED, wrapped_guard: REJECTED |
| P02 | [`wrong_base`](logs/p02_newtype_index.bad.wrong_base.log), [`weakened_constructor`](logs/p02_newtype_index.bad.weakened_constructor.log) | wrong_base: REJECTED, weakened_constructor: REJECTED |
| P03 | [`inclusive_loop`](logs/p03_loop_index.bad.inclusive_loop.log), [`wrong_radix`](logs/p03_loop_index.bad.wrong_radix.log) | inclusive_loop: REJECTED, wrong_radix: REJECTED |
| P04 | [`unvalidated_group`](logs/p04_nonzero_divisor.bad.unvalidated_group.log), [`unvalidated_size`](logs/p04_nonzero_divisor.bad.unvalidated_size.log) | unvalidated_group: REJECTED, unvalidated_size: REJECTED |
| P05 | [`use_after_teardown`](logs/p05_lifecycle_option.bad.use_after_teardown.log), [`teardown_while_borrowed`](logs/p05_lifecycle_option.bad.teardown_while_borrowed.log) | use_after_teardown: UNSUPPORTED, teardown_while_borrowed: UNSUPPORTED |
| P06 | [`wrong_constructor`](logs/p06_dynamic_type.bad.wrong_constructor.log), [`replaced_payload`](logs/p06_dynamic_type.bad.replaced_payload.log) | wrong_constructor: UNSUPPORTED, replaced_payload: UNSUPPORTED |
| P07 | [`during_construction`](logs/p07_weak_upgrade.bad.during_construction.log), [`orphan`](logs/p07_weak_upgrade.bad.orphan.log) | during_construction: UNSUPPORTED, orphan: UNSUPPORTED |
| P08 | [`before_boot`](logs/p08_init_once.bad.before_boot.log), [`early_callback`](logs/p08_init_once.bad.early_callback.log) | before_boot: UNSUPPORTED, early_callback: UNSUPPORTED |
| P09 | [`no_task`](logs/p09_task_context.bad.no_task.log), [`kernel_task`](logs/p09_task_context.bad.kernel_task.log) | no_task: UNSUPPORTED, kernel_task: UNSUPPORTED |
| P10 | [`overlapping`](logs/p10_refcell_borrow.bad.overlapping.log), [`reentrant`](logs/p10_refcell_borrow.bad.reentrant.log) | overlapping: UNSUPPORTED, reentrant: UNSUPPORTED |
| P11 | [`short_resize`](logs/p11_locked_collection.bad.short_resize.log), [`split_check`](logs/p11_locked_collection.bad.split_check.log) | short_resize: UNSUPPORTED, split_check: UNSUPPORTED |
| P12 | [`no_split`](logs/p12_ostd_contract.bad.no_split.log), [`empty_reader`](logs/p12_ostd_contract.bad.empty_reader.log) | no_split: REJECTED, empty_reader: REJECTED |
| P13 | [`missing_check`](logs/p13_caller_assert.bad.missing_check.log), [`partial_check`](logs/p13_caller_assert.bad.partial_check.log) | missing_check: REJECTED, partial_check: REJECTED |
| P14 | [`extra_console`](logs/p14_range_unreachable.bad.extra_console.log), [`extra_bit`](logs/p14_range_unreachable.bad.extra_bit.log) | extra_console: REJECTED, extra_bit: REJECTED |
| P15 | [`wrong_impl`](logs/p15_trait_dispatch.bad.wrong_impl.log), [`empty_output`](logs/p15_trait_dispatch.bad.empty_output.log) | wrong_impl: REJECTED, empty_output: REJECTED |
| P16 | [`missing_terminator`](logs/p16_iterator_closure.bad.missing_terminator.log), [`unchecked_map`](logs/p16_iterator_closure.bad.unchecked_map.log) | missing_terminator: REJECTED, unchecked_map: REJECTED |
| P17 | [`wrong_length`](logs/p17_conversions.bad.wrong_length.log), [`unchecked_narrow`](logs/p17_conversions.bad.unchecked_narrow.log) | wrong_length: REJECTED, unchecked_narrow: REJECTED |
| P18 | [`backwards`](logs/p18_time_arithmetic.bad.backwards.log), [`normalization_overflow`](logs/p18_time_arithmetic.bad.normalization_overflow.log) | backwards: REJECTED, normalization_overflow: REJECTED |
| P19 | [`failing_display`](logs/p19_strings_formatting.bad.failing_display.log), [`byte_prefix`](logs/p19_strings_formatting.bad.byte_prefix.log), [`unchecked_utf8`](logs/p19_strings_formatting.bad.unchecked_utf8.log) | failing_display: FRONTEND_ERROR, byte_prefix: REJECTED, unchecked_utf8: UNSUPPORTED |
| P20 | [`outer_still_held`](logs/p20_sleep_in_atomic.bad.outer_still_held.log), [`irq_disabled`](logs/p20_sleep_in_atomic.bad.irq_disabled.log) | outer_still_held: UNSUPPORTED, irq_disabled: UNSUPPORTED |
<!-- END_NEGATIVE_TABLE -->

## How Verus handles panics and overflow

Evidence is the executable [semantics probe suite](probes/semantics.rs),
[probe results](logs/semantics.json), and the matching checked-out source:
[attribute guide](/root/no-panic-tools/verus-src/source/docs/guide/src/exec_attr.md),
[unwind signatures](/root/no-panic-tools/verus-src/source/docs/guide/src/reference-unwind-sig.md),
[overflow guide](/root/no-panic-tools/verus-src/source/docs/guide/src/overflow.md).

| Construct | Observed handling / consequence |
|---|---|
| `panic!`, `unreachable!`, executable `assert!` | Reachable instances fail verification. Core `panic`/`panic_fmt` contracts require false; an assert's false branch calls panic. These are checked executable operations, distinct from erased proof `assert(...)`. P14 proves the unreachable branch unreachable. |
| `Option::unwrap`, Result unwrap | Requires Some/Ok. An unconstrained Option is rejected. The result has its standard value contract, but Option unwrap lacks `no_unwind` in this release, so even `Some(1u8).unwrap()` fails an explicit no-unwind caller. |
| Array, slice, Vec, str indexing | Checked bounds via intrinsics/library preconditions; str slicing also needs character boundaries. P01 succeeds and P19's byte-only guard fails. Generic slice Index lacks a usable no-unwind clause even for `&x[..]`. |
| `/`, `%` | Nonzero divisor obligations. Signed MIN / -1 and MIN % -1 are also rejected; Rust panics for these even with release overflow checks off. |
| Integer `+`, `-`, `*` | Verus demands no overflow for executable machine integers. `x+1`, `x-1`, `x*2` with arbitrary u8 fail. `-C overflow-checks=off` **does not switch Verus's arithmetic model to wrapping**. No supported global wrapping mode was found in the pinned CLI/config/guide. Use explicit `wrapping_*` (or checked/saturating operations) and their specs, or prove every ordinary operation stays in range. |
| Wrapping arithmetic | `x.wrapping_add(1)` proves result = (x+1) mod 256 for u8. P01 rejects the explicit-wrapping guard that reaches an invalid index. The implicit `index+1` variant is also rejected, including with overflow checks off; no wrapping-based false acceptance was observed. |
| Unspecified calls | Direct call to an unannotated local external function is rejected as ignored/unavailable. Unsupported library calls produce a diagnostic requesting a specification, not an automatic proof. |
| Trusted external calls | `external_body` checks a signature and trusts its body; assume_specification trusts a library contract. A default-contract caller of a trusted always-panicking body verifies. Explicit no_unwind rejects that call if its contract may unwind. Assertions after an assumed contract prove only the assumption's consequences. |
| Unmarked code / Drop | A completely unmarked panic function succeeds with **0 verified**. A marked caller implicitly dropping a type whose Drop impl is unverified succeeds with **1 verified**, even with `--no-cheating`; its release runtime test panics. Explicit no_unwind catches the unverified destructor. |
| `dyn Trait` | Supported for tested user trait and Arc dispatch, with per-implementation checking. P15 disproves a blanket “dyn is unsupported” conclusion. Contracts must be object-compatible; the test suite contains restrictions on Self in dynamic contracts and some auto-trait forms. |
| `dyn Any` | Not registered in the bundled specifications used here. No built-in proof of the construction-to-downcast identity link was found; P06 stops before proving it. |
| Closures / iterators | Supported subset with requires/ensures on closures and prophetic iterator specifications. P16 succeeds; Copied and constructor-as-function syntax in P13 do not. Higher-order support is not an automatic proof of closure safety for all inputs. |
| `RefCell`, std `Mutex`, OnceLock, TLS | No usable supplied models for these retained APIs. There are separate permission cells, invariant locks, and state-machine examples; adopting those changes the programming/proof interfaces. |
| Atomics | Standard AtomicU64 new/load with Relaxed verifies, including no_unwind. Illegal Release load is rejected. Even an immediately preceding new(1) does not prove load==1 with standard atomic specs: they specify panic conditions, not value/state relations. For values use vstd atomics plus permissions/ghost invariants. |
| `Arc` / `Weak` | Arc new/clone/deref verifies. Weak and cyclic construction are outside the tested supplied coverage. A ghost snapshot of Arc must not be mistaken for a live executable owner. |

Source contracts: [core panics/indexing](/root/no-panic-tools/verus-src/source/vstd/std_specs/core.rs),
[Option](/root/no-panic-tools/verus-src/source/vstd/std_specs/option.rs),
[Result](/root/no-panic-tools/verus-src/source/vstd/std_specs/result.rs),
[slices/strings](/root/no-panic-tools/verus-src/source/vstd/std_specs/slice.rs),
[iterators](/root/no-panic-tools/verus-src/source/vstd/std_specs/iter.rs),
[atomics](/root/no-panic-tools/verus-src/source/vstd/std_specs/atomic.rs),
[dynamic-trait tests](/root/no-panic-tools/verus-src/source/rust_verify_test/tests/traits_dyn.rs).
These files are in the exact shallow checkout, not a newer online API reference.

**Default verification vs. no_unwind.** The guide explicitly says ordinary exec
functions may unwind by default. Built-in overflow, panic and indexing checks
still rule out many common causes. They do not make every library/trait/drop
contract a transitive no-panic contract. The destructor probe is accepted without
any user `assume` or `external_body`; the explicit-trust probe demonstrates a
second, intentional escape hatch. `--no-cheating` is useful but insufficient as
coverage/panic-freedom certification. No_unwind adds call/drop obligations, yet
requires systematic completion/auditing of library specifications. It is an
unwinding effect, not a general promise of termination or absence of arbitrary
abort operations. Kernel panic handlers and any custom panicking primitives
would also need appropriate contracts.

Assumptions inherited from the benchmark: no UB, allocation failure, or stack
overflow. No liveness/deadlock, scheduler fairness, or whole-kernel reachability
property is proved. Preconditions restrict internal helper callers; they are
established by the verified public clients, not assumed on arbitrary user input.

## Natural ghost encodings for structure and ambient context

These are executable **supplementary designs**, not replacements silently counted
as proofs of the primary source. All six good files verify. Their nine negative
variants fail: seven on proof obligations and two on borrow/move checking.
See [encoding results](logs/encodings.json).

| File / patterns | Encoding and intrusion |
|---|---|
| [Permission cells](encodings/p05_p10_permissions.rs), P05/P10 | Replace RefCell with `PCell` plus tracked `PointsTo`. A shared token proves initialized Some contents; a mutable token permits replacement. Token identity ties the permission to the cell; ghost lifetimes prohibit conflicting borrows. Reentrancy would need the same exclusive token, unavailable while a shared permission is borrowed. The example checks direct overlap, not the original callback implementation. P05 retains lookup/teardown behavior; P10's simplified replacement uses u64, not Arc<String>. Every accessing API must carry permission arguments (or hide them behind attribute `with`/`proof_with!` bridges). |
| [Typed payload](encodings/p06_typed_payload.rs), P06 | Enum replaces Any, with a verified checked projection, Arc and closure retained. Wrong type fails unwrap. Moderate-to-large design change; this is closed-world enumeration, not verification of arbitrary extensible type erasure. To retain Any, a trusted or verified TypeId/downcast bridge must connect construction identity to projection. |
| [Live owner](encodings/p07_live_owner.rs), P07 | An actual borrowed `&Arc<u64>` witnesses liveness; an abstract allocation identity relates it to a WeakHandle. Downgrade/upgrade/release bodies are explicitly trusted. Moving/dropping the owner before use causes a borrow-check error. This checks the child-owner case only. Self-weak needs additional construction-phase and allocation-identity invariants: during new_cyclic's closure no strong witness exists; after return it does. `&Dentry` alone does not encode that phase, and a ghost Arc value cannot keep it alive. |
| [Invariant lock](encodings/p08_p11_invariant_lock.rs), P08/P11 | `RwLockPredicate` expresses Some initialization or collection len<=64; vstd's lock implements it using `InvariantPredicate` and PointsTo. Publishing an initialized lock handle supplies a persistent fact to a callback. Same-lock reads retain bounds; split-lock mutation loses them. This replaces OnceLock/Mutex and has explicit acquire/release, not original RAII; initialization-once immutability or a global boot publication protocol is not proved by merely requiring Some. |
| [Context permission](encodings/p09_context_permission.rs), P09 | A permissioned current-task cell tracks both task existence and POSIX payload. Save/replace/restore are explicit, and root_inode takes the permission. Thread-local lookup and Drop restoration are replaced. A kernel integration must connect this capability to the actual running thread/CPU and thread entry boundaries; the standalone example does not prove nested RAII restoration or migration. |
| [Atomic-context permission](encodings/p20_explicit_context.rs), P20 | Cell permission carries preemption depth and IRQ flag. Lock/unlock contracts change depth; wait requires zero and enabled IRQs. Nested good path verifies; outer-held/IRQ-disabled variants fail. This exposes an ambient effect in the call graph. It does not constrain real TLS; the integration must establish thread confinement and pair every guard transition with the effect token, including callbacks/destructors. Explicit unlock is a substantial change from RAII and must not be presented as verification of Drop. |

No permission example introduces user `assume`; P07's three small bridges and
opaque handle are the exception and are labeled TRUST. Standard vstd primitives
still rely on their trusted/verified implementations. In particular, PCell does
not automatically destroy its contents; examples reclaim via `into_inner` where
appropriate. vstd RwLock requires explicit release, and does not prove deadlock
freedom. These differences matter for kernel integration.

Relevant reference implementations read in the pinned checkout:
[permission cell](/root/no-panic-tools/verus-src/source/vstd/cell/pcell.rs),
[invariant lock](/root/no-panic-tools/verus-src/source/vstd/rwlock.rs),
[ghost atomics](/root/no-panic-tools/verus-src/source/vstd/atomic_ghost.rs),
[RefCell state machine](/root/no-panic-tools/verus-src/examples/state_machines/tutorial/ref_cell.rs),
[reference-count state machine](/root/no-panic-tools/verus-src/examples/state_machines/tutorial/rc.rs),
[atomic lock example](/root/no-panic-tools/verus-src/examples/basic_lock2.rs).
The larger reference-count/RefCell examples are designs, not imported proofs of
std::sync::Weak or std::cell::RefCell.

## Explicit trust inventory

- **P04:** `u32::ilog2` has no panic for positive arguments. No value result assumed.
- **P17:** an opaque error type; usize/u32 native-byte conversion is total;
  slice-to-array `TryFrom` returns Ok exactly for length N (T: Copy). Numeric
  array contents are not needed. Word size is fixed to the actual 64-bit target.
- **P18:** Duration total-nanosecond model; from_secs/new normalization; checked_sub
  success/value; bounded addition, ordered subtraction and comparison. Three
  `external_body` wrappers execute the real operators. Their English no-panic
  assumptions are stronger than a bare ordinary-return ensures clause; they
  have not been discharged by verifying std's implementation.
- **Supplement P07:** opaque WeakHandle, abstract owner identity, and trusted
  downgrade/upgrade/release semantics for Arc<u64>; requires a real borrowed owner.
- **All files:** bundled vstd/std specifications, Verus/Rust/SMT correctness and
  the benchmark's resource/UB assumptions. `needs-trusted` counts only additional
  user trust, not this shared foundation.

No complete good module is hidden behind external_body, and no assume(false) or
admit is used to manufacture a positive result. The intentional trusted-panic
**probe** is isolated from the benchmarks and explicitly demonstrates the risk.

## Fitness for verifying 140 KLoC of existing idiomatic kernel Rust for panic-freedom

**Useful for verified components and redesigned interfaces; not a drop-in
whole-kernel panic-freedom checker for the existing codebase.** Attribute syntax
is valuable: every primary file still builds as ordinary Rust, P01's executable
body is unchanged, and even P02/P14 keep their executable text while adding ghost
reasoning. But Rust compilation compatibility is not preservation of a verification
interface, nor proof of all Rust features. Nine of twenty kept API patterns still
cannot be checked with the supplied library coverage.

Annotation burden is modest for local guards and much higher for distributed
facts. Constructor postconditions, helper preconditions, loop invariants, closure
contracts and quantifier instantiations are explicit. P16 illustrates the cost of
a short iterator expression: library specs exist but do not infer the witness or
closure contract automatically. Stateful code needs stable type/lock invariants,
identity and ownership facts, scheduler capabilities, and effects routed through
callbacks and RAII. Attributes can erase tracked parameters for the plain build;
they cannot discover or validate an ambient invariant by themselves.

Required work before a credible whole-kernel claim:

1. Establish coverage of **every reachable executable function and destructor**,
   including trait dispatch, generated code and unsafe OSTD boundaries. Count
   verified functions; reject empty/ignored verification. No-cheating alone is
   not sufficient, as the destructor experiment shows.
2. Adopt a transitive panic/unwind discipline and audit/complete library contracts,
   including no-unwind effects and kernel panic primitives. A large trusted shim
   layer reduces what is actually proved; its soundness needs separate evidence.
3. Specify or replace uncovered TLS, RefCell, Weak/cyclic ownership, locking,
   formatting and time APIs. Bridge ghost permissions to actual OS state; preserve
   thread confinement, initialization phase, identity and ownership, not just
   surrogate integers in a model. OSTD is a natural boundary for verified/trusted
   permission-aware primitives, but its correctness is still an obligation.
4. Decide arithmetic policy explicitly: ordinary +/−/* must be proved nonoverflowing,
   or rewritten to wrapping operations with modular specs where wrapping is intended.
   Compiler release flags do not solve this modeling mismatch.
5. Maintain proofs alongside API/implementation evolution. Trait extensions,
   closure contracts, loop mutation facts and visibility/lifetime details were
   real friction even in these small models.

The eleven successful primary proofs also pass with SMT seeds 7 and 42; no seed
failure was observed. Default good invocations take roughly 0.9–1.9 seconds here,
including startup; seed runs are recorded individually. This is only a tiny
stability smoke test, partly run alongside the harness, not a prediction of
140 KLoC runtime, solver-resource needs, or maintenance cost. Front-end failures
are fast and must not be counted as successful scalability results.

The achievable near-term claim is panic-freedom of a specified, covered subset
under an audited library/OS contract boundary. This experiment does not establish
that the Asterinas kernel, or all twenty original models, never panic.
