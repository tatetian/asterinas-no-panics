# P11: modular ghost-context effects on Asterinas

Instance-level extraction is feasible and implemented. This is **not** the
fallback effect-polymorphic approximation. The full offline `asterinas` check
succeeds on commit `b995536e38d08dd850ff82ef6146aa8e63cbba47` with the pinned
`nightly-2026-11-16`, x86-64 bare-metal target, default features, dev profile,
`-Zalways-encode-mir -Zmir-opt-level=0`. Host builds pass through the wrapper.
Kernel source contents are unchanged. No kernel execution or panic reproduction
was performed.

The vtable-join model reduces sleep warnings from **270 to 48**,
and discharges **90/180** original Once reader sites versus
48/180 in iteration 1, conditional on the recovered entries and graph. The
**five inotify sites remain source-confirmed hazards**. No distinct new hazard
family or init-before-use bug was confirmed. The broad declared defaults instead
produce **1285 interface/site obligations** and
**857 failing implementation-method bounds**: a small protocol
file does not make these contracts true. Unconditional whole-program certificates:
**zero**.

## 1. Graph and scope

| Measurement | Iteration 1 | Iteration 2 |
|---|---:|---:|
| Analysed target crates | 45 | 45 |
| MIR nodes | 39,885 definition bodies | 165,135 concrete instances |
| Call / drop sites | 112,011 / 8,781 | 359,701 / 27,766 |
| Collapsed edges, join | 228,165 | 410,027 |
| Edges, declared / direct-only | — | 327,454 / 326,079 |
| Dynamic method sites | 1,091 | 1,860 |
| Dynamic library / workspace-trait sites | not split | 434 / 1426 |
| Of dynamic sites, `dyn Fn*` entry invocations | globally joined | 51 |
| Function-pointer sites | 42 | 98 |
| Unresolved generic trait sites | 1,596 before CHA | 0 |
| Residual dispatch records after join modeling | 264 unresolved non-drop sites | 195 (includes deferred Fn markers) |
| Calls not resolved to one instance (dyn + pointer + generic) | 2,729 before CHA | 1958 |
| Generic-MIR calls made exact after substitution | not measured | 180,351 |
| Resolved closure call sites | 71 | 7,792 |
| Synthetic global Fn candidates | 2,501 | **0** |
| Recorded unsizing coercions | not collected | 8,359 |
| Method sites using extracted-impl fallback | all CHA sites | 131 |

Nodes include upstream library MIR and generated shims/drop glue, so the node and
edge totals are **not** directly comparable to the old workspace-only body count.
Library means a trait defined outside the 45 analysed workspace/path crates,
including core/alloc and registry dependencies; workspace includes OSTD.

Of the old 1596 generic trait sites,
793 have an instantiated counterpart, and
744 are exact in every recovered counterpart;
124 of those were Fn-trait sites. The other old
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
impls. There are 1997 unclassified dyn-target coercions;
1997 already mention `dyn` in
the source type (identity/upcasts and arrays of trait-object references among
them). That is an upper-bound coverage diagnostic, **not 1997 newly
missing concrete vtables**. Custom-wrapper completeness is not proved.

## 2. Sleep effects and implementation bounds

| Measurement | Iteration 1 | v2 join | v2 declared | v2 direct-only |
|---|---:|---:|---:|---:|
| Live-guard call + drop instance sites | 8,412 | 12996 | 12996 | 12996 |
| Site violations, after Once interaction | 270 | 48 | 1285 | 32 |
| Distinct (definition, MIR block) warnings | 270 | 44 | 872 | 28 |
| Atomic-entry obligations | not separated | 1 | 143 | 1 |
| Implementation-method bound violations | — | — | 857 | — |
| Warnings removed by Once interaction | — | 16 | 1 | 16 |
| `called_in_atomic` functions | 20,568 | **not computed** | **not computed** | **not computed** |

The 12996 guarded sites comprise 10819 calls and
2177 drops, or 8403 distinct
source-definition/MIR-block pairs. Source counts still distinguish macro-expanded
blocks at the same printed line. Moved whole guard arguments are excluded before
recording a call's guards. Partial moves, Option variants and borrowed aliases
remain conservative approximations.

| Crate group | Guarded sites | Join warnings | Declared warnings | Direct-only warnings |
|---|---:|---:|---:|---:|
| aster_core | 5822 | 38 | 675 | 28 |
| ostd | 3892 | 3 | 172 | 0 |
| others | 3282 | 7 | 438 | 4 |

Iteration 1 had 170 aster_core warnings. “Others” in v2 also includes upstream
library instances, unlike the old workspace-only scope. Direct-only uses the
join model's provided facts for its sleep queries, making it a lower bound for
the same facts; its separate init numbers are not a lower-bound proof metric.

All 1285 declared warnings whose
selected chain ends in `@bound:` are **abstract may-sleep obligations**, not claims
that the method actually reaches `might_sleep`. The largest terminal groups are:

| Declared terminal | Instance-site warnings |
|---|---:|
| `ostd::task::scheduler::Scheduler::enqueue` | 277 |
| `ostd::log::logger::Log::log` | 253 |
| `aster_core::time::core::Clock::read_time` | 199 |
| `ostd::mm::frame::allocator::GlobalFrameAllocator::alloc` | 177 |
| `ostd::mm::frame::allocator::GlobalFrameAllocator::dealloc` | 77 |
| `aster_core::events::observer::Observer::on_events` | 56 |
| `ostd::arch::kernel::apic::Apic::send_ipi` | 31 |
| `aster_bigtcp::iface::iface::internal::IfaceInternal::common` | 30 |

The 857 failing implementation-method definitions cover
1877 instantiated checks. 101 violate one of the
explicit standard-interface bounds; 756 have excess init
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
91/97/91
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

All 60 selected source sites are reviewed below,
covering 138 instance-site warnings. The ordering
is the analyzer's concrete-before-bound, core-before-other, shortest-chain then
source order, collapsing repeated instances of (definition, block); local sites
precede the separately reported atomic-entry list. Verdicts:
5 real,
2 analysis-imprecision,
53 trait-bound decisions.
Each JSON row retains the full canonical declared chain, optional join chain,
guards, provided facts, source and source-review explanation. An abstract bound
has **no established call chain to might_sleep** unless a concrete chain is
explicitly supplied; inventing such a suffix would misrepresent the result.

| # | File:line (under kernel/core/src) | Verdict | Witness / review |
|---:|---|---|---|
| 1 | `device/evdev/mod.rs:165` (bb43) | needs a trait-bound decision | InputDevice::name **bound** |
| 2 | `fs/fs_impls/devpts/mod.rs:225` (bb10) | analysis imprecision | Inode::ino; devpts-only receiver joined with exFAT |
| 3 | `fs/fs_impls/devpts/mod.rs:225` (bb12) | analysis imprecision | Inode::type_; devpts-only receiver joined with exFAT |
| 4 | `fs/fs_impls/procfs/pid/task/fd.rs:319` (bb19) | needs a trait-bound decision | FileLike::dump_proc_fdinfo **bound**; inotify formatting is deferred |
| 5 | `fs/vfs/notify/inotify.rs:187` (bb48) | real hazard | C1; watch-map guard / sleeping metadata |
| 6 | `fs/vfs/notify/inotify.rs:187` (bb50) | needs a trait-bound decision | FileSystem::fs_event_subscriber_stats **bound** |
| 7 | `fs/vfs/notify/inotify.rs:219` (bb19) | real hazard | C1; watch-map guard / sleeping metadata |
| 8 | `fs/vfs/notify/inotify.rs:219` (bb21) | needs a trait-bound decision | FileSystem::fs_event_subscriber_stats **bound** |
| 9 | `fs/vfs/notify/inotify.rs:394` (bb63) | real hazard | C1; watch-map guard / sleeping metadata |
| 10 | `fs/vfs/notify/inotify.rs:394` (bb65) | real hazard | C2; watch-map guard / sleeping metadata |
| 11 | `fs/vfs/notify/inotify.rs:399` (bb68) | real hazard | C1; watch-map guard / sleeping metadata |
| 12 | `fs/vfs/notify/mod.rs:128` (bb16) | needs a trait-bound decision | FsEventSubscriber::deliver_event **bound** |
| 13 | `fs/vfs/notify/mod.rs:69` (bb6) | needs a trait-bound decision | FsEventSubscriber::interesting_events **bound** |
| 14 | `fs/vfs/notify/mod.rs:85` (bb9) | needs a trait-bound decision | FsEventSubscriber::deliver_event **bound** |
| 15 | `fs/vfs/notify/mod.rs:96` (bb11) | needs a trait-bound decision | FsEventSubscriber::deliver_event **bound** |
| 16 | `net/iface/init.rs:111` (bb9) | needs a trait-bound decision | AnyNetworkDevice::mac_addr **bound** |
| 17 | `net/socket/options/macros.rs:56` (bb0) | needs a trait-bound decision | SocketOption::as_any **bound**; generated return-self downcast |
| 18 | `net/socket/options/macros.rs:56` (bb14) | needs a trait-bound decision | SocketOption::as_any **bound**; generated return-self downcast |
| 19 | `net/socket/options/macros.rs:56` (bb27) | needs a trait-bound decision | SocketOption::as_any **bound**; generated return-self downcast |
| 20 | `net/socket/options/macros.rs:76` (bb25) | needs a trait-bound decision | SocketOption::as_any_mut **bound**; generated return-self downcast |
| 21 | `net/socket/options/macros.rs:76` (bb33) | needs a trait-bound decision | SocketOption::as_any_mut **bound**; generated return-self downcast |
| 22 | `net/socket/options/macros.rs:76` (bb44) | needs a trait-bound decision | SocketOption::as_any_mut **bound**; generated return-self downcast |
| 23 | `net/socket/options/macros.rs:76` (bb51) | needs a trait-bound decision | SocketOption::as_any_mut **bound**; generated return-self downcast |
| 24 | `net/socket/options/macros.rs:76` (bb58) | needs a trait-bound decision | SocketOption::as_any_mut **bound**; generated return-self downcast |
| 25 | `net/socket/options/macros.rs:76` (bb65) | needs a trait-bound decision | SocketOption::as_any_mut **bound**; generated return-self downcast |
| 26 | `net/socket/options/macros.rs:76` (bb72) | needs a trait-bound decision | SocketOption::as_any_mut **bound**; generated return-self downcast |
| 27 | `net/socket/options/macros.rs:76` (bb80) | needs a trait-bound decision | SocketOption::as_any_mut **bound**; generated return-self downcast |
| 28 | `net/socket/options/macros.rs:76` (bb87) | needs a trait-bound decision | SocketOption::as_any_mut **bound**; generated return-self downcast |
| 29 | `net/socket/options/macros.rs:76` (bb94) | needs a trait-bound decision | SocketOption::as_any_mut **bound**; generated return-self downcast |
| 30 | `net/socket/options/macros.rs:76` (bb101) | needs a trait-bound decision | SocketOption::as_any_mut **bound**; generated return-self downcast |
| 31 | `net/socket/vsock/transport/connection/recv.rs:47` (bb7) | needs a trait-bound decision | MultiWrite::sum_lens **bound**; length-only implementations |
| 32 | `time/core/timer.rs:114` (bb6) | needs a trait-bound decision | Clock::read_time **bound**; counter/spin-clock implementations |
| 33 | `time/core/timer.rs:158` (bb3) | needs a trait-bound decision | Clock::read_time **bound**; counter/spin-clock implementations |
| 34 | `time/core/timer.rs:238` (bb8) | needs a trait-bound decision | Clock::read_time **bound**; counter/spin-clock implementations |
| 35 | `fs/fs_impls/procfs/pid/task/fd.rs:258` (bb24) | needs a trait-bound decision | path → FileLike::common **bound** |
| 36 | `fs/fs_impls/procfs/pid/task/stat.rs:203` (bb91) | needs a trait-bound decision | remain → Clock::read_time **bound**; counter/spin-clock implementations |
| 37 | `fs/vfs/notify/inotify.rs:160` (bb28) | needs a trait-bound decision | fs_event_publisher → Inode::extension **bound** |
| 38 | `fs/vfs/notify/inotify.rs:174` (bb42) | needs a trait-bound decision | fs_event_publisher_or_init → Inode::extension **bound** |
| 39 | `fs/vfs/notify/inotify.rs:174` (bb43) | needs a trait-bound decision | add_subscriber → FsEventSubscriber::interesting_events **bound** |
| 40 | `fs/vfs/notify/inotify.rs:214` (bb13) | needs a trait-bound decision | fs_event_publisher → Inode::extension **bound** |
| 41 | `fs/vfs/notify/inotify.rs:214` (bb15) | needs a trait-bound decision | remove_subscriber → FsEventSubscriber::deliver_event **bound** |
| 42 | `net/iface/init.rs:123` (bb3) | needs a trait-bound decision | {closure#0} → AnyNetworkDevice::capabilities **bound** |
| 43 | `net/socket/ip/datagram/mod.rs:263` (bb9) | needs a trait-bound decision | get_option → SocketOption::as_any_mut **bound**; generated return-self downcast |
| 44 | `net/socket/ip/datagram/mod.rs:272` (bb17) | needs a trait-bound decision | get_option → SocketOption::as_any_mut **bound**; generated return-self downcast |
| 45 | `net/socket/ip/datagram/mod.rs:280` (bb4) | needs a trait-bound decision | set_option → SocketOption::as_any **bound**; generated return-self downcast |
| 46 | `net/socket/ip/datagram/mod.rs:286` (bb14) | needs a trait-bound decision | set_option → SetIpLevelOption::set_hdrincl **bound** |
| 47 | `net/socket/ip/stream/mod.rs:356` (bb8) | needs a trait-bound decision | try_recv → MultiWrite::sum_lens **bound**; length-only implementations |
| 48 | `net/socket/ip/stream/mod.rs:655` (bb11) | needs a trait-bound decision | get_option → SocketOption::as_any_mut **bound**; generated return-self downcast |
| 49 | `net/socket/ip/stream/mod.rs:664` (bb19) | needs a trait-bound decision | get_option → SocketOption::as_any_mut **bound**; generated return-self downcast |
| 50 | `net/socket/ip/stream/mod.rs:742` (bb5) | needs a trait-bound decision | set_option → SocketOption::as_any **bound**; generated return-self downcast |
| 51 | `net/socket/ip/stream/mod.rs:748` (bb16) | needs a trait-bound decision | set_option → SetIpLevelOption::set_hdrincl **bound** |
| 52 | `net/socket/ip/stream/mod.rs:751` (bb26) | needs a trait-bound decision | do_tcp_setsockopt → SocketOption::as_any **bound**; generated return-self downcast |
| 53 | `net/socket/netlink/common/mod.rs:217` (bb9) | needs a trait-bound decision | get_option → SocketOption::as_any_mut **bound**; generated return-self downcast |
| 54 | `net/socket/netlink/common/mod.rs:226` (bb17) | needs a trait-bound decision | get_option → SocketOption::as_any_mut **bound**; generated return-self downcast |
| 55 | `net/socket/netlink/common/mod.rs:234` (bb4) | needs a trait-bound decision | set_option → SocketOption::as_any **bound**; generated return-self downcast |
| 56 | `net/socket/unix/datagram/socket.rs:234` (bb14) | needs a trait-bound decision | get_option → SocketOption::as_any_mut **bound**; generated return-self downcast |
| 57 | `net/socket/unix/datagram/socket.rs:251` (bb2) | needs a trait-bound decision | set_option → SocketOption::as_any **bound**; generated return-self downcast |
| 58 | `net/socket/unix/stream/socket.rs:434` (bb19) | needs a trait-bound decision | get_option → SocketOption::as_any_mut **bound**; generated return-self downcast |
| 59 | `net/socket/unix/stream/socket.rs:451` (bb5) | needs a trait-bound decision | set_option → SocketOption::as_any **bound**; generated return-self downcast |
| 60 | `process/rlimit.rs:159` (bb9) | needs a trait-bound decision | on_capable → LsmCapabilityHook::on_capable **bound** |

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
| All / aster_core denominator | 180 / 70 | 180 / 70 | 180 / 70 |
| Discharged, all | 48 | 90 | 97 |
| Discharged, aster_core | 12 | 38 | 45 |
| Residual | 132 | 90 | 83 |
| Uncovered/unreached readers (included in residual) | 11 | 19 | 19 |
| Reader-instance records in new extraction | — | 204 | 204 |
| Boot entry/global obligations | 1,021 | 170 | 2088 |
| Other entry/global obligations | 1,338 | 501 | 4680 |

Declared mode also checks method bodies under interface preconditions; its entry
obligation count includes those method-bound entries and is not comparable to
iteration 1's callback-only denominator. A failing bound remains a prerequisite
to accepting the associated caller discharge. Reader counts are kept separate
from the method/entry obligation totals.

Residual primary investigation causes (one per original reader, not mutually
exclusive semantic explanations):

| Cause | Join | Declared |
|---|---:|---:|
| lazy/conditional init | 19 | 18 |
| per-CPU | 7 | 7 |
| Result-path | 15 | 15 |
| hardware predicates | 14 | 14 |
| early IRQ/abort paths | 7 | 11 |
| still-imprecise dispatch | 28 | 18 |

`init-residuals.json` enumerates every residual, its reader/initializer spans and
reason. Families include console/input/network component Result paths; per-CPU
clock managers; IOMMU/ACPI/APIC/TDX availability; early IPI/fault/abort paths;
conditional VT/device and vsock initialization; and registration/dispatch coverage.
No init-before-use hazard was confirmed. Classification is an investigation aid,
not a proof that every residual is harmless.

Must-initialization meets predecessor facts at CFG joins and applies callee
ensures only on normal-return edges; it converges in 13 rounds.
Both-branch initialization is tested. No successful-Result predicate solver was
implemented: `?` over a helper that returns Ok remains a documented omission.

Boot ordering and original per-step lower bounds are deliberately reused from
iteration 1 (`ctx-protocol.toml` names that input). Per-step needs checks remain
straight-line against those saved guarantees. Completed startup routines contribute
newly inferred must facts to syscall entry. This is not a new verification of the
component inventory/linker protocol or hardware boot. Callback/task closures take
the facts at their actual recovered registration site, propagated through exact
calls; there are 145 recovered deferred entries.
Unreached registrations get no invented full-boot facts. The registration model
still approximates closure provenance and callback APIs.

## 4. Annotation cost

`ctx-protocol.toml`: **1943 bytes, 22 physical lines** (including
comments and table headers). List elements, rather than dense physical lines,
are the more informative cost:

| Entry kind | Count |
|---|---:|
| Non-sleeping/no-init standard-interface patterns | 15 |
| Kernel/library default bounds | 2 |
| Registration API patterns | 13 |
| Atomic trait-method patterns | 3 |
| Synchronous atomic-callback API patterns | 3 |
| Completed startup function anchors | 6 |
| Syscall entry patterns | 3 |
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
| Unresolved single-target calls | 1958: 1860 dynamic methods and 98 pointers; 0 generic-resolution failures. Joins/contracts do not prove target completeness. |
| Function pointers without an archived instance target | 98 of 98; 87 have no recovered function-value origin at all. Generic pointer origins may name a definition without its instance. |
| Stored dyn Fn invocations | 51; mapped through registration entries where recovered, otherwise an explicit coverage gap. No universal closure join. |
| Vtable fallback / unclassified dyn casts | 131 sites / 1997 casts; all the latter already mention dyn in their source, but custom/upcast completeness is not established. |
| No-MIR external instances | 179; bodies are not assumed empty in a proof. |
| Intrinsic leaf instances | 2537; compiler/library behavior is an external semantic obligation. |
| Direct external/intrinsic call incidences | 3283; 2948 absent callee names also include dynamic trait-method symbols, so that latter number is not solely missing-MIR bodies. |
| Inline assembly | 174 instance occurrences in 144 bodies, 75 distinct spans; indirect calls, faults and IRQ changes inside assembly are not inferred. |
| Dynamic-typed drop sites | 1887; static glue is walked, but erased destructor/fn-pointer targets and reference-count feasibility remain gaps. |
| Guard escape candidates | 8: 2 projected stores and 6 call candidates; not 8 confirmed leaks. |
| Once operations without static association | 459; object fields and unknown formal receivers remain uncovered. |
| CPU-local identity | 6 inventoried CpuLocal<Once> globals, 8 original readers; 2/2 are conditionally discharged in join/declared, but **not proved per CPU**. |
| Uncovered original reader roots | 19 join and 19 declared; never classified as dead code merely for being unreached. |
| Failed implementation contracts | 857 definitions / 1877 instances; declared caller results depend on resolving them. |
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
check, deduplicated archive, all three analyses) takes **332.3 s (5.54 min)** on the warm
local target cache. Inference itself takes **104.0 s**; the
individual variant measurements are 28.5, 26.7,
24.9 s, with shared loading/output accounting for the remainder.
These timings exclude manual source review and experimental development runs;
they are not a cold-build benchmark. `run.json` and `analysis.log` record the run.

The build clone is `aster-exp3`, the target is `target-ctx`, and the monitor aborts
below 10 GiB free or at 5 GiB target storage. Final recorded target bytes:
1,114,781,171; free bytes: 17,238,388,736.
The results archive stays below 20 MB; its exact size is checked again after
writing this report. No network or system-package operations were used.

Functional checks pass for exact generics/closures, cross-crate IDs, vtables,
drop glue, moves, two-branch must-initialization, Once context specialization,
captured destructor retention and projected-archive equivalence on the fixture.
The full assembler crate check passes. `git diff --exit-code` confirms unchanged
build-clone source contents. This validates implementation behavior and
reproducibility, not absence of kernel panics.
