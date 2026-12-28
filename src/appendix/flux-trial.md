# B. Trial: Flux on the Core Kernel

## B.1 Question

Can the chosen verifier process the *entire* core kernel — 767 files, 141,000 lines,
generics, trait objects, macros, `build-std` for a bare-metal target — and what does it
say when it does? No annotations or contracts were added; the purpose is to measure the
starting point.

## B.2 Setup

`aster-core` was checked in a copy of the tree with

```toml
[package.metadata.flux]
enabled = true
no-panic = true
check-overflow = "lazy"
```

for the kernel's real target (`x86_64-unknown-none`, `core`/`alloc` rebuilt), with a timeout of 20 s for each
solver query (a function can need several). Two deviations from the shipped configuration should be kept
in mind: the profile is derived from `dev` with overflow checks off, so `debug_assert!`s
are present and counted; and Flux runs on a compiler one week newer than the kernel's. The only source change needed to *start* was one attribute:
`aster-core` enables a feature (`custom_inner_attributes`) that Flux's own injected
preamble also enables. [Reproducing the experiments](reproduce.md) gives the command line.
The newer version accepts the duplicate-feature example without that source change
([FC11](flux-issues.md#fc11)); the measurements here still use the baseline.

Four more things make the numbers of this appendix look better than they are:

* The runs were made before we fixed [a defect in Flux](findings.md#g14-verifier-built-in-checks-in-library-bodies-were-ignored) that hid built-in checks inside library
  functions. We estimate that this hid about 0.7% of the reports.
* Calls *into* an excluded function are not reported, because Flux assumes that a trusted function of the crate does not panic.
* Some closures are accepted without being checked ([Hardening, Gap 5](../design/hardening.md#gap-5-closures-that-are-not-passed-to-anyone)). The crate has 1,628
  closures. We do not know how many are affected.
* Destructors of other crates, calls through function pointers, and assembly in dependencies are not checked at all.

## B.3 Getting a complete run

The first attempt did not finish. Flux hung on one function
(`arch::x86::cpu::fill_feature_info`, 300 lines of bit tests) with its constraint solver
at 7 GiB; with a solver timeout it got through four top-level modules and then aborted
with an internal panic that its error recovery does not catch.

A complete run required marking the items on which the tool fails as excluded
(`trusted`/`ignore`), iteratively, until the run reached the end of the crate.
The final exclusion list:

{{#include generated/flux-exclusions.md}}

Two tool defects account for 82% of the exclusions:
the unsizing coercion to trait objects — ubiquitous in a kernel that passes
`Arc<dyn Inode>` and `Arc<dyn FileLike>` around — and one macro expansion pattern.
Minimal reproducers for the main failure classes are in
`prototypes/flux-census/repros/`.
[The consolidated inventory](flux-issues.md#crashes-and-unsupported-code) records their
newer-version results: the Box coercion fix does not fix Arc coercions or the callback
crash. The measured exclusion counts above remain those of `94a2273`.

(The table counts exclusion *records*. One record can cover several generated bodies:
the records correspond to 979 function bodies and 3 static initialisers.)

An excluded function is an unverified function. The exclusions are a measure of what
robustness work (extension E6) has to deliver before whole-kernel verification can be
claimed, and under the design they would each be an entry in the trust ledger.

## B.4 Result without contracts

{{#include generated/flux-trial-summary.md}}

By top-level module:

{{#include generated/flux-modules.md}}

The share of accepted bodies is between 53% and 74% for most subsystems, and about 40% for `sched` and `thread`. It says more about
macros than about kernel code. Macros generate 70% of all bodies, and those pass more often. In the run with the
[contract library](#b5-with-a-contract-library), 76% of the generated functions pass, but only 52% of the functions that a person wrote. We have not computed this split for the run without contracts, where
the second number must be lower.

### What the verifier asks for

The 25 most frequent callees in the diagnostics:

{{#include generated/flux-top-callees.md}}

The list reads as a specification of the contract library's first release:
logging (four of the top five entries are the expansion of a log statement),
`Option`/`Result` combinators and the `?` operator, lock acquisition and guard
dereference, reference counting, formatting, iterators.

{{#include generated/contract-demand.md}}

### Why the verifier does not infer more by itself

Flux's panic-effect inference can only look into functions whose MIR is available.
For functions of other crates that is the case for generic and inlinable functions, whose
MIR is stored in crate metadata, but not for ordinary non-generic functions:
hence `MightPanic(NoMIRAvailable)` for `ostd::log::level::is_enabled`, which is three
lines of integer comparison.

{{#include generated/flux-mir.md}}

## B.5 With a contract library

{{#include generated/ablation.md}}

## B.6 Performance

{{#include generated/flux-perf.md}}

The slowest body by far is the generated system call dispatcher, a single function with
several hundred match arms. A small number of functions hit the solver's time limit
(they are listed among the exclusions in B.3).

## B.7 Lessons

1. **Processing the crate is not the obstacle.** Whole-crate checking of the core kernel
   takes minutes and fits in the memory of a laptop. The figure is for a run in which no
   contract is loaded and a third of the bodies fail early; runs with a partial contract
   library took 7.5 to 10.5 minutes, and the cost with every body annotated is unknown.
2. **Robustness is the first obstacle.** Out of the box the tool does not finish;
   two defects are responsible for most of it.
3. **Library knowledge is the second.** Two thirds of the diagnostics (68%) are calls for which
   only a contract is missing or about which the verifier knows nothing. With calls that panic under a condition it is 87%.
   Dependency MIR removes 30% of all diagnostics by inference alone (B.4); a first
   contract library of about 290 functions removes 31% (B.5). Neither is close to
   sufficient: half of what remains is still "effect unknown".
4. **What remains is the real work.** Each of the two measures leaves about 15,000 diagnostics. For the library that is 11,400
   distinct obligations. The two together were not measured. At least 4,400 of the 14,800 state a condition on the kernel's own
   data or context. About half of the source-written functions are already free of diagnostics.
5. **"Zero diagnostics" is not yet "proved".** Until the soundness rules of
   [Hardening](../design/hardening.md) are in place and the exclusions are gone, an
   accepted body means "no panic path that the tool models".
