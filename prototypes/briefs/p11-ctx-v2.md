# Task P11: second iteration of "ghost context" effect inference — modular formulation

Context: research prototype for *formally proving that the Asterinas kernel (safe Rust on OSTD) never
panics*. ~20% of the kernel's panic sites are justified by the **ambient execution context**:
once-initialised globals (`static X: Once<T>`, read with `X.get().unwrap()`), and OSTD's
sleep-in-atomic check (`ostd::task::atomic_mode::might_sleep()` panics if a preemption/spin-lock/IRQ
guard is alive). We discharge them by **effect inference over the call graph**.

A first prototype exists and you must build on it — read it first:
`/root/Workspace/asterinas-no-panic/no-panic/prototypes/ctx-effects/` (`README.md`,
`results/REPORT.md`, `stoic-ctx/` rustc driver, `analyze.py`, `run.py`, `results/*.json(.gz)`,
`results/triage.json`). Its build clone is `/root/no-panic-tools/aster-exp3`, target dir
`/root/no-panic-tools/target-ctx` (you may reuse both; keep kernel sources unmodified).

### What iteration 1 found

* It works on the real kernel (45 crates, 39,885 MIR bodies) and found one real hazard family
  (inotify holds a spin lock across `Inode::fs()/ino()`, which take a sleeping `RwMutex` in exFAT/ext2).
* But precision is poor, for reasons that are **artefacts of its formulation**, not of the idea:
  1. **Closures and generics are joined globally.** A synthetic "Fn node" connects every call of a
     closure-typed value to every closure in the kernel (2,178 of the 2,359 unresolved init
     obligations), and trait-generic calls are resolved by receiver-insensitive class-hierarchy
     analysis (CHA) on *generic* MIR, so `RwLock<T>: Debug` appears to call every `Debug` impl.
  2. **A redundant whole-program condition.** It required, for a sleeping call to be safe, that the
     enclosing function is never *called* in atomic mode (`called_in_atomic`, 20,568 functions after
     CHA). That is unnecessary: the site-local rule below is already sound.
  3. **Callbacks were assigned the earliest possible phase** instead of the facts that hold at their
     registration site.
  4. Guards moved into a callee were treated as live in the caller during the call.
  5. `Once::call_once(|| ..)` initialisers were treated as running at every call, so a sleeping
     initialiser of an already-initialised singleton produced sleep warnings (17 of the top 30).

## The modular formulation to implement (iteration 2)

**Instance-level call graph.** Work on *monomorphic instances*, the way rustc's mono collector and
Flux's `/root/no-panic-tools/flux-src/crates/flux-opt/src/call_graph.rs` do: roots are the
non-generic functions (and closures inside them) of each analysed crate; for each instance take its
MIR, substitute the instance's generic arguments into each call's callee type, and resolve with
`Instance::try_resolve` (expected to succeed for almost everything once arguments are concrete);
recurse into generic callees (their MIR is in crate metadata; use `-Zalways-encode-mir` on the
workspace build if needed for non-generic upstream bodies, or key non-generic upstream functions by
def path since they are analysed in their own crate's driver run). Closures passed to higher-order
functions are then resolved exactly (`<{closure} as FnOnce>::call_once` resolves to the closure body).
Record what remains unresolved: calls through `dyn Trait` (record trait method + whether the trait
is a std/library trait or a kernel/OSTD trait), `fn` pointers, and `dyn Fn*` objects.
Include `Drop` terminators: resolve drop glue per instance (`Instance::resolve_drop_in_place`) and
walk it, so destructors are in the graph.

**Dynamic dispatch by per-method effect bounds.** For a call through `dyn Trait` (and for the rare
unresolved generic call), use a per-trait-method summary. Compute and report three variants:
  (a) `join`: union over all impls that are *instantiated as trait objects in the image* (i.e.
      types that appear in an unsizing coercion to that `dyn Trait`, as the mono collector does for
      vtables) — more precise than all-impls CHA; fall back to all impls if you cannot get this;
  (b) `declared`: a small declaration file `ctx-protocol.toml` that you write, giving bounds for
      interface traits: e.g. std traits `Debug::fmt`, `Display::fmt`, `Clone::clone`, `PartialEq`,
      `Ord`, `Hash`, `Deref`, `Iterator::next`, `Default`, `From/Into` … are declared
      **non-sleeping and needing no init facts**; every impl in the image is then *checked* against
      the bound, and a violating impl is reported **once, at the impl** ("bound violation") instead
      of polluting every caller. Kernel traits (`Inode`, `FileSystem`, `FileLike`, `Socket`, …)
      default to "may sleep; needs the fully initialised kernel"; that is the honest default.
      Keep the file small (a few dozen lines) and report its size: it is the annotation cost.
  (c) `direct-only` (ignore unresolved dynamic calls) as an optimistic lower bound, for reference.
`dyn Fn*` callbacks stored and invoked later are **entry points**, not calls (iteration 1 already
distinguishes registration APIs; keep and extend that model, listing the APIs in `ctx-protocol.toml`).

**Sleep-in-atomic: site-local rule only.** `may_sleep(f)` = f transitively reaches `might_sleep`
(per instance). Violation = a call site (or drop site) where an atomic-mode guard is live in the
*same frame* — a local whose type is or contains a guard, initialised and not yet moved/dropped;
**excluding guards that are moved into this very call** — and the callee is `may_sleep`.
Plus: entry points that OSTD runs in atomic mode (IRQ/softirq/timer callbacks, scheduler trait
methods, closures passed to OSTD APIs that run them under a guard — find these APIs and list them in
`ctx-protocol.toml`) must not be `may_sleep` themselves. Do **not** compute `called_in_atomic`.
(Soundness argument, for your report: if `might_sleep` runs while some frame F holds a live guard,
then F is at a call site with that guard live whose callee transitively reaches `might_sleep`.)
Also report guard escapes (`mem::forget`, `ManuallyDrop`, guards stored into heap objects/statics),
which would break the "live local ⇔ atomic mode" correspondence.

**Init-once: needs/provided with registration-site facts.** `needs(f)` per instance as before
(globals whose `get().unwrap()`-style read f may execute, minus those definitely initialised
earlier in f). Entry-point checks `needs(e) ⊆ provided(e)`:
  * syscall dispatch and everything only reachable after the first user process starts: all
    boot-time facts;
  * a callback/task closure registered or spawned at site s: the facts that definitely hold when s
    executes (use iteration 1's recovered boot sequence and its per-step fact sets; a registration
    that itself only happens at run time gets all boot-time facts);
  * the boot sequence itself: straight-line check as in iteration 1.
Improve the must-initialisation summary where cheap (both branches of an `if` initialise; `?` on a
function that provably returns `Ok`), but do not spend long on it; classify what remains.

**Effect interaction.** An initialiser closure passed to `Once::call_once`/`get_or_init` on a
global that is already in `provided` at that point cannot run: do not count its effects there.
Implement this at least for the sleep analysis and report how many warnings it removes.

## What to report

`/root/Workspace/asterinas-no-panic/no-panic/prototypes/ctx-effects-v2/` with the updated driver
(copy `stoic-ctx/`), `analyze2.py`, `ctx-protocol.toml`, `README.md`, `results/REPORT.md`,
`results/*.json(.gz)` (< 20 MB).

REPORT.md must contain, side by side with iteration 1's numbers:

1. Graph: #instances, #edges, #dyn call sites (std-trait vs kernel-trait), #fn-pointer sites,
   #unresolved; how many generic/closure calls became exact.
2. **Sleep**: #call+drop sites with a live guard; #violations under (a) join, (b) declared, (c)
   direct-only; #bound violations at impls under (b); #warnings removed by the Once interaction;
   by crate (`aster_core`, `ostd`, others). **Hand-triage every remaining violation under (b) if
   there are ≤ 60, otherwise the top 60**: real hazard / needs a trait-bound decision / analysis
   imprecision (say which) — with file:line and the call chain to `might_sleep`. Confirm whether the
   inotify family is still found, and list any new real hazards with the source evidence.
3. **Init**: of the unwrapping reader sites (iteration 1: 180, 70 in aster_core), how many are
   discharged — every entry point that can reach the reader has it in `provided` — under (a) and
   (b); classify the residual by cause (lazy/conditional init, per-CPU, Result-path, hardware
   predicates, early IRQ/abort paths, still-imprecise dispatch) with counts; list real hazards if any.
4. The annotation cost: size of `ctx-protocol.toml` (entries by kind).
5. Soundness: for each rule, what could make it miss a real violation (unresolved calls, `fn`
   pointers, assembly, external crates without MIR, guard escapes, per-CPU identity, cfg coverage),
   with counts of the affected sites, so that a reader can see how far this is from a proof.
6. Run time of the whole analysis.

## Constraints

* Kernel sources unmodified; main worktree read-only except your output dir.
* Disk: target dir < 6 GB; stop if `df -h /` shows < 8 GB free. Check `free -g` before heavy builds
  (other agents run 7 GiB jobs); no system packages; no network.
* Be exact about what is measured vs. assumed; never present a conditional result as a proof.
* If instance-level resolution turns out infeasible in the time you have, say so early in the
  report and deliver the best approximation (e.g. effect-polymorphic summaries over generic MIR:
  attribute a generic closure/trait call to the instantiation site), clearly labelled.
* Final message ≤ 40 lines: the side-by-side headline numbers and the list of real hazards.
