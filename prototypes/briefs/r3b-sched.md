# Round 3, second pass: close the scheduler under the project's stated assumptions

You are continuing the work of a previous agent session. Read these first:

- the original task and its acceptance criteria A1–A8: `/root/no-panic-tools/briefs/r3-sched.md`
  (they apply unchanged, including the honesty rules and the environment rules);
- the previous session's report:
  `/root/Workspace/asterinas-no-panic/no-panic/prototypes/complete-sched/REPORT.md`,
  with `logs/residual-diagnostics.md`, `open-obligations.json` and `trust-ledger.json`.

The previous session brought the scheduler from 152 open diagnostics to 8, at six source
sites, and stopped. All six sites fall under two assumptions that the *project* makes and
that the first pass was not told about. Apply them explicitly and visibly, then finish.

Continue in the same clone `/root/no-panic-tools/aster-exp7` and target directory
`/root/no-panic-tools/target-flux7`, and the same output directory (rename the existing
`REPORT.md` to `REPORT-pass1.md`; write a new `REPORT.md` covering the whole of round 3;
keep extending `trust-ledger.json`). Another agent is running full Flux runs on another
clone: check `free -g` (need 9 GiB available) before each full run.

## Project assumption P1: release configuration

The theorem is about the release image, in which `debug_assertions` is off: `debug_assert!`
and code under `cfg(debug_assertions)` are not in the image. The verification runs so far
used a profile with debug assertions ON, which is why four `debug_assert!` sites
(`sched_class/idle.rs`, `stop.rs`, `mod.rs` ×2) are reported.

Make the verification run see the release configuration for this aspect: e.g. set
`debug-assertions = false` for the profile `cargo flux` uses (it derives from `dev`; try
`[profile.dev] debug-assertions = false` in the clone's workspace `Cargo.toml`, or an
equivalent mechanism — find one that works and document it). Do NOT change
`check-overflow = "lazy"`; do not enable optimisations that would change what Flux sees.
Validate the mechanism with two probes in a scheduler function, one at a time:
`debug_assert!(false)` must now produce NO diagnostic, and `assert!(false)` must still be
rejected. Record this as ledger category `CFG` (one record: what was changed, why it
matches the release image, and the probe evidence). Note in the report any other effect
the configuration change has on the crate-wide diagnostic count.

## Project assumption P2: abundant memory (A3), stated precisely

The project assumes abundant memory. Precisely: allocation failure
(`handle_alloc_error`) and the capacity-overflow checks of *amortised growth* — `push`,
`push_back`, `insert` and similar operations that grow a collection by one element — are
assumed not to fire, because they can fire only when the collection already occupies more
than `isize::MAX / 2` bytes. *Explicit size requests* (`with_capacity(n)`, `reserve(n)`,
`vec![x; n]`, `resize`) are NOT covered: their capacity conditions remain real obligations.

The first pass (correctly, given what it knew) gave `BinaryHeap::push` and
`VecDeque::push_back` a capacity precondition, which leaves `fair.rs:274` and
`real_time.rs:128` open. Replace the amortised-growth preconditions by contracts that are
unconditional *under A3*, and record each in the ledger under category `A3` with
`condition_not_modelled` = the exact capacity condition being assumed away, citing the
source lines of the growth path. Keep explicit-size-request contracts conditional.

## Then

1. Run the unfiltered whole-crate check. Target: **zero** scheduler-owned diagnostics
   (both counting methods of the first pass). If anything else appears, deal with it under
   the original rules (prove, or isolate as `INV`, never hide).
2. With the module clean, run **A7**: at least 8 seeded defects (one at a time, restored
   afterwards; include: priority off by one against the 100-entry array, weight table
   index, CPU index bound, removed validation, `checked` → `unwrap`, a zero divisor, a
   weakened field invariant, a wrong atomic store range) — each must produce a diagnostic
   in the otherwise clean module; and at least 5 `assert!(false)` probes in different
   functions. Filtered runs are fine for the mutants; say so.
3. **Shrink the two crash exclusions** if you can: `ClassScheduler::mut_local_rq_with` and
   `local_rq_with` are excluded because Flux crashes on their `&mut dyn FnMut` parameter.
   Try moving their logic into checked private helpers so that each excluded body is a
   trivial forwarding call (the callback invocation itself). Report what remains unchecked,
   in lines.
4. **Make the ledger usable**: the first pass inventoried 639 records, 517 of them
   inherited and not freshly audited. Determine which records the scheduler result actually
   *depends on* — the callees of scheduler-owned bodies that resolve to a function with an
   extern contract (you can obtain the callee set from the no-contract baseline diagnostics
   in `/root/Workspace/asterinas-no-panic/no-panic/prototypes/verified-sched/logs/` and
   `/root/Workspace/asterinas-no-panic/no-panic/prototypes/flux-census/`, which name each
   may-panic callee, or from a MIR/THIR dump of the scheduler bodies). Write
   `ledger-scheduler.json`: only the records the scheduler depends on, each marked
   `source_reviewed: true/false`. Source-review as many of the unreviewed ones as you can,
   starting with the most used; report the final counts by category (`LIB`, `OSTD`, `CTX`,
   `FMT`, `GEN`, `A3`, `CFG`, `INV`, exclusions) and tier, and how many remain unreviewed.
5. Write the final `REPORT.md`: result against A1–A8 first; then a table "what the
   scheduler's panic freedom rests on" (ledger categories with counts and one-line
   meaning); the three fix proposals of the first pass (keep them, with their evidence);
   total cost of round 3 (annotation lines by kind, executable lines changed, Flux runs,
   wall time).

Be exact about what is established: "zero diagnostics under the listed assumptions and
exclusions" is the claim, not "the scheduler cannot panic".
