# Panics found in MiniAsterinas

This directory records every way we found to make the MiniAsterinas kernel panic.

* `bugs.json` has one record per bug. `summary.md` is generated from it by `summarize.py`.
* `repro/` has a user program for each bug that a user program can trigger. Each program was run on
  the kernel before the fix, where it stops the kernel, and after the fix, where it does not.

## What counts

A **bug** is a way to reach a panic in a release build, under the assumptions of the design
(no undefined behaviour, a correct compiler, abundant memory, no stack overflow).
One bug is one cause: if a missing check lets three later lines panic, that is one bug with three sites.
Two unrelated missing checks are two bugs even if they end in the same line.

Every bug is in one of these groups. The groups are never added up without saying so.

| Group | Meaning |
|---|---|
| `demonstrated` | A program in `repro/` stops the unfixed kernel. |
| `argued` | A concrete chain of events leads to the panic, but we did not make it happen (for example a race). The record gives the chain. |
| `boot-input` | It needs a malformed initramfs or command line, which the person who builds the system controls. |

These are **not** bugs and are counted separately, as `hardening`: code that could panic only if some
other part of the kernel were wrong, and that was changed because the proof needed a local reason.

Failures that need the kernel to run out of memory are outside the scope of the design. They are
listed under `out-of-scope`, not counted.

## How a bug was found

Four methods ran on the same kernel, the commit that ends Phase 1. The author of the kernel was asked
for ordinary kernel code; panics were not mentioned.

| Method | What it is |
|---|---|
| `random` | `tests/fuzz.c`: random system calls with boundary values, a fixed number of seeds |
| `review-1`, `review-2` | two reviewers who did not see each other's results or the results of `random` |
| `proof` | the verifier, in Phase 3, on the kernel in which everything found before was fixed |

`found_by` lists every method that found the bug, so the overlap can be counted. A bug found by `proof`
is by construction one that the other methods missed.
