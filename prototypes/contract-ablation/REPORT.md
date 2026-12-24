# Contract-library ablation and obligation ledger

The final contract library leaves **14,756/21,231 bodies clean (69.50%)**, up 665 bodies from the no-contract baseline. Diagnostics fall from 21,476 to **14,782** (31.2% fewer). No kernel proof annotations, new exclusions or runtime refactors were added.

These are zero-diagnostic measurements under a trusted library and inherited exclusions, not a panic-freedom theorem. S1/S2 used an overstrong imported iterator model; S3 removes it. S4/S5 use the corrected library. Known Flux soundness gaps remain.

## Curve and library size

| Stage | Change | Function schemas | Clean bodies | Clean % | Diagnostics | Tool diagnostics |
|---|---|---:|---:|---:|---:|---:|
| baseline-final | No contracts | 0 | 14,091 | 66.37% | 21,476 | 842 |
| S1 | Imported no_std core/alloc (historical) | 221 | 14,123 | 66.52% | 21,026 | 853 |
| S2 | T-total (historical) | 246 | 14,580 | 68.67% | 15,463 | 848 |
| S3 | Remove generic iterator assumptions | 239 | 14,581 | 68.68% | 15,512 | 846 |
| S4 | T-effect | 244 | 14,625 | 68.89% | 15,228 | 845 |
| S5 | T-cond | 291 | 14,756 | 69.50% | 14,782 | 845 |

The scope is 21,231 baseline bodies throughout. S1/S2 actually reach 21,221 body checks: ten Iterator implementations fail trait compatibility before a body marker. Those ten are recovered by exact HIR signature coordinates and counted open, never clean. S3–S5 reach all 21,231 body checks. Five new full Flux runs were performed; all other kernel probes were filtered and provide no whole-crate evidence.

Richer signatures expose obligations: refinement diagnostics rise from 1 at baseline to 1,817 in S1, even while unknown panic effects are discharged. Individual call effects can become precondition errors or be hidden by a tool failure. Stage deltas are therefore not simply counts of discharged panic sites.

## Residual and trust limits

A conservative triage partitions the 14,782 diagnostics into **4,401 candidate kernel/precondition/context obligations (29.8%)**, **1,590 source-audited total calls still lacking a usable contract/effect (10.8%)**, **845 explicit tool limitations (5.7%)**, and **7,946 unresolved external or indirect effects (53.8%)**. The last group can contain both genuine obligations and missing specifications. These are provenance categories, not verified reachability: this experiment establishes no new concrete kernel panic witness and cannot give a defensible percentage of actually reachable panics.

The final ledger has **11,416 distinct open panic-obligation records** plus **845 separate open tool-limitation records**, and one status row for every covered body. Diagnostic multiplicity is retained separately. Sink totals: S1=170, S2=245, S3=5,333, S4=4,639, S5=1,020, S6=9.

The per-module body/sink table is in [ledger-summary.md](results/ledger-summary.md); diagnostic categories per module and the top 40 files are in [residual.json](results/residual.json). Full precondition text and diagnostic details are in [ledger.jsonl.gz](results/ledger.jsonl.gz).

Source-defined functions: **3,203/6,104 clean (52.47%)**; generated functions: 11,395/14,969; statics: 158. The all-body percentage is substantially influenced by generated bodies. The unchanged seed excludes 974 functions and three static initializers; 560 physical trust/ignore attributes include macro templates and dependency sites. Exclusions are never counted as clean.

## Library accounting

Counts are physical Rust function declaration schemas, including signatures without explicit panic effects; macro templates count once. They are not expanded or monomorphized contract counts. Existing signatures upgraded with an effect are listed separately.

| Stage | flux-core | flux-alloc | stoic-core | stoic-ostd | Added schemas | Changed existing effects |
|---|---:|---:|---:|---:|---:|---:|
| S1 | 202 | 19 | 0 | 0 | 221 | 0 |
| S2 | 202 | 19 | 2 | 23 | 25 | 18 |
| S3 | 195 | 19 | 2 | 23 | 0 | 0 |
| S4 | 198 | 19 | 4 | 23 | 5 | 8 |
| S5 | 198 | 19 | 43 | 31 | 47 | 2 |

Final explicit effects: 148 no_panic declarations under their refined signatures and 43 no_panic_if declarations; 100 signatures have no explicit panic effect. A no_panic declaration with a precondition is not unconditionally total.

S3 removes seven function schemas plus stronger generic trait refinements and related type models. Final retained origins: S1: 214, S4: 5, S5: 47, S2: 25. Target crates: alloc: 22, core: 228, align_ext: 10, ostd: 29, bitflags: 2.

T-total includes OSTD logging level checks, record construction, guard borrows, lock constructors, Task::current, Arc Deref, slice IterMut::next and two bitflags iterator constructors. T-effect adds selected-arm Option/Result contracts, From/Into/residual effects and allocator-dependent Arc Clone. T-cond adds 22 atomic ordering contracts, slice copy length, six Duration methods, ten alignment methods and eight VM cursor methods; two existing Vec indexing effects are upgraded. Unmodeled generic iterator/equality/formatting effects and broad VM read/write operations remain open.

The trust ledger contains 720 entries: 159 extern blocks, 560 inherited kernel/vendor attributes, and one inherited trusted library helper. All extern blocks have citations. [trust-ledger.md](results/trust-ledger.md) summarizes each assumption; compressed JSON preserves full contracts. Block-level tier labels may mix old signatures and new effects; the stage-based accounting above is authoritative.

## MIR inference without this library

The reused completed unfiltered census run with `-Zalways-encode-mir` checks the same 21,231 bodies: 14,937 clean (70.35%) and 14,999 diagnostics. Audited-total diagnostics fall from 7,956 to 2,826: **5,130 removed (64.48%) by inference alone**. This is a separate no-library axis, not S6 or an additive improvement to S5. The combined configuration was not measured. Some total contracts can thus be avoided when dependency MIR is available; value refinements, conditional preconditions, callbacks and unavailable/unsupported bodies still require modeling. See [mir-reuse.json](results/mir-reuse.json).

## Validation and ratchet

Ordinary nightly-2026-11-16 aster-core compilation: exit 0; full command and log are in results/normal. Tiny whole-crate library controls accept 14 positive client functions and reject four negative clients (arbitrary conversion, generic Clone, unknown atomic ordering, unconstrained VM skip). The minimal infinite-iterator control rejects the imported model (exit 101) and accepts the repaired model (one body, exit 0). These checks validate modeling behavior and compatibility, not the kernel theorem.

The S3→S5 ratchet demonstration reports 13 new open IDs, 694 resolved IDs, 0 missing bodies and intentionally exits 1 if new IDs exist. All 13 new IDs belong to Vmar::remap: S3 reported only a solver timeout, while S5 emitted 15 diagnostics grouped into 13 obligations. This is newly visible evidence, not a demonstrated runtime regression. New open IDs require review even if the aggregate improves. Comparing S5 with itself passes. Synthetic checks exercise duplicate-span grouping, diagnostic multiplicity and line-independent IDs. [ratchet-S3-S5.json](results/ratchet-S3-S5.json) contains the actual ID lists.

The wiring patch is a git no-index diff against the seed state, touching only Cargo.lock, kernel/core/Cargo.toml and cfg-gated imports in kernel/core/src/lib.rs. Refactored runtime lines: **0**. No behavioral proposal patch is required because no runtime behavior was changed. Final retained results occupy approximately 25.2 MB and the target directory 1.78 GB; full scope/hash/resource checks are in [validation.json](results/validation.json).

## Tool problems

All diagnostic-level failures are retained per body in [tool-problems.json.gz](results/tool-problems.json.gz), with grouped counts in [tool-problems.md](results/tool-problems.md). They remain open; no new trusted/ignore exclusion was introduced. Additional setup limitations were cfg-based Cargo dependency resolution, exact extern generic/lifetime matching, specialized Arc<Global> Clone rejection, and duplicate anonymous-lifetime specs when splitting VM impl blocks. These were fixed in the library/wiring. The iterator compatibility repro is retained under repros/iterator-control. Known inherited Drop/function-pointer/async soundness probes are documented by the prior census; this experiment does not repair them.

## Detailed measurements

### Timing and body coverage

| Stage | Scope bodies | Body checks | Clean bodies | Clean % | Diagnostics | Wall seconds |
|---|---:|---:|---:|---:|---:|---:|
| baseline-final | 21231 | 21231 | 14091 | 66.37 | 21476 | 388.6 |
| S1 | 21231 | 21221 | 14123 | 66.52 | 21026 | 817.0 |
| S2 | 21231 | 21221 | 14580 | 68.67 | 15463 | 511.6 |
| S3 | 21231 | 21231 | 14581 | 68.68 | 15512 | 439.7 |
| S4 | 21231 | 21231 | 14625 | 68.89 | 15228 | 413.2 |
| S5 | 21231 | 21231 | 14756 | 69.50 | 14782 | 419.2 |

## Comparable diagnostic kinds

| Kind | baseline-final | S1 | S2 | S3 | S4 | S5 |
|---|---:|---:|---:|---:|---:|---:|
| assert | 193 | 168 | 168 | 171 | 171 | 171 |
| direct-panic | 280 | 275 | 275 | 276 | 279 | 279 |
| callee-conditional | 4124 | 2357 | 2370 | 2376 | 2379 | 2089 |
| callee-total | 7956 | 7584 | 2038 | 2041 | 1776 | 1590 |
| callee-unknown | 6778 | 6694 | 6665 | 6691 | 6664 | 6657 |
| dyn/indirect | 1302 | 1278 | 1280 | 1295 | 1295 | 1289 |
| refinement | 1 | 1817 | 1819 | 1816 | 1819 | 1862 |
| flux-internal | 842 | 853 | 848 | 846 | 845 | 845 |

## Final residual provenance

| Category | Diagnostics |
|---|---:|
| unknown external effect (unaudited or callback-dependent) | 6657 |
| unwrap/expect precondition | 1632 |
| audited total: missing contract/effect | 1590 |
| conditional library effect (contract missing) | 1514 |
| indirect/generic effect | 1289 |
| tool limitation | 845 |
| context: requires non-atomic context (ctx-assumption, open) | 575 |
| explicit panic | 279 |
| library bounds/length precondition | 176 |
| compiler assertion (bounds/division/etc.) | 171 |
| other library/refinement precondition | 45 |
| other refinement obligation | 9 |

Compiler assertions: assertion might fail: possible division by zero: 22, assertion might fail: possible out-of-bounds access: 145, assertion might fail: possible remainder with a divisor of zero: 4.

## Residual by top-level module

Counts below are diagnostics, including multiplicity; ledger-summary.md separately counts deduplicated sink records.

| Module | Diagnostics | Checks | Panic | Refinement | Conditional call | Total call | Unknown call | Indirect | Tool |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| arch | 241 | 0 | 2 | 16 | 10 | 25 | 119 | 3 | 66 |
| boot | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| context | 25 | 0 | 0 | 2 | 3 | 0 | 19 | 1 | 0 |
| device | 1021 | 15 | 6 | 110 | 111 | 91 | 506 | 49 | 133 |
| driver | 5 | 0 | 0 | 0 | 0 | 2 | 3 | 0 | 0 |
| error | 7 | 0 | 1 | 0 | 0 | 2 | 3 | 1 | 0 |
| events | 108 | 3 | 1 | 2 | 18 | 13 | 58 | 13 | 0 |
| fs | 4844 | 64 | 107 | 321 | 896 | 629 | 2209 | 424 | 194 |
| init | 56 | 0 | 1 | 9 | 6 | 2 | 33 | 3 | 2 |
| ipc | 219 | 3 | 0 | 12 | 28 | 12 | 98 | 25 | 41 |
| net | 1465 | 15 | 30 | 148 | 240 | 136 | 728 | 87 | 81 |
| power | 3 | 0 | 0 | 0 | 0 | 0 | 3 | 0 | 0 |
| process | 1606 | 15 | 56 | 202 | 354 | 148 | 604 | 141 | 86 |
| sched | 234 | 12 | 5 | 16 | 30 | 24 | 107 | 40 | 0 |
| security | 211 | 1 | 0 | 13 | 27 | 24 | 132 | 12 | 2 |
| syscall | 2963 | 36 | 7 | 769 | 194 | 281 | 1156 | 349 | 171 |
| thread | 174 | 0 | 0 | 28 | 26 | 34 | 78 | 8 | 0 |
| time | 288 | 2 | 3 | 22 | 30 | 55 | 137 | 28 | 11 |
| util | 505 | 1 | 8 | 108 | 39 | 33 | 228 | 44 | 44 |
| vdso | 79 | 1 | 2 | 14 | 7 | 6 | 34 | 1 | 14 |
| vm | 728 | 3 | 50 | 70 | 70 | 73 | 402 | 60 | 0 |

## Top 40 files

External macro coordinates are mapped to the outermost aster-core expansion when available. Counts retain diagnostic multiplicity.

| File | Diagnostics |
|---|---:|
| kernel/core/src/context.rs | 601 |
| kernel/core/src/process/signal/c_types.rs | 306 |
| kernel/core/src/syscall/mod.rs | 249 |
| kernel/core/src/syscall/arch/x86.rs | 246 |
| kernel/core/src/fs/fs_impls/exfat/dentry.rs | 211 |
| kernel/core/src/fs/fs_impls/ramfs/fs.rs | 188 |
| kernel/core/src/fs/file/file_table.rs | 187 |
| kernel/core/src/net/socket/util/ioctl.rs | 184 |
| kernel/core/src/fs/fs_impls/exfat/inode.rs | 174 |
| kernel/core/src/device/fb.rs | 159 |
| kernel/core/src/fs/fs_impls/cgroupfs/systree_node.rs | 157 |
| kernel/core/src/vm/page_cache/vmo/mod.rs | 153 |
| kernel/core/src/fs/fs_impls/ext2/super_block.rs | 149 |
| kernel/core/src/device/misc/tdxguest.rs | 145 |
| kernel/core/src/fs/vfs/path/mount.rs | 139 |
| kernel/core/src/arch/x86/ptrace.rs | 132 |
| kernel/core/src/vm/vmar/vm_mapping.rs | 131 |
| kernel/core/src/fs/fs_impls/ext2/xattr.rs | 108 |
| kernel/core/src/fs/fs_impls/virtiofs/inode/ops.rs | 108 |
| kernel/core/src/device/tty/termio.rs | 105 |
| kernel/core/src/arch/x86/cpu.rs | 95 |
| kernel/core/src/fs/fs_impls/ext2/block_group.rs | 95 |
| kernel/core/src/device/evdev/file.rs | 94 |
| kernel/core/src/net/socket/netlink/message/segment/header.rs | 94 |
| kernel/core/src/fs/vfs/path/dentry.rs | 87 |
| kernel/core/src/fs/fs_impls/ext2/inode/block_manager/block_ptr_tree.rs | 87 |
| kernel/core/src/syscall/statx.rs | 85 |
| kernel/core/src/security/tsm.rs | 83 |
| kernel/core/src/fs/fs_impls/virtiofs/inode/mod.rs | 80 |
| kernel/core/src/vdso.rs | 79 |
| kernel/core/src/fs/fs_impls/cgroupfs/controller/cpu.rs | 77 |
| kernel/core/src/fs/vfs/notify/inotify.rs | 76 |
| kernel/core/src/fs/fs_impls/cgroupfs/controller/mod.rs | 74 |
| kernel/core/src/ipc/semaphore/system_v/sem_set.rs | 74 |
| kernel/core/src/fs/vfs/path/mount_propagation.rs | 71 |
| kernel/core/src/ipc/semaphore/system_v/sem.rs | 70 |
| kernel/core/src/process/posix_thread/futex.rs | 70 |
| kernel/core/src/fs/fs_impls/ext2/inode/mod.rs | 69 |
| kernel/core/src/fs/fs_impls/overlayfs/fs/mount/options.rs | 69 |
| kernel/core/src/fs/fs_impls/ext2/fs.rs | 67 |

## Callee concentration

Counts include direct callees reported by Flux (including explicit panic helpers), not callee-less refinement or indirect diagnostics.

| Stage | Call diagnostics | Distinct callees | Callees for 50% | For 80% | For 90% |
|---|---:|---:|---:|---:|---:|
| baseline-final | 20440 | 1423 | 30 | 147 | 354 |
| S5 | 11904 | 1332 | 44 | 230 | 485 |

## Methodology and interpretation

This experiment changes only dependency/import wiring in a private copy of
`aster-seed`. It adds no kernel proof annotations, no new trusted/ignored kernel
items, and no runtime refactoring (zero refactored lines). The seed already
contains diagnostic-backed exclusions; “zero annotations” here means zero
**additional** kernel proof annotations, not a theorem without assumptions.

S1 and S2 retain an inherited iterator model later found overstrong; they are historical imported-model measurements, not sound proof evidence. S3 removes those assumptions before the effect (S4) and conditional (S5) tiers.

The measurement covers the entire compiled `aster-core` configuration on
x86_64-unknown-none, default features, without ktests. It does not cover every
architecture and conditional source branch. Only completed unfiltered traversals
are evidence for the curve. Filtered probes are retained as setup/debugging logs.

Flux is 94a2273 on nightly-2026-11-23. Ordinary compilation uses
nightly-2026-11-16. Assumptions are valid Rust/no UB, abundant memory, no stack
overflow, and wrapping release arithmetic (`check-overflow=lazy`). Cargo's Flux
profile still exposes debug assertions, as in the baseline; this is not a
separately measured release-profile theorem.

“Clean” means zero emitted diagnostics under Flux's model and the stated trust
base. The prior census probes demonstrate omitted external Drop, function-pointer,
and async effects. Consequently none of these percentages establishes an
unconditional panic-freedom theorem.

## Reproduction and scope

Run `python3 scripts/run.py replay-S1` (or another fresh label) against the matching
library snapshot and saved stage wiring; see `scripts/REPLAY.md`. Each completed stage retains `specs.tar.gz`, the command,
Flux invocation, timing data, and compressed raw diagnostics. `scripts/grow.py`
implements total/effect tier additions; `scripts/conditional.py` adds the
conditional tier. The final library and wiring patch are the delivered state. `scripts/repair_iterators.py` performs the S3 corrective ablation; `arc_effect.py` and `conversion_effect.py` extend the S4 effect tier; `align_conditional.py` and `vm_conditional.py` extend S5.
Stage snapshots, rather than rerunning mutation scripts on an already-mutated
library, are the authoritative replay inputs.

Cargo cannot resolve dependencies using `target.cfg(flux)`: the driver introduces
that cfg after Cargo resolves dependencies. The optional `flux-specs` feature is
therefore enabled only by Flux invocations, while Rust imports use `cfg(flux)`.
Ordinary builds do not activate these dependencies. This is the only wiring
adaptation from the requested cfg-dependent manifest shape.

The classification audit and HIR inventory are frozen in `results/inputs/`.
The census agent completed its MIR experiment and updated its callee audit during
this session. The updated baseline has 7,956 `callee-total` diagnostics, versus
7,862 in the earlier report, without changing the 21,476 emitted diagnostics.
Every stage uses the same updated classification.

## Library design and limitations

S1 imports the no_std upstream core/alloc port, conservatively removing several
panic effects: Option unwrap_or/and/or/ok_or, Result ok/err, and callback-only
Option/Result effects omit destruction of unused generic values or captures.
Their refined signatures remain. This correction is explicit in
`results/import-adjustments.md`; S1 is not the byte-identical original port.

The signal-specific AtomicU8 bound and the initialized-frame-allocator contract
from the earlier module experiment are not loaded. They are not general
whole-crate assumptions. No allocation is claimed to succeed merely because
allocation failure is outside scope: representable capacity/layout limits and
user callbacks remain separate concerns.

Formatting is not blanket-total: fmt builders can call arbitrary Debug, Display
and Write implementations. A useful model needs both argument and destination
panic effects, including derived formatting and erased trait-object dispatch.
The built-in FnOnce panic effect does not by itself express that whole protocol.
Similarly, generic conversion, residual conversion and equality cannot be made
total by naming their traits; their implementations can panic.

Ambient non-atomic context and current-task state cannot be justified by an
unconditional extern annotation. Sleeping-lock calls remain open and are marked
`ctx-assumption` in the ledger. The code currently carries no checked ghost
thread-context capability through these APIs. `Task::current` returns an Option;
asserting that it always returns Some would also be wrong in bootstrap context.

## Ledger semantics

`ledger.py` consumes captured JSON diagnostics, verbose checked-body markers,
summary/timings and the frozen census HIR body inventory. It rejects filtered or
incomplete traversals. One obligation row represents a unique
(function, source span, sink class); duplicate diagnostics retain a multiplicity
count and combined conditions. Every covered body also has a clean/open row. Ten S1/S2 iterator methods fail trait-signature compatibility before a body marker; their diagnostic owners are recovered from exact HIR signature coordinates and marked interface-rejected/open. Body checks and total covered bodies are reported separately.
Excluded bodies are not silently declared clean.

S1 = compiler assertion, S2 = explicit panic, S3 = standard-library/refinement
precondition or effect, S4 = OSTD/third-party effect, S5 = indirect/generic effect,
S6 = implicit/unclassified refinement condition. Explicit tool failures are separate open `limitation` records with `sink: null`, avoiding inventing a panic sink where Flux provides none. Flux does not emit a complete inventory
of implicit Drop/async/function-pointer sinks, so S6 is not a claim that those
missing obligations were enumerated. Conditions retain source snippets from
Flux's secondary precondition spans when available.

IDs are `def path + sink + ordinal`, never line numbers. They survive line-only
edits. Inserting/removing an earlier same-kind site or renumbering Rust impl
paths can shift IDs; the ratchet is a review mechanism, not a proof of semantic
correspondence across refactors. Different diagnostics at one span can collapse
into one ledger obligation. A changed condition can retain the same ID, so this prototype does not detect every semantic change to an existing obligation. The ratchet includes open limitations and also fails on lost body coverage when both inputs contain body rows (the plain-text ID baseline alone cannot check coverage). Keep raw diagnostic counts separate from ledger IDs.

`trust_ledger.py` extracts every extern block and kernel/vendor trust attribute,
including full contract text in compressed JSON. Counts of function **schemas**
refer to physical declarations: macro templates count once. They are not counts
of monomorphized instances or expanded macro-generated contracts. The census
exclusion coverage separately counts excluded bodies and physical attributes.

## Comparison with other censuses

The binary audit counts 4,960 panic call sites inside `aster_core` machine-code
functions, 706 with innermost source attributed to aster-core. It includes
inlined dependency checks and optimized reachable monomorphizations; one source
site can appear multiple times or disappear through optimization. The source
estimate of roughly 1,300 sites instead counts visible syntactic panic patterns,
missing hidden library preconditions and generated code. Flux checks generic and
generated bodies before those binary transformations and emits both proof
preconditions and unknown call effects. These denominators are fundamentally
different; none is a direct precision/recall oracle for another. A diagnostic is
an unproved obligation, not necessarily a reachable panic, and missing diagnostics
are not reliable evidence of absent panic sinks given the known soundness gaps.

## Iterator correction (S3)

The imported Iterator::next postcondition requires a finite size that strictly
decreases on every Some. Rust Iterator permits infinite and non-fused iterators.
The imported Enumerate::next additionally increments its ghost counter on None,
where the Rust implementation returns before incrementing it. Rather than
assuming those properties, S3 removes the generic Iterator method refinements
and the related generic adapter/range models. The associated-refinement
vocabulary remains available for the concrete slice Iterator/Windows contracts;
generic methods make no claims about those uninterpreted functions. Safe
IntoIterator identity and Vec length schemas remain.

A tiny unannotated infinite-iterator implementation fails the imported model's
postconditions, then passes after removal (one checked body, no trusted
or ignored clients). See `repros/iterator-control/README.md`. The removed source is
archived as `results/rejected-iterator-models.tar.gz`; it is not part of the final
active trust base. This is a conservative corrective ablation, not a claim that
every removed declaration was individually disproved.

Diagnostic counts are a visibility measure, not a count of proved or reachable
panics. A solver timeout or caught internal error can replace several ordinary
diagnostics in that body. Every such body remains open; no new exclusion hides
it. Zero-diagnostic body counts and the per-stage tool-failure list must be read
alongside histogram deltas.
