# Asterinas / Flux no-panic census

This experiment checks the compiled x86_64 `aster-core` configuration with no new refinement signatures or panic contracts. Kernel changes are confined to the experiment clone `/root/no-panic-tools/aster-exp`; this directory contains the outputs and reproducibility scripts.

**A zero-error result means acceptance by this Flux version under the recorded exclusions. It is not an unconditional proof that the kernel never panics.** The standalone probes demonstrate soundness gaps in external drop glue, function-pointer calls, and async bodies. These are modular checking results: callers can rely on local callee contracts whose own obligations remain open. Trusted exclusions also retain the crate's implicit no-panic contract, so checked callers may rely on excluded code.

## Inputs and configuration

- Asterinas experiment base commit: `b995536e38d08dd850ff82ef6146aa8e63cbba47`.
- Flux source/install version: `94a22733fc198adc88b5f84855c2846dea4874d6` (`flux 94a2273 (2026-12-17)`).
- Rust: `nightly-2026-11-23`, rustc `1.102.0-nightly (137d1d494 2026-11-22)`.
- Target: `x86_64-unknown-none`; default Cargo features, including `cvm_guest`.
- Core manifest: `enabled = true`, `no-panic = true`, `check-overflow = "lazy"`.
- `cargo flux` uses its `flux` profile, inherited from `dev`, with incremental compilation disabled. The driver forces overflow checks off. This is **not** Cargo's release profile: debug assertions remain enabled. The experiment models wrapping arithmetic as requested but retains the specified command's other profile settings.
- `--check-cfg cfg(ktest)` declares an allowed cfg name; it does not enable `ktest`. Kernel tests are absent from the measured configuration.
- `-Fstd-extern-specs` defaults to false in this version and was not enabled. Contracts present in `flux-src/lib/flux-core` and `flux-alloc` are not automatically injected by this command.

## Run

The runner reproduces the environment in the task, touches `core/src/lib.rs` to defeat Cargo's unchanged-FLUXFLAGS cache, and retains both Cargo's short log and the driver's raw JSON diagnostics.

```sh
cd /root/Workspace/asterinas-no-panic/no-panic/prototypes/flux-census
# Rebuild the report from retained measurements (no kernel compilation):
python3 census.py

# Re-run controls from the final patched experiment clone.
# Read each runner into bash before starting; do not edit a running shell file.
python3 scripts/dependencies.py disable-all
bash -c "$(cat scripts/run.sh)" -- baseline-replay baseline
bash -c "$(cat scripts/run.sh)" -- mir-replay mir
python3 scripts/dependencies.py restore-enabled
CARGO_EXTRA_ARGS='--keep-going -j2' bash -c "$(cat scripts/run.sh)" -- deps-replay mir
python3 scripts/contracts.py baseline-replay mir-replay deps-replay
python3 scripts/exclusion_report.py deps-replay
python3 census.py baseline-replay mir-replay deps-replay
```

The patch applies to the base commit listed above in a fresh experiment checkout; do not apply it twice to the already modified clone. Scripts intentionally use this task's absolute environment paths. The replay commands use the final exclusions for all stages. The retained original baseline/MIR stages predate the additional dependency-stage timeout exclusions; the report gives both their raw counts and an exact comparison restricted to the common checked population. `results/stage-selection.json` names the retained measured runs.

`disable-all` removes sidecar metadata to prevent accidental reuse. `restore-enabled` touches enabled dependency entry points so Cargo recreates that metadata. The dependency experiment originally attempted all 49 local packages, without a no-panic requirement. For that initial state, `python3 scripts/dependencies.py enable` appends metadata, and `disable-failures RESULTS/run.log` disables crates which cannot export metadata. `enable` deliberately refuses existing Flux tables. All 12 enabling attempts are retained; `results/dependency-status.json` records the final successful subset and the exact failure history.

The driver wrapper is transparent: it invokes the installed `flux-driver` with the original arguments and environment. It saves raw diagnostics before Cargo shortens them. It does not modify Flux. The Python subprocess wrapper closes Cargo jobserver file descriptors, producing a jobserver warning; wall times therefore describe these captured runs, including that scheduling limitation and logging overhead. Exact core invocations are retained in stage directories (and `results/core-invocation.json`); metadata and tool versions are retained for audit.

## Measurement method

- `-Fflux-verbose` emits `FLUX checking: DefId(...)` immediately before entering a body. These entries give the checked-body inventory and associate errors with definitions, including macro-generated methods. The source/generated split uses rustc expansion ID 0 versus nonzero; it is not a source-line authorship estimate.
- `-Ftimings` writes per-body timing JSON, even when ordinary obligations remain. A completed traversal is expected to return Cargo exit 101 because obligations are errors. Completion is identified by the timing report, not by a successful exit status.
- Rust HIR (`scripts/hir_inventory.py`) distinguishes function bodies, declarations without bodies, and statics. HIR is streamed rather than retained (the expanded tree is roughly 2 GB). Closures/coroutines are listed separately; Flux does not report a separate checked-closure count. Their checking occurs inside enclosing function work, and the inventory must not be presented as an exact count of visited closures.
- The call graph dump is inspected when present. An empty graph is not used as a function-count denominator.
- Obligations are emitted diagnostics, not distinct source coordinates. Several MIR calls or generated methods can share a source location. Raw diagnostics are authoritative; parsing Cargo's short output alone loses information. The top-callee table's “sites” uses this diagnostic multiplicity.
- `scripts/timed.py` records monotonic wall time and `resource.getrusage(RUSAGE_CHILDREN).ru_maxrss`. RSS is the largest individual child/descendant-process peak, **not** the sum of simultaneous processes. `/usr/bin/time` was unavailable. Wall times include Cargo/dependency work; Flux's timing JSON separately reports analysis time. Timings are rounded down to integer milliseconds by Flux.
- Callee crate hashes are normalized for comparison across builds; identically named paths from multiple versions of one registry crate are coalesced and receive conservative generic-effect classifications. The callee table is a source-reviewed contract-library seed, not a proven contract library. `callee-total` uses valid safe-API invariants and the stated instantiation assumptions; aborts/OOM policy and arbitrary callbacks are called out. Unknown effects remain unknown. In particular, atomic load/store orderings, reference-count-overflow panics, and sleeping-lock context restrictions are not called total.

## Exclusions and source roots

`exclusions.md` and `results/exclusions.json` record diagnostic-backed exclusions. The installed driver registers the `flux` tool, so `#[cfg_attr(flux, flux::trusted)]` and `#[cfg_attr(flux, flux::ignore)]` work directly; no `flux-rs` dependency was added. Some generated methods require an attribute on their macro template. The copied `flux-vendor/bitflags` changes only attribute forwarding and attaches `trusted` to four failing public forwarding methods. The registry copy is untouched. A single-static wrapper module is used where Flux drops `ignore` directly on a static without a static spec. Derived-code exclusions use `trusted_derive`; this attribute covers all derives on the specified type, and that granularity is recorded.

Run `python3 scripts/exclusion_report.py STAGE` to regenerate the complete affected-body ledger from the HIR and verbose log. Shared attributes also affect nested items and additional macro expansions; the ledger distinguishes these from independently diagnosed items.

The source locations in the contract table use these roots:

- `rust/library/...`: `~/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/...`.
- `kernel/...`, `ostd/...`, `flux-vendor/...`: the experiment clone.
- `registry/...`: Cargo sources under `~/.cargo/registry/src/index.crates.io-1949cf8c6b5b557f/`; resolved versions are in `results/cargo-metadata.json`.

`aster-exp.patch` includes the clone's manifest changes, exclusions, and the vendored macro source. It contains no new no-panic signatures or proof assertions.

## Probes and reductions

```sh
python3 scripts/repros.py
python3 scripts/probes.py
```

See `repros/README.md` and `soundness-probes/RESULTS.md`. Runtime witnesses are compiled separately with overflow checks off and executed; accepted programs are called soundness gaps only when the corresponding witness actually panics.

## Exploratory runs

The initial supplied log is retained as `results/initial-partial.log`. `baseline-01` is unusable for diagnostics because an edit of its running shell script truncated its text log; it is excluded from the census. The early `inventory` run used an include filter and is not a whole-crate measurement. `baseline-04` was interrupted before verification to finish an exclusion edit. Other numbered runs retain the crashes and internal failures that motivated exclusions; only the designated completed stages are compared in the final report.

## Validation and disk use

`results/validation.txt` records checks that diagnostic totals match Rust’s reported errors, module totals match the whole crate, function timing counts match the HIR-classified body inventory, and all top-150 entries have source evidence. The complete patch passes `git apply --check --reverse` against the experiment clone.

Final allocated target size: 2.49 GiB; output bundle: 0.74 GiB; filesystem free space: 16.06 GiB. The target plus outputs total 3.22 GiB, including pre-existing target data. The small orchestration scripts and experiment-source edits are outside that figure. No disk stop threshold was reached and no system packages were installed. Exact byte counts are in `results/disk-usage.json`.

## Note on raw outputs

The raw per-run driver outputs (`results/*/driver-stderr.jsonl`) are stored gzip-compressed
(`driver-stderr.jsonl.gz`) to keep the directory small. The analysis scripts read the
uncompressed files: run `gunzip results/<run>/driver-stderr.jsonl.gz` before re-running
them. The derived data the book uses (`results/census.json`, `callee-contracts.json`) is
stored uncompressed.
