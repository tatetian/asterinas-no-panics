# H. Reproducing the Experiments

All experiments ran on copies of the tree; the main worktree's kernel sources were not
modified. Paths below are relative to the repository root unless absolute.

## H.1 Environment

| Item | Version / location |
|---|---|
| Asterinas | commit `b995536e3`, tool chain `nightly-2026-11-16` |
| Flux | commit `94a2273` (2026-12-17), installed with its own tool chain `nightly-2026-11-23`; needs the `rust-src` component and the `x86_64-unknown-none` target for that tool chain |
| Verus | release `0.2026.12.20.7c69201` (Rust 1.100.1) |
| Solvers | Z3 and liquid-fixpoint as required by Flux |
| Binary tools | `llvm-objdump`, `llvm-nm`, `llvm-readobj` (from the Rust tool chain's `llvm-tools`), GNU `addr2line` |
| Machine | 8 cores, 31 GiB RAM; the largest job peaks at about 7 GiB |

## H.2 Building the release kernel with line tables

```sh
cd kernel
CARGO_PROFILE_RELEASE_DEBUG=line-tables-only \
  cargo osdk build --release
# → target/x86_64-unknown-none/release/asterinas-osdk-bin
```

Line tables do not change generated code; they are needed only for attribution in the
binary audit.

## H.3 Binary audit

```sh
python3 no-panic/prototypes/panic-audit/panic_audit.py          # writes results/
python3 -B no-panic/prototypes/panic-audit/validate_results.py  # independent re-checks
```

## H.4 Source census and taxonomy

```sh
cd no-panic/prototypes/taxonomy
python3 collect_sites.py     # sites.jsonl (all candidates), sample.jsonl (stratified sample)
python3 summarize.py         # results-*.md from classified-*.jsonl
```

The classification files `classified-*.jsonl` were produced by agents from `sample.jsonl`.
The briefs given to the agents for this and all other experiments are kept in
`no-panic/prototypes/briefs/`.

## H.5 Flux on a kernel crate

Flux checks a package only if its manifest opts in:

```toml
[package.metadata.flux]
enabled = true
no-panic = true
check-overflow = "lazy"
```

In a *copy* of the tree, add this to the crate's `Cargo.toml`
(for `aster-core`, also change `#![feature(custom_inner_attributes)]` in
`kernel/core/src/lib.rs` to `#![cfg_attr(not(flux), feature(custom_inner_attributes))]`), then:

```sh
cd <copy>/kernel
export CARGO_TARGET_DIR=<scratch>/target-flux
export CARGO_UNSTABLE_BUILD_STD=core,alloc,compiler_builtins
export CARGO_UNSTABLE_BUILD_STD_FEATURES=compiler-builtins-mem
export RUSTFLAGS="--check-cfg cfg(ktest) -C no-redzone=y -C relocation-model=static -C target-feature=+ermsb"
FLUXFLAGS="-Fcatch-bugs -Fsummary -Ftimings -Ffixpoint-timeout=20" \
  cargo flux check -p aster-core --target x86_64-unknown-none --message-format short
```

Notes:

* `cargo flux` does not accept `-Zbuild-std`; pass it through the `CARGO_UNSTABLE_*`
  variables as shown.
* Flux's bundled specifications for `core`/`alloc` (`-Fstd-extern-specs`) are built for the
  host only. For the kernel target, use the `no_std` ports under
  `no-panic/prototypes/verified-modules/specs/` as path dependencies.
* Without the exclusions recorded in `no-panic/prototypes/flux-census/results/exclusions.json`,
  the run on `aster-core` aborts; `prototypes/flux-census/scripts/` contains the tooling that
  applies them, and `prototypes/flux-census/census.py` classifies the diagnostics.

Single files (as in the pattern suite and the soundness probes):

```sh
flux --edition 2024 --crate-type=lib -Fno-panic -Fcheck-overflow=lazy file.rs
```

with `extern crate flux_core; extern crate flux_alloc;` after the file's inner attributes.

## H.6 Pattern suite

```sh
cd no-panic/prototypes/patterns
models/run_tests.sh
(cd flux  && ./run_all.sh && python3 runtime_tests.py && python3 soundness/reproduce.py)
(cd verus && VERUS=<path-to-verus> ./run_all.sh)
```

## H.7 Soundness probes

```sh
cd no-panic/prototypes/flux-census/soundness-probes
python3 ../scripts/probes.py     # effect layer: runs Flux on each probe, then compiles and runs it

cd no-panic/prototypes/refinement-probes
python3 run.py                   # refinement layer and the cfg(flux) probe; writes results.md
```

## H.8 In-place module verification

| Experiment | Directory | Start here |
|---|---|---|
| Round 1: four small targets | `prototypes/verified-modules/` | `README.md`, `REPORT.md` |
| Round 2: scheduler, IPC, nothing assumed | `prototypes/verified-sched/`, `verified-ipc/` | `REPORT.md` |
| Round 3: the same under an explicit ledger | `prototypes/complete-sched/`, `complete-ipc/` | `REPORT.md` (final), `REPORT-pass1.md`, `trust-ledger.json`; for the scheduler also `ledger-scheduler.json` |
| Contract-library ablation, ledger and ratchet tools | `prototypes/contract-ablation/` | `REPORT.md`, `ledger.py`, `ratchet.py`, `trust_ledger.py` |

Each report gives its exact commands, the patches to apply to a copy of the tree
(`patches/`), the specification crates used (`specs/`), the seeded defects, and hashes of
the sources the final run saw. The briefs the agents worked from are in
`prototypes/briefs/`. Raw logs above a few megabytes are stored gzip-compressed, so some
paths quoted in the reports need a `.gz` suffix.

To re-run a final result: copy the tree, apply the experiment's patches, point the
specification path dependencies at its `specs/`, and run

```sh
cd kernel
VDSO_LIBRARY_DIR=<path to the Linux vDSO libraries the kernel build needs> \
CARGO_UNSTABLE_BUILD_STD=core,alloc,compiler_builtins \
CARGO_UNSTABLE_BUILD_STD_FEATURES=compiler-builtins-mem \
RUSTFLAGS="--check-cfg cfg(ktest) -C no-redzone=y -C relocation-model=static -C target-feature=+ermsb" \
cargo +nightly-2026-11-23 flux check -p aster-core --target x86_64-unknown-none --message-format short
```

and count the diagnostics whose location is in the module. The run exits with an error
because the rest of the crate is not verified; the result is the absence of diagnostics
*in the module*.

### Checks made after the review

```sh
# Diagnostics outside each round-3 module that depend on the module's own annotations
python3 no-panic/prototypes/induced-obligations/induced.py

# Boot a tree and run the regression suite (needs QEMU/KVM, OVMF, and a prebuilt initramfs)
INITRAMFS_BUILD_DIR=<dir> no-panic/prototypes/boot-test/run.sh <kernel tree> <label>

# Census statistics: combined classes, population interval, Wilson intervals
python3 no-panic/prototypes/taxonomy/weighted.py
```

### The ring-buffer case study

Everything for [Appendix I](ring-buffer.md) is in `prototypes/verified-ring-buffer/`;
its `README.md` lists the commands. In short:

```sh
cd no-panic/prototypes/verified-ring-buffer

# Apply the changes to a copy of the kernel tree
git -C <tree> apply "$PWD/patches/ring-buffer.patch" "$PWD/patches/aster-core.patch"

# The verifier, with the fix of flux-assert-fix.patch applied to Flux
scripts/rbflux.sh /tmp/rb.log && grep summary /tmp/rb.log

# Contract tests, and the randomised tests on a host
rustc --edition=2021 -O contract-tests/core_contracts.rs -o /tmp/ct && /tmp/ct
(cd host-model && RUSTFLAGS="--cfg ktest" cargo test --release --lib)

# Mutants, their execution, contract dependencies, same-program check
scripts/mutants.py <tree> scripts/rbflux.sh <out-dir>
scripts/fuzz_mutants.py <out-dir>/mutants.json <tree>/kernel/libs/ring-buffer/src/lib.rs host-model <out.json>
scripts/contract_deps.py specs/rb-specs/src/lib.rs scripts/rbflux.sh <out-dir>
scripts/same_program.sh <tree> "$PWD/results/same-program"
```

The runner scripts and `specs/rb-specs/Cargo.toml` contain the paths of the machine the
experiments ran on. The patched verifier is built with
`cargo build --release -p flux-driver` in a Flux checkout at `94a2273` with the patch
applied; the resulting `flux-driver` replaces the one in a copy of the Flux sysroot,
selected with `FLUX_SYSROOT`.

### The unwinding experiment

Everything for [Appendix J](unwinding.md) is in `prototypes/unwind-recovery/`; its
`README.md` lists the commands. In short:

```sh
cd no-panic/prototypes/unwind-recovery

# Two copies of the kernel tree; the second gets bench/enable-unwinding.patch.
# One build and one run of the getppid benchmark:
bench/bench.sh <tree> <label>
STACK=16 bench/bench.sh <unwinding-tree> <label>

# Twelve interleaved rounds, then the table
bench/series.sh && python3 bench/summarize.py

# Stack reservations of every function in two kernel images
python3 stack/frames.py <image-without-unwinding> <image-with-unwinding>

# Fault injection: a third copy of the tree with fault-injection/kernel.patch
fault-injection/pack.sh                  # test program into the initramfs
fault-injection/run-fi.sh s_rename       # recovery as written
fault-injection/run-fi.sh s_rename kill  # improved recovery
fault-injection/run-fi.sh s_batch item   # improved, one catch per timer
```

The initramfs must contain LMbench (`make initramfs BENCHMARK=lmbench/process_getppid_lat`).
The scripts contain the paths of the machine the experiments ran on.

## H.9 Ghost-context prototype

```sh
cd no-panic/prototypes/ctx-effects        # first iteration
python3 run.py                             # builds the driver, extracts facts, analyses
```

and likewise in `ctx-effects-v2/` for the second iteration. The driver is a
`rustc_private` program built against the kernel's pinned nightly; it is interposed with
`RUSTC_WRAPPER` on an ordinary `cargo check` of the kernel.

## H.10 The MiniAsterinas experiment

The [kernel-scale experiment](../experiment/README.md) lives in
`no-panic/prototypes/mini-asterinas/`. It builds against a pinned Asterinas clone that the
setup script fetches.

```sh
cd no-panic/prototypes/mini-asterinas
scripts/setup.sh                 # clone the pinned Asterinas tree and build its cargo-osdk
export PATH=$PWD/.osdk/bin:/path/to/qemu/bin:$PATH
export VDSO_LIBRARY_DIR=/path/to/linux_vdso CARGO_NET_OFFLINE=true
(cd kernel && cargo osdk build --release)        # the kernel ELF

scripts/build_tests.sh           # build the regression and LTP test programs
scripts/run.py regression --expect tests/regression.expected
scripts/run.py ltp --expect tests/ltp.expected
```

Phase 2, the panics:

```sh
scripts/repro.py --expect-ok            # every recorded bug survives on the fixed kernel
scripts/repro.py --kernel OLD_ELF       # an older kernel: shows which programs stop it
cat panics/summary.md                    # the six bugs, by finding method
scripts/fuzz.py --kernel target/osdk/mini-asterinas/mini-asterinas-osdk-bin.elf \
    --seeds 1500 --machines 2 --calls 500
```

Phase 3, the proof. It needs the patched Flux of [H.5](#h5-flux-on-a-kernel-crate):

```sh
export FLUX_SRC=/path/to/flux FLUX_SYSROOT=/path/to/flux/sysroot
proof/setup.sh                   # assembles build/proof from the kernel and the contracts
cd build/proof
python3 minicheck.py . --full --out out --timeout 15   # the proof: 0 reports, about 1 minute
python3 coverage.py              # the functions that were not checked
python3 mutants.py               # puts known mistakes back; all must be rejected
python3 canary.py                # the test for contradictory contracts
cd ../..
proof/sleep/check.py             # sleeping in atomic mode: no report
proof/sleep/check.py --mutant    # with bug 5 put back: two reports
```

`proof/README.md` describes the assumptions; `proof/flux/specs/ledger.json` lists all contracts.

## H.11 This book

```sh
cd no-panic
python3 tools/gen_includes.py    # regenerate data-driven tables from prototype results
mdbook-mermaid install .         # once: installs mermaid.min.js and mermaid-init.js
mdbook build                     # or: mdbook serve
```

`tools/gen_includes.py` writes the tables that are computed from prototype data
(`flux-*.md`, `census-weighted.md`, `census-form*.md`, `census-agreement.md`,
`contract-demand.md`, `exclusion-count.md` in
`src/appendix/generated/`).
The other files in that directory — the status and criteria tables, the round 2/3 and
ablation write-ups, the context-prototype summaries — are written by hand from the agents'
reports and are kept there only because several chapters include them.
`prototypes/taxonomy/weighted.py` recomputes the weighted census estimates.

## H.12 Disk and time budget

| Job | Time | Disk |
|---|---|---|
| Release kernel build | ~1 min (warm) | existing `target/` |
| Binary audit | minutes | ~110 MB temporary |
| Flux on `aster-core`, whole crate | 6–7 min | ~1 GB target directory |
| Flux on a small crate or a filtered module | seconds | — |
| Pattern suite, both tools | a few minutes | negligible |
| Ghost-context extraction + analysis | minutes | ~0.5 GB target directory |
| MiniAsterinas: proof / all mistakes put back / contradiction test | 1 min / 3 min / 3 min | ~2.5 GB |
| MiniAsterinas: both test suites | 1 min | negligible |
