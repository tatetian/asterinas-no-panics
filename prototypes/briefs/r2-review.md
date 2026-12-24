# Second independent review of a design document (read-only)

You are reviewing a design document — an mdBook under
`/root/Workspace/asterinas-no-panic/no-panic/` (sources in `src/`, chapter order in
`src/SUMMARY.md`) — that proposes how to formally prove the absence of panics in the
Asterinas OS kernel (Rust), backed by prototypes under `no-panic/prototypes/`.
The kernel sources are under `/root/Workspace/asterinas-no-panic/` (`kernel/`, `ostd/`).

A first review was done earlier (`/root/no-panic-tools/logs/review1.md`); the book has
since been revised substantially and new experiments were added. **Do not repeat the first
review. Review the book as it is now**, with emphasis on what changed:

- `src/overview/theorem.md` (revised theorem, assumptions A1–A8, conditions C1–C4);
- `src/design/rollout.md` ("The verification manifest", "conditional completion");
- `src/design/trust.md` (ledger categories), `src/design/concurrency.md` (support matrix),
  `src/design/ghost-context.md`, `src/design/catalog.md` (J5, J7), `src/design/contracts.md`,
  `src/design/agents.md` (evidence, lessons);
- `src/appendix/verified-modules.md` with `src/appendix/generated/round2.md` and
  `round3.md` — the reports behind them are `prototypes/verified-sched/REPORT.md`,
  `prototypes/verified-ipc/REPORT.md`, `prototypes/complete-sched/REPORT.md`,
  `prototypes/complete-ipc/REPORT.md`;
- `src/appendix/generated/ablation.md` (report: `prototypes/contract-ablation/REPORT.md`);
- `src/appendix/generated/status-table.md`, `criteria-table.md`, `agent-evidence.md`;
- `src/appendix/findings.md` (G.7–G.12), `src/appendix/census.md` (weighted estimates;
  script `prototypes/taxonomy/weighted.py`), `src/discussion/limitations.md`,
  `src/discussion/research.md`.

The document's owner set four criteria for the design: **Automated** (automatable with
agents, minimal human expert input), **Expressive** (verifies real, complex kernel code;
idiomatic Rust), **Systematic** (panic patterns enumerated and each shown to be covered),
**Sound** (high assurance; the verification tool chain may be trusted). The reader is a
kernel expert, not a verification expert.

## What to check

1. **Numbers and claims against the evidence.** For every number or factual claim in the
   files listed above that you can trace to a prototype report, data file, or kernel
   source line, check it. Report each mismatch with both values and both locations.
   Prioritise the round-3 claims: "zero diagnostics" for both modules, the ledger counts
   per category, `INV` counts, seeded-defect counts, line-churn counts, the technique
   tables, and the claim that the two modules' context records were cross-checked against
   the context analysis (`prototypes/ctx-effects-v2/results-ext2`, `results-ext3`,
   `EXTENDED-PROTOCOL.md`). You may recount diagnostics in the gzipped final logs.
2. **Overclaims and underclaims.** Where does the text claim more than the evidence
   supports — especially about soundness, about what "zero diagnostics" means, about
   automation, and about generality beyond two value-dominated modules? Where does it
   undersell something the evidence does support?
3. **Internal consistency.** Contradictions between chapters (percentages, counts, names
   of assumptions/conditions/categories, what is "demonstrated" vs "specified"), stale
   statements that predate the newer experiments, dangling references to things that are
   not defined.
4. **Design soundness of the new parts.** Is "conditional completion" well defined? Can
   a module be conditionally complete and still panic for a reason the ledger does not
   show (e.g. drop glue, function pointers, an `EXCL`/`DERIVE` body, a contract whose
   `condition_not_modelled` nobody discharges, assumptions made in one module that
   contradict another's)? Is the verification manifest sufficient to make C1–C4
   checkable? Are the ledger categories exhaustive and disjoint enough to assign owners?
5. **Readability for a kernel expert.** Places where verification jargon is used before
   it is explained, or where a table/number cannot be interpreted without the appendix.

## Output

Write the review to `/root/no-panic-tools/logs/review2.md` (the only file you write):

- a one-paragraph overall assessment against the four criteria;
- then findings, most important first, each with: severity (high/medium/low), location
  (`file:line`), what is wrong, the evidence, and a concrete suggested fix (wording or
  number). At most 30 findings; prefer fewer, well-verified ones;
- a short list of things you checked and found correct (so the authors know what was
  verified).

Do not modify anything under `/root/Workspace/asterinas-no-panic`. Do not run builds or
verifiers; reading files, grepping, and small Python scripts for recounting are enough.
