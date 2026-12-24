Round 2 took two real subsystems of the core kernel and asked for a result that is easy to
state and hard to fake: **zero diagnostics for the module in an unfiltered whole-crate
run**, with no trusted kernel items, every library contract cited to its source, seeded
bugs, and vacuity checks. The agents were told not to assume anything they could not
justify from source.

| | Scheduler (`sched/`) | System V IPC (`ipc/` + three system calls) |
|---|---:|---:|
| Source-written lines | 1,545 | 1,482 |
| Bodies in scope | 154 functions, 5 statics | 451 (66 source-written functions; the rest generated) |
| Diagnostics at start | 257 | 204 |
| Diagnostics at end | **152** | **142** (227 counting generated code owned by the module) |
| Kernel annotation lines | 10 | 16 |
| Executable lines changed | +30 / −20 | +18 / −9 (plus a fix to a vendored macro) |
| New extern contracts, each cited | 55 | 24 |
| Trusted or ignored kernel items added | 0 | 0 |
| Exclusions removed / remaining in scope | 1 / 2 | 8 / 0 |
| Seeded bugs detected | 7 of 7 | 7 of 7 |
| Vacuity probes rejected | all | 2 of 2 |
| Ordinary build of the modified tree | passes | passes |
| Whole-crate run | 452 s | 626 s |

**Neither module reached zero.** That is the headline, and the reason is instructive.

### What was proved

In both modules, the obligations of the kind the [walk-through](../overview/walkthrough.md)
shows went through as designed:

* *Range-restricted types.* `Nice` (−20..=19) indexes the 40-entry weight table; the
  proof is a refinement on the library's ranged-integer type, established by its
  constructor and preserved by its accessors. Likewise semaphore counts (1..=32000) and
  IPC identifiers.
* *Small arithmetic facts.* `bool as usize` is 0 or 1 (indexing the active/inactive
  arrays); a heap's length plus one is not zero (a divisor).
* *Loops.* Iterator chains over pairs of indices were rewritten as bounded `while` loops,
  preserving order and early exit; the seeded off-by-one variants are rejected.
* *Callbacks.* Functions taking closures got `no_panic_if(F::no_panic())`, and one function
  pointer parameter became a generic `FnOnce` so that its effect can be tracked.
* *Validation paths.* Replacing a checked lookup or a `try_from` by `unwrap` in a system
  call handler is rejected at that line.

A tool defect was also repaired along the way: the macro workaround found for `bitflags`
removes 356 of the 950 exclusions of the whole-crate run.

### What stopped the proofs

The scheduler agent classified each of its 152 residual diagnostics:

| Residual cause | Diagnostics | Nature |
|---|---:|---|
| Library callee without a (precise enough) contract | 54 | contract library |
| Formatting in `Debug` implementations | 30 | contract library (effect-polymorphic `fmt`) |
| Generated atomic wrappers that accept any ordering and arbitrary conversion callbacks | 18 | API is wider than its uses; narrow it or specify it |
| `bitvec` operations (which also need a bound on the bitmap's content) | 12 | contract library + kernel fact |
| Lock acquisition | 10 | context (J6): may the caller block here? |
| Once-initialised globals, calibrated clock | 7 | context (J6) |
| Assertions that are present because the experiment ran with debug assertions on | 5 | configuration artefact (initialisation and membership facts) |
| Collection effects (capacity, comparison callbacks) | 4 | contract library |
| Callback effect through a nested closure | 1 | tool limitation |
| Scheduler invariants: priority below 100, bitmap bit set ⇒ queue non-empty, CPU id indexes the run-queue array, weight sum non-zero, queued task is a thread | 11 | **kernel facts** (J5/J7) |

The IPC residuals have the same profile, with these kernel facts left open:
every queued operation's semaphore index is below the length of the locked semaphore
array (a fact that must survive a `Vec`, two linked lists, and a `Mutex`);
the ID allocator's state; and correlations between linked-list cursor operations.

So about five sixths of what remained is knowledge about code *outside* the module that
the agents, under instructions to assume nothing, declined to assume; a tenth is context;
and the rest is facts about the module itself that need a relational invariant across a
collection — exactly the class the design calls hard (J5, and J7 "membership").

### What the proofs uncovered

No panic reachable from a system call was established in either module. Both agents found
internal APIs that are *wider than they need to be*:

* The macro-generated atomic wrappers (`AtomicNice`, `AtomicStatus`, …) expose
  `load(ordering)` and `store(ordering)` with an arbitrary ordering; `load(Release)` panics
  in `core`. All existing callers pass valid constants. A proposal narrows the wrappers to
  the orderings actually used.
* An IPC table created with a small maximum can be asked to insert a globally valid
  identifier beyond its capacity; the bit-set allocator underneath indexes without a
  check. Current callers stay within bounds. A proposal adds the check.
* `Formatter::debug_struct` writes the struct name on construction, so it is not
  unconditionally panic-free as the first census had classified it — a correction to the
  contract library's input.

### What this means for the design

1. **The mechanism works on real code where the fact has a home in a type.** The same
   three or four idioms carried both modules as far as they got.
2. **A module cannot be finished in isolation.** Its obligations are mostly about its
   callees. The contract library and the context analysis are prerequisites, not
   refinements, which is why the rollout plan front-loads them.
3. **Collection-content invariants are the hard residue**, and they were not solved here.
4. **Agents instructed to be honest are honest.** Neither report claims more than was
   checked; both list what was assumed, what was left, and where a lower diagnostic count
   is *not* a proof.

Points 2 and 3 are what round 3 was designed to test.

## D.3 Round 3: completion under an explicit trust ledger

{{#include round3.md}}
