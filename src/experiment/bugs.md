# Finding the Panics

The first version of MiniAsterinas booted, ran programs, and passed its tests. In this phase we looked
for ways to make it panic anyway.

## The methods

**A random tester** issues system calls with random and boundary values from a user program and watches
the console for a panic. It ran 3,000 sequences of up to 500 calls each. A sequence ends early if it kills its own process or
takes more than two seconds.

**Two reviews** were done by two AI agents that did not see each other's results. Both had the same
instructions: read every line and find every input that can panic the kernel. The instructions listed the
usual causes of panics and the rule against sleeping in the wrong place. Two patterns were named explicitly: an allocation whose
size the program chooses, and a destructor that takes a sleeping lock while a spin lock is held. Bugs 3 and 5 below
are of these two kinds. The instructions did not mention processor exceptions.

A reviewer's claim is only a claim. For every reported bug that a program can trigger, we wrote a small C
program and checked that it stops the old kernel and does not stop the fixed one. The
programs are in `prototypes/mini-asterinas/panics/repro/`.

## The bugs

**1. A bad thread-local base from `clone`.** A program can ask `clone` to set the base address of the
thread-local storage of the new thread. The kernel stored the value unchecked. When the thread first runs,
OSTD writes the value to a processor register, and the processor raises an exception if it is not a
valid address. The exception happens inside the kernel, so the kernel dies. `arch_prctl`, which sets the
same register, already had the check. The fix adds it to `clone`.

**2. A corrupt floating-point image from `sigreturn`.** When a signal arrives, the kernel saves the
floating-point registers on the user stack, and `sigreturn` loads them again. In between, the program can
overwrite them. Some values make the load instruction raise an exception, again inside the
kernel. The fix cleans the image before it is loaded.

**3. `execve` of a huge file.** The program loader read the whole file into memory. With `ftruncate` a
program can make a file of any size without using memory, and `execve` then asked for an allocation of,
say, 2<sup>62</sup> bytes. Our first fix refused executables above 128 MiB. That was not
enough, as the [next chapter](proof.md#what-the-proof-did-not-say) tells. The final fix reads the file in small
pieces. The design assumes that memory is abundant, but that does not excuse this bug, because the program chooses the size.

**4. `/proc/self` before the first thread.** `/proc/self` is the directory of the current process. If the
boot command line names the first program through `/proc/self`, the kernel looks for the
current process before there is one, and an `unwrap` fails. The fix returns an error. Only the person who
configures the boot can trigger this bug.

**5. A file table dropped under a spin lock.** On `exit` and `execve` the kernel replaced the file
table while holding the spin lock that protects it. The old table was destroyed at that moment, and so
were the files that nobody else used. Destroying a file takes a lock that may sleep, and
sleeping while holding a spin lock is forbidden: OSTD panics. The fix destroys the old table after the
lock is released. We did not make this happen in a run, because on one processor the inner lock is
practically never busy. We count it because the chain of events is clear from the code.

The [next chapter](proof.md) adds a sixth bug, which was still in the kernel at this point.

## Which method found which

| Bug | Our random tester | Review 1 | Review 2 |
|---|---|---|---|
| 1. thread-local base | | found | found |
| 2. floating-point image | | found | found |
| 3. huge executable | | found | found |
| 4. `/proc/self` at boot | | found | found |
| 5. file table under a spin lock | | missed | found |
| 6. return address (next chapter) | | missed | missed |

The random tester found nothing. This says little about random testing in general, because ours is simple. It
is a program of 176 lines that knows nothing about the structure of arguments. Its list of system calls leaves out `clone`, `vfork` and
`sigreturn`, so bug 1, and bugs 2 and 6 through a changed signal frame, were out of its reach. It also keeps files
small, which hides bug 3. When we put the exact `clone` call of bug 1 into its sequence, it reported the panic at
once. Bug 4 cannot be reached from a running program, and bug 5 needs two threads to collide.

A fair comparison would use a tester that has descriptions of the system calls, such as syzkaller. We have not run one.

The reviews did well. Both found bugs 1 and 2 although nobody had told them to look for processor
exceptions. But only one reported bug 5, and both missed bug 6, which is of the same kind as bugs 1 and 2.
Nothing in a review tells you what it missed.

## A fix that was wrong

The first fix of bug 2 was itself a bug. It restored only the oldest part of the floating-point image, so
the kernel could not panic, but a program lost half of each AVX register whenever a signal arrived.
Both test suites still passed. We noticed it only while writing the assumptions for the
proof, corrected it, and added a test.

The lesson is worth stating because panic freedom invites this mistake: returning early or dropping data
is an easy way to remove a panic. A proof of panic freedom does not say that the kernel does the right
thing. It has to come with tests that do.

## Asterinas

These are not only mistakes of a small kernel. The missing check of bug 1 is in Asterinas as well, with a
fix on a development branch (commit `fbfac8260`). From reading the code, the `sigreturn` of Asterinas also
loads the user's floating-point image without cleaning it. We have not reproduced either on
Asterinas itself.

Bug 6 is in Asterinas too, and it was known there before this experiment. A fix inside OSTD exists on a development
branch (commit `cb61eea7d`), and its message says that the bug reset the machine. The fix is six days older than the
experiment.
