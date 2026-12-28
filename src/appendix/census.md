# A. Census of Panic Sites

Three measurements, at three levels, of overlapping populations. They count different
things, and section A.5 says how they relate.

## A.1 Source level: a syntactic scan

`prototypes/taxonomy/collect_sites.py` scans the non-test code of `kernel/core/src`
(767 files, about 141,000 lines) for expressions that *may* denote a panic site:

| Syntactic kind | Candidates |
|---|---:|
| `.unwrap()` | 805 |
| index expression `a[i]`, `a[i..j]` | 792 |
| `/`, `%` with a non-literal divisor | 123 |
| `.expect(..)` | 108 |
| `assert!` family (excluding `debug_assert!`) | 35 |
| `unreachable!` | 34 |
| slice APIs with a panicking path (`split_at`, `copy_from_slice`, …) | 32 |
| `RefCell` `borrow`/`borrow_mut` | 29 |
| `panic!` | 19 |
| `todo!` / `unimplemented!` | 4 |
| **Total** | **1,981** |

The scan over-approximates in some ways (array *types* and macro inputs look like index
expressions; divisions of floating-point or by constants) and under-approximates in others
(panics inside callees, overloaded operators, macros defined elsewhere).
It serves as a sampling frame, not as a count.

## A.2 Source level: classification of a sample

A random sample of 246 candidates, stratified by syntactic kind (seed `20261223`), was
classified by agents. For each candidate the agent read the surrounding code and its
callers and recorded: whether it is a real panic site; the sink; the justification class
(J1–J9) with a written explanation of *why* it cannot fire; whether it can fire after all;
and whether it runs at boot or at run time.

**81 of the 246 were not panic sites** — 68 of them "index" candidates, most of which are
entries of the system call table (`sys_kill(args[..2])` is macro input, not a slice
expression). The remaining **165 real sites** extrapolate to roughly **1,300 source-level
panic sites** in the core kernel.

{{#include ../../prototypes/taxonomy/results-class.md}}

The sample is stratified with unequal sampling fractions: rare syntactic kinds are
over-sampled (all four `todo!` candidates and four of 19 `panic!`s are in the sample, against one in seven to nine of
the others). Shares *of the sample* therefore over-state classes that are common among rare
kinds. Weighting each site by the inverse of its sampling fraction
(`prototypes/taxonomy/weighted.py`) gives the estimate for the population of about 1,310
sites:

{{#include generated/census-weighted.md}}

The two views agree on everything except J9, which drops from 4% of the sample to about
2% of the population — three of the seven J9 sites in the sample are `todo!`s.
Where this book quotes shares of "sites", it uses the weighted estimates.

Sub-kinds of the two largest classes:

{{#include ../../prototypes/taxonomy/results-subkinds.md}}

By sink:

{{#include ../../prototypes/taxonomy/results-sink.md}}

Can the site fire?

{{#include ../../prototypes/taxonomy/results-canpanic.md}}

150 of the 165 sites are on run-time paths; 15 execute only during boot.

### Reading the result

The percentages are shares of one population: panic sites written explicitly in
hand-written, non-test code of `kernel/core/src`, an estimated 1,310 sites (±80). Panics
inside callees, overloaded operators, OSTD API conditions, drop glue, and generated
code are outside it.

* **Value facts (J1–J5) account for about 53%** of the sites (47–59%); these are the
  province of refinement types.
* **Context (J6) and structure (J7) account for about 44%** (38–51%). No amount of
  arithmetic reasoning addresses them. This is the measurement that led to the
  three-pillar design. The sum is more robust than its parts: whether a fact is filed
  under J5, J6, or J7 depends in part on how one would prove it.
* **`unwrap` on `Option` alone is 47% of the sample.** Bounds checks are 13%.
* **About 3% of the sites were judged able to fire or possibly able to fire**
  (weighted; 4% of the sample). Extrapolated, that is about 35 sites in the core
  kernel. The estimate rests on six sampled sites, and its sampling interval is 6 to 65. The six are of two kinds:
  * *Three stop a boot that cannot continue*, for example because the first program cannot be started. They stand for about 25 of the 35. They are deliberate, and the theorem
    [allows](../overview/theorem.md#fatal-sinks) them once they are marked as such.
  * *Three can fire while the kernel runs*: one `unwrap` in exFAT and two unfinished pieces of code. They stand for about 10 of the 35 and
    need a code change. With so few observations the true number could be as low as 3 or several times 10.

  The judgement errs toward "cannot fire", so the true numbers are more likely higher than lower. They also say nothing about human effort:
  a site that cannot fire may still need a refactoring or a trusted contract that a person
  has to approve.

### Quality of the classification

The classification is the judgement of language models reading code, and should be read as
such. We spot-checked a random subset of the records against the sources: the stated
justifications were specific and accurate (naming the constructor that establishes a
range, the function that takes an `Option`, the macro that consumes a token), and the
class assignments were consistent with the definitions. Two systematic biases should be
expected: agents tend to accept a plausible "cannot happen" argument (so "can fire" is a
lower bound), and the boundary between J5, J6, and J7 is sometimes a matter of how one
would choose to prove the fact.
The 95% intervals in the tables reflect sampling error only, not classification error. So the split "53% values, 44% context and structure" is best read as "about half and half".
For the individual classes they are Wilson intervals on an effective sample size, which
behave sensibly for classes with one or a few sites; for the two combined rows and for
the population size they come from the stratified estimator
(`prototypes/taxonomy/weighted.py`).

**One label per site is a simplification.** The agents assigned each site the class of
its main fact and, where they saw one, a secondary class. 54 of the 165 sites (33%)
have a secondary class. The most frequent pairs are structure with shared state (11
sites: the object graph has the right shape *and* a lock protects it), callee with
local (10), structure with caller (6), and context with shared state (6). The tables
count each site once, under its main class. No rule was given to the agents for
choosing the main class, and the three agents classified disjoint thirds of the sample,
so there is no agreement figure from the original classification.

## A.3 Binary level

The [binary audit](binary-audit.md) counts call sites of panic entry points in the
optimised image: 10,535 in total, 4,960 inside `aster_core` functions, 706 with innermost
source line in `aster-core`.

## A.4 Verifier level

Flux's whole-crate run ([Appendix B](flux-trial.md)) reports every call whose panic freedom
it cannot establish: 21,476 diagnostics without contracts, 14,782 with the contract
library, which correspond to 11,416 distinct open records. Without contracts the list is
dominated by missing library knowledge. Of the 14,782, at least 4,400 state a condition on the kernel's own code or context, so they would remain with a
complete library. For another 7,900 the effect of the callee is unknown. Some of those will remain too.

## A.5 Reconciling the three numbers

| Level | Count | What is counted |
|---|---:|---|
| Source, syntactic | ≈ 1,300 | panic-capable expressions written in `kernel/core/src` |
| Verifier, with the contract library | 11,416 records (14,782 diagnostics) | calls to possibly panicking functions and unproved checks, per generic function body, including macro-generated code |
| Verifier, known to remain with a complete library | ≥ 4,400 diagnostics | a lower bound: conditions on kernel code and context |
| Binary | 4,960 | call instructions to panic entry points inside `aster_core` functions after inlining and monomorphisation |

The source count is the smallest because one written expression can hide several checks
(`a[i..j]` has two; `x.lock().items[k].unwrap()` has more), because macro-generated and
derived code is not written in the source, and because panics inside *callees* —
`Vec::remove`, `split_at`, OSTD functions — are invisible to a syntactic scan.
The verifier and the binary count different things (generic bodies and monomorphic instances, before and after
optimisation), so the similar size of two of these numbers means nothing.

The number that matters for effort is none of these: it is the number of distinct
*facts* — invariants, contracts, context requirements — needed to discharge them, which the
taxonomy suggests is far smaller, since one fact typically discharges many sites.

## A.6 A second axis: the form of the fact

The classes J1–J9 say where a justifying fact lives. Whether a quantifier-free
refinement checker can *state* it, let alone prove it, depends on its logical form.
After an external review of this book, a fourth agent re-read all 165 sites and assigned each a form
(`prototypes/taxonomy/form.jsonl`; brief in `prototypes/briefs/`). Where two forms
applied, it was told to choose the one that is hardest to state.

{{#include generated/census-form.md}}

What the table shows:

* **The two axes agree closely.** Every context site is a fact about order or phase;
  33 of 36 structure sites are relations across objects; 68 of the 75 sites in J1–J4
  are predicates on one value or relations within one object. For this sample, "where
  the fact lives" predicts "what form it has", which is why the catalog can be organised
  by class.
* **J5 is the exception.** Its eleven sites spread over five forms. "Protected by a
  lock" says who may change the data and nothing about what is true of it.
* **About half of the sites have a fact that a local quantifier-free refinement can
  state:** {{#include generated/census-form-numbers.md}}. That is the share the verifier
  can address with annotations on the types in scope and contracts on the functions
  directly involved. It is a little below the 53% of J1–J5, because four J5 sites and
  a few J1 and J3 sites need more.
* **Quantified facts are rare among explicit sites** (3 in the sample). The two
  subsystems of [Appendix D](verified-modules.md) met three relations between the
  contents of collections in about 2,300 lines, so the census may understate them:
  such facts tend to sit behind a library call or an iterator, outside this population.

**A second opinion on the classes.** The same agent was asked whether it agreed with
each site's class: it agreed on {{#include generated/census-agreement.md}}. Three of the
eight disagreements move a site out of J7 into a value class, three move a site out of
J5, and two concern allocation failure, which the project's assumptions exclude. This is
not an inter-rater agreement figure in the usual sense: the second classifier saw the
first label and its reasoning. A blind second classification has not been done.

Like the first classification, this one is an agent's judgement of what *would* prove
the fact. It is not a proof attempt, and it has the same sampling frame.
