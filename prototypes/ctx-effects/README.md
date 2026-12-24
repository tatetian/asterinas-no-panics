# Ghost-context effects prototype

`stoic-ctx` is a rustc wrapper for `nightly-2026-11-16`. It extracts MIR facts;
`analyze.py` computes init-order and sleep/atomic effects. The saved run checks the
real **assembler crate `asterinas`**, which includes `aster-core`, OSTD, and the
high-level components omitted by an `aster-core`-only check.

This is an inference and diagnostics prototype, **not a whole-kernel no-panic
proof**. Read [the report](results/REPORT.md) before interpreting a discharge or a
warning. Missing graph edges, object-sensitive Once provenance, and entry-point
coverage prevent unconditional whole-program certification. No kernel contracts
or source annotations were added.

## Reproduce

Prerequisites are the pinned toolchain with `rustc-dev`, `rust-src`, the installed
bare-metal target, cached Cargo dependencies, and `/root/linux_vdso` from the task
environment. The driver uses only `rustc_private` and cached `serde_json` (locked
in `stoic-ctx/Cargo.lock`); Python uses only its standard library.

From this directory:

```sh
python3 run.py
```

The script:

1. Uses `/root/no-panic-tools/aster-exp3`, creating it with
   `git clone --local --no-hardlinks` when absent. The read-only source repository
   is `/root/Workspace/asterinas-no-panic`. Hard links fail across these mounts.
2. Builds the driver under `/root/no-panic-tools/target-ctx/driver` and runs the
   focused MIR tests.
3. Touches Rust source timestamps **in the clone only** to force extraction from
   a warm Cargo cache. It changes no kernel source contents.
4. Checks `asterinas` with `RUSTC_WRAPPER`, offline Cargo, `-Zalways-encode-mir`,
   and `-Zmir-opt-level=0`. Dependencies outside the clone and host crates pass
   through to the original rustc executable. Local target crates, including
   non-workspace path dependencies such as `component`, are analyzed.
5. Runs the merger, archives one compressed facts file per crate, and writes
   machine-readable summaries. It preserves the separately authored report and
   hand-review JSON files; those are specific to the recorded revision and must
   be reviewed again when the revision changes.

`run.py` checks free space and target-directory size every two seconds during
commands and terminates the process group if `/` has less than 10 GiB free or
`target-ctx` reaches 5 GiB. The saved run used about 0.5 GiB of target storage;
results including compressed MIR facts are under 8 MB. No system packages,
network downloads, or other experiment directories are used.

The equivalent kernel command is:

```sh
cd /root/no-panic-tools/aster-exp3/kernel
export CARGO_TARGET_DIR=/root/no-panic-tools/target-ctx
export CARGO_NET_OFFLINE=true CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=0
export VDSO_LIBRARY_DIR=/root/linux_vdso
export STOIC_CTX_ROOT=/root/no-panic-tools/aster-exp3
export STOIC_CTX_OUT=/root/no-panic-tools/target-ctx/ctx-facts
export RUSTC_WRAPPER=/root/no-panic-tools/target-ctx/driver/debug/stoic-ctx
export RUSTFLAGS='--check-cfg cfg(ktest) -C no-redzone=y -C relocation-model=static -C target-feature=+ermsb -Zalways-encode-mir -Zmir-opt-level=0'
cargo +nightly-2026-11-16 check -p asterinas --target x86_64-unknown-none \
  -Zbuild-std=core,alloc,compiler_builtins \
  -Zbuild-std-features=compiler-builtins-mem
```

Cargo supplies the rustc shared-library search path. When invoking the wrapper
directly outside Cargo, set `LD_LIBRARY_PATH` to the pinned sysroot's `lib`.
`tests/check.py` does this automatically.

Recompute inference from the archived facts without recompilation:

```sh
python3 analyze.py --facts results/facts \
  --kernel /root/no-panic-tools/aster-exp3 \
  --metadata results/cargo-metadata.json.gz --out /tmp/ctx-reanalysis
```

The kernel path must match the metadata's manifest paths for component discovery.
`run.py` regenerates metadata if using a different clone. Both uncompressed
`.json` and `.json.gz` facts are accepted. Do not put duplicate compressed and
uncompressed copies of the same crate in one input directory.

Run the functional checks separately:

```sh
python3 tests/check.py /root/no-panic-tools/target-ctx/driver/debug/stoic-ctx
```

These compile synthetic `no_std` crates to check guard joins, move/drop kills,
wrapped guards and guard references, static provenance, cross-crate IDs, trait and
function-pointer dispatch, destructors, CFG dominance, and cyclic propagation.
They do not boot the kernel or reproduce a kernel panic.

## Artifacts and schema

- `results/run.json`, `build.log`: revision, toolchain, build configuration and
  successful kernel check. Build-time feature/cfg coverage is one x86-64 dev build
  with default features; this is not every architecture or release build.
- `results/facts/<crate>.json.gz`: schema version 1. Each function has a canonical
  crate-qualified definition path, human-readable `display`, span, closure flag,
  generic flag, implemented trait method, `arg_count`, CFG blocks, call sites,
  and guard-local declarations. Each call has its basic block, span, kind,
  original/resolved callee, arguments with static/parameter provenance, concrete
  callback references, normal-return target, destination local, and live guards.
  Drops have their type and explicit destructor targets, including nested fields.
- `results/once-inventory.json.gz`: all selected Once statics, declarations,
  initializer/read locations, immediate unwrap/expect links, local discharge and
  conditional phase results. `helper` entries explain Once-parameter initializers.
- `results/once-unassociated.json`: Once operations whose receiver is an object
  field, unresolved reference, or otherwise not associated with an inventoried
  static. These are coverage gaps, not silently ignored successes.
- `results/effects.json.gz`: `needs`, order-aware `entry_needs`, `inits_must`,
  `inits_may`, `may_sleep`, and `called_in_atomic` for **every extracted function**.
- `results/boot.json.gz`: component priorities/stages, boot steps, available facts,
  and every unresolved boot obligation with a residual-requirement witness path.
- `results/entry-checks.json.gz`: entry classes, phase declarations, requirements,
  and every unresolved runtime-entry obligation with a path and preliminary
  judgement. The hand-reviewed qualifications are in the report.
- `results/sleep-violations.json.gz`: every reported guard/sleep overlap, guard
  locals/types, source and span, selected callee, and a chain to `might_sleep`.
  `direct_witness` describes the **suffix starting at the selected target**;
  a `dyn` site can still have a direct suffix. It does not certify the dispatch.
- `results/sleep-core-sites.json.gz`: every `aster_core` call to a known may-sleep
  target, including the interprocedural graph-safety check and dispatch-only
  uncertainty. `graph_safe` is conditional on graph/entry completeness.
- `results/graph-gaps.json.gz`: unresolved trait/function-pointer calls, partial
  drop glue, external body boundaries, and recovered deferred callbacks.
- `results/triage.json`: hand-reviewed top 30 sleep witnesses; this is review
  output, not input to inference.
- `results/summary.json`: headline counts. Detailed definitions and limitations
  are in the report.

For example, inspect a compressed result with Python:

```python
import gzip, json
with gzip.open('results/sleep-violations.json.gz', 'rt') as f:
    violations = json.load(f)
print(violations[0])
```

`param@N` is a MIR parameter origin (1-based); `fn@path` is a function-value
origin. Neither is a static. Function IDs use rustc's canonical DefPath, including
`{impl#N}`, to avoid local/re-export display-name mismatches across crates. IDs
are stable within this build, not guaranteed across source edits or toolchains.
