# A Kernel-Scale Experiment: MiniAsterinas

Everything up to this point is a design and a set of small prototypes, each of which answers one
question in isolation. The obvious larger question is what happens when the core of the method, that is, the verifier,
the contracts and the context analysis, is applied to a whole kernel. Does it find real panics? Does the proof go
through? Does the design survive?

To find out we wrote a kernel, looked for its panics by review and by testing, fixed them, and then ran
the method on it. In short:

* Two reviews found **five bugs**. With three of them a program can stop the kernel, and with one the boot
  command line can. We ran all four. The fifth is argued from the code. A simple random tester with up to
  1.5 million system calls found none of them.
* We tried to prove the kernel panic-free **three times**. The first attempt reached "no report" by changing what
  the kernel does: all 23 `unwrap`s and `expect`s were replaced by other code, and none was proved. We call this
  evading the verifier, and threw the result away.
* The second attempt changed the kernel only for reasons of its own and listed what the verifier could not prove:
  **52 lines**, each with a cause. The third attempt took that list as a to-do list for the method. With 26 more
  contracts and changes to the verifier, it closed all 52. Then a planted mistake showed that one contract asked for too little.
  With that repaired, **two lines stay open**, both for one rule about the memory map. Every other line of the kernel,
  except two small helpers and the entry point, is proved not to panic, under written assumptions about the libraries and OSTD.
  A second analysis finds no place where the kernel may sleep in atomic mode.
* A reviewer attacked the verifier that we had changed, three times, and found **34 kinds of programs that panic and were accepted**:
  11, then 14, then 9. About half of the holes were ours; the others had been in Flux all along. We repaired them.
  The result for the kernel was the same each time, and no line of the kernel had to change. We cannot say that no hole is left.
  The [account](proof.md#the-verifier-was-wrong-too) is the part of this experiment that we would least like a reader to skip.
* Not everything was proved as written. Facts about what a map or a queue holds a few statements later are still
  outside the method. In eight places we rewrote the code so that such a fact is not needed, and
  [say which](proof.md#changes-to-the-code-and-why-each-is-there).
* The work on the proof found a **sixth bug** that both reviews and the tester had missed.
* With the proof complete, a program could still **exhaust the memory** of the kernel, because one of our fixes
  was incomplete. The proof assumes that memory is abundant, so it did not object. A critical reading of the
  assumptions found the mistake.
* Three of the six bugs are not Rust panics at all. The processor raises an exception in the
  kernel because it was given a bad value. The design did not account for these, and
  [the theorem](../overview/theorem.md#fatal-sinks) had to be changed.

## Why a new kernel

The obvious target is Asterinas itself, but it is large, and proving all of it is a long project with
any method. We wanted a result that covers a complete kernel, from the entry point to the last system
call, and that a reader can rerun in an afternoon.

**MiniAsterinas** is a much smaller rewrite of Asterinas. It is written in safe Rust on
[OSTD](https://asterinas.github.io/book/), the same foundation as Asterinas, and it runs unmodified
Linux programs.

## What it is

The target was at least 60 Linux system calls in at most 6,000 lines of code. The first version had
5,949 lines of Rust without blank lines and comments, and 151 system calls. The fixes and the proof made
it larger: the final version has 6,979 lines, which is over the target. Most of the growth since the fixes
is mechanical: one function per system call, and a line in each that names its arguments.

The kernel has processes and threads, `clone`, `fork` and `execve`, signals, futexes, an in-memory
file system with pipes and FIFOs, a small `/proc`, memory mapping with copy-on-write, and timers. It
has no file system on disk and no network stack. It runs on one processor.

| Test suite | Pass | Fail | Skipped by the test |
|---|---:|---:|---:|
| Asterinas regression programs | 64 | 8 | 0 |
| Linux Test Project, system-call tests | 304 | 24 | 3 |

The failures are features that the kernel lacks. The same tests pass in the first version and in the
proved one. That is how we know that the proof did not change what the kernel does, as far as tests can tell.

The kernel starts from an archive in memory and needs no disk, so a virtual machine boots in a fraction
of a second and many can run side by side. This is what makes the tests, the random tester and the bug
reproductions cheap.

## How it was done

The kernel was written by an AI agent that was asked for ordinary kernel code. The request did not mention
panics, so that the bugs would be ordinary bugs. The reviews and the proof were done by AI agents too. The requests are
in `prototypes/mini-asterinas/briefs/`, except the one to the second reader of the contracts, which was not kept as a file.
The first request for the proof is the one that asked for "no report" and got an [evading proof](proof.md#three-attempts). We keep it as a warning.

## What it does not show

* **It is one kernel, and a friendly one.** It is new code, written in one style, with no drivers, no file system on
  disk and no network stack. Nobody else depends on its code, so every rewrite that the proof suggested could be made.
  A kernel with users cannot rename the arguments of 81 system call handlers in an afternoon.
* **It has one processor.** The part of the design that deals with concurrency was not exercised.
* **AI agents did everything.** They wrote the kernel, reviewed it, wrote the contracts, changed the verifier, made the proof and attacked it. Agents
  of the same family tend to overlook the same things. The two reviews did not see each other's results, but they are not
  independent in the way that two people are.
* **Six bugs are not a statistic.** One of them was not made to happen, and the hazard behind another was already known
  from Asterinas. The table of [who found what](bugs.md#which-method-found-which) is an anecdote, not a measurement.
* **The verifier is our own.** The result of the third attempt needs a version of Flux with about forty changes of ours.
  Its authors have not reviewed them. Three reviews of ours found holes each time, and the last repairs are not reviewed.
* **Several parts of the design were not used**: most of ghost context, the check
  that the verified program is the compiled one, and the audit of the binary.
  [The next chapter but one](proof.md#which-parts-of-the-design-were-used) has the list.
* **The effort was not measured.**

## The next two chapters

* **[Finding the Panics](bugs.md)**: which bugs the kernel had, and which method found which.
* **[Proving It Panic-Free](proof.md)**: what the proof took, what it found, what it does not cover,
  and what it changed in the design.

Everything is in `prototypes/mini-asterinas/` of this repository, pinned to commit `b995536e3` of
Asterinas. [Reproducing the Experiments](../appendix/reproduce.md) has the commands.
