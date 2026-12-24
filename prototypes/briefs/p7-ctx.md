# Task: prototype "ghost context" effect inference on the Asterinas kernel (init-once order + sleep-in-atomic)

Context: research prototype for *formally proving that the Asterinas kernel (safe Rust on top of the
OSTD framework) never panics*. A census showed that ~20% of the kernel's potential panic sites are
justified not by any value but by the **ambient execution context**:

* **Init-once globals**: `static X: Once<T>` (from `spin`/OSTD) initialised by some `init()` function
  during boot and later read with `X.get().unwrap()` — panics if read before initialisation.
* **Sleep in atomic mode**: OSTD panics in `ostd::task::atomic_mode::might_sleep()`
  (`ostd/src/task/atomic_mode.rs`) when a function that may sleep is called while a preemption guard,
  spin-lock guard or IRQ-disabled guard is alive (`preempt_count != 0 || !irq_enabled`).

Our design proposes to discharge these with **whole-program effect inference over the call graph**
rather than by hand-written contracts:

* monotone facts (init): `needs(f)` = the set of globals `f` (transitively) requires to be
  initialised; check at each *entry point* that everything it needs was initialised before the
  entry point can first run;
* scoped facts (atomic mode): `may_sleep(f)` = f transitively reaches `might_sleep`; the check is at
  every call site: if a guard that implies atomic mode is live at the call, the callee must not be
  `may_sleep`.

Build a working prototype of both analyses as a **rustc driver** and run it on the real kernel.

## Environment

* Kernel repo (read-only!): `/root/Workspace/asterinas-no-panic` — `kernel/core` = crate `aster_core`,
  `ostd/` = crate `ostd`. Pinned toolchain `nightly-2026-11-16` with `rustc-dev`, `rust-src`,
  `llvm-tools` installed (use `#![feature(rustc_private)]`).
* Make your own clone to build in: `git clone --local /root/Workspace/asterinas-no-panic
  /root/no-panic-tools/aster-exp3`; use `CARGO_TARGET_DIR=/root/no-panic-tools/target-ctx`.
  (Other agents use `aster-exp`, `aster-exp2`, `target-flux`, `target-flux2` — do not touch.)
* The kernel builds for `x86_64-unknown-none` with build-std. A `cargo check` that works:

```bash
cd /root/no-panic-tools/aster-exp3/kernel
export CARGO_TARGET_DIR=/root/no-panic-tools/target-ctx VDSO_LIBRARY_DIR=/root/linux_vdso CARGO_NET_OFFLINE=true
export RUSTFLAGS="--check-cfg cfg(ktest) -C no-redzone=y -C relocation-model=static -C target-feature=+ermsb"
cargo check -p aster-core --target x86_64-unknown-none \
   -Zbuild-std=core,alloc,compiler_builtins -Zbuild-std-features=compiler-builtins-mem
```

  Use `RUSTC_WORKSPACE_WRAPPER` (or `RUSTC_WRAPPER`) to interpose your driver, the way clippy does;
  analyse the workspace crates (`ostd`, `aster-core`, and the other kernel crates) and pass every
  other crate through to plain rustc. Add `-Zalways-encode-mir` if you need MIR of dependencies.
  An existing example of a rustc-driver-based call-graph builder for the same purpose is Flux's
  `/root/no-panic-tools/flux-src/crates/flux-opt/src/call_graph.rs` (uses `Instance::try_resolve`
  for monomorphic resolution); you may borrow ideas.

## Part A — the driver (`stoic-ctx`)

For each analysed crate, after analysis, walk the MIR of every function/closure and dump JSON
facts (one file per crate):

* function id (def path string), span, crate, whether it is a closure, whether it is a trait method
  impl (and of which trait method), generic or not;
* call edges: resolved callee def path (use `Instance::try_resolve` where the callee is monomorphic
  enough; otherwise record the trait method as an *unresolved virtual/generic call*), plus the kind:
  direct / trait-generic / `dyn` virtual / fn-pointer / closure call; `Drop` terminators with the
  dropped type;
* for calls whose receiver/argument is a reference to a `static` item: the static's def path
  (needed to know *which* `Once` is read or initialised);
* for each call site: the set of **locals of "guard" type that are live** at that point (see Part C).

A separate script (`analyze.py`) merges the per-crate facts into a whole-program graph, resolving
virtual/generic calls conservatively (class-hierarchy analysis: all impls of the trait method found
in any analysed crate) and reporting how many edges were resolved that way.

## Part B — init-once analysis

1. Inventory: every `static` of a once-initialised type in `aster_core` and the other kernel crates
   (`spin::Once`, `ostd::sync::Once`?, `OnceLock`-like, `LazyLock`-like — find which types the
   kernel uses) with: where it is initialised (`call_once`, `get_or_init`, ... — function + span)
   and where it is read (`get()`, deref, ...), and whether the read result is immediately
   `unwrap`/`expect`ed (a panic site) or handled.
2. Boot sequence: reconstruct the order of initialisation from `kernel/core/src/init.rs`,
   `kernel/src`, `ostd/src/lib.rs`, the component system (`component::init_all` with `InitStage`s,
   see `kernel/libs/comp-sys`) — i.e. the ordered list of init functions the boot CPU runs before
   (a) interrupts/other kernel threads can run kernel code, (b) application processors start,
   (c) the first user process runs. Explain how you derived it and how precise it is.
3. Compute `needs(f)` (transitive set of once-globals whose `get().unwrap()` f may execute) for
   every function, and `inits(f)` (globals definitely initialised when f returns — keep it simple:
   union over straight-line callees; note the imprecision).
4. Check: (i) within the boot sequence, is every global initialised before the first function that
   needs it runs? (ii) for each *runtime entry point* class — system call dispatch, interrupt/softirq
   handlers, kernel-thread and work-queue closures, timer callbacks — does it need anything that is
   not initialised by the time it can first run? Report every violation or unprovable case with the
   path (entry → ... → reader) and your judgement whether it is a real hazard, an analysis
   imprecision, or dead code.
5. Numbers: #once-globals, #unwrapping reader sites, #functions with non-empty `needs`, how many
   of the reader sites the analysis discharges automatically (i.e. proves "initialised before use")
   with **zero annotations**, and what small set of declarations (e.g. "the syscall entry runs after
   phase X") was needed.

## Part C — sleep-in-atomic analysis

1. Primitives: find in OSTD the functions that call `might_sleep()` /
   `might_sleep_or_in_bootstrap()` and the public API through which the kernel reaches them
   (`Mutex::lock`, `RwMutex`, `WaitQueue`/`Waiter::wait`, `Task::yield_now`?, ...); find the guard
   types that put the CPU in atomic mode while alive (`DisabledPreemptGuard`, `SpinLockGuard` /
   `SpinLock` with its guardian type parameters, `DisabledLocalIrqGuard`, spin `RwLock` guards, RCU
   read guards if they disable preemption, ... — read `ostd/src/sync`, `ostd/src/task/preempt`,
   `ostd/src/irq`). List them with file:line.
2. `may_sleep(f)`: transitive closure over the whole-program call graph (including through trait
   objects, conservatively).
3. Guard liveness: in each function's MIR, compute at every call terminator the set of locals whose
   type *is or contains* an atomic-mode guard and which are initialised and not yet dropped/moved
   (a simple forward "maybe-initialised" dataflow is fine; also treat a *parameter* of guard type, or
   `&Guard`, as "caller is in atomic mode").
4. Report every call site where a live atomic guard coexists with a `may_sleep` callee:
   function, span, guard local/type, callee, and an example call chain to `might_sleep`. Triage the
   top 30 by hand: real bug / false positive caused by conservative dispatch / guarded by a runtime
   check. Numbers: #functions, #may_sleep functions, #call sites with a live guard, #violations.
5. Also report the dual statistic that matters for the proof: of all call sites (in `aster_core`)
   to `may_sleep` functions, how many are **proved safe** (no guard live in the function *and* —
   interprocedurally — the function is itself never called with a guard live, i.e. it is not in the
   set `called_in_atomic`); how many remain unproved because of conservative resolution.

## Output

Under `/root/Workspace/asterinas-no-panic/no-panic/prototypes/ctx-effects/`:
the driver crate (`stoic-ctx/`), `analyze.py`, `README.md` (how to reproduce), `results/REPORT.md`
(method, numbers, tables, violations with triage, limitations and their direction — sound
over-approximation vs. possible misses), `results/*.json` (keep < 20 MB total; gzip larger).

## Constraints

* Disk: `/root/no-panic-tools/target-ctx` < 5 GB; stop if `df -h /` shows < 10 GB free.
* No system packages; network not needed (use only crates already vendored in `~/.cargo`, i.e.
  prefer zero external dependencies for the driver beyond `rustc_private` crates; `serde_json` is
  probably in the registry cache — check with `--offline`).
* Precision about soundness: state for each analysis what would make it miss a real violation.
* If Part C proves too large, deliver Part A + B completely first, then as much of C as possible.
* Final message: the headline numbers of B and C and the list of real hazards found, ≤ 40 lines.
