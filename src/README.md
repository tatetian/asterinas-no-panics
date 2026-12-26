# Stoic: Proving Panic Freedom for the Asterinas Kernel

> *A design document, backed by prototypes.*

Asterinas is a Linux-compatible kernel written in Rust on the *framekernel* architecture:
all `unsafe` code is confined to a small framework, OSTD, and the rest of the kernel —
most of its code — is written in safe Rust. Soundness of OSTD therefore gives the whole
kernel freedom from undefined behavior.

This document asks what comes next:

> **Given no undefined behavior, how can we ensure that the kernel never panics?**

It proposes **Stoic**[^name], an approach for *formally proving* that no execution of the
Asterinas kernel reaches the panic handler, designed for a code base of hundreds of
thousands of lines that changes every day, and for a world in which most of the proof work
is done by AI agents.

An answer that looks cheaper exists: let the kernel *recover* from a panic by unwinding
the stack and ending the thread that panicked. We built and measured such a kernel before
proposing anything more. In our builds it added several percent to the time of a minimal
system call and 20% to the size of the kernel image. More importantly, it does not
replace prevention: it leaves half-finished updates behind, it cannot recover from every
panic, and where it works it does so by killing the process that made the request.
[Recover from Panics, or Prevent Them?](background/recover-or-prevent.md) has the
argument.

## The proposal in brief

* **One property, fixed in advance.** Every panic in Rust ends in one function.
  "No panic" is the unreachability of that function from every entry point of the kernel
  image — a property that needs no functional specification of the kernel.
* **An existing verifier as the engine.** [Flux](https://github.com/flux-rs/flux) is a
  tool that checks, at compile time, conditions attached to Rust types, such as "this
  index is smaller than that length". It works on ordinary Rust code and needs few
  annotations. It is the best starting point we found, and on its own it is far from
  enough; the [next section](#what-stoic-adds-to-flux) explains why.
* **Three kinds of facts, three techniques.** The core kernel's hand-written code
  contains about 1,300 explicit panic sites (`unwrap`, indexing, `assert!`, and the
  like). In a classified sample of 165 of them, the fact that keeps the site from firing
  is about *values* in 53% of the cases, and about the execution *context* or the
  *structure* of the object graph in 44% (±6 points; the two halves are of similar size).
  Stoic uses refinement types for the first, inferred effects ("ghost context") for the
  second, and Rust's own types for the third.
* **Agents write the proofs; a deterministic gate keeps them honest.**
  Because the property is fixed, an annotation an agent writes is a lemma the verifier
  checks, provided it is one of the checked forms and does not change the program the
  verifier sees; the gate enforces both. What must be trusted is listed in a ledger that
  agents cannot extend unnoticed.
* **Module by module, against a ledger.** A module is *closed relative to its trust
  ledger* when its own obligations are proved and everything it assumes about its
  callees and its context is a categorised record of that ledger. The kernel is verified
  when the trust ledger contains only the standing assumptions.
* **A second view.** The source-level proof is cross-checked for coverage by an audit of
  the compiled kernel image.

## What Stoic adds to Flux

If a verifier for Rust already exists, why is running it on the kernel not the whole
answer? This section says what Flux does and where it stops. No prior knowledge of
Flux is assumed; the [primer](background/verification-primer.md) goes deeper.

### What Flux does

Flux lets a programmer attach a condition to a type and checks the condition at compile
time. For example, this signature says that the index `i` must be smaller than the
length `n` of the slice:

```rust
#[flux::sig(fn(v: &[u8][@n], i: usize{i < n}) -> u8)]
fn get(v: &[u8], i: usize) -> u8 {
    v[i]        // cannot go out of bounds: i < n is known here
}
```

Flux then does two things. Inside `get`, it uses `i < n` to show that `v[i]` cannot
fail. At every call of `get`, it demands that the caller pass an index that is in
range, and reports an error where it cannot show that.

Flux checks one function at a time. When a function calls another, Flux looks only at
the callee's signature. That is what lets it handle a large code base. Flux also has a
*no-panic mode*, in which a function passes only if everything it calls is known not
to panic.

### Where Flux stops

We ran Flux on the whole core kernel. It processed the code and reported more than
21,000 places it could not show to be panic-free. Most of the work lies in six problems
that Flux does not address. Each of them is a part of Stoic.

**1. Flux can report no error for code that panics.**
Some code runs without a call being written in the source. A destructor runs when a
value goes out of scope. A function may be reached through a pointer. Today's Flux does
not check these cases, and we wrote small programs that Flux accepts and that panic when
run. Stoic lists the extra rules the verifier must enforce, and states precisely under
which conditions "Flux reports nothing" means "the kernel cannot panic". That statement
is the [theorem](overview/theorem.md).

**2. Half of the reasons why kernel code does not panic are not about values.**
Flux's conditions describe values: an index, a length, an `Option` that is `Some`.
Much kernel code relies on other kinds of facts:

* "This global was initialised during boot", so reading it with `.get().unwrap()` is
  fine.
* "No spin lock is held here", so the thread may sleep. OSTD panics if a thread sleeps
  while holding one.
* "This object's parent still exists", so upgrading the back-pointer to it succeeds.

In our sample of the kernel's panic sites, about half are of this kind. For the first
two, Stoic adds a second analysis, called *ghost context*. It follows the kernel's call
graph and checks, for example, that every path to a function that needs an initialised
global runs after the initialisation. For the third, Stoic gives coding patterns that
express the fact in Rust's own types, so that the `unwrap` disappears.

**3. The kernel runs on many CPUs; Flux reasons about one function on one thread.**
Another thread may change shared data between any two steps. Stoic argues why
one-thread reasoning is still enough: in safe Rust, shared data can only be changed
through a lock or an atomic, so a condition attached to the data's type holds as long
as every writer re-establishes it.

**4. A proof rests on assumptions, and somebody must keep track of them.**
Flux cannot look inside the standard library or OSTD. For their functions, a person
writes a signature and Flux believes it. One wrong signature makes every proof that
uses it worthless, without any error. Stoic records every such assumption in one list,
the *trust ledger*, and defines when a module counts as done relative to that list.

**5. Somebody has to write thousands of annotations.**
Stoic's plan is that AI agents write them. An agent could make the verifier pass by
changing the kernel's behaviour or by quietly adding an assumption, so every change
goes through an automatic gate that checks it did neither.

**6. The proof is about source code; what runs is a binary.**
Stoic adds an independent audit of the compiled kernel image. It finds every
instruction that can reach the panic handler and matches it against the proof.

So Stoic's contribution is not a new verifier. It is an account of why a good verifier
does not settle the question, and a design for the six parts that must surround it.
None of the six is finished. Some were tried on the real kernel and some exist only as
a specification; the next section says which.

## What the prototypes showed

The design was tested with experiments on the real kernel. The short version has three
parts.

* **It works on real kernel code, in the small.** AI agents took two subsystems of the
  core kernel, the scheduler and System V IPC, of about 1,500 lines each. They added
  annotations and changed code until Flux reported nothing for either. To see whether
  "nothing" means anything, 18 bugs were planted in the two subsystems; Flux reported
  all of them.
* **The two results rest on assumptions that nobody has checked yet.** Both subsystems
  call into the standard library, OSTD, and the rest of the kernel. What the proofs
  assume about those callees is written down (for the scheduler: 145 signatures and 11
  conditions on the execution context) and is not yet proved.
* **One crate was taken all the way, and the verifier's answer was checked.** The
  kernel's ring buffer, the queue behind pipes, terminals and Unix sockets, now passes
  the verifier with 30 lines of annotation. Getting there exposed four ways to make the
  crate panic. We then injected 49 bugs and *ran* each one: the verifier had reported
  every bug that we could make panic, and it raised two false alarms.
* **The verifier is not ready.** Today's Flux accepts some programs that panic. The
  fixes are specified in this document and, with one exception, not implemented. The
  exception is a defect that the ring-buffer work found and fixed: in the kernel's build
  configuration, Flux overlooked division and bounds checks inside library functions.
* **The whole method was applied to a whole kernel.** [MiniAsterinas](experiment/README.md)
  is a small rewrite of Asterinas: about 6,500 lines of safe Rust and 151 Linux system calls,
  passing 368 programs of two test suites. Two reviews found five panic bugs in it, and
  1.5 million random system calls found none. After these were fixed, the verifier checks all
  functions of the kernel and reports no possible panic, provided that a written list of assumptions
  about the libraries is true. The work on the proof found a sixth bug that everything before had missed. It
  also showed two weak points. A kernel can crash without any panic in its code, when it
  gives the processor a bad value; the design now covers this. And an assumption of the proof, that memory is
  abundant, had hidden a mistake with which a program could still stop the kernel.

So **no part of Asterinas has been verified** in the sense of the
[theorem](overview/theorem.md). Within Asterinas, the ring buffer comes closest: its proof rests on a
written list of 30 assumptions. The 21 that are an axiom or describe library and OSTD
functions were each tested or reviewed by a second party. None is proved. The experiments show that the approach is feasible and
where the remaining work is.

### The experiments one by one

Each entry gives the question, what was done, and the result. The letter refers to the
appendix with the details.

**Would it be enough to recover from panics?**
We think not. We built the kernel with unwinding, wrote an improved recovery (catch the
panic, kill the process properly, carry on), and made panics happen in nine situations
that we constructed. In four, the improved recovery killed one process
cleanly, and in two the test saw no effect. In the other three it did not help: a rename
left a file in neither directory, a panic in one expired timer left three processes
asleep past their deadline until they were killed, and a panic in a destructor powered
the machine off. The unwinding kernel was also slower and larger, and it did not boot
with the stack size that release builds use. A recovery limited to regions designed for
it might do better; we did not build one. ([J](appendix/unwinding.md))

**Why does kernel code not panic today?**
We sampled 165 panic sites from the core kernel, out of about 1,300, and wrote down
for each the reason it cannot fire. About half of the reasons are facts about values.
About half are facts about the execution context or the shape of the object graph.
For 3% of the sites there is no reason: they are bugs, or they depend on unchecked
input. ([A](appendix/census.md))

**Which verifier handles kernel code best?**
We wrote 20 small programs, each isolating one kernel idiom, and tried them in Flux
and in Verus, a second verifier for Rust. Flux proved 18 and Verus 11. Each tool had one
attempt, so this is an indication and not a ranking. ([C](appendix/pattern-suite.md))

**Can Flux process the whole core kernel?**
Yes. It checks about 21,000 functions in 7 to 11 minutes and 7 GB of memory. Two
thirds of the functions pass with no annotation at all. About 950 functions had to be
skipped because of bugs in Flux. ([B](appendix/flux-trial.md))

**How much does knowledge about library functions help?**
Without it, Flux must assume that every library call may panic. Signatures for 291
library functions removed about 30% of its reports. About 11,400 remain.
([B](appendix/flux-trial.md))

**Can facts about the execution context be inferred automatically?**
A prototype of ghost context analysed the whole kernel image in 5.5 minutes. It found
one real hazard: a path on which the kernel may sleep while holding a spin lock. It
does not yet model the handlers that OSTD runs in the middle of a thread, such as the
page-fault handler. ([E](appendix/ctx-prototype.md))

**Can real modules be verified without rewriting them?**
This is the experiment with the scheduler and IPC. When the agents were told to assume
nothing, they got stuck, because the missing facts were about functions outside the
module. Once they could record such facts as explicit assumptions, both modules reached
zero reports. About a fifth of the scheduler's lines changed on the way. Both modified
kernels boot and pass the regression tests that the original passes.
([D](appendix/verified-modules.md))

**Can one crate be finished, and is the verifier right about it?**
We took the ring-buffer crate (494 lines) from 85 reports to none. Four of the things we
had to fix were real: the crate panicked for zero-sized items and for very large
capacities, two threads could corrupt it through one method, and three methods panicked
on purpose when a caller passed a wrong count. Then we tested the proof instead of the
code. Of 49 injected bugs, the verifier reported 25. Running all 49 under random
operations made 23 of those 25 panic, and none of the 24 it accepted. The same exercise
uncovered a defect in Flux itself. ([I](appendix/ring-buffer.md))

**Do annotations change the kernel?**
In the case we tested, no: the machine code with and without annotations is identical,
byte for byte. We later found a way to fool this check, and the document now specifies
a stronger one. ([H](appendix/reproduce.md))

**What does the compiled kernel contain?**
The release image has 10,535 instructions that call the panic machinery, 4,960 of
them in the core kernel. Matching them against the proof has not been done.
([F](appendix/binary-audit.md))

**Can Flux's answer be trusted for this property?**
Not yet. We wrote 41 small programs that try to get a panic past it. Six were accepted
and panic when run. A seventh gap, which the 41 programs could not see because they ran
on a development machine and not in the kernel's configuration, turned up later and is
fixed. ([Soundness Hardening](design/hardening.md),
[G.14](appendix/findings.md#g14-verifier-built-in-checks-in-library-bodies-were-ignored))

**Did the work find bugs in the kernel?**
A few: the sleeping hazard above, several internal functions that panic on inputs
their current callers happen not to pass, the problems in the ring buffer, and two
arithmetic mistakes in the scheduler that are not panics. ([G](appendix/findings.md))

The same results as one table, with all numbers and caveats, are in the
[Design Overview](overview/README.md#status-of-the-prototypes).

## How to read this book

| If you want… | Read |
|---|---|
| the case for the project | [Motivation](motivation.md) |
| enough formal-verification background to follow the rest | [A Formal-Verification Primer for Kernel Developers](background/verification-primer.md) |
| to see why real kernel code does not panic, with examples | [Motivating Examples](background/motivating-examples.md) |
| the design on a few pages | [Design Overview](overview/README.md) |
| the precise claim and its assumptions | [The Theorem and Its Assumptions](overview/theorem.md) |
| the component you care about | [Detailed Design](design/README.md) |
| what does not work | [Limitations](discussion/limitations.md) |
| the whole method run on a real kernel | [A Kernel-Scale Experiment](experiment/README.md) |
| the data | [Appendix](appendix/README.md) |

The book is written for kernel developers. It assumes familiarity with Rust and operating
systems, and none with formal verification.

## Scope and status

The design targets the *core kernel*, `kernel/core/src`, and states what extends to the rest
of the image. It is a design, not a completed verification: the prototypes exercise each
component on real code, at whole-kernel scale where the question is scalability and on
individual modules where the question is proof effort. No kernel source was changed;
all experiments ran on copies, and the patches they produced are kept with the prototypes.

The design was revised after an external review that found three errors of substance:
the theorem did not follow from its stated premises, the gate that keeps agents honest
could be passed with a change that made the verifier check a different program, and the
rule for invariants of shared data rested on unstated assumptions about library code.
Each was confirmed, two of them with a program that today's verifier accepts and that
panics when run ([Soundness Hardening](design/hardening.md#refinement-layer-probes)).
The fixes are specified in this revision and are not implemented.

[^name]: The Stoics held that one should be unperturbed by whatever happens.
A kernel that cannot panic is unperturbed by construction.
