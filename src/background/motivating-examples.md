# Motivating Examples

This chapter looks at panic sites from the kernel, and at small models where the real site would need too much context. It asks, for each,
*why does the developer believe it cannot fire, and where does that belief live?*
The answer determines what a verifier must be able to do.
All "verified" claims in this chapter were checked with the prototype tool chain
(Flux in no-panic mode with wrapping-sound arithmetic); the full files are in
`prototypes/patterns/` and, for the models of this chapter, in `prototypes/patterns/flux/book-examples/`.
The attributes are written in two styles, `#[spec(..)]` here and `#[flux::sig(..)]` elsewhere. They mean the same.

## A taxonomy of justifications

A panic site is guarded by a proposition `P` ("the index is in bounds", "the option is `Some`").
`P` is a statement about program state, and in safe Rust program state can only live in a
few kinds of places. This gives a taxonomy that is exhaustive by definition (the last
class takes whatever is left). It says *where* a fact lives. It does not say whether the
fact can be proved; that depends on the fact's logical form, which is a second axis
discussed at the end of this section.

| Class | The fact that justifies the site lives in… | Typical example |
|---|---|---|
| **J1 Local** | the control flow of the same function | `if i < v.len() { v[i] }` |
| **J2 Caller** | the function's arguments: a precondition | `fn get(&self, idx: usize)` with `assert!(idx >= 2)` |
| **J3 Callee** | the result of a called function: a postcondition | `alloc_id()` returns an id below the capacity |
| **J4 Type** | an invariant of an owned data type | `SigNum`'s field is in `1..=64` |
| **J5 Shared** | an invariant of state behind a lock, an atomic, or a cell | "the timer table protected by this mutex has an entry for every live id" |
| **J6 Context** | the ambient execution context | "this global was initialised at boot", "we are in a POSIX thread", "this `RefCell` is not currently borrowed" |
| **J7 Structure** | the shape of the object graph | "the `dyn Any` in this thread is a `PosixThread`", "the file system this inode points back to is still alive" |
| **J8 Environment** | data from outside the kernel that is not validated | firmware tables, on-disk structures, the initramfs image |
| **J9 None** | nowhere: the site can fire | `todo!()`, boot-time "cannot continue", genuine bugs |

J1–J5 are facts about **values**, J6 about **context**, J7 about **structure**.
A site often needs facts from more than one class, and the boundary between J5, J6, and
J7 depends on how one chooses to prove a fact. The classification assigns each site the
class of its *main* fact; a third of the sampled sites also carry a secondary class.

### What the kernel actually contains

We sampled 246 of the 1 981 syntactic panic-site candidates in non-test code of
`kernel/core/src` (stratified by kind), and had agents read the surrounding code and
classify each one. 165 turned out to be real panic sites.

The table gives shares of the *sample*. The sample was stratified, so the shares in the kernel differ slightly: context and
structure together are 43% of the sample and an estimated 44% of the explicit panic sites of the kernel
([Appendix A](../appendix/census.md)).

{{#include ../../prototypes/taxonomy/results-class.md}}

Two lessons stand out.

* **Only about one site in nine is justified locally.**
  A tool that sees one function at a time, together with what the compiler has inlined into it, cannot
  discharge the rest.
* **More than four sites in ten are justified by context or structure**, not by any value
  that a contract could mention directly:

{{#include ../../prototypes/taxonomy/results-subkinds.md}}

  A design that only offers "write a precondition" has no good answer for these.
  They are the reason this design has three pillars rather than one.

**The second axis: the form of the fact.**
What decides whether a refinement type checker can prove a fact is its shape:
a predicate on one value (`n < 64`); a relation within one object (`idx < self.len`);
a relation across objects or collections ("this id is a key of that map"); a statement
about all elements of a collection; or a statement about the order of events ("the
initialiser has run"). The first two are what quantifier-free refinements express
directly. The third and fourth need the fact to be carried by a type, or the code to
change. The fifth is the province of the context analysis.
[Appendix A](../appendix/census.md#a6-a-second-axis-the-form-of-the-fact) cross-tabulates
the sample along both axes. The two agree closely (context facts are facts about order;
structure facts are relations across objects), and for about half of the sites the fact
can be stated by a quantifier-free refinement on the types in scope. The systematic claim of this design is therefore the modest
one: *every site has a designated technique or a designated escalation*. It is not that
every site is provable as the code stands.

The remainder of the chapter walks through one example per class.

## J1 Local — and why wrapping matters

```rust
// kernel/core/src/fs/initramfs.rs (simplified)
if (flags & FEXTRA) != 0 {
    let xlen = u16::from_le_bytes([buf[pos], buf[pos + 1]]) as usize;
    pos += 2 + xlen;
}
```

The indices are only as good as the checks before them. Here there are none. The comment above the function says that it
panics on an incomplete header, and no caller makes sure that the header is complete, so
a truncated gzip header makes the kernel panic during boot
([finding G.1](../appendix/findings.md)).
A local guard turns this into a site of class J1. The verifier then proves the accesses safe with no annotation. The
dispatch of system calls is an example where the kernel already has the guard: it compares the number with the
length of the table before it uses the number as an index (pattern P01).

Local reasoning has one trap that is specific to our setting.
In release builds `pos + 1` *wraps*, so the following guard is not sufficient:

```rust
fn at(a: usize, v: &[u8]) -> u8 {
    let i = a + 1;                       // wraps to 0 when a == usize::MAX
    if i < v.len() { v[i - 1] } else { 0 }   // 0 - 1 wraps: out of bounds
}
```

A verifier that models integers as mathematical integers accepts this function. Flux does so in its default
configuration, which is why the design fixes the configuration for the whole crate. Many other verifiers take a third
route: they demand a proof that the addition does not overflow.
Run in the mode we prescribe (`check-overflow = "lazy"`), Flux rejects it:
when an operation may overflow, its result is treated as unknown.
Getting the arithmetic model right is a soundness requirement, not a detail.

## J2 Caller and J3 Callee — contracts

```rust
// kernel/core/src/fs/fs_impls/ramfs/fs.rs
fn remove_entry(&mut self, idx: usize) -> Option<(CStr256, Arc<RamInode>)> {
    assert!(idx >= NUM_SPECIAL_ENTRIES);
    let removed = self.children.remove(idx - NUM_SPECIAL_ENTRIES)?;
    self.idx_map.remove(&removed.0);
    Some(removed)
}
```

The `assert!` documents an obligation of the caller.
As a refinement of the parameter it becomes checkable at every call site,
and the `assert!` becomes provably dead:

```rust
#[spec(fn(&mut Self, idx: usize{idx >= NUM_SPECIAL_ENTRIES}) -> Option<(CStr256, Arc<RamInode>)>)]
```

Dually, a function can promise something about its result, which callers then rely on.
Such contracts also work through **trait objects**, which matters because the kernel calls
most of its file-system and device code through `dyn Trait`:

```rust
pub trait BlockDevice {
    #[spec(fn(&Self) -> usize{v: v > 0})]
    fn block_size(&self) -> usize;
}

pub fn nblocks(dev: &dyn BlockDevice, bytes: usize) -> usize {
    bytes / dev.block_size()             // verified: no division by zero
}
```

The contract is stated on the trait, and Flux checks every implementation against it.
An implementation that returns `0` is rejected. Today each implementation has to repeat the annotation. One that does not
is rejected even if its body is correct, because its own signature promises less than the trait's.
(In the pattern suite this example needed one trusted item: constructing the trait object
runs into the tool's weakness with unsizing coercions.)

## J4 Type — invariants of data

```rust
// kernel/core/src/process/signal/sig_num.rs, sig_disposition.rs (abridged)
pub struct SigNum { sig_num: u8 }

impl TryFrom<u8> for SigNum {
    fn try_from(sig_num: u8) -> Result<Self> {
        if !(MIN_STD_SIG_NUM..=MAX_RT_SIG_NUM).contains(&sig_num) {
            return Err(errno!(EINVAL, "invalid signal number"));
        }
        Ok(SigNum { sig_num })
    }
}

impl SigDispositions {
    pub fn get(&self, num: SigNum) -> SigAction {
        let idx = (num.as_u8() - MIN_STD_SIG_NUM) as usize;
        self.map[idx]                    // map: [SigAction; 64]
    }
}
```

`self.map[idx]` is in bounds because every `SigNum` holds a value in `1..=64`.
Nothing at the indexing site says so; the fact lives in the type.
With refinement types the invariant is written once, on the field:

```rust
pub struct SigNum {
    #[field(u8{v: 1 <= v && v <= 64})]
    sig_num: u8,
}
```

The verifier then checks every place that constructs a `SigNum` (privacy makes this a
module-local check) and may assume the range wherever a `SigNum` is used.
In the distilled pattern the whole chain — from a raw `u8` supplied by user space, through
`try_from`, to the array access — verifies with three lines of annotation and one rewritten condition. In the real
kernel the same proof took six, and left work at the type's other users
([Walk-through](../overview/walkthrough.md)).

## J5 Shared — invariants behind locks

```rust
pub struct Table {
    #[field(Vec<u32>{v: v > 0})]         // never empty
    items: Vec<u32>,
    #[field(usize{v: v > 0})]
    block_size: usize,
}
pub struct Shared { inner: SpinLock<Table> }

impl Shared {
    pub fn blocks(&self, bytes: usize) -> usize {
        let g = self.inner.lock();
        bytes / g.block_size             // verified
    }
    pub fn set_bs_bad(&self, bs: usize) {
        let mut g = self.inner.lock();
        g.block_size = bs;               // rejected: may break the invariant
    }
}
```

No concurrency logic is needed to write this proof.
The invariant is attached to the *content type* of the lock;
anyone who locks may assume it, and any write through the guard must preserve it.
Because the reasoning never speaks about *when* other threads run, it is valid under
arbitrary preemption — given that there are no data races, which is what "no UB" provides,
and given a few statements about the lock that the verifier takes on trust: that the
guard grants exclusive access, and that `lock` and the guard's `deref` hand back the
`Table` that is there and do not manufacture another
([what is trusted](../design/concurrency.md#summary-of-what-is-trusted-here)).

The same discipline exposes a classic kernel bug pattern for free:

```rust
pub fn toctou_bad(&self, v: &[u8]) -> u8 {
    let n = { let g = self.inner.lock(); g.block_size };   // read, then unlock
    let g = self.inner.lock();                             // lock again
    if n < v.len() { v[g.block_size] } else { 0 }          // rejected
}
```

The check was made on a value read in an earlier critical section.
The verifier knows nothing connects it to the value read in the second one,
and rejects the access. The code could indeed panic under a race.

## J6 Context — facts that no value carries

```rust
// kernel/core/src/device/misc/hwrng.rs
let major = super::MISC_MAJOR.get().unwrap().get();

// kernel/core/src/fs/fs_impls/procfs/thread_self.rs
let tid = current_thread!().as_posix_thread().unwrap().tid();

// kernel/core/src/process/posix_thread/thread_local.rs
pub fn borrow_fs(&self) -> Ref<'_, Arc<ThreadFsInfo>> {
    Ref::map(self.fs.borrow(), |fs| fs.as_ref().unwrap())
}
```

* `MISC_MAJOR` is a `Once` that an init function set long before any device file could be opened.
* The code runs in a system call, so the current thread is a POSIX thread.
* The `RefCell` is thread-local and not already mutably borrowed;
  the `Option` inside is `Some` until the thread exits.

None of these facts is a property of an argument, a return value, or a field that the
function could mention in a contract.
They are properties of *when* and *where* the code runs.
Threading them through signatures by hand — every function from the system-call entry
down to `hwrng` would need "requires `MISC_MAJOR` initialised" — is exactly the kind of
annotation burden that makes verification projects stall.

One in five panic sites is of this kind.
Our answer is to treat such facts as **effects** and to *infer* them over the call graph,
the same way "this function may panic" or "this function may sleep" is inferred
([Ghost context](../design/ghost-context.md)).
Where the kernel already passes a context object — every system call handler receives
`ctx: &Context` with a `posix_thread` field — using it is simpler still, and is plain Rust.

OSTD's sleep-in-atomic check belongs here too:

```rust
// ostd/src/task/atomic_mode.rs (simplified)
pub fn might_sleep() {
    if preempt_count != 0 || !is_local_irq_enabled { panic!("This function might break atomic mode ...") }
}
```

Every blocking primitive calls it. Whether it fires depends on whether a spin-lock guard
is alive somewhere up the stack: a context fact *par excellence*.

## J7 Structure — facts about the object graph

```rust
// kernel/core/src/process/posix_thread/posix_thread_ext.rs
impl AsPosixThread for Thread {
    fn as_posix_thread(&self) -> Option<&PosixThread> {
        self.data().downcast_ref::<PosixThread>()
    }
}
// ... used as `thread.as_posix_thread().unwrap()` throughout the kernel

// kernel/core/src/fs/vfs/path/dentry.rs
fn this(&self) -> Arc<Self> { self.this.upgrade().unwrap() }

// kernel/core/src/fs/fs_impls/devpts/slave.rs
self.fs.upgrade().unwrap()
```

* The threads stored in the PID table, in a process's task list, in a tracer's tracee map
  are all POSIX threads — but their static type is `Arc<Thread>` with a `dyn Any` payload.
* A dentry created by `Arc::new_cyclic` holds a `Weak` to itself. The upgrade succeeds in every method that is
  called through a live `Arc`. It fails during construction, during `drop`, and for a value that was moved out of its
  `Arc`. The developer relies on none of these happening.
* An inode holds a `Weak` back-pointer to its file system,
  and "the file system outlives its inodes' operations".

These are statements about types that were erased and about who keeps whom alive.
One in five panic sites is of this kind, too.
The erasure itself is not a defect. OSTD cannot name the kernel's thread type, the set of
file systems is open, and a `Weak` back-pointer is what keeps two objects from holding each
other alive forever.
We handle these sites with three techniques, listed by how much they change the code
([Catalog](../design/catalog.md#j7-structure)). The first keeps the code and adds trusted signatures.
The second changes the code and adds no trust. It applies only where the caller already
holds the value that the `unwrap` recovers:

1. **Refinement indices on handles.**
   Give `Thread` a ghost index recording its payload kind; then
   `BTreeMap<Tid, Arc<Thread[Posix]>>` states "all entries are POSIX threads" with no
   quantifier, and `as_posix_thread` is specified to return `Some` for such handles.
2. **Types, where the erasure is incidental.** A procfs inode can store a typed pointer to
   `ProcFs` instead of downcasting an `Arc<dyn FileSystem>`. A method whose callers all hold
   the `Arc` can take `self: &Arc<Self>` instead of upgrading a self-`Weak`. A path walk can
   pass the parent it just came through instead of upgrading a back-pointer.
   Such a change removes the panic site. It does not fit where the caller has nothing to pass,
   and the catalog says for each pattern when that is.
3. **Certified idioms.** For a few recurring shapes (the self-`Weak` made by `new_cyclic`),
   a small, separately justified rule with syntactic side conditions.

Where none applies — a back-pointer that really can be dangling under a race —
the honest answer is that the `unwrap` is not justified, and the code should return an error.

## J8 Environment and J9 None

```rust
// kernel/core/src/fs/initramfs.rs
pos += buf[pos..].iter().position(|&b| b == 0).unwrap() + 1;

// kernel/core/src/init.rs
.expect("failed to run the init process")
```

The first relies on the initramfs being well-formed; the second is an intentional
"cannot continue".
A verifier cannot prove either, and it should not.
The design makes such sites *visible* and forces a decision:
validate the input and return an error, or record an explicit, reviewed assumption
about the boot environment ([Trust and the TCB](../design/trust.md)).
In the sample, 4% of the sites were of class J9; the agents judged six of the 165 sites
(3.6%) to be reachable panics or possibly so.

## What the examples tell us

1. The verifier must support **modular contracts and type invariants**, through traits and
   locks, with as much **inference** as possible — the J1–J5 half.
2. It must have a story for **context** and **structure** that does not consist of
   threading ghost arguments through the kernel by hand — the J6–J7 half.
3. It must model **release-build arithmetic** faithfully.
4. It must turn J8 and J9 sites into explicit, reviewable decisions rather than silently
   accepting or rejecting them.
5. It must accept the kernel's Rust as input. Where a proof needs the code to change, the change must be ordinary Rust
   that a maintainer would accept on its own merits.

The next chapter surveys existing tools against these requirements.
