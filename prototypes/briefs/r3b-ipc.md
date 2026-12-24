# Round 3, second pass: finish System V IPC under the explicit trust ledger

You are continuing the work of a previous agent session. Read these first:

- the original task and its acceptance criteria A1–A8: `/root/no-panic-tools/briefs/r3-ipc.md`
  (they apply unchanged, including the honesty rules and the environment rules);
- the previous session's report: `/root/Workspace/asterinas-no-panic/no-panic/prototypes/complete-ipc/REPORT.md`,
  its residual list `logs/FINAL-residuals.md`, `logs/FINAL-owned.json`, and `trust-ledger.json`.

The previous session did the hard part — the queue-index/semaphore-count relation is now
proved by refinements — and then stopped with a long tail: 97 diagnostics with primary
span in the module (174 counting generated code owned by it). It wrote: "I did not
establish that A1 is impossible; it remains unfinished." **Your job is to finish the long
tail and reach A1 (zero), then do A7 (negative controls on the clean module).**

Continue in the same clone `/root/no-panic-tools/aster-exp8` and the same target directory
`/root/no-panic-tools/target-flux8`; continue the same output directory (rename the
existing `REPORT.md` to `REPORT-pass1.md` and write a new `REPORT.md` covering the whole
of round 3; keep extending `trust-ledger.json`).

This is breadth work. Do not stop while there are residual diagnostics that a cited
contract, a small refactoring, or a recorded exclusion of the permitted kinds below can
close. Work in a loop: group the residuals by callee/cause, take the largest group, close
it, re-run filtered, repeat; run the unfiltered whole-crate check when the filtered count
reaches zero, and at least every hour otherwise. Expect many iterations.

Guidance for the residual groups the previous session listed:

1. **Generated atomic wrappers** (`define_atomic_version_of_integer_like_type!` from
   `kernel/libs/atomic-integer-wrapper`). The generated bodies are owned by the module, so
   they must check. Options, in order of preference: (a) give the generated methods
   contracts with the real ordering preconditions (tier 2 `LIB` contracts on the
   underlying `core` atomics: `load` forbids `Release`/`AcqRel`, `store` forbids
   `Acquire`/`AcqRel`, `compare_exchange` failure ordering rules) and propagate them as
   preconditions of the generated methods, proving them at the kernel's call sites, which
   pass constants; (b) change the macro in the clone so that it does not generate methods
   the type does not use, or so that the generated callback-taking methods carry
   `no_panic_if(F::no_panic())` (category `GEN`). For the `try_from` conversions on load:
   the stored value was produced by `into()` of a valid value; if you cannot prove that
   round trip, isolate it as one `INV` entry per wrapper type ("the atomic only ever holds
   values produced from a valid T") — that is an honest, countable assumption.
2. **Derive-generated `Debug`**: `Formatter::debug_struct_fields_finish`,
   `debug_tuple_field*_finish`, `debug_c_like_enum_write_str` and friends. Read their
   bodies in the pinned `core` source. Where the only panic conditions are (i) the sink /
   field `fmt` implementations (category `FMT`) and (ii) conditions on arguments that the
   derive macro always satisfies (e.g. `names.len() == values.len()`), write the contract
   with that precondition (tier 2) if Flux can check it at the generated call, otherwise
   record a `FMT` contract with `condition_not_modelled` stating exactly the derive
   guarantee relied upon, citing the line. Do not claim more than the source shows.
3. **zerocopy / `Pod`-derive generated bodies with raw-pointer dereferences**: these bodies
   are `unsafe` code emitted by a derive macro of a TCB crate; in the design they belong to
   the trusted set of the crate that provides the macro. You may exclude exactly those
   bodies (`flux::trusted` or `ignore` on the generated item, or via the macro in the
   clone), recording each excluded body in the ledger under a new category `DERIVE` with
   the macro name and the reason. Count them. Do not use this for hand-written code.
4. **ID allocator** (`ostd/libs/id-alloc`): it is a separate crate. Give `IdAlloc` an
   indexed model (capacity; optionally "id is allocated") as tier 2/3 `LIB` contracts
   from its source. `alloc()` returns `Option<usize{v < capacity}>`; `alloc_specific(id)`
   requires `id < capacity`; apply the previous session's capacity-check fix proposal in
   `IpcIds::insert_at` so that the requirement is proved. For `free(id)`: its only panic
   conditions are the index bound and a `debug_assert!`. Releases are built without debug
   assertions, but this verification run has them enabled; if you cannot prove
   `is_allocated(id)`, record ONE `INV` entry stating it. `with_capacity(n)` then
   `alloc_specific(0).unwrap()` needs `n > 0` and the post-state of a fresh allocator.
5. **Locks, wait queues, wakers, `Once`**: category `CTX` where the open condition is
   "caller may block here" / "initialised"; category `OSTD` (with citation) where the
   function is plainly total. For `Once::call_once`, a `GEN` bound on the closure.
6. **BTreeMap, comparison, conversion, `?`-residual effects, bitflags generic methods**:
   `LIB` contracts where the body shows no panic path beyond allocation; `GEN` bounds for
   `Ord`/`From`/`Clone` implementations of *kernel* types that are themselves checked in
   this crate (state the bound: "the `Ord` impl of K does not panic").
7. **VM I/O (`VmReader`/`VmWriter`, `read_val`/`write_val`)**: tier 2 `OSTD` contracts with
   the real length preconditions; prove them at call sites.

If, after sustained effort, something still cannot be closed, isolate it per rule A5 and
keep going with the rest: the deliverable is a module with zero open diagnostics and a
complete, honest ledger — every remaining doubt must be a ledger entry, not a diagnostic
and not an omission. Then run A7 on the clean module. Report the totals: ledger entries by
category and tier, `INV` count, `DERIVE` exclusions, annotation lines, executable lines
changed, fix proposals, number of Flux runs, wall time.
