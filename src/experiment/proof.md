# Proving It Panic-Free

This chapter applies the [design](../design/README.md) to the kernel in which the five bugs of the
[previous chapter](bugs.md) were fixed.

## The result

| Question | Tool | Answer for the final kernel |
|---|---|---|
| Can a function of the kernel panic? | Flux, all functions in one run except the seven listed [below](#what-the-result-depends-on) | no report, in about 40 seconds |
| Can the kernel sleep in atomic mode? | the [context analysis](../design/ghost-context.md) | no report |

So both tools are satisfied. This does **not** mean that the kernel cannot panic, full stop. It means that
it cannot panic *if* a list of written assumptions is true. The list is described
[below](#what-the-result-depends-on).

Reaching this point took three kinds of work:

1. **Contracts.** A contract says when a library function does not panic. Without contracts, Flux
   reports 1,653 possible panics in the final kernel, because it must assume the worst of nearly every
   call into the standard library and OSTD. The kernel's proof has 399 contracts.
2. **Changes to the kernel.** About half a thousand lines were added. Some long functions were split, because
   Flux gave up on them. Unwraps and indexing were replaced by code that returns an error. Most of
   these places could not have panicked, but the reason was somewhere else in the kernel, and the verifier
   wants a reason it can see.
3. **Annotations.** Very few: 19 lines in the whole kernel. The contracts carry nearly all of the
   specification.

## The bug that the proof found

When we wrote the contract of `UserMode::execute`, the OSTD function that switches to the user program, we
asked which argument values its instructions reject. The answer was a sixth bug.

To enter a program, the kernel executes the `IRETQ` instruction with the address at which the program
continues. The processor raises an exception if this address is not valid, and it does so while it is still in
the kernel. Because the processor is halfway through the switch, handling this exception
fails as well, and the machine restarts without printing anything.

A program can choose this address in several ways. It can change the saved address before `sigreturn`. It can
register a signal handler at an invalid address. It can place a system call instruction at the
very end of the address space, so that the address after it is invalid. Each of these restarted the
first version of the kernel, and the fixes of the previous chapter did not help.

The fix has two parts. The kernel checks the address before it enters the program and sends a signal if it
is invalid. It also never maps the last page of the address space, a rule that Linux and OSTD have for the same
reason and that MiniAsterinas had missed.

The verifier did not report this bug by itself. It could not, because nothing in the Rust code says that
the call can fail. We found it because the method requires a contract for every OSTD function that the kernel
calls, and writing one forces the question. Once the contract is written, the verifier does the
rest: it rejects the kernel if either part of the fix is removed.

## Panics that are not in the code

Bugs 1, 2 and 6 are of one kind. The kernel hands a value from the program to an OSTD function, the
function feeds it to a privileged instruction, and the processor raises an exception inside the kernel. The
source has no panic, and OSTD's documentation does not mention one.

This was a hole in the design. The [theorem](../overview/theorem.md#fatal-sinks) listed the ways a kernel can
die as calls to certain functions. With that list, a proof could be complete and the kernel could still
die from bug 1. It is an easy hole to fall into: when an AI agent wrote the first version of the
contracts, it gave `FsBase::new` the contract "never panics", which is true of the function and useless for
the kernel.

The theorem now lists a fourth way: *an instruction in OSTD that raises an exception in kernel mode
because of a value that the kernel supplied*. MiniAsterinas uses four functions of this kind:

| OSTD function | Instruction | What the contract requires |
|---|---|---|
| `FsBase::load`, `GsBase::load` | `WRFSBASE`, `WRGSBASE` | a valid address |
| `FpuContext::load` | `XRSTOR` | a clean floating-point image |
| `UserMode::execute` | `IRETQ` | a valid return address |

The requirement is checked where the value is created. For example, `FsBase::new` now demands a valid
address, so a missing check in `clone` is reported in `clone`, not in the scheduler where the exception
would happen.

A kernel with drivers would need more entries, such as writes to model-specific registers. The
[limitations](../discussion/limitations.md) chapter says how one can look for them. We know of no way to be sure
that the list is complete.

## Would the method have found the other bugs?

We put each bug back into the final kernel, one at a time, and ran the tools again.

| Bug | Result |
|---|---|
| 1. thread-local base | Flux rejects the kernel |
| 2. floating-point image | Flux rejects the kernel |
| 3. huge executable | Flux rejects the kernel |
| 4. `/proc/self` at boot | Flux rejects the kernel |
| 5. file table under a spin lock | Flux accepts it; the context analysis reports the two places, and no others |
| 6. return address | Flux rejects the kernel |

This needs both tools, and it needs the longer list of ways to die. With the original list, bugs 1, 2 and 6
would have passed.

One caution: the contracts and the kernel were written by the same people who knew the bugs. The
table shows that the method can express and check these bugs. Only bug 6 shows that it finds new ones, and one bug
is not a statistic.

## Can we trust a result of zero?

"No report" is also what a broken setup prints. During this work the verifier printed "0 functions checked"
once because of an error in a script, and a filter once hid all contracts. We therefore tested the
result itself:

* **Known mistakes are rejected.** Besides the bugs above, we made nine other mistakes one at a time. For
  example, we removed the alignment check of futexes and the bounds check of signal numbers. Flux rejected all of
  them.
* **The contracts do not contradict each other.** From contradictory assumptions one can prove anything.
  We planted 604 calls that can never be allowed, one after every simple `let` in the kernel. Flux rejected 602.
  The other two are inside a function that we had told it not to check.
* **The result can be repeated** from a clean copy that contains only files of this repository.
* **A second reader checked the contracts.** An AI agent that had not written them read all of them. It compared
  the OSTD contracts and about twenty library contracts with the source code, and judged the others from their
  text. It found no contract that hides a panic at a place where this kernel uses it. It did find several that were too loose
  or incomplete in general, which we corrected, and one false assumption, which is the subject of the next section.

## What the proof did not say

At a point when the verifier reported nothing, the second reader pointed at the program loader. Our first fix of
[bug 3](bugs.md) refused programs above 128 MiB, but the loader still allocated memory for the whole file. A file
of 128 MiB can be almost empty and cost the program nothing. We wrote a program that starts forty such files at the
same time. The kernel, with its finished proof, ran out of memory and stopped.

The proof was not wrong. It assumes that memory is abundant, and says so. But the assumption hid a real mistake:
the program decided how much memory the kernel used, and it paid nothing for it. The loader now reads the file in small
pieces, and the kernel survives.

Two lessons follow. An assumption is a place where bugs can hide, so each one deserves a reader who looks for
them. And "memory is abundant" is too generous. A better assumption is that memory suffices for allocations whose
size a program cannot choose for free. Our tools do not check that. We have not looked for every way in which a program can
use up the memory of MiniAsterinas, and we expect that there are others.

## What the result depends on

The full list is `specs/ledger.json` under `prototypes/mini-asterinas/proof/flux/`. In short:

* **The contracts.** There are 399. Of these, 241 hold for a library function wherever it is called,
  76 depend on the types it is used with, 21 on the situation in which it is called, 36 on a property of
  OSTD, 21 on available memory, and 4 on harmless text formatting.
  Each has a citation of the source code that it describes. They were written by reading that code. Only
  the ones for basic operations, such as numbers and slices, are also tested by running the real functions.
* **Six functions of the kernel** that Flux does not check, each with a written reason. Two compare type
  identifiers, for which Flux cannot take a contract. Two pass a callback to OSTD, on which Flux crashes. One is a
  one-line wrapper. The sixth cleans the floating-point image: Flux knows nothing about the bytes of the image, so
  tests have to show that the cleaning is right.
* **The entry point**, a macro of OSTD that contains one assertion about the boot.
* **OSTD itself.** We do not prove OSTD. Its contracts say what it needs from the kernel.
* **The context analysis** cannot follow 212 of the calls in the kernel and OSTD. Nine of them happen while a
  guard is held; we read those by hand. They are calls into OSTD's own scheduler and interrupt code.
* **The general assumptions** of [the theorem](../overview/theorem.md), such as abundant memory and enough stack.

By the terms of the theorem this is a *conditional* result, because kernel functions are on the list. It is
the strongest result in this book, and the first that covers a whole kernel.

## What went well and what did not

**The method scales to a kernel of this size.** The run takes less than a minute, so a
programmer can use it while working. We had expected the solver to be the bottleneck. After a few long functions were
split, it was not.

**Contracts are the real work, and the real risk.** The kernel's own reasons were mostly simple. The hard
question was always what a library function requires. A wrong contract breaks the proof silently, and the
hardware exceptions show how natural a wrong contract can look.

**Flux still has rough edges.** It has no contracts for methods of `dyn Any` or for closures whose type
has no name, it crashes on some callbacks behind `dyn`, and it forgets facts about array elements. Each had a workaround
in the kernel, usually naming a value or splitting a function.

**A proof of panic freedom needs tests next to it.** Two of our first five fixes were bad. The one for bug 2
damaged the program's registers, and the one for bug 3 was incomplete. Neither is something that the verifier can
report: the first is not a panic, and the second is hidden by an assumption.

## What we changed in the design

* The theorem has a fourth kind of [fatal sink](../overview/theorem.md#fatal-sinks): exceptions of
  privileged instructions.
* The [contract rules](../design/contracts.md#ostd) require that the author of an OSTD contract follows the
  function down to its instructions, and asks what values they reject.
* A contradiction test like the one above belongs in continuous integration, next to the
  [seeded mistakes](../design/hardening.md).
