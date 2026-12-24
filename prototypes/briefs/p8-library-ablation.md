# Task P8: contract-library ablation on the whole core kernel + a prototype obligation ledger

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

Quantify, on the *entire* `aster-core` crate (`kernel/core`, ~140 KLoC, ~21,000 checked bodies), how far
**a contract library alone — with zero annotations in kernel code — takes the proof**, and produce
the first machine-readable **panic obligation ledger** of the core kernel.

Baseline (already measured, see `flux-census/results/REPORT.md`): with no contracts,
~66% of bodies get zero diagnostics; of ~21,600 diagnostics, ~1/3 are calls to external functions
that never panic but lack a contract, ~1/3 calls to functions the verifier knows nothing about,
~1/5 calls to conditionally panicking functions (`unwrap` & co.), the rest dyn/indirect calls,
explicit panics, unproved bounds/division checks, and Flux internal errors.

Setup: `cp -a /root/no-panic-tools/aster-seed /root/no-panic-tools/aster-exp4`; target dir
`/root/no-panic-tools/target-flux4`; output dir
`/root/Workspace/asterinas-no-panic/no-panic/prototypes/contract-ablation/`.

## Steps

1. **Wire the spec crates into `aster-core`** (start from
   `verified-modules/specs/` and its wiring patches; copy the spec crates into your output dir under
   `specs/` and make `kernel/core` depend on them under `cfg(flux)`), so that `Option::unwrap`,
   slices, `Vec`, etc. have their refined signatures. Record run **S1** (full run): bodies with zero
   diagnostics, histogram of diagnostic kinds (reuse / adapt `flux-census/census.py` and its
   classification so numbers are comparable with the baseline).
   Note: richer specs can *add* diagnostics (bounds obligations that were invisible before) — report
   that effect explicitly.

2. **Grow the library in tiers**, re-measuring after each (full run each; label S2, S3, ...):
   * **T-total**: `#[no_panic]` contracts for the external callees audited as *never panicking*
     (`callee-contracts.json`, class `callee-total`: OSTD logging level checks, guard
     `Deref`/`DerefMut`, `Arc::clone`, lock constructors, primitive comparisons, slice iterators, ...).
     Extend the audit to the most frequent not-yet-audited callees as far as time allows (read their
     source; cite it).
   * **T-effect**: effect-polymorphic contracts for higher-order/library functions whose only panic
     source is a caller-supplied closure or trait impl (`Option::map`, `ok_or_else`, `map_err`,
     `and_then`, `Result::map`, iterator adaptors, `?`/`from_residual`, `Into::into`, `PartialEq`, ...)
     using `no_panic_if(F::no_panic())`-style contracts where Flux supports them. Formatting
     (`core::fmt` builders, `write_fmt`, derived `Debug`) deserves a careful, honest treatment:
     state what would be needed and what you could express.
   * **T-cond**: conditional contracts (`no_panic_if(cond)` + refined signatures) for the frequent
     conditionally panicking callees not yet covered (slice/Vec indexing family, `split_at`,
     `copy_from_slice`, atomics with valid orderings, `align_up/down`, `Duration` arithmetic, OSTD
     `VmReader/VmWriter` operations, `Mutex::lock`/`RwMutex` (context condition: document as
     "requires non-atomic context", mark as ctx-assumption), `Task::current`, ...).
   * Separately try **`-Zalways-encode-mir`** for dependencies (so Flux's own panic-effect inference
     can see the bodies of `core`/`alloc`/`ostd`/third-party functions and infer "will not panic"
     without any contract) — the census agent may already have measured this; check
     `flux-census/results/` first and reuse its result instead of repeating it. Report how many
     `callee-total` diagnostics inference alone removes: this tells us how much of the library must be
     written by hand at all.

3. **Report the curve**: for each stage, #contracts in the library (by tier and by crate), bodies
   with zero diagnostics (count and %), diagnostics by kind, and — most important — the **residual
   after the last stage**, i.e. the diagnostics that are real kernel obligations:
   by kind (unproved bounds/div assert; `unwrap`/`expect` precondition; explicit panic; conditional
   library precondition; indirect; context), by top-level module, and the top 40 files.
   Compare the residual count with the binary-level census
   (`no-panic/prototypes/panic-audit/results/summary.json`: 4,960 panic call sites inside
   `aster_core` functions, 706 with innermost source in aster-core) and with the source-level
   estimate (~1,300 sites) and discuss the differences.

4. **Ledger prototype**: write `ledger.py` that turns a Flux run (its diagnostics + `-Fsummary`
   output + the body list from the census tooling) into `results/ledger.jsonl.gz` with one record
   per (function, source location, sink kind): `id` (stable: def path + kind + ordinal, no line
   numbers), `function`, `span`, `sink` (S1 compiler check / S2 explicit panic / S3 library
   precondition / S4 OSTD or third-party / S5 indirect / S6 implicit), `condition` (the unproved
   condition or callee as far as Flux reports it), `status` (`open`), plus a per-body record with
   status `clean` for bodies with zero diagnostics. Also emit `results/ledger-summary.md`
   (per module: bodies, clean bodies, open obligations by sink class) and a `baseline.txt` of open
   ids, and a `ratchet.py` that compares two ledgers and fails on new open ids — demonstrate it by
   diffing two of your stages.

5. **Trust ledger prototype**: `trust_ledger.py` that extracts every extern spec in your `specs/`
   crates and every `trusted`/`ignore` in the kernel clone into `results/trust-ledger.md` (kind,
   item, contract, citation), with totals. This shows what the theorem would currently assume.

## Deliverables (in the output dir)

`specs/` (the grown library), `patches/aster-core-wiring.patch` (git diff of your clone against
`aster-seed`'s state), `ledger.py`, `ratchet.py`, `trust_ledger.py`, `results/` (per-stage logs
summarised to JSON — gzip big files, keep the directory < 30 MB), and `REPORT.md` with: the curve
table, the residual analysis, library statistics (how many contracts per tier/crate; how many
callees cover 50/80/90% of call diagnostics), Flux problems hit (with minimal repros where cheap),
and a frank assessment: what fraction of the remaining diagnostics is (a) real kernel obligations,
(b) still-missing contracts, (c) tool limitations.

Final message: ≤ 40 lines with the curve and the headline residual numbers.
