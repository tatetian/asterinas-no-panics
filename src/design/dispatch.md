# Indirect Calls, Entry Points, and Closure

A kernel is organised around indirection.
The VFS calls file systems through `dyn Inode`; the device layer calls drivers through
`dyn BlockDevice`; work queues, timers, and interrupt lines hold closures;
OSTD calls the kernel through registered handlers.
In the release image we measured **5,632 indirect call instructions**
(2,883 of them in `aster_core` functions).
A proof that follows only direct calls would say little.

This chapter explains how each kind of indirection is covered, and how the proof is
*closed*: why there is no way into kernel code that bypasses the assumptions of the proof.

## The principle: contracts live on the interface

At an indirect call the callee is unknown, so the proof cannot look at it.
It looks at the **type** through which the call is made, and that type carries the contract.
Soundness then needs two obligations, both checked:

* the **caller** establishes the interface's precondition and may assume its postcondition
  and panic effect;
* every **implementation** that can flow into the interface is checked against the
  interface's contract.

This is behavioural subtyping, and it is the same rule for all four kinds of indirection.

| Kind | Interface that carries the contract | Implementations checked where |
|---|---|---|
| Trait object `dyn Tr` | the trait method's declared signature and effect | each `impl Tr for T`, when it is type-checked |
| Generic `T: Tr` | the same, unless the instance is resolved statically | same |
| Closure / `F: Fn(..)` | the closure's inferred signature; the callee is effect-polymorphic in `F` | the closure body, at its definition |
| Function pointer `fn(..)` | the pointer type; unconditionally panic-free by policy (rule R-FnPtr) | at each coercion to the pointer type |

### Trait objects

```rust
pub trait BlockDevice {
    #[spec(fn(&Self) -> usize{v: v > 0})]
    fn block_size(&self) -> usize;
}

fn nblocks(dev: &dyn BlockDevice, bytes: usize) -> usize {
    bytes / dev.block_size()            // proved from the trait's contract
}
```

We checked the behaviour on a prototype: the division verifies; an implementation that
returns `0` is rejected; an implementation that does not repeat the annotation is still
checked against the trait's.

For panic effects in whole-crate mode, traits *defined in a verified crate* need no
annotation: every implementation in a verified crate is required not to panic, so every
`dyn` call to such a trait is panic-free under the trait's preconditions.

Two cases need more.

* **Traits from unverified crates** (`core::fmt::Debug`, `Iterator`, `Any`, OSTD's traits).
  Their methods get effect contracts in the contract library. Implementations *in the
  kernel* are checked against them; implementations *elsewhere* are covered by inference or
  by that crate's own contract.
* **Implementations in crates outside the verified set** of a trait defined inside it
  (a driver crate implementing `aster_core`'s `Inode`).
  Rule: a crate that implements a verified trait must itself be in V, or the registration
  point of its objects is an entry point with an explicit, trusted contract.
  The ledger tooling enumerates implementations in the image to enforce this.

### Preconditions on trait methods

A precondition on a trait method binds all implementations and all callers, so it should be
rare and meaningful: `read_at(offset, buf)` should accept any offset and any buffer and
return an error for bad ones.
Where the kernel today relies on an unstated protocol between the caller of a trait and
its implementations, the binary audit makes it visible: it found trait methods whose
compiled body is nothing but a panic. One example:

```rust
// kernel/core/src/fs/fs_impls/procfs/template/file.rs
impl<T: ProcFileOpsByHandle> ProcFileOps for T {
    fn read_at(&self, _offset: usize, _writer: &mut VmWriter) -> Result<usize> {
        unreachable!("`read_at` is never called when `open` returns `Some(_)`")
    }
    // ...
}
```

The comment states a protocol of the VFS ("if `open` returned a per-open handle, I/O goes
to the handle, never to the inode"). It is plausible, and it is a fact about *every caller*
of `FileOps::read_at`, for *every* file type — class J7 at its purest.
The design's rule for such cases is:

> A trait implementation may not be stricter than its trait.

There are two ways to comply. The implementation can return an error (`EIO`, `EBADF`),
which costs nothing and is robust against future callers.
Or the *types* can be changed so that the impossible call cannot be written:
split the trait, so that file types served through handles do not have inode-level
`read_at` at all. The second is the "types for structure" answer, and here it would also
remove a blanket implementation whose only purpose is to panic.

### Closures and higher-order functions

Closure bodies are checked where they are written, with refinements inferred from the
context. A higher-order function is panic-free *if its argument is*:

```rust
#[no_panic_if(F::no_panic())]
fn for_each_child<F: FnMut(&Inode)>(&self, f: F) { .. }
```

Flux supports this form; the standard iterator adaptors in the contract library use it.
A closure passed to such a function may have a *refined* parameter: in
`ids.iter().map(|i| table[*i])`, the closure's body is checked assuming that `i` has the
element type of `ids`, refinement included. That assumption is justified by the
adaptor's contract (it calls the closure only with elements of the iterator), and for
the refinement to survive the adaptor must be parametric in the element type. Both are
trusted statements about the library function, which is why higher-order library
functions belong to the trusted set of the theorem and not to the summarised one
(conditions C3 and C5).

Closures stored in data structures (`Box<dyn FnOnce() + Send>` in a work queue) are trait
objects of the `Fn*` traits, whose `call*` methods get the unconditional effect: only
panic-free closures may be boxed. In whole-crate mode every closure written in the kernel
is checked, so the *panic* half of this holds automatically for kernel-defined closures.
The other half is the closure's signature and context: a boxed closure whose body relies
on a refined parameter, or that may sleep, must be checked against the type it is
stored as, at the coercion. That is rule R-Unsize of [Hardening](hardening.md). Today
the coercion of a function with a refined parameter to a boxed closure crashes the
tool, so nothing is accepted wrongly and nothing can be proved either.

### Function pointers

Covered by rule R-FnPtr of [Hardening](hardening.md): the simplest sound policy is that a
function pointer type promises unconditional panic freedom and only such functions may be
coerced to it.

## Entry points and closure of the proof

A modular proof of `f` assumes `f`'s precondition. Someone must establish it.
For internal functions, verified callers do. The proof is *closed* when the same can be
said for every way control enters kernel code from outside the verified set.

### Enumeration

Control enters the verified crates only in the following ways. The list is finite and
derivable from the image, because every entry is either a symbol OSTD references or a value
of function type passed to an unverified crate.

| Entry class | Mechanism | Examples |
|---|---|---|
| Boot | `#[ostd::main]` and the component initialisation functions | `aster_kernel::main`, `init` functions with `#[init_component]` |
| Application-processor boot | registered AP entry | per-CPU initialisation |
| Per-task entry | closure passed to `TaskOptions::new(..)` | kernel-thread bodies, the user-task loop that handles system calls, exceptions, and signals |
| Interrupt and soft-IRQ handlers | callbacks registered with `IrqLine::on_active`, soft-IRQ lines, timer callbacks | device interrupt handlers, the timer tick |
| Scheduler and other OSTD-injected traits | `inject_scheduler`, the logger, the page-fault handler for kernel faults | `Scheduler` and `LocalRunQueue` implementations |
| Lang items and attributes | `#[panic_handler]`, `#[global_allocator]`, `Drop` glue invoked by OSTD on kernel types | the oops handler, the heap allocator's slab callbacks |
| Callbacks from third-party crates | closures and trait objects handed to unverified libraries | `smoltcp` device traits, comparator closures |

### The closure rule

Condition C3 of [the theorem](../overview/theorem.md#statement) is stated there once:
every control transfer into the verified set from outside it establishes the
precondition of the function it enters. For the entries of the table above this means:
a function that is callable from outside the verified set — because it is `pub` and
referenced by an unverified crate, or because a pointer, closure, or trait object
leading to it is passed to an unverified crate — is verified against the contract its
*caller* guarantees: the trivial value precondition, and the ghost context declared for
its entry class in the context protocol.

Two rows of the table need more than an entry class, because the code they name runs
*nested* on the stack of a thread that did not call it: the handlers injected into OSTD
(the scheduler, the schedule hooks, the page-fault handler, the logger) and destructors
that OSTD runs on kernel types. For those, the protocol also lists which OSTD
primitives may invoke them ([nested entries](ghost-context.md#nested-entries)).

Concretely:

* Entry points take arbitrary values. A system call handler receives raw register values
  and must validate them; it cannot assume a refined type. This falls out naturally:
  refined types appear only *after* a check (`SigNum::try_from`), never at the boundary.
* Entry points may assume context, as declared per class
  ([Ghost Context](ghost-context.md)): a system call handler runs in a POSIX thread after
  boot; an interrupt handler runs in atomic mode.
* For trait objects and closures handed to OSTD, the trait or closure type's contract *is*
  the entry contract.

The check that nothing was missed is mechanical: list, from the image's symbol references
and from coercions in MIR, every kernel function referenced by a crate outside V, and
require each to carry a trivially-true value precondition. A verified function with a
non-trivial precondition that is reachable from unverified code is a closure violation,
reported like an open obligation.

### The panic handler itself

One entry point is special: the `#[panic_handler]`.
If the theorem holds it is dead code, and the binary audit can confirm that the only
references to it come from sinks. It stays in the image as defence in depth:
if an assumption of the proof is violated at run time — failing hardware, a wrong
environment axiom — the handler is what turns the violation into a controlled stop.

## Precision of the image-level view

How conservative is "every implementation in the image"?
The binary audit gives an upper bound on what indirection hides:
of 4,441 `aster_core` functions, 36% reach no sink by direct calls *and* contain no indirect
call, and a further 3% reach no sink by direct calls but do contain an indirect call.
So indirection is present on most paths, but it is seldom the *only* route to a panic:
the modular treatment above loses little compared with a precise points-to analysis,
and unlike one, it stays local.
