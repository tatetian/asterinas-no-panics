# Third review: the repairs in `flux5.patch`

All programs are safe Rust. "Accepted" means: no report in the function or in a helper it uses, checked
with the generated contracts and the patched Flux. Every accepted program below was also run natively
and panics. Every checked file has a control (`ctl_oob`) that must be reported, and is.

Main evidence: `a/final.rs`. It holds 10 panicking functions (O1 to O8) and one control. The patched
Flux prints **one** report, for the control:
```
t/src/lib.rs:10:55: error[E0999]: assertion might fail: possible out-of-bounds access
```
The stock Flux also reports `bad_o6` and `bad_o7` ("may panic"), and accepts the other eight.

- `go.sh name`: builds `a/name.rs` from `s/name.rs`, checks it with the contracts, runs each `bad_*` natively.
- `lib/chk.sh $PWD/a/x.rs`, `lib/chk-stock.sh $PWD/a/x.rs`: the check alone, patched or stock.
- Logs are in `out/` and `out-stock/`.

"New" = the patched Flux accepts, the stock Flux reports or crashes. "Old" = both accept.

## Verdicts

| Item | Verdict |
|---|---|
| 1 (N1) `unsize_source` | right for `&mut`, 19 variations reported. INCOMPLETE for shared references (O1) |
| 2 (N2, N3, N10, N14) opening callables | holds at casts and returns. INCOMPLETE for a trait method used as a value (O7) |
| 3 (N4) `declared_no_panic` | SOUND for calls, no counterexample. Drops are never checked (O4) |
| 4 (N5) `check_item_clauses` | SOUND, no counterexample. The clauses of an *impl method* are a separate hole (O5) |
| 5 (N6) constants | INCOMPLETE: a callable in a struct field or behind an associated type (O2), and invariants (O3) |
| 6 (N7) unconditional effect demands | SOUND, no counterexample |
| 7 (N8) `params_under_static` | INCOMPLETE: associated types (O6). "Errs on the side of static" is not true |
| 8 (N9) `Clone` | right. `Copy` has a similar gap that I could not use end to end (see "Latent") |
| 9 (N11 to N13) `collect`, `extend` | 24 building routes tried, all reported. `Vec::push` and `extend_from_slice` are wrong for zero-sized items (O8) |
| B: `Pin`, `Rc`/`Arc` of trait objects, generic associated types | no wrong acceptance |
| B: trait method of another crate as a value | UNSOUND for `&u64` division (O7), otherwise reported |
| D: contracts | 51 read: 47 true, 3 false for zero-sized items, 1 false in general (`join`) |

## Findings, by severity

### O1 (old). A shared reference that hides interior mutability
```rust
impl Poke for &Cell<Option<usize>> { fn poke(&self) { self.set(None) } }
pub fn bad_o1() -> usize { let c = Cell::new(Some(1usize));
    { let r = &c; let d: &dyn Poke = &r; d.poke(); } c.into_inner().unwrap() }
```
Accepted; panics with "called `Option::unwrap()` on a `None` value". Also accepted (`a/h3.rs`, `a/n2.rs`,
`a/q1.rs`): the `Cell` in `Vec<Cell<_>>`, `Box<Cell<_>>`, `Arc<Cell<_>>`, `(&Cell<_>, u8)`, `[&Cell<_>; 1]`, and
in a struct `Sh<'a, T>(&'a Cell<T>)`. Reported: `Cell` itself, and a struct that holds one directly.

Cause: `unsize_source` asks `is_freeze`. That test is shallow: a reference, a `Vec`, a `Box` and an `Arc`
are all `Freeze`, whatever they point to.

Fix: drop the `Freeze` test and always demand `unrefined(T) <: T` for a shared reference. If that costs
kernel proofs, allow only types without any interior mutability at any depth (a list of plain types).

### O2 (old). A callable in a field of a constant
```rust
pub struct Ops { pub read: fn(usize) -> u8 }
pub const OPS: Ops = Ops { read: |x| { let a = [0u8; 3]; a[x] } };
pub fn bad_o2() -> u8 { (OPS.read)(9) }
```
Accepted; panics with "index out of bounds: the len is 3 but the index is 9". This is the usual form of
a driver table. Also accepted (`a/h1.rs`, `a/p1.rs`): `usize::ilog2` in the field, a `&'static dyn Fn` field,
`Option<Ops>`, an associated constant `&'static [Ops]` used by a generic function, a `static` that is
initialized from the constant, and `const V: Self::F` with `type F = fn(usize) -> u8`.

Cause: the test in `check_constant` uses `cst_ty.walk()`. It visits type arguments, not the fields of a
struct, and it does not see through `T::F` or a type parameter.

Fix: check the initializers of constants like those of statics. That also repairs O3. The cheap
alternative, a walk through all fields that refuses projections and parameters, repairs O2 only.

### O3 (old). A constant that breaks an invariant or a field type
```rust
#[refined_by(n: int)] #[invariant(n < 3)] pub struct Ix { #[field(usize[n])] pub n: usize }
impl Ix { #[sig(fn(usize[@n]) -> Ix[n] requires n < 3)] pub const fn new(n: usize) -> Ix { Ix { n } } }
pub const NINE: Ix = Ix::new(9);
pub fn bad_o3() -> u8 { let a = [0u8; 3]; let b = NINE; a[b.n] }
```
Accepted; panics. `Ix::new(9)` in a function body or a `static` is reported. Also accepted: `const { Ix { n: 7 } }`,
and a refined field without an invariant (`bad_o3b`; `a/h2.rs`).

Cause: the initializer is not checked, but the value gets a type that carries the invariant. The comment
in `check_constant` ("it cannot panic when the kernel runs") is true and not enough.

Fix: as for O2, check the initializers.

### O4 (old). Drops have no effect check
```rust
impl Drop for E { #[no_panic_if(false)] #[sig(fn(&mut Self))]
    fn drop(&mut self) { let _ = self.0.ilog2(); } }
pub fn bad_o4() -> usize { let _d = E(0); 0 }
```
Accepted; panics. More natural is a guard `G<F: Fn(usize) -> u32>(F)` whose `drop` calls the callback, with
`no_panic_if(F::no_panic())`: `let _d = G(usize::ilog2);` is accepted (`bad_o4b`).

Cause: `TerminatorKind::Drop` in `checker.rs` (line 737) only moves the place. `callees_in_body` in `flux-opt`
skips `Drop` as well. A `drop` without a condition is safe, because its body is checked. A `drop` with a
precondition is reported at the impl (`a/h7.rs`).

Fix: refuse a condition on `Drop::drop`. Better: treat a drop as a call of the `drop` of every part.

### O5 (old). The `Fn` clause of an impl method is not compared with that of the trait
```rust
pub trait With { #[no_panic_if(F::no_panic())]
    #[sig(fn(&Self, F) -> u8 where F: FnOnce(usize{v: v < 3}) -> u8)]
    fn with<F: FnOnce(usize) -> u8>(&self, f: F) -> u8; }
impl With for X { /* sig: where F: FnOnce(usize) -> u8 */  { f(9) } }
pub fn gn<T: With>(t: &T) -> u8 { t.with(|x| { let a = [0u8; 3]; a[x] }) }
pub fn bad_o5() -> u8 { gn(&X) }
```
Accepted; panics. The other direction is accepted too: the impl assumes more about the callback's result
than the trait promises (`a/h8.rs`, `bad_impl_clause_out`). `X.with(..)` without the generic is reported.

Cause: `trait_impl_subtyping` (`compare_impl_item.rs`) compares the two signatures, not their `where` clauses.

Fix: after the comparison, check the clauses of the impl method under the clauses of the trait method.

### O6 (rule old, end to end new). `'static` through an associated type
```rust
impl<T: 'static> Proj for W<T> { type Out = &'static T; }
pub fn forge<T>(_c: Option<<W<T> as Proj>::Out>, mut y: T) -> T {
    if let Some(r) = (&mut y as &mut dyn Any).downcast_mut::<usize>() { *r = 99; } y }
pub fn bad_o6() -> u8 { let a = [0u8; 3]; a[forge(None, 1usize)] }
```
Accepted; panics with index 99. The stock Flux reports `downcast_mut` as "may panic", and nothing else.

Cause: `params_under_static` reads the signature as written (`skip_norm_wip`). Rust also takes implied bounds
from the normalized types, and `Out` is `&'static T`.

Fix: visit the normalized signature and impl header too; or count every parameter under a projection as static.

### O7 (new). A trait method as a value, when the impl has a precondition
```rust
pub fn app2<X, Y, R, H: Fn(X, Y) -> R>(g: H, x: X, y: Y) -> R { g(x, y) }   // no_panic_if(H::no_panic())
pub fn bad_o7() -> u64 { app2(Div::div, &1u64, 0u64) }
```
Accepted; panics with "attempt to divide by zero". The stock Flux reports `app2` as "may panic".

Cause: `fn_item_no_panic` resolves `Div::div` to the impl for `&u64`, whose contract says `no_panic` (C0101). The
precondition `b > 0` is in the same contract, but `check_fn_trait_clause` uses the signature of the *trait* method,
which has none. Effect and precondition come from two different contracts. `Rem::rem` on `&u64` (C0102) is accepted and panics
too (`a/r1.rs`). `Index::index` on `Vec`, slice and `BTreeMap`, and `IndexMut::index_mut`, end in an internal error.

Fix: use the resolved impl method for both the effect and the signature. Also check each `extern_spec` of an impl
method against the contract of the trait method, as is done for local impls.

### O8 (old, contract). Zero-sized items
`let mut v = vec![(); usize::MAX]; v.push(());` is accepted and panics with "capacity overflow". The same holds for
`resize(usize::MAX, ())` followed by `push`, and `extend_from_slice` (`a/j6.rs`). `push` also claims a length of 2^64, which
contradicts the invariant of `Vec`, so the code after it is accepted unchecked (`bad_after_push2` in `a/r1.rs`; that code is never
reached, because `push` has already panicked).
Fix: `requires T::size_of() > 0 || n < usize::MAX`. `VecDeque::push_back` already asks for `size_of() > 0`.

### O9 (old, contract). `[T]::join`: "the pieces are in memory, so the total fits" is false
Pieces can share memory. `vec![&z[..]; 1 << 30].join(&0u8)` with an 8 GiB `z` panics with "capacity overflow" (run natively on this
31 GB machine). The contract C0357 has no precondition (`ok_join` in `a/q1.rs` is accepted). The checked form that I
also ran uses zero-sized items (`a/p3.rs`, `bad_join`). Fix: state it as an assumption about the size of the data, not as a fact.

### Conditions that exist only as text (known kind, as N13; old)
About 170 of the 311 numbered contracts name a condition; some of these are also in the formula. The others
are not checked, and a violation gives no report. All of these are accepted and panic (`a/j6.rs`, `a/p3.rs`):
- `[Duration::MAX; 2].iter().sum::<Duration>()`: the text says "S is a primitive integer";
- `Er.to_string()` and `format!("{}", Er)` with a `Display` that returns `Err`;
- `Vec::clone`, `str::parse`, `BTreeMap::insert` where the `clone`, `from_str`, `cmp` of the program is itself marked
  `no_panic_if(false)`.

The last line is the worst: the program says that the function may panic, and the contract ignores it.
Fix: use associated refinements (`clone_ok`, `cmp_ok`, `sum_ok`), false by default, as was done for `from_ok`.

## Latent: rules that look wrong, with no end-to-end case found

- `Copy` is still in the list of `check_impl_behind`, and `Copy` brings `Clone`. `dup(&closure)` with
  `T: Copy` and a captured `C(|x| a[x])` is not reported at the call (`a/h4.rs`, `bad_copy_clo`). Only the effect report on
  `t.clone()` inside `dup` saves it. Remove `Copy` for tuples, arrays and closures.
- With `hidden`, `open_callables_in` ignores opaque types and projections (`T::F` with a refined `Fn` clause). In
  `a/p2.rs` the cast itself is not reported; the report is in the impl of the trait.

## Tried and correctly reported

- Item 1 (`a/j2.rs`, `a/k2.rs`): tuple field, whole tuple, `&mut &mut`, reborrow, array, `Vec`, `&strg` parameter, unsized struct
  tail, upcast, `&mut` out of `Box`, `Option`, struct, `Vec`, `iter_mut`; in a loop; in a closure; refined fields.
  `Box`, `Rc`, `Arc`, `Pin` to a trait object: always an internal error, never silent.
- Item 2 (`a/j3.rs`, `a/m3.rs`): closures in `Option`, array, tuple; returned function items; a refined callable parameter passed on by value,
  by reference, in a struct, or returned; a pointer in a struct; constructors with refined fields as values.
- Item 3 (`a/m1.rs`): default bodies, overrides, generic callers, closures and recursion under `no_panic_if(false)`.
- Associated refinements whose trait default is `true` and whose impl says `false`, seen through `dyn` and `impl Trait` (`a/h6.rs`).
- Item 7 (`a/i2.rs`): `'static` from an impl header, from the return type, from an array of references.
- Item 9 (`a/n1.rs`): `repeat`, `repeat_n`, `chain`, `zip`, `rev`, `flat_map`, `step_by`, `enumerate`, `skip`, `Box<[T]>`, `VecDeque`, `String`,
  `extend`, `reserve`, `insert`, `remove`, `drain`, `split_off`, unordered `BTreeMap` ranges. (Five of these did not panic in my native run:
  the map was empty, one `collect` stopped early, one ran out of time. The reports are still right for the general case.)
- Trait methods as values: `Div::div` and `Rem::rem` on `usize`, `Add::add` on `Duration`, `TryInto::try_into` (`a/j1.rs`).
- Closures called through `&f`, a tuple, `Option`, an array, `Vec`, another closure, a generic identity (`a/k3.rs`). `&&f` and `Box`: internal error.
- Arithmetic (`a/j4.rs`): `MIN / -1`, `MIN % -1`, division by zero, wrapping before an index, casts.
- Generic associated types, chains of associated types, `Pin::set` (`a/m2.rs`).
- Writes to a `Cell` through a generic bound or a closure (`a/q1.rs`, `a/n2.rs`).
- The old programs `g1` to `g13`, `x1` to `x3`, `contracts1`: every one is reported, some in a helper, except `bad_spec` and
  `bad_btree_ord`, as the brief says.

Internal errors counted as "not accepted": the casts above, `Index::index` as a value, `&&f`, a boxed closure, `plain9(&f)` for a parameter `f`,
and `thru(at9, closure)` from the second review (now a crash in the solver encoding).

## D. Contracts read against the library source

I read each function itself, and not always every function that it calls.

True, under the stated conditions (47): `Option::{ok_or, and_then, or_else, ok_or_else, map_or, get_or_insert_with, get_or_insert, filter}`;
`Result::{unwrap, map_err, and_then}`; `Try::branch` for `Result` and `Option`; slices: `first, last, first_chunk, split_at, split_at_mut,
strip_suffix, copy_from_slice, chunks_mut`; `ChunksMut::next`; `slice::Iter::position`; `TryFrom<&[T]>` for arrays;
`usize::{checked_add, checked_sub, checked_mul, checked_div, saturating_add, saturating_sub, is_power_of_two}`; `u64::{saturating_mul, div_ceil}`;
`Ord::min`; `RangeInclusive::{new, contains}`; `Enumerate::{next, fold}`; `Chain::try_fold`;
`Vec::{truncate, pop, resize}`, `vec![x; n]`; `VecDeque::{pop_front, remove}`; `BTreeMap::{first_key_value, retain}`.

Two notes. `RangeInclusive::contains` is wrong for a range that was used as an iterator, but every such use forgets the
bounds. `div_ceil` is exact, because the formula is over the integers and cannot wrap.

False for zero-sized items (3): `Vec::{push, extend_from_slice}`, and `slice::Iter::bounded` (this one is stated as an assumption;
`bad_iter_zst` in `a/j6.rs` panics). False (1): `[T]::join` (O9).

## Does the kernel use these forms?

I only searched the text of `mini-flux/kernel/src`; I did not run the kernel check. There is no constant of a struct type (the only
one is `const _: ()`), and there is no `no_panic_if` on a `drop`; three types implement `Drop`. The one refined `Fn` clause
is on `File::stream_io`, which is not a trait method. I saw two casts of a shared
reference to a trait object, both in `sched.rs`: `&SchedulerImpl` in `init` and `&RunQueue` in `local_rq_with`. Both types have no type parameter,
so the cast has no fact to lose. Implicit casts are easy to miss. So I expect no kernel result to depend on O1 to O7. This is inferred, not verified.

## Order of repair

1. O2 and O3: check the initializers of constants. One change, two findings, very common Rust.
2. O1: remove the `Freeze` test.
3. O4: refuse conditions on `drop` now; follow drop glue later.
4. O7: one resolved item for effect and signature.
5. O5: compare the `where` clauses.
6. O6: visit normalized types.
7. O8, O9, and the text conditions.

## E. Is review converging?

Partly. The counts are 11, 14 and 9 findings. The repairs hold: no old program came back, and the findings now
need rarer code. But O1, O2, O6 and O7 are gaps in repairs from this round, and three of them share one pattern: a
test on the *syntax* of a type that has to see through fields, references or projections. O4 and O5 are in code that no review
had looked at. A fourth round would very likely find more. Review finds holes; it does not bound them.

What I would do instead, in this order:

1. **Coverage by construction.** Take the list of bodies that the compiler generates code for (its mono-item collector), and
   demand that each local one was checked. Demand that each call edge, each drop glue edge and each cast to a pointer or object has
   a recorded obligation. This finds N6, O2, O3 and O4 without a reviewer.
2. **A vacuity check.** Ask the solver at each block and call whether `false` is provable. All "unknown became `false`" findings
   (F1, F2, F6, F7, N3, N5) show up there. Expected dead code goes on a list.
3. **Refuse by default.** Turn "ignored" lists into lists of what is understood. Then add a lint that restricts the kernel to that subset.
4. **Random testing against the compiler.** Generate small safe programs from templates (container x callable x cast x trait form), run them, and
   compare "accepted" with "panics". All three reviews did this by hand. Seed it with the three sets of programs.
5. **Contracts as run-time checks.** Turn each contract into an assertion and run it on boundary values, zero-sized types included.

## Not done

- I did not run the kernel check, and did not build a repaired Flux.
- Not tested: own implementations of `Fn`, async code, specialization, a `Drop` of a type from another crate that can panic.
- The normalizer change and the erasure of escaping regions got only indirect tests (`a/m2.rs`, chains of associated types).
- `sole_blanket_impl_method` and the rest of `flux-opt`: read, not attacked again.
- The text conditions were sampled, not listed one by one. The contracts of `ostd_extra.py` were not looked at.
