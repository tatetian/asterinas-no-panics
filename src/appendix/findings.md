# G. Findings

The task statement says that verification "may find panicking bugs, and kernel developers
can fix these bugs". Even at prototype scale, the work surfaced candidates.
They are recorded here for triage.

**Status of these findings.** Each was established by reading the source (and, where noted,
by executing the extracted logic on the host). None was reproduced on a booted kernel.
Some are intentional fail-stops. They are listed because, under the property this book is
about, each is a reachable call to the panic handler that must be either removed,
converted to an error, or accepted as an explicit assumption.

## G.1 Kernel: panics on malformed external data (J8)

| Location | Trigger | Path |
|---|---|---|
| `kernel/core/src/fs/initramfs.rs:51` | an initramfs shorter than 4 bytes | `&initramfs_buf[..4]` |
| `kernel/core/src/fs/initramfs.rs` `strip_gzip_header` | a gzip header shorter than 10 bytes (e.g. `[0x1f, 0x8b, 8, 0]`) | `&buf[pos..]` with `pos = 10` |
| same | `FEXTRA` flag set and fewer than 12 bytes | `buf[pos + 1]` |
| same | `FNAME` or `FCOMMENT` flag set and no NUL terminator | `position(..).unwrap()` |

The function documents its panic ("Panics if `buf` contains an invalid or incomplete gzip
header"), so this is a known fail-stop on boot-loader-supplied data rather than an
oversight. Under the design's policy for J8 it should become a boot error returned to the
caller — which already returns `Result` — and reported through the single boot-fatal exit.
The four triggers were reproduced by running the extracted parsing logic on the host.

## G.2 Kernel: panics the code itself flags as unresolved (J9)

| Location | Code | Condition |
|---|---|---|
| `kernel/core/src/fs/fs_impls/exfat/inode.rs:1438` | `inner.get_parent_inode().unwrap()` in directory iteration | the parent inode is no longer in the file system's table of opened inodes |
| `kernel/core/src/fs/fs_impls/exfat/inode.rs:341` | `get_parent_inode().unwrap_or_else(\|\| unimplemented!())` in `write_inode` | same |
| `kernel/core/src/device/misc/tdxguest.rs:126` | `_ => todo!()` when converting a `TdCallError` | an error variant not listed in the `match` |

`get_parent_inode` carries the comment *"FIXME: What if parent inode is evicted? How can I
find it?"*; it looks the parent up by hash in a table from which inodes are removed on
eviction. Whether eviction of a parent while a child is in use is reachable depends on the
inode cache's policy; the code does not rule it out.

## G.3 Kernel: constructor preconditions beyond the documented one

`RingBuffer::new` in `kernel/libs/ring-buffer` documents a panic when the capacity is not a
power of two. Source tracing during the verification attempt found three further panicking
inputs on a 64-bit target:

| Call | Path |
|---|---|
| `RingBuffer::<()>::new(1)` | a zero-sized item type yields zero frames; `alloc_segment(0)` returns `InvalidArgs`; the constructor unwraps it |
| `RingBuffer::<u16>::new(1 << 63)` | `checked_mul(2)` returns `None`; unwrapped |
| `RingBuffer::<u8>::new(1 << 63)` | the frame count reaches OSTD's `Layout` construction, whose `unwrap` fails |

Whether any is reachable depends on callers (pipes, PTYs, TTYs, evdev, Unix stream
sockets): if a capacity can be influenced from user space — a pipe-size `fcntl`, for
instance — the second and third matter. A fallible constructor was written and verified in
isolation (`prototypes/verified-modules/proposals/ring-buffer-fallible.patch`); migrating
the callers is a design decision and was not attempted.

## G.4 Kernel and OSTD: functions that panic unconditionally

The binary audit identifies functions whose compiled body consists only of a call to a
panic entry point.

| Function | Source | Comment |
|---|---|---|
| `<T as ProcFileOps>::read_at` / `write_at` for handle-based procfs files (`/proc/[pid]/mem`, `/proc/[pid]/maps`) | `kernel/core/src/fs/fs_impls/procfs/template/file.rs:175` | `unreachable!("read_at is never called when open returns Some(_)")` — relies on a VFS protocol; see [Indirect Calls](../design/dispatch.md#preconditions-on-trait-methods) |
| `NvmePciDriver::on_release` | `kernel/core/comps/nvme/src/transport/pci/driver.rs:38` | `panic!("nvme driver removal is not supported")`; reachable if the driver can be unbound |
| `<DynamicStorage<T> as Drop>::drop` | `ostd/src/cpu/local/dyn_cpu_local.rs:56` | `panic!("Do not drop DynamicStorage<T> directly ...")` — a destructor used as a run-time lint; exactly the kind of call the hardened drop rule must see |
| `<&NoAttr as Debug>::fmt` | `kernel/core/src/net/socket/netlink/message/attr/noattr.rs` | uninhabited type; unreachable by construction (the audit sees an `ud2`) |

## G.5 Kernel: boot-time fail-stops

The census classified several `unwrap`/`expect` calls in `kernel/core/src/init.rs` and
`kernel/core/src/fs/mod.rs` as intentional: failure to initialise components, to open the
console, or to spawn the init process ends the boot. They are legitimate, and under the
design they move to the audited boot-fatal exit.

## G.6 OSTD: undocumented panic conditions

Formalising OSTD contracts requires stating when each function panics.
For `FrameAllocOptions::alloc_segment` (`ostd/src/mm/frame/allocator.rs`) the source
contains a multiplication, a `Layout` construction with `unwrap`, and an `unwrap` on the
conversion of the allocated range, none of which is reflected in a `# Panics` section.
The contract written for the prototype had to add a bound on the frame count and an
initialised-allocator condition.

## G.7 Kernel: sleeping while holding a spin lock (J6)

Found by the ghost-context prototype ([Appendix E](ctx-prototype.md)).

`InotifyFile` keeps its watch table in a spin lock
(`watch_map: SpinLock<HashMap<u32, SubscriberEntry>>`, `kernel/core/src/fs/vfs/notify/inotify.rs:47`).
Three operations call `Inode` methods while holding it:

| Site | Call under the spin lock |
|---|---|
| `inotify.rs:187` (`add_watch`) | `inode.fs()` |
| `inotify.rs:219` (`remove_watch`) | `inode.fs()` |
| `inotify.rs:394`, `:399` (`fdinfo` formatting, iterating `watch_map.lock()`) | `inode.fs().sb()`, `inode.ino()` |

For most file systems these are field reads. For exFAT they are not:

```rust
// kernel/core/src/fs/fs_impls/exfat/inode.rs
impl Inode for ExfatInode {
    fn ino(&self) -> u64 { self.inner.read().ino }          // inner: RwMutex<ExfatInodeInner>
    fn fs(&self) -> Arc<dyn FileSystem> { self.inner.read().fs() }
}
```

and ext2's `FileSystem::sb` takes an `RwMutex` as well.
An `RwMutex` read that finds the lock write-held waits; waiting reaches
`switch_to_task`, which calls `might_sleep()`, which panics when the preemption count is
non-zero — as it is under a spin lock.
The trigger is therefore a race: an inotify watch on an exFAT (or ext2) inode, a concurrent
writer holding that inode's `RwMutex`, and one of the three operations.
The uncontended path does not sleep, which is why ordinary testing would not see it.

This is the textbook case for the context effect: the fact that decides safety ("may
`Inode::ino` sleep?") is a property of an *interface*, the violation spans two subsystems,
and it manifests only under contention.
The repair is either to keep the spin-locked section to table bookkeeping, or to declare
`Inode::ino`/`fs` non-sleeping and fix the implementations that violate it
(an inode number behind a sleeping lock is arguably the real defect).

## G.8 Kernel: internal APIs wider than their uses

Found by the in-place verification attempts ([Appendix D](verified-modules.md)) and the
context analysis. None is reachable from user space through today's callers; each is a
panic condition that nothing but the current set of callers rules out, which is the kind
of fact that erodes.

| API | Panic condition | Today's callers |
|---|---|---|
| Atomic wrappers generated by `define_atomic_version_of_integer_like_type!` (some twenty types, e.g. `AtomicNice`, `AtomicSigSet`, `AtomicPid`, the IPC `AtomicStatus`): `load(ordering)`, `store(ordering)` | `load` with `Release`/`AcqRel`, `store` with `Acquire`/`AcqRel` panic in `core` | pass valid constant orderings |
| `IpcIds::insert_at(id, ..)` (`kernel/core/src/ipc/ipc_ids.rs:97`) | calls `IdAlloc::alloc_specific(id)`, which indexes its bit set without a check (documented under *Panics*); an `IpcId` is globally valid, not valid *for this table* | the only table is created with the maximum id |
| `Debug` for `BioRequestSingleQueue` (`kernel/core/comps/block/src/request_queue.rs:124`) | takes a `Mutex` in `fmt`; formatting it under a spin lock or in an interrupt handler would sleep | not formatted in atomic context today |
| `Nice`/priority conversions through ranged integers | constructors assert the range | callers validate |

The first mirrors `core`'s own atomics, which have the same conditional panic; for the
verifier it is simply a precondition on a constant argument, discharged at each call site
once the contract exists (`kernel/libs/atomic-integer-wrapper/src/lib.rs:139`).
The first two have proposed patches in `prototypes/verified-ipc/proposals/` and
`prototypes/verified-sched/proposals/`. The third comes from the context analysis, which
checks every implementation of an interface against the interface's declared effect
bound: with the 31-bound protocol, 25 `Debug` and `Display` implementations may sleep,
most of them the `fdinfo` formatters under `/proc`, which take locks to read the state
they print. (In total 855 implementations exceed a declared or default bound; most of
those are kernel-interface methods that rely on a global initialised after boot, which
is a question for the interface's bound rather than a defect.)

## G.9 Kernel: destructors that may sleep, reachable under a spin lock (unconfirmed)

The context analysis reports 16 call sites in atomic mode with a concrete call chain to a
sleeping operation, all of one shape: dropping a reference-counted handle whose last
reference would run a destructor that takes a sleeping lock
(`MountNamespace::drop` takes `MountTopology::write_lock`,
`kernel/core/src/fs/vfs/path/mount_namespace.rs:313`).
Whether the dropped reference can be the last one at those sites is an ownership question
the analysis cannot answer; we did not establish a triggering execution, and in several
of them another reference demonstrably exists. We list the family because it is a hazard
class that is invisible in review — nothing at the site mentions a lock — and because
deciding it needs a structural fact (J7), which makes it a concrete test case for that
part of the design.

## G.10 Kernel: defects that are not panics

Found while proving arithmetic in the scheduler ([Appendix D](verified-modules.md), round 3).
They are outside the property this book is about; we record them because they were found
by the proof effort and reproduced.

| Location | Defect | Effect |
|---|---|---|
| `kernel/core/src/sched/sched_class/time.rs`, `tsc_factors` | The loop that reduces 10⁹ : TSC-frequency is not a correct GCD: it stops as soon as a remainder reaches 1 and then divides both numbers by the *previous* remainder. For coprime inputs the result is not the reduced ratio. | For 1,000,000,001 Hz the factors are (1, 1). Over 200,000 random frequencies between 1 and 4 GHz we measured a relative error of at most 2·10⁻⁵ in the ratio, and none for frequencies that are multiples of 1 kHz: an inaccuracy in time-slice constants, not a failure. A frequency of 1 Hz would give a zero factor. |
| `kernel/core/src/sched/sched_class/fair.rs`, `time_slice` | `period * cur_weight / (total_weight + cur_weight)` is computed in `u64` without a bound on the accumulated weight | wraps only for absurd weights; the proof needed either a bound on `total_weight` (a relational invariant over the run queue) or wider arithmetic, and the agent proposed the latter |

## G.11 Verifier: soundness gaps

| Tool | Finding | Evidence |
|---|---|---|
| Flux (`94a2273`), no-panic mode | Implicit drop of a value whose `Drop` implementation (in another crate) panics is accepted | `prototypes/patterns/flux/soundness/`, `prototypes/flux-census/soundness-probes/drop_external.rs` |
| Flux | Call through a function pointer is accepted, including a pointer initialised to an external panicking function | `soundness-probes/fn_pointer_*.rs` |
| Flux | `panic!` inside an `async` block, and awaiting an external panicking future, are accepted | `soundness-probes/async_*.rs` |
| Flux | With an include filter, bodies outside the filter are assumed panic-free callees (the crate-wide default applies to them although they are not checked) | `prototypes/verified-modules/REPORT.md` |
| Flux | Default overflow mode (`none`) accepts a function that panics after wrap-around in a release build | this book, [The Verifier](../design/verifier.md) |
| Flux | With `panic = "abort"`, a call to a library function that has no contract is accepted although the function's body contains a built-in check that can fail (division by zero, index out of bounds). Found later than the others, and fixed; see [G.14](#g14-verifier-built-in-checks-in-library-bodies-were-ignored) | `prototypes/verified-ring-buffer/flux-assert-fix.patch`, `results/logs/extension-probe.log` |
| Verus (`0.2026.12.20`) | A caller dropping a value with an unverified panicking destructor verifies, also with `--no-cheating`; functions may unwind by default | `prototypes/patterns/verus/logs/probe_drop*.log` |

The fourth and fifth are behaviours of options, not defects, but they are traps for anyone
reading "0 errors" as "cannot panic". Each accepted program of the first five rows was
compiled and run, and panicked.

The refinement-layer probes (`prototypes/refinement-probes/`), written after the
review, add two entries of a different kind. Neither is a defect in Flux's checking of
what it is told; both are ways of telling it something false without anything noticing.

| Where | Finding | Evidence |
|---|---|---|
| Flux, `assume_parametric` | With the contract `no_panic` + `assume_parametric(T)` on `core::mem::take`, a function that takes a refined field (leaving `T::default()`, here 0, behind) and then divides by it is accepted. Nothing checks that a function so annotated creates no value of `T`. The round-3 specification crates use the attribute 37 times, on functions for which it is true | `p04_take_assume_parametric.rs`; without the contract the same program is rejected (`p03_mem_take.rs`) |
| This design's gate | A constant redefined under `#[cfg(flux)]` shadows a glob import in the build the verifier sees and does not exist in the build that ships. The verifier proves an index in bounds for the value 64; the kernel runs with 96. The first version of the gate (erasure plus binary identity) passes such a change | `p01_cfg_shadow.rs` |
| Flux, robustness | Coercing a function with a refined parameter to `Box<dyn Fn>` is an internal error (`flux-refineck/src/checker.rs`) | `p08_boxed_closure_refined.rs` |

The other twelve probes of that suite are rejected, among them: a generic helper that
overwrites a refined field with `T::default()`, a derived `Default` and a `static`
initialiser that violate a field refinement, an owned value whose invariant is broken
before its destructor runs, a function with a refined parameter coerced to an `fn`
pointer, an implementation stricter than its trait called through `dyn`, and signed
`MIN / -1`.

A different kind of problem, in the specifications shipped with Flux rather than in the
checker: `Iterator::next` is specified with a finite, strictly decreasing size for
*every* iterator. The retained control (`prototypes/contract-ablation/repros/iterator-control/`)
shows that a valid infinite iterator is rejected under this model and verifies without
it. That is an incorrect contract, not an accepted panic; whether a client can exploit it
to have a panicking program accepted was not tested.

## G.12 Verifier: robustness

Flux internal errors encountered on kernel code, each with the location in Flux's source
where it fails. Reproducers are under `prototypes/flux-census/repros/` and in the pattern
suite's `experiments/`.

| Construct | Symptom |
|---|---|
| Coercion `Arc<T>` → `Arc<dyn Trait>` (also redundant auto-trait coercions) | internal error in subtyping (`flux-infer/src/infer.rs`) |
| Calling through `&dyn Fn(..)` | assertion failure in `flux-infer` |
| Lending iterator with a generic associated type (`CpioDecoder::next`) | projection normalisation failure |
| `bitflags`-generated forwarding methods | associated-type mismatch (356 generated items) |
| `impl Iterator + '_` return type capturing a lifetime (`SigDispositions::iter`) | failure while lowering the opaque type |
| Extern specs with a refined associated sort on a reference type | sort mismatch reaching the fixpoint solver instead of a specification error |
| One 300-line function of bit tests (`fill_feature_info`), and the generated system call dispatcher | solver timeout / very long solving time |
| Macro-generated code from external crates | include filters match it unintentionally |

In the whole-crate run, {{#include generated/exclusion-count.md}} items had to be excluded
to let the run complete.

## G.13 This design: errors found by review

An external review of this document, by a reader acting as a verification researcher,
found errors in the design itself. They are listed here because a design that reports
the tool's defects should report its own.

| Error | Consequence | Fix, and where |
|---|---|---|
| The theorem did not follow from its premises: the trust ledger was unconstrained, and conditions on parametricity, closed models, fabrication of values, and "verified program = shipped program" were missing | a ledger assuming everything satisfied every condition; an accepted panic was constructible within the stated rules | theorem restated relative to a constrained ledger, with conditions C4 and C5 ([Theorem](../overview/theorem.md)) |
| The gate compared two builds that the verifier never saw | an item under `cfg(flux)` passes the gate while the verifier checks a different program | allow-list of attribute forms and a MIR comparison ([Agents](../design/agents.md#gate)); not implemented |
| The invariant rule relied on `assume_parametric`, which the book never mentioned | 37 unrecorded trusted statements; a false one is an accepted panic | rules R-Param, R-Model, R-Fabricate, R-Index ([Hardening](../design/hardening.md#rules-for-the-refinement-layer)); not implemented |
| The frame-local rule for scoped context facts ignored handlers that OSTD calls on the current thread's stack | a borrow held across a blocking call or a user-memory access would not be flagged, although the schedule and page-fault handlers borrow the same cell | nested-entry table and an interrupt-level component ([Ghost Context](../design/ghost-context.md#nested-entries)); not prototyped |
| Inferred effects were described as modular | parallel workers and unrelated edits interfere through them | declared effects at module boundaries ([Ghost Context](../design/ghost-context.md#declared-effects-at-boundaries)) |
| "Behaviour-preserving" code changes had never been run | — | both modified kernels now boot and pass the regression tests the baseline passes (`prototypes/boot-test/`) |

None of these errors corresponds to a known bug in today's kernel. The only exclusive
borrow of the cell in the fourth row is a temporary that dies in its statement.

## G.14 Verifier: built-in checks in library bodies were ignored

This defect was found during the ring-buffer case study
([Appendix I](ring-buffer.md#a-defect-in-the-verifier)), after the rest of this book was
written. It affects numbers reported elsewhere in the book, so it is described here in
full.

**What was wrong.** When checked code calls a library function, and no contract says that
the function does not panic, Flux decides the question by reading the function's compiled
body and everything that body calls. That walk skipped a built-in check (Rust's checks
for division by zero, for an index out of bounds, for arithmetic overflow) if the check
was marked as unable to *unwind*. In a build with `panic = "abort"` every check is marked
that way. The kernel is such a build. So in the kernel's configuration, and not in the
default configuration of a development host, the walk treated every built-in check inside
library code as if it could not fail.

Explicit panics were not affected: `panic!`, `unwrap` and `expect` are calls to the panic
machinery and were always followed. Checks in the code *being verified* were not affected
either; the type checker proves those, and this walk is not involved.

**How it was found.** For each contract of the ring-buffer proof we asked whether the
proof fails without it. Removing "`usize::div_ceil` does not panic" changed nothing,
although `div_ceil` divides. Two probes then confirmed the cause: calls to
`i64::rem_euclid(n, d)` and `u32::div_ceil(n, d)`, with no contract and no constraint on
`d`, were accepted in the kernel's configuration and rejected on a host.

**The fix** replaces one case of one `match` in Flux: count every built-in check, whatever its unwind action
(`prototypes/verified-ring-buffer/flux-assert-fix.patch`). The fixed verifier is
conservative: it does not look at whether a check in a library body can actually fail. A
function whose check is provably dead, such as `usize::is_multiple_of`, which tests for
zero before it divides, is now reported until it gets a contract.

**Effect on the results of this book.** We repeated the affected runs with the fixed
verifier, in the release configuration.

| Result | Before the fix | After the fix |
|---|---|---|
| Ring-buffer crate ([I](ring-buffer.md)) | 0 diagnostics | 0 diagnostics; one more contract attribute is needed, and was already present |
| Scheduler ([D](verified-modules.md)) | 0 diagnostics in the module | 0 diagnostics in the module |
| System V IPC ([D](verified-modules.md)) | 0 diagnostics in the module | **1**: `sops[i]` on a `Vec` in `sem.rs`, inside `while i < sops.len()` |
| Core kernel, tree of the ring-buffer study | 13,140 diagnostics | 13,233: 93 more, 91 of them at source positions that had no diagnostic before |

The IPC diagnostic is not a possible panic. The contract for indexing a `Vec`, which comes
from Flux's own library, requires the index to be in bounds, and the verifier proves that
at this line. What the contract did not say is "and then the call does not panic". The
unfixed verifier inferred that from the body, wrongly; the fixed one asks for it to be
stated. {{#include generated/ipc-recheck.md}}

The 91 new positions in the core kernel are calls that the unfixed verifier accepted
without a reason:

| Calls | Function | Can the check fail? |
|---:|---|---|
| 46 | indexing a `Vec` (no contracts for `alloc` were loaded in that run) | yes, if the index is out of bounds |
| 26 | `is_multiple_of` | no: the function tests for zero first |
| 10 | constructors and accessors of `Duration` (`from_millis`, `from_nanos`, `subsec_micros`) | not examined one by one |
| 5 | `div_ceil` | yes, for a zero divisor |
| 4 | `next_multiple_of`, `is_loopback`, and `+` called through the operator trait | not examined one by one |

The whole-kernel numbers in [Appendix B](flux-trial.md) were measured before the fix, on
a slightly different tree. We did not repeat them. In the run above the fix adds 0.7% to
the count; we expect an effect of that size on the earlier numbers, and have not measured
it.

One more observation. With the build flags used for the scheduler and IPC proofs, which
left overflow checks on in `core`, the fixed verifier reports four further calls in the
scheduler and three in IPC, all to `fmt::Arguments::from_str`. Its body contains
`len << 1`, and with overflow checks on, the compiler emits a check that the shift amount
1 is less than 64. That check cannot fail, and it does not exist in a release build. It is
a reminder that the verifier must run on exactly the configuration that ships
([R-Same](../design/hardening.md)).

**Why the probes missed it.** The 41 probes of [Soundness Hardening](../design/hardening.md)
run on a host, with the default panic strategy. The defect exists only under
`panic = "abort"`. Probes must run in the configuration of the product. The check that
did find it, "does the proof need each thing it trusts?", costs one verifier run per
contract and is now part of the method ([Trust and the TCB](../design/trust.md)).
