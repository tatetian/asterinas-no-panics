# The Panic Obligation Ledger

The ledger is the bookkeeping device that turns "prove the kernel never panics" from a
slogan into a finite, countable list of things to do.
It is the answer to the *Systematic* criterion at the level of mechanism:
every place where the verifier sees a way to reach a panic has exactly one record, every promise that a proof relies on has one too, and
each record is in exactly one state.

This chapter is about the *obligation* ledger. The [trust ledger](trust.md) is a
different artefact: it lists what was assumed. "The kernel is verified" means that the
obligation ledger has no open record *and* the trust ledger contains only the standing
assumptions.

## What is a panic site

A **panic site** is a MIR terminator, in a function instance that is part of the kernel
image, that has a *failure edge*: a way to transfer control toward a fatal sink.
The site's **obligation** is that the failure edge is never taken.
(The operation itself may be executed all the time; a successful `unwrap` is not a panic.)
Concretely, a site is one of the following
(sink classes S1–S6 of [Panics in Rust](../background/panics-in-rust.md)):

| Sink class | MIR shape | Example in source |
|---|---|---|
| S1 Compiler-inserted checks | `Assert { cond, msg }` | `a[i]`, `x / y`, `x % y` (and overflow checks, absent in release builds) |
| S2 Explicit panics | `Call` to `core::panicking::*`, `unreachable`, `panic_explicit`, … | `panic!`, `assert!`, `unreachable!`, `todo!` |
| S3 Library functions with a panicking path | `Call` to a function with a conditional or unknown panic effect | `unwrap`, `expect`, `&s[a..b]`, `RefCell::borrow_mut`, `Vec::remove`, `copy_from_slice` |
| S4 Other crates | `Call` into OSTD or third-party code with a conditional or unknown effect | `VmReader::skip`, `Task::current().unwrap()` |
| S5 Indirect calls | `Call` through `dyn`, `fn` pointer, or unresolved generic | `inode.read_at(..)`, a callback |
| S6 Implicit calls | `Drop` terminators (coroutines are forbidden) | scope exit of a value with a destructor |

The classes describe the *mechanism* by which control reaches a sink, and a site has
exactly one: the terminator's kind and callee decide it. Language-level origin
(an overloaded operator, `?`, a `for` loop, a formatting macro) is recorded separately as a
tag; an operator call, for instance, is S3, S4, or S5 depending on what it resolves to.

Only sites with something to *show* get a record. If Flux has *inferred* that a function has no sink anywhere below it, a call to it gets none. If
the function is panic-free by a *trusted contract*, the call gets a record, which names the contract. The difference matters for
the audit of the binary: the body of such a function does contain panic calls, and after inlining they appear in the middle of kernel code.

### Establishing a promise

A second kind of record is needed. A proof often uses a promise, such as "the block size of a `Cfg` is not zero". Somewhere else the promise must be kept: where a
`Cfg` is built, where the field is written, where a function returns. These places cannot panic themselves, so they are not panic sites. But if one of them fails, the
proofs that use the promise are worthless:

```rust
mod a { pub fn div(c: &Cfg, n: usize) -> usize { n / c.block_size } }   // no report here
mod b { pub fn reset(c: &mut Cfg) { c.block_size = 0; } }               // the only report
```

Such a place gets an **establishment record**. It belongs to the type or function whose promise it keeps. A panic site counts as proved only if all promises in its
`depends` list have no open establishment record *anywhere in the kernel*.

An absolute inventory ("every call that could conceivably panic") would list nearly every
call in the kernel. A record, once created, is kept when it is proved — the ledger is
a history of what was shown, not only a to-do list.

## Granularity

Internally the verifier works per **function instance** (per monomorphic instance where
it checks or infers per instance; once for all instances where its proof is generic).
The ledger aggregates to **source location and kind** for people:

* A generic function instantiated at twelve types has one source-level record.
  It is `proved` only if the proof covers all twelve instances. Flux checks a generic function once for all types, so there is
  one proof. A proof per instance would be an extension of the tool.
* A macro that expands to several checks yields one record per check, attributed to the
  macro *invocation*.
* Code that appears in several `cfg` variants gets a record per verified configuration.

## Record format

```json
{
  "id":        "aster_core::process::signal::sig_disposition::SigDispositions::set#bounds#0",
  "crate":     "aster_core",
  "function":  "SigDispositions::set",
  "span":      "kernel/core/src/process/signal/sig_disposition.rs:47:36",
  "sink":      "S1/bounds",
  "condition": "idx < 64",
  "status":    "proved",
  "by":        "refinement",
  "class":     "J4",
  "depends":   ["aster_core::process::signal::sig_num::SigNum#invariant"],
  "config":    "x86_64/release"
}
```

`id` consists of the function path, the kind and an ordinal, and not of a line number, so it survives edits elsewhere. It does not survive every edit nearby. A new `unwrap` before an old one takes
over its ordinal, and a human decision about the old one would then point to the new one. So decisions are stored with a hash of
the function path, the kind, the callee and the condition, and are reopened when the hash changes. The proof tool Why3 solves the same problem in a similar way, when it matches
old proof attempts with changed goals.
`condition` is the proposition the verifier needs; it is what an agent or a human reads.
`depends` links the proof to the annotations it used, which gives *proof provenance*:
when an invariant is removed, the tool knows which obligations to re-open.

## States

```mermaid
stateDiagram-v2
    [*] --> open: discovered
    open --> proved: verifier accepts
    open --> removed: code no longer contains the site
    open --> escalated: needs a human decision
    escalated --> removed: bug fixed / error returned
    escalated --> assumed: trust-ledger entry approved
    proved --> open: proof broken by a change
    assumed --> proved: assumption discharged
    assumed --> open: entry withdrawn
    proved --> removed: code changed
```

| State | Meaning | Counts toward the theorem? |
|---|---|---|
| `proved` | the verifier discharged it; `by` says how (effect inference, refinement, context effect, checked idiom) | yes, relative to the trust-ledger entries in `depends` |
| `removed` | a refactoring eliminated the site | yes (nothing to prove) |
| `assumed` | discharged by an entry of the trust ledger | yes, modulo that entry |
| `open` | not discharged | no |
| `escalated` | not discharged, waiting for a human; carries the finding | no |
| `unanalysed` | a whole function on which the tool failed, ran out of time, or was told not to look | no |

The theorem holds for a kernel when no record is `open`, `escalated` or `unanalysed`. Its assumptions are then the *whole* trust ledger: every entry on which a `proved` or an `assumed` record
depends, and the standing assumptions. A proved `unwrap` also rests on something, namely on the contract of `unwrap`.

An `unanalysed` function hides an unknown number of sites. When the tool gets better, they become visible, and the number of open records goes up. So that number is a list of work to do, and not a measure of the
distance to the goal.

## How it is produced

The verifier already knows most of what the ledger contains:
it visits every terminator of every function, generates a constraint for each potential
sink, and knows which constraints the solver discharged. The ledger is a structured dump of
that knowledge, which Flux today only prints as diagnostics for the *failing* cases. Three things it does not know. The `class` comes from the agent that works on the record.
The `condition` in terms of the source is a [separate extension](verifier.md#diagnostics). And `depends` can only be the list of all contracts in scope; a
smaller list takes one run for each contract that is left out.
The required extension (E7 in [The Verifier](verifier.md)) is small:
emit one record per sink-relevant terminator with its outcome, in JSON, next to the existing
error stream.

Until that exists, two approximations serve, and both were used in this project:

* **From diagnostics** — parse the verifier's errors; this yields the `open` set but not the
  `proved` set. Sufficient for the ratchet and for the agents' work queue.
* **From the binary** — the [binary audit](binary-audit.md) lists every call to a fatal sink
  that survived optimisation, attributed to source. It shares no code with the verifier.
  It is neither a superset nor a subset of the verifier's sites: it misses checks the
  optimiser removed and includes ones in code the verifier never saw.

Because the `proved` set does not exist yet, the cross-check between ledger and binary
that the design calls for has not been run.

## Uses

**Work queue.** The agents' orchestrator reads `open` records, groups them by root cause,
and orders them bottom-up in the call graph ([The Agentic Proof Loop](agents.md)).

**Metric.** Progress is the count of `open` records per crate and module;
quality is the count of `assumed` records and of trust-ledger entries.
Both are plotted over time. A module is *done* when all its records are closed and every promise on which they depend is kept everywhere in the kernel. The second half cannot be seen by looking at
the module alone.

**Ratchet.** CI compares the ledger of a pull request against the baseline and fails on new
`open` records ([Rollout](rollout.md)).

**Audit reference.** For each panic call site found in the binary, the audit looks up the
ledger: the site must map to a record that is `proved` or `assumed`, or lie in a library function whose contract covers it.
(A proof does not remove the check from the compiled code, so in a fully verified kernel
the image still contains panic calls — all dead, each with a `proved` record.)
A site with no record, or with an `open` one, indicates code the verifier did not cover or
a configuration mismatch.

**Review aid.** A reviewer of a change sees the delta: "this pull request adds 2 sites
(both proved, using invariant `X`), removes 5".

**Elision input.** A `proved` bounds check or `unwrap` is a candidate for the optimiser to
drop, if the project later decides to feed proofs back into code generation
([Research Agenda](../discussion/research.md)). This has a high price. A wrong proof would then cause undefined behaviour and not a panic, and the memory safety of the kernel would rest on Flux and on the trust ledger, not on OSTD alone.

## Scale

Three independent measurements bound the size of the ledger for the core kernel
(details in the [census](../appendix/census.md)):

{{#include ../appendix/generated/census-summary.md}}

The source-level number is the relevant one for effort.
The binary-level number is larger because inlining and monomorphisation duplicate sites,
and because it includes library internals that effect inference handles without help.
