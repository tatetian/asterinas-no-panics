# Task: run Flux (no-panic mode) over the whole Asterinas core kernel and produce the obligation census

Context: research prototype for *formally proving that the Asterinas kernel never panics*.
We build on Flux (refinement types for Rust, https://github.com/flux-rs/flux), which has a
whole-crate `no-panic` mode: every function must be proved unable to reach a panic; calls to
functions that may panic are errors unless the path is infeasible or the callee has a
`#[no_panic]` / `#[no_panic_if(cond)]` contract; compiler-inserted asserts (bounds checks, division
by zero) must be proved by refinement typing. We use `check-overflow = "lazy"` because the kernel is
built in release mode where integer overflow wraps silently (so the verifier must not assume
`a + 1 > a`).

Goal of this task: get `cargo flux check -p aster-core` to **run to completion on the whole crate**
(`kernel/core`, ~140 KLoC, 767 files) *without adding any proof annotations*, and turn its output
into a quantitative census: how many functions are already proved panic-free with zero annotations,
and what the remaining errors ("open obligations") are made of.

## Environment

* Flux is installed: `cargo flux`, `flux` (sysroot `~/.flux/sysroot`, toolchain `nightly-2026-11-23`).
  Flux sources + book + tests (same version) are at `/root/no-panic-tools/flux-src`
  (read `book/src/guide/specifications.md`, `book/src/reference/*.md`, `crates/flux-opt/src/*.rs`,
  `tests/tests/**/no_panic*.rs`, `lib/flux-core`, `lib/flux-alloc`).
* **Experiment clone you may freely modify**: `/root/no-panic-tools/aster-exp` (a git clone of the
  kernel repo). Never modify `/root/Workspace/asterinas-no-panic` except for writing your outputs to
  `/root/Workspace/asterinas-no-panic/no-panic/prototypes/flux-census/`.
* The crate is already Flux-enabled in the clone (`kernel/core/Cargo.toml` has
  `[package.metadata.flux] enabled = true, no-panic = true, check-overflow = "lazy"`), and
  `kernel/core/src/lib.rs` has `#![cfg_attr(not(flux), feature(custom_inner_attributes))]`.
* Command that works (≈50 s for the part it reaches):

```bash
cd /root/no-panic-tools/aster-exp/kernel
export CARGO_TARGET_DIR=/root/no-panic-tools/target-flux \
       CARGO_UNSTABLE_BUILD_STD=core,alloc,compiler_builtins \
       CARGO_UNSTABLE_BUILD_STD_FEATURES=compiler-builtins-mem \
       VDSO_LIBRARY_DIR=/root/linux_vdso CARGO_NET_OFFLINE=true
export RUSTFLAGS="--check-cfg cfg(ktest) -C no-redzone=y -C relocation-model=static -C target-feature=+ermsb"
FLUXFLAGS="-Fcatch-bugs -Fsummary -Ftimings -Ffixpoint-timeout=20 -Fdump-dep-graph -Flog-dir=/root/no-panic-tools/logs/core-flux-log" \
  cargo flux check -p aster-core --target x86_64-unknown-none --message-format short \
  > /root/no-panic-tools/logs/core-nopanic.log 2>&1
```

  Note: cargo does not re-check when only FLUXFLAGS change; `touch kernel/core/src/lib.rs` to force.
  A previous log is at `/root/no-panic-tools/logs/core-nopanic.log`.

## Known state / what blocks completion

* The run currently dies with a hard panic inside Flux
  (`ena .. snapshot_vec.rs:199 index out of bounds`, while checking
  `aster_core::events::epoll::file::{impl#0}::control`, `kernel/core/src/events/epoll/file.rs:66`),
  after having processed only `arch`, `context`, `device`, `events`.
* There are "internal flux error" diagnostics (`flux-refineck/src/checker.rs:1739:17`,
  `flux-desugar/src/lib.rs:107:24`, e.g. on `fn echo_callback(&self) -> impl FnMut(&[u8]) + '_;`
  in `kernel/core/src/device/tty/driver.rs:42`), and one solver timeout
  (`kernel/core/src/arch/x86/cpu.rs:495` `fill_feature_info`, a 300-line function).
* Many errors are "call to ostd::... may panic: MightPanic(NoMIRAvailable)" because OSTD and other
  dependency crates are not analysed by Flux and their MIR is not encoded.

## What to do

1. **Make the run complete.** For every item that crashes Flux (hard panic, internal error) or times
   out, add the *narrowest possible* exclusion in the clone (`#[cfg_attr(flux, flux::ignore)]` or
   `flux::trusted` on that function/impl/trait item; you will need to find out which attribute
   spelling works under `cargo flux` without adding a dependency — check how the driver registers the
   `flux` tool; if needed add `flux-rs` from `/root/no-panic-tools/flux-src/lib/flux-rs` as a path
   dependency). Keep a precise table of every exclusion: file:line, item, Flux error/crash, and the
   Rust feature that triggers it (e.g. "return-position `impl Trait` in trait", "closure capturing
   ...", "`dyn Fn` call"). Reduce 3–5 of the most common crash causes to tiny standalone
   reproducers (`flux --crate-type=lib -Fno-panic repro.rs`) and save them.
   Iterate until the whole crate is processed. Record the wall-clock time of the final full run and
   peak memory if easy (`/usr/bin/time -v`).
2. **Improve inter-crate precision without writing proofs** (each as a separate, measured step,
   so we can report the effect of each):
   a. add `-Zalways-encode-mir` to RUSTFLAGS so that MIR of all functions in `core`, `alloc`, and
      every dependency is available to Flux's panic-effect inference (this forces a rebuild of deps);
   b. Flux-enable the workspace crates that `aster-core` depends on (`ostd` and the crates under
      `kernel/libs`, `kernel/core/comps`, `ostd/libs`, ...) with `enabled = true` but *without*
      `no-panic` (so they are not required to be panic-free, but their inferred per-function panic
      effect is exported in Flux metadata and used when checking `aster-core`). If a dependency crate
      crashes Flux, exclude the offending items or leave that crate disabled, and record it.
   Report the error histogram before/after (a) and (b).
3. **Census.** Write a script (`census.py`) that parses the final log(s) and the dumped call graph
   (`/root/no-panic-tools/logs/core-flux-log/call_graph.json`, if non-empty) and produces
   `results/census.json` + `results/REPORT.md` containing:
   * number of functions/closures Flux checked in `aster-core`; number with **zero** errors (proved
     panic-free with no annotation) vs. with ≥1 error; the same per top-level module
     (`fs`, `process`, `net`, `vm`, `syscall`, `device`, ...). If Flux does not print the number of
     checked functions, derive it (e.g. from `-Ftimings`/`-Fsummary` output or the call graph).
   * total open obligations (errors) by **kind**:
     - `assert`: compiler-inserted checks Flux could not prove (out-of-bounds, division by zero, ...)
     - `direct-panic`: calls to `core::panicking::*` (panic!/assert!/unreachable!/...)
     - `callee-conditional`: calls to functions that panic only under a condition and need a
       `no_panic_if` contract + a proof at the call site (`Option::unwrap`, `Result::unwrap/expect`,
       `slice::index` with ranges, `copy_from_slice`, `RefCell::borrow_mut`, `Duration - Duration`, ...)
     - `callee-total`: calls to functions that in fact never panic but are reported only because
       Flux's inference is too coarse or has no MIR (atomics `load/store`, `Arc::clone`, `Deref::deref`
       of a guard, `SpinLock::lock`, integer helper methods, ...)
     - `callee-unknown`: other external callees (needs a contract; unknown which kind)
     - `dyn/indirect`: trait-object / fn-pointer / unresolved generic calls
     - `refinement`: other refinement type errors
     - `flux-internal`: crashes, unsupported features, timeouts
     To split `callee-*`, list the **top 150 callees by number of error sites** and classify each by
     reading its documentation/source (`# Panics` sections; for `core`/`alloc` use
     `~/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library`;
     for OSTD use `ostd/src`). Put the table (callee, crate, #sites, class, panic condition in one
     line) in the report: this table is the seed of the "panic contract library" we need to write,
     so be careful and precise. Report what fraction of all callee-sites the top 150 cover.
   * the same kind histogram restricted to non-test code (exclude files/modules under `#[cfg(ktest)]`
     if Flux saw them at all — check whether `cfg(ktest)` code is compiled in this configuration).
   * timing: total time, distribution of per-function check time, 20 slowest functions.
4. **Soundness spot-checks of Flux's no-panic mode** (small standalone files, report results):
   does it account for (i) `Drop` impls of *external* types that panic (drop glue), (ii) calls through
   `fn` pointers to external functions, (iii) calls via `dyn Trait` when the impl lives in another
   crate, (iv) panics inside `const`/`static` initialisers, (v) closures passed to external
   higher-order functions (`iter().map(|x| v[x])`, `Option::map`), (vi) `async fn` state machines,
   (vii) overloaded operators (`Index`, `Add for Duration`), (viii) integer overflow in `lazy` mode
   for `+`, `-`, `*`, `<<`, unary `-`, `as` casts (truncation), `usize -> isize`. For each: a 10–20 line
   file with a function that CAN panic; does Flux reject it? List every case where Flux accepts a
   program that can panic (a soundness gap), with the reproducer.

## Output

Everything under `/root/Workspace/asterinas-no-panic/no-panic/prototypes/flux-census/`:
`README.md` (how to reproduce), `census.py`, `results/REPORT.md`, `results/census.json`,
`exclusions.md`, `repros/*.rs`, `soundness-probes/*.rs` + `soundness-probes/RESULTS.md`, and
`aster-exp.patch` (= `git diff` of the clone at the end).

## Constraints

* Disk: `/root/no-panic-tools/target-flux` must stay < 6 GB; total new disk use < 7 GB. Check `df -h /`
  occasionally; stop and report if free space drops below 12 GB.
* Do not install system packages. Network is not needed.
* Be precise and honest about what was measured vs. estimated.
* Final message: the key numbers (functions checked, % proved with zero annotations, obligation
  histogram, number of exclusions, time), plus the list of soundness gaps found.
