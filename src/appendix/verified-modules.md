# D. Proving Real Modules in Place

The pattern suite ([Appendix C](pattern-suite.md)) works on distilled models.
This appendix reports attempts to verify **real kernel code in place** — in its own crate,
with its real dependencies, for the kernel's target — which is where the engineering
obstacles show.

There were three rounds, and the sequence matters more than any single result.
The first was deliberately naive and mostly failed, instructively.
The second took two real subsystems, forbade assumptions, and stalled at their callees.
The third made the assumptions explicit, categorised, and counted, and both subsystems
reached zero diagnostics relative to their ledgers. On the way, about a fifth of the scheduler's lines changed. Seeded defects were detected in the
clean modules. After the review of this document, two checks were added: no diagnostic
outside either module depends on an annotation the module introduced
(`prototypes/induced-obligations/`), and both modified kernels boot and pass the
regression tests that the unmodified kernel passes (`prototypes/boot-test/`).

## D.1 Round 1: four small targets

Targets: three library crates under `kernel/libs` and one group of files in the core
kernel. The agent ported Flux's specification crates to `no_std`, wired them in as path
dependencies, and worked through the diagnostics for about half an hour of wall-clock time
per target.

| Target | Lines | Diagnostics: initial → final | Outcome |
|---|---:|---:|---|
| `jhash` (hash function used by hash tables) | 255 | 43 → **0** | **whole crate verified**: 8 functions, 0 trusted, 0 ignored |
| `cpio-decoder` (initramfs archive parser) | 421 | 72 → 86 (a better specification turns one "unknown call" into several precise reports) | one helper verified; crate blocked |
| `ring-buffer` (SPSC ring buffer over OSTD segments) | 494 | 98 → 30 | a fallible constructor verified separately; crate blocked (later completed: [Appendix I](ring-buffer.md)) |
| `process/signal/{sig_num, sig_mask, sig_disposition}.rs` in `aster-core` | 441 | 41 → 38 | the three array-index obligations discharged; module blocked |

### What worked: `jhash`

The crate verifies as a whole in no-panic mode with lazy overflow, with **three lines of
annotation** (lazy overflow is explained in [The Verifier](../design/verifier.md#configuration-for-asterinas); one loop-invariant qualifier relating the processed index, the remaining
length, and the slice length), **one library contract** (`u32::rotate_left` never panics),
and **no change to executable code**. Checking takes 0.7 s.

The proof is not trivial: the code casts the slice length to `u32` and processes the
input in 12-byte blocks with a tail `match`; the invariant has to survive the truncating
cast and wrapping arithmetic. Three seeded bugs — a tail guard widened from `==` to `<=`,
an index advanced by 13 instead of 12, a zero-length case allowed into an array access —
were each rejected by Flux and each confirmed to panic when compiled and run.

### What worked partially: `SigNum`

The intended proof went through as designed in the [walkthrough](../overview/walkthrough.md):
a range refinement on `SigNum`'s field, a signature for `as_u8`, and a postcondition for
`num_to_idx` discharge the bounds checks in `SigDispositions::get`, `set`, and
`set_default`; `AtomicSigNum` gets an invariant on the atomic's content (0..=64) that every
`store` must respect. Seeded bugs (accepting 65 in `TryFrom`, returning `num` instead of
`num - 1`, storing 65) produced the expected new diagnostics.

One line of executable code changed: `(MIN..=MAX).contains(&n)` became two comparisons,
because `RangeInclusive::contains` has no contract.

### What did not work, and why

These are the round-1 observations. [The consolidated Flux inventory](flux-issues.md)
gives reproductions, current status and upstream matches.

| Blocker | Kind | Affected |
|---|---|---|
| No panic contracts for `alloc` (`Vec` construction, indexing, `push`), `Read`/`Write`, formatting, `?` conversion | missing library | all three unfinished targets |
| Crash on a lending iterator with a generic associated type | tool defect | `cpio-decoder` |
| Crash lowering `impl Iterator + '_` that captures a lifetime | tool defect | `SigDispositions::iter` |
| Sort error in the solver encoding once richer specs are loaded | tool defect | `ring-buffer` push/pop |
| `bitflags` expansions | tool defect | signal masks |
| Include filters match macro-generated code from other crates, and assume excluded local bodies panic-free | tool behaviour | scoping a proof to part of `aster-core` |
| Generic `Read`/`Write` parameters: an unconditional proof would be *false* — a caller's `Read` implementation may panic | needs effect-polymorphic contracts | `cpio-decoder` |
| `AtomicSigSet::load(Ordering::Release)` really panics: the generated API accepts any ordering. All callers today pass a valid one | real conditional panic | signal masks |
| Relating two wrapping counters shared between producer and consumer | needs a shared-state invariant that liquid types cannot state directly | `ring-buffer` |

The last three are not tool problems. They are the points where an honest proof requires a
decision: constrain a type parameter's effect, restrict an API, or restructure a
lock-free data structure so that its invariant is expressible.

### Findings

Tracing the `ring-buffer` constructor for its contract exposed three panicking inputs
beyond the documented one ([Findings](findings.md#g3-kernel-constructor-preconditions-beyond-the-documented-one)),
and formalising OSTD's `alloc_segment` exposed undocumented panic conditions.

### Lessons carried into round 2

1. **Do not scope by filter.** Check the whole crate and read off the diagnostics for the
   module of interest; a filtered run trusts what it excludes.
2. **Start from the contract library.** Without `alloc` and OSTD contracts, time goes into
   rediscovering the same missing facts.
3. **Pick targets the tool can parse.** Until the crash classes are fixed, modules built
   around lending iterators or heavy macro expansion are out of reach regardless of logic.
4. **Report what is assumed.** Every extern contract with its citation; every exclusion
   with its reason.

## D.2 Round 2: two subsystems, nothing assumed

{{#include generated/round2.md}}
