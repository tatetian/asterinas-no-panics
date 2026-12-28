# C. The Pattern Suite: Flux vs. Verus

## Purpose

Before committing to a verifier we wanted to know, pattern by pattern, what proving
panic freedom of *kernel-style* code costs in each of the two serious candidates.
The suite is also a regression benchmark for verifier upgrades and a set of worked
examples for agents.

## Construction

`prototypes/patterns/models/` contains twenty self-contained Rust files, P01–P20.
Each was distilled from a specific site in the kernel or OSTD (the README lists the source
references) and contains:

* a **good** module: the idiom as the kernel uses it, which cannot panic for the reason the
  kernel relies on;
* **bad** variants: the same code with the justifying fact removed (an off-by-one, a missing
  check, a wrong order of operations), 41 in total;
* tests: 61 in total, of which 41 are `should_panic` witnesses showing that each bad variant
  really panics. All pass in debug and release mode.

OSTD and kernel types are replaced by small stand-ins with the same interface shape
(a spin-lock guard with `Deref`, a `VmReader` with a remaining length, a thread handle
with a `dyn Any` payload), so that each file compiles alone. Some stand-ins are types of `std`: `Mutex`, `OnceLock` and
`thread_local!`. The kernel does not use these, so "the library has no contract for `Mutex`" is a statement about the
model. For the locks of OSTD the project has to write the contracts itself, with either tool.

The suite has five patterns about context and two about structure, while the census finds the two equally
frequent. Counts over the suite are therefore not estimates for the kernel.

The task given to the prover agents: make the verifier accept the good module and reject
every bad variant, changing as little as possible, never trusting a kernel-side function
merely to obtain a green result, and reporting every trusted item.

## Results

{{#include generated/pattern-table.md}}

"annot." counts lines of verifier attributes and extern specifications; "Rust Δ" counts
executable lines added plus removed relative to the model; "trusted" counts bodies the
verifier was told to trust in the good variant.

**The rows P05–P11 of this table do not compare the tools fairly.** In these seven patterns the Flux agent replaced the
kernel's idiom by different code and reported the result in the main table. The Verus agent kept the
original in the main table, where it is not verified, and put its own replacements into separate files
(`verus/encodings/`). All of these verify, too. The summary below repeats the counts of the two reports. The
section after it counts both tools by the same rule.

| Summary, as reported by the two agents | Flux | Verus |
|---|:--:|:--:|
| Good variants verified without newly trusted function bodies (library contracts are assumed throughout) | 11 | 8 |
| — as is (no change of any kind) | 1 | 0 |
| — with annotations only | 1 | 1 |
| — with code changes | 9 | 7 |
| Verified with trusted adapters / library assumptions | 7 | 3 |
| Not verified | 2 | 9 |
| Bad variants rejected | 41 / 41 | 41 / 41 |
| — rejected by a failed proof obligation | 35 | 23 |
| — rejected for other reasons (shared dependency fails, front end refuses the code) | 6 | 18 |

### The same rule for both tools

| Rule | Flux | Verus |
|---|---|---|
| The idiom is kept | P01–P04, P12–P18: 11 patterns (2 with trusted bodies) | the same 11 patterns (3 with trusted contracts) |
| The idiom may be replaced | 18 patterns | 18 patterns |

| Replaced pattern | Flux | Verus (file in `verus/encodings/`) |
|---|---|---|
| P05 lifecycle `Option` | the value is owned and consumed at exit | permission cell |
| P06 `dyn Any` | typed field | `enum` instead of `Any` |
| P07 `Weak` | `&Arc<Self>` receiver, 1 trusted body | live owner as witness, 3 trusted bodies; covers a pointer to a parent, not a pointer to itself |
| P08 once-initialised global | trusted initialisation at each use | lock with an invariant |
| P09 current thread | context passed as an argument | permission for the context |
| P10 `RefCell` | `&mut` and `get_mut` | permission cell; without the original callback |
| P11 locked collection | trusted lock and trusted resize | lock with an invariant, released explicitly |

One of the eleven is close to the border: in P16 the Flux version replaces `position(..).unwrap()` by a loop that
returns `None`. P20 has a version with an explicit context that verifies in both tools, and we count it in neither.

On the eleven common patterns, Flux needed 81 lines of annotation and changed 218 executable lines.
Verus needed 199 and changed 85. Different scripts counted the two columns, one counting attributes and the other
specification and ghost lines, so small differences mean nothing.

Verus ran in its default mode, in which a function may unwind. Flux ran in its no-panic mode. The Flux
column therefore claims more.

### What the bad variants show

"41 of 41 rejected" is weaker evidence than it looks. In P05, P07–P11 and P20 the bad variants still use the
original idiom, and Flux reports the same kind of error for them as for the original good variant: it has no contract for
`RefCell::borrow` or `Weak::upgrade`. A checker that rejects every unknown call would pass this test. The bad variants of the
eleven patterns about values are the ones that show discrimination, because there one encoding accepts the good variant and
rejects the bad one.

A test we added later shows the other side. In the verified P11 file, the trusted function that grows the
collection has the postcondition "the index is in range", which is the fact the pattern is about. We put the bug of the
bad variant into this function. Flux accepted the file, and the program panicked
(`flux/book-examples/p11_trusted_mutant.rs`). Bad variants should be made from the *verified* program, as in the
[ring-buffer study](ring-buffer.md).

## Observations

### What Flux handled well

* **J1–J4 value facts**: guarded indices, range-restricted newtypes, non-zero divisors,
  caller preconditions, exhaustive matches on ranges. Annotation cost is a handful of lines.
  Loop invariants were inferred.
* **Wrapping arithmetic**: under lazy overflow, the `wrapped guard` negatives (an index
  computed with an addition that can wrap) were rejected, and the good variants needed no
  overflow proofs.
* **Contracts through trait objects** (P15): a `no_panic` contract on the trait method,
  both implementations checked.
* **Strong updates through `&mut`** (P12): a reader with a remaining-length index that
  decreases on `skip`.

### Where Flux needed code changes

For the complete list of Flux limits and their current status, see
[Flux: Known Issues and Wish List](flux-issues.md#wished-for-features). This section
records their effect on the measured pattern suite.

Most of the "Rust Δ" in the Flux column has one cause: **a missing library contract**.

* `for` loops over ranges and reversed ranges became `while` loops because
  `Range::next`/`Rev::next` had no usable panic effect.
* `RangeInclusive::contains` became two comparisons.
* Iterator chains (`collect`, `position`, `any`) became explicit loops.
* `u64::pow` with a small exponent became a `match`.
* `raw >> 30` became a division, for lack of a range fact about shifts.

Most of these are entries that the contract library must contain. Two are limits of the logic. That *some*
element of a list satisfies a condition (`position(..).unwrap()` in P16), and that a bound depends on the position in an
array (P03), cannot be said with the refinements used here. Such a fact has to be carried by a type, or the code has
to change. Verus proved P16 with an existential statement. It is the one place in the suite where the richer
logic won.

### Where the original idiom was replaced

P05, P07, P08, P10 and P11 also needed trusted functions. So did P15 (building the trait object) and P16, where the idiom was kept.

| Pattern | Original idiom | What verified | Lesson for the design |
|---|---|---|---|
| P05 lifecycle `Option` | `RefCell<Option<..>>`, `unwrap` while the thread lives | ownership typestate: a `Live` value consumed by `exit(self)` | lifecycle is context (J6) or typestate, not a value invariant |
| P06 `dyn Any` downcast | `downcast_ref::<T>().unwrap()` | typed handle `Arc<ProcFs>`; alternatively an opaque handle with a boolean index and two trusted methods | handle indices (E5) or typed refactoring |
| P07 `Weak::upgrade` | `self.this.upgrade().unwrap()` | `this(self: &Arc<Self>)`; parent passed by its owner | `&Arc<Self>` receivers; owner arguments |
| P08 init-once | `GLOBAL.get().unwrap()` | keep and pass the reference returned by initialisation | a zero-sized "boot token" did **not** verify: it has no connection to the global — hence ghost context |
| P09 task context | `current_thread!().as_posix_thread().unwrap()` | pass `&Context` | the kernel's existing `Context` is the right carrier |
| P10 `RefCell` borrows | `borrow_mut()` under a callback | `&mut` + `get_mut` | a borrow token did not verify; and a leaked `Ref` leaves the flag set, so tokens are not sound by themselves |
| P11 locked collection | `guard.items[id]` after `resize` | bind the guard's dereference once. Only the lookup is proved. The growth step is a trusted function whose postcondition is the bound | guards as places (E4) |

In every one of these, the agent independently arrived at the "types for structure"
answer and reported that proof-only tokens were insufficient or unsound. This is a statement about Flux, which does not
connect a token to the state it describes. In Verus, permissions are connected to the state, and they worked.

### What Flux could not do

* **P19 formatting.** `format!`/`write!` reach `dyn` formatter machinery; a correct
  contract must be conditional on both the `Display` implementations *and* the `Write`
  sink (a formatter may wrap a panicking sink). The agent declined to mark formatting
  unconditionally panic-free. The string-slicing half (`is_char_boundary` ⇒ `&s[..n]`
  is safe) did verify.
* **P20 sleep in atomic mode.** The preemption count is thread-local state changed by
  guard construction and destruction. An explicit counter threaded through the code
  verifies but is not the original program; a borrow-based capability verifies but is
  defeated by `mem::forget`. This is the clearest argument for a ghost-context effect
  with drop-aware tracking.

### Verus

Verus verified 11 of the 20 with the idiom kept, none as is.
The nine others were blocked by constructs for which the bundled library has no
specification or which the tool does not accept in the kernel's form:
`RefCell` (P05, P09, P10), `Any` (P06), `Weak` and cyclic construction (P07),
statics with `OnceLock` (P08), `Mutex` guards from `std` (P11), formatting (P19),
thread-local state and guard `Drop` effects (P20).
These are operational results for the tested release, not impossibility claims. Seven of the nine verify with the
replacements listed above, at the cost of writing the code in that style.

Where both tools succeeded, Verus needed more specification text (it has no inference
for loop invariants) and typically fewer changes to executable code for iterator-style
programs, since its library specifies more of the iterator API.

### A shared soundness observation

Both tools, as the suite ran them, accepted a function that drops a value whose destructor, defined in an
unverified crate, panics. For Flux this is a gap in the no-panic analysis
([Hardening](../design/hardening.md)). For Verus it follows from the default mode, in which functions may
unwind. Its strict mode *rejects* the function. That mode was not usable for the suite, because the bundled library
lacks the corresponding contracts, for instance on `unwrap` and slice indexing.
Either way, "the verifier printed success" and "the program cannot panic" are different
statements, and the difference has to be closed by design.

## Reproduction

```sh
cd no-panic/prototypes/patterns
models/run_tests.sh                 # the 61 runtime tests
(cd flux  && ./run_all.sh && python3 runtime_tests.py && python3 soundness/reproduce.py)
(cd verus && ./run_all.sh)
flux/book-examples/run.sh           # the models of the chapter Motivating Examples
```

Per-pattern discussions, logs, alternative encodings that were tried and failed, and the
exact diffs against the models are in `flux/RESULTS.md` and `verus/RESULTS.md`.
