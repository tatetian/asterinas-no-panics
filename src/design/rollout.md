# Integration, CI, and Rollout

A proof that exists once is a paper result.
For a kernel under daily development, the question is how panic freedom is reached
incrementally and then *kept*.
This chapter covers the integration into the build, the CI gate, and a rollout plan.
A full rollout is out of scope for this document; the plan states what it would consist of.

## Integration into the repository

**Annotations.**
Annotations are tool attributes behind a configuration flag,
`#[cfg_attr(flux, flux::sig(..))]`. The flag is set only when the compiler is run by
Flux, so in a normal build the attribute does not exist: no new dependency, no macro
expansion, no change in generated code. The gate checks this, by the four steps of
[G3](agents.md#gate).

**Per-crate opt-in.**
Verification is switched on in each crate's manifest:

```toml
[package.metadata.flux]
enabled        = true
no-panic       = true
check-overflow = "lazy"
```

A crate without the stanza is outside the verified set V and is treated through contracts.
Within a crate, coverage is whole-crate by default; exclusions are explicit, enumerated,
and shrinking (see below).

**Contract library.**
The specification crates live in the repository (for example under `kernel/specs/`) and
should be dependencies of the verified crates only when built by Flux. The prototypes do
not achieve that: there, ordinary Cargo still builds small `no_std` stubs of the
specification crates and their macro dependency. The binary-identity experiment covered
annotation lines and not this wiring, so the claim "a normal build is unaffected" is
demonstrated for attributes and is a requirement, not a result, for the dependency graph.

**Tool-chain pinning.**
Flux is tied to a specific nightly compiler. The verifier's tool chain is pinned next to the
kernel's and both move together; a mismatch between the compiler that verifies and the
compiler that builds would break the link between the proof and the image, so the versions
are checked in CI. While they differ — as they did in our experiments — verification
results are *provisional*: the [verification manifest](#the-verification-manifest) does
not close, and no claim about the image is made. The binary audit can show that the two
compilers produced the same set of panic sites; it cannot show that they agree on
semantics.

**Command.**
One entry point, mirroring the existing `make check`:

```sh
make verify            # run the verifier on all opted-in crates, produce the ledgers
make verify-audit      # release build + binary audit + cross-check
```

Both wrap the invocations given in [Reproducing the experiments](../appendix/reproduce.md).

## The CI gate

```mermaid
flowchart LR
    PR["Pull request"] --> V["Verifier on changed crates<br/>and their dependents"]
    V --> OL["Obligation ledger"]
    V --> TL["Trust ledger"]
    OL --> R{"Anything lost that<br/>was proved before?"}
    TL --> T{"Trust ledger<br/>changed?"}
    R -->|yes| AG["Agent proposes annotations<br/>on the PR"]
    AG --> V
    R -->|no| OK["✔"]
    T -->|yes| CO["Requires ledger owners'<br/>approval"]
    T -->|no| OK
    PR --> B["Release build"] --> A["Binary audit + cross-check"] --> OK
```

**Ratchet.**
The obvious rule is "a pull request may not add an open obligation". An earlier version of this design had it, and it does not work:

* *Progress would fail.* If a better contract library ends a time-out in one function, all the obligations that the time-out had hidden appear. In our trial of the ratchet, that was 13 new ones, against 694 that went away.
* *A loss would pass.* If a function drops out of the checked set, its open obligations disappear, and the list gets shorter.
* *It would hit everybody.* The core kernel has one open obligation for every 12 lines. Nearly every new feature would need an exception.

So the ratchet holds on to what was *shown*. The baseline records, for each module that takes part, which function bodies are checked and free of open obligations, and, once the verifier reports them, which obligations
are proved. A pull request fails if something leaves this set. A new open obligation is reported and does not fail. The rule applies to modules that have been *enrolled*, which is
a decision of their maintainers. Elsewhere the result is only shown.

This gives the property that matters during a long rollout:
**an enrolled module never loses a proof.** The claim about the whole kernel is made for a release, whose [manifest](#the-verification-manifest) must close. Between releases, the main branch may contain features that wait for their proof.

**Cost.**
The refinement check is modular, so the gate re-checks only changed crates and their
dependents; within `aster-core`, the dominant cost, the whole crate takes 7.5 to 10.5
minutes with a partial contract library
([The Verifier](verifier.md#why-this-scales)).
Two parts are not modular. The inferred panic effect of a function depends on the bodies
beneath it, and the context analysis runs over the whole image, about five minutes, on
every change. Declared effects at crate and module boundaries
([Ghost Context](ghost-context.md#declared-effects-at-boundaries)) are what keep a
change in one subsystem from invalidating another's proof.

**Developer experience.**
When the gate fails, the developer sees verifier diagnostics in the same form as compiler
errors, plus — if the agent succeeded — a suggested patch with the missing annotations.
The intended division of labour: developers write code and decide what it should do in
error cases; agents write and repair annotations; the verifier decides.

## The verification manifest

A proof is about a particular program; the theorem is about a particular image.
What ties the two together must be an artefact, not a convention.
Every verification run therefore emits a **manifest**, and the release pipeline refuses an
image whose manifest does not close:

| Entry | Content | Purpose |
|---|---|---|
| Sources | commit; content hash of every source file, build-script output, and generated input that entered the verified crates | the proof is about these bytes |
| Tool chain | compiler version and hash, Flux version and hash, solver versions, all flags | a different compiler is a different program |
| Configuration | target, features, `cfg` set, profile settings (`debug_assertions`, `overflow-checks`, panic strategy, LTO) for the verification run *and* for the image build | they must agree, except for the documented proof-only `cfg(flux)` |
| Dependency closure | version and hash of every crate in the image; for each, its set (V, S, or T) | coverage, C1 |
| Same program | for every body that the verifier, the inference or the context analysis read, the hash of its MIR in the analysis and in the shipping build; the two must be equal ([R-Same](hardening.md#the-annotation-surface)) | C4 |
| Side conditions | for every `assume_parametric`, modelled external type, and trait implementation that library code relies on: inferred, or the ledger record that assumes it | C5 |
| Dead under the theorem | functions that are reachable only from the panic handler | C1 |
| Nested entries | every OSTD injection point, with the primitives that may invoke its handler | C3, C5 |
| Instance inventory | the monomorphic instances in the image, each with its set and proof status | per-instance coverage |
| Specification environment | one contract library for the whole image, identified by content hash; per contract, its hash and the verifier-reported set of bodies that consumed it (including trait-level and type-level models, not only direct callees) | what was assumed, and that every module assumed the *same* thing |
| Trust ledger | hash; every exclusion and trusted item | what was not proved |
| Boundaries | every entry point, callback registration, trait-object boundary, and cross-crate call: the contract the callee was checked under, and the evidence that the caller side establishes it | closure, C3 |
| Unresolved | function pointers without a contract, assembly call targets, extern items | must be empty; an item covered by a ledger record counts only if the record gives a target set and an effect contract that the verifier used |
| Discharge records | for every discharged side condition: what discharged it, and the hashes of the sources, specification environment, and tool chain under which it did | staleness |
| Image | hash of the ELF; result of the binary audit against the obligation ledger | C6 |

Three rules make the manifest *fail-closed*.

An unknown — an instance not in the inventory, a boundary without a contract, a
configuration field that differs — invalidates the claim for the whole image; it does not
merely lower a coverage percentage.

The only permitted difference between the source the verifier saw and the source that
was compiled is a set of `cfg_attr(flux, ..)` attributes of the allowed forms, and the
MIR of every body is the same in both (R-Same). An item under `#[cfg(flux)]` in a
verified crate invalidates the claim.

A discharge goes *stale*. A side condition that was discharged is re-opened when
anything it depended on changes: the body that was analysed, a contract it used, the
specification environment, the tool. The manifest keys every discharge record by the
hashes of those inputs, so a stale record is detected by comparison and not by
discipline.

Proofs compose only within **one specification environment**. Two modules verified
against different versions of a contract — or different models of the same type — have
not been verified against each other, whatever their individual results; merging
environments means re-checking. And an assumption is discharged only by a proof that does
not itself rest on it: the manifest records, for every discharged ledger entry, what
discharged it, and the dependency relation among entries must be well-founded
(mutual recursion between *checked bodies* is fine — the effect fixpoint handles it;
two modules each assuming the other's unproved guarantee is not).
The last requirement is stricter than soundness needs. For a safety property, two
modules may each rely on the other's guarantee, as long as each guarantee is a statement
about states (circular assume–guarantee reasoning, by the same step-by-step argument as
the theorem's). We keep the stricter rule because it can be checked by looking at the
ledger alone.

The prototypes produce pieces of this — source hashes, instance inventories, exclusion
lists, an image audit — but not the manifest itself, and they fall short of its rules in
five ways we know of. The verification runs used a different profile and a newer
compiler than the image build ([The Verifier](verifier.md)). No MIR comparison was made.
The side conditions of C5 were not recorded: the 30 parametricity assumptions of the
round-3 specification crates are in no ledger. The two completed modules of
[Appendix D](../appendix/verified-modules.md) were verified in *different* specification
environments: of 53 contracts that both ledgers name, 35 differ in wording — most
harmlessly, but, for example, one models `AtomicU8` with a value domain and the other
does not. And the inventory of contracts a result depends on was derived from direct
calls, not reported by the verifier. Their results therefore do not yet compose.

## Rollout plan

The order is chosen so that each phase produces something useful on its own and reduces
the risk of the next. The [table](verifier.md#required-extensions) in the chapter on the verifier explains the extensions E1 to E8.

### Phase 0 — Foundations

Only a part of this phase blocks everything else: the output of the ledger, the allow-list, the CI job in report-only mode, and a verifier that runs on the kernel's compiler. The repairs of Flux block Phase 3 and can
proceed next to Phases 1 and 2. The [ring buffer](../appendix/ring-buffer.md) shows that a small crate can be brought to zero reports without them. If a repair is not accepted by Flux's developers, there is a second choice for each: carry a patch, forbid the
construct in the kernel, or keep the affected functions on the list of exclusions.

* Upstream or carry the soundness fixes (E1), the refinement-layer rules (R-Param,
  R-Model, R-Fabricate, R-Index), and the robustness fixes (E6) needed for the
  verifier to complete on `aster-core` without exclusions. E6 is a precondition and not
  housekeeping: the unsizing coercion that crashes the tool today is on the path of
  every `Arc<dyn Inode>`.
* Implement the allow-list and the MIR comparison of the gate (R-Annot, R-Same), and run
  the verifier with the shipping compiler and the release profile.
* Land the `no_std` contract library for `core`/`alloc` with its differential tests (E2).
* Land ledger output (E7), the baseline, and the CI job in *report-only* mode.
* Land the binary audit in CI; publish the site census with each build.

*Exit criterion:* the verifier runs to completion on every kernel crate and reports a
stable set of open obligations; both probe suites pass.

### Phase 1 — Leaf crates

Verify the small, self-contained libraries under `kernel/libs` — decoders, ring buffers,
bit maps, id allocators, range sets, intrusive containers' safe wrappers.
They are where the taxonomy's value classes (J1–J5) dominate, where annotations are few,
and where the contract library gets exercised.
Our prototype did the first of these ([Appendix D](../appendix/verified-modules.md)).

*Exit criterion:* no open record in the leaf crates; ratchet enforcing.

### Phase 2 — OSTD contracts and the context protocol

* Write the OSTD contract crate from `# Panics` documentation; fix the documentation where
  the two disagree.
* Declare the ghost-context primitives and the entry-point protocol; run the context
  analyses (initialisation order, atomic mode) as lints over the whole kernel and resolve
  what they report.
* Run effect inference over OSTD and triage its own panic sites with the OSTD maintainers.

*Exit criterion:* every OSTD function the kernel calls has a contract or is inferred
panic-free; the context analyses are clean.

### Phase 3 — The core kernel, module by module

Order modules by position in the dependency graph and by the mix of justification classes:

1. value-dominated modules first: `util`, `time`, `process/signal`, `sched`, `ipc`, `events`;
2. handle types next — `Thread`, `Process`, `Inode`, `FileLike`, sockets — with their
   indices and typed refactorings, since everything above uses them;
3. then the large subsystems that consume them: `process`, `vm`, `fs/vfs`, `net`, `device`;
4. system call handlers last: they are the entry points where validation happens, and their
   obligations are mostly discharged by the contracts beneath them;
5. file-system implementations with on-disk formats (`ext2`, `exfat`) as separate work
   items: they are J8-heavy, and each is a parsing-validation project.

Within a module the loop is the one of [The Agentic Proof Loop](agents.md).
Escalations — real panics, behaviour changes, API decisions — are batched per module and
handed to its maintainers as ordinary issues and pull requests.

<a id="conditional-completion"></a>

**The unit of progress is a module closed relative to a ledger.**
A module's obligations are mostly about its callees and its context, so a module cannot
wait for everything beneath it to be verified, and it need not.
Three statuses are distinguished, and only the last is an exit criterion. The names are
chosen so that none can be mistaken for "verified".

1. **Clean.** An unfiltered whole-crate run reports no diagnostic for the
   module's bodies, generated ones included. This says nothing by itself: a body may be
   excluded, a sink may be invisible to the tool, a contract may be wrong, and the
   module's hard facts may have been pushed onto its callers.
2. **Closed relative to its ledger.** In addition:
   * there is a *body inventory*: every body of the module is listed as checked
     successfully or excluded, and none is unaccounted for;
   * the verifier in use covers every sink class for the constructs the module contains
     (with today's Flux this fails for drop glue and function pointers — extension E1);
   * every excluded body (`EXCL`, `DERIVE`) has an explicit contract in the ledger that
     its callers were checked against — an exclusion without a contract is a hole;
   * everything the proof relies on outside the module is in the trust ledger as a
     contract with *individually listed side conditions*, each with a category and an
     owner ([Trust](trust.md));
   * *nothing is exported unaccounted*: no open diagnostic anywhere in the image depends
     on an annotation the module owns (a precondition of one of its functions, an
     invariant of one of its types), or each such diagnostic is a boundary record with
     an owner. Without this, a module can be closed by moving its obligations to its
     callers, in the extreme by giving its functions preconditions nothing satisfies;
   * mechanically derived mutants of the module's proved obligations are rejected.
3. **Closed without debt.** Closed relative to its ledger, with `INV` = 0 and `EXCL` = 0:
   nothing about the module's own state is assumed and no hand-written body is
   unchecked. `DERIVE` exclusions may remain; they are trust in the crate providing the
   macro.

A result is always reported with its ledger: "the scheduler has 0 diagnostics, with 11
context conditions and 145 directly used contracts assumed" is a result; "the scheduler
has 0 diagnostics" is not. A contract such as `Mutex::lock: no_panic` with an open side
condition "the caller is not in atomic mode" means that zero diagnostics includes calls
that are known to be able to panic when that condition fails. That is the design working
as intended, and it is why the number of open conditions belongs in every summary.

Closing modules relative to ledgers turns the global proof into bookkeeping over the ledger.
Each side condition has an owner and a way to be discharged: library semantics by proof
where the library's code is available to inference or to a suitable prover, and
otherwise by remaining a *validated assumption* (tested, source-reviewed — which is not
proof, and is reported as such); OSTD semantics by OSTD's verification; context
conditions by the ghost-context analysis, for which a module's context conditions are a
precise work order; formatting and generic-effect conditions by the bounds on the traits
concerned. A condition used by many modules is discharged once.
The theorem holds for the image when every module is closed without debt, every side
condition is discharged or is one of the assumptions of the [theorem](../overview/theorem.md) (tool chain, environment) or a
validated library contract, and the manifest closes.

The third round of our prototype ([Appendix D](../appendix/verified-modules.md)) attempts
this for two subsystems. By the definitions above, both are clean; neither
is closed relative to its ledger, because the verifier's sink coverage is incomplete, the
dependency inventory is partial, the parametricity assumptions are unrecorded, and the
mutants were chosen by the proving agent and not derived mechanically. Of the remaining
requirements the scheduler meets all but `EXCL` = 0 (two one-line bodies), while IPC has
`INV` = 2.

The export condition was checked after the fact
(`prototypes/induced-obligations/`). In the final run of each module, no diagnostic
outside the module depends on an annotation in the module's files or on a contract of
one of its functions: 0 of 17,824 for the scheduler, 0 of 10,467 for IPC, attributed by
the verifier's own "this is the condition that cannot be proved" spans. The check has a
blind spot: 1,791 and 1,979 diagnostics depend on contracts in the shared specification
crates, and whether a module's proof strengthened one of those cannot be told from one
run. The scheduler proof did export obligations and discharged them where they landed:
it changed four files outside `sched/`.

*Exit criterion per module:* closed without debt.

### Phase 4 — The rest of the image

* Remaining kernel crates (the components under `kernel/core/comps` and `kernel/comps`:
  drivers, block layer, network glue, and so on), which are in the image and therefore in
  the theorem.
* Third-party crates: effect inference, contracts, or adoption into V.
* OSTD: discharge its trusted contracts by verification.

*Exit criterion:* conditions C1–C6 hold for the whole image; the trust ledger meets the
constraints of the [theorem](../overview/theorem.md#the-trust-ledger-as-a-parameter).

### Phase 5 — Steady state

* All modules are enrolled, and every release has a manifest that closes.
* Verifier upgrades gated on the probe and mutant suites.
* Optional: proof-directed check elision.

## Effort drivers

We deliberately do not give person-month estimates; the prototypes are too small to
extrapolate honestly. What the data does support is a statement of what the effort is
*proportional to*:

| Work | Proportional to | Indication from the census |
|---|---|---|
| Contract library | distinct library functions on panic paths | hundreds; front-loaded |
| Value invariants (J2–J5) | data types with invariants | about half of all sites; annotations and local changes to the code (a fifth of the lines in the scheduler) |
| Handle indices and typed refactors (J7) | handle types and back-pointers | 23% of sites, concentrated on a few dozen types |
| Context (J6) | primitives and entry classes | 22% of sites, a few dozen declarations |
| Escalations (J8, J9, real bugs) | actual defects and unvalidated inputs | about 3% of sites, plus what the proofs uncover |

How much of this needs a person is not measured. People are needed for the sites that
can really fire (a few per cent, by the census); for every new entry in the trust ledger;
for every interface decision of the kind described in [Ghost Context](ghost-context.md);
and for the review of every change to executable code, which in our pattern experiments was
the common case rather than the exception — nine of eleven proofs that needed no new
trusted body changed code. The honest summary is that agents can do the *proving*, and
that the amount of *deciding* left to maintainers is the main unknown of the project.

## Risks and mitigations

| Risk | Mitigation |
|---|---|
| Flux is a research tool with a small team; our extensions may not be accepted upstream | Keep extensions additive and small; E3 and the audit work as external tools; the contract library and annotations are plain data, portable to another refinement checker |
| Verifier crashes or timeouts block CI | Robustness requirement E6: failures become per-function open obligations; solver timeout; the ratchet does not count them as losses unless they were proved before |
| The kernel cannot move to a compiler that Flux does not support | The project ports Flux to each new compiler before the kernel moves, with our extensions on top. What that costs per upgrade is unknown. In our experiments the two compilers were a week apart |
| Annotation rot | Annotations are checked on every change; a stale annotation is a failing build, not a silent lie |
| Agents optimise for "accepted" | Deterministic gate; allow-list of annotation forms; MIR and binary identity for annotation-only changes; trust-ledger ownership; mechanical mutants; a list of constructs agents may not introduce; the export condition. Not yet addressed by evidence: an adversarial evaluation in which agents are asked to obtain "verified" for seeded panicking code |
| A proof breaks when someone else's code changes | Declared effects at boundaries; discharge records keyed by hashes. How often proofs break under ordinary development is unmeasured |
| Developers perceive the gate as friction | Report-only period; agent-authored fixes on pull requests; ratchet rather than big-bang |
