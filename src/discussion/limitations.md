# Limitations

This chapter states what the design does not achieve, where the evidence is thin, and what
could go wrong. It starts with the property itself, goes through the four goals (sound, expressive, automated, systematic), and ends with scale and threats to validity.

## Limits of the property

**Panic freedom is not correctness.**
A kernel that returns the wrong answer, corrupts a file, or leaks a capability satisfies the
theorem. The proof says that a specific class of failure — the kernel giving up — cannot
happen.

**Panic freedom is not availability.**
The theorem says nothing about deadlock, livelock, unbounded loops, or starvation.
The gate flags new loops without an exit and new calls that never return, which makes it harder for the *proof effort* to turn panics into hangs,
but pre-existing hangs are out of scope. Termination and deadlock freedom are separate
properties with separate techniques (lock-order analysis is a natural next effect in the
ghost-context framework).

**The excluded failure modes are real.**
Memory exhaustion and stack overflow are assumed away (A3, A4).
In today's kernel both end in a panic or a fault.
The assumption about memory can also hide a mistake: in the
[kernel-scale experiment](../experiment/proof.md#what-the-proof-did-not-say), a program could exhaust the memory of a
kernel with a finished proof, at no cost to itself. More generally, the proof accepts an allocation whose size a user program chooses, as long as the size does not overflow. No check in this design
flags such sizes. (Biscuit [38] shows that the memory needed by each system call can be bounded by a static analysis.) A deployment that needs the full
guarantee must address them: fallible allocation in the kernel's own containers, and a
stack-depth analysis — for which the call graph built here is the starting point, with
recursion and dynamic dispatch as the hard parts.

**CPU exceptions in kernel mode** are only partly covered. Some are expected, and OSTD
recovers from them: a fault while copying from user memory becomes an error return.
Memory safety (A1) rules out the ones that come from wild pointers. Machine checks depend on
the hardware (A6). An earlier version of this chapter said that the rest depend on hardware
and firmware as well. That was wrong. A privileged instruction also raises an exception when the
kernel gives it a bad value, and that value can come from a user program. The
[kernel-scale experiment](../experiment/proof.md) found three such bugs, and the theorem now
counts these exceptions as fatal.
What remains is the question whether the list of such instructions is complete. Reading OSTD's assembly does not settle it, because
OSTD also executes privileged instructions through third-party crates (`x86`, `x86_64`). The [binary audit](../design/binary-audit.md#instructions-that-fault) can settle it, since it
decodes every instruction of the image. That part of the audit is specified and not built. For each instruction there are two remedies. One is a
precondition that the kernel must prove, as in the experiment. The other is a fix-up in OSTD that turns the exception into an error, as Linux does when it restores a bad floating-point state.
The second needs no proof in the kernel. So far the list has been made by hand, for one architecture, and only for the four functions that MiniAsterinas uses.

**Fixing can change behaviour.**
Where the proof effort finds that a site can fire, the fix is a design decision:
return an error, validate earlier, change an interface. The design routes these to people.
It follows that a verified kernel is not the current kernel plus annotations;
it is a kernel in which a number of "cannot happen" assumptions have been replaced by
error handling. That is the point, but it is work, and it has compatibility implications
that verification cannot assess.

## Sound

**The theorem is a sketch with unchecked premises.**
[The theorem chapter](../overview/theorem.md) states five conditions and gives a proof
sketch. None of the conditions is checked completely today. Two of them (same program, side conditions of the proof rules) are
checked by no tool at all, and were absent from this design until a review pointed out
that the theorem did not follow without them. The proof itself has not been written.
A reader should treat the theorem as the specification of what must be established.

**The verifier is trusted, and it is young.**
Flux's no-panic mode is recent. Probing found five accepted programs that panic because
a path to a panic is not followed, and one more that is accepted because a trusted
annotation about library code was false ([Hardening](../design/hardening.md)); an agent
found an incorrect iterator model in the specifications shipped with the tool; and the
ring-buffer case study found that, in the kernel's own build configuration, the tool
ignored built-in checks inside library functions
([Findings G.14](../appendix/findings.md#g14-verifier-built-in-checks-in-library-bodies-were-ignored)).
That last defect is fixed in our copy. It had been present in every run reported in this
book, and no probe had caught it. There will be more. Both probe suites were written by hand from lists of what might go wrong,
and the second list came from a reviewer. The mitigations — probe suites, mutants, binary
audit — reduce the risk of an *unnoticed* gap, but the argument for the
theorem is only as good as the rule set and its implementation.
A mechanised soundness proof of the type system with respect to MIR semantics does not
exist; Flux's published metatheory covers a core calculus, without interior mutability,
trait objects, or the panic effect.

**The invariant rule depends on statements about library code that were not recorded.**
A refinement on the content of a lock or a container is an invariant only if the
library functions in between are parametric in that content. The experiments told the
verifier so 30 times with `assume_parametric`, on `lock`, `deref`, `Arc::clone`,
`BTreeMap::get`, and others. Those we inspected are true. None is in a ledger, no rule
of the experiments would have rejected a false one, and a false one makes the verifier
accept a division by zero. The same goes for external types given a range model
(nothing forces every mutator to have a contract) and for the 131 types of the core
kernel that can be created from raw bytes.

**The gate had a hole, and may have others.**
The check that annotations are inert compared two builds that the verifier never saw.
An item under the verifier's `cfg` passes it and makes the verifier check a different
program. The fix (an allow-list of attribute forms, and a MIR comparison) is specified
and not implemented. No adversarial evaluation of the gate has been made.

**The interference-freedom argument is informal.**
[Concurrency](../design/concurrency.md) argues that refinement typing over safe Rust is
sound under preemption and SMP without a concurrency logic. The idea is the classical
lock invariant. RustBelt proves it for a model of the standard library's primitives. The kernel uses OSTD's own locks, RCU and per-CPU cells, for which no such proof exists. Nor is it
established for this tool's rules, or for atomics with relaxed ordering, whose behaviour is not a simple interleaving of threads. The argument here is prose,
and the review found it incomplete in two places (the side conditions above, and
handlers that run nested on a thread's stack). Formalising it is listed in the
research agenda.

**Lazy overflow mode is a point of dependence.**
The claim that wrapping is modelled soundly rests on one configuration option and nine
probes. If a primitive operation is missing from the lazy treatment (say, a shift or a cast
handled as exact), the verifier would be unsound for release builds in that corner.
This deserves a systematic test generated from MIR's operator list.

**Contracts for OSTD and `core` are assumptions until proved.**
A single wrong conditional contract can invalidate many proofs.
Differential testing finds wrong contracts only on tested inputs.
This is not hypothetical: before the kernel-scale experiment, three contracts that we or the tool's authors had written down
as true turned out false within this project (the self-`Weak` idiom without its
`try_unwrap` condition; `Formatter::debug_struct` as never panicking; a finite-size model
for all iterators). Each was caught by a different party — a reviewer, an agent told to
cite sources, an agent told to distrust imports — and none by a mechanism that exists
as a tool today. The [kernel-scale experiment](../experiment/proof.md) added more: the first contract for `FsBase::new` said "never panics" and hid a real bug,
and tests found others that were too loose.

**The ghost-context mechanism is specified but not implemented in the verifier.**
The prototype implements the analysis separately; the bridge to the refinement checker
(assuming `needs(f)` inside `f`) is described, argued, and untested.
Its soundness depends on the entry-point protocol being right, which is a statement about
OSTD's behaviour, and on the protocol being *complete*. The prototype's is not: OSTD
calls nine kinds of injected handlers on the stack of the thread that triggered them
(after a task switch, on a page fault, when logging), and two of them borrow a
thread-local cell. A rule that looks only at call edges misses a borrow held across
such a point. The nested-entry table that closes this, the interrupt-level component,
bounds on stored callbacks and on destructors of trait objects, and declared effects on
public functions are all specified in this revision and not prototyped.
The design also assumes that kernel-mode code is rescheduled only at explicit points,
which is how we read today's OSTD and which its maintainers should confirm.
The ordering requirements for facts that a function itself ends (lifecycle state, boot
phase) are designed and not prototyped; per-CPU initialisation has no model; and one
family of reports — a reference-counted handle dropped under a spin lock, whose
destructor may sleep *if* this was the last reference — cannot be decided by an effect
analysis at all, because the deciding fact is about ownership.

**Certified idioms are paper proofs.**
A checker verifies the conditions of an idiom at each use. That the conditions suffice is argued on paper, and trusted. The checkers have not been built.

**Compiler-level gaps.**
The verifier and the code generator consume the same MIR at a *similar* stage, but not at
an identical one: optimisations after the verifier's snapshot could, in the presence of a
compiler bug, change panic behaviour. A2 covers this formally. The audit notices only the case in which the difference adds a sink that no record
accounts for.

## Expressive

[Flux: Known Issues and Wish List](../appendix/flux-issues.md) is the consolidated
inventory of tool limits, examples and upstream status. The consequences for this
design are discussed below.

**Facts that liquid types cannot state.**
Refinements are quantifier-free. Universally quantified properties of collection contents
are expressible only through element types (`Vec<T{..}>`), which covers "every element
satisfies P" and nothing relational: "sorted", "no duplicates", "`map[k]` exists for every
`k` in `set`" are out of reach. Sites that depend on such facts must be restructured
(return `Option`, use an API with a precise contract) or trusted.
A third way, to prove them with a second verifier, is proposed
[at the end of this section](#proved-elsewhere-a-proposed-escape-hatch).
In the census sample only 4 of 165 sites were of this kind (J7 "membership"), but that
understates their weight: in both subsystems we verified in place, facts of this shape
were the hard part of the module's own logic. Their fates differed. That queued
operations hold indices valid for an array stored elsewhere was *proved*, by carrying the
bound in the element type through three containers and a lock. That a bitmap mirrors
which queues are non-empty was *not* proved; the code was changed so as not to need it.
That an identifier passed to `free` is currently allocated was *assumed*.
A panic site is one line; the invariant that protects it can span a data structure.

**Cross-structure liveness and membership** (the rest of J7) are handled by refactoring or
by error returns, not by proof. Where neither is acceptable to maintainers, the design has
no answer short of a trusted annotation.

**Iterator-heavy code.**
Closures are supported, but precise postconditions through adaptor chains
(`iter().enumerate().filter(..).map(..)`) are often not inferable.
In the prototypes this was the most common reason to rewrite code as a loop.

**Bit-level reasoning** needs the bit-vector theory, which is slower and interacts poorly
with integer arithmetic in the same formula. Kernel code that mixes masks with indexing
(page-table and bitmap code) will need helper lemmas.

**Unsupported Rust features.**
We hit internal errors on some constructs (closures in certain trait positions, calls
through `&dyn Fn`, a few generated items). Each is fixable, but "allows idiomatic Rust"
currently has exceptions, and their list will change with every tool-chain upgrade.

**Very large functions.**
One function of about 300 lines with a dense chain of bit tests (`fill_feature_info`)
exhausted the solver. Such functions must be split or excluded; the former is usually an
improvement, but it is the tool dictating code structure.

**`unsafe` and assembly.**
There is no hand-written `unsafe` in any kernel crate. There is macro-generated `unsafe`
in them (the `Pod` derives, for example), OSTD and the third-party crates contain
`unsafe` and assembly, and for all of those the refinement checker treats raw pointer
operations as opaque. Assumption A1 covers their soundness; the project started from it
for OSTD, and this design extends it to the rest of the image. The lint that forbids
`unsafe` is not set in ten library crates under `kernel/libs`, and a lint can be
overridden locally, so the absence of `unsafe` is a property the gate must check and
not one the build guarantees.

### Proved elsewhere: a proposed escape hatch

The limits above raise a fair question. If refinement types cannot state a fact, does the
approach fail there? Today the design has two answers. Change the code so that the fact is
not needed, or trust the function and record that in the ledger. Neither is a proof.

We propose a third answer. It is not built.

**Flux does not have to prove everything. It has to know every contract.**
The verifier checks one function at a time, and it knows a callee only by its contract.
So a function can be in one of three states:

* *proved*: Flux checks the body against the contract;
* *trusted*: nobody checks the body, and the ledger lists the contract as an assumption;
* *proved elsewhere*: a more expressive verifier checks the body against the same contract.

The third state is new. It works like this.

1. **The hard invariant is confined to a small module**, such as the map of memory areas
   or the ring buffer.
2. **A more expressive verifier proves that module.** Verus is the natural candidate. It
   can state invariants with quantifiers, such as "no two areas overlap". It can be asked
   to prove that a function does not unwind
   ([`no_unwind`](https://verus-lang.github.io/verus/guide/reference-unwind-sig.html)).
   And Asterinas already uses it to verify parts of OSTD
   ([vostd](https://github.com/asterinas/vostd)).
3. **The public contract of the module stays simple**: conditions on arguments and results
   that both tools can express. The Flux signature is generated from the Verus one, so
   that the two cannot drift apart.
4. **Flux proves the rest of the kernel against that contract**, as it does now.
5. **The ledger records the entry as proved by the other tool**, with a pointer to that
   proof. The gate counts such entries and keeps them few.

Rust treats `unsafe` in the same way, and the framekernel treats OSTD in the same way:
a simple, automatic discipline for most of the code, and a small, audited region where a
stronger argument is made once.

**What it does not cover.** The escape hatch extends the first pillar, facts about values.
Facts about context and structure keep their own techniques. In the
[pattern suite](../appendix/pattern-suite.md), Verus proved none of those idioms as the
kernel writes them either.

**How often it is needed.** Probably rarely. In MiniAsterinas
[two call sites](../experiment/proof.md#the-two-lines-that-are-open) need it, and both fail
because of one restriction of Flux that could also be lifted. So the order of work is: lift
the accidental limits of Flux first, and use the escape hatch for what remains.

**Risks.**

* *A contract that means different things in the two tools.* This would be a hole that no
  tool reports. It is the reason for generating one signature from the other, and for
  planting mistakes on both sides of the boundary.
* *Unwinding.* Verus lets a function unwind unless its signature says otherwise. Every
  exported function needs `no_unwind`, or Verus proves less than Flux assumes.
* *Two compilers.* Flux and Verus are each tied to their own version of the Rust compiler.
  The [theorem](../overview/theorem.md) asks that the checked program is the program that
  ships. With two verifiers this has to be shown twice.
* *More to trust.* The second verifier and the generator of signatures join the tool chain
  that assumption A7 covers.

**A first experiment.** Prove the memory-area map of MiniAsterinas in Verus, export its
contract to Flux, and see whether both open lines close.

## Automated

**The evidence for agent automation is small-scale.**
Agents classified 246 candidate sites, wrote 20 pattern models and their proofs in two
tools, built a contract library and a whole-image context analysis, verified one small
crate completely, and brought two real subsystems — the scheduler and System V IPC, each
about 1,500 lines — to zero diagnostics relative to an explicit trust ledger
([Appendix D](../appendix/verified-modules.md)).
The last result took three rounds, and between rounds a person read the failure and
rewrote the instructions: first "assume nothing" (agents stop at their callees), then
"declare what you assume, in categories" (agents finish). The design's claim is that this
step is mechanical — it is what triage and the catalog are for — but the prototypes did
not mechanise it.
The two modules were chosen because they are value-dominated. Nothing here shows
that the method reaches the central subsystems — the VFS, the process and thread structures —
where one type's invariant touches hundreds of functions, where context and structure
dominate, and where typed refactorings need taste.

**Closure relative to a ledger is relative.**
The two modules are clean relative to ledgers of 145 directly used
records (640 loaded) and 699 records. Neither is *closed relative to its ledger* in the
sense of [Rollout](../design/rollout.md#conditional-completion). Library records were reviewed against the source by
the agent that wrote them, or inherited from the tool's library unreviewed; context
conditions are assumed, and only a partial comparison with the ghost-context prototype —
on the unmodified kernel — has been made. Unchecked or assumed about the modules
themselves: two one-line scheduler bodies excluded for a tool crash; two IPC invariants;
54 generated IPC bodies. The modules were verified in different specification
environments, so they have not been verified against each other. The runs used a
compiler one week newer than the kernel's, and for one module a profile with debug
assertions on. No contract was tested against the function it describes: the validation
regime of [Trust](../design/trust.md) is design. The negative controls were chosen by
the agents that wrote the proofs and run under an include filter.
Discharging and unifying the ledger is the rest of the project.

**The proofs changed the code.**
The scheduler proof touched about a fifth of the module's lines, and proposed three
changes of behaviour. Part of that is avoidable with a better contract library; part is
the proof making structure explicit. Whether maintainers accept such changes at scale is
a social question the prototypes cannot answer.
The changed code has been tested lightly: both modified kernels boot and pass the part
of the regression suite that the unmodified kernel passes on our machine, which
exercises scheduler system calls and not System V semaphores
(`prototypes/boot-test/`).

**A stop can turn into silence.**
Where a fact is not expressible, the catalog's advice is often to handle the failing
case: `get` and an error instead of an index, a `pop` that returns `Option`. That
replaces a visible halt by a code path that runs only when an invariant is already
broken. For a mission-critical setting, masking a broken invariant can be worse than
stopping. The design answers with a rule (agents may not introduce such handling
without escalation), a ledger status (*handled dynamically*, with a counted warning),
and a per-module budget.

This is not hypothetical. It is how our first proofs were obtained. In the [first attempt](../experiment/proof.md#three-attempts) on MiniAsterinas all 23 `unwrap` and `expect` calls were removed, and
none was proved. Most became an error return or a default. Two of the error returns left the kernel in a half-finished state, and we noticed
that only when a reviewer of this book pointed at it. We threw that proof away and did it again under a rule that forbids such changes;
the later attempts are the ones the book reports. In the ring buffer, a clamp replaced an invariant between two threads. The rule, the ledger status and
the budget were not applied in either case. The gate's lint for
swallowed failures is a heuristic and has not been built.

**Inferred effects are not modular.**
A new `assert!` or a new `Mutex::lock` in a helper changes the inferred effect of every
transitive caller. Until effects are declared at module boundaries, an unrelated edit
can break another module's proof, parallel workers do not compose, and the context
analysis runs on the whole image for every change.

**The loop is slow on the crate that matters.**
`aster-core` is one crate. An unfiltered run took 7.5 to 10.5 minutes, each finished
module needed about 60 runs (most of them restricted to the module), and a restricted run trusts what it leaves out.

**Refactorings need human review.**
Behaviour preservation of a refactoring is checked by tests, not proved, and the
automation claim is therefore bounded by review capacity.
Binary identity only covers annotation-only changes, and holds up to the line numbers
embedded in panic and log messages ([The Agentic Proof Loop](../design/agents.md#gate)).
A stronger check (translation validation of the refactored function against the original)
is possible for local rewrites and is not designed here.

**Escalations are by definition not automated**, and their number is unknown until the work
is done. The census estimate of sites that can fire (a few per cent) comes from a sample
with a wide confidence interval and from agents' judgement of "can this panic", which errs
toward "no". And defects are not the only thing that reaches a person: new trusted
contracts, interface decisions, and code changes do too. We have not measured the rate of
fully automatic merges, and the pattern experiments suggest it is not high with today's
tool: most proofs changed code.

**Annotation quality.**
Minimisation and seeded bugs address vacuity and bloat; they do not guarantee that the
resulting invariants are the ones a kernel developer would have written, or that they
remain readable.

## Systematic

**The census is a sample, of a narrow population.**
The justification taxonomy was applied to 165 sites out of roughly 1,300 (±80),
classified by agents, not by kernel maintainers. The population is the explicit panic
sites that a pattern search finds in hand-written source: it excludes panics inside
callees, overloaded operators, OSTD API conditions, drop glue, and all generated code,
which is 70% of the function bodies. No site failed to fit a class, which says little,
since the last class takes whatever does not fit. A third of the sites carry a second
class (54 of 165). A second agent, which saw the first agent's label, disagreed on
8 of the 165. A second classification that does not see the first has not been done.
The estimate that about 35 sites can fire rests on six sampled sites; its sampling
interval is roughly 5 to 65, and the agents' judgement errs toward "cannot fire".
Classes with small counts (J8: one site) are under-explored: the sample was stratified by
syntactic kind, and file-system parsing code may be under-represented.
The census also only sees panics that are visible in the source; the verifier's own list
of obligations (about 11,400 after the contract library) is an order of magnitude longer,
because it includes every call whose callee might panic.

**"Every site has a class" is not "every site is provable".**
The catalog guarantees a destination for every obligation; for J7–J9 the destination is
sometimes "change the code". The systematic claim is about the *method's* coverage.

**The enumeration of entry points and sinks is tied to the current OSTD and tool chain.**
New ways for OSTD to call into the kernel, or new panic entry points in `core`, must be
added. The audit is designed to notice the second; the first relies on review of OSTD's API.

## Scale

**We did not verify Asterinas.**
The largest proof covers [MiniAsterinas](../experiment/README.md), a kernel of 7,000 lines that is a
smaller rewrite of it. It leaves two lines open. It is conditional on trusted kernel functions and contracts, and it was obtained with a verifier that we changed ourselves, in which every one of three reviews found holes, and that does not check the destructors of other crates. In Asterinas itself
the largest artefacts are two subsystems of 1,545 and 1,282 lines (1,053 and 943 without blank lines and comments), with no diagnostics
relative to their ledgers — some 2% of `kernel/core/src` — and neither is verified in the
sense of the theorem.
The whole-crate run establishes that the tool *processes* `aster-core` and at what cost; it
does not establish the cost of *closing* its obligations.

**Build-time cost of the contract library and of `core`/`alloc` analysis** grows with
`build-std`; effect inference over the standard library is repeated per crate in the
current implementation. Caching summaries across crates is an obvious optimisation that
does not exist yet.

**What the kernel-scale experiment does not show.** It is our strongest evidence, so its limits matter most.

* MiniAsterinas runs on *one processor*. The argument about concurrency, which needs evidence most, was not tested.
* Of the three pillars, the experiment used refinement types and one context analysis, for sleeping in atomic mode. The other context facts are assumed contracts. The two functions that depend on the dynamic type of an
  object are trusted.
* One assumed context fact is really a fact about the kernel: "the scheduler has a task to run whenever OSTD asks". By the rules of this design it is an `INV`, and the count of assumed kernel facts is not zero.
* No part of the gate ran, and neither did the comparison of the verified with the built program, or the binary audit.
* The kernel, the reviews, the contracts and the proof all come from AI agents. The two reviews had the same instructions. When both miss a bug, that says little about what a person would have found.
* The random tester is simple. That it found nothing says little about fuzzing.
* The kernel is new, written in one style, and has no drivers, no on-disk file system and no network stack.
* The contracts were written by agents that knew the bugs found before.

## Threats to validity

For a reader weighing the numbers in this book:

* **One code base, one commit.** Every measurement is of Asterinas at one commit, except the kernel-scale experiment, which is about a kernel written for it. Nothing
  shows that the distribution of justifications, or the behaviour of the tool, carries
  over to another kernel or to this one a year from now.
* **Agents classified the census.** No kernel maintainer checked the classes. A second
  agent's independent classification is reported in
  [Appendix A](../appendix/census.md); agreement between two agents is not agreement
  with the truth.
* **One run per agent experiment.** Token counts, run counts, and outcomes come from
  single runs. Agent runs vary; none was repeated.
* **The pattern suite was distilled by the same pipeline** that then solved it, from
  idioms that Flux could parse. The comparison between Flux and Verus is one agent run
  per tool and is an operational result.
* **The modules were chosen for being tractable.** The scheduler and System V IPC are
  dominated by value facts. The context analysis has one end-to-end result, on MiniAsterinas and for one kind of fact. The treatment of structure facts has none.
* **Tool versions.** Every number depends on one Flux commit (`94a2273`) with the local
  patches listed in [Appendix H](../appendix/reproduce.md), and on a compiler one week
  newer than the kernel's.
* **Numbers measured before a fix to the verifier.** All whole-kernel numbers and the
  first proofs of the scheduler and IPC were produced before the defect of
  [Findings G.14](../appendix/findings.md#g14-verifier-built-in-checks-in-library-bodies-were-ignored)
  was found. With the fix, the scheduler is unchanged, IPC needs one more contract
  attribute, and the whole-kernel count of diagnostics rises by less than one percent.
  The whole-kernel tables were not regenerated.
* **One crate, taken all the way.** The ring-buffer study
  ([Appendix I](../appendix/ring-buffer.md)) is the only place where *every* answer of the verifier
  was compared with execution. It is 494 lines, chosen by us, and its proof
  needs no reasoning about concurrency or execution context.
* **The orchestrator was a person.** Between rounds, a person read the results and
  rewrote the brief. The loop as designed has not run unattended.

