# Task P10: verify the Asterinas System V IPC module panic-free, in place

## Shared context (read carefully)

We are prototyping *formal proof of panic freedom* for the Asterinas kernel (safe Rust on top of the
OSTD framework) with **Flux** (liquid refinement types for Rust, a rustc plugin) in **whole-crate
no-panic mode**. Assumptions of the project: no UB, abundant memory (allocation failure is out of
scope), no stack overflow, release build (arithmetic wraps; hence `check-overflow = "lazy"`).

Earlier experiments in this project (all artefacts are on this machine; read them before starting):

* `/root/Workspace/asterinas-no-panic/no-panic/prototypes/flux-census/` — whole-crate Flux run on
  `aster-core` (the crate at `kernel/core`): `results/REPORT.md`, `results/census.json` (every
  diagnostic with file/line/kind/callee), `results/callee-contracts.json` (audit of the most frequent
  external callees: never panics / conditional / unknown, with source citations), `exclusions.md|json`
  (items that had to be marked `#[flux::trusted]`/`#[flux::ignore]` because Flux crashes or times out
  on them), `scripts/`, `repros/`, `soundness-probes/RESULTS.md`.
  The experiment clone with those exclusions applied is `/root/no-panic-tools/aster-seed`
  (**do not modify it**; copy it).
* `/root/Workspace/asterinas-no-panic/no-panic/prototypes/verified-modules/` — first attempt at
  verifying real modules in place: `REPORT.md` (lessons: missing library contracts, Flux crashes,
  include-filter pitfalls), `specs/` (a **no_std port of Flux's `flux-core` and `flux-alloc` spec
  crates** usable as path dependencies for the bare-metal target, plus `stoic-core-specs` and
  `stoic-ostd-specs` with additional extern specs), `patches/`, `scripts/`.
* `/root/Workspace/asterinas-no-panic/no-panic/prototypes/patterns/flux/RESULTS.md` — Flux idioms
  that worked / did not work on 20 kernel panic patterns.
* Flux source at the installed revision: `/root/no-panic-tools/flux-src` (docs in `book/src`,
  specs in `lib/`, tests in `tests/tests/{pos,neg}` — grep them for syntax examples such as
  `no_panic`, `no_panic_if`, `extern_spec`, `refined_by`, `invariant`, `assoc`, `trusted`).

### How to run Flux on the kernel

Flux: `flux 94a2273 (2026-12-17)`, toolchain `nightly-2026-11-23` (already has `rust-src` and the
`x86_64-unknown-none` target). The kernel's own toolchain is `nightly-2026-11-16`.
A crate is checked only if its `Cargo.toml` has
`[package.metadata.flux] enabled = true, no-panic = true, check-overflow = "lazy"`
(already present in the experiment clone for `aster-core`).

```bash
cd <your-clone>/kernel
export CARGO_TARGET_DIR=<your-target-dir> VDSO_LIBRARY_DIR=/root/linux_vdso CARGO_NET_OFFLINE=true
export CARGO_UNSTABLE_BUILD_STD=core,alloc,compiler_builtins CARGO_UNSTABLE_BUILD_STD_FEATURES=compiler-builtins-mem
export RUSTFLAGS="--check-cfg cfg(ktest) -C no-redzone=y -C relocation-model=static -C target-feature=+ermsb"
FLUXFLAGS="-Fcatch-bugs -Fsummary -Ftimings -Ffixpoint-timeout=20" \
  cargo flux check -p aster-core --target x86_64-unknown-none --message-format short > LOG 2>&1
```

A full run of `aster-core` takes **6–7 minutes and ~7 GiB of RAM**. Therefore:

* iterate with a filter (`FLUXFLAGS` `-Finclude=<pattern>` or `--only-check def:<name>` /
  `-Fonly-check=...`; see `flux-src/book/src/reference/config.md` and how the earlier experiments
  used them) and do a **full unfiltered run only to confirm** (at most ~6 full runs in total);
* before each full run check `free -g`: start it only if at least 9 GiB are available, otherwise
  wait (other agents are running full runs too);
* never run two full runs of your own concurrently.

Include filters implicitly *trust* excluded bodies — a filtered run is never evidence; only the
final unfiltered whole-crate run counts.

### Ground rules

* The main worktree `/root/Workspace/asterinas-no-panic` is **read-only**, except for your own
  output directory (given below). Work in your own copy of the experiment clone.
* The kernel must still compile with the ordinary toolchain after your changes
  (`cargo check -p aster-core --target x86_64-unknown-none -Zbuild-std=core,alloc,compiler_builtins
  -Zbuild-std-features=compiler-builtins-mem` with `nightly-2026-11-16`, same env vars as above but
  without Flux). Flux attributes must be inert there (use `#[cfg_attr(flux, ...)]` or the
  `flux_rs`/`flux_attrs` proc-macro crate the way the earlier experiments did).
* **Honesty over green results.** Never mark a kernel function `trusted`/`ignore` to hide an
  obligation. The only acceptable kernel-side exclusions are items on which Flux itself crashes or
  times out; list each with the error. Never write an extern contract you do not believe:
  every extern spec needs a one-line source citation (file:line in OSTD, or the std source path) and
  must state its real panic condition (`no_panic_if(...)`/precondition) when there is one.
  A contract that is "never panics assuming abundant memory" is fine (allocation failure is out of
  scope) — say so in the citation.
* Refactoring kernel code is allowed when it is behaviour-preserving, small, and idiomatic
  (bind a deref once, replace an iterator chain by a loop, hoist a check, use an existing typed
  accessor). Count refactored lines. Changes that alter behaviour (returning an error instead of
  panicking) are **not** to be applied silently: put them in a separate `proposals/` patch and
  report them as findings.
* If you conclude that a site can really panic, that is a valuable result: describe the witness.
* Disk: keep your target dir < 4 GB; stop if `df -h /` shows < 8 GB free. No system packages, no
  network.
* Do not commit to git in the main worktree. (Commits inside your private clone are fine.)


## Your goal

Drive **every function in `kernel/core/src/ipc/`** (8 files, ~1,280 lines: System V IPC — keys,
permissions, the semaphore-set table, `semop`/`semctl`/`semget` logic with pending-operation
queues; state lives in lock-protected maps and vectors, operations block and are woken) to
**zero Flux diagnostics in an unfiltered whole-crate no-panic run of `aster-core`**, and measure
what that took. This is a "lock-protected collections and blocking" test of the approach.
Also cover the system-call entry points that drive it: `kernel/core/src/syscall/semget.rs`,
`semop.rs`, `semctl.rs` (if they exist under these names; otherwise the files implementing these
syscalls) — entry points take arbitrary user values and must not rely on refined preconditions.

Baseline (from `flux-census/results/census.json`, filter `file` containing `/ipc/`): 191
diagnostics — 1 unproved compiler check, 44 calls to conditionally panicking functions, 50 calls to
never-panicking functions without contract, 79 calls to unknown external functions, 17 indirect
calls. The slowest body of the crate after the syscall dispatcher includes
`ipc::semaphore::system_v::sem::sem_op` (~6 s).

Setup: `cp -a /root/no-panic-tools/aster-seed /root/no-panic-tools/aster-exp6`; target dir
`/root/no-panic-tools/target-flux6`; output dir
`/root/Workspace/asterinas-no-panic/no-panic/prototypes/verified-ipc/`.
Wire in the spec crates from `verified-modules/specs/` (copy them into your output dir under
`specs/`; extend them there).

## Method

Work through the diagnostics by root cause, in this order of preference:

1. missing contract for an external callee → add an extern spec (with citation) to your `specs/`;
2. a fact about a value → refine a signature, a struct field, or add a type invariant
   (e.g. semaphore index below the set's length, non-empty semaphore sets, ids present in a table).
   Prefer invariants on types over preconditions; where the code looks up an id that another thread
   may have removed, the honest fix is to handle `None` — report such sites;
3. an invariant of lock-protected or atomic state → refine the content type;
4. small behaviour-preserving, idiomatic refactor (count the lines);
5. a context fact (e.g. "current task exists", "called with preemption disabled", once-initialised
   global is initialised) → do **not** fake it with a value refinement; put a `no_panic` (or suitably
   conditional) contract on the *one* accessor that embodies the fact, tag it in a comment
   `// CTX-ASSUMPTION: <fact>`, and list all of these in the report — they are what a separate
   context-effect analysis must discharge;
6. a site that can really panic → do not hide it; report it with a witness, and put a proposed
   fix in `proposals/`.

For each Flux-crash exclusion already present in this module (see `flux-census/results/exclusions.json`),
try to find a formulation of the code or a workaround that lets Flux check the body; if impossible,
keep the exclusion and report it.

Classify every discharged diagnostic by justification class:
J1 local control flow; J2 caller precondition; J3 callee postcondition/contract; J4 type invariant;
J5 invariant of shared (lock/atomic) state; J6 execution context; J7 object-graph structure
(dynamic type, Weak liveness, membership); J8 external data; J9 none (real panic).

## Evidence required

* Final **unfiltered** whole-crate run: number of diagnostics whose location is under
  `kernel/core/src/ipc/` (and the sem* syscall files) (target: 0), list of any remaining ones with reasons; total bodies in
  the module and how many are checked (not trusted/ignored).
* Ordinary `cargo check` passes with `nightly-2026-11-16`.
* **Seeded bugs** (at least 6, each applied alone, each a realistic mistake that makes a panic
  reachable: off-by-one in a semaphore index check, removing the validation of `nsems`/`sem_num` from user
  space, breaking an invariant in a mutator, `unwrap` on a table lookup that can fail, ...): each must
  be rejected by Flux with a diagnostic at or near the seeded site. Report a table.
* **Vacuity check**: show that your invariants are not inconsistent (e.g. a function that
  constructs each refined type verifies; or a test function asserting `false` after assuming the
  invariant is rejected).
* Annotation cost: lines of Flux attributes by kind (signatures, field refinements, invariants,
  trait-level), refactored Rust lines (+/−), new extern specs (count by crate, each with citation),
  CTX-ASSUMPTIONs, trusted/ignored kernel items (target: only Flux-crash exclusions).
* Wall time of the final run and of a filtered run for this module alone.

## Deliverables (in the output dir)

`specs/`, `patches/ipc.patch` (git diff of kernel sources against `aster-seed`'s state, i.e. only
your changes), `proposals/` (behaviour-changing fixes, if any), `seeded-bugs/` (one patch per
mutation + the Flux output), `logs/` (final run summaries; gzip anything large; keep < 20 MB), and
`REPORT.md`: result summary; table "diagnostic → root cause → technique → class" aggregated by
root cause; the annotated invariants explained in plain words for a kernel developer; the evidence
tables above; Flux limitations encountered (with minimal repros if cheap); an honest list of what
is assumed (extern contracts, CTX-ASSUMPTIONs, exclusions).

Final message: ≤ 40 lines: residual diagnostics in the module, annotation cost, assumptions,
seeded-bug results, real panics found.
