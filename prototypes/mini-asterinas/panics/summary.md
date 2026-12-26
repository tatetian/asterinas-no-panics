# Phase 2 and 3: panics found and fixed

Generated from `bugs.json` by `summarize.py`. Do not edit by hand.

## Group: `demonstrated` (4)

| id | bug | random | review-1 | review-2 | proof |
|---|---|---|---|---|---|
| `clone-tls-base` | A non-canonical TLS base from clone reaches WRFSBASE and faults in the kernel |  | yes | yes |  |
| `sigreturn-fpu` | A corrupt floating-point image from sigreturn faults XRSTOR in the kernel |  | yes | yes |  |
| `exec-huge-file` | execve of a file with an attacker-chosen size allocates that many bytes |  | yes | yes |  |
| `return-address` | A return address that is not canonical makes IRETQ fault in the kernel |  |  |  | yes |

**clone-tls-base** — clone/clone3 with CLONE_SETTLS store the user's tls word into the child's FsBase with no check. The child's first run loads it with WRFSBASE, which raises a general-protection fault for a non-canonical address. The fault is in kernel mode, where OSTD's trap handler aborts. arch_prctl(SET_FS) already rejects such a value; clone did not.

*Fix:* Reject a TLS base at or above the top of user space in clone_task with EPERM, as arch_prctl does.

*Note:* The random tester did not reach it in 1.5 million calls with its default argument generator; when we planted the exact clone, it caught it at once. In full Asterinas a fix exists on a development branch (commit fbfac8260).

*Repro:* `repro/clone_tls.c`

**sigreturn-fpu** — sigreturn reads the saved FPU area from the user signal frame and loads it with XRSTOR. A user handler can corrupt the XSAVE header or MXCSR, and XRSTOR then raises a general-protection fault in kernel mode, which OSTD's trap handler aborts.

*Fix:* Clean the user image before XRSTOR: clear state components that are not enabled, the reserved half of MXCSR, and the reserved part of the XSAVE header. Then restore all of it.

*Note:* The first fix, in the Phase 2 commit, was panic-free but wrong: it restored only the 512-byte legacy area, so a program lost the upper halves of its AVX registers after any signal. No test in either suite noticed. repro/fpu_kept.c now checks it. From reading the code only, the sigreturn of full Asterinas also loads the user image without cleaning it.

*Repro:* `repro/sigreturn_fpu.c`

**exec-huge-file** — The ELF loader reads the whole file with vec![0; inode.size]. ftruncate sets the size to any value without allocating pages. A size near 2^62 fails the allocator, which aborts the machine; a size above isize::MAX panics with a capacity overflow.

*Fix:* Read the program in pieces of fixed size, so that no allocation depends on the size of the file. Files above 128 MiB are refused with EFBIG.

*Note:* The fix in the Phase 2 commit was incomplete: it only refused files above 128 MiB. Forty programs that execute an empty file of exactly that size at the same time still stopped the kernel (repro/exec_many.c). The proof did not object, because it assumes that memory is abundant. An audit of the contracts found it.

*Repro:* `repro/exec_sparse.c`

**return-address** — OSTD enters user mode with IRETQ, which raises a general-protection fault in kernel mode if the saved user instruction pointer is not a canonical address. The fault comes after SWAPGS, so its handler faults too, and the machine resets without a message. A program can choose the address in three ways that we demonstrated: a signal frame changed before sigreturn, the address of a signal handler, and a system call instruction in the last bytes below 2^47. A fourth way follows from the code: an interrupt that arrives after the last instruction below 2^47, when OSTD itself returns to user mode.

*Fix:* Send SIGSEGV instead of entering user mode when the address is at or above the top of user space, and never map the last page below 2^47, as Linux and OSTD's own MAX_USERSPACE_VADDR prescribe.

*Note:* Both reviews and the random tester missed it, and it was still in the kernel after Phase 2. It was not reported by the verifier: we found it when we wrote the contract of UserMode::execute and asked which argument values its instructions reject. With that contract, the verifier rejects the kernel if either half of the fix is undone.

*Repro:* `repro/return_address.c`

## Group: `argued` (1)

| id | bug | random | review-1 | review-2 | proof |
|---|---|---|---|---|---|
| `exit-drops-file-in-atomic` | Destroying the file table under a spin lock drops files whose destructors take a mutex |  |  | yes |  |

**exit-drops-file-in-atomic** — exit and exec replace process.files, a SpinLock, by assigning through its guard. The old table is dropped while the guard is held, so the last Arc<File> and its FIFO and record-lock state are dropped in atomic mode. Their destructors take sleeping mutexes. A release build skips the atomic-mode check, so an uncontended lock does not sleep; a contended one parks and OSTD's might_sleep aborts.

*Fix:* Take the old table out of the lock, drop the guard, then let the table drop in task context.

*Note:* Not demonstrated on one CPU: the mutexes are never contended long enough to park. Argued from the code and from the rule of OSTD against sleeping in atomic mode. In Phase 3 the context analysis reports exactly the two sites when the fix is undone (proof/sleep/check.py --mutant).

## Group: `boot-input` (1)

| id | bug | random | review-1 | review-2 | proof |
|---|---|---|---|---|---|
| `proc-self-at-boot` | Resolving /proc/self before the first thread runs unwraps the current thread |  | yes | yes |  |

**proc-self-at-boot** — process::current unwraps the current task's Thread data. The boot task and the worker tasks have no Thread. A command line whose init path resolves through /proc/self makes the boot task call current while loading the first program, and the unwrap fails.

*Fix:* proc::lookup returns ENOENT when there is no current thread. In Phase 3 process::current itself became an Option, which removed its unwrap from the whole kernel.

*Repro:* `repro/init_proc_self.c`

## Finding methods

Counts over the 6 bugs (groups demonstrated, argued, boot-input):

| method | bugs found |
|---|---|
| `random` | 0 |
| `review-1` | 4 |
| `review-2` | 5 |
| `proof` | 1 |

4 bugs were found by both reviews; the random tester found 0.
