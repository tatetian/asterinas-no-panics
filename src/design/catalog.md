# Discharging Obligations: A Catalog by Justification Class

This chapter is the operational core of the design.
For each justification class of the [taxonomy](../background/motivating-examples.md) it gives
the technique that discharges obligations of that class, an example on kernel code,
the cost, and the fallback.
It is written to be used: the triage and worker agents of the
[proof loop](agents.md) receive the relevant entry as their instructions.

The classes describe the *location* of the justifying fact. They cover the 165 sites of the
[census](../appendix/census.md). That is an observation and not a proof that there are no others, and the later experiments met three kinds of facts that
[do not fit well](#facts-outside-the-classes). Many sites need two facts from different classes
(an index is in range because of a type invariant *and* because the lock is still held).
The catalog does not promise that every obligation is *provable*. Some sites can really
fire, and for some sub-kinds the prescribed technique is "change the code".
The table gives the typical case; the sections say where each technique stops working.

Two conventions apply throughout. The annotations in this chapter are written in the
short form (`#[spec(..)]`, `#[field(..)]`) and some are schematic; the spelling that the
verifier accepts today is in the [notation table](README.md) and in the prototypes.
And wherever an entry prescribes "handle the `None`" or "return an error" for a fact
that *should* hold, it changes what the kernel does when the fact fails: a visible stop
becomes a quiet error path. Each such change is a record with the status
[handled dynamically](trust.md#what-a-record-contains), with the reason and the new
behaviour written down, and it is reviewed by a person. Handling input that can
legitimately be wrong (J8) is ordinary validation and needs no such record.

| Class | Technique | Annotation cost | Who acts |
|---|---|---|---|
| J1 Local | liquid inference | none | verifier |
| J2 Caller | refined parameter types | one signature | agent |
| J3 Callee | refined return types | one signature | agent |
| J4 Type | field refinements, type invariants | one type definition | agent |
| J5 Shared | field refinements on lock/cell/atomic content | one type definition | agent |
| J6 Context | ghost-context effect inference; context objects | primitives only | verifier; agent for refactors |
| J7 Structure | indices on handles; typed refactoring; certified idioms | one type or a refactor | agent, reviewed |
| J8 Environment | validate at the boundary; or environment axiom | code change or ledger entry | human decision |
| J9 None | fix the code | code change | human decision |

## J1 Local

**Technique.** None needed. Flux infers refinements for locals and loop heads; a guard on the
path makes the site unreachable or its precondition provable.

```rust
let mut i = 0;
while i < v.len() {        // inferred: i <= len(v)
    acc ^= v[i];           // bounds check proved
    i += 1;
}
```

**When it fails.**

* *Wrapping.* `i + 1` may wrap, so a later `v[i]` after `i += k` needs a bound on `k`.
  The verifier's error is correct; add the missing guard or use `checked_add`.
* *Bit manipulation.* `x & 0x3f` is below 64 and `x >> 60` is below 16, but the default integer
  theory treats `&` and `>>` as uninterpreted. Flux has a bit-vector mode and extensible
  "primop properties"; the contract library supplies the handful of facts kernels need
  (`x & m <= m` and `x >> k <= x`, for unsigned `x`; both are false for negative numbers). Each is an axiom for Flux. It can be
  proved outside Flux by a solver for bit-vectors, and the ledger demands that. `x % n < n` needs no help.
* *Deref through guards.* Bind `&*guard` once, or rely on the guards-as-places extension
  ([Concurrency](concurrency.md#guards-as-places)).

## J2 Caller — preconditions

**Technique.** Move the condition into the parameter's type.

```rust
// kernel/core/src/fs/fs_impls/ramfs/fs.rs; the body starts with
//     assert!(idx >= NUM_SPECIAL_ENTRIES);
#[spec(fn(&mut Self, idx: usize{idx >= NUM_SPECIAL_ENTRIES}) -> Option<(CStr256, Arc<RamInode>)>)]
fn remove_entry(&mut self, idx: usize) -> Option<(CStr256, Arc<RamInode>)>
```

The `assert!` can stay as documentation. The compiler does not know about the proof, so the check and the call that it guards remain in the binary, where
the audit matches them to the proved record. On a hot path, remove it.

**Rules.**

* A precondition is legitimate only on functions all of whose callers are verified
  (condition C3 of the [theorem](../overview/theorem.md)). Entry points, trait methods
  implemented for external traits, and callbacks take arbitrary input and must validate.
* Preconditions propagate upward until some caller establishes them by a check or by
  construction. If propagation reaches a system call handler, the value came from user space
  and the missing piece is input validation: the obligation is really J8/J9.
* Prefer a type invariant (J4) when the same precondition appears on several functions
  taking the same argument.

## J3 Callee — postconditions

**Technique.** Refine the return type.

```rust
#[spec(fn(&Self) -> usize{v: v < self.capacity})]
fn alloc_slot(&self) -> usize
```

For library functions, the postcondition goes into the contract library.
Common shapes: results bounded by an argument (`VmReader::read` returns at most the length of the buffer; for an arbitrary `Read` implementation this would be a `LAW` assumption),
non-emptiness of a returned collection, `Some`/`Ok` under a condition on the arguments
(`checked_sub` when `a >= b`), length relations (`split_at`, `chunks_exact`).

**Higher-order callees.** For `iter().position(..).unwrap()` and friends, the fact depends on
a closure and on the iterator's implementation. Flux handles closures and has effect
polymorphism (`no_panic_if(F::no_panic())`), but precise postconditions of iterator chains
are beyond liquid inference. Options, in order: rewrite as a loop whose invariant is
inferred; use a library function with a precise contract; or — most often correct for
searches in external data — handle the `None`.

## J4 Type — invariants of owned data

**Technique.** Refine fields; add an invariant relating them.

```rust
#[refined_by(len: int, cap: int)]
#[invariant(len <= cap && cap > 0)]
pub struct RingBuf {
    #[field(usize[len])] len: usize,
    #[field(usize[cap])] cap: usize,
    #[field(Vec<u8>[cap])] buf: Vec<u8>,
}
```

Constructors must establish the invariant; `&mut self` methods must preserve it (temporary
violations inside a method are fine); everyone else may assume it.
A type with an invariant must not be creatable from raw bytes or by a derived `Default` ([R-Fabricate](hardening.md#rules-for-the-refinement-layer)). For data on
disk this means two types: a raw one that is read, and a checked one that the parser returns.

**Patterns that recur in the kernel.**

| Pattern | Refinement |
|---|---|
| Range-restricted newtype (`SigNum`, `VtIndex`, CPU ids, file-descriptor numbers) | range on the private field |
| Validated on-disk superblock (`blocks_per_group`, `block_size` non-zero, powers of two) | field refinements established by the parsing constructor |
| Parallel arrays, length/capacity pairs | index equalities between fields |
| Non-empty collections | `Vec<T>{v: v > 0}` |
| Per-element properties | `Vec<usize{v: v < N}>`: element refinements, no quantifier |
| `Option` that is `Some` in a given state | index the struct by the state, or split the type (see below) |

**Lifecycle `Option`s.** A field that is `Some` "until teardown" is a typestate in disguise.
If the value is owned by a local variable, index the struct by a boolean and let
`take()` flip it. If it sits in a field or in a collection, this does not work, because the owner's type fixes the state. Then split the type into a live and a closed one, or handle the `None`. If the state is observed through `&self` (interior mutability), the
`Some`-ness is not an invariant at all — it is a context fact (J6) or the `unwrap` should be
an error path.

## J5 Shared — invariants of lock-protected data

**Technique.** The invariant is written as in J4, on the type inside the lock, cell, or atomic
([Concurrency](concurrency.md)). But here it rests on trusted statements, and each is a record of the [trust ledger](trust.md):

* For a lock, that `lock` and the guard's methods hand out only what was stored (`PARAM`).
* For an atomic, a model that gives it a range of values (`MODEL`). The model must cover *every* method of the atomic that the kernel uses. An atomic with a range
  may be written only by `store` and by compare-and-swap with a checked value. `fetch_add` and its relatives can leave the range. If somebody adds the true
  statement "`fetch_add` does not panic" to the library, Flux accepts an index that is out of bounds.

```rust
struct Timers {
    #[field(Vec<Option<Arc<Timer>>>[@n])] slots: Vec<Option<Arc<Timer>>>,
    #[field(IdAlloc[n])] ids: IdAlloc,          // allocator hands out ids < n
}
// Mutex<Timers>: every critical section may assume and must restore the relation.
```

**Limits and what to do.**

* Facts spanning two critical sections are rejected (TOCTOU). Keep the guard or re-validate.
* Facts relating two separately protected pieces of state are rejected. Merge the protection
  or validate at use.
* **Relations between the *contents* of collections** are the hard case, and the class
  label should not be mistaken for a solution. "Every index stored in this queue is below
  the length of that array", "a bit is set in the bitmap exactly when the corresponding
  queue is non-empty": the first can sometimes be carried by the element type
  (a queue of `Op[n]` next to an array of length `n`), provided every container on the way
  preserves element refinements; the second relates two collections element by element
  and is beyond quantifier-free refinements. In the two subsystems we verified in place
  ([Appendix D](../appendix/verified-modules.md)) both occurred. The first was
  proved exactly this way, through a vector, two linked lists, and a lock. The second was
  not proved: the code was changed to scan past a stale bit, so that it no longer relies
  on the relation. A third (an id passed to `free` is currently allocated) was assumed.
  The options, in order: carry the fact in the element type; restructure so that the
  relation is not needed (pop returns `Option`); encapsulate the collections in one small
  type and prove — or, failing that, trust — only that type; escalate.
* "The id I was given earlier is still valid": ids escape the critical section as plain
  integers. Either look up with `get(id)` and handle `None` — which is the correct kernel
  behaviour when another thread may have removed the entry — or return a handle type whose
  validity is tied to the guard's lifetime.

## J6 Context

**Technique.** [Ghost context](ghost-context.md): inferred effects for initialisation,
task context, atomic mode, and `RefCell` borrow state; nothing to annotate outside primitives.

**Cheaper alternative where available: context objects.**
System call handlers already receive `ctx: &Context`, which carries
`ctx.posix_thread: &PosixThread`, `ctx.thread_local`, `ctx.process`.
Code that has `ctx` in scope and still writes
`current_thread!().as_posix_thread().unwrap()` should use the field.
This is the "types for structure" idea applied to context: the fact is carried by a value
that exists exactly when the fact holds. The refactoring is mechanical, and where a helper
lacks the parameter, adding it is usually an improvement.
At most 11 of the 35 J6 sites in the census are of this kind. The census did not record whether a `ctx` was in scope.

**Boot-time fallibility.** Collect into the single audited `boot_fatal` exit
([Trust](trust.md#environment-axioms-t8)) rather than proving each `unwrap` in `init` code.

## J7 Structure

Three techniques, in order of preference. The first keeps the code as it is.

### (a) Indices on handle types

When an erased type is recovered by a downcast, record the erased information as a ghost
index on the handle and specify the downcast against it.

```rust
#[opaque] #[refined_by(kind: ThreadKind)]
pub struct Thread { /* data: Box<dyn Any + Send + Sync>, .. */ }

impl Thread {
    #[trusted] #[spec(fn(.., data: PosixThread) -> Arc<Thread[Posix]>)]
    pub fn new_posix(..) -> Arc<Self>;
}
impl AsPosixThread for Thread {
    #[trusted] #[spec(fn(&Thread[@k]) -> Option<&PosixThread>[k == Posix])]
    fn as_posix_thread(&self) -> Option<&PosixThread>;
}
```

Now "the tracee map contains only POSIX threads" is the *type* of the map,
`BTreeMap<Tid, Arc<Thread[Posix]>>`, checked at every insertion, and
`thread.as_posix_thread().unwrap()` verifies for a thread taken from it,
provided the path from the collection to the element carries the element type through.
Tests show that this proviso matters. With a `Vec<Thread[Posix]>` field:

| Operation | Result |
|---|---|
| inserting a non-POSIX thread | rejected (type invariant) |
| downcast of a `&Thread[Posix]` parameter, or of an `Option<&Thread[Posix]>` payload | accepted |
| downcast after indexing (`list[i]`), `first()`, or `for t in &list` | accepted |
| downcast after `list.iter()` or `list.get(i)` | **rejected**: the element's index is lost |
| downcast of an arbitrary `&Thread` | rejected, as it should be |

A reviewer repeated the test with a `BTreeMap` and a `Vec` of `Arc<Thread[Posix]>`. `get`, `remove`, `pop` and indexing work. A loop over `map.values()` or
`map.iter()`, and `list.first().cloned()`, are rejected. Loops over a map are the common case in the kernel, and they do not work yet.

[FW5](../appendix/flux-issues.md#fw5) collects this limitation and a small comparison
on both Flux versions.

The losing paths go through an associated type (`SliceIndex::Output`, `Iterator::Item`)
that is normalised to the unrefined element type.
Handle indices are therefore only as good as the collection contracts in the
[contract library](contracts.md) and the verifier's treatment of associated types:
"element type preserved" is a requirement on every container contract, and until it is
met the proof may require rewriting `get(i)` as a bounds test plus indexing.

The two `trusted` items are confined to the module that defines `Thread`
and state a simple fact about `dyn Any` (a value constructed from a `PosixThread` downcasts
to one); they are a one-time ledger entry.
A built-in dynamic-type index for `dyn Any` in the verifier would remove even those
(extension E5).

This handles the largest J7 sub-kind (dynamic type of threads, inodes, file systems)
with annotations only.

### (b) Typed refactoring, where the erasure is incidental

`dyn Any` and `Weak` are in the kernel for reasons, and the reasons usually still hold:

* **A layer boundary.** OSTD defines `Task` and cannot name the kernel's `Thread`.
  The task carries its data as `Box<dyn Any>`. The alternative, a `Task<T>`, would put a type
  parameter on the scheduler and on every interface that mentions a task.
* **An open set.** File systems, devices and socket families are added without touching the
  code that uses them. That is what a trait object is for.
* **Ownership.** A directory entry owns its children, so a child's pointer to its parent
  must be `Weak`, or neither is ever freed. The same holds for a file system and its root
  inode. A `Weak` is also the right pointer for an observer that must not prolong the life of
  what it observes.

A proposal to "keep the type" at such a place is a proposal to give one of these up.
It is not ours to make, and technique (a) does not need it: the code stays, and an index
records what the erasure hides.

Typed refactoring is for a narrower case: **the value that the `unwrap` recovers is already
available on that path**, so the erasure and the recovery cancel out.
The test for a site is one question: *can the caller hand over what the callee re-derives?*

| Pattern | The typed alternative | It fits when | It does not fit when |
|---|---|---|---|
| `inode.fs().downcast_ref::<ProcFs>().unwrap()` inside procfs | the procfs inode stores a `Weak<ProcFs>` next to (or instead of) the erased pointer | the inode type belongs to one file system, which is the case for every inode type that does this | the code is generic over file systems. The pointer has to stay `Weak`, so the upgrade remains and only the downcast goes away |
| `self.this.upgrade().unwrap()` for a self-`Weak` | a `self: &Arc<Self>` receiver on the methods that need the `Arc` | every caller holds the `Arc`, which is typical for inherent methods | the method is reached through `&self`: from a trait method with a `&self` receiver, through a lock guard, or from a `&T` stored elsewhere. Changing the receiver then changes the trait and all its implementations. Use the certified idiom (c) |
| `self.parent.upgrade().unwrap()` | the caller passes the parent | the caller got to the child through the parent and still holds it, as in a path walk | the child is reached some other way (an open file, a cache). Then the parent may be gone, and the `unwrap` is a bug, not a proof obligation: see [What remains](#what-remains) |
| `Arc<dyn Trait>` + downcast in same-file-system checks (`rename`, `link`) | compare identities first and return `EXDEV`; then the downcast is guarded (J1) | always; this adds a check that the code needs anyway | |
| `Option<T>` + `unwrap` for a two-phase object | an enum, or two types | the two phases have different operations | most operations are shared and only one field differs. Use a lifecycle index instead |

Where it fits, the change is behaviour-preserving, removes a run-time check together with the
panic site, and adds nothing to the trusted base.
It goes through the refactoring path of the gate, and a maintainer decides.
Where it does not fit, the answer is (a) or (c), and the code is left as it is.

One data point from our own experiment.
The MiniAsterinas kernel finds the current thread by downcasting `Task::data()`.
That erasure is the layer boundary of the first bullet, and no change inside the kernel
can remove it. The proof keeps the downcast in one small helper with a trusted signature,
which is technique (a) in its simplest form.

### (c) Certified idioms

A few shapes recur, cannot be expressed as value refinements, and are safe for a structural
reason that a small syntactic check can confirm. The canonical one:

> **Self-`Weak` idiom.** A type `T` with a field `this: Weak<T>` such that
> (i) the only expression that builds a `T` is the last expression of a closure passed directly to
> `Arc::new_cyclic`, and it sets `this` to a clone of the closure's parameter — in particular, `T` is not `Clone`;
> (ii) `this` is never assigned afterwards;
> (iii) no value of type `T` ever leaves its `Arc`: the only functions of `Arc<T>` and `Weak<T>` in the image are `new_cyclic`, `clone`,
> `drop`, `deref`, `downgrade`, `upgrade`, `as_ptr`, `ptr_eq` and the readers of the counts; and
> (iv) `this.upgrade()` is not reachable from the constructor closure, from `T`'s `Drop`
> implementation, or from the destructors of its fields.
> Then `self.this.upgrade()` is `Some` in every method of `T`.

The argument: by (i)–(iii) a `T` spends its whole life inside the allocation its `this`
field points to; outside the constructor and the destructor, a `&T` can only be obtained
by borrowing from a live `Arc<T>` to that allocation, so the strong count is positive.
All four conditions are checkable mechanically: (i), (ii), (iv) by a lint over MIR and the
call graph, (iii) on the inventory of monomorphic instances in the image.

Condition (iii) is a lesson in how easily such rules go wrong.
The first version of this rule did not have it, and an independent reviewer produced a
five-line safe program that satisfies the other conditions and panics:
`Arc::try_unwrap` moves the value out of its allocation, after which `this` dangles.
The second version listed the four functions that are forbidden. The standard library keeps adding functions, so the condition now lists those that are allowed.
The kernel does call `Arc::into_inner` (on other types, today).
The preferred remedy for a self-`Weak` therefore remains the typed one —
a `self: &Arc<Self>` receiver, which *is* the liveness witness —
and the idiom is for the cases where changing the receiver is impractical.

The idiom, its justification, its checker, and a suite of programs it must reject form one
entry of the trust ledger; sites that match it are discharged by reference to that entry.

Certified idioms are a pressure valve, to be used sparingly. The checker verifies the conditions at every use. That the conditions suffice is a small
proof on paper, approved by an owner and trusted thereafter. An idiom without a checker is an unproved assumption about the kernel (`INV`).

### What remains

A `Weak` back-pointer whose referent can be dropped concurrently is *not* safe to unwrap,
however plausible the comment above it. In the census, the agents judged several such sites
"safe if the VFS keeps the mount alive", which is an argument about another subsystem's
reference counting. The design's position: either the keeping-alive is made structural
(a strong reference, an argument, a guard) or the failure is handled, with a record
that says so.

## J8 Environment

**Technique.** Not a proof technique but a decision procedure.

1. Is the data attacker-controlled (user space, network, removable or persistent media)?
   → **Validate** at the trust boundary and return an error. After validation, the facts are
   J1/J4 (a validated header is a type with refined fields).
2. Is it platform data (firmware tables, CPU identification, boot-loader structures)?
   → Validate where cheap; otherwise an **environment axiom** in the trust ledger, or a
   `boot_fatal` exit if the kernel cannot run without it.

The "parse, don't validate" style fits refinement types well:
the parser returns a type whose field refinements *are* the validation result, and all later
uses are discharged by J4.

## J9 None

The site can fire. The verifier's error is the deliverable.

* `todo!()` / `unimplemented!()` on a reachable path: return `ENOSYS`/`EOPNOTSUPP`, or prove
  unreachability if it is.
* Intentional fatal errors: route through `boot_fatal` in the boot phase; at run time,
  there should be none.
* Genuine bugs: fix.

## Facts outside the classes

* **Facts about a type argument.** "Items have a size greater than zero", "the constant `N` is positive". The [ring buffer](../appendix/ring-buffer.md) failed on the first. The remedy is a `const { assert!(..) }` in the
  constructor, which fails at compile time for the wrong type.
* **Facts about how often something has happened.** "This counter of identifiers has not wrapped around." No technique here proves that. Use 64 bits, stop at the maximum, or handle exhaustion as an error.
* **Obligations that no verifier reports.** A value that reaches a [faulting instruction](trust.md#instructions-that-fault-t15) produces no diagnostic until somebody has written the contract of the OSTD function. So before
  the triage of a module, list its calls to functions with a `FAULT` record and treat their arguments as obligations of class J2 or J8.

## Decision procedure for triage

```mermaid
flowchart TD
    A["Open obligation"] --> B{"Callee lacks a<br/>contract?"}
    B -->|yes| B1["Add library / kernel contract<br/>(J3)"]
    B -->|no| C{"Fact visible in<br/>this function?"}
    C -->|yes, tool missed it| C1["J1: wrapping, bit ops,<br/>deref binding"]
    C -->|no| D{"About an argument?"}
    D -->|yes| D0{"Entered from outside<br/>the verified crates?"}
    D0 -->|yes| H1
    D0 -->|no| D1{"Same condition on many<br/>functions of one type?"}
    D1 -->|yes| E1["J4/J5: type invariant"]
    D1 -->|no| D2["J2: precondition;<br/>push to callers"]
    D -->|no| E{"About a field /<br/>locked data?"}
    E -->|yes| E1
    E -->|no| F{"About when / where<br/>the code runs?"}
    F -->|yes| F1["J6: context effect<br/>or ctx object"]
    F -->|no| G{"About erased types /<br/>liveness / membership?"}
    G -->|yes| G1["J7: index, typed<br/>refactor, idiom"]
    G -->|no| H{"About external data?"}
    H -->|yes| H1["J8: validate or axiom"]
    H -->|no| I["J9: can fire → escalate"]
```
