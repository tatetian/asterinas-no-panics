# A Kernel-Scale Experiment: MiniAsterinas

Everything up to this point is a design and a set of small prototypes, each of which answers one
question in isolation. The obvious larger question is what happens when the whole method is applied to a
whole kernel. Does it find real panics? Does the proof go through? Does the design survive?

To find out we wrote a kernel, looked for its panics by review and by testing, fixed them, and then ran
the method on it. In short:

* Two reviews found **five bugs** that let a program, or in one case the boot command line, stop
  the kernel. Random testing with 1.5 million system calls found none of them.
* The verifier now checks every function of the kernel and reports **no possible panic**. A second
  analysis finds **no place where the kernel may sleep in atomic mode**. Both results depend on
  written assumptions about the libraries and OSTD, which are listed and only partly tested.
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
it larger: the final version has 6,502 lines, which is over the target.

The kernel has processes and threads, `clone`, `fork` and `execve`, signals, futexes, an in-memory
file system with pipes and FIFOs, a small `/proc`, memory mapping with copy-on-write, and timers. It
has no file system on disk and no network stack. It runs on one processor.

| Test suite | Pass | Fail | Skipped by the test |
|---|---:|---:|---:|
| Asterinas regression programs | 64 | 8 | 0 |
| Linux Test Project, system-call tests | 304 | 24 | 3 |

The failures are features that the kernel lacks. The same tests pass in the first version and in the
proved one.

The kernel starts from an archive in memory and needs no disk, so a virtual machine boots in a fraction
of a second and many can run side by side. This is what makes the tests, the random tester and the bug
reproductions cheap.

## How it was done

The kernel was written by an AI agent that was asked for ordinary kernel code. The request did not mention
panics, so that the bugs would be ordinary bugs. The reviews and the proof were done by AI agents too.

* **[Finding the Panics](bugs.md)**: which bugs the kernel had, and which method found which.
* **[Proving It Panic-Free](proof.md)**: what the proof took, what it found, what it does not cover,
  and what it changed in the design.

Everything is in `prototypes/mini-asterinas/` of this repository, pinned to commit `b995536e3` of
Asterinas. [Reproducing the Experiments](../appendix/reproduce.md) has the commands.
