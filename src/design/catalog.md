# Discharging Obligations: A Catalog by Justification Class

This chapter is the operational core of the design.
For each justification class of the [taxonomy](../background/motivating-examples.md) it gives
the technique that discharges obligations of that class, an example on kernel code,
the cost, and the fallback.
It is written to be used: the triage and worker agents of the
[proof loop](agents.md) receive the relevant entry as their instructions.

The classes describe the *location* of the justifying fact.
Since a proposition about a safe Rust program can only refer to locals, arguments, results,
owned data, shared data, ambient context, the shape of the heap, or the outside world,
every obligation falls under at least one class; many need a conjunction
(an index is in range because of a type invariant *and* because the lock is still held).
The catalog does not promise that every obligation is *provable* — some sites can really
fire, and for some sub-kinds the prescribed technique is "change the code" —
but it guarantees that every obligation has a designated place to go, and it says, per
class, where the technique stops working.
The table gives the typical case; the sections give the limits.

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
  (`x & m <= m`, `x % n < n`, `x >> k <= x`).
* *Enum-to-integer casts.* `table[kind as usize]` for an enum with `N` variants needs the
  discriminant range; a refined `as_index()` method states it once.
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

The `assert!` can stay — it is now provably dead, costs nothing after optimisation, and
documents intent — or be removed.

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
Common shapes: results bounded by an argument (`read` returns at most `buf.len()`),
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
If the state is owned (`&mut self` transitions), index the struct by a boolean and let
`take()` flip it. If the state is observed through `&self` (interior mutability), the
`Some`-ness is not an invariant at all — it is a context fact (J6) or the `unwrap` should be
an error path.

## J5 Shared — invariants of lock-protected data

**Technique.** Exactly J4, applied to the type inside the lock, cell, or atomic.
No additional concept ([Concurrency](concurrency.md)).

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
  ([Verified Modules](../appendix/verified-modules.md)) both occurred. The first was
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
Roughly a third of the J6 sites in the census are of this kind.

**Boot-time fallibility.** Collect into the single audited `boot_fatal` exit
([Trust](trust.md#environment-axioms-t8)) rather than proving each `unwrap` in `init` code.

## J7 Structure

Three techniques, in order of preference.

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
`thread.as_posix_thread().unwrap()` verifies for anything taken from it —
provided the path from the collection to the element carries the element type through.
A direct test shows that this proviso matters. With a `Vec<Thread[Posix]>` field:

| Operation | Result |
|---|---|
| inserting a non-POSIX thread | rejected (type invariant) |
| downcast of a `&Thread[Posix]` parameter, or of an `Option<&Thread[Posix]>` payload | accepted |
| downcast after indexing (`list[i]`), `first()`, or `for t in &list` | accepted |
| downcast after `list.iter()` or `list.get(i)` | **rejected**: the element's index is lost |
| downcast of an arbitrary `&Thread` | rejected, as it should be |

The two losing paths go through an associated type (`SliceIndex::Output`, `Iterator::Item`)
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

### (b) Typed refactoring

Make the structure static.

| Erased / weak pattern | Typed alternative |
|---|---|
| `inode.fs().downcast_ref::<ProcFs>().unwrap()` | store `Arc<ProcFs>` (or `Weak<ProcFs>`) in the procfs inode |
| `self.this.upgrade().unwrap()` for a self-`Weak` | `self: &Arc<Self>` receiver on methods that need the `Arc` |
| `self.parent.upgrade().unwrap()` | pass the parent as an argument where the caller has it; or return an error |
| `Arc<dyn Trait>` + downcast in same-file-system checks (`rename`, `link`) | compare identities first and return `EXDEV`; then the downcast is guarded (J1) |
| `Option<T>` + `unwrap` for a two-phase object | an enum, or two types |

These are behaviour-preserving, reviewable, and remove the panic site instead of proving it.
They go through the refactoring path of the gate.

### (c) Certified idioms

A few shapes recur, cannot be expressed as value refinements, and are safe for a structural
reason that a small syntactic check can confirm. The canonical one:

> **Self-`Weak` idiom.** A type `T` with a field `this: Weak<T>` such that
> (i) every value of type `T` is created by `Arc::new_cyclic(|w| T { this: w.clone(), .. })`
> — in particular, `T` is not `Clone`;
> (ii) `this` is never assigned afterwards;
> (iii) no value of type `T` ever leaves its `Arc`: the image contains no instance of
> `Arc::<T>::try_unwrap`, `into_inner`, `unwrap_or_clone`, or `make_mut`; and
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
The kernel does call `Arc::into_inner` (on other types, today).
The preferred remedy for a self-`Weak` therefore remains the typed one —
a `self: &Arc<Self>` receiver, which *is* the liveness witness —
and the idiom is for the cases where changing the receiver is impractical.

The idiom, its justification, its checker, and a suite of programs it must reject form one
entry of the trust ledger; sites that match it are discharged by reference to that entry.

Certified idioms are a pressure valve, to be used sparingly: each one is a small
proof done on paper and trusted thereafter.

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

## Decision procedure for triage

```mermaid
flowchart TD
    A["Open obligation"] --> B{"Callee lacks a<br/>contract?"}
    B -->|yes| B1["Add library / kernel contract<br/>(J3)"]
    B -->|no| C{"Fact visible in<br/>this function?"}
    C -->|yes, tool missed it| C1["J1: wrapping, bit ops,<br/>deref binding"]
    C -->|no| D{"About an argument?"}
    D -->|yes| D1{"Same condition on many<br/>functions of one type?"}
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
