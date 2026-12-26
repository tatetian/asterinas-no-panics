# The Theorem and Its Assumptions

A verification effort is defined by the statement it proves and by what that statement
takes for granted. This chapter fixes both.

It states a theorem and sketches its proof. The sketch has not been turned into a proof,
on paper or in a proof assistant, and several of its premises are not yet checked by any
tool. The last section says which.

## The kernel image

Let **K** be a kernel image: the result of compiling and linking, for one target, one
feature configuration, and one build profile, the crates

* **kernel crates** — the binary crate under `kernel/src`, `aster-core`, the component crates
  under `kernel/comps` and `kernel/core/comps`, and the libraries under `kernel/libs`;
* **OSTD** and its support crates;
* **`core`, `alloc`, `compiler_builtins`**;
* **third-party crates** (`smoltcp`, `hashbrown`, `bitvec`, `spin`, ...).

The theorem is about one image. It is re-established for every configuration that ships
(architecture, feature set); see [Integration, CI, and Rollout](../design/rollout.md).

## Fatal sinks

A **fatal sink** is one of the following four things:

1. a call to `core::panicking::panic_fmt` or `core::panicking::panic_nounwind_fmt`
   (the only callers of the `panic_impl` language item, hence of `#[panic_handler]`);
2. an abort: `core::intrinsics::abort` and its relatives, which compile to a trap
   instruction rather than a call;
3. a call to an OSTD function that stops the machine to report a failure. The list is
   part of the trust ledger. Today it has one entry, `ostd::panic::abort`.
   `ostd::power::poweroff` and `ostd::power::restart` are *not* sinks by themselves: a
   requested shutdown calls them too. They are sinks when called with a failure exit
   code, which makes the argument an obligation at each call site.
4. an instruction in OSTD that raises a processor exception in kernel mode because of a
   value that the kernel supplied. For example, `WRFSBASE` raises one for an address that is
   not canonical, `XRSTOR` for a malformed floating-point image, and `IRETQ` for an invalid
   return address. OSTD cannot continue from such an exception. Rust knows nothing about it:
   the source shows an ordinary call that returns. These instructions are therefore part of
   the trust ledger, each as a precondition in the contract of the OSTD function that
   executes it.

   The first version of this theorem had only items 1 to 3. The
   [kernel-scale experiment](../experiment/proof.md#panics-that-are-not-in-the-code) found
   three bugs that it did not cover.

A **panic site** is a MIR terminator through which a function can reach a fatal sink:
an `Assert` terminator, a `Call`, a `Drop`, or a `TailCall` whose callee may reach a sink.
The operation at a panic site may execute a million times a second — an index into an
array, an `unwrap` of a value that is always `Some`. What must never execute is its
*failure edge*. The proposition "the failure edge of this terminator is taken in no
execution" is the **obligation** attached to the site.

Two sinks are tracked but *excluded* from the theorem, to keep the stated assumptions
honest and visible: the allocation-failure handler (`handle_alloc_error`) and the
stack-overflow handler.

One sink is *permitted in one phase*: `boot_fatal`, the designated exit for a boot that
cannot continue (no usable memory, no root file system). Each of its call sites carries a
cause from an enumerated, reviewed list. `boot_fatal` is part of the design; the kernel has
no such function today.

The **boot phase** is the execution of the boot processor's initial thread up to its call
of `finish_boot`. Everything else is the **running phase**: every interrupt handler, every
other processor, every spawned task, and the boot thread after that call. The phases
overlap in time. A task spawned during boot is in the running phase from its first
instruction. This is why `boot_fatal` is callable only from functions that are reachable
from no spawned task, registered handler, or secondary-processor entry: a syntactic
condition on the call graph, checked with the rest of
[the context protocol](../design/ghost-context.md).

## The trust ledger as a parameter

The theorem is relative to a **trust ledger** **L**: the list of every statement the proof
uses without proving it. Each record is a contract for one function, type, or
environment fact, with its side conditions and a category
([Trust and the TCB](../design/trust.md)). Stating the theorem for a given **L** makes the
strength of the result visible: a ledger that assumes "every function in `aster-core`
never panics" satisfies every condition below and proves nothing.

So the ledger is constrained. In the target state:

* No function body of a kernel crate is trusted. The only kernel-crate bodies outside the
  verified set are those produced by `derive` macros and enumerated one by one (category
  `DERIVE`), each with a contract checked against the macro's expansion.
* The categories that may remain are the ones no proof inside the kernel can remove:
  library and OSTD contracts (`LIB`, `OSTD`, `FMT`, `GEN`), side conditions of the proof
  rules (`PARAM`, `MODEL`, `LAW`), the standing assumptions (`A3`, `A8`, `CFG`, `ENV`), and
  context conditions discharged by the context analysis (`CTX`).
* The categories `INV` (an invariant of kernel data that was assumed), `EXCL` (a body
  that was not checked) and `IDIOM` (a coding pattern taken on faith) are empty.

A ledger that does not meet these constraints gives a weaker theorem, which the design
calls *conditional* and tracks module by module
([Rollout](../design/rollout.md#conditional-completion)).

## Statement

> **Theorem (panic freedom of K relative to L).**
> Assume A1–A8 below and that every record of **L** is true. Then in every execution of
> K — for all inputs from user space and devices admitted by A6, and all interleavings of
> threads and interrupts —
>
> * **(running phase)** no fatal sink is reached by code in the running phase;
> * **(boot phase)** the only fatal sink reached by the boot thread is `boot_fatal`, with
>   one of the enumerated causes.

A deployment that additionally assumes its boot environment to be well-formed (as part of
A6) obtains the unconditional statement: no fatal sink, ever.
Keeping the two apart matters: "the kernel never panics on any system call" is a property
of the kernel; "the kernel boots on this board" is a property of the kernel and the board.

The theorem follows from five conditions on K and **L**. All five are meant to be checked
mechanically. A sixth check is not a premise of the proof.

> **C1 (coverage).** Every function instance linked into K belongs to exactly one of three sets:
> **V** (verified), **S** (summarised), or **T** (trusted).
> The classification is per *monomorphic instance*; a generic function is in **V** only if
> the verifier's proof covers every instance in the image. Every member of **T** has a
> record in **L**.
>
> **C2 (verification).** Every function in **V** is accepted by the verifier in no-panic mode
> against its contract, using only the contracts of its callees.
> Every function in **S** is first-order (it calls no function it received as an argument
> or through a trait bound) and is shown by effect inference over its MIR to have no fatal
> sink in its transitive call tree.
> Every function in **T** has a contract in **L** which states that, under its
> precondition, it reaches no fatal sink (other than `boot_fatal`, for boot-phase
> functions).
>
> **C3 (closure).** Every control transfer into **V** from outside it establishes the
> precondition of the function it enters. There are three kinds.
> *Roots*: the machine entry points and the interrupt, exception, and secondary-processor
> entries, whose precondition is given by the context protocol.
> *Escaped functions*: callbacks handed to OSTD and methods in vtables of traits declared
> outside **V**, whose precondition is the declared contract of the interface.
> *Arguments of higher-order library functions*: a closure passed to `Option::map`, to an
> iterator adaptor, or to `sort_by` may have a refined parameter; the library function
> belongs to **T**, and its contract says with which arguments it calls the closure.
> That contract is justified by parametricity (C5) where the argument is a value the
> library function was given, and is an ordinary trusted statement otherwise.
>
> **C4 (same program).** The program the verifier checked is the program that ships:
> every function body in **V** has the same MIR in the verification build and in the
> shipping build, and both use the shipping build's compiler, profile, target, and
> features.
>
> **C5 (side conditions of the proof rules).** The rules by which the verifier assumes a
> type's invariant are sound only under conditions that the verifier does not check by
> itself. Each is either established by a hardening rule or recorded in **L**:
> generic code outside **V** produces values of a type parameter only by moving values it
> was given (`PARAM`); every value of a type that carries an invariant is created by code
> in **V**, by a function whose contract says so, or by a model whose every producer is
> listed (`MODEL`, and no fabrication from bytes or by `Default`); trait
> implementations that library code relies on are lawful where its panic freedom depends
> on it (`LAW`); and the context protocol lists every control transfer that the call
> graph does not contain.

and cross-checked by

> **C6 (binary coverage).** Every fatal-sink call site and trap instruction in the image
> K maps, through debug information, to a record that is proved or assumed.

C1–C5 are checked by the verifier, the gate, and the ledger tooling.
C6 is checked by the [binary audit](../design/binary-audit.md), on the artefact that
ships. It is a check of *coverage*: it detects code and sinks that the source-level
pipeline never saw — a crate left out, a tool-chain helper, a configuration mismatch, a
body the verifier skipped. It cannot detect a missing call edge into a function that was
verified under a precondition (that is C3's job), nor a verified body that differs from
the shipped one in a way that adds no sink (that is C4's).

C5 is the condition that earlier drafts of this design did not state.
[Soundness Hardening](../design/hardening.md#rules-for-the-refinement-layer) gives its
four rules and the experiment that shows they are needed: a three-line specification, of
a kind the prototypes wrote 37 times, makes the verifier accept a program that divides
by zero.

### The three sets

| Set | Members (target state) | How its panic behaviour is known |
|---|---|---|
| **V** verified | all kernel crates; library functions whose bodies Flux can check against their contract | Flux, no-panic mode: every obligation proved |
| **S** summarised | first-order functions of `core`, `alloc`, and third-party crates | Effect inference over their MIR: no sink in the call tree |
| **T** trusted | OSTD's public API (initially); library functions with conditional panics (`unwrap`, `split_at`, …); higher-order library functions (`map`, `sort_by`, …); compiler intrinsics; assembly | Contracts in **L**, each with its evidence |

OSTD starts in **T** and is meant to move to **V**:
its panic contracts are exactly the kind of statement its ongoing formal verification can
establish. Until then its `# Panics` documentation, turned into machine-readable contracts,
is an explicit assumption.

## Assumptions

| # | Assumption | Source | Comment |
|---|---|---|---|
| A1 | **No undefined behavior.** Every `unsafe` block linked into K is sound: OSTD's, the standard library's, the third-party crates', and the ones that macros generate inside kernel crates. Kernel crates contain no hand-written `unsafe`. | Task statement, extended | The premise for modular, type-based reasoning under concurrency. The task statement grants OSTD; the rest is the same assumption about more code, and the theorem needs it. `#![deny(unsafe_code)]` is a lint, not an enforcement: an inner `#[allow]` overrides it, and ten library crates under `kernel/libs` do not set it. The gate therefore checks the absence of `unsafe` in kernel sources itself, and lists the macro-generated blocks in **L**. |
| A2 | **The Rust compiler is correct.** MIR semantics are preserved by code generation. | Task statement | The verifier's front end *is* the compiler's, so there is no second parser or type checker to trust. C4 is what connects the MIR that was verified to the MIR that is compiled. |
| A3 | **Abundant memory.** Allocation never fails, and no object grows beyond what physical memory can hold. | Task statement | Excludes `handle_alloc_error`, and the capacity check of *single-element growth* (`push`, `push_back`, inserting one element): for elements of non-zero size it can fail only when the collection already occupies 2⁶² bytes. It does **not** exclude any operation whose growth is given by a number: `with_capacity(n)`, `reserve(n)`, `vec![x; n]`, `resize`, and also `extend`, which reserves according to the iterator's size hint, panic for large `n` regardless of available memory and remain obligations (`n * size_of::<T>() <= isize::MAX`). For zero-sized elements the check is a length counter and falls under A8. |
| A4 | **No stack overflow.** | Task statement | |
| A5 | **Release build.** Integer overflow wraps; debug assertions are disabled. | Task statement | The verifier must model wrapping (it does: [The Verifier](../design/verifier.md)). |
| A6 | **Environment contract.** Hardware and boot environment behave as specified in **L**. | This design | Kept deliberately small; user-space input is *not* covered — it is arbitrary. Each axiom names the code location that relies on it, so that an axiom nothing uses is detected and removed. |
| A7 | **The verification tool chain is sound**: Flux's typing rules and their implementation, the fixpoint solver, the SMT solver, the effect and context analyses. | This design | The task statement permits including the tool chain in the TCB. This is a large assumption and is known to be false for today's Flux ([Soundness Hardening](../design/hardening.md)). Trusting the tools does not make a false contract true; that is why the truth of **L** is a separate hypothesis of the theorem, validated differently ([Trust](../design/trust.md)). |
| A8 | **No reference-count exhaustion.** No atomic reference count reaches 2⁶³, and no loop leaks clones of an `Rc`. | This design | `Arc::clone` aborts when the strong count would exceed `isize::MAX`; `Rc::clone` aborts when its count would wrap. For `Arc`, each increment is an atomic operation that the compiler cannot merge with others, so reaching the limit needs 2⁶³ executed increments: centuries of CPU time, and no amount of memory. For `Rc` the increment is a plain addition, and a compiler may in principle turn a loop of leaked clones into one addition; the time argument does not carry over, which is why the assumption names the loop. The assumption is limited to these counters, which start at one and move by one. Other counters whose wrap-around could lead to a panic (sequence numbers, identifier generators) are ordinary obligations, unless **L** names the counter with its width, initial value, and step. |

A6 deserves a remark.
User space is the adversary: system call arguments, user memory contents, and the timing
of system calls are unconstrained.
Devices and firmware are different. A kernel cannot run on hardware that violates its
specification, and some boot-time failures ("no usable memory region") have no sensible
continuation. The design does not prescribe where to draw this line; it requires that the
line be *drawn explicitly*: every fact assumed about the environment is a record of **L**,
owned by a human.

## Proof sketch

The argument has the shape of a type-soundness proof: an invariant of machine states that
every step preserves and that excludes the bad step. We give its structure because each
part corresponds to a component of the design.

**The semantics.** An execution of K is a sequence of steps of an interleaving semantics:
each step is one MIR statement or terminator of one thread or interrupt handler. A1 is
what makes this semantics adequate, since without undefined behaviour the compiled code
behaves as its MIR says.

**The invariant.** A machine state is *well-typed* when

* every frame of every thread and handler, at its current program point, satisfies the
  typing context that the verifier derived for that point (for frames of **V**), or
  belongs to a function of **S** or **T** called under its contract;
* every value in the heap, in a static, or in a frame satisfies the invariant of its
  type, except the places a frame of **V** currently holds *unfolded*: places it owns or
  has exclusive access to and is in the middle of updating;
* the context facts assumed by each frame hold for its thread
  ([Ghost Context](../design/ghost-context.md)).

**Preservation.** Every step from a well-typed state leads to a well-typed state. The
cases are the components of the design.

1. *A step inside a function of **V***. The verifier's typing rules are sound for MIR's
   semantics. This is not a result we can cite. Flux has no published soundness proof for
   the fragment used here (interior mutability, trait objects, closures, the panic
   effect); the statement is part of A7, and the hardening rules and probes are the
   evidence offered for it.
2. *A call.* Calls from **V** are checked by the verifier against the callee's contract.
   Control transfers into **V** from outside establish the callee's precondition by C3.
3. *A step of another thread or handler does not disturb this one.* By A1, a value is
   mutated only through an exclusive reference or through an interior-mutability
   primitive. A place that one frame holds unfolded is not reachable by any other thread.
   A write through an interior-mutability primitive stores a value that satisfies the
   content type's invariant, because the primitive's contract requires it, so a shared
   value is never observed outside its invariant. C5 is what makes this true of values
   that pass through code outside **V**
   ([Soundness Under Concurrency](../design/concurrency.md)).
4. *Context facts stay true while a frame assumes them.* A fact about monotone state stays
   true; a fact fixed for the duration of an entry stays true; a scoped fact is re-checked
   at every call against the guards live there, and every control transfer that can
   start *on top of* a running frame (an interrupt, an injected handler) is listed in
   the context protocol with what it may assume.
5. *A step inside **S** or **T***. For **S**, a function inferred "never panics" has no
   sink in its transitive call tree by construction of the fixpoint. For **T**, by the
   hypothesis that **L** is true.

**Initial states.** Every root starts in a state that satisfies its precondition (C3).

**Progress, for the one step we care about.** In a well-typed state, a frame of **V**
at a panic site does not take the failure edge: its typing context implies the negation
of the failure condition, which is what "the obligation is proved" means. Every path to
a fatal sink passes through a panic site of some function (every call, drop, and
compiler-inserted check is a MIR terminator), and that function is in **V**, **S**, or
**T** by C1. C4 transfers the conclusion from the program that was checked to the
program that ships.

So no reachable state takes a failure edge, other than a permitted `boot_fatal`.
Because the invariant is a property of every thread's frames at once, the argument needs
no "first panic" on one call stack and makes no assumption about which thread runs next.

Note what is *not* needed: no top-level functional specification of any kernel subsystem,
no proof of termination, no model of scheduling or of the memory allocator.

## What the theorem does not say

* It does not say the kernel computes correct results.
* It does not say the kernel makes progress: deadlocks and infinite loops are compatible
  with it. The process forbids introducing divergence as a substitute for panicking.
* It does not cover memory exhaustion or stack overflow (A3, A4), and it permits a boot
  that cannot continue to stop.
* It does not cover CPU exceptions raised in kernel mode. An unexpected exception (a
  fault on a kernel address, an undefined instruction) ends in a fatal stop inside OSTD
  without passing through any panic site of the kernel. Under A1 and A2, safe kernel code
  cannot cause one; the theorem inherits that argument and adds nothing to it.
* It does not cover a silent stop: a halting loop inside OSTD is neither a call to a
  sink nor a trap.
* It is relative to **L**. A wrong record can invalidate it;
  the ledger is designed to be small, categorised, reviewed, and tested.

## What is checked today, and what is not

| Part | Status |
|---|---|
| C1 coverage per monomorphic instance | The body inventory exists. The split into **V**, **S**, **T** is per function, not per instance, in the prototypes. |
| C2 verification | Run on the whole core kernel; two subsystems have no diagnostics. Drop glue and function pointers are not checked by today's Flux. |
| C3 closure | Entry points are classified by the context prototype. Contracts of higher-order library functions exist for the ones the two subsystems use. |
| C4 same program | Not checked. The experiments compared binaries built with and without annotations, with the same compiler. The verification runs used a different compiler and profile from the shipping build. |
| C5 side conditions | Not checked. The four rules are specified in this revision; the prototypes' ledgers do not record these conditions. |
| C6 binary coverage | The census of sinks in the image exists. The cross-check against proved records has not been run, because no ledger of proved records exists yet. |
| Proof | A sketch. Neither the preservation argument nor Flux's typing rules have a written proof for this fragment. |
