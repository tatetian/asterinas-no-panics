# A Walk-Through

This chapter follows one small piece of the core kernel through the whole process:
discovery, triage, annotation, verification, the gate, and what happens later when someone
changes the code. The example is real — signal numbers and the per-process table of signal
dispositions — and the annotations shown are the ones the prototype applied in place
([Appendix D](../appendix/verified-modules.md)).

The chapter describes the process as designed. The prototype got through part of it:
the three array-index obligations were discharged as shown, the module as a whole was not
finished, and the gate does not exist yet as a program. Each step says which is which.

## The code

```rust
// kernel/core/src/process/signal/sig_num.rs
pub(crate) struct SigNum {
    sig_num: u8,
}

impl TryFrom<u8> for SigNum {
    type Error = Error;
    fn try_from(sig_num: u8) -> Result<Self> {
        if !(MIN_STD_SIG_NUM..=MAX_RT_SIG_NUM).contains(&sig_num) {     // 1..=64
            return Err(errno!(EINVAL, "invalid signal number"));
        }
        Ok(SigNum { sig_num })
    }
}

impl SigNum {
    /// Caller must ensure the sig_num is valid. ...
    pub(crate) const fn from_u8(sig_num: u8) -> Self {
        if sig_num > MAX_RT_SIG_NUM || sig_num < MIN_STD_SIG_NUM {
            panic!("invalid signal number")
        }
        SigNum { sig_num }
    }
    pub(crate) const fn as_u8(&self) -> u8 { self.sig_num }
}
```

```rust
// kernel/core/src/process/signal/sig_disposition.rs
pub(crate) struct SigDispositions {
    map: [SigAction; COUNT_ALL_SIGS],                                   // 64 entries
}

impl SigDispositions {
    pub(crate) fn get(&self, num: SigNum) -> SigAction {
        let idx = Self::num_to_idx(num);
        self.map[idx]
    }
    pub(crate) fn set(&mut self, num: SigNum, sa: SigAction) -> Result<SigAction> {
        check_sigaction(&sa)?;
        let idx = Self::num_to_idx(num);
        Ok(core::mem::replace(&mut self.map[idx], sa))
    }
    pub(crate) fn set_default(&mut self, num: SigNum) {
        let idx = Self::num_to_idx(num);
        self.map[idx] = SigAction::Dfl;
    }
    fn num_to_idx(num: SigNum) -> usize {
        (num.as_u8() - MIN_STD_SIG_NUM) as usize
    }
}
```

A kernel developer reads this and sees no problem: a `SigNum` is between 1 and 64, so the
index is between 0 and 63. That sentence is the proof. The rest of this chapter is about
getting a machine to check it.

## Step 1 — Discovery

The verifier is run on the crate in no-panic mode. For these files, the obligation ledger
lists, among others:

| Site | [Kind of site](../background/panics-in-rust.md#where-panics-come-from-a-taxonomy-of-panic-sites) | Unproved condition |
|---|---|---|
| `SigDispositions::get`, `self.map[idx]` | S1 bounds check | `idx < 64` |
| `SigDispositions::set`, `self.map[idx]` | S1 bounds check | `idx < 64` |
| `SigDispositions::set_default`, `self.map[idx]` | S1 bounds check | `idx < 64` |
| `SigNum::from_u8`, `panic!(..)` | S2 explicit panic | branch reachable |

There is a subtlety that a human reader skips and the verifier does not:
`num.as_u8() - MIN_STD_SIG_NUM` is a `u8` subtraction, and in a release build it *wraps*.
If a `SigNum` could be 0, the index would be 255. The verifier, in lazy overflow mode,
treats the result of a possibly-wrapping subtraction as unknown, so the fact that the
number is at least 1 is needed twice: for the subtraction and for the bound.

## Step 2 — Triage

The triage agent groups obligations by root cause.

* The three bounds checks have the same cause: nothing tells the verifier what values a
  `SigNum` can hold. The fact lives in the **type** — class J4. Technique: a field
  refinement. One annotation will discharge all three, and every other use of a `SigNum`
  as an index anywhere in the kernel.
* The `panic!` in `from_u8` documents an obligation of the **caller** — class J2.
  Technique: a precondition; the callers are constants (`SigNum::from_u8(9)`), so they will
  satisfy it trivially.

## Step 3 — Annotation

```rust
#[flux::refined_by(n: int)]
#[flux::invariant(1 <= n && n <= MAX_RT_SIG_NUM)]
pub(crate) struct SigNum {
    #[flux::field(u8[n])]
    sig_num: u8,
}

impl SigNum {
    #[flux::sig(fn(n: u8{1 <= n && n <= MAX_RT_SIG_NUM}) -> SigNum[n])]
    pub(crate) const fn from_u8(sig_num: u8) -> Self { /* unchanged */ }

    #[flux::sig(fn(&SigNum[@n]) -> u8[n])]
    pub(crate) const fn as_u8(&self) -> u8 { self.sig_num }
}

impl SigDispositions {
    #[flux::sig(fn(SigNum[@n]) -> usize[n - 1])]
    fn num_to_idx(num: SigNum) -> usize { /* unchanged */ }
}
```

Read aloud: *a `SigNum` carries a number `n` between 1 and 64; `as_u8` returns exactly
`n`; `from_u8` may only be called with such a number; `num_to_idx` returns exactly `n - 1`.*

Six lines. In the source they are wrapped in `cfg_attr(flux, ..)`, so the ordinary compiler
never sees them. (The prototype wrote the number 64 where this listing names the constant. Step 8 shows why the name is better.)

## Step 4 — Verification

The verifier is run again. What it now checks, function by function:

* **`num_to_idx`**: `num.as_u8()` is `n` with `1 <= n`; so `n - 1` does not wrap and the
  result is `n - 1`. ✔
* **`get`, `set`, `set_default`**: `idx = n - 1` with `n <= 64`, the array has 64 elements. ✔
  The three bounds obligations move to `proved`.
* **`from_u8`**: under the precondition, the `if` condition is false; the `panic!` is on an
  infeasible path. ✔
* **`TryFrom::try_from`**: the constructor `SigNum { sig_num }` must *establish* the
  invariant. ✘ — the verifier cannot see that `sig_num` is in range after the check,
  because the check is written with `RangeInclusive::contains`, a library function without
  a contract.

This last failure is typical. The proof is not wrong; a library fact is missing.
There are two ways forward: add the contract for `contains` to the contract library
(done once, it benefits every range check in the kernel, but it is one more trusted statement about a library function), or write the check as
two comparisons (the prototype's choice, a one-line refactoring).
Either way the constructor then verifies.

Two things have happened that no test could show:

1. **Every** way of creating a `SigNum` has been checked to respect the range — including
   any constructor someone adds next year. (This holds under the side conditions C5 of the [theorem](theorem.md#statement).)
2. **Every** use of a `SigNum` may rely on the range. The file that defines the
   disposition table did not need to know how signal numbers are validated.

## Step 5 — The ripple

Making a fact explicit creates obligations elsewhere. `from_u8` now has a precondition,
and it has six call sites. They illustrate four different outcomes.

**Constants.** `pub const SIGKILL: SigNum = SigNum::from_u8(9);` and its siblings.
The precondition is checked at each; they pass with no annotation.

**The atomic variant.** The same file defines `AtomicSigNum`, an `AtomicU8` holding a
signal number or 0 for "none", shared between threads. Its `as_sig_num` method calls
`from_u8` on the loaded value. The verifier asks: why is the loaded value in range?
The answer is an invariant on the *content* of the atomic:

```rust
pub(crate) struct AtomicSigNum(#[flux::field(AtomicU8[0, 64])] AtomicU8);
```

Every `store` must now supply a value in `0..=64`, and every `load` may assume one.
No reasoning about threads is involved: the invariant holds at every instant because every
write preserves it ([Concurrency](../design/concurrency.md)).
This step is not free of trust: `AtomicU8` is a library type, and "an atomic whose stores
are all in a range yields loads in that range" is a contract on its `new`, `load`, and
`store` that the prototype had to *declare*. It is a small, plausible model — and an
entry in the trust ledger, valid only as long as every other way of writing the atomic
(`swap`, `fetch_add`, …) is either specified likewise or unused, and as long as no
generic function is allowed to put a value of its own making into the cell. The
[hardening rules](../design/hardening.md#rules-for-the-refinement-layer) for models
and for parametricity make both conditions checkable; the prototype relied on them
without checking them. The kernel uses `AtomicU8` in 15 files, with several other ways of writing it, so a complete model needs a dozen
contracts and not three. A type of the kernel's own around the atomic would keep the model small. (`AtomicU8[0, 64]` is this book's shorthand; the prototype
writes the two bounds as indices of a specification type.)

**Loops over the table.** Two functions build signal numbers from array positions:

```rust
self.map.iter().enumerate().map(|(idx, sig_action)| {
    let sig_num = MIN_STD_SIG_NUM + idx as u8;
    (SigNum::from_u8(sig_num), *sig_action)
})
```

They are correct — `idx` is below 64 — but proving it needs the contract that `enumerate`
yields indices below the length, flowing through a closure. In the prototype these
obligations stayed **open**: the library contract was missing, and the tool also failed on
the return type of one of the functions. The proof idea is trivial; library and tool
support are what remain. In the ledger they are open obligations with a known cause.

**A caller with a promise in a comment.** `RawSignal` wraps a `siginfo_t`, and its
`num()` method calls `SigNum::from_u8(self.info.si_signo as u8)`. The constructor's
documentation says: *"The caller must ensure that the `info.si_signo` is a valid signal
number."* The new precondition turns this comment into something checkable — a field
invariant on `RawSignal`, to be established at its four construction sites. One of them
(`pidfd_send_signal`) receives a `siginfo_t` read from user memory, and — as inspection
shows — compares its `si_signo` against an already validated signal number first.
With the invariant in place that comparison becomes load-bearing: remove it, and the
verifier objects. (The prototype did not reach these sites; they lie outside the three
files it was scoped to.)

So six annotation lines on one type and one on its atomic variant produced: three proofs, one small trusted model, two
open obligations waiting for a library contract, and one new obligation in another file
that documents — and will check — a promise previously made in prose.
This is typical, and it is why the ledger counts obligations rather than files.

## Step 6 — Is the proof meaningful?

A proof that would also accept broken code is worthless. The gate applies **seeded bugs**:

| Mutation | What should happen | Result in the prototype |
|---|---|---|
| `try_from` accepts 65 | constructing `SigNum` violates the invariant | new diagnostic at the constructor |
| `num_to_idx` returns `num` instead of `num - 1` | postcondition fails; index 64 possible | new diagnostic at `num_to_idx` |
| `AtomicSigNum::clear` stores 65 | atomic invariant violated | new diagnostic at the `store` |

Each mutant produces a new diagnostic at the changed line.
(Because the module was not yet free of other diagnostics, these are *differential*
detections; the stronger form — a clean module that turns red — was demonstrated on the
`jhash` crate.)

## Step 7 — The gate

The change consists of annotations, one refactored line, and one library model.
The gate, as designed, checks:

* **Verifier**: no new open obligations in the crate; three moved to `proved`; the ripple
  obligations of Step 5 are recorded as `open`, so the change is accepted only under a
  ratchet that allows *known* open obligations to remain while forbidding new unknown ones
  ([Rollout](../design/rollout.md)).
* **Trust ledger**: one new group of entries, the range-refined model of `AtomicU8`. New trust needs
  an owner's approval; this is the part of the change a human looks at.
* **Annotations change nothing**: the change adds only attributes of the allowed forms. Erasing them gives back the old source. Every
  function body has the same MIR with and without the verifier's flag (condition C4 of the theorem). And the built image is identical. Only the last
  of these was run. Without the others, an item behind the verifier's flag could make the verifier check a different constant from the one that the kernel
  uses ([Hardening](../design/hardening.md#refinement-layer-probes)). For the last check, with the one-line refactoring split off, the annotation-only
  commit was built and compared with the original kernel image: the 4.6 MB of machine code
  are identical byte for byte, and the only difference in the loaded image is three line
  numbers inside panic messages, shifted by the inserted lines
  ([details](../design/agents.md#gate)).
* **The refactored line** (`contains` → two comparisons) goes to ordinary code review.
* **Seeded bugs**: rejected, as above.

No human needed to read a proof. A human reads the six annotation lines, which say in a
checkable form what the doc comment on `from_u8` already tried to say, and the three-line
model of the atomic.

## Step 8 — Later

Months later a developer adds a third class of signals and changes `MAX_RT_SIG_NUM` to 96
without resizing the table. A `SigNum` may now be 96, and the CI reports an error at each use of the table, the first one here:

```text
error[E0999]: assertion might fail: possible out-of-bounds access
  --> kernel/core/src/process/signal/sig_disposition.rs:30:9
   |
30 |         self.map[idx]
   |         ^^^^^^^^^^^^^
```

We ran this change on a cut-down copy of the code (`prototypes/patterns/flux/walkthrough/`). It also shows why the annotation should name the
constant. If the annotation says 64, the error appears in `try_from`, which now lets 65 through. That is a correct error at a less
helpful place.

Before Stoic this was a kernel panic on the first `sigaction(70, ..)` from user space —
if a test happened to cover it. Now it is a failed check on the pull request, in the
developer's terms, at the line that matters.

## What the example does not show

`SigNum` is the easy case: a value fact with an obvious home.
The same process applies when the fact is about a lock-protected table, where the
annotation goes on the type inside the lock; about context, where nothing is annotated
and an effect is inferred; or about an erased type, where the remedy is an index on a
handle or a typed refactoring. Those cases, with real code, are the subject of
[Motivating Examples](../background/motivating-examples.md) and
[the Catalog](../design/catalog.md).
