# Trust ledger of the ring-buffer proof

The verifier checked all 48 function bodies of the crate and reports nothing. Everything
listed below was *assumed* instead of checked. The claim "no function of `ring-buffer`
panics" is exactly as strong as this list.

Each entry says what is assumed, where it is written down, which source it was read from,
and what checked it apart from the person who wrote it.

* "tested" means `contract-tests/core_contracts.rs`, a host program that compares the
  contract with the real function on 8,201 values per argument. The program restates each
  contract in Rust; it does not read the Flux declarations;
* "audited" means the independent review in `audit/REPORT.md`;
* "needed" means that removing the entry makes the proof fail
  (`results/contract-deps.md`). Entries that were not needed have been removed, with the
  exceptions noted in the tables. This test was run on `rb-specs` only, not on
  `flux-core`.

The rows are groups. A row such as C9 stands for several declarations in the contract
files, and the supporting definitions those declarations use (the models of `Ordering`,
`Option`, `Result` and of ranges) are not listed one by one.

## 1. Axiom

| # | Statement | Where | Checked by |
|---|---|---|---|
| X1 | `MaskBound`: for `y >= 0`, `0 <= x & y <= y` | `lib.rs`, first lines. Used by one function, `RingBuffer::offset_of` | tested (all 8-bit values, and 8,201 × 8,201 values of `usize`); audited |

Flux treats `&` on integers as an unknown function. The axiom gives it the one property
the proof needs. The verifier cannot check an axiom: two mutants that replace it with a
stronger, false statement are accepted (`results/mutants.md`, annotation mutants). The
test is the only check.

## 2. Contracts for `core` and `alloc`

Written in `specs/rb-specs/src/lib.rs` (new, 266 lines) and `specs/flux-core/` (Flux's own
contract library with one change: `usize::min` and `usize::max` are marked as not
panicking).

| # | Function | Assumed | Source read | Checked by |
|---|---|---|---|---|
| C1 | `AtomicUsize::load` | does not panic unless the ordering is `Release` or `AcqRel` | `core/src/sync/atomic.rs`, `atomic_load` | audited. For an ordering written as a literal, as everywhere in this crate, the compiler rejects those two as well (a lint that denies by default), so the proof does not need the precondition |
| C2 | `AtomicUsize::store` | does not panic unless the ordering is `Acquire` or `AcqRel` | same, `atomic_store` | audited; likewise |
| C3 | `Arc::new` | does not panic | `alloc/src/rcs/arc.rs` | audited; rests on A1 and A6 |
| C4 | `Arc::clone` | does not panic **if the allocator is the global one** | same | audited; rests on A2 |
| C5 | `usize::is_power_of_two` | does not panic; returns whether the value is one of the 64 powers of two | `core/src/num/uint_macros.rs` | tested; audited |
| C6 | `usize::div_ceil(n, d)` | for `d > 0`: does not panic and returns `(n + d - 1) / d` | same | tested; audited |
| C7 | `usize::checked_mul` | `Some(a * b)` exactly when the product fits | `flux-core` | tested |
| C8 | `usize::min`, `usize::max` | the smaller/larger value; does not panic | `flux-core` (edited) | tested |
| C9 | `Option::unwrap`, `Result::unwrap` | require `Some`/`Ok` | `flux-core` | by definition |
| C10 | `size_of::<T>()` | equals the verifier's `T::size_of()` | `flux-core` | the verifier computes the size of a concrete type itself; a caller that states a wrong size where it matters is rejected (`results/callers.md`) |
| C11 | slice indexing by `..n` and `n..` | require `n <= len` | `flux-core` | by definition |
| C12 | `<[T]>::len` | does not panic; returns the length the verifier tracks for the slice | `flux-core` | by definition |

Five functions have no contract: `Wrapping<usize>`'s `+=` and `-`,
`fmt::Arguments::from_str`, `AtomicUsize::new` and `Arc::deref`. For these the verifier
reads the compiled body from the library's metadata, walks everything the body calls, and
accepts the call if it finds no panic. This inference had a defect in the Flux revision we
use, described in section 6. The results in this directory were produced with the defect
fixed.

## 3. Contracts for OSTD

Written in `specs/rb-specs/src/lib.rs`. OSTD is the kernel's trusted base; its code is not
checked by this proof.

| # | Function | Assumed | Source read | Checked by |
|---|---|---|---|---|
| O1 | `Segment`, `VmReader`, `VmWriter` | each carries a ghost number: size in bytes, bytes remaining, bytes available | `ostd/src/mm/frame/segment.rs`, `ostd/src/mm/io/mod.rs` | audited |
| O2 | `FrameAllocOptions::new`, `zeroed` | do not panic | `ostd/src/mm/frame/allocator.rs` | audited |
| O3 | `FrameAllocOptions::alloc_segment(n)` | for `0 < n <= 0x7_FFFF_FFFF_FFFF`: does not panic, returns `Ok`, and the segment has `n * 4096` bytes | same | audited; rests on A1 and A6 |
| O4 | `Segment::reader`, `Segment::writer` | do not panic; the cursor covers the whole segment | `ostd/src/mm/frame/untyped.rs` | audited |
| O5 | `VmReader::skip(n)`, `VmWriter::skip(n)` | for `n <=` bytes left: do not panic, and `n` fewer bytes are left | `ostd/src/mm/io/mod.rs` | audited |
| O6 | `VmReader::read_val::<T>`, `VmWriter::write_val::<T>` | do not panic; return `Ok` exactly when at least `size_of::<T>()` bytes are left | same | audited |
| O7 | `VmIo::write_slice`, `VmIo::read_slice` | do not panic, **for every implementation**; return `Ok` when `offset + len * size_of::<T>()` is within the object, **for an implementation that opts in** | `ostd/src/mm/io/mod.rs`, `ostd/src/mm/io/util.rs` | audited; switching the opt-in off makes six obligations fail |
| O8 | `VmReader::limit`, `VmWriter::limit` | do not panic | `ostd/src/mm/io/mod.rs` | audited. Not needed by the crate; needed by the kernel-side extension (`kernel/core/src/util/ring_buffer.rs`) |

Three of these deserve attention.

* **O3 documents a panic that OSTD does not.** `alloc_segment` builds a `Layout` with
  `unwrap()`, which fails for sizes above `isize::MAX` rounded down to a page. The
  precondition `n <= 0x7_FFFF_FFFF_FFFF` excludes it. `RingBuffer::new` establishes the
  precondition with its own check against `MAX_NBYTES`.
* **O7 is stated on a trait method, and half of it is still too strong.** It applies to
  every implementation of `VmIo` that checked code reaches, in this crate and in every
  crate that depends on it. Its promise about the *result* holds only for an
  implementation that opts in, and only `Segment` does. Its "does not panic" part is
  unconditional and was read off the blanket implementation only. `VmIo` is an open trait
  whose methods an implementation may override, so as a statement about all
  implementations it is not justified. The ring buffer only reaches `Segment`, for which
  it is. Before the kernel as a whole relies on this contract, "does not panic" must be
  made conditional in the same way as the result.
* **C4 is conditional for the same reason.** `Arc::clone` with a custom allocator calls
  that allocator's `clone`, which is arbitrary code. The contract promises nothing unless
  the allocator is `Global`.

## 4. Assumptions

| # | Assumption | Where the proof uses it |
|---|---|---|
| A1 | Memory allocation does not fail (given by the task) | `Arc::new` in `split`; `alloc_segment` returning `Ok` in `new` |
| A2 | Fewer than 2^63 handles to one ring buffer exist | `Arc::clone` in `split` aborts otherwise (an abort, not a panic). Not reachable through this crate, which clones once |
| A3 | The compiled program is the checked program | checked for this crate at the level of the compiler's intermediate code, after normalising names: `results/same-program/`. This is weaker than comparing machine code |
| A4 | Release build, for the crate **and its dependencies**: `debug_assert!` is compiled out, arithmetic wraps | the four `debug_assert!`s are not checked; wrapping is modelled. The verifier was run with `-C debug-assertions=off -C overflow-checks=off` (`scripts/fluxrun.sh`) |
| A5 | Flux (with the fix of section 6), its fixpoint solver and Z3 are correct | everything |
| A6 | The frame allocator and the heap allocator do not panic on their own account | `alloc_segment`, `Arc::new` |
| A7 | Destroying a ring buffer does not panic | dropping a `RingBuffer`, a `Producer` or a `Consumer` |
| A8 | The task's standing assumptions: no undefined behaviour, no stack overflow | everything |
| A9 | The target has 64-bit addresses and 4096-byte pages | the 64 powers of two of C5; the literal bound in `valid_capacity`, which a compile-time assertion ties to `MAX_NBYTES`; the factor 4096 in O3, which nothing ties to `PAGE_SIZE` |

A6 and A7 were raised by the audit, and they are real gaps in what this proof covers.

* **A6.** "Allocation does not fail" is a statement about the *result*. It does not say
  that the allocator's own code is free of panics. `osdk-frame-allocator` and the heap
  allocator contain `unwrap`s and `RefCell` borrows whose safety depends on their internal
  invariants. Verifying them is a separate task. A1 is also stronger than "memory is
  abundant": the buddy allocator has a largest block size, so a request beyond it fails
  however much memory is free. `MAX_NBYTES` is far above that size.
* **A7.** The crate contains no `Drop` implementation, and its compiled function bodies
  contain no drop at all (`results/mir-audit.txt`: zero drop terminators). The drop of the
  buffer itself runs in the caller: it releases the frames (OSTD code) and, after `split`,
  the `Arc` allocation (`alloc` code). The verifier does not check drop code (Stoic rule
  R-Drop), so this rests on reading.

## 5. What the callers owe

`RingBuffer::new(capacity)` has a precondition, `valid_capacity(capacity, size_of::<T>())`:
the capacity is a power of two and the buffer is at most `MAX_NBYTES` bytes. The crate's
proof *assumes* it. It is discharged at the call sites in the kernel; `results/callers.md`
lists them and says which the verifier checked.

## 6. A defect in the verifier that this work exposed

When no contract says that a called function does not panic, Flux decides the question by
walking the function's compiled body. In the revision we use (`94a2273`), that walk
skipped a built-in check (division by zero, array bounds, overflow) whose unwind action
is "unreachable". With `panic = "abort"`, which the kernel uses, every check has that
action. So for the kernel, and for any other build that aborts, the walk ignored every
built-in check inside library functions.

The effect: a call such as `i64::rem_euclid(n, d)` or `u32::div_ceil(n, d)`, which panics
for `d == 0`, was accepted without any contract. We noticed because removing the "does not
panic" claim from our `div_ceil` contract did not make the proof fail.

The fix replaces one arm of one `match` (`flux-assert-fix.patch`). The fixed walk counts
every built-in check, without asking whether it can fail. With it:

* the two probe calls are reported (`results/logs/extension-probe.log`);
* the crate's proof still goes through, and now needs the `div_ceil` claim;
* the mutant results are unchanged;
* the core kernel, checked with the same contracts before and after, gets 93 more
  diagnostics (13,140 → 13,233) at 91 source locations. All are calls into `core` or
  `alloc` that the unfixed verifier accepted without a reason. Half are indexing a `Vec`,
  which can panic. Some cannot panic, such as `usize::is_multiple_of`, whose division is
  guarded: the fixed verifier does not examine whether a check in a library body can
  fail, and such a function now needs a contract.

Explicit panics (`panic!`, `unwrap`, `expect`) and checks in the code being verified were
never affected: the first are calls, and the second are checked by the type checker, not
by this walk.

## 7. The annotation surface

Stoic's rule R-Annot allows a fixed list of attribute forms in a verified crate, because
each of them states something the verifier then checks. Anything else changes what is
trusted and must be listed here.

| In `lib.rs` | Count | Allowed form? |
|---|---:|---|
| `flux::sig` | 6 | yes |
| `flux::field` | 2 | yes |
| `flux::refined_by`, `flux::invariant` | 1 each | yes |
| `flux::defs` with the definition `valid_capacity` | 1 | yes |
| the `property MaskBound` inside that `defs` block | 1 | **no**: an axiom; entry X1 |
| `flux::properties(MaskBound)` on `offset_of` | 1 | **no**: requests the axiom; entry X1 |
| `#[cfg(flux)] extern crate flux_core;` and `rb_specs;` | 2 | **no**: they make the contract crates visible; the contracts are sections 2 and 3 |
| `[package.metadata.flux]` and two dependencies in `Cargo.toml` | 1 | **no**: switches the verifier on for the crate, in no-panic mode with wrapping arithmetic |

There is no `trusted`, `ignore`, `opaque`, `assume`, or `assume_parametric` in the crate.
The specification crate `rb-specs` uses none of them either.

## 8. What is not claimed

* Nothing about results. A ring buffer that returns the wrong bytes satisfies this proof:
  13 mutants that corrupt the queue's behaviour without panicking are accepted.
* Nothing about the relation `tail - head <= capacity`. The proof does not need it: every
  function is free of panics for arbitrary values of the two counters.
* Nothing about data races. Safe Rust excludes them; the proof treats each atomic load as
  an arbitrary value.
* Nothing about debug builds, where the four `debug_assert!`s are live.
