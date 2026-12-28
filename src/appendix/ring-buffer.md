# I. Case Study: A Verified Crate

The earlier experiments each tested one part of the design. This one takes a single small
crate through the whole of it: make the verifier report nothing, write down everything
that was assumed, and then try hard to show that the result is wrong.

The crate is `kernel/libs/ring-buffer`. Everything described here is in
`prototypes/verified-ring-buffer/`; its `README.md` is the full report.

## Why this crate

`ring-buffer` is the kernel's lock-free queue between one producer and one consumer. It
is 494 lines long, and a good part of the kernel's I/O passes through it: pipes,
pseudo-terminals, the terminal line discipline, Unix stream sockets, and event-device
files.

It is small, but it is not easy. In 494 lines it has most of what makes a no-panic proof
of a kernel hard:

* two counters that are *meant* to wrap around;
* a bit mask, `counter & (capacity - 1)`, that is only correct for powers of two;
* two atomics shared between threads, so that a thread cannot rely on a value it has just
  read;
* calls into OSTD, each with its own failure conditions;
* `unwrap()` on results that "cannot" fail, for reasons that live in another function;
* a generic parameter through which code of the caller's choosing runs;
* a precondition that callers elsewhere in the kernel must establish.

An earlier, short attempt on this crate stalled with 30 diagnostics left
([Appendix D.1](verified-modules.md#d1-round-1-four-small-targets)).

## The result

The verifier now checks all 48 functions of the crate, trusts none, skips none, and
reports nothing. It takes 0.45 seconds.

Before any change, and with no knowledge about library functions, it reported 85
problems:

| Reports | What they were |
|---:|---|
| 39 | calls to `deref` on the generic parameter `R` |
| 10 | `unwrap()` |
| 5 | explicit panics (`assert!`) |
| 4 | slice ranges such as `&items[..n]` |
| 27 | calls into `core`, `alloc` and OSTD about which nothing was known |

The 27 of the last row needed *contracts*: statements of what a library function requires
and guarantees ([primer](../background/verification-primer.md)). The other 58 needed
thought. Working through them turned up four ways to make the crate panic, and three
places where the code was right but the reason could not be given to the verifier.

## What the verifier found

Findings 1, 2, 3 and 6 are panics. Findings 4, 5 and 7 are obstacles to the proof.

### 1. A ring buffer of zero-sized items panics

```rust
let nframes = capacity
    .checked_mul(Self::T_SIZE)
    .unwrap()
    .div_ceil(PAGE_SIZE);
let segment = FrameAllocOptions::new()
    .zeroed(false)
    .alloc_segment(nframes)
    .unwrap();
```

For a zero-sized `T`, `nframes` is zero. OSTD refuses to allocate zero frames and returns
an error, which the second `unwrap` turns into a panic. The verifier reported that
`unwrap`, because the contract we wrote for `alloc_segment` says "at least one frame".
The fix is `.max(1)`.

### 2. A large capacity panics inside OSTD, where OSTD's documentation does not say so

`checked_mul` catches a byte size above `usize::MAX`. But `alloc_segment` goes on to build
a `Layout`, and unwraps it; that fails for any size above `isize::MAX` rounded down to a
page. Sizes in between pass the crate's check and panic in OSTD.

We found this while writing the contract for `alloc_segment`: to state when it does not
panic, one has to read it. The crate now has a constant, `MAX_NBYTES`, and checks against
it.

### 3. Two threads could break the queue through `commit_write`

`commit_write(&self, len)` is for callers that write into the buffer's memory directly and
then announce how much they wrote. It took a *shared* reference. So two threads holding
`&Producer` could both check the free space, both find enough, and both advance the tail.
The tail is then more than `capacity` ahead of the head.

From that state `push_slice` panics. The free length is computed as
`capacity - (tail - head)`, which wraps to a huge number, so every push "fits". A push of
more items than the buffer holds then writes past the end of the memory segment; OSTD
returns an error, and `push_slice` unwraps it.

The verifier did not point at `commit_write`. It reported that `unwrap` in `push_slice`,
because nothing bounded the free length. Asking "how could this bound fail?" led to the
answer. The fix is `&mut self`, which every other writing method already had.

We did not run the race. The host test puts the two counters into the state the race
produces and shows that `push_slice` then panics.

### 4. `offset + nitems > capacity` needs a bound that is far away

The sum cannot wrap with the values that occur, so this is not a bug. But proving it needs
a bound on `nitems`. We rewrote the test as `nitems > capacity - offset`. That is the same
test, and it needs only `offset < capacity`, which is known on the spot.

### 5. The queue's invariant is out of the verifier's reach, so the code stopped needing it

The crate relies on `tail - head <= capacity`. This relates two atomics that two different
threads write. The verifier treats each load of an atomic as an arbitrary number. That is
a deliberately cautious model of what one thread knows about a value another thread can
change ([Soundness Under Concurrency](../design/concurrency.md)), and in it the invariant
cannot be expressed.

We did not try to prove the invariant. We changed one line so that panic freedom does not
depend on it:

```rust
pub fn len(&self) -> usize {
    (self.tail() - self.head()).0.min(self.capacity)
}
```

With this `min`, every function of the crate is free of panics **for arbitrary values of
the two counters**. The proof contains no reasoning about threads at all. The invariant
still matters for the queue to return the right data; it no longer matters for the kernel
to stay up.

A property that is hard to prove (an
invariant across threads) is replaced by a cheap run-time clamp that makes the property
unnecessary for *this* claim. We expect this to be tempting, and it has a price. If the invariant is ever broken, the
kernel does not stop. It returns wrong data, and nobody notices. So a clamp needs a rule: the invariant is written down with the reason why we believe it, a `debug_assert!` keeps
checking it in debug builds, and a maintainer accepts what happens in the release build. For `len()`, the `debug_assert!` is still missing.

### 6. Three methods panic on purpose

`commit_read` (which exists twice), `commit_write` and `skip` contained
`assert!(len <= available)`. A wrong count from a caller took the kernel down. They now contain a `debug_assert!` and a clamp:
debug builds still stop at the mistake, release builds advance by what is available. This
changes behaviour, and it is for the maintainers to decide
([below](#what-the-maintainers-would-have-to-accept)).

### 7. The generic parameter was wider than its uses

```rust
pub struct Producer<T, R: Deref<Target = RingBuffer<T>>> { rb: R, .. }
```

The bound accepts any type with a `deref`, including one whose `deref` panics or returns
a different buffer on every call. No code outside the crate could build such a handle:
the fields are private, and the crate itself only ever uses two types for `R`. So this was
not a bug. But the verifier checks a generic function once, for every type its bound
allows, and it cannot know what `deref` does for a type it has not seen. That is what the
39 reports were about. A sealed trait now states in the types what was true by
construction:

```rust
pub trait RingBufferRef<T>: sealed::Sealed {
    fn ring_buffer(&self) -> &RingBuffer<T>;
}
// implemented for Arc<RingBuffer<T>> and &mut RingBuffer<T>, and for nothing else
```

## What the annotations look like

Thirty lines of `lib.rs` are for the verifier: twelve attributes, and the lines that make
the contract crates visible. All of them disappear in a normal build.

The struct gets a *ghost* number, `cap`, which exists only in the proof. The fields say
how they relate to it:

```rust
#[cfg_attr(flux, flux::refined_by(cap: int))]
#[cfg_attr(flux, flux::invariant(cap > 0))]
pub struct RingBuffer<T> {
    #[cfg_attr(flux, flux::field(Segment<()>{n: cap * T::size_of() <= n}))]
    segment: Segment<()>,      // the segment has room for `cap` items
    #[cfg_attr(flux, flux::field(usize[cap]))]
    capacity: usize,           // the field holds exactly `cap`
    ..
}
```

Six functions get a signature. The constructor's says what callers must establish:

```rust
#[cfg_attr(flux, flux::sig(
    fn(capacity: usize{valid_capacity(capacity, T::size_of())}) -> RingBuffer<T>[capacity]
))]
pub fn new(capacity: usize) -> Self
```

`valid_capacity` means "a power of two, and at most `MAX_NBYTES` bytes in total".

No other function needed anything. `push`, `pop`, `push_slice`, `pop_slice` and the rest
are checked from these few facts, with the verifier inferring what holds at each line.

### The one axiom

The verifier knows nothing about bitwise AND. The proof needs one fact about it:

```text
if y >= 0, then 0 <= (x & y) <= y
```

This is stated as an axiom: the verifier assumes it without checking. We confined it to a
single three-line function, `offset_of`, so that no other function can lean on it, and we
tested it separately on a host (all 8-bit values, and 67 million pairs of 64-bit values).

## What is trusted

The file `LEDGER.md` lists everything the proof assumes:

* the axiom above;
* 12 groups of contracts for `core` and `alloc`, for example "`usize::div_ceil(n, d)` does
  not panic if `d > 0`, and returns `(n + d - 1) / d`";
* 8 groups of contracts for OSTD, for example "`VmReader::skip(n)` does not panic if at
  least `n` bytes remain";
* 9 assumptions, such as "allocation does not fail", "the build is a release build", and
  "pages have 4096 bytes".

The proof is exactly as strong as this list. So the list was attacked as well.

## Is the proof worth anything?

A verifier that reports nothing may be right. Or the contracts may be false. Or the
annotations may have quietly switched the checking off. We tested each possibility.

**Are the contracts true?** For the arithmetic functions of `core` (`is_power_of_two`,
`div_ceil`, `checked_mul`, `min`, `max`) and for the axiom, a host program compares the
contract with the real function on 8,201 values per argument. All hold. The other
contracts, for atomics, `Arc`, and OSTD, cite the source lines they were read from, and an
independent reviewer read them again (below).

**Does the proof really depend on them?** We removed the attributes of our contract file
one at a time and ran the verifier again. A first pass found two contracts that the proof
did not use, and we deleted them. Of the 46 attributes that are left, 30 make the proof
fail when removed. Twelve cannot be removed alone, because other contracts refer to them.
Four make no difference: two preconditions on atomic orderings, which the compiler
already enforces for the orderings written in this crate, and two contracts that only the
kernel-side extension uses. The test covers our own contract file. It does not cover the
contracts that come with Flux.

**Does the verifier notice broken code?** A script made 60 small mechanical changes to the
code, one at a time: `<` to `<=`, `+` to `-`, a constant off by one, a call removed. Of
the 49 that still compile, the verifier reported 25 and accepted 24.

**Was it right?** We then *ran* each of the 49 on a host, against a stand-in for OSTD,
under about five million random steps, looking for a panic. Only a panic raised by the
crate or by the stand-in counts; the test itself asserts nothing in this mode.

| | Panics when run | No panic found |
|---|---:|---:|
| Reported by the verifier | 23 | 2 |
| Accepted by the verifier | **0** | 24 |

No change that was found to panic was accepted. The two false alarms are the same change
in `push_slice` and in `pop_slice`: the second half of a wrapped transfer starts at byte 1
instead of byte 0. That returns wrong data but stays inside the buffer for items of at
least one byte. For zero-sized items the invariant we stated does not cover it, and that
is what the verifier reports.

With 23 of 23 panicking changes reported, the rate at which the verifier misses one is below about 14% (at 95% confidence), for this crate and these kinds of changes.

For none of the 24 accepted changes did the run find a panic. They are of three kinds. Thirteen make the queue
do the wrong thing: an offset that is wrong but in bounds, a condition that drops data. A
test of the queue's behaviour notices all thirteen. Four remove a clamp, which matters
only when a caller passes a wrong count. Seven change nothing in a release build, for
example the condition of a `debug_assert!`. This is the limit of the property being
proved, and it is worth seeing in numbers. **Panic freedom is not correctness.**

A random test can miss a panic. An earlier version of ours did: it tried no slice length
between the capacity plus one and twice the capacity, and so it found no panic for one
mutant that the verifier had reported. The verifier was right, and the test was widened.

**Does it notice broken annotations?** Of 31 changes to annotations, 26 were reported.
Three of the five accepted ones are harmless (a stricter precondition; two signatures
that state a fact nobody uses). The other two replace the axiom by a *stronger, false*
one, and the verifier accepts them. It has to: it does not check axioms. This is why the
axiom is tested separately, and why the design counts axioms in the trust ledger.

**Do the annotations change the program?** We compared the compiler's intermediate
code (MIR) for every function with and without the verifier's configuration: 51 bodies,
none differ. A body made to depend on the configuration on purpose is detected. This is a
first implementation of rule [R-Same](../design/hardening.md) for one crate. It compares
MIR after normalising names, not machine code. Both sides were built with the verifier's compiler. The kernel is built with a different one, so this check does not relate the proof to the image.

**Does the final code panic when run?** Three randomised tests of 2.4 million, 2.4 million
and 0.5 million steps, with the counters set to arbitrary values, and one test of the
constructor over every valid capacity for several item types. No panic. Reproducers run against the *original*
source show findings 1, 2, 3 and 6.

**Does it still work?** The crate's unit tests pass in the kernel (five, two of them new),
and so do the 184 unit tests of the core kernel. A fifth test on the host compares the
queue with a simple model over 1.8 million random steps.

The regression suite needs a careful sentence. It does not run to its end,
with or without the change. It stops in a test that returns to an address that is not canonical, which resets the kernel. This is a bug of the kernel, the one that the
[kernel-scale experiment](../experiment/proof.md) met again later. The test programs came from a newer tree than the kernel, which does not have the fix yet. Up to that point, the modified and the unmodified kernel
behave identically. Seven runs of the unmodified kernel and eight runs of the modified
one each complete the same 208 test cases, with 1,752 checks passed and none failed. One
further run of the modified kernel, the first, on an earlier revision, stopped three test
cases earlier without reporting a failure. It did not recur, and the report records it.

**Would an outsider agree?** A second AI system (OpenAI Codex, not the system that
wrote the proof) was given the crate, the contracts and the instruction to refute the claim. It
found no panic. It found two contracts that promised too much: one about `Arc::clone`
(false for custom allocators) and one about a trait method of OSTD (stated for every
implementation, checked for one). The first was made conditional. The second was narrowed
in what it promises about the result; its promise "does not panic" still covers every
implementation and is listed as open. And it named two gaps that the proof does not close;
they are now assumptions A6 and A7 of the ledger and are described
[below](#what-remains-open).

The same system then checked this chapter against the result files. It found sixteen
errors in the text, among them the two corrections above about the regression suite and
about what the random test had counted as a panic.

## The callers

The constructor's precondition is a debt that the rest of the kernel owes. There are nine
call sites, direct and indirect. We ran the verifier on the whole core kernel with the new
crate. That run is far from clean elsewhere, but it reports **no** precondition problem at
eight of the nine sites. Three functions that pass a capacity through needed a signature
each.

To be sure the verifier was looking, we changed the four capacity constants to values that
are not powers of two. It reported exactly the five call sites that use them, and nothing
else changed.

The ninth site, in the event-device driver, lies in a function that the whole-kernel run
excludes, because Flux fails on it with an internal error
([Appendix B](flux-trial.md)). Its argument is the constant 64.

The kernel extends the ring buffer with reads from and writes to user space
(`kernel/core/src/util/ring_buffer.rs`). That code produced four reports once the contracts were in place. It
computed an offset from one reference to the buffer and fetched the memory through
another, and the verifier could not know the two were the same buffer. Restructuring it to
take everything from one reference (20 lines) brought it to zero.

## A defect in the verifier

The step "remove each contract and see whether the proof fails" had a surprise. Removing
the claim "`div_ceil` does not panic" changed nothing, although `div_ceil` divides.

The cause is in Flux. When nothing says that a library function does not panic, Flux
decides the question by walking the function's compiled body. That walk skipped a built-in
check, such as the check for division by zero or for an index out of bounds, when the
check was marked as unable to *unwind*. The kernel is compiled to abort on panic, and then
every check is marked that way. So for the kernel, and for any other program built to
abort, Flux ignored every built-in check inside library functions. A call to
`i64::rem_euclid(n, d)` with an unconstrained `d` was accepted.

The fix replaces one case of one `match` (`flux-assert-fix.patch`). With it, the ring-buffer proof still goes
through and all results above are unchanged, except that the `div_ceil` claim is now
needed, as it should be.

For the rest of the kernel the fix has a visible effect, described in
[Findings](findings.md#g14-verifier-built-in-checks-in-library-bodies-were-ignored).

This defect was not found by the 41 probes that we had written to break the verifier
([Soundness Hardening](../design/hardening.md)). Those ran on a host, where panics unwind.
It was found by a routine step of the method: asking, for each trusted statement, whether
the proof needs it.

## What the maintainers would have to accept

The proof required changes to behaviour and to the public interface. They are proposals,
and each has an alternative.

| Change | Reason | Alternative |
|---|---|---|
| `commit_read`, `commit_write`, `skip`: `assert!` becomes `debug_assert!` plus a clamp | a wrong count no longer panics in release builds | keep the `assert!` and give the methods a precondition that every caller proves |
| `commit_write` takes `&mut self` | closes finding 3 | reserve the space atomically inside the method (compare-and-swap) |
| `R: Deref` becomes the sealed `R: RingBufferRef<T>` | finding 7 | a contract "does not panic" on `Deref`, to be met by every user |
| `new` accepts zero-sized items, and rejects sizes above the new `MAX_NBYTES` itself instead of letting OSTD panic | findings 1 and 2 | reject zero-sized items at compile time |
| `new` has a precondition, and still panics if it is violated | callers prove it statically | a fallible `try_new` |
| `len()` clamps to the capacity | finding 5 | keep both counters in one atomic |
| new functions `offset_of` and `Producer::ring_buffer` | the axiom has one user; the extension needs one reference | — |

## What remains open

* **The allocators.** "Allocation does not fail" says what `alloc_segment` and `Arc::new`
  *return*. It does not say that the frame allocator and the heap allocator are free of
  panics in their own code, which has `unwrap`s of its own. They are separate
  verification targets.
* **Destruction.** The crate has no destructor, and its compiled functions drop nothing.
  But dropping the buffer releases frames and, after `split`, an `Arc`. That code is in
  OSTD and `alloc`, and the verifier does not check drops at all
  ([R-Drop](../design/hardening.md)).
* **One call site** is outside the verifier's reach.
* **The trait-level contract** for OSTD's `VmIo` says "does not panic" for every
  implementation and was read off one.
* **The geometry.** The proof is for 64-bit addresses and 4096-byte pages.
* **Release builds only.** The four `debug_assert!`s are not covered.
* **The binary.** The audit of the compiled image
  ([Appendix F](binary-audit.md)) was not repeated for this crate.

## What this says about the approach

* **It works end to end on real code.** Of 49 mutants, the verifier accepted none that was
  found to panic, and raised two false alarms.
* **The effort went into decisions, not into annotations.** Thirty lines of annotation;
  seven findings, each of which needed a judgement about what the code should do.
* **Writing contracts for callees finds bugs.** Reading `alloc_segment` closely enough to
  state when it does not panic found two of the four panics.
* **Avoiding a hard proof beats doing it.** The clamp in `len()` removed the need for any
  reasoning about concurrency.
* **Checking the trusted statements pays.** It found two contracts that were too strong,
  and a soundness defect in the verifier.
* **Checking the write-up pays too.** A second reader with access to the result files
  found that we had overstated two results.
* **Panic freedom is a narrow property.** Thirteen of the injected bugs corrupt the queue
  without panicking, and are not its business.
