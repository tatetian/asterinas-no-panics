# Boot test of the modified trees

The round-3 proofs changed executable code (+349/−178 lines for the scheduler, +61/−38
for IPC) and the agents classified the changes as behaviour-preserving. Nothing had
tested that. `run.sh` builds a tree in release mode with the kernel's own tool chain and
runs the kernel's regression suite under QEMU/KVM with 4 CPUs.

| Tree | Test cases with a summary | Checks passed (sum of the summaries) | Checks failed | Where the run ends |
|---|---:|---:|---:|---|
| Unmodified kernel (`b995536e3`) | 208 | 1,752 | 0 | in `test_non_canonical_rip_to_sigsegv` |
| Scheduler proof tree | 208 | 1,752 | 0 | same place |
| IPC proof tree | 208 | 1,752 | 0 | same place |

An earlier version of this table said "test programs" and 1,843. The 208 are test cases
(one program has several), and 1,843 counted printed lines, including those of the
unfinished case.

The per-test summaries of the three runs are identical (`*/summaries.txt`).

What this does and does not show.

* All three runs end at the same test, which the unmodified kernel does not get past
  on this machine either (the virtual machine exits there; we did not investigate
  why). So the suite did not run to its end, and the make target reports failure for
  all three, the baseline included.
* The initramfs with the test programs was reused from another checkout of the kernel,
  a few days older than the commit under test.
* Seven of the test programs exercise scheduler system calls (`sched_setattr`,
  `sched_setparam`, priorities, affinity). None exercises System V semaphores. For the
  IPC tree the run shows that the kernel boots and that nothing else broke, and nothing
  about the changed code itself.
* The system-call conformance suite was not run.
* A regression suite shows the absence of the differences it tests for.
