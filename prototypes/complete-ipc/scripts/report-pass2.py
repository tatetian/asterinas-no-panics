#!/usr/bin/env python3
import json,collections,datetime
from pathlib import Path
OUT=Path(__file__).resolve().parent.parent
load=lambda p:json.loads((OUT/p).read_text())
c=load('logs/cost-final.json');l=load('logs/ledger-counts.json');full=load('logs/P2-FULL2-counts.json');fm=load('logs/P2-FULL2-metrics.json');normal=load('logs/P2-NORMAL-metrics.json');controls=load('negative-pass2/results.json');tech=load('logs/round3-technique-counts.json');p2tech=load('logs/pass2-technique-counts.json')
def table(headers,rows):return '| '+' | '.join(headers)+' |\n|'+'|'.join('---' for _ in headers)+'|\n'+''.join('| '+' | '.join(str(v) for v in r)+' |\n' for r in rows)
inherited=l['by_scope']['inherited-outside-module']
catrows=[(k,l['active_and_module_by_category'].get(k,0),inherited if k=='INV' else 0,l['by_category'][k]) for k in ['LIB','OSTD','CTX','FMT','GEN','INV','DERIVE']]
annrows=[(k,v,c['scoped_annotation_lines_round3_added'].get(k,0),c['scoped_annotation_lines_pass2_added'].get(k,0)) for k,v in c['scoped_annotation_lines_final'].items()]
control_desc={'N1-outer-bound':'Outer duplicate-check loop: < becomes <=','N2-inner-bound':'Inner duplicate-check loop: < becomes <=','N3-setval-unwrap':'setval bounds error becomes unwrap','N4-get-unwrap':'get bounds error becomes unwrap','N5-semop-id':'Invalid syscall ID error becomes unwrap','N6-count-limit':'Remove SEMMSL constructor limit','N7-queue-index':'Allow semaphore index equal to array length','N8-divisor':'Use sem_num as possibly-zero divisor','N9-allocator-capacity':'Remove insert_at capacity guard','C1':'assert!(false) in PendingOp::new','C2':'assert!(false) in PendingOp::blocker','C3':'assert!(false) in perform_atomic_semop','C4':'assert!(false) in SemaphoreSet::new','C5':'assert!(false) in SemaphoreSet::num_sems'}
rows=[(r['label'],control_desc[r['label']],r['counts']['primary'],r['counts']['owned'],'rejected' if r['detected'] else 'MISSED') for r in controls]
metrics=[(p, json.loads(p.read_text())) for p in (OUT/'logs').glob('*-metrics.json')];oldest=min(p.stat().st_mtime-m['wall_seconds'] for p,m in metrics);end=datetime.datetime.fromisoformat(c['completed_utc']);span=end.timestamp()-oldest
s=f'''# Round 3: System V IPC conditional completion

## Results against A1–A8

**A1 and A7 are achieved.** The final unfiltered whole-crate run has **0 diagnostics with primary span in IPC and 0 diagnostics owned by IPC, including generated code**. All **9 seeded defects and 5 false assertions** are rejected when introduced individually into that clean module. The ordinary kernel check passes.

This is completion under the explicit trust ledger, not an unconditional panic-freedom proof. There are **2 IPC invariant assumptions**, **53 unsafe derive-generated body exclusions**, and the inherited outside-module exclusions remain explicit.

| Criterion | Result | Evidence and qualification |
|---|---|---|
| A1 | Met | `P2-FULL2`: primary 0, owned 0; no target checker failures; {full['checked_target_bodies']} target body timing records. |
| A2 | Met under the explicit second-pass allowances | No handwritten IPC item is trusted/ignored. Exactly 53 generated DERIVE bodies and one smallest generated atomic conversion helper (INV) are excluded. These are not claimed checked. No IPC crash exclusion. |
| A3 | Complete trust accounting | Per-item active specs, both IPC invariants, all DERIVE bodies, and all {inherited} distinct inherited outside-module exclusions are in `trust-ledger.json`. The inherited exclusions are unproved obligations, not source-proved contracts. |
| A4 | Met subject to the two declared INV entries | Queue/count relations, allocator capacity/fresh/reserved-zero relations, indices, divisors and ordering preconditions are checked. No syscall input precondition was introduced. |
| A5 | Met, with nonzero INV | Atomic retained-value round trip and currently-allocated ID on free remain assumed. Both are isolated and counted. |
| A6 | Met | `P2-NORMAL`: kernel's nightly-2026-11-16, exit {normal['exit_code']}. |
| A7 | Met | 9/9 defects and 5/5 false assertions rejected; each source restored and its hash checked. `P2-RESTORED` is clean afterwards. |
| A8 | Recorded | Cost, per-starting-diagnostic disposition, exact commands, source hashes and patches below. |

`REPORT-pass1.md` preserves the first pass unchanged. Its 97 primary / 174 owned residuals are now closed, excluded under an explicit permitted entry, or removed by pruning unused generated API. Across all of Round 3 the starting counts were 142 primary / 227 owned; every one of those 227 records has a disposition.

## What was proved, assumed, and excluded

The first pass's queue proof is retained: `SemBuf` carries its semaphore index; `PendingOp` carries the semaphore count and a vector of indices below that count; `SemSetInner` ties the semaphore-array length and both pending queues to the same count. Checked constructors validate and build those values. Indexed container contracts preserve the element refinements across storage and iteration. Cursor presence and one-element removal results come from cited library contracts.

The second pass gives the separate `IdAlloc` crate a capacity/floor/fresh model. Fresh construction makes `alloc_specific(0)` return Some; reserving zero establishes floor one. Automatically allocated IDs are at least that floor and below capacity. `IpcIds` ties capacity to `max_id + 1`. Its two scalar qualifiers are proof-search hints, not axioms. Converting the constant upper bound to its literal value avoids an unevaluated-const identity mismatch. The checked range guards establish the allocator's input bounds. The single remaining allocation-membership assumption is on `free`, shared by its three release sites.

`AtomicStatus` generates only the new/load/store API actually used in this tree. The four unused swap/compare_exchange/update/try_update methods are removed. Load rejects Release/AcqRel and store rejects Acquire/AcqRel through explicit preconditions, proved at constant-ordering call sites. The private `decode_stored` helper is trusted only under the stated valid-Status encoding invariant. The other generated methods remain checked.

The zerocopy provider is vendored from the already cached 0.8.54 source. Only `project`, `raw_from_ptr_len`, and `pointer_to_metadata` bodies generated for SemBuf, IpcPerm, and SemidDs receive trusted attributes: **41 projections and 12 layout methods**, 53 bodies covering 59 starting diagnostics. Each is individually recorded under DERIVE with macro/type/method identity. No raw-dereference relaxation or handwritten-body exclusion was used.

Derived formatting helpers have FMT contracts. Their unmodelled conditions include the exact derive name-string/field-count and enum string-offset guarantees required by the pinned implementation, as well as field/sink effects. Generic map comparison, conversion, hashing, iteration, allocation and destruction effects are explicit GEN conditions. Kernel callback effects in `IpcIds` and `with_sem_set` remain checked; `with_checked` exposes the validator and operation as direct separately bounded callbacks under the same read guard. Syscall accessor function items are expressed as closures. Bitflags generation has an explicit bounds guard, direct str comparison, and named generic forwarding helpers; its retained generated bodies remain checked.

VM value I/O constructs its exact-size buffer internally and returns errors for short transfers. The declared remaining bound concerns the concrete trait methods and Pod operations; no fictitious caller buffer-length condition is imposed. Context-dependent locks, waiter creation and wakeups remain CTX contracts.

The inherited pointer/allocator/task spec modules and unused iterator adapters were disconnected from the active spec crate during the audit. The unused Enumerate counter postcondition was inaccurate on None. The active Range size model was corrected for reversed ranges. Both a filtered and an unfiltered run were repeated after these changes; neither produced IPC diagnostics.

## Trust ledger totals

Counts include external type and associated-refinement model items as well as functions. Integer and atomic macro instantiations are separate records. The active specification/module column includes **699 records**; the extra {inherited} records describe unchanged exclusions outside IPC, conservatively classified INV and explicitly scoped as inherited. The original inventory contains 589 rows; two duplicate historical trusted-to-ignore records for the same macro-generated methods were merged. This distinction prevents their assumptions from disappearing while keeping the two IPC invariants identifiable.

{table(['Category','Active specs + IPC','Inherited outside IPC','Total'],catrows)}
{table(['Tier','Active specs + IPC','Inherited outside IPC','Total'],[(i,l['active_and_module_by_tier'].get(str(i),0),inherited if i==2 else 0,l['by_tier'].get(str(i),0)) for i in [1,2,3]])}
There are **{l['total']} ledger records in total**, including **{l['by_category']['INV']} INV records: 2 for IPC and {inherited} inherited outside-module exclusions**. The latter are verification bypass records with their original crash/unsupported-feature/timeout signatures; no claim is made that their bodies satisfy their contracts. There are 53 DERIVE records. `trust-ledger-audit.md` explains the schema, source audit, inactive specs, model boundary and attribution limits.

`used_by` is a conservative per-contract credit, not an additive count of distinct diagnostics. Several contracts can support one obligation. Projection diagnostics lack a body owner, so their disposition rows list the candidate bodies at the macro invocation; the 53-body exclusion manifest itself is exact. Source locations resolve below the pinned rust-src directory or the exp8 clone unless absolute.

## Negative controls on the clean module

The prerequisite was the completed, unfiltered `P2-FULL2` run, with both counts zero and no target checker failures. Every experiment then checked the entire filtered IPC module, not just the edited function. No kernel with a seeded defect was executed. Patches, actual diagnostics and before/restored SHA-256 hashes are in `negative-pass2/`.

{table(['Control','Change','Primary','Owned','Result'],rows)}
The five false assertions were rejected at the inserted assertion lines. These probes demonstrate non-vacuity at those five functions; they do not constitute a consistency proof for the entire trust set. All 14 mutations were restored in finally blocks. The final restored filtered check again has primary 0 / owned 0.

## Cost

The following counts cover the scoped handwritten kernel files, relative to the copied exp6 state. They count physical annotation lines; multiline qualifier blocks count all their lines. Generated provider edits are listed separately.

{table(['Annotation kind','Final lines','Added in Round 3','Added in pass 2'],annrows)}
{table(['Executable diff classification','Nonblank lines'],c['scoped_executable_diff_lines'].items())}
The atomic macro additionally has two generated ordering-signature attributes and one trusted-helper attribute. The zerocopy provider has one trusted-attribute template applied to the 53 listed generated bodies; these are separate from the handwritten kernel annotation counts.

These executable counts include braces and layout changes but exclude comments, blank lines and Flux annotations. They are additions/removals, not an estimate of semantic complexity. `logs/executable-line-manifest.json` lists every counted line. The single behavior-changing proposal contributes the max-id storage and `insert_at` capacity guard; the `remove` guard returns the existing missing-ID error for IDs that cannot be present.

{table(['Macro provider source','Added code lines','Removed code lines'],[(p,v.get('added',0),v.get('removed',0)) for p,v in c['macro_provider_nonblank_code_diff_lines'].items()])}
The zerocopy counts compare with the cached upstream crate, excluding the unchanged vendor import. Bitflags and atomic generation changes preserve executed IPC behavior; removal of unused AtomicStatus methods restricts generated API. No allocation/performance equivalence is claimed: the first pass added a validated vector and a count witness.

There were **{c['flux_runs']} Flux invocations** across Round 3, including failed integration runs and controls, with **{c['flux_wall_seconds']:.3f} seconds** of summed subprocess wall time; **{c['full_runs']} were unfiltered whole-crate runs**. There were {c['normal_runs']} ordinary checks, totalling {c['normal_wall_seconds']:.3f} seconds. Pass 2 elapsed wall time through artifact collection was {c['pass2_elapsed_seconds']:.1f} seconds. The interval from the earliest logged Round 3 check to artifact collection was approximately {span:.1f} seconds (derived from log timestamps, including idle time). Final target size was **{c['target_bytes']} bytes ({c['target_bytes']/1e9:.3f} GB)**, below 3 GB.

## Disposition of starting diagnostics

The table gives one technique for each original owned diagnostic, preserving multiplicity. The pass-2 column accounts for the first report's 174 residuals. Individual rows and ledger links are in `diagnostic-disposition.json` and `diagnostic-disposition-pass2.json`.

{table(['Technique','Round 3 starting records','Pass-2 starting records'],[(k,v,p2tech.get(k,0)) for k,v in tech.items()])}
All 227 records are accounted for. The 59 DERIVE-covered diagnostics and 13 diagnostics in removed generated API are **not proof successes**. Composite atomic entries explicitly include the remaining INV assumption.

## What a kernel developer would have to review

* **Fix proposal (one):** retain `max_id` and reject `insert_at(id)` with EINVAL when the globally valid ID exceeds this table's local capacity. The former implementation could index outside the bitmap for internal API misuse. This is applied only in the clone; no syscall-reachable exploit or runtime regression result is claimed.
* **IPC INV 1:** `AtomicStatus::decode_stored` assumes the atomic contains only encodings produced from valid Status values. Review the private storage and all writers; the round trip is not modelled by Flux.
* **IPC INV 2:** `id_alloc::IdAlloc::free` assumes the ID is currently allocated, including error-path rollback. Bounds and zero reservation are proved; the map/bitmap membership relation is not.
* **CTX (six):** Mutex lock and RwMutex read/write need a permitted blocking context and, when contended, a current task and initialized scheduler. SpinLock needs a nonpanicking guardian and valid initialized CPU-local nesting state. Waiter creation needs a current task; wakeup needs initialized scheduler/CPU state and nonpanicking callbacks.
* **Other conditional effects:** Once must not already be poisoned, its relaxation strategy must not panic, and its initializer has a checked closure effect. Review GEN/FMT conditions, allocation success, and the exact derive-generated exclusions. Review the added queue allocation/witness, generic helper refactoring and generated API restriction.
* **Inherited outside scope:** the {inherited} bypass records remain unproved. They are visible in the ledger rather than silently incorporated into a whole-kernel proof claim.

## Exact final evidence and reproduction

Working clone: `/root/no-panic-tools/aster-exp8`. Target: `/root/no-panic-tools/target-flux8`. The preserved exp6 clone and original kernel worktree were not edited. All outputs are in this requested output directory. No network installation, commit, push or stash was performed. Available memory was checked before each full run; `P2-FULL2` launched with 26 GiB available, above the 9 GiB minimum. Full runs were sequential.

Final unfiltered command:

```text
cargo +nightly-2026-11-23 flux check -p aster-core --target x86_64-unknown-none --message-format short
FLUXFLAGS={fm['flags']}
```

Working directory was exp8/kernel. `kernel/.flux/config.toml` was empty. `logs/P2-FULL2/invocation.json` records the actual driver arguments, including `-Fno-panic=true`, `-Fcheck-overflow=lazy`, `-Fverify=on`, and `-Ffull-compilation=on`, with no include filter. The command exited **{fm['exit_code']}** after **{fm['wall_seconds']:.3f} seconds**, because the remainder of the kernel has {full['compiler_error_records']} error records and {full['caught_failures']} caught checker failures. All caught failures are outside IPC; their exact owners are in `logs/P2-FULL2-caught.txt`. The requested module counts are both zero.

The runner sets `CARGO_NET_OFFLINE=true`, `CARGO_INCREMENTAL=0`, `VDSO_LIBRARY_DIR=/root/linux_vdso`, `CARGO_UNSTABLE_BUILD_STD=core,alloc,compiler_builtins`, and `CARGO_UNSTABLE_BUILD_STD_FEATURES=compiler-builtins-mem`. `RUSTFLAGS` is `--check-cfg cfg(ktest) -C no-redzone=y -C relocation-model=static -C target-feature=+ermsb`. The ordinary check uses nightly-2026-11-16 and explicit matching build-std options; its exact command is in `logs/P2-NORMAL-metrics.json`.

`changed-source.sha256` hashes the changed clone files and spec files. `final-inputs.sha256` hashes all tracked clone inputs, vendored inputs, config and specification files. No compiled source change was retained after `P2-FULL2`; the negative controls restored the recorded hashes. The ordinary and restored filtered checks confirm that retained state. The final configuration is empty again.

`patches/round3.patch` compares with the original exp6 working tree, including vendor additions; `patches/pass2.patch` compares with the captured first-pass state. `patches/specs.patch` and `specs-pass2.patch` cover specifications. `zerocopy-provider.patch` separates actual macro changes from vendoring; `vendor-final.tar.gz` contains the exact vendored tree. HEAD-relative patches retain the inherited dirty state explicitly. The Round 3 patch passed a forward apply check against exp6; the pass-2 patch passed a reverse check against the retained tree, and both spec patches passed forward checks against temporary baseline copies. `completion.json` and `logs/LATEST.json` identify the final evidence without overwriting the first pass's FINAL logs. Scripts, complete logs, compressed raw diagnostics, checked-body inventory and per-run metrics are retained.

```sh
python3 scripts/check.py RECHECK filtered
python3 scripts/check.py ORDINARY normal
python3 scripts/check.py WHOLE full
```

Whole-crate exit zero is not expected: the acceptance target is zero diagnostics owned by System V IPC under this explicit trust ledger, not completion of the rest of the kernel.
'''
(OUT/'REPORT.md').write_text(s)
print('REPORT.md written',len(s.split()),'words')
