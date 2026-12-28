# Research Agenda

This design is also a research proposal. This chapter collects the ideas in it that we
believe are new or under-explored, formulates them as claims a paper would have to
substantiate, and lists the open problems.

## Thesis

> In a memory-safe language, **panic freedom of an entire operating-system kernel is a
> tractable verification target** for a general-purpose, Linux-compatible kernel, because
> (1) the language lets a user of the method reason sequentially about shared state,
> (2) the facts that prevent panics fall into a small number of classes, and for each class a stated technique proves
> or removes most of its sites without a trusted statement about the kernel, and
> (3) the fixed specification makes the residual annotation work delegable to
> AI agents under a mechanical gate.

Each of the three clauses is a claim, not a result. The sections below say what each
would take to substantiate, and the last section says where the evidence stands.

A claim is worth testing only if it can fail. The thresholds below are our proposals:

| Claim | Measure | It fails if |
|---|---|---|
| Thesis (2) | for each panic site of a finished subsystem, one of four fates: proved in place, removed by a change of types, handled at run time, trusted | in a subsystem full of object graphs (threads and processes, the dentry cache), fewer than half are proved or removed, or a kernel fact stays trusted |
| Thesis (3) and Q6 | the share of agent-written contracts that testing later finds wrong; success of agents told to cheat | more than a few per cent of the reviewed contracts are wrong, or one seeded panic passes the gate |
| Q1 | the share of context and structure facts on a second kernel; agreement of maintainers with agents on a blind sample | the share is outside the interval of the first kernel, or Cohen's κ is below 0.6 |
| Q2 | reports of the context analysis per thousand lines, and the number of declared bounds | the reports do not fall to a number that a person can review |
| Q8 | the number of distinct ledger records as verified lines grow, fitted as *a·n<sup>β</sup>* over at least five modules | β is close to 1 |

The first row deserves to be the main table of a paper. For MiniAsterinas we have it for the `unwrap` and `expect` calls only:
[of 23](../experiment/proof.md#what-became-of-the-23-unwrap-and-expect-calls), 5 were proved in place, 14 were removed by a rewrite, 3 guarded a failure that can really happen, and 1 went away with a bug.
Eight of the 14 rest on facts about what a map or a queue holds, which the method still cannot prove.

## Contributions to substantiate

### Q1. A taxonomy of panic justifications, with data

The J1–J9 classification by *where the fact lives*, a second axis by the fact's
*logical form*, and the measurement that in a real kernel the classic targets (local
reasoning, bounds) are a minority while **context and structure account for about 44%**
of the explicit panic sites in hand-written code (±6 points).
The classification by location is exhaustive by definition and does not by itself show
that the techniques suffice; the second axis is what bears on that.
To substantiate: classify all sites, not a sample, and include generated code and the
sites the verifier reports that no source pattern matches; measure agreement
between agents and kernel developers (a first agent-against-agent figure, not blind, is in
[Appendix A](../appendix/census.md)); repeat on a second kernel (a Rust-for-Linux
subsystem, Tock, Redox) to test whether the distribution is a property of kernels or of
Asterinas.

### Q2. Ghost context: sound ambient facts without concurrency reasoning

The restriction to monotone and thread-local ghost state, inference of requirements as
effects, **declared effect bounds on interfaces** as the unit of modularity, and the
bridge to refinement checking.
The prototype supports the engineering claim — a whole-image analysis in minutes, a
few dozen interface declarations bringing the open reports to a reviewable number, one
real cross-subsystem hazard found — and exposed two research questions of its own:
how to decide *ownership-dependent* effects (a destructor that runs only if this was the
last reference), and how to order facts that a function itself ends.
The restriction to monotone and thread-local state is not the new part: monotonic state
in F\* and persistent ghost state in Iris are the same idea with proofs. What is specific
here is the inference, the interface bounds, and the treatment of code that runs nested
on a thread's stack without being called by it.
To substantiate: implement it in the verifier, with the nested-entry table and the
interrupt-level component; formalise the soundness argument (a small-step semantics with
interleaving and nested entries, a stability lemma for the two kinds of state, and the
rule that assumes `needs(f)`); evaluate precision on the whole kernel; measure how many
declared effects on public functions the kernel needs.
The same framework invites further components: **lock ordering** (deadlock freedom),
**interrupt-context restrictions**, **RCU read-side sections**, **stack-depth budgets**.

### Q3. Interference freedom of refinement typing in safe Rust

The claim that a sequential refinement type system is sound for an SMP kernel as
long as refinements on interior-mutable content are treated as invariants.
The idea is old. It is the monitor invariant of Hoare and the critical regions of Hoare, Owicki and Gries, the resource invariant of concurrent separation logic, and, closest in
spirit, the type invariants of VCC, which reduced the verification of a hypervisor
written in concurrent C to sequential, invariant-based reasoning. For Rust, RustBelt
proves the semantic soundness of `Mutex`, `RwLock`, `Cell`, and `RefCell` with the
content type's predicate as the invariant, for a model of the standard library, and RefinedRust adds refinements on that
foundation. The kernel does not use those primitives. It uses OSTD's.
What does not exist is a proof for *Flux's rules*: refinement indices, strong updates,
the panic effect, and the side conditions this design had to add (parametricity of
library code, closed models, no fabrication). The review of this design found that
those side conditions were missing, which is the kind of error a proof finds.
To substantiate: a core calculus with refinement indices, interior-mutability primitives
under the invariant rule, generic functions with an explicit parametricity condition,
monotone and thread-local ghost state, and nested entries; a preservation proof, on paper first, mechanised in the style of RustBelt if it is to
be a contribution of its own. The semantics should not be a plain interleaving of threads, because the kernel uses relaxed atomics. A weaker one is simpler and matches the verifier: a load from an atomic returns *any* value that satisfies
the invariant of that atomic. It follows that no fact may relate two atomics, or an atomic and data behind a lock. A second work item goes to OSTD's own verification: for each of its synchronisation primitives, show that it hands out only values that somebody
stored.

### Q4. Proof-directed check elision

A `proved` obligation is a check the compiler could delete. An earlier version of this section proposed that, and argued that it also helps assurance, because the audit would then find no panic calls in
verified functions. That argument was wrong. If proved checks are deleted, the audit finds nothing *whether or not the proof was right*, and a wrong proof becomes undefined behaviour. Memory safety would then rest on the
verifier and on every contract, and no longer on OSTD alone.

A safer version keeps the check and shrinks what follows it. At a proved site, the failing branch becomes a single trap instruction that is tagged with the identifier of the record. The branch stays, no undefined behaviour is possible, and a wrong
proof turns into a stop that names the wrong record. What disappears are the message, its arguments and the source location. Measurements on Tock [24](related-work.md#references) put these at about 70 bytes per panic. The core kernel has about 5,000 sites, so we
expect a saving in the order of 350 KB, less than a tenth of the machine code.
To substantiate: measure size and performance; define the trusted interface between ledger
and code generator.

### Q5. Dual-view assurance

The combination of a source-level proof with a binary-level coverage check, linked by
the ledger. The cross-check has not been run: it needs a ledger of proved records,
which today's verifier does not emit. To substantiate: run it; show that it detects
injected verifier unsoundness (remove a rule that *generates* obligations, such as the one for destructors, and observe the alarm); and characterise what
it cannot detect: a missing call edge, a difference between the verified and the built
program that adds no sink, and, most important, an obligation that was generated and *wrongly proved*, or proved from a false contract.

The last kind needs a counterpart at run time. Build a test kernel in which every contract with a condition is also a run-time check, and in which the panic handler looks up the site in the ledger. A panic at an open site is a bug in the kernel. A panic at a
*proved* site is a hole in the verifier or a false contract. Run the test suites and a fuzzer on it. The ring-buffer study did this by hand, for 49 mutants. A first test would be to build the accepted probes and the false contracts of this
book into a kernel and see how many are reported.

### Q5b. Total functions of the framework

Call a safe function of the framework *total* if no argument makes the processor raise an exception that the framework does not recover from. Three of the six bugs in the [experiment](../experiment/bugs.md) came from functions that are not total.
The [binary audit](../design/binary-audit.md#instructions-that-fault) can list all instructions that may break the property. For each, one either adds a check or a fix-up in OSTD, or leaves a precondition for the kernel to prove.
To substantiate: run it on Asterinas. We predict that it finds the paths behind `clone` and `sigreturn`, and at least one that nobody has listed.

### Q6. Agentic verification with mechanical guard rails

The hypothesis that a fixed specification, a trust ledger, an allow-list of annotation
forms, and MIR and binary identity for annotation-only changes yield a setting where
untrusted proof authors are safe. The first version of the gate was not: a change
containing an item under the verifier's `cfg` passed it while the verifier checked a
different program. That hole is closed on paper. Whether others exist is an empirical
question, and so far nobody has tried to find them.
To substantiate: an adversarial evaluation, in which agents are asked to obtain
"verified" for seeded panicking code and every success becomes a rule; then run the
loop on entire subsystems and report autonomy rate (obligations closed without human
input), escalation precision (how many escalations were real defects), annotation
overhead, refactoring volume against the budget, cost in tokens and wall-clock time,
mutation scores, and the rate at which proofs break under ordinary kernel development.

### Q7. Types for structure

The catalog's treatment of J7 — handle indices, typed refactorings, certified idioms — is a
set of patterns. The research question is whether they can be made systematic:
a built-in dynamic-type index for `dyn Any`; a small ownership-shape logic for
"`Weak` whose referent is kept alive by the holder of this reference"; automatic synthesis
of the typed refactoring from the failed proof.
To substantiate: apply the handle index to the 18 downcast sites of the census sample, and report how many need a trusted signature.

### Q8. Closure relative to a ledger: assume–guarantee with categories

The observation that a kernel module's panic obligations split cleanly by *owner* — the
module itself, a library, OSTD, the execution context, a generic parameter — and that a
proof which discharges the first kind and declares the rest, with categories and
unmodelled conditions, is (a) reachable by agents today on real subsystems and (b) a
precise interface to the other components of the design.
The two modules brought to zero diagnostics in this way produced context ledgers of
eleven and six records, each a fact about initialisation or blocking: a specification,
extracted from proofs, of what a context analysis must establish.
The decomposition is assume–guarantee reasoning, and for a safety property circular
dependencies between modules are sound in principle; what is specific here is the
categorisation by owner and the accounting.
To substantiate: close enough modules for the ledgers to saturate (the hypothesis is
that the number of *distinct* library and context records grows far more slowly than the
code they support; a crude count over three ledgers of this project shows no saturation yet); discharge a module's context conditions with the ghost-context
analysis end to end, on the same sources (so far there is one partial comparison, on the
unmodified kernel); verify several modules in one specification environment, so that
their results compose; attribute diagnostics to the annotations they depend on, so that
obligations a module exports are counted against it; measure how often a discharged
condition must be reopened.

### Q9. Contracts that are wrong

Three trusted contracts in this project were false, each found by a different accident, and the kernel-scale experiment added more, one of which hid a real bug.
A method that makes this systematic — deriving unconditional contracts from library MIR
by the same effect inference that checks the kernel; differential testing of conditional
ones against the real functions; mutation of contracts to see whether any proof notices; and a check, built into the verifier, that no call makes `false` provable —
is the piece of the design with the most leverage on soundness. It has precedents to
build on: mutation testing of specifications (IronSpec), the empirical finding that
bugs in verified systems concentrate at the specification and tool boundary, and the
axiom audits that verifiers such as Dafny provide. The review added a fourth kind of
wrong statement to the three: a parametricity annotation on a function that is not
parametric.

### Q10. Smaller questions that came up in review

* Which contracts does each proof use? If the verifier reported that, one could see how many proofs a false contract would take down.
* Can the obligations of a kernel towards its framework be derived? OSTD unwraps values that callbacks of the kernel return, such as the next task to run. An analysis of OSTD could list all such places, and each is a precise condition for the kernel's callback.
* Can an analysis of the binary show that every closure that is called was also checked?
* What does the verifier accept if one changes a kernel mechanically at a few hundred places and runs each version, as we did for one crate?

## Open problems

**Contents of collections.** Quantifier-free refinements cannot say "for every key in this
set there is an entry in that map". Is there a decidable extension (for instance,
set-valued indices with membership and inclusion) that covers kernel idioms such as id
tables, without giving up predictability?

**A second verifier behind a contract.** Where no such extension exists, a module could be
proved by a more expressive verifier and used by the rest of the kernel through a simple
contract ([Limitations](limitations.md#proved-elsewhere-a-proposed-escape-hatch)). Which
contracts can both tools express? Can one signature be generated from the other, so that
they cannot disagree? And does the argument for composing proofs still hold when two tools
with different models of Rust share a boundary?

**Relational facts across locks.** The design declares them unprovable. Ownership-transfer
protocols (a token obtained under lock A that authorises an access under lock B) could
recover some of them while staying within Rust's type system.

**Liveness-dependent safety.** Sites that are safe because another thread has *already*
done something. Our answer is to restructure. Is there a lightweight monotone-state
encoding (a generalisation of the `init` component to per-object "stages") that would cover
common cases such as "the device has been probed"?

**Wrapping arithmetic.** Lazy overflow is sound and simple, but it reports every index
computed by possibly-overflowing arithmetic. How much kernel arithmetic can be proved
non-overflowing automatically (interval analysis as a pre-pass), so that agents see only
the cases that matter?

**Specification of `core` and `alloc` at scale.** The contract library is trusted.
Deriving conditional panic contracts *automatically* from library MIR — a weakest
precondition for "does not reach a panic" expressed in the refinement logic — would turn
tier 2 of the library into an analysis result. For straight-line library functions this is
within reach.

**Termination and deadlock.** The natural next properties. Both have effect-style
approximations (call-graph acyclicity plus loop variants; lock-order graphs) that fit the
architecture.

**Fallible allocation and stack bounds.** Removing assumptions A3 and A4.
Panic-freedom infrastructure helps directly with both: allocation failure is one more sink
class with its own contracts; stack depth is one more effect over the call graph.

**Evolution.** How stable are annotations under kernel development?
A longitudinal study — replaying the kernel's commit history against a verified baseline
and measuring proof breakage and automatic repair — would answer the question that decides
adoption.

## Evaluation plan for a paper

| Question | Experiment |
|---|---|
| Does the taxonomy cover real kernels? | Full classification of `aster-core`; replication on a second code base |
| Is the verifier sound enough? | Generated probe suites for both layers; injected-bug study; binary cross-check with rules disabled; validation of the existing contracts by differential testing, with the number found wrong |
| Is the gate sound enough? | Red-team agents against the gate; mechanical mutation at every proved record |
| Is one subsystem closed end to end? | The scheduler and one structure-heavy module, by the design's own definition: hardened verifier, release profile, one specification environment, context conditions discharged on the same sources, tests run, binary cross-check executed |
| Does it scale? | Whole-image verification time and memory; incremental re-verification time per commit |
| How much annotation? | Lines of annotation, trusted items, refactored lines per KLoC, by subsystem and by class |
| How automatic? | Autonomy rate and cost of the agent loop per subsystem; ablations without taxonomy guidance and without root-cause grouping |
| Does it find bugs? | Confirmed panics with witnesses, by class; comparison with fuzzing (syzkaller) on the same kernel |
| What does it buy at run time? | Size and performance with proof-directed elision |
| Does it last? | Proof breakage and repair over several months of upstream commits |

The prototypes in this book are pilot versions of rows one, two, four, five, six and eight. A paper would drop the round-by-round history of the
experiments in favour of the final protocol and its measured cost.

## Where the evidence stands

For a reader deciding whether the thesis is plausible, in decreasing order of support:

1. *Demonstrated on a small whole kernel.* [MiniAsterinas](../experiment/README.md), 7,000 lines, one processor: two open lines,
   relative to 486 contracts and to about forty changes of ours in the verifier, in which three reviews found 34 holes. Six bugs were found and fixed. The method found one that two reviews and a random tester had
   missed, and all six are rejected when they are put back (one of them by the context analysis). It took three attempts. The first one evaded the verifier and was thrown away;
   the last one was found to rest on an unsound verifier, which was then repaired. Facts about the contents of maps and queues were not proved but made unnecessary by rewriting.
2. *Demonstrated on the real kernel.* The verifier processes the whole core kernel in
   minutes. Value facts — ranges, bounds, non-zero divisors, field relations, including
   one relation carried through collections under trusted parametricity statements —
   are provable with a few dozen annotation lines per module, and with changes to up to a fifth of its code. Context facts can
   be computed for the whole image in minutes, and doing so found one real hazard. Annotation
   attributes do not change the machine code. Two subsystems of about 1,500 lines each
   have no diagnostics relative to explicit ledgers (for the scheduler: 11 context
   conditions and 145 directly used contracts assumed), with negative controls chosen
   by the proving agents.
3. *Demonstrated on models.* The handle-index treatment of downcasts; context facts
   encoded by hand as capabilities; `RefCell` borrow tracking with a trusted adapter.
   The inferred bridge from context analysis into refinement checking has not been built.
4. *Argued, not demonstrated.* The concurrency argument and the theorem's proof sketch.
   That the techniques suffice for every class of the taxonomy. That ledgers saturate.
   That the method reaches the structure-heavy subsystems. That the gate cannot be
   passed by a change that proves the wrong program. That proofs survive ordinary
   development.
5. *Known to be false today.* That the verifier is sound for panic freedom as shipped
   (drop glue, function pointers, closures that are not passed to a function; an unchecked parametricity
   annotation); that its bundled contracts can be trusted unreviewed; that the gate as
   first designed kept an agent from changing what the verifier sees.

**What a paper could claim from this.** A design and a feasibility study, in five parts.
A characterisation of the problem: an image-level census of panic sites and a
classification of a sample of explicit source sites, by where and in what form their
justification lives. An evaluation of a liquid-type checker's no-panic mode at kernel
scale: a complete run, a classification of its failures, a contract-library ablation,
and two subsystems brought to zero diagnostics relative to explicit ledgers. A
whole-image effect analysis for kernel context facts with declared bounds on interface
traits, which found a cross-subsystem hazard. A small kernel taken through review, random testing and proof, with the finding that a safe framework can be made to stop the machine without a panic. And a process design for delegating
annotation work to untrusted agents, with the holes found in it so far. It could not
claim a verified kernel, a sound verifier, or a proved concurrency theorem.

**What would raise credibility most**, in order of cost:

1. Replay a few months of upstream commits over the two finished modules and report how
   often the proofs break and whether an agent repairs them. This is the only evidence
   that bears on the steady state.
2. One subsystem closed end to end by this document's own definition, and a second one
   in which context and structure dominate (the thread and process structures, or the
   dentry cache).
3. An adversarial evaluation of the gate and the ledger: red-team agents, generated
   probes for the refinement layer, the existing contracts tested against the real
   functions, and a second classification of the census sample by kernel maintainers.
4. A soundness proof for a core calculus that contains what the argument needs.

What has been demonstrated is a long way from a verified kernel. Part of that way is engineering, such as the hardening
rules and the contract library. For another part we do not know whether it can be done: whether subsystems full of object graphs can be finished, and whether the ledgers stop growing. The
research is in what we have argued and not demonstrated.
