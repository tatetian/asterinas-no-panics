# Task: a contract library for verifying a small kernel with Flux

`kernel/` is MiniAsterinas, a 6,000-line kernel in safe Rust on OSTD (`asterinas/ostd`). We want to prove with Flux
(refinement types for Rust; whole-crate `no-panic = true`, `check-overflow = "lazy"`) that no function of the kernel crate panics.
Flux reports every call into `core`, `alloc` and OSTD that it knows nothing about. **Your job in this task is only the contracts**
for those library functions. Do not change `kernel/src` (one exception below), and do not try to prove the kernel yet.

## What is here

* `specs/`: contract crates (`flux-core`, `flux-alloc`, `stoic-core-specs`, `stoic-ostd-specs`) from an earlier proof of another crate.
  Some paths in the `Cargo.toml` files point to `/root/no-panic-tools/aster-exp8`; retarget them to `asterinas/` here and drop what this kernel does not use (`aster-util`, `bitflags`, `id-alloc`).
* `reference/`: contracts of two other proofs, the ledger format, and host tests that compare contracts with the real functions.
* `/root/no-panic-tools/flux-src`: Flux's source, its documentation and its tests (read-only; look there for the syntax of
  `extern_spec`, `no_panic_if`, `assume_parametric`, `reflect`, invariants, associated refinements).
* Library sources: `$(rustc +nightly-2026-11-23 --print sysroot)/lib/rustlib/src/rust/library`; OSTD in `asterinas/ostd/src`. Never change `asterinas/`.
* `minicheck.py . --timeout 10` checks the kernel, one parallel run per group of files, about 2 minutes; `--only vm fs` checks some groups. Reports go to
  `flux-logs/reports.txt`. Without contracts for this kernel there are 1,226 reports. Without network: set nothing, the script handles it.

Make the kernel crate depend on the contract crates (`kernel/Cargo.toml`, and in `kernel/src/lib.rs` only
`#[cfg(flux)] extern crate stoic_core_specs; #[cfg(flux)] extern crate stoic_ostd_specs;`).

## What a contract must be

1. **True.** Read the library function's source, including what it calls, before you write its contract. Cite file and line in a comment.
   If the function can panic, the contract must have a precondition that excludes it (`requires`, an indexed argument type, `no_panic_if`),
   never an unconditional `no_panic`. A wrong contract makes the whole proof worthless; when unsure, leave the function without one and list it.
2. **Useful.** Say what the result is when callers need it: `len`, `is_empty`, `min`/`max`, `checked_*`, `saturating_*`, `Vec::push`, `vec![0; n]`, slicing (`a..b` within bounds, the length of the result),
   `copy_from_slice` (equal lengths), `split_at`, `try_from`/`try_into` for arrays, `Option`/`Result` discriminants, `iter`/`enumerate`/`range` element bounds, `%` and `/` by non-zero.
3. **Honest about callbacks.** A function that calls a closure, `Clone`, `Ord`, `Drop`, `Debug` or an iterator of the caller panics if that does: use `no_panic_if(F::no_panic())`
   or the like where Flux supports it. Where it cannot express this (for example the destructor of a removed map value, or `Ord` of a key), write the contract for what Flux can express and record the rest as a condition in the ledger.
4. **Recorded.** One entry in `specs/ledger.json` per declaration: `{"id", "function", "category", "condition", "source", "note"}`. Categories: `LIB`, `OSTD`, `FMT` (formatting), `GEN` (generic callbacks and destructors),
   `MEM` (panics only on allocation failure or capacity overflow of an amortised growth; memory is assumed abundant; **not** for sizes that the caller chooses, such as `with_capacity(n)` or `vec![x; n]`, whose contract must bound `n`),
   `CTX` (panics or misbehaves only in the wrong context).
   `CTX` matters most: OSTD's `Mutex::lock`, `WaitQueue::wait_until`, `Waiter::wait`, `Task::yield_now` panic when called in atomic mode (a spin lock, preemption guard or disabled interrupts held).
   Flux cannot see that context. Give them a contract, category `CTX`, condition "may sleep"; a separate checker will verify the context. The same for `Task::current()`, which is `None` before the first task runs.
5. For OSTD calls with argument conditions (`VmSpace::cursor_mut`, `CursorMut::map/unmap/protect_next`, `VmReader`/`VmWriter`, `FrameAllocOptions`, `VmIo` methods, `TaskOptions`),
   find the exact conditions in the source: alignment, non-empty range, the range within the cursor. Track them with ghost indices (a cursor has a current address and an end) where that is practical; else record a precise condition and category `OSTD`.

If Flux crashes or cannot express something, reduce it to a small example in `probes/`, describe it in the report, and choose the weakest true contract that works.

## Checks

* `contract-tests/`: a host program (std, no Flux) that compares each contract of a pure `core`/`alloc` function that has a condition or a described result with the real function on boundary and random values, as in `reference/ring-buffer-contract-tests`. All must pass.
* For each contract with a precondition, a probe crate or function that violates it and must be rejected by Flux (`probes/negative`), and one that satisfies it and must be accepted.
  In particular a probe that proves `false` from the contracts alone must fail: check that `fn f() { panic!() }` is still reported when all contract crates are loaded.

## Result

`CONTRACTS.md` (at most 200 lines): what was covered, the number of reports before and after by group of files, the contracts you decided not to write and why, every `CTX` and `OSTD` condition, Flux problems found,
and a list of the remaining reports grouped by cause: `real obligation` (index, unwrap, slice range, arithmetic), `missing contract`, `Flux limitation`. Do not fix the kernel; just list.
Do not commit. Keep going until every library call of the kernel has a contract or a stated reason why not.
