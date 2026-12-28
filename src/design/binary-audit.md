# The Binary-Level Audit

The proof is about source code as the verifier sees it.
What boots is a binary produced by a different path through the compiler, with
optimisation, monomorphisation, link-time optimisation, and assembly stubs in between.
The binary-level audit is a second look at the artefact that actually runs.
It shares no code with the verifier, and its job is to *disagree* with it when something is
wrong. It is a check of coverage. It is not a second proof, it is not a premise of the
theorem (condition C6 is a cross-check), and it is not fully independent: it trusts
symbol names to find the sinks and debug information to attribute them, and it shares
the ledger's notion of what a site is.

What exists today is the first half, a census of the sinks in the image. The cross-check
against proved records has never been run, because no ledger of proved records exists:
today's verifier reports what it could not prove and does not emit what it did
(extension E7).

## What it does

Input: the release kernel ELF, built as usual plus line tables
(`CARGO_PROFILE_RELEASE_DEBUG=line-tables-only`). Line tables should not change the code. The audit has to show that, by comparing the loaded parts of this file with those of the image that ships.
We have not done so.

0. **Match the image against the list of functions** (not built). Every function symbol and every piece of assembly in the image must be in the manifest's list of function instances, with the set to
   which it belongs. The symbol names identify the instance. Without this step the audit finds sinks and not *code*: a forgotten
   function that contains no panic call of its own would go unnoticed.
1. **Identify the sinks.**
   Seed with the panic machinery by symbol path: `core::panicking::*`,
   `core::option::unwrap_failed`, `core::result::unwrap_failed`,
   `core::slice::index::*_fail`, `core::cell::panic_already_*`, `alloc::alloc::handle_alloc_error`,
   the panic handler, OSTD's abort. Then discover *wrappers* — outlined cold functions all of
   whose paths end in a known sink — by a least fixpoint over each function's control flow.
2. **Find every transfer to a sink.**
   Disassemble all executable sections; record each `call`, `jmp` or conditional jump whose target is a sink;
   classify by sink kind.
3. **Attribute to source.**
   Map each site's address through DWARF to its *inline stack*: the innermost frame says
   which library check fired (`option.rs`), the nearest kernel frame says which kernel line
   caused it.
4. **Build the direct call graph** and compute, per function: contains a site; can reach a
   sink; contains indirect transfers.
5. **List the instructions that can fault** (below; not built).
6. **Cross-check against the obligation ledger** (below; not built).

The prototype (`prototypes/panic-audit/panic_audit.py`: about 800 lines of Python over the
standard LLVM binutils and `addr2line`, no other dependencies) processes the 37 MB kernel ELF
with about 110 MB of temporary storage. It validates itself against independent
tooling: symbol and section sizes against `readobj`, every decoded transfer target against
the raw ELF bytes, the site census against a fresh disassembly, reachability by two
different fixpoint algorithms, and 15 source attributions against the files.

## What it found

For the current kernel (before any verification):

| Kind of site | Sites | of which with innermost source in `aster-core` |
|---|---:|---:|
| `Option::unwrap` failure | 2,638 | 184 |
| explicit panic (`panic!`, `unreachable!`, `assert!` expansions, …) | 2,001 | 112 |
| `Result::unwrap`/`expect` failure | 1,265 | 23 |
| other (outlined assertion helpers, etc.; 739 of them are reference-count overflows, excluded by assumption A8) | 866 | 123 |
| `Option::expect` failure | 504 | 50 |
| `RefCell` borrow failure | 467 | 22 |
| bounds check | 440 | 76 |
| slice range check | 356 | 9 |
| `assert_eq!`-style failure | 114 | 4 |
| division / remainder / shift | 86 | 36 |
| *allocation failure (excluded by assumption A3)* | *1,798* | *67* |
| **Total** | **10,535** | **706** |

Three observations follow from this table and the accompanying reachability numbers.

**`unwrap` dominates, bounds checks do not.**
Bounds checks, the classic target of panic-freedom work, are 4% of the sites in the whole
image, and `unwrap`/`expect` on `Option` and `Result` are 42%.
The 4% does not transfer to kernel code: the image is dominated by inlined library code
from which the optimiser has already removed the checks it can prove. Among the 706
sites whose innermost frame is in `aster-core`, bounds, range, and division checks
together are 17% (121 sites), and the source sample has 22% for the same three kinds.
The qualitative conclusion agrees with the source-level census: a tool specialised in
arithmetic and array bounds would address a minority of the problem.

**Most panic sites in kernel functions are inlined library code.**
4,960 sites sit in functions owned by `aster_core`, but only 706 have their innermost source
line in `aster-core`; the rest are checks inside `core`/`alloc` functions inlined into kernel
code. The kernel's obligations are therefore largely *preconditions of library calls*,
which is what the contract library is for. Of the 4,960, 780 are allocation failures and 557 reference-count overflows, which the theorem excludes by assumption. That leaves 3,623.

**The optimiser is not a verifier.**
After full optimisation with thin LTO, 36% of `aster_core` functions still directly contain
a panic call, and 61% can reach one through direct calls. The compiler removes checks it can
see through locally; it does not know type invariants, lock invariants, or context.

The audit also surfaced code that panics *unconditionally* — functions consisting of nothing
but a call to a sink ([Findings](../appendix/findings.md)).

## The cross-check

Once the verifier produces a ledger of proved records, the audit becomes a consistency
check between two views of the same program. This section is design: it has not been
executed.

**Matching a site to a record.** The obvious key is the source line from the debug information. The data say that it is not good enough. Of the 4,960 sites in core-kernel functions, 437 have no kernel line at all, and
the others share 2,033 combinations of file, line and kind; one combination has 212 sites. Two better keys are in the binary. The *symbol name* identifies the function instance, with its type arguments. And every
panic call passes the address of a constant with file, line and *column*. So `loc(s)` below means the pair of the two, and debug information is used only as a fallback. (For this, the audited image must keep these constants,
which the identity check of the [gate](agents.md#gate) removes.)

**Sites in verified functions.** For every site `s` whose inline frames include a function of the verified set **V**, with location `loc(s)` and kind `k(s)`:

| Ledger says about `loc(s)` | Audit verdict |
|---|---|
| a record of kind `k(s)`, status `proved` | **expected**: the check is provably dead but the optimiser kept it |
| a record with status `assumed` | expected; counts against that trust-ledger entry |
| a record with status `open` / `escalated` | consistent; the kernel is not yet verified here |
| **no record** | **alarm**: the binary contains a panic path the verifier did not consider |

The last row is the valuable one. It fires for

* some verifier soundness gaps — a panic site in a destructor or other code that the
  verifier never visited shows up as a site with no record
  (but see the limits below: a *missing call edge* into verified code does not);
* configuration mismatches — code compiled under a `cfg` the verifier did not see;
* excluded code — functions the verifier was told to ignore;
* code outside the verified set that was assumed panic-free by a wrong contract —
  the site is in a library function for which the ledger expected none.

**All other sites.** About a third of the 10,535 sites (3,418) have no frame in a kernel crate. They lie in library functions and in OSTD, for which the ledger has no record per site. There the rule is per function:

| The function is | The binary must show | Otherwise |
|---|---|---|
| summarised (**S**): Flux inferred that it has no sink anywhere below it | no direct path to a sink, except those excluded by A3 and A8 | the inference is wrong |
| trusted (**T**), with the contract "never panics" | the same, or a reason for each remaining site in its record | the contract is wrong, or the reason was not written down |
| trusted, with a condition | sites are expected; they are counted | — |

The first row needs no ledger of proved records, only the list of functions that Flux has inferred to be safe. It could be run today. We believe that it would have found the
[defect in Flux](../appendix/findings.md#g14-verifier-built-in-checks-in-library-bodies-were-ignored) that a proof stumbled on by luck.

### Instructions that fault

The fourth kind of [fatal sink](../overview/theorem.md#fatal-sinks) is an exception in kernel mode. It is not a call, and nothing in the source shows it. The image shows it, because the audit decodes every instruction.
Only a fixed set of instructions can fault depending on their operand or on the state of the processor. In the measured image we counted, among others, 26 `wrmsr`, 18 `rdmsr`, 15 moves to control registers, 2 `iretq`, and one each of `sysretq`,
`wrfsbase`, `wrgsbase`, `xrstor64` and `xsetbv`. That is a list that a person can read.

The rule: each such instruction maps to a `FAULT` record of the [trust ledger](trust.md#instructions-that-fault-t15), which says where the operand comes from and why it cannot be a bad one. The same holds for each of the 290 division instructions that is not preceded by a check. An instruction without
a record fails the audit. This turns "we hope that we have found all such functions" into a finite check. The table of instructions is needed once per architecture.

### Residual sites and elision

In a fully verified kernel, the binary will still contain panic calls: all of them dead,
each matched to a `proved` record. That is the expected steady state and is harmless.
It is also an opportunity ([Research Agenda](../discussion/research.md)): the ledger tells
the compiler which checks are redundant. If the project chooses to exploit it, the audit
gains a crisp success criterion — *no reachable panic call in verified functions* — at the
price of moving the verifier from "trusted to accept" to "trusted to optimise".

## What the audit does not prove

The audit is evidence, not proof, and its limits should be stated:

* it sees direct transfers; a panic reachable only through an indirect call is attributed
  to the callee, not the path;
* it matches *sites*, not *paths*. If the verifier missed a call edge — say, through a
  function pointer — into a function whose bounds check was proved *under a precondition*,
  the check maps to its `proved` record and the audit is satisfied, although the unseen
  caller may violate the precondition. Closure of the call graph is condition C3 of the
  theorem and has to be established at source level; the audit cannot stand in for it;
* aborts compile to trap instructions, not calls. The prototype records the 1,051 trap
  instructions in the image but does not yet classify them (most are the unreachable
  filler the compiler emits after a call that does not return; those from the abort
  intrinsic are fatal sinks and need records like any other site);
* a call of `ostd::power::poweroff` or `restart` is a sink only with a failure code. The audit can list these calls and cannot decide them;
* the allocation category mixes two sinks: of its 1,798 sites, 1,099 call the
  out-of-memory handler and 696 go through `raw_vec::handle_error`, which also reports
  capacity overflow — excluded for amortised growth, an obligation for explicit size
  requests (assumption A3). The binary cannot tell these apart; the source-level contracts
  on `with_capacity` and `reserve` carry the obligation;
* it cannot see that the verifier checked a different program from the one that was
  built, when the difference adds no sink: a constant that differs under the verifier's
  `cfg` changes which values reach a bounds check and leaves the check where it was.
  That is condition C4, established by comparing MIR;
* sink discovery is by name and local control-flow analysis; a new panic entry point in a
  future tool chain must be added (the audit must report all non-returning functions it cannot
  classify, to make this visible; the prototype does not);
* it says nothing about hangs or stack overflow, and nothing about page faults on ordinary memory accesses.

Its value is that its failure modes are largely *unrelated* to the verifier's:
it is a check of coverage on the artefact that ships, by a tool that shares no code with
the verifier. It is not a second proof.

## Use in CI

The audit runs on every release build:

* the site census per crate and module is published with the ledger metrics;
* the cross-check runs for verified crates and fails the build on "no record" sites;
* the list of always-panicking functions is diffed against the previous build.
