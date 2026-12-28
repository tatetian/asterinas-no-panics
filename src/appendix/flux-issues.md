# K. Flux: Known Issues and Wish List

This page lists every limit of Flux that this book has met. It is written for two readers: kernel
developers who want to know what a result of Flux is worth, and the developers of Flux, for whom each entry
should be a usable start of an issue report. **We have not reported any of these items.**

There are three kinds of entries. FS entries are soundness bugs: Flux accepts a program that can panic. FC entries
are crashes and code that Flux does not support. FW entries are wishes. The last seven wishes are traps: Flux does
what it was told, and the result is still easy to misread.

The entries up to FS10, FC11 and FW19 were written before the [third attempt](../experiment/proof.md#three-attempts) on MiniAsterinas. That attempt changed Flux. What it found, what it repaired and what it got wrong is in
[its own section](#added-by-the-miniasterinas-proof) at the end, with a table that says how the older entries behave on our version.

**What was tested.** On 27 December 2026 we ran the small example programs on two versions of Flux: `94a2273`
(17 December 2026), which this book uses, and `9f00f61850` (24 December 2026), the newest at that time. Both are the
unmodified versions. The proofs in this book that need our own fix used a separate build (see [FS10](#fs10)). We did not repeat the
runs on the whole kernel.

**Words used for results.**

* *Accepted*: Flux reports no error. That is bad for a program that panics, and good for a correct one.
* *Rejected*: Flux reports an ordinary error.
* *Internal error*: Flux itself crashes.
* *Not rerun*: we have no small example, so we say nothing about the newest version.

**Words used for the upstream status.** *Issue* means that Flux's public tracker describes the same problem.
*Related* means that it describes a similar one, and the entry says how it differs. *None found* means that we found nothing in the titles and
descriptions of the 416 issues that existed on that day. We did not search the comments, so somebody may still have reported it.

**Terms.** A *refinement* is a condition attached to a type, such as "this `usize` is positive". A *contract* says what a
function requires and what it promises. An *invariant* is a condition that every value of a type satisfies. *MIR* is
the form of a program inside the Rust compiler that Flux reads. *Trusted* means assumed and not checked.

All results are in `prototypes/flux-status/results.md`. As a check of the setup, three programs that Flux must reject (p18, p19 and
p25) were rejected by both versions.

## Overview

| ID | One-line description | Kind | Newest status | Upstream issue |
|---|---|---|---|---|
| [FS1](#fs1) | Implicit calls to external destructors | soundness | accepted | none found |
| [FS2](#fs2) | Calls through function pointers | soundness | accepted | related: [#807](https://github.com/flux-rs/flux/issues/807) |
| [FS3](#fs3) | Panics in async bodies | soundness | accepted | related: [#1404](https://github.com/flux-rs/flux/issues/1404) |
| [FS4](#fs4) | Assembly inside dependencies | soundness | accepted | none found |
| [FS5](#fs5) | Parameterized closures called directly | soundness | accepted | related: [#1084](https://github.com/flux-rs/flux/issues/1084) |
| [FS6](#fs6) | Closures converted to function pointers | soundness | accepted | [#859](https://github.com/flux-rs/flux/issues/859), closed but still present |
| [FS7](#fs7) | Closures stored in fields | soundness | accepted | none found |
| [FS8](#fs8) | Refined fields borrowed as mutable trait objects | soundness | accepted | related: [#549](https://github.com/flux-rs/flux/issues/549), [#907](https://github.com/flux-rs/flux/issues/907) |
| [FS9](#fs9) | Shared trait objects with interior mutation | soundness | accepted | related: [#907](https://github.com/flux-rs/flux/issues/907) |
| [FS10](#fs10) | Library assertions under panic=abort | soundness | accepted; local fix works | none found |
| [FC1](#fc1) | Unsizing Arc values | crash | internal error | related: [#1904](https://github.com/flux-rs/flux/issues/1904) |
| [FC2](#fc2) | Unsizing Box values | crash | fixed for isolated coercion | [#1904](https://github.com/flux-rs/flux/issues/1904) |
| [FC3](#fc3) | Calls through dyn Fn and boxed callbacks | crash | internal error | related: [#743](https://github.com/flux-rs/flux/issues/743), [#790](https://github.com/flux-rs/flux/issues/790) |
| [FC4](#fc4) | Iterator and associated-type projection failures | crash | internal error | related: [#1715](https://github.com/flux-rs/flux/issues/1715) |
| [FC5](#fc5) | Opaque return types in trait signatures | crash | internal error | related: [#1404](https://github.com/flux-rs/flux/issues/1404) |
| [FC6](#fc6) | Generated forwarding methods | unsupported | not rerun | none found |
| [FC7](#fc7) | Ill-sorted associated refinements reach the solver | crash | internal error | [#1786](https://github.com/flux-rs/flux/issues/1786) |
| [FC8](#fc8) | Large functions and solver limits | robustness | not rerun | related: [#857](https://github.com/flux-rs/flux/issues/857) |
| [FC9](#fc9) | Unreduced crashes and incomplete error recovery | robustness | not rerun | none found |
| [FC10](#fc10) | An iterator model that requires finite progress | library contract | rejected (valid Rust) | [#1940](https://github.com/flux-rs/flux/issues/1940) |
| [FC11](#fc11) | Duplicate features in the injected preamble | unsupported | fixed in newest | [#1918](https://github.com/flux-rs/flux/issues/1918) |
| [FW1](#fw1) | Contracts for kernel targets and common libraries | feature | partial; packaging not rerun | none found |
| [FW2](#fw2) | Effects on external traits and formatting | feature | partial; formatting rejected | related: [#1551](https://github.com/flux-rs/flux/issues/1551), [#1084](https://github.com/flux-rs/flux/issues/1084) |
| [FW3](#fw3) | Treat guard dereferences as stable places | feature | repeated dereference rejected | none found |
| [FW4](#fw4) | Dynamic-type indices and nameable contracts | feature | trusted workaround accepted | related: [#907](https://github.com/flux-rs/flux/issues/907) |
| [FW5](#fw5) | Preserve element refinements through collection APIs | feature | get rejected | related: [#1270](https://github.com/flux-rs/flux/issues/1270) |
| [FW6](#fw6) | Facts about several collection elements | expressiveness | not expressible by tested encoding | related: [#1747](https://github.com/flux-rs/flux/issues/1747) |
| [FW7](#fw7) | Precise wrapping and bit operations | feature | masked index rejected | related: [#1188](https://github.com/flux-rs/flux/issues/1188), [#1012](https://github.com/flux-rs/flux/issues/1012) |
| [FW8](#fw8) | Explain the failing condition and call chain | diagnostics | missing call chain | [#1677](https://github.com/flux-rs/flux/issues/1677); related: [#1564](https://github.com/flux-rs/flux/issues/1564) |
| [FW9](#fw9) | Report vacuous proofs and actual coverage | diagnostics | not reported | none found |
| [FW10](#fw10) | Validate the boundaries of external type models | feature | source review only | none found |
| [FW11](#fw11) | Fail closed on unfamiliar effects and fatal sinks | feature | source review only | none found |
| [FW12](#fw12) | Build configuration and reusable effect summaries | engineering | not rerun | related: [#966](https://github.com/flux-rs/flux/issues/966) |
| [FW13](#fw13) | Check claims of parametricity | trap | accepted as promised | related: [#549](https://github.com/flux-rs/flux/issues/549), [#907](https://github.com/flux-rs/flux/issues/907) |
| [FW14](#fw14) | Constants, axioms and primitive properties are assumed | trap | accepted as promised | none found |
| [FW15](#fw15) | The whole-crate switch is also a default promise | trap | accepted as configured | none found |
| [FW16](#fw16) | Filters select bodies and trust the rest | trap | historical; not rerun | none found |
| [FW17](#fw17) | Conditional effects at external entry points | trap | accepted as promised | none found |
| [FW18](#fw18) | A type invariant enlarges trusted promises | trap | accepted as promised | none found |
| [FW19](#fw19) | Default arithmetic is not release wrapping arithmetic | trap | accepted in none mode | related: [#1188](https://github.com/flux-rs/flux/issues/1188) |
| [FS11](#fs11) | `where` clauses of an `impl` are not checked at a method call | soundness | accepted on `94a2273`; not rerun on newest | not searched |
| [FS12](#fs12) | A closure that reaches its caller through an `impl` is never checked | soundness | accepted on `94a2273`; not rerun on newest | not searched |
| [FS13](#fs13) | The text of a string literal is passed to the solver as it is | soundness with a contract on the text | accepted on `94a2273`; not rerun on newest | not searched |
| [FS14](#fs14) | Six more holes around trait objects, function values and constants | soundness | accepted on `94a2273`; not rerun on newest | not searched, except [FS8](#fs8) |
| [FS15](#fs15) | Constants with callables or invariants, destructors with a condition, `where` clauses of impl methods | soundness | accepted on `94a2273`; not rerun on newest | not searched |
| [FC12](#fc12) | Crashes that the kernel met | crash | internal errors on `94a2273` | not searched |
| [FW20](#fw20) | Keep facts about a type argument through an implementation | feature | built in our Flux | related: [#1270](https://github.com/flux-rs/flux/issues/1270) |
| [FW21](#fw21) | Facts about single elements of an array | feature | rejected | not searched |
| [FW22](#fw22) | `format!` and the text of strings | feature | opaque | not searched |
| [FW23](#fw23) | Changing facts about data behind `&mut` | expressiveness | not expressible | not searched |
| [FW24](#fw24) | Report an unknown that nothing constrains | diagnostics | not reported | not searched |
| [FW25](#fw25) | Contracts for functions without a body | feature | built in our Flux | not searched |
| [FW26](#fw26) | An effect on function pointers and trait objects | feature | fixed rule in our Flux | related: [#807](https://github.com/flux-rs/flux/issues/807) |
| [FW27](#fw27) | What a predicate established, after `filter` | feature | rejected | not searched |
| [FW28](#fw28) | Bitwise `!` and masks on numbers | feature | no rule | not searched |

## Soundness bugs

These examples are accepted despite a reachable panic. FS4 is the closely related
processor-exception gap in the book’s broader fatal-stop property.

<a id="fs1"></a>

### FS1. Implicit calls to external destructors

Dropping a value can call a panicking destructor in another crate without a no-panic obligation.

Example: `prototypes/flux-census/soundness-probes/drop_external.rs` (excerpt).

```rust
extern crate external;
pub fn bad(x: external::Bomb) { let _x = x; }
```

Companion source: `prototypes/flux-census/soundness-probes/external.rs`.

```rust
pub struct Bomb;
impl Drop for Bomb { fn drop(&mut self) { panic!("external drop"); } }
```

**Observed and expected.** Both versions accept the caller. The retained runtime witness panics in `external::Bomb::drop`. Flux should check the implicit call, including destructors of fields.

**Impact and workaround.** OSTD guards, handles, page tables and reference-counted objects are affected. The binary audit found that `DynamicStorage::drop` in OSTD always reaches a panic. Audit and record external destructors separately; do not read a successful Flux run as covering them.

Evidence: `prototypes/flux-census/soundness-probes/drop_external.runtime.log`; also `prototypes/patterns/flux/soundness/`. A destructor defined in the checked crate is checked as a function. The local-drop control is rejected. The invariant check before dropping an owned value already works (`p05_drop_unfolded.rs`). Our source reading: `callees_in_body` in `crates/flux-opt/src/call_graph.rs` handles calls and assertions but skips `Drop`. See R-Drop in [Hardening](../design/hardening.md#the-hardened-rule-set-effects).

**Upstream:** no matching issue found (searched titles and descriptions on 27 December 2026).

<a id="fs2"></a>

### FS2. Calls through function pointers

Calling an `fn` pointer does not enforce the callee’s panic effect.

Example: `prototypes/flux-census/soundness-probes/fn_pointer_known.rs` (excerpt).

```rust
extern crate external;
pub fn bad() { let f: fn() = external::explode; f(); }
```

Companion source: `prototypes/flux-census/soundness-probes/external.rs`.

```rust
pub fn explode() { panic!("external fn"); }
```

**Observed and expected.** Both versions accept this call and `fn_pointer_external.rs`, which takes an unknown pointer. Both runtime witnesses panic. A call should require a no-panic effect or a proved condition.

**Impact and workaround.** Kernel callback registration and external callbacks are affected. Use statically checked calls or a reviewed callback boundary until R-FnPtr and R-Unsize are implemented.

Evidence: `prototypes/flux-census/soundness-probes/fn_pointer_{known,external}.runtime.log`. Named functions keep their signature refinements at coercion: `p06_fn_pointer_refined.rs` is correctly rejected. Whole-crate checking also checks local named functions separately. Neither fact covers external functions or conditionally safe callees. Our reading of the checker distinguishes the effect carried by a pointer type from the missing check when that pointer is called.

**Upstream:** related: [#807](https://github.com/flux-rs/flux/issues/807) (closed), about previously unsupported pointer calls, not missing panic effects.

<a id="fs3"></a>

### FS3. Panics in async bodies

An async body containing `panic!`, or awaiting an external panicking future, is accepted.

Example: `prototypes/flux-census/soundness-probes/async_local_panic.rs` (excerpt).

```rust
extern crate external;
pub async fn bad() { panic!("local async"); }
```

**Observed and expected.** Both versions accept this and `async_external_await.rs`; polling the futures panics in the retained runtime tests. Both reject the async bounds-check control. The panic effect should cover execution when the future is polled.

**Impact and workaround.** This matters to other Flux users. The project never uses async Rust. The design forbids coroutines (R-NoAsync), including calls that resume them.

Evidence: `prototypes/flux-census/soundness-probes/async_local_panic.runtime.log`, `async_external_await.runtime.log` and `async_local.runtime.log`.

**Upstream:** related: [#1404](https://github.com/flux-rs/flux/issues/1404) (closed), an opaque-type crash while annotating async, not acceptance of a panic.

<a id="fs4"></a>

### FS4. Assembly inside dependencies

Effect inference treats inline assembly in a dependency as harmless, even when it raises a processor exception.

Example: `prototypes/refinement-probes/asm-dependency/dep.rs`.

```rust
//! Stands for a third-party crate that wraps one instruction in a safe function, as `x86_64` does.
#[inline]
pub fn breakpoint() { unsafe { core::arch::asm!("int3", options(nomem, nostack)); } }
#[inline]
pub fn first(v: &[u8]) -> u8 { v[0] }
```

Companion source: `prototypes/refinement-probes/asm-dependency/caller.rs`.

```rust
extern crate dep;
pub fn handler() { dep::breakpoint() }
```

**Observed and expected.** Both versions accept `asm-dependency/caller.rs` and reject `control.rs`, whose dependency has a bounds check. Assembly in the checked crate is unsupported. Calls reaching assembly should require an explicit effect contract.

**Impact and workaround.** This is a soundness gap for the book’s fatal-stop property: a processor exception can stop a kernel even though it is not a Rust panic. The core kernel depends directly on `x86_64`, currently for `RFlags`. Inventory assembly reachable outside OSTD and record the instruction’s allowed operands and processor state (R-Asm).

Evidence: `prototypes/refinement-probes/asm-dependency/{dep,caller,control}.rs`. Only the verdict was tested; `int3` was not executed in a kernel. Our reading of `call_graph.rs`: `InlineAsm` is skipped. A safe dependency API such as `interrupts::enable()` can also invalidate an OSTD guard’s promise; this is an interaction between contracts, not a claim that either crate is unsound in isolation.

**Upstream:** no matching issue found (searched titles and descriptions on 27 December 2026).

<a id="fs5"></a>

### FS5. Parameterized closures called directly

A closure with a parameter can have its body accepted without establishing safety for the arguments of a direct call.

Example: `prototypes/refinement-probes/p20_closure_direct_call.rs` (excerpt).

```rust
pub fn first_after(v: &[u8], i: usize) -> u8 { let g = |j: usize| v[j]; g(i) }
#[cfg(not(flux))]
pub fn bad() { let _ = std::hint::black_box(first_after(&[1], std::hint::black_box(9))); }
```

**Observed and expected.** Both versions accept it in refinement-only and no-panic modes; the retained witness indexes past a one-byte slice. Both reject `p25_closure_through_bound.rs`, which passes the same shape through an `Fn` bound. The direct call should also be rejected.

**Impact and workaround.** This changed the MiniAsterinas result: two affected closures became named functions, exposing a missing `from_str_radix` contract (the radix is 16). The corrected result covers 205 functions and 400 contracts. The scheduler has `class_rq`; about thirty such closures in the core kernel remain unexamined. Use a named function or a checked `Fn` bound, and plant impossible calls inside closures to test coverage.

Evidence: `prototypes/refinement-probes/logs/p20_closure_direct_call.runtime.log`; [the corrected experiment](../experiment/proof.md#the-verifier-was-wrong-too). Its final closure test rejects all 146 planted calls, with a longer solver limit for one module. Our source reading is that inference obtains parameter constraints from `Fn`-bound uses; without such a use it can infer an empty parameter type. This explanation is separate from the observed acceptance.

**Upstream:** related: [#859](https://github.com/flux-rs/flux/issues/859) (closed) reports the same effect for a closure that becomes a function pointer (FS6), but not for a direct call. [#1084](https://github.com/flux-rs/flux/issues/1084) (open) is about writing contracts for functions that take closures.

<a id="fs6"></a>

### FS6. Closures converted to function pointers

Converting a parameterized closure to an `fn` pointer also leaves its body unchecked for the supplied argument.

Example: `prototypes/refinement-probes/p21_closure_to_fn_pointer.rs` (excerpt).

```rust
pub fn register(cb: fn(usize) -> u8) -> u8 { cb(7) }
pub fn f() -> u8 { register(|i| [1u8, 2, 3, 4][i]) }
#[cfg(not(flux))]
pub fn bad() { let _ = std::hint::black_box(f()); }
```

**Observed and expected.** Both modes on both versions accept it; the runtime witness indexes element 7 of a four-element array. Flux should reject the closure or its use at registration.

**Impact and workaround.** Callbacks can hide this gap entirely inside one checked crate, without a trusted annotation. Replace the closure with a named, checked function and audit pointer effects under FS2.

Evidence: `prototypes/refinement-probes/logs/p21_closure_to_fn_pointer.runtime.log`. This is a distinct use from FS5 and FS7, even though the source-level explanation is shared.

**Upstream:** issue [#859](https://github.com/flux-rs/flux/issues/859) (closed in November 2024). It says that a cast to a function pointer needs a check of the signature, and adds: "I think for closures this means we never check the closure's body." The issue was closed by [#874](https://github.com/flux-rs/flux/pull/874). That change covers named functions, and our control for them (`p06_fn_pointer_refined.rs`) is rejected. For closures the problem is still there in both versions, so the developers knew of this case once, and the issue should be reopened.

<a id="fs7"></a>

### FS7. Closures stored in fields

Storing a parameterized closure in a field and calling that field can leave the closure body unchecked.

Example: `prototypes/refinement-probes/p22_closure_in_field.rs` (excerpt).

```rust
pub struct W<F>(F);
pub fn f(i: usize) -> u8 { let w = W(|i: usize| [1u8, 2, 3, 4][i]); (w.0)(i) }
#[cfg(not(flux))]
pub fn bad() { let _ = std::hint::black_box(f(std::hint::black_box(7))); }
```

**Observed and expected.** Both modes on both versions accept it, and the retained witness panics. The body should be checked for every argument allowed by the stored callable’s contract.

**Impact and workaround.** Work items and callback-bearing objects can encounter this shape. Use a checked named function or an interface with an explicit, checked `Fn` bound.

Evidence: `prototypes/refinement-probes/logs/p22_closure_in_field.runtime.log`. The rejected `p25` control does not establish safety for a closure merely stored in a field.

**Upstream:** no matching issue found (searched titles and descriptions on 27 December 2026).

<a id="fs8"></a>

### FS8. Refined fields borrowed as mutable trait objects

A coercion to `&mut dyn Trait` lets an implementation for the base type invalidate a field’s refinement.

Example: `prototypes/refinement-probes/p16_dyn_coercion_mut.rs` (excerpt).

```rust
pub struct Cfg { #[cfg_attr(flux, flux::field(usize{v: v > 0}))] pub block_size: usize }
pub trait Zero { fn zero(&mut self); }
impl Zero for usize { fn zero(&mut self) { *self = 0; } }
fn z(d: &mut dyn Zero) { d.zero() }
pub fn div(cfg: &mut Cfg, bytes: usize) -> usize { z(&mut cfg.block_size); bytes / cfg.block_size }
```

**Observed and expected.** Both versions accept it in both modes, yet the retained witness divides by zero. Direct and generic method calls (`p18`, `p19`) are rejected. Flux should weaken the refined place at coercion and require its invariant to be re-established afterwards.

**Impact and workaround.** Any refined field borrowed through such an interface is exposed; no trusted annotation or external function is needed. MiniAsterinas has no coercion of this kind. Avoid these coercions; use a checked direct or generic call (R-Erase).

Evidence: `prototypes/refinement-probes/logs/p16_dyn_coercion_mut.runtime.log`. The claim that the coercion preserves a fact that the implementation can invalidate is our reading, supported by the two rejected controls.

**Upstream:** related: [#549](https://github.com/flux-rs/flux/issues/549) (closed), about generic mutating traits, and [#907](https://github.com/flux-rs/flux/issues/907) (open), about inferred parametricity and `Any`; neither is this coercion.

<a id="fs9"></a>

### FS9. Shared trait objects with interior mutation

The same loss of checking happens through `&dyn Trait` when a `Cell` permits mutation behind the shared reference.

Example: `prototypes/refinement-probes/p17_dyn_coercion_cell.rs` (excerpt).

```rust
use std::cell::Cell;
pub struct Cfg { #[cfg_attr(flux, flux::field(Cell<usize{v: v > 0}>))] pub block_size: Cell<usize> }
pub trait Zero { fn zero(&self); }
impl Zero for Cell<usize> { fn zero(&self) { self.set(0) } }
fn z(d: &dyn Zero) { d.zero() }
pub fn div(cfg: &Cfg, bytes: usize) -> usize { z(&cfg.block_size); bytes / cfg.block_size.get() }
```

**Observed and expected.** Both versions accept it in both modes; the retained witness divides by zero. A shared trait-object coercion should preserve a refinement only when the refined part cannot change through that reference.

**Impact and workaround.** This invalidates a content invariant without an exclusive borrow. MiniAsterinas is not affected by this coercion either. Keep the refined content out of a mutating trait-object interface; apply R-Erase also to shared references.

Evidence: `prototypes/refinement-probes/logs/p17_dyn_coercion_cell.runtime.log`. This is not evidence that ordinary `Cell` path facts are always mishandled: `p14_cell_path_condition.rs` is rejected.

**Upstream:** related: [#907](https://github.com/flux-rs/flux/issues/907) (open), about `Any` and generic parametricity, rather than a `Cell` field borrowed as `&dyn`.

<a id="fs10"></a>

### FS10. Library assertions under panic=abort

Effect inference skips a dependency’s built-in checks when their unwind action is `Unreachable`.

Example: `prototypes/flux-status/examples/abort_library.rs` (excerpt).

```rust
pub fn divide(n: u32, d: u32) -> u32 { n / d }
pub fn index(v: &[u8], i: usize) -> u8 { v[i] }
```

Companion source: `prototypes/flux-status/examples/abort_caller.rs`.

```rust
extern crate abort_library;
pub fn divide(n: u32, d: u32) -> u32 { abort_library::divide(n, d) }
pub fn index(v: &[u8], i: usize) -> u8 { abort_library::index(v, i) }
```

**Observed and expected.** With this dependency compiled using `-Cpanic=abort`, both installed versions accept `abort_caller.rs`. Both reject it when the dependency uses unwinding. A separate run with the already-built patched baseline driver rejects the abort case. Flux should count both division and bounds checks regardless of unwind action.

**Impact and workaround.** This affects the kernel’s abort configuration and the measurements detailed in [G.14](findings.md#g14-verifier-built-in-checks-in-library-bodies-were-ignored). Keep `prototypes/verified-ring-buffer/flux-assert-fix.patch` applied to the driver actually used, and check its effect with this control.

New plain-rustc witnesses for division by zero and an empty-slice access both panic; their logs are in `results.json`. They use the same library source with unwinding so that exit 101 records the panic. The emitted abort MIR was inspected and has the two `Assert` terminators with `unwind unreachable`. Our source reading: the newest `call_graph.rs` still has the unwind-action filter; The installed `94a2273` does not contain our patch and accepts this control. The separate build with the patch rejects it; MiniAsterinas was checked with that build. Their hashes are recorded by the runner. `abort_checks.rs`, which calls host `core` methods `div_ceil` and `rem_euclid`, rejects on both versions even with an abort caller: host `core` was built for unwinding. That test alone cannot validate the fix. Historical evidence also includes `prototypes/verified-ring-buffer/results/logs/extension-probe.log`. Explicit panic calls and assertions in the function being checked are not this defect.

**Upstream:** no matching issue found (searched titles and descriptions on 27 December 2026).

## Crashes and unsupported code

An internal error is not a proof. A reduction can reproduce one failure in a larger
family without establishing the cause of every kernel exclusion.

<a id="fc1"></a>

### FC1. Unsizing Arc values

Converting `Arc<T>` to `Arc<dyn Trait>` or `Arc<[T; N]>` to `Arc<[T]>` crashes the checker.

Example: `prototypes/flux-census/repros/unsize_arc_dyn.rs`.

```rust
use std::sync::Arc;
pub trait Device {}
impl Device for u8 {}
pub fn coerce(x: Arc<u8>) -> Arc<dyn Device> { x }
```

**Observed and expected.** Both versions fail with `unsupported unsize cast`: `flux-refineck/src/checker.rs:1739:17` becomes `:1745:17`. `unsize_arc_slice.rs` and `experiments/p06_arc_unsize.rs` fail in the same place. This is the same error as the retained reproducer logs, not a new failure. Valid coercions should be supported or reported as ordinary unsupported code.

**Impact and workaround.** 423 of 950 exclusion records in the kernel trial are Arc trait-object coercions. Inodes and file handles depend on them. Use typed handles where practical; otherwise explicitly exclude and audit the affected boundary. The Box fix does not unblock these subsystems.

Evidence: `prototypes/flux-census/repros/unsize_arc_{dyn,slice}.{rs,log}` and `prototypes/patterns/flux/experiments/p06_arc_unsize.rs`. G.12 previously grouped this under subtyping in `flux-infer`; these reduced programs fail earlier in `flux-refineck`. Redundant auto-trait coercions were also seen in the trial, but were not separately minimized here.

**Upstream:** related: [#1904](https://github.com/flux-rs/flux/issues/1904) (closed), about `Box`, not `Arc`.

<a id="fc2"></a>

### FC2. Unsizing Box values

The newer version fixes ordinary conversion of `Box<T>` to `Box<dyn Trait>`.

Example: `prototypes/flux-status/examples/boxed_trait.rs` (excerpt).

```rust
pub trait Device {}
impl Device for u8 {}
pub fn coerce(x: Box<u8>) -> Box<dyn Device> { x }
```

**Observed and expected.** The baseline crashes at `flux-refineck/src/checker.rs:1739:17`; the newest accepts this valid conversion. However, `p08_boxed_closure_refined.rs` still crashes: the old unsupported-unsize error is replaced by `flux-infer/src/infer.rs:1107:17` at the subsequent call.

**Impact and workaround.** This removes one crash, but does not make the boxed refined callback usable. Treat the conversion and invocation as separate checks; keep the FC3 workaround for callbacks.

Evidence: the new isolated example and `prototypes/refinement-probes/p08_boxed_closure_refined.rs`. The intermediate commit `1b3398510f` is titled “Fix ICE on unsize casts to `Box<dyn Trait>` (#1952)”. Its change adds `Box` to the existing reference-to-trait-object path. That is source inspection; acceptance of the isolated example is the observed fix.

**Upstream:** issue [#1904](https://github.com/flux-rs/flux/issues/1904) (closed): the same unsupported boxed trait-object coercion; fixed in `9f00f61850` for the isolated example.

<a id="fc3"></a>

### FC3. Calls through dyn Fn and boxed callbacks

Calling through a trait object for `Fn` can crash while comparing its input and output predicates.

Example: `prototypes/flux-census/repros/dyn_fn_call.rs`.

```rust
pub fn invoke(f: &dyn Fn(u8) -> u8) -> u8 { f(0) }
```

**Observed and expected.** Both versions hit the same assertion in `flux-infer/src/infer.rs:1107:17`, comparing existential predicates. The newest p08 reaches this error after its now-supported conversion. Flux should check the callable contract or return an ordinary unsupported-code diagnostic.

**Impact and workaround.** Two callback wrappers in the kernel proof were excluded; the trial also excluded higher-ranked `dyn FnMut` uses and trait-object subtyping. Use a named generic callable when possible; otherwise keep a narrowly documented trusted boundary.

Evidence: `prototypes/flux-census/repros/dyn_fn_call.{rs,log}` and p08. G.12 also records a `Box<dyn FnOnce()>` crash in context. The fresh `prototypes/flux-status/examples/boxed_fn_once.rs` is **rejected normally** on both versions (`MightPanic(Transitive)`), so it does not reproduce that contextual crash. No fix is claimed for that case. Methods on anonymous closure types also need the contract support in FW4.

**Upstream:** related: [#743](https://github.com/flux-rs/flux/issues/743) (closed), an earlier unsupported existential predicate for `&dyn Fn`, and [#790](https://github.com/flux-rs/flux/issues/790) (closed), a lifetime mismatch rather than this refined predicate mismatch.

<a id="fc4"></a>

### FC4. Iterator and associated-type projection failures

Normalizing an associated type through an iterator adaptor can crash before proof checking.

Example: `prototypes/flux-census/repros/iterator_projection.rs`.

```rust
pub trait Handler { fn priority(&self) -> u32; }
pub fn next<H: Handler>(handlers: &[H], bound: Option<u32>) -> Option<u32> {
    handlers.iter()
        .filter(|h| bound.is_none_or(|b| h.priority() < b))
        .map(Handler::priority)
        .max()
}
```

**Observed and expected.** Both versions hit `flux-infer/src/projections.rs:402:13` (“impossible case reached”), matching the retained log. Valid Rust should be checked or rejected with a supported-code diagnostic.

**Impact and workaround.** The lending iterator of `CpioDecoder::next` blocked cpio-decoder; the kernel trial had 17 projection exclusions. Use explicit loops or a simpler return type until the failing shape is supported.

Evidence: `prototypes/flux-census/repros/iterator_projection.{rs,log}`. This reduction is a generic filter/map chain, **not** a standalone reproduction of the lending iterator with a generic associated type (GAT: an associated type parameterized by a lifetime or type). That exact GAT example was not rerun.

**Upstream:** related: [#1715](https://github.com/flux-rs/flux/issues/1715) (open), a higher-ranked `FnMut` normalization failure with a filter/max reduction; the exact kernel GAT trigger is not established as identical.

<a id="fc5"></a>

### FC5. Opaque return types in trait signatures

An `impl Trait` return type that captures a lifetime can fail while Flux translates the signature.

Example: `prototypes/flux-census/repros/opaque_trait_return.rs`.

```rust
pub trait Driver {
    fn callback(&self) -> impl FnMut(&[u8]) + '_;
}
pub struct T;
impl Driver for T {
    fn callback(&self) -> impl FnMut(&[u8]) + '_ { |_| {} }
}
pub fn invoke(t: &T) { t.callback()(&[]); }
```

**Observed and expected.** Both versions report “unexpected opaque type found in desugaring” at `flux-desugar/src/lib.rs:107:24`, matching the retained log. The ordinary Rust signature should be supported.

**Impact and workaround.** `SigDispositions::iter` and five trial exclusions encountered this family. Name the return type where possible or use a documented exclusion.

Evidence: `prototypes/flux-census/repros/opaque_trait_return.{rs,log}`. `closure_guard_return.rs` remains an ordinary may-panic rejection; it did not reproduce an internal error and is retained as a negative reduction control.

**Upstream:** related: [#1404](https://github.com/flux-rs/flux/issues/1404) (closed), the same desugaring family in an annotated async function, not this trait return.

<a id="fc6"></a>

### FC6. Generated forwarding methods

`bitflags` forwarding methods encounter an associated-type mismatch.

No standalone example was retained for this item; it was not rerun.

**Observed and expected.** The trial excluded 356 generated items. No small independent reproducer is available here. A generator’s ordinary forwarding methods should be accepted by the front end, or rejected without an internal error.

**Impact and workaround.** Signal masks and much macro-generated kernel code are affected. Repair the macro expansion in a copy of the tree, or record each exclusion; the trial identified these 356 items as recoverable by a macro fix.

Evidence: `prototypes/flux-census/results/exclusions.json` and the generated exclusion table in [Appendix B](flux-trial.md#b3-getting-a-complete-run). Macro source locations also explain why include filters can select unexpected bodies (FW16).

**Upstream:** no matching issue found (searched titles and descriptions on 27 December 2026).

<a id="fc7"></a>

### FC7. Ill-sorted associated refinements reach the solver

An invalid associated refinement reaches the solver as an ill-sorted formula instead of producing a specification error.

Example: `prototypes/patterns/flux/experiments/p17_assoc_sort_crash.rs` (excerpt).

```rust
#[flux_attrs::extern_spec]
#[flux::assoc(fn succeeds(n: int, out: Result) -> bool { out.is_ok == (n == N) })]
impl<'a, T: Copy + 'a, const N: usize> TryFrom<&'a [T]> for [T; N] {
    #[flux::no_panic]
    #[flux::sig(fn(&[T][@n]) -> Result<[T; N], _>[n == N])]
    fn try_from(slice: &'a [T]) -> Result<[T; N], std::array::TryFromSliceError>;
}
```

**Observed and expected.** Both versions crash at `flux-infer/src/fixpoint_encoding.rs:827:43`: “Cannot unify Tuple0 with int”. This matches the recorded failure; the issue’s older source line is 801. Flux should reject the specification during sort checking. A sort is the type of a value in the proof language.

**Impact and workaround.** Richer ring-buffer and conversion specifications exposed this failure. Correct or simplify the associated refinement before checking clients.

Evidence: `prototypes/patterns/flux/experiments/p17_assoc_sort_crash.rs`. It uses an owned array result; the issue uses a reference result, but the erroneous reference index and solver relation are the same.

**Upstream:** issue [#1786](https://github.com/flux-rs/flux/issues/1786) (open): a reference index is treated as `int`, producing the same `Tuple0` versus integer relation.

<a id="fc8"></a>

### FC8. Large functions and solver limits

Large branching functions can exhaust the solver or take impractically long.

No standalone example was retained for this item; it was not rerun.

**Observed and expected.** `fill_feature_info` (about 300 lines of bit tests) reached 7 GiB; the generated syscall dispatcher also took very long. The trial recorded 13 timeout exclusions. No small reproducer was retained, and no timeout occurred in this comparison. A timeout should leave an explicit unproved obligation and preserve coverage information.

**Impact and workaround.** The kernel proof introduced roughly sixty functions, mostly by splitting long ones. A timed-out function can make planted impossible calls look accepted if the surrounding script ignores the timeout. Set a per-query limit, split functions, and distinguish a timeout from successful checking.

Evidence: `prototypes/flux-census/results/baseline-01/run.log` and the trial exclusion records. The original limit was 20 seconds per solver query; a function may issue several queries. This harness also has a 60-second process limit.

**Upstream:** related: [#857](https://github.com/flux-rs/flux/issues/857) (closed), hangs and stack overflow on a large refined struct, not the kernel’s bit-test function.

<a id="fc9"></a>

### FC9. Unreduced crashes and incomplete error recovery

Some kernel failures abort the whole run despite the option intended to catch checker bugs.

No standalone example was retained for this item; it was not rerun.

**Observed and expected.** The trial encountered an epoll inference-snapshot failure and an overlayfs out-of-bounds checker panic. Neither was independently minimized. Other exclusions include derives on trait-object fields, static initializers and inference failures. No newest-version claim is made for them. Unsupported constructs should become per-function unproved obligations.

**Impact and workaround.** 950 total exclusions were needed for a complete trial; one uncaught panic stopped the crate. Keep an explicit exclusion list and check that every intended body was processed (E6).

Evidence: `prototypes/flux-census/repros/README.md`, `prototypes/flux-census/results/exclusions.json` and the trial run logs. The 950 are historical exclusion records, not a fresh count of distinct bugs. Compiler rejection of the deliberately panicking const/static controls is expected and is not in this entry.

**Upstream:** no matching issue found (searched titles and descriptions on 27 December 2026).

<a id="fc10"></a>

### FC10. An iterator model that requires finite progress

The bundled `Iterator::next` contract rejects a valid iterator that always returns an element.

Example: `prototypes/contract-ablation/repros/iterator-control/lib.rs`.

```rust
#![no_std]
extern crate flux_core;
pub struct Infinite;
impl Iterator for Infinite {
    type Item = u8;
    fn next(&mut self) -> Option<u8> { Some(0) }
}
```

**Observed and expected.** Both bundled models reject `Infinite::next` with two postcondition errors. The expected result is acceptance: Rust permits infinite iterators. The retained ablation run accepted it after the generic finite-size model was removed.

**Impact and workaround.** Iterator proofs can inherit false facts from the specification library, even when the checker is functioning as designed. Use a conservative generic iterator contract and add size/progress facts only to implementations that support them.

Evidence: `prototypes/contract-ablation/repros/iterator-control/{results.json,imported-model.log.gz,repaired-model.log.gz}` and `prototypes/contract-ablation/repros/effects/RESULTS.md`. The new run uses each installation’s bundled model; it does not rebuild the historical repaired specification workspace. This experiment shows an overconstraint, **not** an accepted panic. The issue body separately reports contradictory client facts; that client was not rerun here. The ablation also source-reviewed an `Enumerate` counter-on-`None` discrepancy; no independent runtime example was retained for it.

**Upstream:** issue [#1940](https://github.com/flux-rs/flux/issues/1940) (open): unindexed iterators share one size and cannot satisfy the trait’s decreasing-size postcondition.

<a id="fc11"></a>

### FC11. Duplicate features in the injected preamble

A crate that already enables a feature injected by Flux fails before its functions are checked.

Example: `prototypes/flux-status/examples/duplicate_feature.rs`.

```rust
#![feature(custom_inner_attributes)]
pub fn value() -> u8 {
    1
}
```

**Observed and expected.** The baseline rejects this with “custom_inner_attributes has already been enabled” and deny(duplicate_features). The newest accepts it. The same valid Rust should reach checking without a source workaround.

**Impact and workaround.** This was the one source change needed just to start the core-kernel trial. On the baseline, use cfg_attr(not(flux), feature(custom_inner_attributes)) or explicitly allow duplicate_features. The new version no longer needs that workaround for this example.

The issue body uses register_tool; the kernel uses custom_inner_attributes. Both are injected together. Our source inspection of commit 65e563598d (#1951) finds that it adds -Aduplicate-features before user flags, so explicit lint settings still take precedence. This is an ordinary compiler rejection, not an internal error.

**Upstream:** issue [#1918](https://github.com/flux-rs/flux/issues/1918) (closed): duplicate features injected by Flux; fixed in `9f00f61850`.

## Wished-for features

These are requests for better support or diagnostics, not claims that correct Rust
should verify without stating the facts on which it depends.

<a id="fw1"></a>

### FW1. Contracts for kernel targets and common libraries

The contract library should work on `no_std` targets and cover the common calls that otherwise force code rewrites.

No standalone example was retained for this item; it was not rerun.

**Observed and expected.** The bundled specifications were built for host `std`; the bare-metal runs needed path-dependency ports of `flux-core` and `flux-alloc`. Missing effects or result facts affected Vec construction/indexing/push, Read/Write, formatting, `?` conversions, range and reversed-range iteration, `RangeInclusive::contains`, collect/position/any, and small-exponent `pow`. This comparison does not rebuild a bare-metal sysroot.

**Impact and workaround.** All three unfinished round-1 targets needed contracts. Most code changes in the pattern suite had this cause; MiniAsterinas needed 400 contracts. Use the existing no_std specification crates and audited per-function contracts. Temporary rewrites include while loops, explicit comparisons and a match for a small exponent.

Missing dependency MIR is another limit: ordinary non-generic external functions often have no body in metadata, unlike generic or inlinable functions. The trial could not infer even the three-line ostd::log::level::is_enabled until dependency MIR was available. Supplying MIR enables inference but does not replace result contracts. E2 in [The Verifier](../design/verifier.md#required-extensions) also asks for a table of intrinsics: lack of MIR makes even `rotate_left` need a contract. An external function with no MIR must remain potentially panicking unless a contract justifies it. Do not confuse missing contracts with an unconditional guarantee for an arbitrary implementation of a trait. The rerun accepts `prototypes/patterns/flux/experiments/library_specs.rs`, a small example of locally supplied contracts, but it does not validate cross-target packaging.

**Upstream:** no matching issue found (searched titles and descriptions on 27 December 2026).

<a id="fw2"></a>

### FW2. Effects on external traits and formatting

A library contract needs to express that a generic or dynamic call is panic-free only when the selected implementations are.

Example: `prototypes/patterns/flux/p19_strings_formatting.rs` (excerpt).

```rust
    impl fmt::Display for ThreadPath {
        fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
            write!(f, "{}/task/{}", self.pid, self.tid)
        }
    }
```

**Observed and expected.** The good P19 file is rejected on both versions. A correct formatting contract depends on both Display and Write, including a formatter’s underlying sink; it cannot promise unconditional panic freedom. The string-boundary half and `experiments/p19_boundary_specs.rs` verify.

**Impact and workaround.** Generic Read/Write blocked the archive parser. Arbitrary implementations really can panic; that is not a checker bug. Use conditional effect contracts and audit the selected implementations. For local trait refinements, repeat the trait specification on implementations: `trait_not_repeated.rs` rejects, `trait_repeated.rs` accepts, and `trait_zero.rs` rejects on both versions.

The repeated-specification requirement is an annotation usability limit, demonstrated by `prototypes/patterns/flux/book-examples/trait_*.rs`. Current `Fn` bounds already check several closure uses; that partial support must not be confused with FS5–FS7. Effect bounds on external traits remain part of E2.

**Upstream:** related: [#1551](https://github.com/flux-rs/flux/issues/1551) (open), conditional effects for unwrap rather than formatting; [#1084](https://github.com/flux-rs/flux/issues/1084) (open) covers higher-order signatures.

<a id="fw3"></a>

### FW3. Treat guard dereferences as stable places

Repeated dereferences of one lock guard should refer to the same tracked location while its borrow remains valid.

Example: `prototypes/flux-status/examples/guard_place.rs` (excerpt).

```rust
extern crate flux_core;
use std::ops::Deref;
pub struct Guard<'a>(&'a [u8]);
impl Deref for Guard<'_> {
    type Target = [u8];
    fn deref(&self) -> &[u8] { self.0 }
}
#[cfg(repeated)]
pub fn first(g: &Guard<'_>) -> u8 {
    if g.len() > 0 { g[0] } else { 0 }
}
```

**Observed and expected.** Both versions reject the repeated variant above as possibly out of bounds. Both accept the rebound variant in the same file, which binds let v = &**g once before testing and indexing v. Both also accept P11’s good configuration with the same workaround. This guard stands in for the stable dereference of a lock guard; it does not model locking. The requested feature is E4: a place is a location whose value the checker tracks across statements.

**Impact and workaround.** Locks protect scheduler queues and IPC state. Repeated `Deref` calls can lose the relation between a length test and an access. Conditional folds of Cell/RefCell content are another reported limit with no small rerun here. Bind `let t = &*guard` or `&mut *guard` once. Keep the existing guard contracts.

A guard must be a reference-like place, not an owned Box. Require the invariant again when the guard moves, is passed, is dropped, or is forgotten; a call that releases a lock must also require it. See [Guards as places](../design/concurrency.md#guards-as-places). P11 still trusts the growth step: only the lookup is proved. The broken invariant and separate-lock controls in `book-examples/` are rejected on both versions, so an accepted workaround is not evidence for facts surviving unlock and relock.

**Upstream:** no matching issue found (searched titles and descriptions on 27 December 2026).

<a id="fw4"></a>

### FW4. Dynamic-type indices and nameable contracts

Record a value’s concrete type at conversion to `dyn Any` and make that information available to downcasts.

Example: `prototypes/patterns/flux/experiments/p06_indexed_handle.rs` (excerpt).

```rust
    #[flux::trusted]
    #[flux::no_panic]
    #[flux::sig(fn(&Handle[true]) -> &ProcFs)]
    fn get(&self) -> &ProcFs {
        self.0.downcast_ref().unwrap()
    }
```

**Observed and expected.** Both versions accept the indexed-handle example using two trusted methods. Those methods bypass checking, so this is evidence for the encoding, not a proof of the downcast implementation. E5 would remove those assumptions.

**Impact and workaround.** Threads, inodes and file-system handles need this fact. Two kernel functions that compare type identifiers remained trusted because a suitable contract could not be attached. Methods of `dyn Any` and anonymous closure types also lack a usable contract surface. Use typed handles, name the wrapper type, or give its constructor and downcast two narrowly reviewed trusted signatures.

Evidence: `prototypes/patterns/flux/experiments/p06_indexed_handle.rs`; [J7](../design/catalog.md#j7-structure). `experiments/p07_owner_witness.rs` also accepts an owner argument as a liveness witness. A dynamic index must depend on stable identity, not mutable state. No standalone TypeId or anonymous-closure contract example was retained.

**Upstream:** related: [#907](https://github.com/flux-rs/flux/issues/907) (open), soundness of parametricity around Any, not an index feature request.

<a id="fw5"></a>

### FW5. Preserve element refinements through collection APIs

The refinement on a collection’s element type should survive calls through associated types such as `Iterator::Item` and `SliceIndex::Output`.

Example: `prototypes/flux-status/examples/element_type.rs` (excerpt).

```rust
pub struct Values {
    #[flux::field(Vec<usize{v: v > 0}>)]
    values: Vec<usize>,
}
#[cfg(get)]
pub fn divide(v: &Values) -> usize {
    if let Some(n) = v.values.get(0) { 10 / *n } else { 0 }
}
```

**Observed and expected.** Both versions reject the get variant for possible division by zero although the element type requires positivity. The indexing variant has no division-by-zero report, but is rejected for the Vec indexing call’s missing panic effect. That second rejection is not loss of the element refinement.

**Impact and workaround.** J7’s handle-index proof depends on carrying a fact through every container. The kernel proof also lost array-element facts. Use an explicit bounds check and an access path that preserves the element type, name intermediate values, or strengthen the relevant container contract.

The historical J7 tests found: insertion of a wrong handle and downcast of an arbitrary handle reject; refined parameters and Option payloads work; Vec indexing, first and `for t in &list` work, but iter and get lose the index. In a later Arc-element test, map get/remove and Vec pop/indexing work, while map values/iter and `list.first().cloned()` reject. Only the small get/index comparison above was freshly rerun. Our reading is that associated-type normalization erases the refinement. The exact behavior also depends on which specification library is loaded.

**Upstream:** related: [#1270](https://github.com/flux-rs/flux/issues/1270) (open), losing element facts at Vec indexing; the fresh example instead loses them at get.

<a id="fw6"></a>

### FW6. Facts about several collection elements

The tested refinement language cannot directly state all the relations between collection elements that kernel code relies on.

Example: `prototypes/patterns/flux/experiments/p16_annotated_iterator.rs` (excerpt).

```rust
    #[flux::sig(fn(buf: &[u8]{n: n >= 10}) -> &[u8])]
    fn strip_name(buf: &[u8]) -> &[u8] {
        let mut pos = 10;
        pos += buf[pos..].iter().position(|&b| b == 0).unwrap() + 1;
        &buf[pos..]
    }
```

**Observed and expected.** The annotated P16 attempt rejects on both versions. Its parameter says only that the slice has at least ten bytes; it cannot express that the suffix contains a NUL. The unconditional helper would be false for arbitrary such slices. A useful interface needs a witness from the producer, not simply acceptance of this signature.

**Impact and workaround.** Examples include position-dependent bounds (P03), sortedness, no duplicates, map membership for every key in a set, an allocated identifier at free, and the relation between two lock-free counters. Element types can express “each element has P”, but not every relation between elements or containers. Loop inference also depends on the available qualifier templates; a missing shape needs a written qualifier. A local owned Option can change typestate, while the declared type of a field or collection fixes its state. Carry a witness in a type, pass the needed bound, use a precise API, or restructure the code. Returning Option can remove a panic but changes the proof goal.

In the two subsystem proofs, queued indices were proved through element types across three containers and a lock; bitmap/queue agreement was removed by a code change; allocator membership was assumed. Cross-structure liveness, Weak back-pointers, lifecycle Option, RefCell borrow state and lock-free protocols may require an ownership change or a different logic. Iterator-chain postconditions often fail to infer; explicit loops worked. Neither a proof-only token nor an unconnected flag establishes global or thread-local state: boot/task/borrow token experiments reject, while explicit context and owner witnesses accept. Those contextual requirements belong to the design-specific paragraph below, not to a request that Flux accept an invalid token proof.

**Upstream:** related: [#1747](https://github.com/flux-rs/flux/issues/1747) (open), specifically the sort and valid-item contract of Enumerate, not general relational logic.

<a id="fw7"></a>

### FW7. Precise wrapping and bit operations

Useful range facts should survive masks, shifts and safe wrapping arithmetic without assuming unbounded integers.

Example: `prototypes/flux-status/examples/masked_index.rs`.

```rust
pub fn masked(x: usize, v: &[u8; 4]) -> u8 {
    v[x & 3]
}
```

**Observed and expected.** Both versions reject this safe masked access as possibly out of bounds; x & 3 is in 0..4. Flux should establish that bound. Lazy mode safely forgets the result when an operation may wrap. It is too imprecise for some masked indices and alignment proofs. The seven retained arithmetic controls and signed MIN/-1 division and remainder reject on both versions. These are negative controls, not a test of all desired precision improvements.

**Impact and workaround.** Page tables, bitmaps and the ring buffer need facts about &, right shift, remainder, min, trailing_zeros and alignment. P18 replaced a shift by division; small powers became a match. Use checked helper contracts or bit-vector proofs for primitive properties; explicitly record any assumed property. Mixed bit-vector/integer reasoning can be slow.

E8 is the feature request. The new masked-index example covers one part of it. The ring-buffer property and its two false variants were accepted as assumptions, not checked lemmas. Signed subtraction, right shift, oversized shift counts, signed-to-signed casts, abs, pow and next_power_of_two boundary cases still lack dedicated probes. Existing controls do not establish soundness for those operations.

**Upstream:** related: [#1188](https://github.com/flux-rs/flux/issues/1188) (closed), the implemented lazy-overflow model, and [#1012](https://github.com/flux-rs/flux/issues/1012) (open), sort checking for bit-vector operations.

<a id="fw8"></a>

### FW8. Explain the failing condition and call chain

Diagnostics should show the unproved condition in source terms and the path to a possible panic.

Example: `prototypes/flux-status/examples/boxed_fn_once.rs` (excerpt).

```rust
pub fn invoke(f: Box<dyn FnOnce()>) {
    f();
}
```

**Observed and expected.** Both versions say the call may panic with `MightPanic(Transitive)` but do not show the chain. A useful report would identify the terminal panic or missing contract and the substitutions at this call.

**Impact and workaround.** This shortens the contract-writing loop and helps distinguish a library effect from a local bounds failure. Read the callee’s MIR and contracts, and keep the diagnostic with the proof record.

This example is an ordinary rejection, not the callback crash of FC3. The book also asks for predicates such as `idx < 64` with `idx = num.sig_num - 1`; that source-level condition is a separate diagnostic improvement from machine-readable ledger output.

**Upstream:** issue [#1677](https://github.com/flux-rs/flux/issues/1677) (open): asks for the call chain behind MightPanic(Transitive); related: [#1564](https://github.com/flux-rs/flux/issues/1564) (open), asks where an implicit precondition came from.

<a id="fw9"></a>

### FW9. Report vacuous proofs and actual coverage

Report when a body or trusted-call continuation is accepted only because its assumptions describe no possible state.

Example: `prototypes/refinement-probes/p24_axiom_in_defs.rs` (excerpt).

```rust
#[cfg_attr(flux, flux::defs { axiom Bad() { false } })]
const _: () = ();
pub fn get(v: &[u8], i: usize) -> u8 { v[i] }
```

**Observed and expected.** Both modes on both versions accept the example without warning about the contradiction. It deliberately assumes false; acceptance follows the annotation’s meaning. The request is an additional reachability diagnostic, including closure entries and points after trusted calls.

**Impact and workaround.** A zero-error run can conceal FS5 or a contradictory library model. MiniAsterinas planted 654 impossible calls after lets and 171 at closure entries; for six of them, in one long function, the solver gave no answer either way. Plant calls that require false, verify that each is rejected, and compare the processed-body inventory with the intended one. Most early probes still lack a positive counterpart; this runner includes positive encodings as well as p18/p19/p25.

R-Vacuous is the proposed check. Tests for contradictions do not validate a merely false but consistent contract. Error recovery and timeouts must preserve “not checked” as a visible outcome (FC8–FC9). A generated regression suite should cover every MIR operator, terminator, coercion and annotation in the target configuration.

**Upstream:** no matching issue found (searched titles and descriptions on 27 December 2026).

<a id="fw10"></a>

### FW10. Validate the boundaries of external type models

A refinement model for an external type needs checks that every producer and mutator respects the model.

No standalone example was retained for this item; it was not rerun.

**Observed and expected.** No standalone executable reproducer was retained. R-Model asks for rejection of unspecified mutators of a modeled type. Today an unspecified atomic fetch_add is rejected incidentally because its intrinsic has no MIR; adding an intrinsic contract could remove that protection. This is source-level design analysis, not an observed accepted panic.

**Impact and workaround.** Atomic signal numbers and container content invariants depend on a closed list of operations. Raw pointers and unsafe memory operations are opaque to this proof; a claim about a floating-point byte image cannot be obtained just by annotating its result. Audit all constructors and mutators, forbid fabrication of refined values from arbitrary bytes, and keep mutable state out of supposedly stable indices.

R-Fabricate covers Pod and similar byte-producing APIs: there are 131 Pod derives in the core kernel. SemBuf’s `u16[index]` merely names a value, so its current refinement permits every bit pattern; downstream code checks the range. R-Index requires an index to depend only on state that cannot change behind a shared reference. This holds by construction for checked struct fields but is an obligation for opaque/external models. A queue length held in an atomic cannot be treated as a stable index across two reads. These model-validation wishes do not claim that Flux proves unsafe Rust or concurrent multi-object protocols.

**Upstream:** no matching issue found (searched titles and descriptions on 27 December 2026).

<a id="fw11"></a>

### FW11. Fail closed on unfamiliar effects and fatal sinks

Effect inference should explicitly classify every MIR terminator and every primitive that can stop execution.

No standalone example was retained for this item; it was not rerun.

**Observed and expected.** No small example was retained for TailCall or the default terminator case. Our reading of call_graph.rs finds that unhandled terminators are skipped; unstable `become` is rejected in checked code but TailCall is not handled in inferred dependencies. R-Other asks for a conservative error instead. R-Intrinsic and R-Sink ask for explicit sink classification.

**Impact and workaround.** Drop, assembly and abort-mode assertions demonstrate why omission is dangerous. Besides panic_fmt and panic_nounwind_fmt, the design needs abort, breakpoint, assert_*_valid intrinsics and designated OSTD exits covered. Keep an audited intrinsic table and fatal-sink inventory; reject new constructs until classified. For assembly use FS4’s contract discipline.

These are source-reviewed hardening requirements from both rule tables, not newly observed bugs. A no-MIR function is already conservative unless a trusted specification overrides it. The kernel’s extra processor-exception property must be made explicit to a verifier whose advertised property is Rust panic freedom.

**Upstream:** no matching issue found (searched titles and descriptions on 27 December 2026).

<a id="fw12"></a>

### FW12. Build configuration and reusable effect summaries

Checking should be reproducible in the shipping profile and avoid repeating unchanged library effect analysis.

No standalone example was retained for this item; it was not rerun.

**Observed and expected.** The measured cargo flux runs derived their profile from dev, leaving debug_assertions on; the verifier’s compiler was one week newer than the kernel’s. Bundled libraries and build-std must match the target and panic strategy. No packaging or profile rerun was made here.

**Impact and workaround.** Configuration differences change which checks and cfg branches exist. Effect inference repeats core/alloc work per crate; the measured annotated core-kernel run took 7.5–10.5 minutes. Use an explicit matching build profile and compiler, record configuration, and validate target-specific probes. Caching unchanged summaries would reduce repeated work.

The separate same-program gate is this design’s responsibility, not a Flux defect (G.11). There is no mechanized soundness proof for Flux’s complete Rust front end in the evidence used by this book. Toolchain upgrade cost and fully annotated kernel scaling remain unmeasured. E3’s context-effect modularity is also a design concern, discussed only in the closing paragraph.

**Upstream:** related: [#966](https://github.com/flux-rs/flux/issues/966) (open), profiling front-end work, not cross-crate effect caching or release-profile selection.

### Not bugs, but traps

These options and annotations change what the verifier is asked to prove or allowed to
assume. Their accepted panics are not all defects in the checking rules.

<a id="fw13"></a>

#### FW13. Check claims of parametricity

`assume_parametric(T)` is a trusted promise that a library operation preserves refinements of T, not a proved fact about its implementation.

Example: `prototypes/refinement-probes/p04_take_assume_parametric.rs` (excerpt).

```rust
#[cfg(flux)]
mod specs {
    use flux_attrs::extern_spec;
    #[extern_spec(core::mem)]
    #[flux::no_panic]
    #[flux::assume_parametric(T)]
    fn take<T: Default>(dest: &mut T) -> T;
}
pub struct Cfg { #[cfg_attr(flux, flux::field(usize{v: v > 0}))] pub block_size: usize }
pub fn div(cfg: &mut Cfg, bytes: usize) -> usize { let _old = core::mem::take(&mut cfg.block_size); bytes / cfg.block_size }
```

**Observed and expected.** Both versions accept the annotated take example in both modes, and its retained witness divides by zero. Without the contract, `p03_mem_take.rs` rejects. The current result is consistent with believing an explicit assumption; a useful extension would infer or validate that assumption from available MIR.

**Impact and workaround.** The round-3 specification crates have 30 such assumptions, 28 for IPC, initially absent from their ledgers. Locks, guard dereferences, Arc clone, BTreeMap access and entry, and linked lists depend on them. Record each use and check that it only moves supplied values; it must not fabricate T through Default, Clone, From, arithmetic, bytes or downcasts. Follow returned objects’ methods when they are actually called.

Evidence: `prototypes/refinement-probes/logs/p04_take_assume_parametric.runtime.log`. BTreeMap::entry can satisfy the condition while Entry::or_default does not. This is R-Param, distinct from the checker bugs FS8–FS9.

**Upstream:** related: [#549](https://github.com/flux-rs/flux/issues/549) (closed), inferred preservation through generic mutators, and [#907](https://github.com/flux-rs/flux/issues/907) (open), implicit static bounds and downcasts; neither checks assume_parametric.

<a id="fw14"></a>

#### FW14. Constants, axioms and primitive properties are assumed

Some annotations add facts to the proof without checking them against executable Rust.

Example: `prototypes/refinement-probes/p23_constant_attribute.rs` (excerpt).

```rust
#[cfg_attr(flux, flux::constant(64))]
const MAX_RT_SIG_NUM: u8 = 96;
#[cfg_attr(flux, flux::sig(fn(n: u8) -> usize{v: v < 64}))]
fn idx(n: u8) -> usize { if 1 <= n && n <= MAX_RT_SIG_NUM { (n - 1) as usize } else { 0 } }
pub fn get(map: &[u8; 64], n: u8) -> u8 { map[idx(n)] }
```

**Observed and expected.** Both modes on both versions accept the false value 64 for a Rust constant equal to 96; its retained witness panics. `p24_axiom_in_defs.rs` also accepts an axiom stating false. The expected current behavior is trust; the wish is to make that trust visible and validate claims where possible.

**Impact and workaround.** A false constant or universal axiom can invalidate many otherwise ordinary proofs. Put constant, axiom, property/properties and opaque sorts in the trust ledger. Prove machine-integer properties independently at each width; reserve ordinary checked annotations for the verified crate.

Evidence: `prototypes/refinement-probes/logs/p23_constant_attribute.runtime.log` and `p24_axiom_in_defs.runtime.log`. `defs` is not inherently harmless: its contents determine whether it introduces assumptions. The ring-buffer property and false variants are another example. R-Annot is an allow-list backed by negative probes; per-item overflow, solver and timeout options also change the trusted configuration.

**Upstream:** no matching issue found (searched titles and descriptions on 27 December 2026).

<a id="fw15"></a>

#### FW15. The whole-crate switch is also a default promise

`no-panic = true` applies a no-panic promise even to specifications or trusted items whose bodies are not checked.

Example: `prototypes/refinement-probes/p26_extern_spec_default.rs` (excerpt).

```rust
#[cfg(flux)]
mod specs {
    use flux_attrs::extern_spec;
    #[extern_spec(core::option)]
    impl<T> Option<T> {
        #[flux::sig(fn(Option<T>) -> T)]
        fn unwrap(self) -> T;
    }
}
pub fn f(x: Option<u8>) -> u8 { x.unwrap() }
```

**Observed and expected.** Both modes in the comparison accept the file; in no-panic mode an extern specification with only a signature silently promises that unwrap cannot panic. The retained runtime witness panics. This is an option/contract interaction, not a failure to honor an explicit trusted promise.

**Impact and workaround.** A signature-only extern specification can accidentally discharge all callers’ panic obligations. Trusted functions inherit the same default. Keep specifications in separate crates without the whole-crate switch, as the experiments do. Require explicit effects for trusted interfaces (R-Extern).

Evidence: `prototypes/refinement-probes/logs/p26_extern_spec_default.runtime.log`. Refinement-only acceptance is not itself a no-panic claim; the significant result here is the no-panic run.

**Upstream:** no matching issue found (searched titles and descriptions on 27 December 2026).

<a id="fw16"></a>

#### FW16. Filters select bodies and trust the rest

An include filter can make calls into excluded bodies look safe under the whole-crate default.

No standalone example was retained for this item; it was not rerun.

**Observed and expected.** The in-place module experiment found that excluded local bodies were treated as panic-free callees. Macro-generated code from external crates was also selected unexpectedly. There is no independent small filter reproducer in this comparison. A useful diagnostic would list the resulting assumed contracts and all excluded bodies.

**Impact and workaround.** A restricted module run does not prove the surrounding crate; scope mistakes can hide missing contracts. Check the whole crate and then select diagnostics for the module, keeping an inventory of trusted/ignored/excluded items and why they are excluded (R-Coverage).

Evidence moved from G.11: `prototypes/verified-modules/REPORT.md`. D.1 records the macro-filter interaction; the kernel proof also reports a filter once hiding all contracts. Ignoring a body must never be described as proving it.

**Upstream:** no matching issue found (searched titles and descriptions on 27 December 2026).

<a id="fw17"></a>

#### FW17. Conditional effects at external entry points

`no_panic_if(false)` moves an obligation to callers, which may all lie outside the checked crates.

Example: `prototypes/refinement-probes/p27_panic_condition_on_entry.rs` (excerpt).

```rust
#[cfg_attr(flux, flux::sig(fn(x: Option<u32>) -> u32))]
#[cfg_attr(flux, flux::no_panic_if(false))]
pub fn entry(x: Option<u32>) -> u32 { x.unwrap() }
```

**Observed and expected.** Both versions accept the body; its runtime witness panics on None. The conditional promise is vacuous, so this is not a plain checker bug. A boundary checker should require the promised condition at every external entry.

**Impact and workaround.** OSTD invokes handlers and kernel entry points for which no Rust caller is checked. Disallow such preconditions at external entries unless an interface contract explicitly establishes them; include the contract in the boundary inventory.

Evidence: `prototypes/refinement-probes/logs/p27_panic_condition_on_entry.runtime.log`. A vacuity warning (FW9) and an entry-point contract check solve different parts of the problem.

**Upstream:** no matching issue found (searched titles and descriptions on 27 December 2026).

<a id="fw18"></a>

#### FW18. A type invariant enlarges trusted promises

Adding an invariant to a type silently strengthens every trusted function that returns or mutates that type.

Example: `prototypes/refinement-probes/p28_invariant_on_trusted_result.rs` (excerpt).

```rust
#[cfg_attr(flux, flux::refined_by(n: int))]
#[cfg_attr(flux, flux::invariant(n > 0))]
pub struct Cfg { #[cfg_attr(flux, flux::field(usize[n]))] pub bs: usize }
#[cfg_attr(flux, flux::trusted)]
fn make() -> Cfg { Cfg { bs: 0 } }
pub fn div(bytes: usize) -> usize { let c = make(); bytes / c.bs }
```

**Observed and expected.** Both modes on both versions accept the example; its retained witness divides by zero. Flux is honoring trusted, so this is not an unchecked ordinary constructor. The desired tooling would show the enlarged assumption when the type changes.

**Impact and workaround.** An apparently local annotation can strengthen library and excluded-kernel contracts without editing their trusted line. Record trusted contracts with all invariants expanded, and re-review them after a type change (R-Excl).

Evidence: `prototypes/refinement-probes/logs/p28_invariant_on_trusted_result.runtime.log`. `prototypes/patterns/flux/book-examples/p11_trusted_mutant.rs` is also accepted on both versions despite its documented panicking growth bug: prepare promises the very bound being “proved”. In contrast, derived Default, static fabrication, generic Default/Clone, mem::swap, stricter trait implementations and broken-before-drop invariants are rejected by the retained controls. A trusted postcondition is not evidence for its own implementation.

**Upstream:** no matching issue found (searched titles and descriptions on 27 December 2026).

<a id="fw19"></a>

#### FW19. Default arithmetic is not release wrapping arithmetic

The default overflow mode can prove a statement about mathematical integers that is false for wrapping Rust arithmetic.

Example: `prototypes/flux-census/soundness-probes/overflow_add.rs` (excerpt).

```rust
extern crate external;
pub fn bad(x: u8) { if x == u8::MAX { assert!(x + 1 > x); } }
```

**Observed and expected.** Both versions accept addition, multiplication and negation probes with `-Fcheck-overflow=none`; their retained release-mode witnesses panic. Both reject all three in lazy mode. Unsigned subtraction, left shift and both casts reject in all tested modes, so those four do not demonstrate a lazy-mode improvement.

**Impact and workaround.** A release kernel intentionally permits wrapping; a no-panic result must still account for the wrapped value when it reaches an index or assertion. Set check-overflow=lazy explicitly, or use strict if proving absence of every overflow is acceptable. Keep product-target controls.

Evidence: `prototypes/flux-census/soundness-probes/overflow_{add,mul,neg}.runtime.log` and the comparison’s overflow-none rows. This is a configuration trap, not a claim that none mode implements wrapping semantics. The signed MIN/-1 division and remainder probes reject even though those operations also panic in release builds.

**Upstream:** related: [#1188](https://github.com/flux-rs/flux/issues/1188) (closed), which describes the unbounded default and the lazy alternative.

## Added by the MiniAsterinas proof

The entries below come from the [third attempt](../experiment/proof.md#three-attempts) to prove MiniAsterinas, in which we changed Flux
itself, and from the review that attacked those changes. They were tested on `94a2273` only, unmodified and with our changes. We did not
rerun them on the newest version, and we did not search the issue tracker again for them. The small programs are in
`prototypes/mini-asterinas/proof/flux/reviews/`, in `review1/`, `review2/`, `review3/` and `probes/`, each review with the request and the report. `regress.sh` in that directory checks them all. Each program that is said to be accepted was also run, and it panics.

"Our Flux" means `94a2273` with the patch `prototypes/mini-asterinas/proof/flux/flux.patch`: about 1,800 lines in ten files.

### What our Flux changes in the entries above

| Entry | Unmodified Flux | Our Flux |
|---|---|---|
| [FS2](#fs2) function pointers | accepted | a function that may panic cannot become a pointer; a call through a pointer is then taken not to panic. A pointer that comes from another crate is still believed. |
| [FS5](#fs5) closure called directly | accepted | rejected |
| [FS6](#fs6) closure cast to a function pointer | accepted | rejected |
| [FS7](#fs7) closure stored in a field | accepted | rejected |
| [FS8](#fs8) refined place lent out as `&mut dyn Trait` | accepted | rejected: the place loses its facts at the cast ([FS14](#fs14)) |
| [FS9](#fs9) shared trait object with interior mutation | accepted | rejected |
| [FC1](#fc1) unsizing `Arc` | internal error | internal error, unchanged |
| [FC3](#fc3) call through `dyn Fn` | internal error | accepted; the value that becomes the object must not panic |
| [FC4](#fc4) iterator projections | internal error | checked; the example ends with an ordinary report that `Handler::priority` may panic |
| [FW4](#fw4) methods of `dyn Any` | need a trusted helper | `is` and `downcast_ref` are resolved and checked; no trusted helper |
| [FW5](#fw5) facts about items through `iter()`, `get()`, `find()` | lost | kept, when the implementation behind the trait bound makes no items ([FW20](#fw20)) |

<a id="fs11"></a>

### FS11. The `where` clauses of an `impl` are not checked at a method call

When a method is called, Flux checks the conditions written on the method. It does not look at the conditions written on the `impl` block around it.

```rust
pub fn bad_map() -> usize {
    let a = [0u8; 3];
    let mut it = [1usize, 2].iter().map(|x| *x + 100);
    match it.next() { Some(v) => a[v] as usize, None => 0 }
}
```

**Observed and expected.** Unmodified Flux accepts it; the program indexes a three-byte array at 101. `next` is a method of `impl<B, I: Iterator, F> Iterator for Map<I, F> where F: FnMut(I::Item) -> B`.
The type `B` is an unknown for which Flux collects conditions. The only source of a condition is the clause `F: FnMut(I::Item) -> B` on the `impl`, and it is never looked at.
With no condition, the solver gives `B` the strongest answer, "no value", and everything after the call is proved. A hand-written `impl<B, F> Apply<F> where F: Fn(usize) -> B` behaves the same.

**Impact.** Every iterator chain that ends in `next`, `find`, `position`, a `for` loop and so on. We expected proofs to break when we fixed it, and none did.
Our Flux checks the clauses of the enclosing `impl` at every call.

Evidence: `probes/pp_use.rs`.

<a id="fs12"></a>

### FS12. A closure that reaches its caller through an `impl` is never checked

```rust
pub struct MyIt<F> { n: usize, f: F }
impl<F: FnMut(usize) -> usize> Iterator for MyIt<F> { /* next calls (self.f)(self.n) */ }
pub fn bad() -> usize { let a = [0u8; 3]; MyIt { n: 10, f: |x: usize| a[x] as usize }.count() }
```

**Observed and expected.** Accepted by unmodified Flux, and by our Flux before the repair. `count` demands `Self: Iterator`. That is satisfied by the `impl` above, whose own clause says what the closure is called with.
Flux checks the clause of `count` and not the clause of the `impl` that satisfies it. So the parameter `x` of the closure gets no condition, and its body is accepted for "no value".
The same happens with a blanket `impl<F: Fn(usize) -> usize> Job for F`, and when `&J(closure)` becomes a `&dyn Job`.

**Repair in our Flux.** For every trait clause of a callee, look up the `impl` that satisfies it, check its clauses at the types of the call, and go on to the `impl`s behind those, to a depth of eight.
Where no `impl` is found, where a closure becomes part of a trait object, and where a closure is returned, the closure is checked against its plain Rust signature: it must work for all arguments.

Evidence: `review1/lib/x1.rs`, `review1/b3.rs`, `review1/c5.rs`.

<a id="fs13"></a>

### FS13. The text of a string literal is passed to the solver as it is

Flux gives a `&str` literal its text as an index, for example `&str["/proc"]`. The text goes into the solver's input without any encoding.

**Observed and expected.** The solver reads a backslash as the start of an escape, so the four-byte literal `"\\x2f"` is the one character `/` to it.
It counts characters, so `"é"` has length 1 where Rust says 2. A literal with a `"` in it ends the solver's string early; that one is reported as a crash.
Unmodified Flux has no contract that uses the text, so nothing follows from it there. With a contract `str::len(&str[@s]) -> usize[str_len(s)]`, which we wrote, `[0u8; 2]["é".len()]` is accepted.

**Repair in our Flux.** A literal carries its text only if every byte is printable ASCII and is neither `"` nor `\`. A proper fix would encode the text.

Evidence: `review1/e1.rs`, `review1/e3.rs`, `review1/lib/contracts1.rs`.

<a id="fs14"></a>

### FS14. More of the same families, from the second review

The second review found these in unmodified Flux. Each program panics when it runs. Our Flux reports each of them now; the right column says how.

| Program that unmodified Flux accepts | Why | Repair in our Flux |
|---|---|---|
| `let mut v = Some(1); wipe(&mut v); v.unwrap()`, where `wipe(c: &mut dyn Clear)` sets its argument to `None` | at the cast to a trait object the place keeps its exact type (`PtrToRefBound::Identity` in `check_unsize_cast`). This is [FS8](#fs8) without a refined field: it needs no annotation at all | the reference gets the plain type of the place; a reference that already exists must point to a plain type; the same for a shared reference to a type that is not `Freeze` |
| `call(&mut \|x\| a[x])` with `call(f: &mut dyn FnMut(usize) -> u8)` | nothing relates the closure to the object's signature | every closure and function item in a value that becomes a trait object is checked against its plain signature |
| `thru(at9, \|x\| a[x])` with `fn thru<X>(p: fn(X) -> u8, x: X)` and `at9<F: Fn(usize) -> u8>` | the `where` clauses of a function that becomes a pointer or a callback are never instantiated | they are checked as at a call |
| `const TABLE: [fn(usize) -> u8; 1] = [\|x\| a[x]];` and `const U: fn(Option<usize>) -> usize = Option::unwrap;` | the initialiser of a `const`, an associated constant or an inline `const` is not checked at all | a use of a constant whose type holds a callable or a trait object is refused |
| `static LOG: fn(usize) -> u32 = usize::ilog2;` and the same in a promoted `&[..]` | these bodies are checked as "may panic", so no effect is demanded | the effect is demanded without a condition wherever a pointer or an object is made |
| `Some((C(closure), 1u8)).clone()`, where `C`'s `clone` calls the closure | the compiler's `clone` of a tuple or a closure calls the `clone` of each part | `Clone` is treated like any other trait |

Evidence: `review2/headline.rs` and `review2/g*.rs`.

<a id="fs15"></a>

### FS15. Constants, destructors and impl methods, from the third review

Again in unmodified Flux, and again each program panics when it runs.

| Program that unmodified Flux accepts | Why | What our Flux does |
|---|---|---|
| `const OPS: Ops = Ops { read: \|x\| a[x] }; (OPS.read)(9)` | the initialiser of a constant is not checked ([FS14](#fs14)); our first repair looked at type arguments and missed fields | refuses a constant unless its type is plain data at every depth; a type of the checked crate with fields, a parameter and an associated type are refused |
| `const NINE: Ix = Ix::new(9);`, where `Ix` has the invariant `n < 3` | the value gets a type that carries the invariant, and nobody checked it | the same refusal |
| `impl Drop for G<F> { #[no_panic_if(F::no_panic())] fn drop(..) }`, then `let _g = G(usize::ilog2);` | a `Drop` terminator moves the place and demands nothing; the effect inference skips it too | a destructor of the checked crate must not panic, without a condition. Drops of other crates' types stay an assumption |
| a trait method with `where F: FnOnce(usize{v: v < 3}) -> u8`, and an impl that calls `f(9)` | `trait_impl_subtyping` compares the two signatures, not their `where` clauses | refuses a refined `where` clause on a trait method or on its implementation |
| `let d: &dyn Poke = &r;` where `r: &Cell<Option<usize>>` and the impl calls `set(None)` | [FS9](#fs9) one level down: the shared reference keeps the facts about what it points to | every reference that becomes a trait object must point to a type without facts, at any depth |

The refusals are safe and blunt. The proper rules are: check constant initialisers like function bodies; treat a drop as a call of the destructor of every part;
compare the clauses of an impl method under those of the trait method.

Evidence: `review3/final.rs` and `review3/h*.rs`, `p1.rs`.

<a id="fc12"></a>

### FC12. Crashes that the kernel met

Each of these stopped the check of a kernel function with an internal error. Our Flux has a fix for each.

* **An associated type that is defined by another one.** `Filter` has `type Item = I::Item`. Normalizing `<Cloned<Filter<Values<..>, C>> as Iterator>::Item` stopped after one step and left a type that later code could not handle
  ("cannot infer substitution"). The kernel line was `values().filter(c).cloned().collect()`. Fix: keep normalizing, up to eight steps.
* **Lifetimes bound inside a projection** reached a place that expects none. Fix: erase them there.
* **Two trait objects** were compared and the comparison was not implemented. Fix: compare them, and require that the arguments of the traits are equal. Our first fix compared only the names of the traits and was unsound ([below](#what-our-own-changes-got-wrong)).
* **A closure passed as `FnOnce`** had no body of the form that the checker asked for. Fix: use the compiler's shim.
* **A `match` on a struct whose fields Flux had folded together.** Fix: unfold it first.

One program of the first reviewer, `review1/a1.rs`, ends in an internal error on our Flux ("ambiguous substitution" in the normalizer), where unmodified Flux reports it properly.
It is not accepted, but an internal error is a worse answer than a report, and it is a regression of ours. Some programs of the second reviewer with closures that return closures end in internal errors on both.

### What our own changes got wrong

A reader who wants to use our patch should know its history. Three reviews found these holes in it. All are repaired in the patch as published, except the last. The repairs of the third review have not been reviewed.

* **Facts kept through a trait bound** ([FW20](#fw20)): the first version kept them although the implementation has a callable that makes values of the type, a `Copy`, `Eq` or `Hash` bound that runs code of the program, or a `&'static T` that lets code inspect the type through `Any`.
  The second version still missed `'static` bounds that Rust derives from a struct (`struct Ctx<T: 'static>`) or from another lifetime (`&'static &'a u8` with `T: 'a`).
* **Trait objects**: the comparison looked only at the names of the traits, so `&dyn Source<u8>` with a fact about its items passed as any `&dyn Source<T>`.
* **Calls through `dyn Fn`** ([FW26](#fw26)): the rule checked that the value does not panic, not that it has no precondition. `&Option::unwrap` became a `&dyn Fn(Option<usize>) -> usize`.
  A trait with `Fn` as a supertrait was not recognised as callable.
* **Declared effects as a starting point**: a function marked `no_panic_if(cond)` was taken to be panic-free without the condition, because in the whole-crate mode every local function counts as "declared".
* **A trait method as a value**: for `apply(Div::div, &1u64, 0u64)` the effect "does not panic" was taken from the method of the impl, and the contract from the method of the trait, which has no precondition.
* **`'static` through an associated type**: the third route by which Rust derives `T: 'static` and we did not (`type Out = &'static T`). The rule now asks the compiler what each associated type in a signature resolves to, with lifetimes kept.
* **The repair for trait objects was shallow, twice**: it asked `Freeze` whether a shared reference can change its target, which looks at the top of a type only; and it removed the facts at the top of a type and left those inside a `Vec` or an `Arc`.
* **Specialization**: an `impl` without bounds can still behave differently for one type if the crate uses the unstable feature. Not repaired; we assume that code which the kernel calls with its own types does not use it.

## More wishes

<a id="fw20"></a>

### FW20. Keep facts about a type argument when the implementation cannot make values of it

Flux drops every fact about a type argument that has a trait bound. `find` is declared for `Self: Iterator`, so after `queue.iter().find(..)` nothing is known about the item, even if every item of the queue is known to lie between 1 and 64.
The rule is careful for a reason: the trait's methods could return new values. But the compiler knows which `impl` is used. If that `impl` has no way to make a value of the type, the facts can stay.

Our Flux does this. It was the change that closed the most lines, and the one with the most holes in its first version. The conditions that it needs today: the `impl` is found; the type parameter has no trait bound in it other than sizedness and lifetimes;
no callable in the `impl` returns the type; no `Copy`, `Eq` or `Hash` bound applies to a type that is not a primitive; the parameter does not sit under `'static`. We would much prefer a version of this from the authors of Flux.

<a id="fw21"></a>

### FW21. Facts about single elements of an array

`if a[0] > 64 { return } ... table[a[0]]` is rejected: Flux has one type for all elements of an array, so the test says nothing about the second read.
Ten open lines of the second attempt had this cause. We renamed the elements (`let [fd, buf, ..] = a;`), which helps the reader too, but a system call handler with an argument array is a common sight in kernels.

<a id="fw22"></a>

### FW22. `format!` and the text of strings

Flux has the solver's theory of strings behind `&str`, and almost nothing uses it. With contracts for `String::from`, `push_str`, `starts_with`, `rsplit_once` and a few more, the kernel's three "an absolute path contains a `/`" `unwrap`s are proved.
Two things are missing. `format!("/{}", rest)` is opaque, because the compiler turns the template into a byte table before Flux sees it; a model for the common case of literal pieces and `Display` of a string would cover most kernel uses.
And when a proof about text fails, the solver tends to run until the time limit, so there is no line to look at.

<a id="fw23"></a>

### FW23. Changing facts about data behind `&mut`

Flux keeps one description for data behind a `&mut` reference or a lock guard, and it must hold at all times. So "this queue has at least `n` items", where `n` shrinks as a loop takes items out, cannot be stated unless the function owns the queue.
`#[flux::sig(fn(q: &mut VecDeque[@n]) ensures q: VecDeque[n - 1])]` works for a parameter. It does not work for `guard.queue` inside a loop.
This is the one cause of open lines that we could not remove from the tool side; we rewrote the code. [FW3](#fw3) is the same wish for the simpler case of reading twice.

<a id="fw24"></a>

### FW24. Report an unknown that nothing constrains

FS5, FS6, FS7, FS11 and FS12 have one shape: Flux introduces an unknown for a type or a value, no condition on it is ever generated, and the solver picks "no value".
A check that reports "nothing was learned about this unknown" would have turned five silent holes into five errors. It may need care for code that is really unreachable.

<a id="fw25"></a>

### FW25. Contracts for functions without a body

An `extern_spec` cannot say "this function does not panic" for a function whose body is not available, such as a compiler intrinsic, in a way that the effect analysis uses.
We needed it for the comparison of two type identifiers, the last step of `dyn Any::is`. Our Flux accepts a declared effect for such a function.
In the same place, a virtual call to a method of a trait that has exactly one implementation, written for all types (`Any`), is resolved to that implementation.

<a id="fw26"></a>

### FW26. An effect on function pointers and trait objects

The [design](../design/dispatch.md) asks for an effect bound on the type of a callback. Flux has no place to write one. Our Flux uses a fixed rule instead:
a call through a `fn` pointer or a `dyn Fn` object is taken not to panic, and nothing that may panic can become such a value. That is enough for a kernel that never wants a panicking callback.
It is too strict for code that wants both kinds, and it trusts every pointer that arrives from a crate that was not checked.

<a id="fw27"></a>

### FW27. What a predicate established, after `filter`

```rust
let end = start.checked_add(len).filter(|end| *end <= TOP)?;   // Flux does not know end <= TOP
```

Flux can state the contract that is needed, with an abstract refinement and a bound on the closure:

```rust
#[flux::sig(fn[hrn q: T -> bool](Option<T>, P) -> Option<T{v: q(v)}>
            where P: FnOnce(&T[@x]) -> bool{b: b => q(x)})]
```

It is rejected with "cannot determine corresponding unrefined predicate". Flux pairs a refined bound with Rust's bound by comparing them for equality,
and Rust's bound for a closure that takes a reference is quantified over the lifetime of the reference. The same contract with a closure that takes a value is accepted.
This keeps [two lines of MiniAsterinas open](../experiment/proof.md#the-two-lines-that-are-open). The predicate of `filter` on a pair, such as `|(_, area)| area.end > addr`, would need more: a tuple has no index to state the fact on.

We tried that case in a small program after the experiment (`reviews/probes/vma.rs` and `vma2.rs`). A fact about a field can cross a call only if the field is an index of its struct.
But then Flux rejects `area.end = point` through a `&mut` reference that came out of a map ("assignment might be unsafe"): it fixes the index when it opens the reference.
If the fact is a plain type of the field instead, such as `usize{v: v <= TOP}`, the assignment is accepted, and so are lookups, range queries, iteration and construction.
Then no contract can say anything about the field, and the fact has to be tested in the function that needs it. So the two forms each do half, and the kernel needs both for the same field.

<a id="fw28"></a>

### FW28. Bitwise `!` and masks on numbers

For `addr & !(PAGE - 1)` Flux knows nothing about the result. The operator `!` on a number has no rule at all, so the mask is an unknown number,
and `&` has only the user-declared properties. For an unsigned type of N bits, `!a` is `2^N - 1 - a`, and `a & b` is at most `a` and at most `b`. Both could be built in.
That the result is a multiple of the page size needs a property of the mask, which a user can declare today, as an assumption.

### The patch at a glance

About forty changes. Six add something: the effect of a function item passed as a callback; declared effects as a starting point of the inference; the rule for `dyn Fn`;
facts through implementations (FW20); the resolution of `Any` and effects for body-less functions (FW25).
Five fix crashes (FC12). The rest close holes: seven that we met ourselves ([FS10](#fs10), FS5, FS6, FS2 at the cast, FS11, FS12, FS13), and about twenty-five from the three reviews (FS14, FS15, and the list above).
Where a hole would have needed a larger change, the patch refuses the construct.

Ghost context (E3) and ledger output (E7) are special needs of this design, not requests
to Flux’s developers as such. Ghost context connects global and thread-local facts,
guard lifetimes, nested entries and declared needs/forbids effects; ledger output ties
individual proof obligations to the audit. The current workarounds are a separate
context analysis, explicit context arguments or narrowly trusted accessors, and records
reconstructed from diagnostics and binaries. See [Required extensions and their
fallbacks](../design/verifier.md#required-extensions).
