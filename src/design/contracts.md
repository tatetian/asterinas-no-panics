# The Contract Library

Kernel functions spend most of their time calling code the kernel does not own:
`core` and `alloc` (which are compiled into the image by `build-std`), OSTD, and a few dozen
third-party crates. In a modular proof, every such call is checked against a *contract*.
When we first ran Flux on kernel crates without any contracts for the bare-metal target,
the large majority of reported errors were not about kernel logic at all;
they were calls to `Deref::deref`, `Option::unwrap`, `Vec::push`, and OSTD functions for
which the verifier knew nothing.

The contract library is the component that fixes this.
It is the largest one-off investment in the design and the part most reusable by other
Rust projects.

## Anatomy of a contract

A contract has up to three parts.

```rust
#[extern_spec]
impl<T> [T] {
    #[no_panic_if(mid <= len)]                                   // (1) panic effect
    #[spec(fn(&[T][@len], mid: usize{mid <= len})                // (2) precondition
           -> (&[T][mid], &[T][len - mid]))]                     // (3) postcondition
    fn split_at(&self, mid: usize) -> (&[T], &[T]);
}
```

1. **The panic effect** says when the function can panic:
   never (`no_panic`), not if a condition on the arguments holds (`no_panic_if(φ)`),
   or not if its function-typed arguments do not (`no_panic_if(F::no_panic())`).
2. **The precondition** restricts the arguments. For panic freedom it usually coincides
   with the effect condition; stating it as a refinement makes the verifier report the
   failing condition at the call site.
3. **The postcondition** gives callers facts about the result. It is optional for panic
   freedom of *this* call and essential for the *next* one: `split_at`'s result lengths are
   what makes a subsequent `left[mid - 1]` provable.

Contracts for types add **indices** (the length of a slice or `Vec`, whether an `Option` is
`Some`, the remaining bytes of a `VmReader`) through which signatures can speak about
values.

## The four tiers

Not every function deserves a hand-written contract. The library is organised so that
effort is spent where it buys proofs.

| Tier | Functions | Contract | Source | Trust |
|---|---|---|---|---|
| **0 — Inferred** | have MIR, cannot reach a panic site | none | effect inference on the function's MIR | none: it is an analysis result |
| **1 — Declared unconditional** | never panic, but inference cannot see it (intrinsics, `extern` items, a panic on a path that is dead for semantic reasons) | `no_panic` | cited source lines | trusted; small, mechanical |
| **2 — Conditional** | panic exactly when a stated condition on the arguments fails | `no_panic_if(φ)` + precondition | the function's `# Panics` documentation and source | trusted; validated by differential testing |
| **3 — Indexed** | their results feed later panic conditions | refined types and postconditions | semantics of the data structure | trusted; validated by testing; candidates for proof |

Tier 0 is the default and covers the bulk of `core`/`alloc`: because `build-std` compiles
them from source, their MIR is available and effect inference analyses them in the same
pass as the kernel. No one writes contracts for `u32::to_le_bytes` or `Option::is_some`.

Tiers 1–3 are the library proper. Its expected size, from the functions that actually
appeared in verifier errors on the core kernel:

{{#include ../appendix/generated/contract-demand.md}}

## Three sub-libraries

### `core` and `alloc`

Flux ships specification crates `flux-core` and `flux-alloc`, injected when checking for the
host's `std`. They are not usable for the kernel as they stand:
they are built for the host target only, and `flux-alloc` names items through `std::` paths.
Our prototype ports both to `no_std` and compiles them as ordinary path dependencies for
`x86_64-unknown-none` (`prototypes/verified-modules/specs/flux-core`, `flux-alloc`),
and adds a crate of kernel-relevant additions (`stoic-core-specs`).
The entries are short and each cites its justification:

```rust
#[extern_spec]
impl usize {
    // library/core/src/num/uint_macros.rs: is_power_of_two uses count_ones == 1.
    #[no_panic]
    #[sig(fn(n: usize) -> bool{b: b => n > 0})]
    fn is_power_of_two(self) -> bool;
}

#[extern_spec]
impl u32 {
    // library/core/src/num/mod.rs: only asserts radix in 2..=36.
    #[no_panic]
    #[sig(fn(&str, u32{r: 2 <= r && r <= 36}) -> Result<u32, ParseIntError>)]
    fn from_str_radix(src: &str, radix: u32) -> Result<u32, ParseIntError>;
}
```

The highest-value entries, by frequency in the kernel:

| Family | What the contract must say |
|---|---|
| `Option`, `Result` | `unwrap`/`expect` require `Some`/`Ok`; `is_some`, `ok_or`, `map`, `as_ref`, `take`, `?` propagate the index |
| Slices, arrays, `Vec`, `VecDeque`, `str` | lengths as indices; `Index`/`IndexMut` for `usize` and all range types; `split_at*`, `copy_from_slice`, `chunks*`, `first`/`last`, `push`/`pop`/`insert`/`remove`/`truncate`/`drain`, `get` returning `Some` iff in range |
| Integer methods | `checked_*`, `saturating_*`, `wrapping_*`, `min`/`max`, `div_ceil`, `next_power_of_two`, `ilog2`, `trailing_zeros`, alignment helpers |
| `Deref`/`DerefMut`/`AsRef`/`Borrow` impls of `Box`, `Arc`, `Vec`, `String`, guards | unconditionally panic-free; index-preserving |
| `RefCell`, `Cell`, `Once`, atomics | invariant-carrying content; borrow-state effects ([Ghost Context](ghost-context.md)) |
| Iterator adaptors | effect-polymorphic in their closures; `enumerate` yields indices below the length; `zip`, `rev`, `take`, `skip`, `chunks` |
| `BTreeMap`, `HashMap`, `BTreeSet` | `get`/`remove`/`insert` do not panic *provided the key type's `Ord`/`Hash`/`Eq`/`Borrow` and the destructors of displaced values do not* (effect-polymorphic). The contract also assumes that those implementations are *lawful* (a total order; equal keys hash equally): the standard library promises memory safety for an unlawful key, and says its behaviour is otherwise unspecified, panics included. Derived implementations are lawful by construction; each hand-written one is a `LAW` entry in the [ledger](trust.md). `Index` requires membership — prefer `get` in kernel code |
| Formatting | `write!` and the `fmt` machinery do not panic provided the user-supplied `fmt` implementations and the sink do not (effect-polymorphic); `format!`/`to_string` additionally require that no `fmt` implementation *returns* an error |
| `Duration`, `Layout`, `NonZero*`, `char`, `CStr` | arithmetic preconditions; constructors' validity conditions |

Two families deserve a remark, because the tempting contract is wrong.

*Formatting.* `format!`, `write!`, and the logging macros reach `dyn Debug` and
`dyn Display` calls inside `core::fmt`, and write into a `fmt::Write` sink.
"Formatting never panics" is false in general, for two different reasons.

First, a user-supplied `fmt` method can panic, and so can a user-supplied sink.
The contract must be effect-polymorphic in both: `fmt::write` does not panic if the `fmt`
implementations of the arguments and the `write_str` of the sink do not.

Second, a `fmt` method can *return* `Err` without panicking — and then `format!` and
`to_string` panic, because they write into a `String`, which cannot fail, and treat an
error as a broken `Display` implementation (`alloc::fmt::format` ends in an `expect`).
Panic-effect polymorphism does not capture this: neither callback panics, the wrapper does.
The contract for these wrappers therefore has a second premise, an *error-propagation
bound* on formatting traits: an implementation returns `Err` only if a write to the
formatter returned `Err`. Like the effect bounds on `Debug` and `Display`
([Ghost Context](ghost-context.md)), it is declared once on the trait and checked at every
implementation in a verified crate, where it is a simple refinement on the result.
`write!` to a fallible sink needs neither premise beyond the first; its result is a
`Result` the caller must handle.

In whole-crate mode the kernel's own `fmt` implementations and sinks are checked;
derived implementations are generated code that is checked like any other.
Neither Flux nor Verus could express this in our pattern suite, and it is the top item of
contract-library work: formatting calls account for a large share of the diagnostics on the
core kernel simply because every `Debug` derive and every log statement contains one.

*Reference counts.* `Arc::clone` aborts when the strong count would exceed `isize::MAX`;
`Rc::clone` aborts when its count would wrap around. An abort is a fatal sink.
Their contracts are unconditional only under assumption A8 of the
[theorem](../overview/theorem.md), and each such contract must carry A8 as a recorded
side condition. (The contracts written in our experiments did not: their `Arc::clone`
records mention allocation only. That is a gap in those ledgers.)

*Generic containers.* `Vec<T>::clone`, `resize`, `extend`, `Option<T>::cloned` run
`T::clone` and `T::drop`. An unconditional "never panics" contract on them is unsound for
element types whose `Clone` or `Drop` can panic. These contracts are effect-polymorphic in
the element type's operations as well.

### OSTD

OSTD is the kernel's other standard library, and it has a property `core` lacks:
its documentation already states panic conditions, by project convention, in `# Panics`
sections. The OSTD contract crate (`stoic-ostd-specs` in the prototype) formalises them:

```rust
#[extern_spec]
impl<'a, Fallibility> VmReader<'a, Fallibility> {
    // ostd/src/mm/io/mod.rs: cursor/end difference; constructor invariant.
    #[no_panic]
    #[sig(fn(&VmReader<Fallibility>[@n]) -> usize[n])]
    fn remain(&self) -> usize;

    // ostd/src/mm/io/mod.rs: documented assertion nbytes <= remain().
    #[no_panic]
    #[sig(fn(this: &mut VmReader<Fallibility>[@n], k: usize{k <= n})
          -> &mut VmReader<Fallibility>[n-k]
          ensures this: VmReader<Fallibility>[n-k])]
    fn skip<'b>(&'b mut self, nbytes: usize) -> &'b mut VmReader<'a, Fallibility>;
}
```

Four kinds of OSTD contracts need care.

* **Context-dependent panics** (`might_sleep`, `Task::current`, CPU-local access with
  preemption enabled) are stated with ghost-context conditions, not value preconditions.
* **Instructions that fault.** Some OSTD functions feed an argument to a privileged
  instruction, and the processor raises an exception in kernel mode if the value is bad.
  `FsBase::load` executes `WRFSBASE`, which rejects an address that is not canonical. The
  function never panics in the sense of Rust, and its documentation is silent, so the
  tempting contract "never panics" is wrong. The rule for the author is: follow the function
  down to its assembly, and ask of each instruction which operand values it rejects. The
  precondition then goes where the value is created (`FsBase::new`), so that a missing check
  is reported at its cause. The [experiment](../experiment/proof.md) found three bugs of
  this kind.
* **Callbacks into the kernel.** Where OSTD calls kernel-provided closures and trait
  objects — interrupt handlers, the scheduler, the page-fault and system-call entry points —
  the contract runs in the other direction: the *kernel's* function must be panic-free under
  the context OSTD guarantees. These are the entry points of the context protocol.
* **Undocumented conditions.** Writing the contracts is an audit of OSTD's documentation.
  When the prototype formalised `FrameAllocOptions::alloc_segment`, the agent had to record
  preconditions that appear in no doc comment (a bound on the frame count, an initialised
  allocator). Each such discovery is a documentation fix or an OSTD hardening item.

OSTD's source is available, so effect inference (tier 0) applies to it too and already
disposes of the many OSTD functions with no panic path. The longer-term plan is to stop
*trusting* OSTD's contracts altogether, in either of two ways: run Flux in no-panic mode on
OSTD itself (its `unsafe` blocks are opaque to Flux, but panic paths are in safe code);
or derive the contracts from the Verus specifications of OSTD's ongoing verification.
Until then, they are the most important entries of the [trust ledger](trust.md).

### Third-party crates

The core kernel depends on a moderate number of external crates
(`hashbrown`, `bitflags`, `bitvec`, `intrusive-collections`, `smoltcp`, `xarray`, …).
Policy, in order:

1. effect inference, where MIR is available (the build must encode MIR for dependencies);
2. tier 1–3 contracts for the API surface the kernel uses, which is usually narrow;
3. for crates that are large and central (the network stack), verify them as part of the
   verified set V rather than summarising them;
4. replace or wrap dependencies whose panic behaviour cannot be characterised.

## Getting contracts right

A wrong contract is the cheapest way to make the theorem false, so the library has its own
quality process ([Trust and the TCB](trust.md)):

* **Provenance.** Every tier 1–3 entry cites the documentation or source lines it formalises,
  pinned to the tool-chain version. A tool-chain upgrade diffs the cited regions and flags
  entries whose source changed.
* **Redundancy with inference.** Any tier 1 entry on a function whose MIR *is* available is
  suspicious by construction: why did inference not find it? The entry must name the dead
  panic path.
* **Differential testing.** For each conditional contract, a generated harness calls the real
  function on the host with random and boundary arguments under `catch_unwind` and checks
  "condition holds ⇒ no panic" and the stated postcondition.
* **Negative tests.** For each entry, a small client that violates the precondition must be
  rejected by the verifier — a contract that accepts everything is as useless as a wrong one
  is dangerous.
* **Proof, selectively.** The most-used indexed contracts (`Vec`, slices, `Option`) are
  small enough to be proved against the library source by a tool suited to low-level code,
  such as Kani on the real implementations or Verus on models.
  The Rust project's own effort to verify the standard library produces exactly such
  artefacts and is a natural upstream.

These measures are not decoration. Within this project three contracts that had been
written down as true were false: Flux's bundled model gives *every* iterator a finite,
strictly decreasing size; a first classification listed `Formatter::debug_struct` as never
panicking, although it writes to the sink on construction; and the self-`Weak` idiom was
first stated without excluding `Arc::try_unwrap`.
The derive helpers show how subtle the conditions get: `debug_struct_fields_finish`
unwraps a field name, which is safe only because the derive macro always passes as many
names as values — a property of the *caller's generator*, which a contract must state as
a precondition and the verifier must check at each generated call.

**Imported specifications are not exempt.** Contracts taken over from the tool's own
library are assumptions like any other, enter the ledger with their origin, and go through
the same process.

**Capacity is not memory.** Assumption A3 removes allocation *failure*. It does not
remove the capacity-overflow panics of explicit size requests:
`Vec::with_capacity(n)`, `reserve(n)`, `vec![x; n]`, `resize` panic when
`n * size_of::<T>()` exceeds `isize::MAX`, whatever the allocator would have said, and
`extend` reserves by the iterator's size hint before it has stored anything. Their
contracts are conditional (tier 2) with that bound as precondition, and a size taken from
user space must be shown to be bounded like any index. Only growth by a single element
(`push` and its relatives) is covered by A3, and the contract says so in a recorded side
condition, including the exact growth-path conditions being assumed away.

## Who writes it

Agents, under the gate's rules: an agent that needs a missing contract proposes one with
its citation; unconditional entries confirmed by inference merge automatically; conditional
ones need the differential test to pass and an owner's approval.
In the prototype, the agent that verified the first kernel modules wrote the `no_std` port
and the additional entries without human input, citing source lines for each
([Verified modules](../appendix/verified-modules.md)).

The demand is front-loaded: the first modules require most of the entries,
and each later module finds more of its callees already covered.
