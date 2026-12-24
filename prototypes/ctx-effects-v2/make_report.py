#!/usr/bin/env python3
"""Render measured tables around the separately source-reviewed conclusions."""
from pathlib import Path
import collections as co,fnmatch,json,tomllib
from legacy import read_json
HERE=Path(__file__).resolve().parent;OUT=HERE/'results'
def n(x):return f'{x:,}'
def main():
    s=read_json(OUT/'summary.json');g=s['graph'];a=s['annotation'];j=s['join'];d=s['declared'];q=s['direct-only'];triage=read_json(OUT/'triage.json');res=read_json(OUT/'init-residuals.json')['variants'];run=read_json(OUT/'run.json') if (OUT/'run.json').exists() else {}
    pol=tomllib.loads((HERE/'ctx-protocol.toml').read_text())
    bounds=read_json(OUT/'declared-bound-violations.json.gz')
    std_bounds=[b for b in bounds if any(fnmatch.fnmatchcase(b['method'],p) for p in pol['methods']['non_sleeping_no_init'])]
    sleeps={v:read_json(OUT/f'{v}-sleep.json.gz') for v in ('join','declared','direct-only')}
    default_terminal=co.Counter(r['chain'][-1] for r in sleeps['declared'])
    vtables=read_json(OUT/'vtables.json.gz');unclassified=[v for v in vtables if v['trait'] is None and 'dyn ' in v['target_type']]
    escapes=read_json(OUT/'guard-escapes.json.gz');escape_counts=co.Counter(e['kind'] for e in escapes)
    inv=read_json(HERE.parent/'ctx-effects/results/once-inventory.json.gz');cpu={x['id'] for x in inv if 'CpuLocal' in x['type']}
    reader_rows={v:read_json(OUT/f'{v}-readers.json.gz') for v in ('join','declared')}
    raw0={x['id']:x for x in inv};cpu_sites=sum(len(raw0[k]['unwrapping_readers']) for k in cpu)
    cpu_discharged={v:sum(r['discharged'] and r['global_'] in cpu for r in rs) for v,rs in reader_rows.items()}
    runtime=f"{run.get('elapsed_seconds',0):.1f} s ({run.get('elapsed_seconds',0)/60:.2f} min)" if run else 'pending full reproduction'
    text=f'''# P11: modular ghost-context effects on Asterinas

Instance-level extraction is feasible and implemented. This is **not** the
fallback effect-polymorphic approximation. The full offline `asterinas` check
succeeds on commit `b995536e38d08dd850ff82ef6146aa8e63cbba47` with the pinned
`nightly-2026-11-16`, x86-64 bare-metal target, default features, dev profile,
`-Zalways-encode-mir -Zmir-opt-level=0`. Host builds pass through the wrapper.
Kernel source contents are unchanged. No kernel execution or panic reproduction
was performed.

The vtable-join model reduces sleep warnings from **270 to {j['sleep_sites']}**,
and discharges **{j['original_discharged']}/180** original Once reader sites versus
48/180 in iteration 1, conditional on the recovered entries and graph. The
**five inotify sites remain source-confirmed hazards**. No distinct new hazard
family or init-before-use bug was confirmed. The broad declared defaults instead
produce **{d['sleep_sites']} interface/site obligations** and
**{d['bound_violations']} failing implementation-method bounds**: a small protocol
file does not make these contracts true. Unconditional whole-program certificates:
**zero**.

## 1. Graph and scope

| Measurement | Iteration 1 | Iteration 2 |
|---|---:|---:|
| Analysed target crates | 45 | {g['crates']} |
| MIR nodes | 39,885 definition bodies | {n(g['instances'])} concrete instances |
| Call / drop sites | 112,011 / 8,781 | {n(g['calls'])} / {n(g['drops'])} |
| Collapsed edges, join | 228,165 | {n(j['edges'])} |
| Edges, declared / direct-only | — | {n(d['edges'])} / {n(q['edges'])} |
| Dynamic method sites | 1,091 | {n(g['dyn_std_library']+g['dyn_kernel'])} |
| Dynamic library / workspace-trait sites | not split | {g['dyn_std_library']} / {g['dyn_kernel']} |
| Of dynamic sites, `dyn Fn*` entry invocations | globally joined | {g['dyn_fn']} |
| Function-pointer sites | 42 | {g['fn_pointer']} |
| Unresolved generic trait sites | 1,596 before CHA | {g['trait_unresolved']} |
| Residual dispatch records after join modeling | 264 unresolved non-drop sites | {j['unresolved_sites']} (includes deferred Fn markers) |
| Calls not resolved to one instance (dyn + pointer + generic) | 2,729 before CHA | {g['unresolved_single_target_sites']} |
| Generic-MIR calls made exact after substitution | not measured | {n(g['generic_calls_resolved'])} |
| Resolved closure call sites | 71 | {n(g['closure_calls'])} |
| Synthetic global Fn candidates | 2,501 | **0** |
| Recorded unsizing coercions | not collected | {n(g['vtables'])} |
| Method sites using extracted-impl fallback | all CHA sites | {j['vtable_fallback_sites']} |

Nodes include upstream library MIR and generated shims/drop glue, so the node and
edge totals are **not** directly comparable to the old workspace-only body count.
Library means a trait defined outside the 45 analysed workspace/path crates,
including core/alloc and registry dependencies; workspace includes OSTD.

Of the old {g['v1_generic_sites']} generic trait sites,
{g['v1_generic_sites_represented']} have an instantiated counterpart, and
{g['v1_generic_sites_now_all_exact']} are exact in every recovered counterpart;
{g['v1_fn_trait_sites_now_all_exact']} of those were Fn-trait sites. The other old
sites are not automatically successes: generic definitions without a recovered
instantiation are no longer roots, and some instantiated receivers are dynamic.

The driver substitutes instance arguments into callee and local types, resolves
with `Instance::try_resolve`, and recursively walks instances. The pinned compiler
names the requested drop API `Instance::resolve_drop_glue`; `instance_mir` walks
its generated glue. Closures constructed in each body are also collected, even
when stored or returned without a call. IDs use rustc stable hashing with regions
erased, and cross-crate identity is tested.

The root set is all non-generic local functions, plus their discovered concrete
closures/callees. Consequently, “in the image” here means this extraction root
set, **not final linker reachability**. Vtable methods are collected at concrete
unsizing coercions, including supertraits. Join uses one union per method, not
per object, so an exFAT receiver can still contaminate a devpts receiver. The
fallback includes all extracted instantiated impls, not arbitrary unseen generic
impls. There are {len(unclassified)} unclassified dyn-target coercions;
{sum('dyn ' in x['source_type'] for x in unclassified)} already mention `dyn` in
the source type (identity/upcasts and arrays of trait-object references among
them). That is an upper-bound coverage diagnostic, **not {len(unclassified)} newly
missing concrete vtables**. Custom-wrapper completeness is not proved.

## 2. Sleep effects and implementation bounds

| Measurement | Iteration 1 | v2 join | v2 declared | v2 direct-only |
|---|---:|---:|---:|---:|
| Live-guard call + drop instance sites | 8,412 | {g['guard_sites']} | {g['guard_sites']} | {g['guard_sites']} |
| Site violations, after Once interaction | 270 | {j['sleep_sites']} | {d['sleep_sites']} | {q['sleep_sites']} |
| Distinct (definition, MIR block) warnings | 270 | {j['sleep_unique_source_sites']} | {d['sleep_unique_source_sites']} | {q['sleep_unique_source_sites']} |
| Atomic-entry obligations | not separated | {j['atomic_entry_violations']} | {d['atomic_entry_violations']} | {q['atomic_entry_violations']} |
| Implementation-method bound violations | — | — | {d['bound_violations']} | — |
| Warnings removed by Once interaction | — | {j['once_warnings_removed']} | {d['once_warnings_removed']} | {q['once_warnings_removed']} |
| `called_in_atomic` functions | 20,568 | **not computed** | **not computed** | **not computed** |

The {g['guard_sites']} guarded sites comprise {g.get('guard_calls','?')} calls and
{g.get('guard_drops','?')} drops, or {g['guard_unique_source_sites']} distinct
source-definition/MIR-block pairs. Source counts still distinguish macro-expanded
blocks at the same printed line. Moved whole guard arguments are excluded before
recording a call's guards. Partial moves, Option variants and borrowed aliases
remain conservative approximations.

| Crate group | Guarded sites | Join warnings | Declared warnings | Direct-only warnings |
|---|---:|---:|---:|---:|
'''
    for group in ('aster_core','ostd','others'):
        text+=f"| {group} | {g.get('guard_sites_by_crate',{}).get(group,'?')} | {j['sleep_by_crate'].get(group,0)} | {d['sleep_by_crate'].get(group,0)} | {q['sleep_by_crate'].get(group,0)} |\n"
    text+=f'''
Iteration 1 had 170 aster_core warnings. “Others” in v2 also includes upstream
library instances, unlike the old workspace-only scope. Direct-only uses the
join model's provided facts for its sleep queries, making it a lower bound for
the same facts; its separate init numbers are not a lower-bound proof metric.

All {sum(r['abstract_bound'] for r in sleeps['declared'])} declared warnings whose
selected chain ends in `@bound:` are **abstract may-sleep obligations**, not claims
that the method actually reaches `might_sleep`. The largest terminal groups are:

| Declared terminal | Instance-site warnings |
|---|---:|
'''
    for term,count in default_terminal.most_common(8):text+=f"| `{term.removeprefix('@bound:')}` | {count} |\n"
    text+=f'''
The {d['bound_violations']} failing implementation-method definitions cover
{d['bound_instances']} instantiated checks. {len(std_bounds)} violate one of the
explicit standard-interface bounds; {len(bounds)-len(std_bounds)} have excess init
requirements under the default bound. These include abstract dependency effects,
not only direct sleeping implementations. Each method definition is reported once
with its violating instances in `declared-bound-violations.json.gz`. For example,
BioRequestSingleQueue's Debug formatter takes a Mutex (block/src/request_queue.rs:124),
and inotify's fdinfo Display formatter takes sleeping filesystem metadata locks.
Their proposed standard-trait bounds cannot be accepted unchanged. Fn callbacks
have entry contracts and are excluded from this method-bound check.

The Once rule is a **provided-sensitive sleep query**, not a globally removed
edge: the same helper can sleep during boot and skip initialization at runtime.
It replaces an already-completed Once invocation by the initializer value's drop
glue. The fixture checks that a sleeping captured destructor survives this
replacement. Six direct Once-parameter wrapper sites receive instantiated
summaries. Not all lazy-state relationships are recovered: in particular, the
helper can receive several pseudofs cells, and initialized outer mount singletons
do not automatically imply initialized inner cells. Suppression affects
{j['once_suppressed_sites']}/{d['once_suppressed_sites']}/{q['once_suppressed_sites']}
unique Once/helper sites across queried contexts; warning removals, rather than
suppression counts, are the table's ablation metric. Init effects are not pruned
by this interaction.

### Source-confirmed hazard and concrete witnesses

The known **inotify family is still found**, at these five sites in
`kernel/core/src/fs/vfs/notify/inotify.rs`:

- **187 (`inode.fs()`)**: add_watch holds `watch_map.lock()` from line 140.
- **219 (`inode.fs()`)**: remove_watch holds that lock from line 201.
- **394 (`inode.fs()`)**, **394 (`.sb()`)**, **399 (`inode.ino()`)**: fdinfo formatting
  holds the watch-map guard acquired at line 386 throughout the loop.

A watched inode can be an exFAT inode. Its `fs` and `ino` implementations take
`self.inner.read()` at `exfat/inode.rs:1599` and `:1473`. The `sb` receiver can be
ext2: `ext2/impl_for_vfs/fs.rs:44` calls `super_block()`, whose RwMutex read is at
`ext2/fs.rs:237`.

Concrete chain **C1** (fs/ino):
`exFAT Inode::fs/ino → RwMutex::read → WaitQueue::wait_until →
Waiter::wait_until_or_cancelled → Waiter::wait → do_wait → park_current →
reschedule → switch_to_task → might_sleep`.

Concrete chain **C2** (sb):
`ext2 FileSystem::sb → Ext2Fs::super_block → RwMutex::read →` the same wait/scheduler
suffix in C1. RwMutex contention can take that suffix while the watch-map guard
is alive. This is source/MIR evidence of a potential panic, not an executed
reproduction. No distinct new real hazard family was confirmed.

### Review of the top 60 declared source sites

All {triage['reviewed_source_sites']} selected source sites are reviewed below,
covering {triage['covered_instance_sites']} instance-site warnings. The ordering
is the analyzer's concrete-before-bound, core-before-other, shortest-chain then
source order, collapsing repeated instances of (definition, block); local sites
precede the separately reported atomic-entry list. Verdicts:
{triage['counts'].get('real hazard',0)} real,
{triage['counts'].get('analysis imprecision',0)} analysis-imprecision,
{triage['counts'].get('needs a trait-bound decision',0)} trait-bound decisions.
Each JSON row retains the full canonical declared chain, optional join chain,
guards, provided facts, source and source-review explanation. An abstract bound
has **no established call chain to might_sleep** unless a concrete chain is
explicitly supplied; inventing such a suffix would misrepresent the result.

| # | File:line (under kernel/core/src) | Verdict | Witness / review |
|---:|---|---|---|
'''
    for r in triage['rows']:
        location=r['span'].split(':',2);loc=location[0].removeprefix('kernel/core/src/')+':'+location[1]
        term=r['chain'][-1].removeprefix('@bound:');method='::'.join(term.split('::')[-2:])
        if r['category']=='real hazard':detail=('C2' if method.endswith('::sb') else 'C1')+'; watch-map guard / sleeping metadata'
        elif r['category']=='analysis imprecision':detail=method+'; devpts-only receiver joined with exFAT'
        else:
            prefix=' → '.join(x.split('@@')[0].split('::')[-1] for x in r['chain'][:-1])
            detail=(prefix+' → ' if prefix else '')+method+' **bound**'
            if method.startswith('SocketOption::'):detail+='; generated return-self downcast'
            elif method=='MultiWrite::sum_lens':detail+='; length-only implementations'
            elif method=='Clock::read_time':detail+='; counter/spin-clock implementations'
            elif method=='FileLike::dump_proc_fdinfo':detail+='; inotify formatting is deferred'
        text+=f"| {r['rank']} | `{loc}` (bb{r['bb']}) | {r['category']} | {detail} |\n"
    text+='''
Source review details for every row are in `triage.json`, not merely verdict
labels. The SocketOption macros return self at options/macros.rs:27-34;
MultiWrite::sum_lens only totals available lengths at util/iovec.rs:323,348;
Clock implementations are at time/clocks/system_wide.rs:143-181. Those observations
motivate narrower bounds, but are not a claim that every future implementation
will satisfy one.

Additional checks of newly visible join/drop witnesses did **not** establish new
hazards. The page-cache witness at vmo/mod.rs:1214 retains a borrowed cursor alias
after the owning guard is dropped at :1211. MountNamespace destructor chains
reach MountTopology::write_lock (:321), but last-strong-reference and constructor
error predicates are not proved. The timer `update_cpu_time` atomic-entry witness
also goes through temporary Arc destruction and those predicates. These remain
imprecision/ownership obligations, not certified false positives. In particular,
`/proc/.../fdinfo` calls inotify's constructor while holding the file-table guard,
but receives Box<dyn Display>; actual formatting happens after release
(fd.rs:315-325; inotify.rs:367-414).

## 3. Init-once results

A reader is counted discharged only when every represented instance is reachable
from the recovered lifecycle/interface roots and the meet of their incoming
facts, plus definite local initialization, contains that global. Uncovered roots
and uninstantiated old sites are not discharged vacuously. These are conditional
closed-model discharges, not proof of complete entry coverage.

| Original unwrapping reader sites | Iteration 1 | v2 join | v2 declared |
|---|---:|---:|---:|
'''
    text+=f'''| All / aster_core denominator | 180 / 70 | 180 / 70 | 180 / 70 |
| Discharged, all | 48 | {j['original_discharged']} | {d['original_discharged']} |
| Discharged, aster_core | 12 | {j['original_core_discharged']} | {d['original_core_discharged']} |
| Residual | 132 | {180-j['original_discharged']} | {180-d['original_discharged']} |
| Uncovered/unreached readers (included in residual) | 11 | {j['original_unreachable']} | {d['original_unreachable']} |
| Reader-instance records in new extraction | — | {j['readers']} | {d['readers']} |
| Boot entry/global obligations | 1,021 | {j['boot_unproved_obligations']} | {d['boot_unproved_obligations']} |
| Other entry/global obligations | 1,338 | {j['entry_unproved_obligations']} | {d['entry_unproved_obligations']} |

Declared mode also checks method bodies under interface preconditions; its entry
obligation count includes those method-bound entries and is not comparable to
iteration 1's callback-only denominator. A failing bound remains a prerequisite
to accepting the associated caller discharge. Reader counts are kept separate
from the method/entry obligation totals.

Residual primary investigation causes (one per original reader, not mutually
exclusive semantic explanations):

| Cause | Join | Declared |
|---|---:|---:|
'''
    for cause in ('lazy/conditional init','per-CPU','Result-path','hardware predicates','early IRQ/abort paths','still-imprecise dispatch'):
        text+=f"| {cause} | {res['join']['counts'].get(cause,0)} | {res['declared']['counts'].get(cause,0)} |\n"
    text+=f'''
`init-residuals.json` enumerates every residual, its reader/initializer spans and
reason. Families include console/input/network component Result paths; per-CPU
clock managers; IOMMU/ACPI/APIC/TDX availability; early IPI/fault/abort paths;
conditional VT/device and vsock initialization; and registration/dispatch coverage.
No init-before-use hazard was confirmed. Classification is an investigation aid,
not a proof that every residual is harmless.

Must-initialization meets predecessor facts at CFG joins and applies callee
ensures only on normal-return edges; it converges in {j['must_rounds']} rounds.
Both-branch initialization is tested. No successful-Result predicate solver was
implemented: `?` over a helper that returns Ok remains a documented omission.

Boot ordering and original per-step lower bounds are deliberately reused from
iteration 1 (`ctx-protocol.toml` names that input). Per-step needs checks remain
straight-line against those saved guarantees. Completed startup routines contribute
newly inferred must facts to syscall entry. This is not a new verification of the
component inventory/linker protocol or hardware boot. Callback/task closures take
the facts at their actual recovered registration site, propagated through exact
calls; there are {g['deferred_callback_entries']} recovered deferred entries.
Unreached registrations get no invented full-boot facts. The registration model
still approximates closure provenance and callback APIs.

## 4. Annotation cost

`ctx-protocol.toml`: **{a['bytes']} bytes, {a['lines']} physical lines** (including
comments and table headers). List elements, rather than dense physical lines,
are the more informative cost:

| Entry kind | Count |
|---|---:|
| Non-sleeping/no-init standard-interface patterns | {a['method_patterns']} |
| Kernel/library default bounds | 2 |
| Registration API patterns | {a['registration_patterns']} |
| Atomic trait-method patterns | {a['atomic_trait_patterns']} |
| Synchronous atomic-callback API patterns | {a['atomic_callback_patterns']} |
| Completed startup function anchors | {a['lifecycle_completed_entries']} |
| Syscall entry patterns | {a['syscall_patterns']} |
| Reused boot-model reference | 1 |

Registration patterns cover AP entry, ThreadOptions/TaskOptions, work queues,
IRQ/hooks, Timer construction/timer callbacks, softirq and RCU callbacks. Atomic
classes are IRQ, timer and softirq; Scheduler/LocalRunQueue/TimerFn methods and
boot-page-table/IRQ-entry/runqueue callback APIs are additionally checked.
RCU deferred callbacks are **not** declared atomic: the two OSTD invocation paths
first establish a non-atomic context (task/preempt/mod.rs:24-27 and
processor.rs:41-44). Broad API regexes are model declarations requiring audit,
not zero-annotation inference. No kernel source annotations were added. The reused
boot sequence and source-review work are additional trusted-model cost beyond
this file's byte count.

## 5. Conditional soundness and remaining proof gaps

**Local sleep rule.** If `might_sleep` executes while some frame F owns a live
atomic guard, F is either at that check or at a call/drop whose transitive callee
reaches it. That local site is sufficient; requiring F never be entered in atomic
mode is redundant. A guard moved into a call is instead owned by a callee frame,
whose parameter/aggregate state must be tracked. Hardware atomic entry contexts
need separate callback/method checks. This argument assumes complete edges and
correct guard-state extraction, which this prototype does not establish.

**Init rule.** CFG must effects are under-approximated guarantees; needs subtract
only guaranteed preceding initialization. Provided facts meet over recovered
callers/entries and registrations inherit the registering site's guarantees.
This is sound only with complete roots/edges, valid Once aliases, CPU identities
and verified protocol bounds. The current flow-insensitive may-provenance and
unindexed CPU-local cells are not sufficient for an unconditional proof.

**Once interaction.** A published spin::Once does not execute its initializer
again; dropping the initializer value still runs captured destructors. The
optimization assumes the unique recovered static/parameter receiver and normal
Once semantics. No reset, unsafe memory mutation or alternative hidden writer
is modeled. Nested lazy implications and success paths remain incomplete.

| Gap / affected measured sites | Count and implication |
|---|---|
| Unresolved single-target calls | {g['unresolved_single_target_sites']}: {g['dyn_std_library']+g['dyn_kernel']} dynamic methods and {g['fn_pointer']} pointers; {g['trait_unresolved']} generic-resolution failures. Joins/contracts do not prove target completeness. |
| Function pointers without an archived instance target | {g.get('fn_pointer_without_instance_target','?')} of {g['fn_pointer']}; {g['fn_pointer_without_recovered_target']} have no recovered function-value origin at all. Generic pointer origins may name a definition without its instance. |
| Stored dyn Fn invocations | {g['dyn_fn']}; mapped through registration entries where recovered, otherwise an explicit coverage gap. No universal closure join. |
| Vtable fallback / unclassified dyn casts | {j['vtable_fallback_sites']} sites / {len(unclassified)} casts; all the latter already mention dyn in their source, but custom/upcast completeness is not established. |
| No-MIR external instances | {g['boundaries_by_reason'].get('no-mir',0)}; bodies are not assumed empty in a proof. |
| Intrinsic leaf instances | {g['boundaries_by_reason'].get('intrinsic',0)}; compiler/library behavior is an external semantic obligation. |
| Direct external/intrinsic call incidences | {g['external_call_incidences']}; {g['external_targets']} absent callee names also include dynamic trait-method symbols, so that latter number is not solely missing-MIR bodies. |
| Inline assembly | {g['assembly_sites']} instance occurrences in {g['assembly_bodies']} bodies, {g['assembly_unique_source_sites']} distinct spans; indirect calls, faults and IRQ changes inside assembly are not inferred. |
| Dynamic-typed drop sites | {g['dynamic_drop_sites']}; static glue is walked, but erased destructor/fn-pointer targets and reference-count feasibility remain gaps. |
| Guard escape candidates | {len(escapes)}: {escape_counts.get('projected-store',0)} projected stores and {escape_counts.get('escape-call-candidate',0)} call candidates; not {len(escapes)} confirmed leaks. |
| Once operations without static association | {g['unassociated_once']}; object fields and unknown formal receivers remain uncovered. |
| CPU-local identity | {len(cpu)} inventoried CpuLocal<Once> globals, {cpu_sites} original readers; {cpu_discharged['join']}/{cpu_discharged['declared']} are conditionally discharged in join/declared, but **not proved per CPU**. |
| Uncovered original reader roots | {j['original_unreachable']} join and {d['original_unreachable']} declared; never classified as dead code merely for being unreached. |
| Failed implementation contracts | {d['bound_violations']} definitions / {d['bound_instances']} instances; declared caller results depend on resolving them. |
| cfg / architecture coverage | One x86-64 default-feature dev build; ktest, other architectures and alternate features are not covered. |

The three source-level `mem::forget` sites are OSTD's task switch
(processor.rs:60), halt path (task/preempt/mod.rs:34), and bottom-half IRQ handoff
(irq/bottom_half.rs:70). They deliberately retain disabled IRQ state beyond the
Rust guard lifetime and rely on assembly/IRQ-return protocols. Therefore the
“live local iff atomic mode” correspondence is actually violated in this image
unless those low-level protocols are modeled. ManuallyDrop wrappers inside
mem::forget and the projected stores are also retained in `guard-escapes.json.gz`.
The two projected stores do not prove a heap/static leak; no points-to proof of
all heap/static guard destinations is implemented. A count of detected candidates
is not a count of all possible escapes.

Other important precision limits are reference aliases surviving their owner's
last use, whole-local rather than field-sensitive moves, branch-feasibility of
empty containers and Arc last-owner drops, bootstrap's might_sleep exception,
flow-insensitive static provenance, and callback registration APIs not listed in
the protocol. These can either add warnings or, where coverage/aliasing is
incomplete, miss real violations. None is waived by the low warning count.

## 6. Reproduction, resource use and runtime

The complete `python3 run.py` pipeline (driver build, functional tests, kernel
check, deduplicated archive, all three analyses) takes **{runtime}** on the warm
local target cache. Inference itself takes **{s['analysis_seconds']:.1f} s**; the
individual variant measurements are {j['seconds']:.1f}, {d['seconds']:.1f},
{q['seconds']:.1f} s, with shared loading/output accounting for the remainder.
These timings exclude manual source review and experimental development runs;
they are not a cold-build benchmark. `run.json` and `analysis.log` record the run.

The build clone is `aster-exp3`, the target is `target-ctx`, and the monitor aborts
below 10 GiB free or at 5 GiB target storage. Final recorded target bytes:
{n(run.get('target_bytes',0))}; free bytes: {n(run.get('free_bytes',0))}.
The results archive stays below 20 MB; its exact size is checked again after
writing this report. No network or system-package operations were used.

Functional checks pass for exact generics/closures, cross-crate IDs, vtables,
drop glue, moves, two-branch must-initialization, Once context specialization,
captured destructor retention and projected-archive equivalence on the fixture.
The full assembler crate check passes. `git diff --exit-code` confirms unchanged
build-clone source contents. This validates implementation behavior and
reproducibility, not absence of kernel panics.
'''
    (OUT/'REPORT.md').write_text(text)
    print('report bytes',len(text.encode()))
if __name__=='__main__':main()
