# Recover from Panics, or Prevent Them?

A Rust kernel can respond to the possibility of a panic in two ways.

* **Recover.** Let the panic happen, clean up after it, end the thread or process that
  caused it, and keep the kernel running.
* **Prevent.** Prove that no panic can happen. This is what the rest of this book is
  about.

A third response hides inside the second. Where a fact cannot be proved, the code can be changed to *handle* its
failure: it returns an error instead of panicking. The verifier is then satisfied. But an error returned half-way through
an update leaves the same half-finished state as an unwind, and with less noise. What Reason 1 below says about recovery
holds for such a site as well. This book counts handled sites separately from proved ones
([Trust and the TCB](../design/trust.md)), and what this chapter claims for prevention, it claims for proved sites only.

Recovery and prevention do not exclude each other. But recovery looks far cheaper to build, and
Asterinas has the beginnings of it in its panic handler. So two questions deserve a
direct answer before anything more expensive is proposed:

1. Does recovery make prevention unnecessary?
2. Should Asterinas have a recovery mode at all?

Our answers are no, and not the one it has. This chapter gives the reasons. They rest on
measurements and experiments on the Asterinas kernel, whose details and limits are in
[Appendix J](../appendix/unwinding.md). The chapter also says what the experiments do
not show.

## What recovery means

In Rust, recovery is done by **unwinding**. When a panic occurs, the run-time system
walks back up the call stack. In each function it runs the destructors of the values that
are still alive; this is how a lock guard releases its lock and how memory is freed. It
stops at a **catch point**, and the code there decides what happens next, for example to
end the thread.

For this to work, the compiler must add **cleanup code**: for every call that might
panic while such a value is alive, a path that runs the destructors if the call does
panic. A release build of Asterinas is compiled without it. A panic there goes straight
to the handler, which reports it and powers the machine off
([Panics in Rust and in Asterinas](panics-in-rust.md#what-a-panic-does-in-asterinas)).

Linux is often cited as a kernel that recovers, and it is worth being exact about what
it does. On an "oops", Linux kills the current task and carries on. It does not unwind:
the locks the task held stay held, and what the task was doing stays half done. The
kernel is marked as tainted from then on, an oops in interrupt context stops the
machine, and an administrator can make every oops do so (`panic_on_oops`). Linux treats
carrying on as a best effort that helps availability and debugging. It does not claim
that the kernel is sound afterwards.

The recovery path in the Asterinas source is switched off, and we found no test of it,
so its present state says little. To judge the idea and not the draft, we did two
things. We built the kernel with unwinding and measured it. And we wrote an *improved*
recovery: a panic in a system call kills the whole process through the normal exit path,
and a panic in the timer handler is caught where that handler is called. Then we made
panics happen in nine situations and compared the recovery as written with the improved
one.

Two limits of this experiment should be kept in mind throughout.

* The improved recovery is *catch and continue*, done properly at the process level. It
  has no notion of which places are safe to recover at, and no code that undoes
  half-finished work. A design that had both would do better in some of the situations
  below. We come back to this.
* The nine situations are constructed. We chose them to exercise different mechanisms,
  and we inserted the panics ourselves; none is a panic that the kernel is known to
  have. Their count says nothing about how often each outcome would occur in practice.

## Reason 1: unwinding returns control, not state

Unwinding undoes the *stack*. It does not undo what the code had already done to shared
data before it panicked.

A kernel function that updates shared data usually does so in several steps under a
lock. If it panics between two steps, unwinding releases the lock. That is exactly the
wrong thing: the data is half updated, and now every other thread can reach it. OSTD's
locks keep no record that their holder panicked, so later users cannot tell. Nor does
anything check at the catch point what the interrupted code may have left behind: Rust's
standard library has a marker for this (`UnwindSafe`), which is only advisory, and the
catch function that OSTD uses does not ask for it.

Two experiments show the effect.

*A rename.* Moving a file to another directory removes it from the first directory and
then adds it to the second. We made a panic happen between the two steps. With the
improved recovery, the calling process was killed cleanly and the kernel carried on.
Afterwards the file was in neither directory listing, yet a lookup by its old name still
found it, because an older answer was cached. The kernel logged the panic. Nothing
flagged the directory.

*A loop.* When a timer interrupt arrives, the kernel takes all timers that have expired
off its list and then runs them one after another. We made the first of three panic.
With the improved recovery the panic was caught and the kernel carried on. None of the
three sleeping processes had woken up when the test looked, more than a second after
their deadline: the first because its timer panicked, the other two because the loop
never reached them, and their timers were no longer on any list. They slept on until we
killed them.

There are general techniques against this. A lock can be *poisoned*: it remembers that its holder panicked, and the
next user is told. Rust's standard library does this, and it is cheap. It would catch the rename, where both
directories are locked when the panic strikes. It would not catch the timer loop, whose lock was already released. We
did not build it. A kernel can also discard all state of a component that failed and start it again, as the
research systems RedLeaf and Theseus and the embedded kernel Hubris do. This needs isolation between components. A framekernel isolates OSTD from the rest,
but nothing inside the rest from anything else, so there is no boundary at which to discard. Or it can record every write
and undo it, which costs time on every write.

Without one of these, each place has to be repaired by itself. For our two examples this is possible. A catch point around each timer saves two of the three sleepers;
we tried it. A rename can be written so that a panic leaves the old state in place. But
consider what a complete repair involves. Every loop of this kind has to be found and
its body wrapped. Every update in several steps has to be rewritten so that it can be
abandoned half-way. Whoever does this has no tool that says when the list is complete,
and the code it produces runs only when the kernel is in a state its authors believed
impossible. This is a site-by-site examination of the kernel, like the one a proof of
panic freedom needs. A proof ends with the panic gone. The repair ends with its damage
limited, as far as somebody thought of it.

The two ways of failing also differ in kind. A kernel that stops fails in a way that is
visible at once and that redundancy can be built around. A kernel that carries on with a
damaged directory leaves one line in a log, and whatever notices the damage later will
not know where it came from. (Stopping is not free of problems of its own. It does not
make the data on a disk consistent, and the kernel's stop path is not hardened: the
handler takes locks to print its report and has no protection against a panic inside
itself. That is a separate piece of work.)

## Reason 2: some panics cannot be recovered

**A panic that escapes a destructor during unwinding ends the kernel.** Rust does not
let a second panic propagate while the first is being unwound. If a destructor lets one
out, code emitted by the compiler terminates the program. We confirmed this in the
kernel under every recovery design: the machine powers off. The kernel cannot switch
this off. It can only make sure that no destructor lets a panic out. Either the destructor cannot panic, or it catches its own
panic and gives up its work, which leaks what it was about to release. In the unwinding kernel there are 6,784 places where the compiler
could not exclude that a destructor panics during cleanup, and had to add a call that stops the kernel. A survey of the source found
111 hand-written destructors in the kernel and OSTD, 44 of which contain an operation
that could panic. That is a list of places to examine, not a measure of risk: we did
not determine which of them can fail, and many cannot in a correct kernel.

**OSTD stops the kernel on purpose in places where unwinding would be unsound.** While
it splits a page-table entry, and while it takes a value out of RCU protection, OSTD
holds a guard whose destructor aborts. Unwinding through these operations would free
memory twice or too early, so the authors chose to stop. A catch point further out
cannot overrule that.

**Some code cannot be unwound through.** The function that handles interrupts and faults
taken while kernel code runs is of a kind that forbids unwinding, and so is the entry
point of every thread. For interrupts this is more than a matter of declaration. The interrupted code stopped at an arbitrary instruction,
and the compiler prepares cleanup only at calls. A panic in a handler can be caught at the handler, but it cannot unwind the
code that was interrupted. A panic that reaches such a boundary ends the kernel, unless a
catch point has been placed by hand in between. Boot code runs before any catch point
exists. Unwinding out of the memory allocator is worse: Rust declares it undefined
behaviour, and nothing in OSTD prevents it. With the recovery as written, a panic in the
timer handler stopped a kernel thread in one of our situations and powered the machine
off in another; the two differ in what else the machine was doing.

**Not all state is held by destructors.** OSTD counts how deeply the CPU is nested in
interrupt handling, and it acknowledges an interrupt to the hardware after the handlers
have run. Both are done by ordinary statements after the call, which an unwind skips. A
recovery design has to restore such state by hand at each catch point. Commands already
sent to a device cannot be taken back at all.

**The recovery path has needs of its own.** As implemented, it allocates memory for the
panic message and for the object it throws, it needs a current thread, and it reads
tables from the kernel image. A different implementation could set memory aside in
advance. None can recover a panic in early boot. A failed allocation is different. OSTD stops the kernel directly, and this is a
choice: the language allows the handler for failed allocations to panic, so an unwinding kernel could turn
a failed allocation into the death of one process.

These are limits and obligations. They do not show that recovery is useless. They show
that "the kernel recovers from panics" can only ever mean "from some panics".

## Reason 3: recovery contains a failure; it does not avoid one

Take the cases where the improved recovery worked as intended. In four of our nine
situations a panic in a system call killed the calling process cleanly, and everything
that waited for it was told. In two more, a panic in the timer handler was caught and
the test program saw no effect.

Killing one process is much better than stopping the machine when the process is one
the system can do without, and the rest of the system is intact. That is the real value
of recovery, and it is why Linux carries on after an oops.

It is still a failure. A process made a valid request and the kernel killed it. In the
settings this work is aimed at, that process may be the program that steers the vehicle
or controls the arm. A supervisor can start it again, with its state lost and its
deadline missed. And the kernel cannot tell from the inside whether a panic was of the
harmless kind, as the rename shows: there the process was also killed cleanly.

Proof is the only one of the responses that removes the failure. Panic freedom does not
by itself make every request succeed: a request can still return an error, and this
book says nothing about deadlocks. It removes this one way of failing.

## Reason 4: an unwinding build costs size, stack and, in our test, time

The cleanup code has to be present whether or not a panic ever happens. We compared the
kernel built with unwinding against the same kernel without it, both with 16-page kernel
stacks:

| | Without unwinding | With unwinding |
|---|--:|--:|
| Time for `getppid`, a system call that does almost nothing | 68.1 ns | 72.6 to 73.3 ns (+6.5% to +7.6%) |
| Kernel image as loaded into memory | 6.23 MB | 7.48 MB (+20%) |
| Stack reserved by the function that unpacks the initramfs | 10.8 KB | 54.1 KB |
| Smallest kernel stack with which we saw the kernel boot | 4 pages | 16 pages (not 14; 15 not tried) |

Read these numbers as what a few kernel images did on one machine, in one benchmark.
The time for `getppid` comes from two pairs of builds. It needs that care, because the
same sources built in two different directories already differ by about 1 ns on this
benchmark. The cost of unwinding, 4.5 to 5.2 ns, is several times that. We did not find
out which instructions it comes from. The code of `getppid` itself is the same in both images. The loop around it, which contains
the catch point, is not. We also have too few builds to give the numbers an error bar, and we did not measure longer system calls or
applications.

*Is a kernel that is 20% larger a problem?* The 1.25 MB by themselves are not. More
telling is what they are: code and tables for the case of a panic. The unwinding kernel
has 6,140 places where cleanup code passes a panic on to the calling function, and the
other kernel has none. The destructors that this code calls also run when no panic
occurs. What only a panic exercises is their running at that point and in that state,
half-way through an operation. A test in which nothing panics does not cover that.

*Why does the stack grow?* In one function the stack reservation grew by a factor of
five, which is why the kernel no longer boots with the stack size that release builds
use. We did not find out why the compiler does this. That one function can be rewritten.
What remains is that stack use depends on what the optimiser does with cleanup code, in
a kernel whose stacks are small and fixed. (That the kernel boots with 16 pages does
not mean 16 pages are enough: unwinding itself needs stack, at the moment when the
stack is deepest.)

A proved site costs nothing when the kernel runs. We did not measure what the code changes made for the proofs cost.

## What about recovering only where it is safe?

This is the strongest objection, and the experiment does not answer it. Recovery need
not succeed everywhere. A kernel could stop by default and recover only inside regions
that have been designed for it: system calls known to touch no shared state before they
can panic, work items that are independent of each other, updates written so that they
can be abandoned. Such a kernel would do better than our improved recovery in the rename
and the timer situations. It would be most useful in the years before the proofs cover
the whole kernel, for keeping a critical service alive when a less important one hits a
panic.

We did not build it, so what follows is a judgement, not a result.

* *Deciding where recovery is safe is the hard part.* It requires knowing, for each
  place that can panic inside a region, what has been changed by then. That is reasoning
  about executions the authors believed could not happen. It is the kind of reasoning
  the proofs do, without a tool to check it.
* *Fewer catch points do not make the image smaller.* With the
  Rust compiler as it is, a kernel image is built to abort or to unwind as a whole, so the
  cleanup code is there in any case. For the time, we cannot say whether it is due to the build or to the catch points, because our unwinding
  kernel has both. A kernel structured
  into separately built parts could do better; Asterinas is not structured that way.
* *Its value shrinks as the proofs advance, but does not reach zero.* Every panic that is proved impossible is
  one that recovery no longer needs to handle. What remains in the end is everything that the theorem
  assumes: enough memory, enough stack, a correct trust ledger, a sound verifier, correct hardware. Running out of memory is the
  most likely of these, and a user program can cause it. Some of these failures are local and some
  are not, and telling them apart from inside the kernel is hard.

So we do not plan for it. We also do not claim that it could not be worth having, for a
system with other priorities or during the transition.

## What follows for Asterinas

1. **Prevention remains necessary.** Recovery does not replace it. Unwinding does not
   repair a half-finished update, some panics cannot be recovered, and a recovered
   panic is still a failed request.
2. **The present recovery mode should be removed.** This follows from its state, not
   from the argument about recovery in general. It is switched off in the source.
   Built with unwinding, which it needs, the kernel does not boot with its release stack size; a thread that
   panics in a system call is left neither running nor exited, which blocks whoever
   waits for it; and a panic in the wrong place powers the machine off all the same.
   Code that is not run, and is wrong when run, is a liability, and its presence
   suggests a safety net that does not exist.
3. **If recovery is ever wanted, it should be designed, not grown from that code.** It
   would need defined regions, a rule for what happens to interrupted work, an audit of
   OSTD's unsafe code under unwinding, and a budget for the costs above. Nothing in
   this book depends on it, and nothing here rules it out.
4. **Unwinding stays for unit tests.** The kernel's test runner catches the panic of a
   failing test in order to run the next one. That is a different use, in a different
   build. The difference has a price: unit tests run code that was compiled differently from the code that ships, with other
   stack sizes and other inlining.
5. **How the kernel stops remains a design question.** The handler can still be reached when an assumption fails. The stop path
   should be hardened whatever the proofs achieve.

For comparison: in today's kernel all nine situations end with the machine powered off. The improved recovery did better in six, equally
in one, and in two it traded the stop for damage that nobody is told about. Our recommendation prefers the stop.

Until the proofs make the panic handler unreachable, the kernel then has one behaviour
on panic: report and stop.
