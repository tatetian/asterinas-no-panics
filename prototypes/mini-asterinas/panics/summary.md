# Phase 2: panics found and fixed

Five bugs, found on the Phase 1 kernel (commit that added MiniAsterinas) by two independent code
reviews and a random system-call tester. All five are fixed; `repro/` reproduces each on the Phase 1
image and shows the fixed kernel surviving. `bugs.json` is the source of this table.

| # | Bug | Group | review 1 | review 2 | random |
|---|---|---|:-:|:-:|:-:|
| 1 | Non-canonical TLS base from `clone` faults WRFSBASE in the kernel | demonstrated | ✓ | ✓ | (control only) |
| 2 | Corrupt FPU image from `sigreturn` faults XRSTOR in the kernel | demonstrated | ✓ | ✓ | |
| 3 | `execve` of a file with an attacker-chosen size allocates that much | demonstrated | ✓ | ✓ | |
| 4 | `/proc/self` before the first thread unwraps the current thread | demonstrated (boot) | ✓ | ✓ | |
| 5 | File table dropped under a spin lock runs a mutex-taking destructor | argued | | ✓ | |

## What each method found

* **Both reviews** found bugs 1–4. Review 2 additionally found bug 5 (the destructor in atomic mode),
  which review 1 listed under its clean coverage as safe on one CPU. Review 1 additionally raised two
  `unwrap`s it judged unreachable; they are not counted as bugs (`not-bugs.md`).
* **Random testing** found nothing in 1.5 million calls with its default argument generator. The
  three bugs it could in principle reach (1, 2, 3) need a specific structure its generator rarely
  builds: a precise `clone` argument, a corrupted signal frame, a file truncated to a huge size. A
  control that issues the exact `clone` of bug 1 was caught immediately, which shows the tester does
  detect a kernel panic; the miss is in the input distribution, not the oracle.

## The pattern

Four of the five bugs are the kernel loading attacker-controlled state into a privileged instruction
or an allocation: the TLS base into WRFSBASE, the FPU image into XRSTOR, the file size into a `Vec`.
Rust's type system does not see these as panics; they surface as a CPU fault inside OSTD or as an
allocator abort. The fifth is a lock discipline mistake that a single CPU hides. None is an ordinary
`unwrap` on a user path: the kernel was already careful with those, which is why the random tester,
good at ordinary paths, found none of them.

This is the case for the proof. Phase 3 checks whether the verifier, which does not run the kernel,
flags these and what else it demands. Bugs 1 and 2 rest on a fact about an OSTD function's argument
that only a contract can state; bug 5 is a context fact (no sleeping in atomic mode). The census of
what the verifier reports, and which of these five it forces, is in Appendix (Phase 3).
