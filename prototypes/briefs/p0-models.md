# Task: write 20 canonical plain-Rust models of kernel panic patterns

Context: research prototype for *formally proving that the Asterinas kernel never panics*.
Read `/root/no-panic-tools/briefs/patterns.md` first: it lists 20 recurring panic patterns (P01–P20)
with pointers to the real kernel code.

Your job: for each pattern, write ONE small, self-contained, **plain Rust** file that faithfully
abstracts the real code, to be used later as a common benchmark for several verifiers
(other agents will add Flux / Verus annotations; you do not).

Output directory: `/root/Workspace/asterinas-no-panic/no-panic/prototypes/patterns/models/`
Files: `p01_guarded_index.rs`, `p02_newtype_index.rs`, ... `p20_sleep_in_atomic.rs`, plus `README.md`.

Requirements for each `pNN_*.rs`:

1. Starts with a header comment: pattern ID/name, the real kernel file:line(s) it abstracts, a 2–4
   sentence explanation of *why the real code does not panic* (the justification), and what kind of
   reasoning a verifier needs.
2. `#![allow(dead_code, unused)]`, library crate, uses only `core`/`alloc`/`std` (std is fine for the
   model: e.g. `std::sync::{Arc, Weak, Mutex, OnceLock}`, `std::cell::RefCell`, `std::any::Any`).
   When the real code uses OSTD types (`SpinLock`, `Once`, `Task`, `Segment`, `VmReader`...), define a
   **minimal local stand-in** with the same API shape and the same panic behaviour
   (e.g. `fn write_slice(&self, offset: usize, buf: &[u8]) -> Result<(), Error>` that returns `Err` when out of range,
   or a `might_sleep()` that panics when a thread-local preempt counter is nonzero). Keep stand-ins tiny.
3. Contains three clearly separated parts:
   * `mod good` — the code as the kernel writes it (idiomatic, including the potentially panicking
     operation such as `.unwrap()`, `[i]`, `assert!`, `/`). A sound verifier should be able to PROVE
     these panic-free, possibly after adding annotations. Keep the kernel's style; do not "fix" it by
     replacing `unwrap` with error handling. 2–5 functions exercising the pattern, including at least
     one *client* function that represents an entry point with arbitrary inputs (e.g. a syscall
     handler taking raw `u64`/`&[u8]` arguments) so the proof must be closed end-to-end.
   * `mod bad` — 2–3 minimally different variants that CAN panic (a missing check, an off-by-one, a
     wrapping-overflow trap such as `let i = a + 1; if i < len { v[i - 1] }`, calling in the wrong
     state, etc.). A sound verifier must REJECT each of these. Mark each with a comment
     `// BAD: <why it can panic>`.
   * `#[cfg(test)] mod tests` — a couple of unit tests showing `good` runs and at least one `bad`
     variant really panics (`#[should_panic]`).
4. Size: roughly 60–150 lines per file. Faithfulness matters more than brevity: preserve the features
   that make the pattern hard (interior mutability, `Arc`/`Weak`, `dyn Trait`, locks, generics, closures).
5. Must compile and pass tests with the default toolchain:
   `rustc --edition 2021 --test pNN_x.rs -o /tmp/... && run`. Provide `run_tests.sh` that does this for all
   files (put build outputs under `models/target-tmp/` and delete them at the end).

`README.md`: a table (ID, file, justification class, real-code references, what makes it hard) and any
observations about the real code you made while reading it (e.g. sites you believe are *real* bugs,
i.e. can actually panic — list them with file:line and a one-line argument; this is valuable).

Constraints: read-only outside the output directory. No network needed. Keep disk use < 200 MB.
Final message: the table plus the list of suspected real panics you found.
