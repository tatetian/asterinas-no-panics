#!/usr/bin/env python3
import json,collections
from pathlib import Path
OUT=Path(__file__).resolve().parent.parent
read=lambda name:json.loads((OUT/name).read_text())
c=read('logs/FINAL-counts.json');m=read('logs/FINAL-metrics.json');cost=read('logs/cost.json');normal=read('logs/NORMAL-metrics.json');led=read('trust-ledger.json');tech=read('logs/technique-counts.json')
v=read('vacuity/results.json') if (OUT/'vacuity/results.json').exists() else []
cat=collections.Counter(x['category'] for x in led);tiers=collections.Counter(x['tier'] for x in led)
text=f'''# Round 3: System V IPC conditional completion — incomplete

## Results against A1–A8

**A1 was not achieved.** The final unfiltered whole-crate Flux run reports **{c['primary']} primary-span diagnostics** in the requested files and **{c['owned']} module-attributed diagnostics**, including **{c['extra']} whose primary spans are elsewhere**. These counts are not zero. The starting report had 142 and 227, respectively; 53 starting module-attributed records are discharged, with 174 remaining.

| Criterion | Result | Evidence / limitation |
|---|---|---|
| A1: zero diagnostics, unfiltered no-panic/lazy overflow | FAIL | {c['primary']} primary; {c['owned']} including macro attribution. Exit {m['exit_code']}. |
| A2: no module trusted/ignore except crashes | PASS for retained tree | No added or inherited module exclusions; no module crash exclusion. {c['checked_target_bodies']} target bodies appear in the timing inventory, with failures retained. |
| A3: every assumption in source-justified per-item ledger | PARTIAL, NOT MET | 35 new/strengthened contracts have records. The inherited extern-spec set and 589 outside-module exclusions have inventories but no completed per-item ledger audit. |
| A4: prove kernel facts | PARTIAL | Queue-index and fixed set-length obligations are discharged using refinements plus declared container contracts. Allocator state and generated atomic/bitflags obligations remain open. No syscall input preconditions were added. |
| A5: expose unproved invariants | Visible, incomplete | Zero new INV assumptions; allocator/atomic obligations remain diagnostics, not proof claims. Zero INV does not mean completion. |
| A6: ordinary kernel build | PASS | `cargo +nightly-2026-11-16 check -p aster-core` with kernel target/build-std flags; exit {normal['exit_code']}. |
| A7: 8 defects and 5 false assertions on a clean module | NOT MET | The module never became clean; no eight-defect clean-module experiment was run. {sum(x['detected'] for x in v)}/{len(v)} supplementary false-assertion probes were rejected; they do not meet the clean-module prerequisite. |
| A8: report cost and per-starting-diagnostic disposition | Recorded with limits | Tables below and `diagnostic-disposition.json`; unchanged inherited specs are outside new-contract counts. |

## Retained result and stopping point

This is measured partial progress, **not conditional completion of System V IPC**. The implementation and declared contracts improve the queue/index proof, but do not provide a complete sound contract set for all generated and transitive calls. I did not establish that A1 is impossible; it remains unfinished. The open obligations are listed individually in `logs/FINAL-residuals.md` and `logs/FINAL-owned.json`.

The following obstacles remain:

* **ID allocator state.** `IdAlloc::with_capacity`, allocation, and release still lack the required indexed state model. The constructor's `alloc_specific(0).unwrap()` and the range of automatically allocated IDs remain unchecked. `free` also has a `debug_assert!(is_allocated(id))` at `ostd/libs/id-alloc/src/lib.rs:120`; capacity alone is insufficient. The capacity fix proposal addresses the known internal-API misuse but is not an allocator-state proof.
* **Generated atomic methods.** Arbitrary load/store orderings and conversion unwraps remain. No unconditional ordering or retained-value assumption was added. Unused generic callback methods remain in scope and still have obligations.
* **Generated POD methods.** The checker reports unsupported associated functions in zerocopy-generated raw-pointer projections. The diagnostic explains that raw pointer dereferences are not allowed without `allow_raw_deref=ok`. This is an unsupported-feature diagnostic, not a crash. No trust/ignore exclusion or raw-dereference relaxation was applied. Other pointer/zerocopy effects also remain.
* **Formatting helpers with argument conditions.** The Rust derive helpers are not merely FMT effects: `debug_struct_fields_finish` unwraps parsed field names (`library/core/src/fmt/mod.rs:2637`), and `debug_c_like_enum_write_str` unwraps a string slice (`:2669`). The new FMT contracts do not cover these helpers. Their string/field conditions have not been expressed and proved at generated calls.
* **Other external and transitive effects.** BTreeMap comparisons/allocation, spin guardians, Once poisoning, waiters/wakers, VM I/O, error conversion, generic bitflags methods, and kernel callbacks retain diagnostics. No blanket trait-totality contract was used to erase them.

The unfiltered run also caught {c['caught_failures']} internal failures outside the requested scope and solver failures remain visible in the raw output. No target crash was caught: `{c['caught_target_failures']}`. Existing outside-module trusted/ignored items were inherited unchanged, not newly justified here.

## What changed and what Flux checked

`SemBuf` carries its semaphore index as a refinement. `PendingOp` carries the semaphore count, an explicit `_num_sems` witness field, and a vector whose element indices are below that count. Its constructor validates every operation and constructs the refined vector in the original order. `SemSetInner` ties the fixed semaphore-array length and both queues' element types to one count. `SemaphoreSet` ties its existing count to the locked inner value.

The queue-index checks in `PendingOp::blocker`, `do_smart_wakeup_zero`, and `perform_atomic_semop` have no remaining bounds/refinement diagnostic in the final run. This is a checked local value result conditional on the library contracts, **not a claim that every effect of these functions or their callers is panic-free**. The constructor and field interfaces establishing the relations remain checked, not trusted.

The cursor contract states exactly that `current()` is Some iff the cursor has a current node, and that `remove_current_as_list()` then returns a one-element list. The next cursor's presence is left unconstrained. `front()` on that list is therefore Some. This correlation is **assumed from the library source** under the ledger entries for CursorMut/current/remove and LinkedList/front; it is not a kernel invariant assumption.

The crucial iterator contract is `core::iter::IntoIterator::into_iter<I: Iterator>`. The Rust body at `library/core/src/iter/traits/collect.rs:322` returns `self` without invoking user iterator code. `assume_parametric(I)` preserves nested element refinements through the implicit `for`-loop conversion. Before this contract, the checker trace showed those refinements being lost. Library parametricity assumptions are listed as library contracts, not as proved library implementations.

The pending-count filters were rewritten as explicit iteration and pattern matches. Semaphore allocation and syscall input collection use length-controlled loops. The latter proves the 500-operation bound at the internal `sem_op`/`PendingOp::new` calls; syscall entry points still accept unrestricted inputs and perform the original checks. Vector growth contracts require a proved capacity/byte-size bound; allocation success and nonpanicking allocator callbacks remain declared assumptions.

The new validated vector introduces allocation/copy work and the pending-operation witness adds a stored word. “Behavior-preserving” here refers to results, ordering, errors and locking under the allocation-success model; it does not claim identical allocation behavior or memory cost. No performance measurement was made.

## Trust ledger and its limits

`trust-ledger.json` contains {len(led)} source-reviewed new or strengthened records, each with category, tier, exact contract text, citation, unmodelled condition and `used_by`. `used_by` counts starting diagnostics conservatively attributed to that contract; several contracts can support the same obligation, so these counts must not be summed as unique diagnostics. Zero means no individual starting diagnostic was credited, not necessarily that the contract is unused.

| Category | Records |
|---|---:|
'''
for k in ['LIB','OSTD','CTX','FMT','GEN','INV']:text+=f'| {k} | {cat[k]} |\n'
text+='\n| Tier | Records |\n|---|---:|\n'
for t in [1,2,3]:text+=f'| {t} | {tiers[t]} |\n'
text+='''
These counts exclude inherited specifications, which remain active. `inherited-spec-inventory.json` preserves their complete source text and hashes; `baseline/active-inherited-exclusions.json` lists the 589 inherited exclusions outside this module. **Those inventories are not a substitute for the requested source-audited per-item ledger, so A3 is not claimed.** This experiment also does not repair inherited verifier gaps concerning Drop/function-pointer effects, nor establish memory safety, termination, no aborts, or allocation availability.

Citations beginning `library/` resolve below `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/`; `ostd/` and `kernel/` resolve below `/root/no-panic-tools/aster-exp8/`.

## What a kernel developer would have to review

* **Fix proposal:** `IpcIds` now stores `max_id`; `insert_at` returns EINVAL before allocation when the ID exceeds this table's configured capacity. Previously, an internally supplied globally valid but locally oversized ID could reach the bitmap bounds panic. Current namespace callers already derive bounded IDs; no syscall-reachable panic is asserted. This proposal is applied only in the clone. It compiles, but no runtime regression test or complete allocator proof was performed.
* **CTX entries:** `ostd::sync::Mutex::lock`, `RwMutex::read`, and `RwMutex::write`. The caller must be permitted to sleep; contention requires a current task, initialized scheduler, and nonpanicking scheduler callbacks. The documented bootstrap exception does not establish contended bootstrap safety. These conditions were declared, not established by whole-program analysis.
* **INV entries:** none added. The unresolved allocator and generated atomic-state obligations still require review and proof; their absence from the ledger does not hide them from the diagnostics.
* **Other review:** the extra queue allocation/witness field, the generic allocator effects in GEN records, the formatting/sink effects in FMT records, and the unfinished inherited trust audit.

## Cost and starting diagnostic disposition

Counts are relative to the copied `aster-exp6` working state, not Git HEAD. Physical nonblank Rust diff lines are counted; braces and layout changes count, comments and Flux attributes do not count as executable lines.

| Kernel annotation kind | Added lines |
|---|---:|
'''
for k,n in cost['annotation_lines_by_kind'].items():text+=f'| {k} | {n} |\n'
text+='\n| Executable diff category | Lines |\n|---|---:|\n'
for k,n in cost['nonblank_executable_diff_lines'].items():text+=f'| {k} | {n} |\n'
text+=f'''
The final scoped kernel contains 37 annotation lines in total: 18 signatures, 8 field refinements, 6 conditional effects, 4 refined-by declarations, and 1 invariant. Of those, 16 were inherited. Dependency-path rewiring and external spec additions are separate from the incremental kernel-line counts. There were **{cost['flux_runs']} Flux invocations**, totalling **{cost['flux_wall_seconds']:.3f} seconds** of subprocess wall time, including integration failures and supplementary probes. There was one unfiltered whole-crate run ({m['wall_seconds']:.3f} seconds) and one ordinary check ({normal['wall_seconds']:.3f} seconds). Each run has a metrics JSON. Final target size: **{cost['target_bytes']} bytes ({cost['target_bytes']/10**9:.3f} GB)**, below 3 GB.

| Technique applied to a starting diagnostic | Records |
|---|---:|
'''
for k,n in tech.items():text+=f'| {k} | {n} |\n'
text+='''
All 227 starting attributed records have individual dispositions in `diagnostic-disposition.json` and `.md`. Matching uses owner plus canonical callee/message and preserves multiplicity. Unclassified absences are not credited as proofs; final diagnostics that did not occur in the initial set remain in the final residual inventory.

## Supplementary vacuity probes

These are not clean-module negative controls and do not satisfy A7. A may-panic call diagnostic at the assertion counts as rejection; these probes do not establish consistency of the entire trust set. Each inserts `assert!(false)` in one function, checks the selected definition, records a diagnostic at that assertion, and restores the file in a finally block. Source hashes after restoration are recorded in `vacuity/results.json`.

| Probe | Function | Rejected at the assertion |
|---|---|---|
'''
for x in v:text+=f"| {x['label']} | `{x['function']}` | {x['detected']} |\n"
text+=f'''
## Exact final evidence and reproduction

Working clone: `/root/no-panic-tools/aster-exp8`; previous clone: `/root/no-panic-tools/aster-exp6` (not modified). The original kernel worktree was not modified outside this output directory. No network installs, commits, pushes, or stashes were performed.

Final invocation:

```text
{' '.join(m['command'])}
FLUXFLAGS={m['flags']}
```

`kernel/.flux/config.toml` was empty for FINAL. `logs/FINAL/invocation.json` captures all actual driver arguments, including `-Fno-panic=true`, `-Fcheck-overflow=lazy`, verification and full compilation, with no inclusion/trust filter. `CARGO_NET_OFFLINE=true`, `CARGO_INCREMENTAL=0`, `VDSO_LIBRARY_DIR=/root/linux_vdso`, build-std variables and target flags are set in `scripts/check.py`. The run exited **{m['exit_code']}**. Launch memory was 28 GiB available; the runner separately enforced the 9 GiB minimum. Only one full run was launched.

`changed-source.sha256` hashes every changed clone/source-spec file. `patches/round3.patch` is the diff against the clone's starting working state; `patches/specs.patch` covers spec changes. HEAD-relative starting/final patches are also retained, to make the inherited dirty state explicit. The ordinary-build log and all Flux logs are retained; raw compiler diagnostics are gzip-compressed.

```sh
python3 scripts/check.py RECHECK filtered
python3 scripts/check.py ORDINARY normal
python3 scripts/check.py FINAL-RECHECK full
```

Rechecking can reproduce failures; these commands are not claimed to produce a clean module. The report is deliberately an incomplete result rather than a weakened acceptance claim.
'''
(OUT/'REPORT.md').write_text(text)
