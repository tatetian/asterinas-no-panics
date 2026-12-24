# C. The Pattern Suite: Flux vs. Verus

## Purpose

Before committing to a verifier we wanted to know, pattern by pattern, what proving
panic freedom of *kernel-style* code costs in each of the two serious candidates.
The suite is also a regression benchmark for verifier upgrades and a set of worked
examples for agents.

## Construction

`prototypes/patterns/models/` contains twenty self-contained Rust files, P01–P20.
Each was distilled from a specific site in `kernel/core/src` (the README lists the source
references) and contains:

* a **good** module: the idiom as the kernel uses it, which cannot panic for the reason the
  kernel relies on;
* **bad** variants: the same code with the justifying fact removed (an off-by-one, a missing
  check, a wrong order of operations), 41 in total;
* tests: 61 in total, of which 41 are `should_panic` witnesses showing that each bad variant
  really panics. All pass in debug and release mode.

OSTD and kernel types are replaced by small stand-ins with the same interface shape
(a spin-lock guard with `Deref`, a `VmReader` with a remaining length, a thread handle
with a `dyn Any` payload), so that each file compiles alone.

The task given to the prover agents: make the verifier accept the good module and reject
every bad variant, changing as little as possible, never trusting a kernel-side function
merely to obtain a green result, and reporting every trusted item.

## Results

{{#include generated/pattern-table.md}}

"annot." counts lines of verifier attributes and extern specifications; "Rust Δ" counts
executable lines added plus removed relative to the model; "trusted" counts bodies the
verifier was told to trust in the good variant.

| Summary | Flux | Verus |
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

Most of the "Rust Δ" in the Flux column has one cause: **a missing library contract**.

* `for` loops over ranges and reversed ranges became `while` loops because
  `Range::next`/`Rev::next` had no usable panic effect.
* `RangeInclusive::contains` became two comparisons.
* Iterator chains (`collect`, `position`, `any`) became explicit loops.
* `u64::pow` with a small exponent became a `match`.
* `raw >> 30` became a division, for lack of a range fact about shifts.

None of these is a limitation of refinement typing. Each is an entry the contract library
must contain. With that library, we expect the J1–J4 rows to drop to annotations only,
as P01 and P04 already do.

### Where Flux needed trusted adapters, and what replaced the original idiom

| Pattern | Original idiom | What verified | Lesson for the design |
|---|---|---|---|
| P05 lifecycle `Option` | `RefCell<Option<..>>`, `unwrap` while the thread lives | ownership typestate: a `Live` value consumed by `exit(self)` | lifecycle is context (J6) or typestate, not a value invariant |
| P06 `dyn Any` downcast | `downcast_ref::<T>().unwrap()` | typed handle `Arc<ProcFs>`; alternatively an opaque handle with a boolean index and two trusted methods | handle indices (E5) or typed refactoring |
| P07 `Weak::upgrade` | `self.this.upgrade().unwrap()` | `this(self: &Arc<Self>)`; parent passed by its owner | `&Arc<Self>` receivers; owner arguments |
| P08 init-once | `GLOBAL.get().unwrap()` | keep and pass the reference returned by initialisation | a zero-sized "boot token" did **not** verify: it has no connection to the global — hence ghost context |
| P09 task context | `current_thread!().as_posix_thread().unwrap()` | pass `&Context` | the kernel's existing `Context` is the right carrier |
| P10 `RefCell` borrows | `borrow_mut()` under a callback | `&mut` + `get_mut` | a borrow token did not verify; and a leaked `Ref` leaves the flag set, so tokens are not sound by themselves |
| P11 locked collection | `guard.items[id]` after `resize` | bind the guard's dereference once; adapter returning a bounded slice | guards as places (E4) |

In every one of these, the agent independently arrived at the "types for structure"
answer and reported that proof-only tokens were insufficient or unsound.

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

Verus verified 11 of the 20, none as is.
The nine it did not verify were blocked by constructs for which the bundled library has no
specification or which the tool does not accept in the kernel's form:
`RefCell` (P05, P09, P10), `Any` (P06), `Weak` and cyclic construction (P07),
statics with `OnceLock` (P08), `Mutex` guards from `std` (P11), formatting (P19),
thread-local state and guard `Drop` effects (P20).
These are operational results for the tested release, not impossibility claims: with
purpose-written trusted wrappers, or with code restructured around Verus's permission
tokens, more would verify — at the cost of writing the kernel in that style.

Where both tools succeeded, Verus needed more specification text (it has no inference
for loop invariants) and typically fewer changes to executable code for iterator-style
programs, since its library specifies more of the iterator API.

### A shared soundness observation

Both tools accepted a function that drops a value whose destructor, defined in an
unverified crate, panics. For Flux this is a gap in the no-panic analysis
([Hardening](../design/hardening.md)). For Verus it follows from defaults: functions may
unwind unless declared otherwise, and unverified code is simply not checked;
the stricter no-unwind discipline exists but the bundled library lacks the corresponding
contracts (for instance on slice indexing).
Either way, "the verifier printed success" and "the program cannot panic" are different
statements, and the difference has to be closed by design.

## Reproduction

```sh
cd no-panic/prototypes/patterns
models/run_tests.sh                 # the 61 runtime tests
(cd flux  && ./run_all.sh && python3 runtime_tests.py && python3 soundness/reproduce.py)
(cd verus && ./run_all.sh)
```

Per-pattern discussions, logs, alternative encodings that were tried and failed, and the
exact diffs against the models are in `flux/RESULTS.md` and `verus/RESULTS.md`.
