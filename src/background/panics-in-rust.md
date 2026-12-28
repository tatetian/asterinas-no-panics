# Panics in Rust and in Asterinas

## What a panic is

A panic is Rust's mechanism for *fail-stop* behavior:
when an operation cannot produce a meaningful result and the language refuses to continue
with a meaningless one, control is transferred to the panic machinery.

Panics are the reason safe Rust has no undefined behavior for many classic bugs.
An out-of-bounds array access in C corrupts memory; in Rust it panics.
In this precise sense, **Rust converts memory-safety bugs into panics**.
A Rust kernel that has eliminated undefined behavior has not eliminated those bugs;
it has made them fail-stop.
Panic freedom is therefore the natural next property after memory safety:
it removes this way of stopping.

## What a panic does in Asterinas

All panics in a `no_std` program end in the function marked `#[panic_handler]`.
In Asterinas this is `panic_handler` in `kernel/core/src/thread/oops.rs`
(registered through `#[ostd::panic_handler]`).
Its behavior is, in essence:

* if the kernel is configured to **panic on oops** (the default, `PANIC_ON_OOPS = true`),
  print a diagnostic and a stack trace, then power the machine off;
* otherwise, unwind the current thread, count an *oops*, and let other threads continue.
  After 10 000 oopses the next one stops the kernel.

In the kernel as it is built today, only the first outcome can occur. (Even that is not
guaranteed: the handler takes locks to print its report and has no guard against a panic
inside itself, so it can fail to reach the power-off.) Nothing in the
source ever turns `PANIC_ON_OOPS` off. The second outcome also needs the compiler to emit
cleanup code for unwinding, and a normal build has none: the bare-metal target aborts on
panic by default, and OSDK asks for unwinding only when it builds unit tests. (The workspace's `Cargo.toml` does say `panic = "unwind"` for the release profile. That
line has no effect: Cargo passes a flag to the compiler only for `abort`, and without a flag the target's default applies.) A release
image we built confirms it. Its section for unwinding cleanup tables
(`.gcc_except_table`) is empty.

The image does carry the tables that describe stack frames (`.eh_frame` and its index),
because OSDK forces them so that the handler can print a stack trace. Together they take
565 KB, about 12% of the size of the kernel's code. They are read only when a panic
occurs. The second outcome is
described here because the handler is written for it, and because recovery is the usual
alternative to proving that no panic occurs. The next chapter,
[Recover from Panics, or Prevent Them?](recover-or-prevent.md), examines that
alternative with experiments on the kernel.

Neither outcome is what a mission-critical system wants.
The first is a total loss of service.
The second would keep the machine alive but abandon a thread in the middle of whatever it was
doing. Unwinding releases its locks while the data they protect may be half-updated,
counters that are adjusted by hand may be wrong, and the user process loses its system call.
Unwinding preserves *memory* safety, provided the unsafe code in OSTD stays sound when a
panic passes through it; it does not preserve the kernel's *logical* invariants.
This book therefore aims to make the handler unreachable.

## The property

> **Panic freedom.** In every execution of the kernel, for every input from user space, for devices that behave as
> the trust ledger says, and for every thread interleaving, control never reaches a fatal sink.

The [theorem](../overview/theorem.md) gives the exact statement. It has exceptions: a boot that cannot continue, and the two sinks that
the project's assumptions exclude, allocation failure and stack overflow.

A **fatal sink** is one of:

1. the `#[panic_handler]` function, reached through the two functions in `core` that invoke it,
   `core::panicking::panic_fmt` and `core::panicking::panic_nounwind_fmt`;
2. the abort intrinsic (`core::intrinsics::abort_immediate` in the kernel's tool chain; older ones call it `abort`), which the
   standard library uses in a handful of
   places instead of panicking (for example when `Arc::clone` overflows the reference count);
3. OSTD's functions that stop the machine to report a failure. Today that is
   `ostd::panic::abort`, and `ostd::power::poweroff` and `ostd::power::restart` when
   they are called with a failure exit code. A shutdown that user space requested calls
   the same two functions and is not a panic; the
   [theorem](../overview/theorem.md#fatal-sinks) says how the two cases are told apart;
4. a processor exception in kernel mode that is caused by something the kernel asked the processor to do, for example to load
   an address that is not valid into the register for thread-local storage. The source shows an ordinary call. OSTD's exception
   handler then stops the machine.

For the first sink, Rust helps in a way that is worth stating explicitly:

> **Funnel principle.** Rust has hundreds of APIs that can panic, and new ones appear in every
> release. But *every* panic, whatever its origin — an explicit `panic!`, a failed `unwrap`,
> an out-of-bounds index, a division by zero, a `RefCell` double borrow — is compiled to a call
> that ends in the single `panic_impl` language item.
> Finding the places that can panic therefore does not require a list of panicking APIs.
> It requires a call graph that also contains the calls that the source does not show (S5 and S6 below).

For the first sink, we rely on a list of APIs only to be *precise* (to say *when* a function panics),
never to be *complete* (to know *that* it might).
The principle covers only the first sink. An abort compiles to a trap instruction, which one can find in the binary. The OSTD
functions of the third sink and the exceptions of the fourth are lists that people maintain, and a list can be incomplete.

## Where panics come from: a taxonomy of panic sites

MIR, the compiler's mid-level IR, represents a function as a graph of blocks. The last instruction of a block, the one that may
branch or call, is its *terminator*. Safe Rust code can reach a fatal sink through three kinds of terminators: an
`Assert` (S1), a `Call` or `TailCall` (S2–S5; an abort intrinsic is a call in MIR), and a `Drop` (S6).
Two terminators are left out on purpose. `InlineAsm` needs `unsafe`, which kernel crates do not use; it matters in the crates
below them. `UnwindTerminate`
aborts when a panic tries to unwind out of a function that must not unwind. It
needs a panic to have happened first, so a kernel with no panic never reaches it.

This taxonomy says by which *mechanism* a panic is reached. The chapter
[Motivating Examples](motivating-examples.md) adds a second one, which says *why* the developer believes that it is not.

### S1. Compiler-inserted checks (`Assert` terminators)

MIR makes the checks that the language inserts explicit as `Assert` terminators:

| Check | Source construct | Present in release builds? |
|---|---|---|
| `BoundsCheck` | `a[i]` on arrays and slices | **yes** |
| `DivisionByZero`, `RemainderByZero` | `x / y`, `x % y` on integers | **yes** |
| `Overflow(Div)`, `Overflow(Rem)` | `iN::MIN / -1`, `iN::MIN % -1` | **yes** |
| `Overflow(Add/Sub/Mul/Shl/Shr)`, `OverflowNeg` | `+ - * << >>`, unary `-` | no (wraps) — by assumption |
| `ResumedAfterReturn`, `ResumedAfterPanic` | polling a finished `async fn` / coroutine | does not arise: Asterinas uses no `async` Rust |
| `MisalignedPointerDereference`, `NullPointerDereference`, `InvalidEnumConstruction` | raw-pointer and transmute checks | no (debug only; also requires `unsafe`) |

Under the assumptions of this project (release build, safe Rust), S1 reduces to
**bounds checks and division checks**. Coroutine resumption does not arise: Asterinas
does not use `async` Rust, and the design forbids it
([R-NoAsync](../design/hardening.md#the-hardened-rule-set-effects)).

A subtle point about the "release build" assumption deserves emphasis because it is easy to
get wrong.
Arithmetic overflow does not *panic* in release builds, but it does *happen*:
the result wraps around. A proof that a later index is in bounds must therefore not assume
that `a + 1 > a`. The following function passes a naive check and panics in a release kernel
when `a == usize::MAX` and `v` is not empty:

```rust
fn wrap(a: usize, v: &[u8]) -> u8 {
    let i = a + 1;                 // wraps to 0
    if i < v.len() { v[i - 1] }    // 0 - 1 wraps to usize::MAX: out of bounds
    else { 0 }
}
```

A sound verifier for release builds must model wrapping.
We return to this in [The verifier](../design/verifier.md); it is one of the experiments in
the [appendix](../appendix/flux-trial.md).

### S2. Explicit panics

`panic!`, `unreachable!`, `todo!`, `unimplemented!`, `assert!`, `assert_eq!`, `assert_ne!`,
`assert_matches!`. They expand to calls to `core::panicking::{panic, panic_fmt,
assert_failed, ...}`. `debug_assert!` and friends vanish in release builds.

### S3. Standard-library functions with a panicking path

The long tail. A non-exhaustive sample of what kernel code actually uses:

* `Option::{unwrap, expect}`, `Result::{unwrap, expect, unwrap_err, expect_err}`;
* range indexing `v[a..b]`, `v[..n]`, `s[a..b]` on `str` (also panics off a UTF-8 boundary);
  `Index` on `BTreeMap`, `HashMap`, `VecDeque`;
* `copy_from_slice`, `clone_from_slice`, `split_at`, `split_at_mut`, `swap`, `rotate_left`,
  `chunks(0)`, `windows(0)`, `step_by(0)`, `copy_within`;
* `Vec::{remove, insert, swap_remove, drain, split_off}`, `VecDeque` equivalents,
  `String::{insert, remove, truncate}`;
* `RefCell::{borrow, borrow_mut}`;
* arithmetic helpers that panic *even in release*: `ilog2`/`ilog10`/`ilog` (on zero),
  `rem_euclid`/`div_euclid`/`next_multiple_of` (zero divisor), `strict_*`, `isqrt` (negative),
  `clamp` (min > max), and all of `Duration`'s operators (`a - b` panics on underflow);
* `Weak::upgrade` and `Arc::downgrade` when the reference count overflows (while `Arc::clone` aborts);
* `atomic.store(v, Ordering::Acquire)` and other invalid orderings;
* formatting: `format!` and `to_string` panic if a `Display` implementation returns `Err`;
* sorting with a comparison that is not a total order (may panic since Rust 1.81);
* `BTreeMap::range` with a decreasing range; `char::from_digit` with radix > 36; and so on.

By the funnel principle this list never needs to be complete.

### S4. Functions in other crates

OSTD's safe API documents panics in `# Panics` sections
(range checks on `Segment`/`VmReader`/`VmWriter`, the sleep-in-atomic-mode check in
`ostd::task::atomic_mode::might_sleep`, page-table cursor preconditions, and many more).
The same holds for kernel libraries and third-party crates (`smoltcp`, `hashbrown`, `bitvec`, ...).

### S5. Indirect calls

Calls through `dyn Trait`, function pointers, and closures passed as generic parameters.
The callee is not known at the call site; whether the call can panic depends on which
implementation is reached.
`kernel/core/src` mentions `dyn` over 900 times: `dyn Inode`, `dyn FileLike`,
`dyn FileSystem`, `dyn Any`, and so on. Indirect calls are pervasive, not exceptional.

### S6. Implicit calls

Code that is not visible as a call in the source but runs anyway:

* **drop glue** — `Drop::drop` implementations run at scope exits and on assignment. When a `Box<dyn Trait>` or an
  `Arc<dyn Inode>` is dropped, the destructor is also found through a pointer, so the call is implicit and indirect at once.
  In a kernel with so many trait objects this is common.

(The body of an `async` block also runs implicitly, when it is polled. Asterinas does not use `async` Rust, so this case is
forbidden and not verified.)

Rust has more implicit calls than these — operator overloading (`Index::index`,
`Add::add`, `Deref::deref`), `?` (`From::from`), `for` (`Iterator::next`), `Clone::clone`, `PartialEq::eq` — but in MIR those are ordinary `Call`
terminators and fall under S3–S5 according to what they resolve to.
Formatting is different again. `format_args!` stores a pointer to `Display::fmt`, and the library later calls through it. This is an
indirect call (S5), hidden inside the library.
Drop glue is different in kind:
it appears in MIR as a `Drop` terminator, not as a `Call`.
An analysis that looks only at calls silently misses panics in destructors.
We found that the stock version of the tool we build on has exactly this gap
(see [Soundness hardening](../design/hardening.md)).

### What is *not* a panic

* **Memory exhaustion.** Out of scope by assumption (fallible allocation will be addressed
  separately). `alloc::alloc::handle_alloc_error` is tracked as a separate, excluded sink
  so that the assumption is visible rather than silent.
  A neighbouring failure is *not* excluded: `Vec::with_capacity(n)`, `vec![x; n]`, and
  `reserve(n)` panic with "capacity overflow" when `n` elements exceed the largest
  possible allocation, however much memory there is. A length taken from a system call
  argument can trigger this, so explicit size requests remain obligations.
  This obligation rules out only sizes that no machine could hold. A size that is merely larger than the free memory still
  stops the kernel, through the excluded sink. Bounding the sizes that a user program chooses is a separate duty, which the
  theorem does not impose. Our experiment [met this case](../experiment/proof.md#what-the-proof-did-not-say).
* **Stack overflow.** Out of scope by assumption.
* **Non-termination and deadlock.** Liveness properties, not panics.
  We do, however, forbid "fixing" a panic by replacing it with an infinite loop
  (see [Trust and the TCB](../design/trust.md)).
* **Processor exceptions caused by undefined behaviour.** They are excluded by assumption. Exceptions that safe code causes with a bad
  *value* are not excluded. They are the fourth fatal sink, and an earlier version of this chapter overlooked them. The
  [kernel-scale experiment](../experiment/proof.md#panics-that-are-not-in-the-code) found three such bugs.

## How many are there?

The following numbers are for `kernel/core/src` at the commit this design was prototyped on
(767 files, about 141 KLoC, roughly 7 400 functions).
They come from two measurements, described in the appendix: a syntactic count and a count on the optimised kernel binary.
(The verifier's own count at the level of MIR is in [Appendix B](../appendix/flux-trial.md).)

{{#include ../appendix/generated/census-summary.md}}

In short, a third of the functions contain a call to the panic machinery, and three fifths can reach one through direct calls. Only about a
third need no reasoning at all. **The reasons why the sites cannot fire fall into a small number of recurring classes.**
The chapter [Motivating Examples](motivating-examples.md) looks at those classes through real code.
