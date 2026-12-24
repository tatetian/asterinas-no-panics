# Ghost-context effect inference on Asterinas

The prototype builds and checks the real kernel with a rustc driver. It extracts
45 crates and 39,885 MIR function bodies. It finds **one source-confirmed hazard
family: inotify holds a spinlock across potentially sleeping filesystem metadata
calls, at five call sites**. It does not establish absence of other hazards.
No init-before-use hazard was confirmed. No kernel execution or panic reproduction
was performed; the hazard judgement is from source and MIR review.

The inference is useful for discovering obligations, but **is not a sound,
complete whole-program proof pipeline yet**. In particular, 689 sleep calls that
pass its graph check are conditional results, not 689 unconditional kernel proofs.
The soundness limits below are part of the result.

## Run and scope

- Repository commit: `b995536e38d08dd850ff82ef6146aa8e63cbba47`.
- Compiler: pinned `nightly-2026-11-16`, `rustc_private`; full version in `run.json`.
- Target/package: `x86_64-unknown-none`, `asterinas`, default features, dev profile;
  `core,alloc,compiler_builtins` rebuilt; `ktest` is allowed by check-cfg but **not enabled**.
- `-Zmir-opt-level=0` retains calls and lifetime operations. MIR is obtained after
  rustc analysis through `optimized_mir` with optimization disabled; it is
  drop-elaborated runtime MIR, not a source AST or optimized release call graph.
- `RUSTC_WRAPPER` analyzes target crates whose source is under the isolated clone.
  Host/proc-macro and external dependency compilations pass through to rustc.
  The assembler check includes the high-level DRM/i8042/simpledrm/UART components.
- Driver build, focused functional tests, full kernel `cargo check`, and a second
  complete reproduction with `run.py` pass. The build log retains Cargo's existing
  future-incompatibility warning concerning rebuilt `core`.
- Kernel source contents are unchanged. Source repository and other experiments
  were not modified. The build clone is `aster-exp3`; target storage is about
  0.5 GiB, results are under 8 MB compressed, and `/` retained over 20 GiB free.

## Headline measurements

| Measurement | Result |
|---|---:|
| Extracted target crates / functions | 45 / 39,885 |
| MIR call terminators / drop terminators | 112,011 / 8,781 |
| Direct / trait-generic / dyn / fn-pointer / closure calls | 109,211 / 1,596 / 1,091 / 42 / 71 |
| Sites expanded by trait CHA | 2,464 |
| Target incidences added at CHA sites | 148,401 |
| Collapsed caller–callee graph edges | 228,165 |
| Synthetic Fn-dispatch candidates | 2,501 |
| Unresolved non-drop sites / partially modeled drop sites | 264 / 8,781 |
| External callee body boundaries | 1,634 distinct targets |
| Once globals: all / kernel-side / OSTD / aster_core | 172 / 125 / 47 / 85 |
| Directly matched unwrapping reader sites: all / aster_core | 180 / 70 |
| Other reads, including handled Option and wait | 63 |
| Functions with nonempty raw `needs` | 5,626 |
| Functions with nonempty definite `inits` | 324 |
| Zero-annotation local order discharges | **10 / 180** |
| Discharges in the declared-phase, extracted-graph model | **48 / 180**, including those 10 |
| Readers not reached from recovered lifecycle roots | 11; not classified as dead code |
| Unassociated Once operations | 96 |
| Unproved boot / runtime-entry obligations | 1,021 / 1,338 |
| `may_sleep` functions / direct-graph subset | **4,765 / 2,276** |
| `called_in_atomic` functions | 20,568 |
| Calls with a live guard, excluding / including drops | **7,037 / 8,412** |
| Guard/sleep warnings, all / aster_core | **270 / 170** |
| Warnings with a direct suffix from selected target to check | 31 |
| aster_core calls to `may_sleep` targets | **6,804** |
| Pass local and interprocedural graph-safety conditions | **689** |
| Fail because of a locally live guard | 170 |
| No local guard, but possibly entered in atomic mode | 5,945 |
| Of these, uncertainty introduced by conservative dispatch | **5,705** |
| Unconditional whole-program certificates | **0** |

The 148,401 CHA count measures site–target incidences; repeated pairs are collapsed
in the graph. The synthetic Fn node adds its 2,501 outgoing candidates separately.
A call to a trait default body remains a possible target in addition to impls.
The 31 direct suffixes do not certify that the selected receiver is feasible at a
`dyn` call. No warnings were silently subtracted after hand review.

The 48 phase-model reader discharges are 10 local plus 38 additional conditional
results. In aster_core specifically, 2 readers discharge locally and 12 pass the
phase model. These counts are deliberately **not** described as a whole-kernel
proof with zero annotations.

## Part A: facts and graph

Function keys are canonical rustc DefPaths with crate prefixes and impl
disambiguators. Display paths are retained separately: using display paths as
keys originally exposed a re-export mismatch, which was fixed and the full
extraction rerun. Facts include spans, crate, closure/generic status, implemented
trait method, call kind, original and resolved target, arguments, CFG successors,
normal-return destinations, guard locals/types, and dropped types/destructors.

`Instance::try_resolve` handles resolvable calls in the caller typing environment.
Virtual/generic trait calls are joined with every extracted implementation of the
same canonical trait method. This is receiver-insensitive class-hierarchy
analysis. Compiler-generated Fn implementations are represented by a synthetic
node over known closures and callback function values. Function-pointer targets
are recovered from local casts/copies of function constants where possible;
unknown pointers remain explicit gaps.

Static reference provenance follows MIR constant allocation provenance,
references, casts, aggregates and local copies. It is a flow-insensitive may-set,
with parameter and function-value origins kept distinct. Selected reference/
Option-returning adapters preserve provenance. The first argument identifies a
Once receiver. An immediate `unwrap`/`expect` is linked by the read destination
local. Helper initializers receiving a Once-typed actual parameter recover six
additional static initialization locations. No source regex is used to invent a
static receiver for a MIR call.

Ordinary higher-order arguments contribute may-call edges. Known registration/
queue APIs create deferred entries instead. Merely boxing or wrapping a closure
does not execute it. This distinction removed spurious synchronous TTY-to-worker
sleep paths. It is an API model in the script, not a kernel annotation; unknown
higher-order APIs can still be misclassified.

Drop terminators record explicit destructors and nested field destructors. This
is partial drop-glue modeling: generic erased drop glue, pointee destruction
inside external containers, and external `mem::drop` bodies are not fully
expanded. All drop sites remain marked as coverage gaps even where known
explicit destructor edges were recovered. Encoding dependency MIR is not the
same as walking its bodies; this run does not walk external dependency MIR.

## Part B: Once inventory and initialization order

All selected once types are `spin::once::Once`. The inventory contains 166 direct
Once statics and six `CpuLocal<Once<...>>` wrappers. No selected static is a
standard-library OnceLock/LazyLock, and no distinct OSTD Once implementation was
found. The full per-crate inventory, declaration spans, initialization/read spans,
and read handling are in `once-inventory.json.gz`.

Of 172 declarations, 163 have recovered initializer locations. The remaining nine
have no directly matched unwrapping readers; they include command-line parameter
storage set through inventory/parameter dispatch and an accessor-returned
CPU-local clock cell. Their missing initializer locations are coverage gaps.
All 180 inventoried unwrapping reader sites have some recovered initialization
location for their global; this says nothing by itself about ordering.

`needs(f)` is the least fixed point of direct unwrapping reads union the needs of
all may-callees. `inits_may` is the analogous union of potential initializations;
it is never substituted for definite initialization. `inits_must` unions only
infallible, uniquely associated Once operations and callee must-effects whose
call blocks dominate every normal return. Multiple dispatch targets contribute
the intersection of their must-effects. It converged in five rounds. Optional
callback bodies are not assumed to run on every `call_once` call.

A second `entry_needs` fixed point subtracts initialization established by
strictly dominating earlier calls. At call sites, the receiver is not considered
initialized until `call_once` returns: requirements inside its initializer are
checked before that effect. Residual witness paths obey these subtractions;
they do not point to a locally discharged reader just because it has a shorter
raw call path.

This deliberately simple must-summary under-approximates what is initialized.
It misses initialization established on every branch through different blocks,
loops over all CPUs, successful-Result invariants, and effects behind parameter
or closure boundaries. Those omissions cause unproved cases, not justification
for changing must-union to arbitrary may-union.

### Recovered boot order

The source anchors are `ostd/src/boot/mod.rs:183`, `ostd/src/lib.rs:81`,
`ostd/src/arch/x86/mod.rs:86`, `kernel/src/lib.rs:27`, and
`kernel/core/src/init.rs:23`. `boot.json.gz` records each analyzed step and the
facts available before it. The sequence is:

1. A mutually exclusive boot-protocol entry initializes `EARLY_INFO` before
   `start_kernel`. MIR dominance establishes this for Linux boot, multiboot,
   multiboot2 and PVH entry bodies present in the build. These are alternatives,
   not four consecutive initialization calls.
2. OSTD enables CPU features, establishes its early allocator and early command
   line/logging, initializes BSP CPU-local state and frame metadata/allocator,
   creates/activates the kernel page table, initializes synchronization and heap
   boot info, then enters architecture late initialization.
3. Architecture late initialization sets up traps, I/O memory allocation,
   APIC/IRQ/IPI, TSC and the BSP timer, **then physically boots APs** at
   `ostd/src/arch/x86/mod.rs:102`. APs run their OSTD setup, enable local IRQs, and
   wait on `AP_LATE_ENTRY` (`ostd/src/boot/smp.rs:166-179`). Thus physical AP
   startup precedes kernel component initialization.
4. OSTD finishes late initialization, initializes SMP/IPI services, dismisses the
   boot page-table borrow, enables BSP local IRQs at `ostd/src/lib.rs:140`, runs
   FFI inventory constructors, and clears `IN_BOOTSTRAP_CONTEXT`. IRQs can run
   before kernel components; AP IRQs can begin even earlier. Individual device
   handlers still require their own registration/enabling order.
5. `asterinas::main -> aster_core::boot -> init::main` executes Bootstrap
   components, then core global initialization in this exact source order:
   **power, arch, thread, random, driver, time, net, sched, process, fs, security**.
6. BSP per-CPU initialization runs **sched, process, fs, time**. The kernel
   registers `ap_init` at `kernel/core/src/init.rs:32`; waiting APs can now enter
   kernel code. `ap_init` repeats per-CPU initialization and starts its idle task.
   The BSP starts its idle task, which spawns `first_kthread`.
7. The first kernel thread performs Kthread components, then **thread, fs,
   device, net, vDSO** initialization. It prepares the boot filesystem and spawns
   the first process inside `INIT_PROCESS.call_once`. Creating that process also
   initializes the initial user namespace (`process/process/init_proc.rs:63`).
8. Before the first user-space execution, the first task calls
   `on_first_process_startup`: Process components, device setup, then filesystem/
   file-table setup (`thread/task.rs:68`, `init.rs:42`). Later syscall dispatch is
   assigned this completed phase.

The component system is not ordinary direct Rust dispatch. The macro submits
inventory records; OSTD's FFI constructor loop registers them. `component::init_all`
filters by InitStage and sorts by dependency-derived priority. The priority is
one plus the maximum priority of a component dependency, or zero for a leaf
(`component-macro/src/priority.rs:190`). Equal-priority components have no stable
ordering promise; the checker credits their effects only after checking the whole
group. It does not invent an alphabetical execution order.

| Stage | Priority | Components recovered in this build |
|---|---:|---|
| Bootstrap | 0 | cmdline, console, framebuffer, input, softirq, systree, time |
| Bootstrap | 1 | block, device, logger, network, uart |
| Bootstrap | 2 | pci |
| Bootstrap | 3 | nvme, virtio |
| Bootstrap | 5 | i8042 |
| Kthread | — | No linked `init_component(kthread)` registration |
| Process | 5 | simpledrm |

`component::match_and_call` logs a component's `Err` and continues
(`component/src/lib.rs:217-220`). Therefore component success must not be assumed
merely from `init_all().unwrap()`. Console/input/network initialization currently
has `?` over helpers that visibly return `Ok`, but the simple MIR analysis does
not prove the Result discriminant and conservatively retains an error-return
path before `COMPONENT.call_once`.

The inferred definite-fact counts are 1 at boot-protocol handoff, 11 before early
AP startup, 14 at first BSP IRQ/OSTD completion, 35 after Bootstrap components,
69 at the late AP/idle gate, and 80 after first-kthread/first-process phase lists.
These are **model facts**, not counts of all globals actually initialized then.
The CPU-local-index caveat below is especially relevant to interpreting them.

### Entry declarations and unresolved cases

No function contracts or per-global phase annotations were added. The script does
contain a small lifecycle/API model: syscall dispatch starts after first-process
setup; late AP and task roots start no earlier than the kernel-global/per-CPU
gate; work queues are conservatively assigned that same early gate; IRQ, softirq
and timer roots are conservatively checked from first IRQ. Early AP OSTD code has
its own earlier phase. Known constructor/registration names identify roots.
TimerFn implementations are included. These are explicit assumptions, not facts
inferred from a Rust call graph alone.

Recovered roots: syscall 1; early/late AP 1 each; task constructors 14;
work-queue callbacks 5; interrupt/hooks 18; softirq 8; timer callbacks/impls 13.
TaskOptions also wraps user-task code, so the “kernel_thread” class includes
conservative task-entry candidates. Roots may overlap; these are registrations/
entry candidates, not counts of distinct dynamically scheduled tasks.

All **2,359** unresolved entry/global obligations have paths and preliminary
judgements in `boot.json.gz` and `entry-checks.json.gz`:

| Judgement on the retained witness | Obligations |
|---|---:|
| Unrelated callbacks connected by synthetic Fn CHA | 2,178 |
| Receiver-insensitive ordinary trait CHA | 99 |
| Earliest IRQ class precedes actual registration/enabling | 45 |
| Conditional/lazy initialization not proved by must-summary | 32 |
| Other missing boot/entry happens-before proof | 5 |

These categories describe why a witness is unproved; an infeasible shortest
witness does not prove that all alternative paths are safe. Eleven reader sites
lack recovered lifecycle reachability; none is asserted dead solely for that
reason. Hand inspection of the non-CHA groups found the following recurring
explanations, with **no confirmed initialization-order hazard**:

- **Component `Result` paths:** console/input/network `Component::init` currently
  constructs `Ok(...)`, but `?` leaves a syntactic early return. Source confirms
  the missing success fact; it is not a reason to assume all future components
  succeed.
- **APIC CONFIG:** deadline and periodic branches both initialize CONFIG before
  the timer is used. No single initializing block dominates both branches. See
  `ostd/src/arch/x86/timer/apic.rs:19-30`.
- **CPU-local clocks and AP storage:** initialization iterates over all CPUs;
  CPU-local storage allocation skips the no-AP case, in which AP access cannot
  occur. The analysis lacks indexed facts and the `num_cpus > 1` relation.
  See `time/clocks/system_wide.rs:202-226` and
  `ostd/src/cpu/local/mod.rs:204-256`.
- **IOMMU/ACPI/TDX paths:** hardware availability, successful register setup and
  feature predicates couple initialization to later reads. For example,
  `iommu::init` calls `registers::init(...)?` before invalidation/remapping setup
  (`ostd/src/arch/x86/iommu/mod.rs:36`). These need successful-path reasoning;
  this review does not certify every supported hardware configuration.
- **Early IPI paths:** TLB flush and abort/poweroff call graphs can reach an IPI
  read before IPI setup, but actual sending is gated by `IPI_SENDER.get()` and
  the target CPU set (`ostd/src/mm/tlb.rs:47,103`, `ostd/src/power.rs:116`). The
  retained path ignores the availability test. Abort paths additionally require
  a preceding exceptional condition and should not be called ordinary boot bugs.
- **Callback registration:** a device callback cannot run before registration,
  and softirq processing checks enabled state. Assigning all callbacks the first
  IRQ phase is intentionally too early. The current script does not infer a
  complete registration-to-first-invocation happens-before relation.

The ten local discharges require no lifecycle declarations: the two worker-pool
reads, i8042 controller read, two virtiofs DMA-pool reads, virtio MMIO driver read,
IOMMU DMA page-table and interrupt-remapping table reads, AP boot-info read, and
local APIC-instance read. Their precise sites and dominating initializers are in
the inventory. The extra 38 phase results depend on the lifecycle and coverage
assumptions; they are not promoted to unconditional proofs.

## Part C: sleeping and atomic guards

The check seed is `ostd::task::atomic_mode::might_sleep` at
`ostd/src/task/atomic_mode.rs:38`. `might_sleep_or_in_bootstrap` at line 59 skips
it while `IN_BOOTSTRAP_CONTEXT` is set; graph inference retains both paths. The
three direct caller families are Mutex::lock, processor switching, and halt_cpu.

| Primitive/API | Source anchor | Relevance |
|---|---|---|
| `Mutex::lock` | `ostd/src/sync/mutex.rs:40-46` | Dev/debug check uses `might_sleep_or_in_bootstrap`; waits on contention |
| `RwMutex::read/write/upread` | `ostd/src/sync/rwmutex.rs:133,151,168` | WaitQueue slow paths; read/write explicitly defer initial atomic checks |
| `WaitQueue::wait_until` | `ostd/src/sync/wait.rs:69` | Fast condition can return; otherwise waits |
| `Waiter::wait`, `wait_until_or_cancelled` | `ostd/src/sync/wait.rs:186,196` | Reaches scheduler park/switch |
| `Task::yield_now` | `ostd/src/task/mod.rs:113` | Scheduler yield → reschedule → processor switch |
| `switch_to_task` | `ostd/src/task/processor.rs:40-41` | Direct check before context switch |
| `halt_cpu` | `ostd/src/task/preempt/mod.rs:22-23` | Direct atomic-mode check |
| `might_preempt` | `ostd/src/task/scheduler/mod.rs:427` | Conditional reschedule; `should_preempt` gate is not modeled as an effect refinement |

`RwMutex` acquisition is a **may-sleep** operation: an uncontended acquisition
need not execute the check. A real warning on this path denotes a possible
contention-triggered panic, not a panic on every call. `might_preempt` also has
runtime gating; graph reachability alone is not path feasibility.

| Atomic guard or family | Source anchor | Mode evidence |
|---|---|---|
| `DisabledPreemptGuard` | `ostd/src/task/preempt/guard.rs:9` | Increments/decrements per-CPU preemption count |
| `DisabledLocalIrqGuard` | `ostd/src/irq/guard.rs:39` | Saves/disables IRQ state and restores on drop |
| `SpinLockGuard<T,G>` | `ostd/src/sync/spin.rs:137` | Contains `G::Guard` |
| `RwLockReadGuard` | `ostd/src/sync/rwlock.rs:280` | Contains guardian's read guard |
| `RwLockWriteGuard` | `ostd/src/sync/rwlock.rs:313` | Contains guardian's write guard |
| `RwLockUpgradeableGuard` | `ostd/src/sync/rwlock.rs:354` | Contains guardian evidence |
| `RcuReadGuard`, `RcuOptionReadGuard` | `ostd/src/sync/rcu/mod.rs:73,113,207` | Inner guard disables preemption |
| `&dyn InAtomicMode`, references/wrappers | `ostd/src/task/atomic_mode.rs:86`; `xarray/src/lib.rs:196` | Trait evidence / recursively contained guard |

`SpinGuardian` requires atomic evidence (`ostd/src/sync/guard.rs:11`).
PreemptDisabled uses a preemption guard; LocalIrqDisabled uses an IRQ guard;
WriteIrqDisabled uses a preemption guard for reads and IRQ guard for writes.
MutexGuard and RwMutex guards are **not** atomic guards by themselves. Recursive
field traversal recognizes kernel wrapper types such as VtManagerGuard,
LockedXArray, closure captures, tuples and Option<Guard>. Raw pointers,
PhantomData and MaybeUninit do not by themselves prove a live guard.

The forward dataflow marks guard parameters initialized, generates guard locals
on assignments/normal call returns, kills whole-local moves, Drop and
StorageDead, and joins with union. Calls are checked before moving arguments, so
a guard consumed by a callee is conservatively live at that call. Partial moves
retain the parent. Parameters that are references to guards count as atomic
context. Borrow lifetime expiry is not modeled, which can retain stale reference
locals after their owner was dropped.

`may_sleep` is reverse reachability from the check. `called_in_atomic` starts
from guard parameters, callees/callbacks at guard-live sites, and recovered
IRQ/softirq/timer roots, then propagates forward. The dual check requires both no
local guard and absence from `called_in_atomic`. Of 6,804 aster_core sleeping-call
sites, 689 pass that model, 170 have a local guard, and 5,945 have only an inherited
atomic possibility. Removing CHA effects from propagation eliminates 5,705 of
the latter possibilities. Because external and hidden calls remain incomplete,
**none of the 689 is exported as an unconditional certificate**.

### Top 30 hand review

The full function ID, span, guard types, callee and check chain for each row are
in `triage.json`. Rankings are deterministic diagnostic order, favoring direct
suffixes, aster_core sites and shorter paths; they are not severity scores.
Verdicts address the shown witness, not every alternative target.

| Rank | Site (kernel/core/src unless OSTD) | Judgement and reason |
|---:|---|---|
| 1 | `fs/fs_impls/devpts/mod.rs:225`, `node.ino` | False positive, CHA: slave table contains PtySlaveInode, not exFAT |
| 2 | same, `node.type_` | False positive, same receiver mismatch; actual metadata lock is a spin RwLock |
| 3 | `fs/vfs/notify/inotify.rs:187`, add_watch | **Real potential hazard:** watch_map spinlock → exFAT `fs()` → RwMutex read |
| 4 | `inotify.rs:219`, remove_watch | **Real potential hazard:** same nested-lock pattern |
| 5 | `inotify.rs:394`, fdinfo `inode.fs()` | **Real potential hazard:** exFAT metadata acquisition under watch_map spinlock |
| 6 | `inotify.rs:399`, fdinfo `inode.ino()` | **Real potential hazard:** exFAT `ino()` takes the same sleeping lock |
| 7 | `vm/page_cache/mod.rs:286` | False positive, transfer: callee consumes LockedXArray and releases it before waiting |
| 8 | `inotify.rs:394`, fdinfo `fs().sb()` | **Real potential hazard:** ext2 superblock RwMutex read under watch_map spinlock |
| 9 | `net/socket/ip/stream/mod.rs:320` | Runtime Once state: SockFs initializer already ran during fs init |
| 10 | `process/rlimit.rs:158` | Runtime Once state: initial UserNamespace established before process.run |
| 11 | `vm/page_cache/vmo/mod.rs:1214` | False positive, stale CursorMut reference: owner explicitly dropped at 1211 |
| 12 | `net/socket/ip/stream/mod.rs:317` | Runtime Once state: same SockFs initialization suffix as row 9 |
| 13 | `net/socket/ip/datagram/mod.rs:263` | Runtime Once state: initial user namespace already exists |
| 14 | `net/socket/ip/datagram/mod.rs:280` | Same namespace initialization suffix |
| 15 | `net/socket/ip/stream/mod.rs:655` | Same namespace initialization suffix |
| 16 | `net/socket/ip/stream/mod.rs:742` | Same namespace initialization suffix |
| 17 | `net/socket/netlink/common/mod.rs:217` | Same namespace initialization suffix |
| 18 | `net/socket/netlink/common/mod.rs:234` | Same namespace initialization suffix |
| 19 | `net/socket/netlink/common/mod.rs:243` | False positive, transfer: options guard dropped before membership update at 325/333 |
| 20 | `net/socket/unix/datagram/socket.rs:234` | Runtime Once state: initial user namespace already exists |
| 21 | `net/socket/unix/datagram/socket.rs:251` | Same namespace initialization suffix |
| 22 | `net/socket/unix/stream/socket.rs:434` | Same namespace initialization suffix |
| 23 | `net/socket/unix/stream/socket.rs:451` | Same namespace initialization suffix |
| 24 | `net/socket/ip/stream/mod.rs:259` | Same namespace initialization suffix, reached through port privilege check |
| 25 | `net/socket/ip/stream/mod.rs:465` | Same namespace initialization suffix |
| 26 | `net/socket/ip/stream/mod.rs:230` | Same namespace initialization suffix |
| 27 | `ostd/src/sync/rwlock.rs:308` | Unproved concrete instantiation / CHA false positive: generic Debug selects sleeping BioRequestSingleQueue Debug |
| 28 | `ostd/src/sync/rwlock.rs:348` | Same generic Debug mismatch |
| 29 | `ostd/src/sync/rwlock.rs:422` | Same generic Debug mismatch |
| 30 | `ostd/src/sync/spin.rs:173` | Same generic Debug mismatch |

The real family comprises five call sites in three inotify operations. The
watch-map lock is a SpinLock (`inotify.rs:47`), retained through add/remove and
fdinfo iteration. exFAT implements `ino` and `fs` using `inner.read()`
(`exfat/inode.rs:1472,1598`); ext2 `FileSystem::sb` calls `super_block`, whose
implementation calls `RwMutex::read` (`ext2/impl_for_vfs/fs.rs:44`,
`ext2/fs.rs:236`). Inotify can hold these filesystem inode objects, so these are
feasible receiver types, unlike the devpts warning. The generic wait/scheduler
suffix reaches `might_sleep` while the caller's preemption guard remains alive.

A defensive repair should reduce the spinlocked section to watch-map bookkeeping
and keep owned inode/subscriber references while accessing potentially sleeping
filesystem metadata outside that section, preserving watch update/removal
synchronization. The prototype does not change kernel code.

The other 240 warnings remain available for review. This work does not claim
that all of them are false positives or that the five reviewed sites are the
only hazards in the kernel.

## Soundness limits and their direction

| Mechanism / limitation | Direction and consequence |
|---|---|
| Trait CHA includes unrelated impls; Fn node includes unrelated callback bodies | Over-approximation within collected candidates; false needs/sleep/atomic propagation |
| Success/error paths, hardware predicates, Once completion and bootstrap flag not refined | Over-approximation of possible reads/sleeps; missing must facts |
| Must summary uses dominating blocks only | Under-approximation of definite initialization, causing extra obligations; not a license to claim may-inits definite |
| Guard Option variants, reference lifetimes, partial moves, callee consumption not precise | Usually over-approximation: stale guards and transfer false positives |
| Atomic mode propagated through all calls even if a consumed guard is released | Over-approximation of inherited atomic context; many unproved dual checks |
| All IRQ/timer roots assigned very early phases | Extra init obligations; actual registration/enabling needs a separate ordering proof |
| Missing trait impls in unanalysed crates, unknown fn pointers, static inventory/FFI/assembly callbacks, default method specialization | **Possible misses**; call graph is not globally sound |
| External adapter bodies and callback effects not fully walked; return-value function pointers lose targets | **Possible misses**; broad Fn CHA does not repair every external edge |
| Partial destructor modeling, external mem::drop, erased/container pointee destruction | **Possible misses** of sleeping destructors and init readers; field traversal can also over-approximate inactive variants |
| Static provenance is flow-insensitive and field-insensitive; accessor returns and aliases are incomplete | Can associate unrelated objects (false positives), or miss a static read; a unique may-set is not a general must-alias proof |
| `get` result escaping a helper, non-immediate unwrap, nonstatic Once fields | **Possible misses** in the panic-site census and requirements; 96 unassociated operations are explicit |
| CPU-local wrappers collapsed to a global identity | **Possible false discharge** across CPUs; indexed `initialized(X,cpu)` facts are required for a proof |
| Raw IRQ/preemption changes, mem::forget leaks, indirect guard ownership, generic associated guard types, recursion depth limit | **Possible misses** of atomic mode; initialization/move tracking does not prove absence of such context |
| Entrypoint names/API rules are a finite model, not a complete scheduler/hardware proof | **Possible misses** from unrecognized roots; phase-model results are conditional |
| Closed-world build contains one feature/target/profile configuration | **Possible misses** in other configurations; release removes Mutex's debug fast-path check |
| Panic/assert failure branches are included without value invariants | Extra context obligations on paths that may be impossible for independent reasons |

A full proof needs a closed call graph (or sound unknown effects), complete
lifecycle roots, per-CPU/field-sensitive static identities, guard ownership and
release summaries, and validated primitive/Once semantics. A promising next
step is to combine the two effects: a known initialized singleton suppresses
its initializer's sleep effect. Rows 9–10 and 12–26 demonstrate why treating all
Once callbacks as unconditional may-sleep paths is unnecessarily pessimistic.
The next precision improvement for init order is registration-aware entry facts
and Result/path-sensitive must effects, rather than additional handwritten
per-function contracts.
