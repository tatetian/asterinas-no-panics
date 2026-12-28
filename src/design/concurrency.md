# Soundness Under Concurrency

The kernel runs on multiple CPUs, and interrupt handlers run at arbitrary points.
The verifier, in contrast, checks one function at a time as if it ran alone.
This chapter explains why that is sound, what exactly it rests on, and where the limits are.

The argument assumes the strongest interference model: between any two steps of a
thread, any other thread and any interrupt handler may run. That covers a fully
preemptive kernel. Today's OSTD is less than that — kernel-mode code is rescheduled only
at explicit points ([Ghost Context](ghost-context.md#nested-entries)) — and nothing in
this chapter relies on the difference.

The argument is a design-level one. It has not been written as a proof, and the theorem
chapter says [which of its premises are checked](../overview/theorem.md#what-is-checked-today-and-what-is-not).

## The claim

> **Interference freedom.**
> Let a thread hold a fact `P` that the verifier derived at some program point.
> Then no step by another thread, and no interrupt handler, can make `P` false before the
> thread uses it — provided `P` is of one of the forms the verifier is able to derive.

The proviso is the whole point: the verifier is restricted to facts that are immune to
interference. For code and types that the verifier checks, the restriction holds by
construction. For trusted and external specifications it is an obligation on whoever
writes them (rule [R-Index](hardening.md#rules-for-the-refinement-layer)). There are
four forms.

| Form of fact | Example | Why another thread cannot falsify it |
|---|---|---|
| About an owned value or a value behind `&mut` | `v.len() > 0` for `v: &mut Vec<T>` | `&mut` is exclusive: no one else has access |
| About the part of a value behind `&` that no interior-mutability primitive wraps | `s.len() == n` for `s: &[u8]`; `q.capacity` for a `q: &Queue` whose other fields are locks | That part is immutable while borrowed |
| A **type invariant** of data behind an interior-mutability primitive | "the `Table` in this `SpinLock` is non-empty" | Every writer, in every thread, re-establishes the invariant before releasing access |
| A **ghost-context** fact | "`X` is initialised", "no atomic guard is held" | Monotone; or local to the current thread, with every nested entry on that thread listed in the context protocol and OSTD preserving the state across switches |

The first two rows are properties of the Rust type system.
They hold in every execution precisely because the program has no undefined behavior:
a data race, a dangling reference, or an aliased `&mut` would break them, and all of these are UB.
This is the place where assumption A1 is used.

The third row is the lock-invariant discipline, which we now look at more closely.
The fourth is the subject of [Ghost Context](ghost-context.md).

## Interior mutability is the only frontier

In safe Rust, the *only* way to mutate through a shared reference is an interior-mutability
primitive. The kernel uses these:

| Primitive | Access pattern | Invariant discipline |
|---|---|---|
| `SpinLock<T>`, `Mutex<T>`, `RwLock<T>`, `RwMutex<T>` | guard gives `&T` / `&mut T` | invariant on `T`: assumed on lock, preserved by every write through the guard |
| `Atomic*` / `Atomic<T>` | `load`, `store`, `fetch_*`, `compare_exchange` | invariant on the stored value: every `store` must satisfy it; every `load` may assume it |
| `Cell<T>`, `RefCell<T>` | `get`/`set`, `borrow`/`borrow_mut` | as for locks; these types are `!Sync`, so interference is limited to re-entrancy |
| `Once<T>`, lazy statics | write once, then read | invariant on `T`; plus the monotone `init` fact |
| RCU-protected pointers | read snapshot, replace | invariant on the pointee type |
| CPU-local cells | access from the same CPU under an interrupt guard; from other CPUs if the content is `Sync` | invariant on the content type |
| Page frames, user memory | bytes are read and written through `&self`, by any thread | none: a read yields arbitrary bytes (rule R-Fabricate) |

The set must be closed, and this can be checked. The tool lists every type in the image that contains an `UnsafeCell` and is defined outside the kernel crates.
Each must have a contract of one of these kinds, or carry no refinement. Kernel crates cannot define a new primitive, since that needs `unsafe`.

For each, the rule is the same and requires no concurrent program logic:

> **Invariant rule.**
> A refinement on the *type argument* of the primitive (or on the fields of that type) is an
> invariant of the shared content.
> A read yields a value satisfying it. A write must supply a value satisfying it.
> Nothing else is known about the content.

In Flux the rule is what refinement of a generic argument means: `SpinLock<Table>` where
`Table` has refined fields.
The checker enforces it at every write it sees: assigning through a `&mut Table` obtained from
a guard must re-establish the field refinements (we saw the error "assignment might be unsafe"
for a violating write, and "type invariant may not hold" when a mutation such as `pop` could
break an invariant).

The rule is sound under conditions that are not part of Flux and that this design adds.
They are the difference between "every write the verifier sees is checked" and "every
write is checked".

* **The primitive's own methods are trusted to be parametric.** A lock, a guard's
  `deref`, a `Vec`, an `Arc` hand back the values they were given. The verifier is told
  so, per method, with `assume_parametric`. It is a trusted statement, it is false for
  functions that create values (`mem::take`, `or_default`), and a false one makes the
  verifier accept a division by zero (rule R-Param).
* **Every way of writing the content has a contract.** For an atomic modelled with a
  range, `store` is checked, and `fetch_add`, `swap`, and `get_mut` must be specified
  too or be rejected (rule R-Model).
* **No code outside the verifier's view creates a value of the content type** from bytes
  or by a default (rule R-Fabricate).
* **The guard's contract is true**: it grants exclusive access until it is dropped.

For atomics a note on notation. Flux cannot refine the type argument of an
atomic integer, which has none. The prototypes model an atomic that holds a signal
number as `AtomicU8[0, 64]`: two phantom indices give the range, `new` and `store`
require a value in it, and `load` returns one. Where this chapter writes "an invariant
on the stored value", that model is meant.

### Temporarily broken invariants

Real code updates several fields in sequence, and the invariant relating them is false in
between. The checker permits this inside a function. A struct value is normally *folded*:
the checker knows it only as "a `Table`", with the invariant that the type declares. When
code assigns to a field, the checker *unfolds* the struct: it now tracks each field
separately and no longer assumes the invariant. Before the value is used as a `Table`
again, it is folded, and the invariant is checked at that point.

The fold is forced, and the invariant checked, at each of these points:

* the end of the exclusive borrow through which the fields were updated;
* any call that receives the value, a reference to it, or the guard through which it was
  reached, including calls that release the lock while the caller waits (condition
  variables, wait queues);
* a move of the guard, and the drop of the guard on every path, including the implicit
  drop at the end of the scope;
* the drop of an owned value, since its destructor assumes the invariant
  ([R-Drop](hardening.md#the-hardened-rule-set-effects); a probe confirms Flux checks this);
* `mem::forget` of the guard, which leaves the lock held;
  the guard-escape report of the context analysis flags it.

This is sound because:

* while the reference is exclusive, no other thread can observe the intermediate state — for
  a lock guard, exclusivity lasts until the guard is dropped, and the fold happens before;
* the only other way to observe it would be unwinding out of the function in the middle,
  and the theorem being proved is exactly that no panic, hence no unwinding, occurs.

The second point is circular in appearance only. In the
[preservation argument](../overview/theorem.md#proof-sketch), the state invariant allows
a frame to hold places unfolded, and a failure edge cannot be taken from a state that
satisfies the invariant, so no unwinding starts from one.

## What the rule deliberately cannot prove

The rule knows nothing about the content between two separate accesses.
Consequently the following are *not provable with it*. Often that reflects a real hazard;
sometimes the code is correct by a protocol the rule cannot express, and then the proof
needs a different structure or the site is escalated. A failed proof of this kind is a
reason to look, not evidence of a race.

**Check-then-act across critical sections.**

```rust
let n = self.inner.lock().len();        // critical section 1
// ... lock released ...
let x = self.inner.lock()[n - 1];       // critical section 2: rejected
```

Another thread may shrink the vector in between. The fix is to keep the guard, or to
re-validate. In the taxonomy census, sites of this shape are flagged `toctou_risk`.

**Relations between separately protected state.**
"The length stored in this atomic equals the length of that locked vector" is not an
invariant of either object, because the two are updated at different instants.
If code relies on such a relation for an index, there is usually a window in which the
index is wrong: put both under one lock, or treat the atomic as a hint and bounds-check.
There are correct protocols that maintain cross-object relations — ownership transfer,
publication of immutable data, a single writer with a hand-over point (the SPSC ring
buffer in `kernel/libs` is one). They are outside this rule. The design's answer is to
make the protocol structural where possible (a token type that carries the fact), and to
say plainly that lock-free protocol reasoning is not something refinement types provide.

**Relations between two atomics, or between successive loads of one atomic.**
Each `load` yields an independent value satisfying the invariant.
`if a.load() > 0 { 100 / a.load() }` is rejected, as it should be.

**Facts established by another thread's progress.**
"The worker has finished initialising this slot by now" is a liveness argument.
It must be turned into a value (a completion `Once`, an enum state under the lock).

An approach that could prove such code would need a model of scheduling.
One that cannot demands code whose safety does not depend on timing, or an explicit
escalation where it does.

## Interrupts and preemption

For *value invariants*, an interrupt handler is just another thread:
it can touch shared state only through interior-mutability primitives, where the invariant
rule applies. Preemption adds nothing: a preempted thread holds its exclusive references
across the preemption, and safe Rust guarantees nobody else can use them.

For *thread-local and CPU-local state* a handler is not another thread. It runs as the
current thread, on its stack, and so do the handlers OSTD invokes during a task switch
and on a page fault. Three things keep the thread-local context facts sound, and all
three are trusted facts about OSTD or rows of the context protocol:

* OSTD switches tasks only when the preemption count is zero and interrupts are enabled (`switch_to_task` checks it), so no
  guard is ever carried across a switch;
* OSTD restricts access to a task's local data to task context, with a run-time check
  that the `level` component of the ghost context turns into an obligation;
* every handler that can run nested inside a frame is listed, with the primitives that
  may invoke it ([nested entries](ghost-context.md#nested-entries)).

## Weak memory

The argument does not depend on the memory model beyond what Rust's atomics promise.
An invariant on the value of a single atomic is preserved by every `store` and observed by
every `load` under any ordering, including `Relaxed`:
orderings affect *which* stored value a load returns, never *whether* it is a stored value.
Since the rule assumes nothing about recency, weak orderings cost nothing.

One premise is hidden here. The argument goes: each store is in range because the loads before it were. This needs that no value appears out of thin air, that is, that no load reads a
store that itself depends on that load. Formal models of these atomics differ on this point. The repaired ones guarantee it, and it holds on every implementation we know of. We count it
as part of assumption A2.

## Guards as places

One practical issue surfaced in the prototype and needs a small extension to the verifier.
A lock guard is used through `Deref`/`DerefMut`:

```rust
let g = self.inner.lock();
let n = g.items.len();       // calls Deref::deref(&g)
g.items[n - 1]               // calls Deref::deref(&g) again
```

To a checker that treats `deref` as an ordinary function, the two calls return two unrelated
references, and the relation between `n` and the second `g.items` is lost.
The workaround is to bind the dereference once (`let t = &*g;`), which is harmless but noisy.
The proper fix is to let the verifier treat `*g`, for designated guard types, as a
*place* (a location it tracks across statements) and not as a call.
The precise form matters. A `Box` is an owned place: its content can be strongly updated
and left unfolded across statements. A guard must not be treated that way without the
fold points listed above. The extension is therefore: `*g` is a place of *reference*
kind, like the referent of a `&mut`, stable across statements while the guard is not
moved or mutably borrowed as a whole, with the fold forced where the guard is moved,
passed, or dropped. This adds typing rules; it is not only information.
The designation is a trusted statement about the guard type ("its `Deref` is a pure projection
to a stable location") and belongs in the contract library next to the lock's specification.
This is extension E4 in [The Verifier](verifier.md).
Its evidence and workaround are also indexed as [FW3](../appendix/flux-issues.md#fw3).

## Support matrix

What happens to each construct, and how far the evidence goes.
"Rejected" means the verifier reports an open obligation — the safe default for anything
not modelled. The status column distinguishes:
**D** — demonstrated: a prototype checks code of this kind (see the note in each row for
where and with what trusted pieces);
**G** — a demonstrated *gap*: today's tool accepts programs it should reject;
**S** — specified in this design, not implemented;
**O** — open.

| Construct | Treatment | What must be rejected | Trusted | Status |
|---|---|---|---|---|
| Lock guard: read, write, fold on release | invariant on the protected type | a write that breaks the invariant; use of a stale value after re-locking | guard contracts (exclusive access) | **D** — pattern P11, with trusted guard adapters; in place in the scheduler and IPC modules (round 3), where field refinements on lock-protected types carry the queue-index and weight facts |
| Atomics: `load`, `store` | invariant on the value | an out-of-range `store` | range model of the atomic type | **D** — `AtomicSigNum` |
| Atomics: `fetch_*`, `compare_exchange`, `swap`, `fetch_update` with a closure | result satisfies the invariant; closure checked | arithmetic that leaves the range (wrapping) | per-operation contracts | **S** — each needs a contract. An unspecified operation on a modelled atomic must be rejected (R-Model); today it is rejected only because the intrinsic it calls has no MIR |
| Atomics: invalid memory ordering (`load(Release)`) | conditional contract on the ordering argument | orderings not proved valid for the operation | — | **D** — found as a real conditional panic in generated atomic wrappers |
| `Cell`, `RefCell` content | invariant on the content | as for locks | — | **D** for simple updates; branches that fold conditionally hit a tool limitation |
| `RefCell` borrow state | scoped `borrow` component, per cell identity | `borrow_mut` while a `Ref` of the same cell is live in the frame or forbidden by a callee | `Ref`/`RefMut` as guard types | **S** — pattern P10 needed a trusted adapter; cells are identified by the field they are stored in, and a cell that is not a field of thread-local state has no identity and is rejected |
| `Ref::map`, guard projections, guards in aggregates, partially moved guards | a local is live for every guard kind its type may contain; a type that hides its content counts as containing all | — | — | **O** — the prototype uses whole-local liveness for visible types and does not yet treat erased types conservatively |
| Guard returned to the caller | live in the caller from the return on | — | — | **S** |
| Guard leaked (`mem::forget`, `ManuallyDrop`), stored in the heap or a static | reported as an escape | every escape outside OSTD | OSTD's own three deliberate leaks | **S** — the second context prototype reports `forget`, `ManuallyDrop`, `Box::new` and `Arc::new` by name, and stores into fields; it misses other ways into the heap |
| Atomic mode: spin locks, preemption and IRQ guards | scoped `atomic` component | a call that may sleep with a guard live | `might_sleep`, guard types | **D** — context prototype (found a real violation); not integrated with Flux |
| Interrupt and softirq handlers, timer callbacks | entry class `atomic`; facts of the registration site | handlers that may sleep or need later-initialised globals | registration API list | **D** for the 13 registration functions listed by hand; handlers that OSTD calls through function pointers are not resolved |
| Handlers injected into OSTD (schedule hooks, page-fault handler, logger) | nested entries: the invoking primitive's summary includes the handler's | an exclusive borrow of a thread-local cell held across a primitive whose handler borrows it | the list of injection points and invoking primitives | **S** — the prototype treats the schedule hooks as independent entries |
| Access to thread-local data from a handler | `level` component | `local_data` outside task context | OSTD's interrupt-level tracking | **S** |
| Preemption and migration between two statements | nothing is assumed across them except invariants and stable context facts | value facts about shared state carried across | — | **S** — inherent in the rule |
| Per-CPU data | invariant on the content type | — | — | **O** for initialisation: the `init` fact has no CPU index |
| RCU-protected pointers | invariant on the pointee | — | RCU read/replace contracts | **S** |
| `Once`, lazy statics | invariant on the content; monotone `init` fact | reads that unwrap before initialisation on some path | `call_once`/`get` contracts | **D** — context prototype, about half of the readers discharged, on condition that implementations meet their declared bounds |
| Stored callbacks (`Box<dyn Fn>`, work items) | declared bound on the field or parameter type that stores the callback; closure checked at the coercion | callbacks exceeding the bound | — | **S**; **G** in stock Flux for function pointers (E1); boxing a function with a refined parameter crashes the tool |
| Destructors | drop glue is a call; `Arc` drop may run the destructor | destructors that panic; sleeping destructors reachable under a lock | — | **G** in stock Flux: panicking destructors are accepted (E1). **D** for the separate context analysis, which does follow drop glue. "Not the last reference" is **O** |
| `async` / coroutines | forbidden by R-NoAsync; Asterinas does not use `async` Rust | any coroutine in a checked crate | — | **G** in stock Flux until the check is added |
| Lock-free protocols relating several objects | not supported by the invariant rule | anything relying on them for a panic condition | — | **O** — restructure or escalate. An instance: the lists of deferred work panic when a node is inserted twice, and a separate atomic flag prevents it |

The callback row describes the baseline: newer Flux fixes ordinary Box unsizing,
but the refined boxed callback still crashes at invocation
([FC2–FC3](../appendix/flux-issues.md#fc2)).

## Summary of what is trusted here

* A1, no UB — for exclusivity of `&mut` and immutability behind `&`.
* The contracts of the interior-mutability primitives in OSTD and `core`
  (that a guard grants exclusive access, that `store`/`load` are atomic on the value).
* Parametricity of the primitives' and containers' methods, one statement per method
  (`PARAM`).
* For every external type given an invariant: that the list of its producers and
  mutators is complete, and that its indices do not depend on state mutable through a
  shared reference (`MODEL`).
* OSTD never switching tasks in atomic mode, and restricting thread-local
  data to task context.
* The list of nested entries in the context protocol.

No scheduler model and no separation logic are needed by a user of the method. A proof
of the method's soundness would need both an interleaving semantics and an argument of
the kind separation logics make; that proof does not exist
([Research Agenda](../discussion/research.md)).
