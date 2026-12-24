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
  The experiment clone with those exclusions applied is `/root/no-panic-tools/aster-exp`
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
