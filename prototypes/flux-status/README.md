# Flux version comparison

From the book root:

```sh
python3 prototypes/flux-status/run.py \
  --baseline /path/to/baseline/sysroot \
  --latest /path/to/latest/sysroot
```

Each argument accepts a sysroot directory or a Flux executable. The equivalent environment
variables are `FLUX_BASELINE` and `FLUX_LATEST`. The baseline defaults to `flux` on PATH.
Use `--baseline-sysroot` / `--latest-sysroot` (or `FLUX_BASELINE_SYSROOT` /
`FLUX_LATEST_SYSROOT`) when an executable needs a separately selected sysroot. Inherited
`FLUX_SYSROOT`, `FLUX_DRIVER` and `FLUXFLAGS` are cleared. Version strings must contain
`94a2273` and `9f00f61850`, respectively. The driver hashes are saved as well.

Both installations need Rust `nightly-2026-11-23`, fixpoint and Z3. By default the baseline
executable's resolved directory supplies solvers on PATH; `--solver-bin` or
`FLUX_STATUS_SOLVER_BIN` selects another directory containing both. Missing tools and
missing source/dependency files stop the comparison instead of counting as rejections.
`--rustc` / `FLUX_STATUS_RUSTC` and `--toolchain` select the Rust compiler for dependencies
and runtime witnesses. An empty `--toolchain` works with a directly selected rustc binary.

The runner copies sources into a temporary directory, builds the tiny external libraries
there, and runs no more than five checks at once (`--jobs 1..5`). Each check has a 60-second
process-group limit (`--timeout`); the retained probe flags also set a 20-second solver
limit. The measured full run takes seconds on the current machine, well under a minute.
Only `results.md` and `results.json` are written next to this README. Existing prototype
logs and results are never overwritten. No Cargo or network operation is used.

The cases cover the refinement probes except the design-only cfg-shadow gate, all 26
original effect probes, reduced crashes, selected pattern encodings and controls, the
bundled infinite-iterator model, and the small examples here. Refinement probes run both
with and without `-Fno-panic`. Default-overflow probes also run with overflow mode `none`.
Pattern good variants use their original `--cfg flux_good`; shared source modules are
copied too. p18, p19 and p25 must reject in both modes on both versions. An explicit-context
positive control must accept on both, so missing solver support cannot pass the controls.

Results are accepted, rejected, internal error or timeout. JSON includes semantic command
flags, complete normalized diagnostics, crash locations, source hashes, version strings
and paths to retained runtime evidence. Rust compile-time rejection of panicking const
and static initializers is identified by its diagnostic; it is not a refinement proof.
The iterator run loads each installation's bundled model. It does not rebuild the
historical repaired no_std specification workspace, whose results remain separate.

Existing soundness witnesses are taken from the recorded runtime logs; the trusted P11
mutant also has a retained runtime-panic report in the pattern-suite chapter. Only the new
abort-check examples need fresh plain-rustc executions. Assembly is checked, not executed.
The new Box conversion isolates a fix from the still-crashing boxed Fn invocation.
The duplicate-feature example also changes from rejected to accepted in the newest version.
The FnOnce reduction does not reproduce the larger contextual callback crash. The guard example rejects repeated dereferences and accepts a single rebinding. The safe
masked-index example is rejected on both versions. The element get/index variants distinguish lost refinements from a missing indexing panic effect.

## The assertion patch and the actual executable

A version string cannot say whether a local patch is present. The supplied baseline
source has `prototypes/verified-ring-buffer/flux-assert-fix.patch`, but the executable
selected from PATH accepts the abort-built dependency control. The newest installation
accepts it too. To check an already-built patched baseline driver separately:

```sh
python3 prototypes/flux-status/run.py \
  --baseline flux --latest /path/to/latest/sysroot \
  --patched-driver /path/to/patched/flux-driver
```

`FLUX_STATUS_PATCHED_DRIVER` is equivalent. This adds a separate control with the baseline
sysroot; it never changes either comparison column or any installation. The retained run
rejects the control with that driver. Hashes distinguish all three driver binaries.

`abort_checks.rs` calls methods in host core. Merely setting panic=abort on its caller
still yields rejection in both versions, because host core was built for unwinding.
`abort_caller.rs` instead uses `abort_library.rs` compiled separately under each panic
strategy with encoded MIR. Both installed versions accept the abort variant and reject
the unwind variant; the separately patched driver rejects the abort variant. Plain-rustc
runtime witnesses use the same library source with unwinding so exit 101 records the
panic without terminating by signal. They exercise division by zero and bounds failure.
These checks do not rebuild core or rerun a kernel.
