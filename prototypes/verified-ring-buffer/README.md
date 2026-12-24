# A verified crate: `kernel/libs/ring-buffer`

This directory validates the Stoic approach on one small, useful crate. The crate was
fixed and annotated until the verifier reports nothing, and then the result was attacked
from several independent directions to find out what the "nothing" is worth.

## The target

`ring-buffer` is the kernel's lock-free queue between one producer and one consumer. It
is 494 lines. Pipes, pseudo-terminals, the terminal line discipline, Unix stream sockets
and the event-device files all move their bytes through it.

It is representative because it combines, in a small space, the things that make
no-panic proofs of a kernel hard:

* arithmetic on counters that are *meant* to wrap around;
* a mask (`counter & (capacity - 1)`) that only works for powers of two;
* two atomics shared between threads, so that one thread cannot rely on what it read;
* calls into OSTD, the trusted base, each with its own failure conditions;
* `unwrap()` on results that "cannot" fail, for reasons that live in another function;
* a generic parameter through which arbitrary caller code could run;
* a precondition that the callers, elsewhere in the kernel, must establish.

An earlier attempt on this crate stalled (book, Appendix D.1: 98 diagnostics down to 30,
"crate blocked").

## The result

| | Before | After |
|---|---:|---:|
| Verifier diagnostics in the crate | 85 | **0** |
| Functions checked / trusted / ignored | — | **48 / 0 / 0** |
| Verifier diagnostics in the kernel-side extension (`util/ring_buffer.rs`) | 4 (with contracts) | **0** |
| Precondition diagnostics at the kernel's 9 call sites | not stated | **0** at 8; 1 site outside the verifier's reach |
| Kernel unit tests of the crate | 3 exist | **5 pass** (two new) |
| Kernel unit tests of `aster-core` | not run | **184 pass** |
| Regression test cases completed before the run stops | 208 | **208** (1,752 checks passed, 0 failed, same as before; neither kernel runs the suite to its end, see below) |

The verifier takes 0.45 seconds on the crate.

"Before" means the unmodified crate, checked with no contracts at all. The 85
diagnostics are: 39 calls through the generic `Deref` parameter, 10 `unwrap`s, 5 explicit
panics, 4 slice-range operations, and 27 calls into `core`, `alloc` and OSTD that had no
contract (`results/logs/ring-buffer-unmodified.log`).

## What the verifier found

Getting to zero meant understanding each diagnostic. Seven things came out of it. Items 1,
2, 3 and 6 are ways to make the crate panic. Items 4, 5 and 7 are places where the code
was right but the reason could not be given to the verifier.

1. **`RingBuffer::<()>::new(n)` panics.** For zero-sized items the constructor asks OSTD
   for zero frames, and OSTD returns an error that the constructor unwraps. The verifier
   reported the `unwrap`: the contract of `alloc_segment` requires at least one frame.
   *Fixed:* at least one frame is allocated.

2. **A large capacity panics inside OSTD, at a place OSTD does not document.**
   `alloc_segment` computes a `Layout` and unwraps it. The crate's own check
   (`checked_mul`) lets through a size between `isize::MAX` rounded down to a page and
   `usize::MAX`. Writing the contract of `alloc_segment` exposed the condition.
   *Fixed:* the crate checks against a new constant `MAX_NBYTES`.

3. **`commit_write(&self)` allowed two threads to break the queue.** The method took a
   shared reference, checked the free space, then advanced the tail. Two threads holding
   `&Producer` could both pass the check and advance the tail past the head by more than
   the capacity. After that, `push_slice` panics: with `tail - head > capacity`, the
   "free length" wraps to a huge number, an oversized push is let through, the write
   runs past the end of the segment, and the error is unwrapped.
   The verifier reported that `unwrap`, because nothing bounded `free_len()`;
   asking how the bound could fail led here. The reproducer sets the counters to the
   state the race produces; it does not run the race.
   *Fixed:* `commit_write` takes `&mut self`, like every other method that writes.

4. **`offset + nitems > capacity`** needs a bound that is far away. The sum cannot wrap
   with real values, so this is not a bug, but showing it needs a bound on `nitems`.
   *Rewritten* as `nitems > capacity - offset`, which is the same test and needs only
   `offset < capacity`.

5. **The invariant `tail - head <= capacity` is out of the verifier's reach.** It relates
   two atomics that different threads write. The verifier treats every load of an atomic
   as an arbitrary number, a deliberately cautious model in which the invariant cannot be
   expressed. So instead of proving the invariant, the
   code no longer depends on it: `len()` clamps its result to the capacity. With that
   one `min`, **every function is free of panics for arbitrary values of the two
   counters**, and the proof needs no concurrency reasoning at all.

6. **`commit_read`, `commit_write` and `skip` panic by design** when the caller passes a
   count that is too large (`assert!`, in four implementations). In a kernel that must not panic, a caller's
   mistake should not take the system down. *Changed* to `debug_assert!` plus a clamp:
   debug builds still catch the mistake, release builds advance by what is available.
   This is a behaviour change; see "Decisions for the maintainers".

7. **The producer and the consumer reached the buffer through `R: Deref`.** The bound
   accepts any type implementing `Deref`, including one whose `deref` panics or returns a
   different buffer on every call. This was not a bug: the handles' fields are private,
   so code outside the crate cannot build a handle over another type. But the verifier
   checks a generic function for every type the bound allows, and the 39 `Deref::deref`
   diagnostics are it saying that it cannot know what this call does. *Changed:* a sealed
   trait, `RingBufferRef`, implemented only for `Arc<RingBuffer<T>>` and
   `&mut RingBuffer<T>`, states in the types what was true by construction.

The four panics are reproduced on a host, against the unmodified source
(`host-model/original`, four tests, all pass; output in `results/tests/host-tests.txt`).

## What changed in the code

`patches/ring-buffer.patch` (161 lines added, 71 removed in `lib.rs`; 45 lines of new
tests) and `patches/aster-core.patch` (the extension and three caller annotations). The
final files are in `tree/`.

Of the lines added to `lib.rs`, 30 are annotations for the verifier: 12 attributes
(6 function signatures, 2 field types, the struct's ghost parameter and its invariant,
one definition block, one request for the axiom) and the wiring of the contract crates.
With the verifier's `cfg` off they vanish; the compiled code is identical with and
without them (`results/same-program/`).

## What is trusted

Everything the proof assumes is in **`LEDGER.md`**: one axiom about `&`, twelve groups of
contracts for `core` and `alloc`, eight for OSTD, and nine assumptions. Thirty of the contract
attributes are *needed*: removing any one makes the proof fail. Two contracts that the
proof did not use were deleted.

## Is the proof worth anything?

A verifier that reports nothing may be right, or the contracts may be wrong, or the
annotations may have switched the checking off. Each of these was tested.

| Question | Check | Result |
|---|---|---|
| Are the contracts for `core` true? | `contract-tests/`: the axiom and the arithmetic contracts (`is_power_of_two`, `div_ceil`, `checked_mul`, `min`, `max`) against the real functions, 8,201 values per argument. The contracts for atomics, `Arc` and OSTD rest on reading the sources | all hold |
| Does the proof use the contracts, or pass regardless? | `scripts/contract_deps.py`: remove one attribute of `rb-specs` at a time (46 attributes; `flux-core` is not covered) | 30 make the proof fail; 12 cannot be removed alone; 4 make no difference (2 are preconditions the compiler enforces for literal orderings, 2 serve the extension only). Removing the conditional claim on `Arc::clone` by hand also makes the proof fail (`results/logs/ablate-no-panic-if.log`) |
| Does the verifier notice broken code? | `scripts/mutants.py`: 60 mechanical mutations of the code | 49 compile; 25 reported, 24 accepted |
| Is it right about those? | `scripts/fuzz_mutants.py`: run each mutant under about 5 million random steps on a host model, counting only panics raised by the crate or the model | see below |
| Does it notice broken annotations? | 31 mutations of annotations | 26 reported; 5 accepted (see below) |
| Is the checked program the compiled program? | `scripts/same_program.sh`: compare the compiler's intermediate code (MIR, names normalised) with and without the verifier's `cfg` | 51 bodies, 0 differ; a deliberately `cfg`-dependent body is detected (`results/same-program-negative-control/`) |
| What does the code do that the verifier does not check? | `scripts/mir_audit.py` | 0 drops, 0 indirect calls, 0 compiler-inserted checks in function bodies. The explicit ones (two `assert!`s in `new`, ten `unwrap`s, four slice ranges) are what the verifier proves |
| Does the final code panic when run? | `host-model/harness`: three randomised tests (2.4, 2.4 and 0.48 million steps) with the counters set to arbitrary values, and one test of the constructor | no panic (`results/tests/host-tests.txt`) |
| Does it still work? | kernel unit tests; a randomised comparison with a model queue (1.8 million steps); the regression suite, 9 runs against 7 of the baseline | unit tests and model test pass; the regression suite stops at the same test case with and without the change, and 8 of the 9 runs are identical to the baseline up to there |
| Do the callers keep their side? | the verifier on all of `aster-core` | `results/callers.md` |
| Would an outsider agree? | `audit/REPORT.md`: independent review by a second AI system (OpenAI Codex), instructed to refute | no panic found; two contracts too strong (one fixed, one fixed in part: ledger O7); two gaps (now A6, A7 in the ledger) |
| Is this report accurate? | `audit/FACTCHECK.md`: the same system compared every number here with the result files | 16 errors in the text, all corrected; two of them changed results (regression suite, mutant classification) |

### Verifier against execution

For the 49 code mutants that compile:

| | Panics when run | No panic found |
|---|---:|---:|
| Reported by the verifier | 23 | 2 |
| Accepted by the verifier | **0** | 24 |

No mutant found to panic was accepted. "Panics" means a panic raised by the crate or by
the model of OSTD: the tests are built with `--cfg panics_only` and assert nothing
themselves. The two false alarms are `write_slice(1, ..)` and `read_slice(1, ..)` in place
of offset 0 for the second half of a wrapped transfer. They return wrong data but stay
inside the buffer for items of at least one byte; the verifier is right that the stated
invariant does not cover zero-sized items.

The 24 accepted mutants are of three kinds. Thirteen change what the queue *does* without
making it panic (a wrong offset that stays in bounds, a condition that drops data); the
functional test of the queue notices all thirteen. Four remove a clamp, which matters only
for a caller's wrong count. Seven change nothing in a release build (conditions of
`debug_assert!`s, an equivalent branch, an assertion implied by the precondition).

Two earlier versions of this table were wrong, and the corrections are instructive. The
first counted a failed assertion *of the test* as a panic of the crate, for six mutants.
After that was fixed, one of the six showed no panic, because the test tried no slice
length between the capacity plus one and twice the capacity. With such lengths it panics.
The verifier had been right about all six.

The five accepted annotation mutants are: a *stronger* precondition (sound, merely
stricter), two signatures that only export a fact nobody else in the crate uses, and two
**stronger, false versions of the axiom**. The last two matter: the verifier cannot check
an axiom. The contract test is what stands between a wrong axiom and a wrong proof.

Full tables: `results/mutants.md`, `results/contract-deps.md`.

### The regression runs

The regression suite boots the kernel in a virtual machine and runs test programs, each
with several test cases. **No run completes the suite, with or without the change.** Every
run ends inside the test case `test_non_canonical_rip_to_sigsegv`, where the virtual
machine exits, and the runner therefore reports failure for the baseline as well. What
can be compared is everything before that point.

Seven runs of the unmodified kernel and eight runs of the modified one each complete the
same 208 test cases, with 1,752 passed checks and no failed one; the lists of per-case
summaries are identical. The very first run of the modified kernel, on an earlier
revision of the change, completed 205 test cases with no failure reported: its output
stops three cases earlier. That did not recur in eight further runs, two of them on the
final sources. We record it instead of dropping it (`results/tests/regression-runs.txt`;
the fifth column there counts printed lines, 1,843, which include the unfinished case and
lines printed twice around `fork`).

## A defect in the verifier

Checking which contracts the proof needs turned up a soundness defect in Flux itself: for
code compiled with `panic = "abort"`, as the kernel is, its panic inference ignored
built-in checks (division by zero, bounds) inside library functions for which no contract
says "does not panic". The fix replaces one arm of a `match` (`flux-assert-fix.patch`);
details in `LEDGER.md`, section 6. The crate's proof, the mutant run and the contract
dependency run were made with the fix. The logs named "unpatched" and the negative control
of `results/callers.md` were made without it, on purpose or because they predate it.
`results/recheck/` has the earlier scheduler and IPC proofs run again with the fix.

## Decisions for the maintainers

The proof needed changes to behaviour and to the public interface. They are proposals.

| Change | Why | Alternative |
|---|---|---|
| `commit_read`, `commit_write`, `skip`: `assert!` → `debug_assert!` + clamp | a caller's wrong count no longer panics in release builds | keep `assert!` and give the methods a precondition that every caller must prove |
| `commit_write(&self)` → `commit_write(&mut self)` | closes the two-thread over-commit | reserve the space atomically inside the method (compare-and-swap) |
| `R: Deref<Target = RingBuffer<T>>` → sealed `R: RingBufferRef<T>` | arbitrary `deref` code can panic | a contract on `Deref` saying "does not panic", which every user must then satisfy |
| `new`: zero-sized items allowed; sizes above the new `MAX_NBYTES` rejected by the crate's own assertion | the zero-size panic is gone; the large-size panic moves from OSTD into `new`, where the precondition covers it | reject zero-sized items with a compile-time check |
| `new` has a precondition (power of two, size limit); it still panics if violated | callers prove it, statically | a fallible `try_new` |
| `len()` clamps to the capacity | makes the proof independent of the cross-thread invariant | a design in which one atomic holds both counters |
| new `RingBuffer::offset_of`, `Producer::ring_buffer` | the masking axiom is used in one place; the extension needs one reference for all its steps | — |

## What remains open

* The allocators' own code and the destruction of the buffer are assumed, not checked
  (ledger, A6 and A7).
* One call site (`evdev`'s `open`) is outside the verifier's reach because of a crash in
  Flux; its argument is a constant, valid by inspection.
* The trait-level contract for `VmIo` says "does not panic" for every implementation and
  was read off one (ledger, O7).
* The proof is about release builds, 64-bit addresses and 4096-byte pages.
* The regression suite does not run to its end on the test machine, for the unmodified
  kernel either. The comparison covers the 208 test cases before that point.
* The verifier checked the crate *as source*. The binary-level audit of the book (which
  looks for panic paths in the compiled kernel) was not repeated for this crate.

## Layout

| Path | Content |
|---|---|
| `LEDGER.md` | everything the proof assumes |
| `patches/`, `tree/` | the changes, and the final files |
| `specs/rb-specs/` | the new contracts (266 lines); `specs/flux-core/` is Flux's library with one edit |
| `flux-assert-fix.patch` | the fix to Flux |
| `contract-tests/` | host tests of the `core` contracts and of the axiom |
| `host-model/` | the crate on a host with a mock of OSTD: randomised tests, and reproducers against the original source |
| `scripts/` | mutants, contract dependencies, same-program check, audit of the intermediate code, report generator, verifier runner |
| `results/` | outputs of all of the above; `results/tests/` has the kernel test runs; `results/logs/` the verifier logs |
| `probes/` | the scratch crate used to check the kernel-side extension in isolation, with three probe functions for the verifier defect at its end (logs: `results/logs/extension-probe*.log`) |
| `audit/` | the independent review (`REPORT.md`), its brief, and its model checker; it reviewed a revision before the last two fixes it asked for. `FACTCHECK.md` is the later check of this report against the result files |

## Reproducing

The scripts take the paths of a kernel tree and of a runner as arguments. The paths
inside `scripts/fluxrun.sh`, `scripts/rbflux.sh` and `specs/rb-specs/Cargo.toml` are those
of the machine the experiments ran on.

```sh
# The proof (0.45 s after the first build)
scripts/rbflux.sh /tmp/rb.log && grep summary /tmp/rb.log

# Contract tests
rustc --edition=2021 -O contract-tests/core_contracts.rs -o /tmp/ct && /tmp/ct

# Randomised tests of the final code, and reproducers against the original
cd host-model && RUSTFLAGS="--cfg ktest" cargo +nightly-2026-11-23 test --release --lib

# Mutants, their execution, contract dependencies, tables
scripts/mutants.py <tree> scripts/rbflux.sh <out-dir>
scripts/fuzz_mutants.py <out-dir>/mutants.json <tree>/kernel/libs/ring-buffer/src/lib.rs host-model <out.json>
scripts/contract_deps.py specs/rb-specs/src/lib.rs scripts/rbflux.sh <out-dir>
scripts/report.py

# Same-program check and audit of the intermediate code
scripts/same_program.sh <tree> "$PWD/results/same-program"
scripts/mir_audit.py results/same-program/plain.mir
```
