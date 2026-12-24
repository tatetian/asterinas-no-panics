# Trust and the TCB

"Verified" is a statement relative to what is trusted.
This chapter enumerates the trusted computing base of Stoic, explains the *trust ledger*
that keeps the kernel-specific part of it visible, and describes how each trusted element is
validated independently.

## The TCB, exhaustively

| # | Trusted element | Size / nature | How exposure is reduced |
|---|---|---|---|
| T1 | The Rust compiler front end and MIR construction | given (A2) | The verifier consumes the compiler's own MIR: no second front end |
| T2 | Code generation and optimisation (rustc back end, LLVM, linker) | given (A2) | The binary audit observes the *output* and would reveal panic sites that source-level reasoning missed |
| T3 | OSTD's soundness (no UB) | given (A1) | OSTD's own audit and verification effort |
| T4 | **Flux**: desugaring of specifications, the refinement type system, constraint generation, panic-effect inference | research tool, ~100 KLoC Rust | [Hardening](hardening.md); soundness probes and seeded-bug suites run in CI; binary audit |
| T5 | **Solvers**: liquid-fixpoint (Horn-clause solving) and Z3 (SMT) | mature, widely used | Optional cross-checking with a second SMT solver (cvc5 is supported) |
| T6 | **Contract library**: panic contracts for `core`, `alloc`, third-party crates | hundreds of small declarations | Each cites its source; effect inference re-derives the unconditional ones; differential tests check the conditional ones |
| T7 | **OSTD contracts and the context protocol** | tens to low hundreds of declarations | Derived from `# Panics` documentation; to be discharged by OSTD's own verification; run-time contract checking in test builds |
| T8 | **Environment axioms** (hardware, firmware, boot loader) | a short list | Human-owned; each names the specification it relies on |
| T9 | **Trusted or ignored kernel items** | target: zero | Enumerated; each needs a justification and an owner |
| T10 | Ghost-context inference | a whole-image analysis: collection of monomorphic instances, drop elaboration, guard liveness, a fixpoint, and the context protocol of about 60 entries | Its results are premises of the theorem, so it is trusted like the verifier; independent of Flux |
| T11 | The binary audit tool | a disassembly script | Not a premise of the proof: a check of coverage. It trusts symbol names and debug information |
| T12 | **Side conditions of the proof rules**: parametricity, completeness of models, lawfulness of trait implementations | one statement per library method or modelled type | Inferred from library MIR where available; otherwise ledger records (`PARAM`, `MODEL`, `LAW`) |

T1–T3 are the assumptions of the task statement.
T4 and T5 are the verifier, which the task statement allows in the TCB.
**T6–T9 and T12 are the kernel-specific trust, and they are what the trust ledger controls.**

A note on terms. This design has four bookkeeping artefacts, and "ledger" without a
qualifier is ambiguous.

```mermaid
flowchart LR
    SRC["Sources, annotations,<br/>contract library,<br/>context protocol"]
    SRC -->|verifier run| OL["<b>Obligation ledger</b><br/>one record per panic site:<br/>proved / open<br/><i>generated</i>"]
    SRC -->|extraction| TL["<b>Trust ledger</b><br/>one record per statement<br/>used without proof<br/><i>generated; changes approved by owners</i>"]
    OL -->|"open records<br/>at a commit"| BL["<b>Baseline</b><br/>the open set CI allows<br/><i>checked in; may only shrink</i>"]
    OL --> MF["<b>Verification manifest</b><br/>what was checked, under which<br/>tools, sources, and trust ledger<br/><i>generated per image</i>"]
    TL --> MF
    BL --> MF
```

The obligation ledger says what must be shown and what has been. The trust ledger says
what was taken on faith. The baseline is the ratchet. The manifest is the claim. Only
the approval of trust-ledger changes is a human decision; the rest is computed.

## The trust ledger

The trust ledger is a generated file, checked into the repository, with one record for each
item the verifier accepted without proof:

```toml
[[trusted]]
id        = "ostd::sync::Mutex<T>::lock"
kind      = "extern-contract"            # extern-contract | kernel-trusted | kernel-ignored | env-axiom | ctx-protocol
contract  = "no_panic"                   # what the verifier was told, verbatim
evidence  = "ostd/src/sync/mutex.rs (lock), ostd/src/sync/wait.rs (wait_until)"
status    = "source-reviewed"            # assumed | source-reviewed | tested | proved
owner     = "@ostd-maintainers"
since     = "2027-01-15"

  [[trusted.condition]]                  # everything the contract leaves out, one by one
  id        = "may-block"
  category  = "CTX"
  statement = "the caller is not in atomic mode"
  status    = "open"                     # open | discharged (by = ...) | standing assumption
  discharge = "ghost context: atomic component"

  [[trusted.condition]]
  id        = "task-exists"
  category  = "CTX"
  statement = "on contention, a current task exists and the scheduler is initialised"
  status    = "open"
  discharge = "ghost context: task and init components"

  [[trusted.condition]]
  id        = "callee-semantics"
  category  = "OSTD"
  statement = "the lock implementation itself does not panic"
  status    = "open"
  discharge = "OSTD verification"
```

A record is therefore a contract plus a list of **side conditions**: everything the real
function needs that the contract, as given to the verifier, does not say.
The side conditions are what is categorised, owned, and discharged — not the record as a
whole. A formatting helper whose contract assumes both "the sink does not panic" and
"the derive macro passed as many names as values" has two conditions with two different
owners; a record counts as discharged only when all of its conditions are.

| Category | The condition | Discharged by |
|---|---|---|
| `LIB` | semantics of a `core`, `alloc`, or third-party function | proof (inference over library MIR, or a prover on the real implementation); otherwise it stays a validated assumption |
| `OSTD` | semantics of an OSTD function | OSTD's verification; its `# Panics` documentation meanwhile |
| `CTX` | a fact about execution context: initialised, in task context, may block | the ghost-context analysis |
| `FMT` | user formatting implementations and sinks neither panic nor invent errors | effect bounds on the formatting traits |
| `GEN` | an effect bound on a generic parameter, callback, or trait object | effect bounds on the trait; E1 for function pointers |
| `A3` | a single-element growth capacity check cannot fire | project assumption A3 |
| `A8` | a reference count does not reach its limit | project assumption A8 |
| `CFG` | a difference between the verified and the built configuration | the verification manifest |
| `ENV` | hardware, firmware, or boot loader behaves as specified | environment axiom, human-owned |
| `PARAM` | a library function treats a type parameter opaquely: it produces no value of that type except by moving one it was given (what `assume_parametric` asserts) | inference over the function's MIR; otherwise a validated assumption |
| `MODEL` | the index or invariant given to an external type is closed: every producer and mutator in the image has a contract, and the index does not depend on state mutable through a shared reference | the instance inventory (deny by default) |
| `LAW` | a trait implementation that library code relies on is lawful: `Ord` is a total order, `Hash` agrees with `Eq`, `ExactSizeIterator::len` is exact, `fmt` returns an error only if its sink did | derived implementations by construction; hand-written ones by a small proof, or assumed |
| `IDIOM` | a certified idiom's side conditions hold (e.g. no `Arc::try_unwrap` on the type) | the idiom's checker |
| `DERIVE` | an `unsafe` body generated by a trusted crate's derive macro behaves as its contract says | that crate's place in the TCB |
| `INV` | a fact about the kernel's own state that was not proved | nothing: a debt, to be proved or removed by changing the code |
| `EXCL` | a kernel body not checked because the tool fails on it, with the contract its callers assume | tool fixes (E6) |

`INV` and `EXCL` are the entries that mean "not verified"; the target for both is zero,
and a module is closed without debt only when it has neither ([Rollout](rollout.md)).

`PARAM`, `MODEL`, and `LAW` were added after review. They are the side conditions of
the verifier's own rules ([Hardening](hardening.md#rules-for-the-refinement-layer)),
and the experiments' ledgers do not contain them: the 37 `assume_parametric`
attributes of the round-3 specification crates are trusted statements that no ledger
lists.

`LAW` is where panic freedom touches functional correctness. A `BTreeMap` or a
`BinaryHeap` may panic or misbehave when the key's `Ord` is not a total order, `sort_by`
may panic on an inconsistent comparison, an adaptor that trusts `ExactSizeIterator::len`
may index out of range, and `format!` panics when a `fmt` implementation invents an
error. "The implementation does not panic" is not enough for these; it has to be
*lawful*, which is a statement about what it computes. Derived implementations are
lawful by construction. The kernel crates contain seven hand-written `Ord`
implementations (the timer queue, the fair scheduler's run queue, epoll entries, mount
namespaces, and three others); each needs a short proof or an explicit assumption.

<a id="what-a-record-contains"></a>

A record has one more possible status, for sites and not for contracts: **handled
dynamically**. It marks a place where an invariant was *not* proved and the code was
changed to handle its violation instead of stopping: a `get` with a fallback, a `pop`
that skips an inconsistent entry. The kernel no longer panics there, and a latent bug
would now show as wrong behaviour. Such a record names the invariant, requires the
handling path to emit a counted warning, and counts against a per-module budget. The
final claim reports these records separately: "proved impossible" and "handled if it
happens" are different assurances.
The `status` of a record keeps *reviewed* and *tested* apart from *proved*:
testing a contract finds counterexamples on the inputs tested and nothing more.
A library contract that is never proved remains part of assumption A7 of the theorem,
visibly.

The categories come from the in-place experiments
([Appendix D](../appendix/verified-modules.md)), whose ledgers record categories per
record and unmodelled conditions as prose; the per-condition structure above is the
refinement those experiments showed to be necessary — a single record for a lock or a
derive helper turned out to bundle conditions with three different owners.

Three properties make it effective.

**It is generated, not maintained.**
A tool extracts from the sources and the contract library everything that is not on the
allow-list of checked annotation forms
([R-Annot](hardening.md#the-annotation-surface)): every `trusted`, `ignore`, `opaque`,
`assume`, `assume_parametric`, extern specification, per-item option, `cfg(flux)` item,
change to the verifier's settings, and context-protocol declaration.
Extraction by allow-list fails closed: an attribute the tool does not know is a ledger
record, not an omission. The earlier design searched for a list of known attributes and
missed three kinds.

**It is diffed in CI.**
A pull request that changes the ledger — adds an entry, weakens a contract — fails the gate
unless the change is approved by the owners of the ledger file (`CODEOWNERS`).
Agents do not have that approval.

**Every entry has a discharge plan.**
"Proved by OSTD verification", "validated by test X", "environment specification Y".
Entries without one are debts, counted and reported.

## Validation of what is trusted

### Contract library (T6)

A contract makes two kinds of claims:

* *unconditional*: `VmReader::remain` never panics;
* *conditional*: `slice::split_at(mid)` does not panic if `mid <= len`.

For unconditional contracts on functions whose MIR is available, panic-effect inference over
`core` and `alloc` provides an independent derivation: the contract is redundant with the
inference whenever the inference succeeds, and we keep it only where inference is too coarse
(typically because a panic lies behind a condition that never holds, or behind an intrinsic).
Those residual cases are the ones that need attention.

The inference is itself part of the verifier and can be wrong. In the revision of Flux we
use, it ignored built-in checks in library bodies for builds that abort on panic, which is
the kernel's configuration
([Findings G.14](../appendix/findings.md#g14-verifier-built-in-checks-in-library-bodies-were-ignored)).
The defect was found by a check that we now require for every verified crate:

* **Need test.** Remove each contract attribute in turn and run the verifier. If the proof
  still goes through, there are two possibilities. The contract is unused, and is deleted
  so that the trust ledger stays minimal. Or the verifier derived the same fact some other
  way, and that derivation must be understood before it is relied upon. The test costs one
  verifier run per attribute; for the ring-buffer crate, 46 runs of half a second
  ([Appendix I](../appendix/ring-buffer.md#is-the-proof-worth-anything)).

For conditional contracts we use **differential testing**:
a harness generates arguments, evaluates the contract's condition, calls the real function
under `catch_unwind` on the host, and reports any call that panicked although the condition
held. The harness is generated from the contract library itself.
Bounded model checking with Kani is a stronger alternative for the same purpose and fits
well here, because library functions are small and self-contained
([Alternatives](../discussion/alternatives.md)).

### OSTD contracts (T7)

OSTD is where the kernel's panics and the kernel's memory safety meet, and where two
verification efforts should share one specification.
Three mechanisms, in increasing strength:

1. **Documentation as source of truth.** Each contract cites the `# Panics` section it
   formalises. A lint requires every public OSTD function that can reach a panic
   (according to effect inference on OSTD) to have such a section — closing the loop between
   inferred behaviour and documented behaviour.
2. **Run-time contract checking.** In test builds, each trusted contract is compiled into a
   check at the API boundary: if OSTD panics although the contract's condition held, the test
   fails with a "contract violation" rather than an ordinary panic.
   The existing regression and syscall test suites then exercise the contracts for free.
3. **Proof.** OSTD's panic contracts are ordinary pre-/postconditions and are natural lemmas
   for its formal verification. As functions are verified, their ledger entries are discharged.
   Running Flux in no-panic mode over OSTD itself is the lightweight route to the same end.

### Environment axioms (T8)

An environment axiom states a property of data that enters the kernel from below:
"the memory map passed by the boot loader has at least one usable region",
"MSR x returns a value whose low bits are …".
Policy:

* **User space is never trusted.** No axiom may constrain system call arguments or user memory.
* **Persistent and removable media are never trusted.** On-disk file-system structures are
  attacker-controlled input and must be validated.
* **Platform axioms are allowed, individually.** Each names the hardware or firmware
  specification clause it relies on, and is owned by a human.
* **Boot-time fatal errors go through one door.**
  Code that cannot continue (no memory, no init program) calls a single designated
  `boot_fatal` function, which is the only permitted fatal sink in the boot phase and is
  listed in the ledger. The proof obligation becomes "`boot_fatal` is unreachable once the
  kernel has reached the running phase", which the `phase` ghost component captures.

### The verifier (T4, T5)

The task statement permits trusting the verifier. We still limit the exposure:

* **Soundness probes.** Two suites of small programs that *can* panic must all be
  rejected: one per sink kind (is the path noticed?), one per way a proved obligation
  could be false (is the proof right?). They run on every upgrade of the verifier.
  Both suites found gaps ([Hardening](hardening.md)).
* **Mutants.** For each verified module, mutations that introduce a reachable panic
  (delete a check, shift a bound, break an invariant in a mutator) must be rejected.
  This measures the *meaningfulness* of the annotations as well: a vacuous invariant lets
  mutants through. The mutants are derived mechanically at every proved obligation and
  run without an include filter; in the experiments they were chosen by the agent that
  wrote the proof and run under a filter, which measures less.
* **Vacuity checks.** An inconsistent trusted contract (`ensures false`) or an uninhabited
  type invariant makes everything downstream verify. For each trusted contract and each type
  invariant, the tool attempts to prove `false` immediately after assuming it; success is an error.
  This detects an invariant that no value satisfies. It does not detect one that is
  satisfiable and simply not satisfied by values created outside the verified code; that
  is what R-Model and R-Fabricate are for.
* **The binary audit**, which does not depend on Flux at all
  ([The Binary-Level Audit](binary-audit.md)).

## What agents may and may not do

The proof loop gives agents write access to annotations and code.
The trust ledger defines the boundary:

| Action | Allowed without human approval? |
|---|---|
| Add or change annotations of the allowed forms on kernel items (signatures, field refinements, invariants, panic contracts) | yes — the verifier checks them |
| Add any other verifier attribute, option, or `cfg(flux)` item | no — it is a trust-ledger change |
| Introduce a function pointer, a new `dyn` type, new interior mutability, or a proof-only token | no — escalation |
| Replace a stop by silent handling | no — escalation; recorded as *handled dynamically* |
| Add contracts to the `core`/`alloc` library that effect inference confirms | yes |
| Refactor kernel code without changing behaviour, within the refactoring budget | proposes; the tests and lints of [The Agentic Proof Loop](agents.md) run, and a person reviews the diff |
| Add a conditional contract for a library function | proposes; needs evidence (citation + passing differential test) and owner approval |
| Add `trusted` / `ignore` / `assume` to kernel code | no |
| Add or weaken an OSTD contract, the context protocol, or an environment axiom | no |
| Change observable behaviour (return an error instead of panicking) | no — it is a design decision |

## Residual risk, stated plainly

* A bug in Flux or in a solver could accept a function that can panic.
  The probes, seeded bugs, and binary audit reduce this risk; they do not eliminate it.
* A wrong OSTD contract would transfer a panic obligation the kernel thinks is discharged
  into OSTD. This is the highest-value target for independent validation.
* The environment axioms are exactly as true as the hardware is compliant.

None of these is hidden: each corresponds to rows of the trust ledger, and the size of that
ledger is the honest measure of how much of "the kernel never panics" is proof and how much
is assumption.
