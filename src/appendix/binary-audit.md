# F. Binary Audit Results

The method is described in [The Binary-Level Audit](../design/binary-audit.md).
This appendix records the run.

## F.1 Input

| | |
|---|---|
| Image | `target/x86_64-unknown-none/release/asterinas-osdk-bin` (ELF64, 37 MB with line tables) |
| Build | `cargo osdk build --release`, thin LTO, `CARGO_PROFILE_RELEASE_DEBUG=line-tables-only` |
| SHA-256 | `ac574fe615994e70f1c42944d320d2046ee7a72a3e33302a657cc8f1bab6a53e` |
| Functions | 10,515 distinct entry addresses (12,338 symbols), plus 311 assembly label regions |
| `.text` | 4,572,350 bytes |
| Source and compiler | commit `b995536e3`, `nightly-2026-11-16`; the script decodes x86-64 only |

## F.2 Panic call sites

10,535 call or jump instructions target a panic entry point or an outlined
always-panicking helper. By kind and by the crate of the *innermost* source line:

| Kind | aster-core | other kernel | ostd | core | alloc | third-party | unknown | Total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| explicit panic | 112 | 181 | 362 | 76 | 642 | 596 | 32 | 2,001 |
| `assert_failed` | 4 | 19 | 50 | 10 | 0 | 10 | 21 | 114 |
| `Option::unwrap` | 184 | 12 | 6 | 2,431 | 3 | 2 | 0 | 2,638 |
| `Option::expect` | 50 | 1 | 1 | 449 | 1 | 1 | 1 | 504 |
| `Result::unwrap`/`expect` | 23 | 10 | 3 | 1,226 | 3 | 0 | 0 | 1,265 |
| bounds check | 76 | 40 | 78 | 186 | 1 | 51 | 8 | 440 |
| slice range check | 9 | 2 | 1 | 338 | 5 | 1 | 0 | 356 |
| division / shift | 36 | 19 | 13 | 10 | 0 | 5 | 3 | 86 |
| `RefCell` borrow | 22 | 0 | 0 | 444 | 0 | 0 | 1 | 467 |
| allocation failure | 67 | 18 | 3 | 3 | 1,633 | 74 | 0 | 1,798 |
| other helpers | 123 | 10 | 53 | 47 | 623 | 0 | 10 | 866 |

The large `core` column is `unwrap`, `expect`, and slice methods *inlined into* kernel
functions: the check lives in `option.rs`, the reason it is there lives in the kernel.
Counting by the function that contains the instruction, **4,960 sites are in `aster_core`
functions**. Of these, 780 are allocation failures (excluded by assumption A3), 557 are overflows of a reference count (excluded by A8), and 3,623 are others.
In the whole image, 739 of the 866 "other helpers" are such overflows. 185 of the 10,535 sites lie inside the panic machinery itself, where one helper calls the next.

Sites with innermost source in `aster-core`, by module: `fs` 273, `process` 120,
`context` 81, `syscall` 56, `device` 44, `net` 34, `vm` 17, `sched` 16, others 65.
The 81 sites attributed to `context.rs` are expansions of the `current!` macro family
defined there (`Process::current().unwrap()`, `Task::current().unwrap()`), one per use.
Another 600 or so sites have `context.rs` further up their inline stack: `Option::unwrap`
and `RefCell` borrow checks reached through the per-thread context accessors.
In total about 700 panic call sites in the image — one in twelve of the non-allocation
sites — trace back to a handful of J6 facts: "there is a current task", "it is a POSIX
thread", "its thread-local cell is not already borrowed".

## F.3 Reachability

| | All functions (10,515) | `aster_core` (4,441) |
|---|---:|---:|
| contains a panic call site (excluding allocation failure) | 3,443 (33%) | 1,603 (36%) |
| the same, also excluding overflow of a reference count | not computed | 1,470 (33%) |
| can reach a sink through direct calls | 6,978 (66%) | 2,713 (61%) |
| no direct path to a sink, no indirect call of its own | 2,815 (27%) | 1,608 (36%) |
| as above, and no callee with indirect calls | 2,309 (22%) | 1,503 (34%) |

Indirect transfers: 5,632 calls and 2,004 jumps in the image; 2,883 and 411 in
`aster_core` functions.

## F.4 Always-panicking functions

A function is classified as an always-panicking helper if every path through its body ends
in a known sink without an intervening ordinary call. Besides the expected outlined helpers
of `core` and `alloc` (`Vec::remove::assert_failed`, monomorphic `unwrap_failed`
instances), the audit found kernel and OSTD functions of this shape; they are discussed in
[Findings](findings.md#g4-kernel-and-ostd-functions-that-panic-unconditionally).

## F.5 Validation of the audit

| Check | Result |
|---|---|
| Symbol and section sizes against `llvm-readobj` | match |
| Every reported transfer target decoded independently from the ELF bytes | 10,535 of 10,535 match |
| Site census repeated with a separate disassembly parser | identical |
| Reachability by forward fixpoint vs. reverse breadth-first search | identical sets |
| 15 sampled sites compared with the source files | all consistent. All 15 have their innermost line in `aster-core`, where attribution is easy. No sample was taken from the 437 core-kernel sites without a line, or from inlined library checks |
| Regression tests of the script | 13 pass |

## F.6 Limits

The audit follows direct transfers only, recognises sinks by symbol path and local control
flow, and depends on line tables for attribution. It is a census and a consistency check,
not a proof ([The Binary-Level Audit](../design/binary-audit.md#what-the-audit-does-not-prove)).
