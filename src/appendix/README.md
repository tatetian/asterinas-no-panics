# Appendix: Notes and Intermediate Results

This part records the experiments behind the design: what was run, what came out, and how
to run it again. All artefacts live next to the book, under `no-panic/prototypes/`.

| Appendix | Question | Artefacts |
|---|---|---|
| [A. Census of Panic Sites](census.md) | How many panic sites are there, of what kind, and why do they not fire? | `prototypes/taxonomy/` |
| [B. Trial: Flux on the Core Kernel](flux-trial.md) | Does the verifier process the whole core kernel? What does it report? | `prototypes/flux-census/`, `prototypes/contract-ablation/` |
| [C. The Pattern Suite: Flux vs. Verus](pattern-suite.md) | Which kernel panic patterns can each tool prove? | `prototypes/patterns/` |
| [D. Proving Real Modules in Place](verified-modules.md) | What does it take to verify real kernel modules in place? | `prototypes/verified-modules/`, `prototypes/verified-sched/`, `prototypes/verified-ipc/` (rounds 1 and 2); `prototypes/complete-sched/`, `prototypes/complete-ipc/` (round 3); `prototypes/induced-obligations/`, `prototypes/boot-test/` (checks made after review) |
| [E. Ghost-Context Prototype](ctx-prototype.md) | Can context facts be inferred over the call graph? | `prototypes/ctx-effects/`, `prototypes/ctx-effects-v2/` |
| [F. Binary Audit Results](binary-audit.md) | What does the release image contain? | `prototypes/panic-audit/` |
| [G. Findings](findings.md) | Which possible panics, tool defects, and design errors did the work uncover? | `prototypes/flux-census/soundness-probes/`, `prototypes/refinement-probes/`, `prototypes/ctx-effects-v2/`, `prototypes/panic-audit/`, `prototypes/mini-asterinas/panics/` |
| [H. Reproducing the Experiments](reproduce.md) | How to rerun everything | — |
| [I. Case Study: A Verified Crate](ring-buffer.md) | Can one crate be taken all the way, and is the verifier's answer right? | `prototypes/verified-ring-buffer/` |
| [J. Experiment: Recovering from Panics by Unwinding](unwinding.md) | Would a kernel that recovers from panics be good enough? What does it cost? | `prototypes/unwind-recovery/` |
| [K. Flux: Known Issues and Wish List](flux-issues.md) | What are Flux’s known limits, and what changed in the newer version? | `prototypes/flux-status/` |

The largest experiment, a whole small kernel, has its own part of the book: [Validation](../experiment/README.md), with the artefacts in `prototypes/mini-asterinas/`.

## How the experiments were conducted

The experiments were themselves an exercise in the agentic method the design proposes.
Each was specified in a written brief and carried out by an autonomous coding agent
(OpenAI Codex, run non-interactively) in a sandbox with access to the kernel sources and the
verification tools; the agents' reports and artefacts were then reviewed, spot-checked
against the sources, and summarised here. Agents also did the reviews and spot checks. A person set the goals and decided between rounds. No human edited the agents' outputs.
Where an agent's result fell short of the goal, this book reports the shortfall.

Unless stated otherwise, all numbers refer to the Asterinas tree at commit `b995536e3`
(tool chain `nightly-2026-11-16`), Flux commit `94a2273` (2026-12-17), and Verus release
`0.2026.12.20.7c69201`, on an 8-core x86-64 machine with 31 GiB of memory.
There are three exceptions. The proofs of the scheduler and of System V IPC used a compiler that is one week newer. The ring buffer and MiniAsterinas used Flux with [one fix](findings.md#g14-verifier-built-in-checks-in-library-bodies-were-ignored). And
MiniAsterinas is not the Asterinas tree.
