`prototypes/ctx-effects-v2/` reimplements the analysis as the
[design chapter](../design/ghost-context.md) now describes it.

**What changed.**
The driver walks *monomorphic instances* from the non-generic functions of the 45 crates,
substituting type arguments and resolving callees as the code generator would
(165,135 instances; 359,701 call sites, 27,766 drop sites). No generic trait call is left unresolved, and 7,792 closure
calls are exact. (Of the 1,596 generic trait calls of iteration 1, 793 have a counterpart among the instances, and 744 of these are exact in every
instance.) Implementations reachable through a trait object are collected at the places
where a concrete type is coerced to `dyn Trait`.
The whole-program "may be called in atomic mode" fixpoint is gone; only the frame-local
rule is checked. A guard moved into a call is not counted as live in the caller.
Callbacks receive the facts of their registration site.
An initialiser passed to an already-initialised `Once` contributes only the destructor of
its captured values.

Three treatments of dynamic dispatch were compared:

* **join** — a `dyn` call may reach any implementation coerced to that trait anywhere;
* **declared** — a `dyn` call has the effect *declared* for the trait method in a protocol
  file, and every implementation is checked against that declaration;
* **direct-only** — `dyn` calls are ignored (unsound; a lower bound on warnings).

**Sleep in atomic mode.**

| | Iteration 1 | join | declared | direct-only |
|---|---:|---:|---:|---:|
| Call and drop sites with a live atomic-mode guard | 8,412 | 12,996 | 12,996 | 12,996 |
| Sites flagged | 270 | **48** | 1,285 | 32 |
| … in `aster_core` | 170 | 38 | 675 | 28 |
| Functions "possibly called in atomic mode" | 20,568 | not needed | not needed | not needed |

In the *join* treatment, 48 flagged sites remain out of 12,996 (0.4%), within a factor of
1.5 of the unsound lower bound. The five inotify sites
([Findings](findings.md#g7-kernel-sleeping-while-holding-a-spin-lock-j6)) are among them
in every variant; no second confirmed hazard was found.

The *declared* treatment looks worse at first, and that is the interesting part.
Its protocol file declared only fifteen library traits (`Debug`, `Clone`, `Ord`, …) as
non-sleeping and let every other interface default to "may sleep".
The 1,285 flagged sites are then not warnings about code; they are **questions about
interfaces**: is a `Scheduler::enqueue` implementation allowed to sleep? a `Clock`? a
logger? Seven interfaces account for 86% of them.
Answering the obvious ones takes minutes and removes most of the sites:

| Protocol | Interfaces declared non-sleeping | Flagged sites (all / `aster_core`) | Implementations of the added interfaces that may sleep |
|---|---:|---:|---:|
| initial | 15 | 1,285 / 675 | — |
| + scheduler, logger, clock, frame allocator, observer, APIC, network interface, socket-option accessors | 26 | 439 / 159 | 0 with a concrete path to `might_sleep` |
| + frame metadata `on_drop`, `log::Log`, console `send`, TCP congestion control, timer callbacks | 31 | **133 / 79** | 0 |

Each declaration is checked: every implementation of the 16 added interfaces is free of
paths to `might_sleep`. The added bounds also say "needs no initialised global", and 16 implementations of the added interfaces fail that half.

**The bounds are not all met.** In the declared treatment, a result about a caller holds only if every implementation meets the bound of its method. The runs
report 855 to 862 implementations that do not. Most of them (756 of 857 in the first run) need a global that the boot facts do not provide; the other 101 break a bound that was written
explicitly. The numbers of this treatment are therefore conditional. Of the 133 sites that remain, 117 end at 37 methods of 21
interfaces still undecided (`Inode::ino`, `Inode::fs`, `FileSystem::sb`, `VirtioTransport`
methods, …) — the first three being exactly the decision behind the inotify hazard.

The other 16 have a concrete chain to `might_sleep`, and all 16 have the same shape:
a reference-counted temporary is dropped while a spin lock is held, and *if* it were the
last reference, the destructor chain would reach the tear-down of a mount namespace, which
takes a sleeping lock. The kernel is evidently aware of the pattern — `FileTable::close_file`
returns a `ClosedFile` precisely so that the caller can drop it after releasing the lock —
and in the case we traced (`FileTable::dup_exact`, called under the file table's lock) the
candidates are a temporary handle to the current process and a table slot emptied one line
earlier, neither of which can be a last reference.
But "this `Arc` is not the last" is a structural
fact (J7) that the effect analysis cannot see.
Linux has the same problem and solves it by convention: reference drops that may sleep
are deferred (`fput`, `iput`). We return to this in
[Limitations](../discussion/limitations.md).

Declarations on the standard traits are not all satisfied either: the analysis reports
implementations of `Debug`/`Display` that take a sleeping mutex (the block layer's request
queue prints its state under its `Mutex`; inotify's `fdinfo` formatter calls into the file
system). Logging such a value while holding a spin lock would panic.

**Initialise before use.**

| Unwrapping reads of once-initialised globals | Iteration 1 | join | declared |
|---|---:|---:|---:|
| Discharged (of 180); in the last column on condition that the bounds are met | 48 | 90 | 97 |
| … in `aster_core` (of 70) | 12 | 38 | 45 |

Precision doubled. The agent's classification of the 83 that remain under the declared
treatment: lazy or conditional initialisation (18), dispatch still imprecise (18),
initialisation on a `Result` success path that the must-analysis does not follow (15),
hardware-dependent initialisation such as IOMMU, ACPI, or TDX (14),
early interrupt and abort paths (11), per-CPU cells (7).
Most of these are not imprecision to be engineered away: a global that is initialised
only if a device exists *should* be read through a path that handles its absence, or be
covered by a hardware assumption in the trust ledger.
No initialisation-order bug was confirmed.

**Cost.** The protocol file has 46 entries on 22 lines: 15 (later 31) interface patterns, 13 patterns
naming registration functions (thread spawn, work queues, IRQ lines, timers, softirqs,
RCU), 6 naming functions whose execution in atomic mode is OSTD's contract
(scheduler and timer callbacks), and a handful of anchors for the boot sequence.
Extraction and all three analyses take five and a half minutes with a warm build cache; the inference alone takes 104 seconds.

**Conditions of the measurement.** The kernel was built with the `dev` profile, not as a release image. The analysis starts from all non-generic functions of the workspace, which is
more than the linker keeps. None of the 98 calls through function pointers is resolved, and 174 places with inline assembly and 179 functions without a body end the graph. So
handlers that OSTD calls through a pointer are not seen from their call sites.

**A finding about OSTD.** The soundness of the frame-local rule requires that a guard
value be live exactly while its effect on the CPU lasts. The escape analysis reported
places where OSTD deliberately breaks this with `mem::forget` on an interrupt guard — in
the task switch, the halt path, and the hand-off to bottom halves — relying on assembly and
interrupt-return protocols to restore the state. They are inside the trusted framework,
and belong in its contract; the analysis reported no such escape in the core kernel.
