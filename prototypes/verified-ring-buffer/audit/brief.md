# Task: independent audit of trusted contracts used by a no-panic proof

You are auditing, as a sceptical reviewer, the *trusted* parts of a machine-checked claim.
The claim: "no function of the Rust crate `ring-buffer` can panic". A refinement type checker
(Flux) checked the crate's own code. Flux did NOT check the things listed below; it assumed
them. Your job is to find out whether any of these assumptions is false, incomplete or
misleading. Do not assume they are right. Report what you find, with evidence (file and line).

## What to read

- The verified crate (already modified for the proof):
  `/root/no-panic-tools/aster-exp9m/kernel/libs/ring-buffer/src/lib.rs`
  The unmodified original is at
  `/root/Workspace/asterinas-no-panic/kernel/libs/ring-buffer/src/lib.rs` (read-only!).
- The trusted contracts ("extern specs"), written by hand:
  `/root/Workspace/asterinas-no-panic/no-panic/prototypes/verified-ring-buffer/specs/rb-specs/src/lib.rs`
  and the copy of Flux's own contract library next to it:
  `.../specs/flux-core/src/` (only the items the ring-buffer crate actually calls matter:
  find them from the crate's code — e.g. `usize::checked_mul`, `Option::unwrap`,
  `Result::unwrap`, `usize::min/max`, `core::mem::size_of`, `Wrapping` arithmetic, slice
  indexing by ranges, `slice::len`).
- A trusted axiom declared at the top of the verified crate (`local property MaskBound`).
- The real implementations the contracts describe:
  - Rust `core`/`alloc` of the tool chain:
    `/root/.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/`
  - OSTD (the kernel's unsafe base layer): `/root/no-panic-tools/aster-exp9m/ostd/`
    (`ostd/src/mm/frame/segment.rs`, `ostd/src/mm/frame/frame_ref.rs`,
    `ostd/src/mm/frame/allocator.rs` or wherever `FrameAllocOptions` lives,
    `ostd/src/mm/io.rs`, `ostd/src/mm/io_util.rs` and what they call).

How to read a contract: `#[spec(fn(x: T{p}) -> U[e])]` means "callers must establish `p`; the
result then has index `e`". An index on `Result<_, _>`/`Option<_>` is a boolean that says
"is `Ok`/`Some`". `#[no_panic]` claims the function never panics when its precondition
holds (including everything it calls). `ensures self: X[..]` gives the state of a `&mut`
argument on return. A struct `refined_by(n: int)` gets a ghost index; nothing ties that
index to the real value except the contracts of the functions that create or change it.
Build configuration to assume: release build of the kernel, target `x86_64-unknown-none`,
`debug-assertions=off`, `overflow-checks=off`, panic strategy abort; usize is 64 bits;
PAGE_SIZE is 4096.

Stated assumptions of the overall project that you may rely on (do not report these as
findings, but DO say where a contract silently depends on one): memory allocation never
fails ("abundant memory"); no stack overflow; no undefined behaviour in `unsafe` code of
OSTD or the standard library.

## Questions to answer, per contract (and for the axiom)

1. Truth of the postcondition: for every input allowed by the precondition, is the stated
   result index right? Look for off-by-one errors, units (bytes vs items vs pages), overflow
   in the real code that the integer-valued contract ignores, cursor state after an error
   return, and differences between what the generic trait method promises and what a
   particular `impl` does.
2. Truth of `no_panic`: follow the real code, including callees, `Drop` of temporaries,
   `debug_assert!` (off), `assert!` (on), `unwrap`/`expect`, slice indexing, arithmetic that
   can overflow in a way that later panics, `Layout` construction, locks. List every panic
   path that is still reachable when the precondition holds.
3. Precondition adequacy: is it weaker than what the real function needs?
4. Scope: a contract on a *trait* method applies to every implementation that the checked
   code can reach through that trait. Say which implementations exist in OSTD and in
   `/root/no-panic-tools/aster-exp9m/kernel` and whether the contract is true for each one
   that the ring-buffer crate can actually reach (it only uses `Segment<()>`).
5. Model consistency: the ghost indices (`Segment.nbytes`, `VmReader.remain`,
   `VmWriter.avail`, the `rw_len`/`io_len` associated refinements). Is there any function
   that the ring-buffer crate calls, or that produces these values, whose contract lets the
   index drift away from the real quantity?

## Also audit the verified crate itself (independent of Flux)

Read the final `lib.rs` and try to find any way a caller using only safe Rust and the
crate's public API can make it panic — or, for `RingBuffer::new`, any way while satisfying
the stated precondition (power-of-two capacity, `capacity * size_of::<T>() <=
0x7FFF_FFFF_FFFF_F000`). Consider: zero-sized `T`; capacity 1; `usize` wrap of head/tail
counters after 2^64 operations; a `Producer` and `Consumer` on two threads; several threads
calling `&self` methods of a shared `RingBuffer`/`Consumer`/`Producer` (which methods are
`&self`?); `Drop`; types `T` with unusual size/alignment. The invariant `tail - head <=
capacity` is NOT assumed by the proof: check that the code is panic-free even if that
invariant is broken.

Also list behaviour changes relative to the original file that a maintainer should know
about (API signature changes, changed panics, changed results).

## Rules

- Read-only for everything except your scratch directory `/root/no-panic-tools/rb-audit/`
  (write small host-side test programs there if they help; `rustc` and `cargo` are
  available; you cannot run the kernel). Do NOT build the kernel and do not create files
  larger than a few MB. Do not modify anything under `/root/no-panic-tools/aster-exp9*`,
  `/root/Workspace`, or `specs/`.
- No network access is needed.
- Write the report to `/root/no-panic-tools/rb-audit/REPORT.md` with: a table of every
  contract (function, verdict: correct / wrong / correct only under assumption X / could not
  decide, evidence), then a numbered list of findings ordered by severity, each with the
  exact file:line evidence and, for a wrong contract, a concrete counterexample (inputs →
  what really happens vs. what the contract says). Separate "definitely wrong" from
  "suspicious / could not verify". If you find nothing wrong for an item, say what you
  checked. Keep it factual; no praise, no summary of the task.
