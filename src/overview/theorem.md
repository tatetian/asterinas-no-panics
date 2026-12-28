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
2. an abort: `core::intrinsics::abort_immediate`, `breakpoint`, and the other intrinsics listed in rule
   [R-Intrinsic](../design/hardening.md#the-hardened-rule-set-effects), which compile to a trap
   instruction rather than a call;
3. a call to an OSTD function that stops the machine to report a failure. The list is
   part of the trust ledger. Today it has two entries: `ostd::panic::abort`, and `ostd::panic::begin_panic`, a safe public
   function that starts unwinding without passing through `panic_fmt`.
   `ostd::power::poweroff` and `ostd::power::restart` are *not* sinks by themselves: a
   requested shutdown calls them too. They are sinks when called with a failure exit
   code, which makes the argument an obligation at each call site.
4. an exception in kernel mode from which OSTD does not return to the interrupted code. OSTD returns from device interrupts and from a
   page fault on a user address that can be resolved. Nearly every other exception makes its handler panic. Such an exception often comes from a
   value: `WRFSBASE` raises one for an address that is
   not canonical, `XRSTOR` for a malformed floating-point image, and `IRETQ` for an invalid
   return address. It can also need no value at all: the instruction `INT3` always raises one. Rust knows nothing about this:
   the source shows an ordinary call that returns. The instructions are therefore part of
   the trust ledger. The contract of every function that contains inline assembly says for which operands and processor states it raises
   an exception.

   The first version of this theorem had only items 1 to 3. The
   [kernel-scale experiment](../experiment/proof.md#panics-that-are-not-in-the-code) found
   three bugs that it did not cover. The second version spoke only of instructions in OSTD. But the core kernel also
   depends directly on the crate `x86_64`, which offers one-instruction functions such as `int3()` as safe code.

A **panic site** is a MIR terminator through which a function can reach a fatal sink:
an `Assert` terminator, a `Call`, a `Drop`, or a `TailCall` whose callee may reach a sink according to the effect analysis, or an
`InlineAsm` terminator.
The operation at a panic site may execute a million times a second — an index into an
array, an `unwrap` of a value that is always `Some`. What must never happen is its failure. For an `Assert`, the **obligation**
attached to the site is that its condition holds whenever it executes. For the others, it is that the callee or the
assembly, started from this place, reaches no fatal sink.

Two *causes* are excluded from the theorem by assumption: a failed allocation, which ends in `handle_alloc_error`, and a stack
overflow. OSTD has no separate handler for the second. A hit on a guard page ends in the same panic as any other fault on a kernel address.

One function may reach a sink, in one phase: `boot_fatal`, the designated exit for a boot that
cannot continue (no usable memory, no root file system). Each of its call sites carries a
cause from an enumerated, reviewed list. `boot_fatal`, and `finish_boot` below, are part of the design; the kernel has
neither today.

The **boot phase** is the execution of the boot processor's initial thread up to its call
of `finish_boot`. Everything else is the **running phase**: every interrupt handler, every
other processor, every spawned task, and the boot thread after that call. The phases
overlap in time. A task spawned during boot is in the running phase from its first
instruction. So `boot_fatal` may be called only from functions that are reachable
from no spawned task, registered handler, or secondary-processor entry, and also not from what the boot thread executes after
`finish_boot`. This is a condition on the call graph. It is part of condition C2b below.

## The trust ledger as a parameter

The theorem is relative to a **trust ledger** **L**: the list of every statement the proof
uses without proving it. Each record is a contract for one function, type, or
environment fact, with its side conditions and a category
([Trust and the TCB](../design/trust.md)).

What does it mean that a record is *true*? A contract of `Mutex::lock` is not true or false of that function alone. It holds only if other threads
keep the protected data within its type, and if the functions that `lock` calls back keep their own contracts. So we define:

* A record for a function *g* is true when every step of *g*, started in a well-typed state in which *g*'s precondition holds, leads to a
  well-typed state and reaches no fatal sink, provided that the functions that *g* calls back satisfy their contracts. ("Well-typed" is
  defined in the [proof sketch](#proof-sketch).)
* A record for a type is true when every function that creates or changes a value of the type preserves the stated invariant.
* A record for the environment is true when the hardware or firmware behaves as it says.

Stating the theorem for a given **L** makes the
strength of the result visible: a ledger that assumes "every function in `aster-core`
never panics" satisfies every condition below and proves nothing.

So the ledger is constrained. In the target state:

* No function body of a kernel crate is trusted, except the panic handler itself. The only kernel-crate bodies outside the
  verified set are those produced by `derive` macros and enumerated one by one (category
  `DERIVE`), each with a contract checked against the macro's expansion.
* The categories that may remain are the ones no proof inside the kernel can remove:
  library and OSTD contracts (`LIB`, `OSTD`, `FMT`, `GEN`), side conditions of the proof
  rules (`PARAM`, `MODEL`, `LAW`, `ERASE`), records that restate the assumptions A3, A6 and A8 below for one function (`A3`, `ENV`, `A8`), and
  context conditions discharged by the context analysis (`CTX`).
* The categories `INV` (an invariant of kernel data that was assumed), `EXCL` (a body
  that was not checked) are empty. A record of the category `IDIOM` (a coding pattern that makes a failure impossible) may remain only if the gate
  runs a checker for its conditions and an owner has approved the argument for it. Without a checker it counts as `INV`.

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

The theorem follows from five conditions on K and **L**. They are meant to be checked
mechanically, except for the parts that are records of **L**. A sixth check is not a premise of the proof.

> **C1 (coverage).** Every function instance linked into K, including the ones that the compiler generates, belongs to exactly one of four
> sets: **V** (verified), **S** (summarised), **T** (trusted), or *covered*.
>
> * The classification is per *monomorphic instance*; a generic function is in **V** only if
>   the verifier's proof covers every instance in the image.
> * Every member of **T** has a record in **L**.
> * An instance is covered when it is called only from trusted or covered instances, such as a private function of OSTD. Its behaviour is part of the contracts of the trusted
>   instances above it.
> * Code that is reachable only from a fatal sink (the panic handler and what it calls) is outside these sets and outside the claim.
>
> **C2a (values and panics).**
>
> * Every function in **V** is accepted by the verifier in no-panic mode
>   against its contract, using only the contracts of its callees.
> * Every function in **S** is first-order (it calls no function it received as an argument
>   or through a trait bound), is shown by effect inference over its MIR to have no fatal
>   sink and no inline assembly in its transitive call tree, and satisfies the rules R-Param and R-Model for the instances in the image.
> * Every function in **T** has a contract in **L** which states that, under its
>   precondition, it reaches no fatal sink (other than `boot_fatal`, for boot-phase
>   functions).
>
> **C2b (context).** For every function in **V**, the [context analysis](../design/ghost-context.md) reports no violation:
>
> * what each entry point needs is provided by the kind of its entry;
> * no call or drop happens while a guard is alive that the callee forbids, and no guard escapes the function that the analysis assigns it to;
> * no function that needs a fact runs after the call that ends the fact. For example, `boot_fatal` needs the fact "boot is not finished", and `finish_boot` ends it.
>
> **C3 (closure).** Every control transfer that the verifier does not see establishes the
> precondition of the function it enters. There are four kinds.
>
> * *Hardware entries*: reset, start of a secondary processor, system calls, interrupts and exceptions. They enter functions of **T**.
>   For an exception in kernel mode, the precondition is that OSTD can return from it. It is discharged by cases. A fault on a kernel address
>   is excluded by A1 and A4. An exception raised by an instruction is excluded by the precondition of the function that contains it.
>   Hardware errors are excluded by A6. Exceptions caused by processor state that a user program leaves behind need a record on OSTD's
>   entry code.
> * *Entries from OSTD*: the functions that OSTD calls after such an event, whose precondition is given by the context protocol.
> * *Escaped functions*: callbacks handed to OSTD, and the methods and destructors that kernel types supply for traits declared
>   outside **V**, whether they are called through a vtable or directly from an instance of library code (`Ord::cmp` from a `BTreeMap`). Their
>   precondition is the declared contract of the interface.
> * *Arguments of higher-order library functions*: a closure passed to `Option::map`, to an
>   iterator adaptor, or to `sort_by` may have a refined parameter; the library function
>   belongs to **T**, and its contract says with which arguments it calls the closure.
>   That contract is justified by parametricity (C5) where the argument is a value the
>   library function was given, and is an ordinary trusted statement otherwise.
>
> **C4 (same program).** The program the verifier checked is the program that ships. Every function body in **V** and **S** has the same MIR,
> at the stage at which the verifier reads it, in the verification build and in the
> shipping build. Every contract in **L** names a function of a library that is linked into K. Both builds use the shipping build's compiler, profile, target, and
> features.
>
> **C5 (side conditions of the proof rules).** The rules by which the verifier assumes a
> type's invariant are sound only under conditions that the verifier does not check by
> itself. Each is either established by a hardening rule or recorded in **L**:
>
> * generic code outside **V** produces values of a type parameter only by moving values it
>   was given (`PARAM`);
> * every value of a type that carries an invariant is created by code
>   in **V**, by a function whose contract says so, or by a model whose every producer is
>   listed (`MODEL`, and no fabrication from bytes or by `Default`);
> * a value that is turned into a trait object loses the refinements that only its place of use states (`ERASE`);
> * trait
>   implementations that library code relies on are lawful where its panic freedom depends
>   on it (`LAW`);
> * the context protocol lists every control transfer that the call
>   graph does not contain.

The sixth check cross-checks the result on the binary:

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
rules and the experiments that show they are needed. A three-line specification, of
a kind the round-3 prototypes wrote 30 times, makes the verifier accept a program that divides
by zero. The clause on trait objects was added last, after a review of this chapter found another such program, one that trusts nothing at all.

### The three sets

| Set | Members (target state) | How its panic behaviour is known |
|---|---|---|
| **V** verified | all kernel crates; library functions whose bodies Flux can check against their contract | Flux, no-panic mode: every obligation proved |
| **S** summarised | first-order functions of `core`, `alloc`, and third-party crates without inline assembly | Effect inference over their MIR: no sink in the call tree |
| **T** trusted | OSTD's public API (initially); library functions with conditional panics (`unwrap`, `split_at`, …); higher-order library functions (`map`, `sort_by`, …); compiler intrinsics; functions with inline assembly, in any crate | Contracts in **L**, each with its evidence |
| *covered* | private functions of OSTD and of libraries behind a trusted function | Part of the contract of the trusted function |

OSTD starts in **T** and is meant to move to **V**:
its panic contracts are exactly the kind of statement its ongoing formal verification can
establish. Until then its `# Panics` documentation, turned into machine-readable contracts,
is an explicit assumption.

## Assumptions

| # | Assumption | Source | Comment |
|---|---|---|---|
| A1 | **No undefined behavior.** Every `unsafe` block linked into K is sound: OSTD's, the standard library's, the third-party crates', and the ones that macros generate inside kernel crates. Kernel crates contain no hand-written `unsafe`. | Given, extended | The premise for modular, type-based reasoning under concurrency. The project's premise grants OSTD; the rest is the same assumption about more code, and the theorem needs it. `#![deny(unsafe_code)]` is a lint, not an enforcement: an inner `#[allow]` overrides it, and ten library crates under `kernel/libs` do not set it. The gate therefore checks the absence of `unsafe` in kernel sources itself, and lists the macro-generated blocks in **L**. |
| A2 | **The Rust compiler is correct.** MIR semantics are preserved by code generation. | Given | The verifier's front end *is* the compiler's, so there is no second parser or type checker to trust. C4 is what connects the MIR that was verified to the MIR that is compiled. |
| A3 | **Abundant memory.** Allocation never fails, and no object grows beyond what physical memory can hold. | Given | Excludes `handle_alloc_error`, and the capacity check of *single-element growth* (`push`, `push_back`, inserting one element): for elements of non-zero size it can fail only when the collection already occupies 2⁶² bytes. It does **not** exclude any operation whose growth is given by a number: `with_capacity(n)`, `reserve(n)`, `vec![x; n]`, `resize`, and also `extend`, which reserves according to the iterator's size hint, panic for large `n` regardless of available memory and remain obligations (`n * size_of::<T>() <= isize::MAX`). For elements of size zero, memory is no limit: `resize(usize::MAX, ())` followed by one `push` panics. There every growing operation, `push` included, has an obligation on the length. |
| A4 | **No stack overflow.** | Given | |
| A5 | **Release build.** Integer overflow wraps; debug assertions are disabled. | Given | The verifier must model wrapping (it does: [The Verifier](../design/verifier.md)). |
| A6 | **Environment contract.** Hardware and boot environment behave as specified in **L**. | This design | Kept deliberately small; user-space input is *not* covered — it is arbitrary. Each axiom names the code location that relies on it, so that an axiom nothing uses is detected and removed. |
| A7 | **The verification tool chain is locally sound.** The verifier implements the [hardened rules](../design/hardening.md). Take one step of a function body that it accepts, from a state in which the function's frame and all values it can reach are as their types say, and in which the called function keeps its contract. Then the next state is again as the types say, and the step does not fail. The solvers and the context analysis answer correctly. | This design | The assumption is about one step of one function. That whole executions are free of panics is what the theorem adds. Today's Flux does not implement all the rules, and the chapter on hardening lists the missing ones. Trusting the tools does not make a false contract true; that is why the truth of **L** is a separate hypothesis of the theorem, validated differently ([Trust](../design/trust.md)). |
| A8 | **No reference-count exhaustion.** No atomic reference count reaches 2⁶³, and no loop leaks clones of an `Rc`. | This design | `Arc::clone` aborts when the strong count would exceed `isize::MAX`; `Rc::clone` aborts when its count would wrap. For `Arc`, each increment is an atomic operation that today's compiler does not merge with others, so reaching the limit needs 2⁶³ executed increments: centuries of CPU time, and no amount of memory. For `Rc` the increment is a plain addition, and today's compiler does turn a loop of leaked clones into one addition; the time argument does not carry over, which is why the assumption names the loop. The assumption is limited to these counters, which start at one and move by one. Other counters whose wrap-around could lead to a panic (sequence numbers, identifier generators) are ordinary obligations, unless **L** names the counter with its width, initial value, and step. |

"Given" means that the project started from this premise ([Introduction](../README.md)).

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
each step is one MIR statement or terminator of one thread or interrupt handler. A load of an atomic returns some value that was stored to it
earlier, not necessarily the latest. A1 (no data races) and A2 (a correct compiler) make this
semantics adequate for the compiled code.

**The invariant.** A machine state is *well-typed* when

* every frame of every thread and handler, at its current program point, satisfies the
  typing context that the verifier derived for that point (for frames of **V**), or
  belongs to a function of **S** or **T** called under its contract;
* every value in the heap, in a static, or in a frame satisfies the invariant of its
  type, except the places that some frame owns or has exclusive access to and is in the middle of updating (the verifier calls
  such a place *unfolded*). A full proof needs to say which type each heap value has, as all proofs of this kind for languages with
  references do;
* the context facts assumed by each frame hold for its thread
  ([Ghost Context](../design/ghost-context.md)).

**Preservation.** Every step from a well-typed state leads to a well-typed state. The
cases are the components of the design.

1. *A step inside a function of **V***. This is A7. It is not a result we can cite. Flux has no published soundness proof for
   the fragment used here (interior mutability, trait objects, closures, the panic
   effect). The hardening rules and probes are the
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
4. *Context facts stay true while a frame assumes them.* This is condition C2b. A fact about monotone state stays
   true; a fact fixed for the duration of an entry stays true; a scoped fact is re-checked
   at every call against the guards live there, and every control transfer that can
   start *on top of* a running frame (an interrupt, an injected handler) is listed in
   the context protocol with what it may assume.
5. *A step inside **S** or **T***. For **S**, a function inferred "never panics" has no
   sink in its transitive call tree by construction of the fixpoint. That alone does not preserve the invariant: `AtomicU8::fetch_add` never
   panics, and can push an atomic out of the range that its type promises. This is why C2a demands R-Param and R-Model of **S** as well. For **T**, by the
   hypothesis that **L** is true.

**Initial states.** Every root starts in a state that satisfies its precondition (C3).

**Progress, for the one step we care about.** In a well-typed state, a frame of **V**
at a panic site does not take the failure edge: its typing context implies the negation
of the failure condition, which is what "the obligation is proved" means. Every path to
a fatal sink passes through a panic site of some function (every call, drop,
compiler-inserted check and piece of inline assembly is a MIR terminator) or through a hardware entry. The function is in one of the sets of C1, and hardware entries are
covered by C3. C4 transfers the conclusion from the program that was checked to the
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
* It covers an exception in kernel mode only through the records that C3 names. The list of instructions that can raise one is
  written by people, and the theorem does not show that it is complete.
* It does not cover a silent stop: a halting loop inside OSTD is neither a call to a
  sink nor a trap.
* It is relative to **L**. A wrong record can invalidate it;
  the ledger is designed to be small, categorised, reviewed, and tested.

## What is checked today, and what is not

| Part | Status |
|---|---|
| C1 coverage per monomorphic instance | The body inventory exists. The split into **V**, **S**, **T** is per function, not per instance, in the prototypes. |
| C2a verification | Run on the whole core kernel; two subsystems have no diagnostics. Drop glue, function pointers, and inline assembly in dependencies are not checked by today's Flux. |
| C2b context | A prototype infers the facts "initialised" and "atomic mode". Nested entries, the order of facts, and guards that escape are designed only. |
| C3 closure | Entry points are classified by the context prototype. Contracts of higher-order library functions exist for the ones the two subsystems use. |
| C4 same program | Not checked. The experiments compared binaries built with and without annotations, with the same compiler. The verification runs used a different compiler and profile from the shipping build. |
| C5 side conditions | Not checked. The rules are specified in this revision; the prototypes' ledgers do not record these conditions. |
| C6 binary coverage | The census of sinks in the image exists. The cross-check against proved records has not been run, because no ledger of proved records exists yet. |
| Proof | A sketch. Neither the preservation argument nor Flux's typing rules have a written proof for this fragment. |
