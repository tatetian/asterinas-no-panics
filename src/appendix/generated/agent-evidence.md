| Experiment | What the agent was asked to do | Wall time | Tokens | Outcome |
|---|---|---:|---:|---|
| Taxonomy census (3 agents in parallel) | Read 246 candidate panic sites and their surroundings; classify each by where its justification lives | 5 min each | 0.33 M | 165 real sites classified, 81 candidates dismissed as not being panic sites (68 of them index-like syntax that is not a run-time bounds check: array types, macro input, constant in-range subscripts); agents flagged their own low-confidence cases; a later review found the class definitions ambiguous for some multi-cause sites |
| Pattern models | Distil 20 kernel panic patterns into self-contained programs with good and bad variants | 11 min | 0.12 M | 20 models, 41 bad variants, all bad variants panic when run |
| Pattern suite in Flux | Verify the good variants, reject the bad ones | 26 min | 0.25 M | 18 of 20 verified (11 without newly trusted bodies); 41 of 41 rejected |
| Pattern suite in Verus | The same | 19 min | 0.19 M | 11 of 20 verified; 41 of 41 rejected |
| Binary audit | Build the kernel, enumerate panic call sites in the image, attribute them to source | 13 min | 0.13 M | 10,535 sites attributed; tool written and re-run by us |
| Real modules, round 1 | Verify four small real targets in place | 30 min | 0.28 M | 1 of 4 completed (`jhash`); three blocked by tool and library gaps |
| Whole-crate census | Get a complete Flux run on the core kernel; iterate on exclusions; measure | 72 min | 0.58 M | complete run of 21,231 bodies; 9 tool defects reproduced; 5 soundness gaps demonstrated |
| Context analysis, iterations 1 and 2 | Build a whole-image effect analysis from the compiler's MIR; triage its findings | 25 + 32 min | 0.55 M | working analysis; one real sleep-in-atomic hazard found and confirmed by us in source |
| Scheduler in place | Zero diagnostics for `sched/`, nothing trusted in the kernel | 51 min | 0.39 M | **not reached**: 257 → 152; residual classified |
| System V IPC in place | The same for `ipc/` | 41 min | 0.33 M | **not reached**: 204 → 142; residual classified; a vendored-macro fix removing 356 exclusions |
| Scheduler, round 3 (two passes) | Zero diagnostics with every outside fact a categorised ledger record; negative controls | 43 + 30 min | 0.62 M | **reached** after allowances were added for the second pass: 152 → 0; 0 assumed kernel invariants; 2 one-line bodies excluded; 9 of 9 seeded defects detected; 3 fix proposals |
| System V IPC, round 3 (two passes) | The same | 25 + 47 min | 0.82 M | **reached** after allowances were added for the second pass: 227 → 0 including generated code; 2 assumed kernel invariants; 54 generated bodies excluded; 9 of 9 seeded defects detected |
| Contract-library ablation | Build a contract library in tiers; measure each; build ledger and ratchet | 58 min | 0.47 M | 291 contracts; diagnostics −31%; found and removed an incorrect imported model |
| Independent review | Review this document and its evidence against the four criteria | 11 min | 0.21 M | 35 findings, most of them accepted and acted upon |

Wall times include builds and verifier runs. No human edited any agent's output; our own
part was writing the briefs (kept in `prototypes/briefs/`), checking the reports against
the sources, and the follow-up experiments described where they appear.

What this does and does not show:

* **Agents can operate the tools.** The kernel-scale experiments required building the
  kernel under a verifier or a custom compiler driver, working around tool defects, and
  writing analysis scripts; none needed help with that.
* **Agents report failure.** The experiments that missed their target say so in
  their first paragraph, and distinguish "checked" from "assumed" throughout.
  The briefs demanded this, with fixed acceptance criteria and negative controls;
  we consider that part of the method, not a property of the model.
* **Agents find what they were not asked for**: an incorrect contract in the verifier's own
  library, wrong assumptions in our briefs, a kernel hazard.
* **Agents finished two real modules — on the third attempt.** Told to assume nothing,
  an hour of agent time took each 1,500-line subsystem about 40% of the way by diagnostic
  count and stopped at its callees. Told to *declare* what they assume about callees and
  context, in categories, they closed both. Between the attempts stood a person reading
  the failure and rewriting the brief. That step is the part of the loop the design
  automates on paper (triage by class, the catalog as instructions) and the prototypes
  have not.
* **Nothing here measures the steady state** — the cost of keeping a verified module
  verified as it changes.
