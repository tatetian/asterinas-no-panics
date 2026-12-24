# Task: binary-level panic audit of the Asterinas release kernel

You are helping with a research prototype. Context: we are designing a method to *formally prove
that the Asterinas kernel (a Rust OS kernel) never panics*. One building block is an independent,
low-TCB **end-to-end check on the final kernel binary**: after rustc/LLVM optimisation, which panic
call sites still exist in the image, where do they come from, and which functions can reach them?
(If no panic entry point is reachable from any kernel entry point, the kernel is panic-free,
assuming only that the compiler is correct.)

## Inputs (read-only)

* Release kernel ELF with line-table debug info (x86-64, statically linked, not stripped):
  `/root/Workspace/asterinas-no-panic/target/x86_64-unknown-none/release/asterinas-osdk-bin`
  (if that file is missing or has no `.debug_line`, wait 2 minutes and retry — a build may be
  finishing; do NOT start a kernel build yourself).
* Kernel sources: `/root/Workspace/asterinas-no-panic` (`kernel/core/src` is the crate `aster_core`,
  `ostd/` is the crate `ostd`). Do not modify any file outside the output directory below.
* Tools available on PATH: `rust-objdump`, `rust-nm`, `rust-readobj`, `llvm` tools shipped with the
  Rust toolchain (`llvm-symbolizer` may be found under
  `~/.rustup/toolchains/nightly-2026-11-16-x86_64-unknown-linux-gnu/lib/rustlib/x86_64-unknown-linux-gnu/bin/`),
  `python3`. Do not install system packages. Pure-Python parsing of `objdump` output is fine.

## What to build

A script `panic_audit.py` (plus a short `README.md`) in
`/root/Workspace/asterinas-no-panic/no-panic/prototypes/panic-audit/` that:

1. Disassembles the ELF and builds a **static call graph** over function symbols: direct `call` and
   tail `jmp` edges; count indirect calls/jumps (`call *%reg`, `call *off(%reg)`) per function
   separately.
2. Identifies **panic sinks** by demangled symbol name and classifies them into kinds. At least:
   * `explicit` — `core::panicking::panic`, `panic_fmt`, `panic_explicit`, `panic_display`,
     `unreachable_display`, `panic_nounwind*`, `panic_cannot_unwind`, `panic_in_cleanup`, ...
   * `assert` — `core::panicking::assert_failed*`, `assert_matches_failed`
   * `unwrap_option` / `expect_option` — `core::option::unwrap_failed`, `core::option::expect_failed`
   * `unwrap_result` — `core::result::unwrap_failed` (record the error type parameter)
   * `bounds` — `core::panicking::panic_bounds_check`
   * `slice_index` — `core::slice::index::*fail*`, `core::str::slice_error_fail*`, ...
   * `arith` — `core::panicking::panic_const::*` (div by zero, rem by zero, overflow variants, ...)
   * `refcell` — `core::cell::panic_already_borrowed`, `panic_already_mutably_borrowed`
   * `alloc` — `alloc::raw_vec::capacity_overflow`, `alloc::raw_vec::handle_error`,
     `alloc::alloc::handle_alloc_error`, `__rust_alloc_error_handler`, `ostd::mm::heap::handle_alloc_error`
     (this kind is *excluded by assumption* in our threat model: memory is abundant; report it separately)
   * `other` — anything else that unconditionally reaches the panic handler
     (`rust_begin_unwind` / `__rustc::rust_begin_unwind` / the `#[panic_handler]` in `ostd::panic`), or aborts.
   Inspect the symbol table yourself to make this list complete for this binary; document how you
   decided a symbol is a sink (e.g. "function never returns and transitively always reaches the panic handler").
3. Enumerates every **panic call site** = a call/jmp instruction whose target is a sink.
   For each site record: address, sink kind, containing function symbol (demangled), the crate of the
   containing symbol, and — using DWARF line info with inlining (`llvm-symbolizer --inlines` in
   batch mode, or `addr2line -i`) — the source file:line of the innermost frame **and** of the
   outermost non-inlined frame, plus the *source crate* derived from the innermost file path
   (e.g. `kernel/core/src/...` → `aster-core`, `ostd/...` → `ostd`, `library/core/...` → `core`,
   `library/alloc/...` → `alloc`, cargo registry paths → third-party crate name, other `kernel/...`
   paths → the respective kernel crate).
4. Computes **reachability**: the set of functions from which some sink is reachable through direct
   edges (transitively), with and without the `alloc` kind; and, conversely, the set of functions that
   provably cannot reach any sink through direct edges *and* contain no indirect calls
   ("trivially panic-free at binary level"), and those that have no direct path but do have indirect calls.
5. Emits `results/sites.jsonl`, `results/summary.json` and a human-readable `results/REPORT.md` with tables:
   * total functions, total .text bytes;
   * panic call sites by sink kind × source crate group
     (`aster-core`, other `kernel/*` crates, `ostd`, `core`, `alloc`, third-party);
   * for `aster-core` only: sites by kind and by top-level module (`fs`, `process`, `net`, `vm`, ...),
     top 25 functions / files by number of sites;
   * number/fraction of functions (overall and whose symbol is in `aster_core`) that
     (a) directly contain a panic site, (b) can reach a sink, (c) are trivially panic-free;
   * number of indirect call sites (overall and in aster_core);
   * an estimate of the code-size cost of panic paths if you can find a cheap, defensible proxy
     (e.g. count/size of `core::panic::Location` records and panic message strings referenced only
     from panic sites, or bytes of basic blocks that end in a sink call) — clearly label it an estimate.
6. Cross-checks a sample: pick 15 random `aster-core` sites, open the source lines, and note in the
   report what Rust construct produced each (e.g. `.unwrap()` on `Weak::upgrade()`, slice index, `assert!`).

## Constraints

* Total extra disk usage < 2 GB. Put temporary files under
  `/root/Workspace/asterinas-no-panic/no-panic/prototypes/panic-audit/tmp/` and delete large ones at the end
  (keep `results/` small: gzip `sites.jsonl` if > 5 MB).
* Be precise and honest: state every approximation and its direction (over- or under-approximation).
  In particular discuss: inlining (a panic site inside an inlined callee is attributed to the caller's
  symbol), LLVM merging identical cold blocks/sites, tail calls, indirect calls, and outlined
  cold functions.
* Finish by printing a concise summary (the main numbers) as your final message.
