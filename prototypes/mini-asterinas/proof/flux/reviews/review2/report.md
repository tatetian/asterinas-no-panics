# Second review: the repairs in `flux4.patch` and stage 6

All programs are safe Rust. "Accepted" means: no report in the function, checked end to end with the
generated contracts and the patched Flux. Every "accepted" program below was also run natively, and
it panics (except `bad_mut_dyn_data2` in `a/g7.rs`, which takes an argument and was not run). Every file has a control (`ctl_oob` or another `ctl_*`) that must be reported. This matters:
one front-end error makes Flux skip the whole file, and then everything looks accepted.

Main evidence: `a/headline.rs`. It holds 12 panicking functions (N1 to N8) and one control. The patched
Flux prints **one** report, for the control (`out/headline.log`).

- `t.sh a/x.rs`: check with contracts, verdict per function, native run.
- `lib/chk-stock.sh a/x.rs`: the same contracts with the stock Flux (`out-stock/`).

"New" = the patched Flux accepts, the stock Flux reports or crashes. "Old" = both accept.

## Verdicts

| Item | Verdict |
|---|---|
| 1 string literals | SOUND, no counterexample |
| 2 arguments of trait objects | the repair is right; but casts *to* a trait object are UNSOUND (N1, N2, N3) |
| 3 function pointers | right for a cast in a function body; INCOMPLETE: `const`, `static`, promoted values (N6, N7), generic functions (N5) |
| 4 `Copy`, `Eq`, `Hash` | SOUND, no counterexample |
| 5 implied `'static` | INCOMPLETE (N8) |
| 6 `check_impl_behind`, `open_closure` | right for closures behind a bound; INCOMPLETE: `&mut dyn` (N3), function items (N2, N5), caller parameters (N10), built-in `Clone` (N9), function items below depth 8 (N14) |
| 7 `collect` | `bounded()` is right everywhere; item size and lawful `Ord` unchecked (N12, N13); `extend` has the old hole (N11) |
| 8 normalizer | no problem found (read only) |
| 9 `sole_blanket_impl_method` | SOUND, except with specialization in a later crate |
| C: seeding of declared functions in `flux-opt` | UNSOUND (N4) |
| C: `dyn Fn` effect rule | INCOMPLETE (N2, N7, N10) |
| C: `check_direct_closure_call`, `Downcast` | no wrong acceptance found |

## Findings, by severity

### N1 (old). `&mut x as &mut dyn Trait` keeps all facts about `x`
```rust
impl Clear for Option<usize> { fn clear(&mut self) { *self = None; } }
pub fn wipe(c: &mut dyn Clear) { c.clear() }
pub fn bad_n1() -> usize { let mut v = Some(1usize); wipe(&mut v); v.unwrap() }
```
Accepted. No closure, no generics, no annotation: this is ordinary code. Also accepted for `usize`, a
struct field, `Vec`, a parameter `d: &mut D<usize>`, `D(&mut i)` (`a/g7.rs`, `a/g8.rs`), and
`slice::Iter` as `&mut dyn Iterator` (`a/g10.rs`). The same calls without `dyn` are reported.

Cause: `check_unsize_cast` calls `ptr_to_ref(.., PtrToRefBound::Identity)`, so the place keeps its exact
type. Then it returns `refine_default(dst)` and never relates the two. The method behind the object may
write any value of the plain type.

Fix: for a `&mut` source, the bound must be the default refinement of the plain type; for a source that
is already a `&mut T`, require `T` and the default to be equal in both directions. For `&T`, do the same
if `T` has interior mutability. (My `Cell` tests are reported, but so is their harmless control
`ok_cell`, so they say nothing.)

### N2 (new). A function item with a precondition becomes a `dyn Fn`
```rust
let f: &dyn Fn(Option<usize>) -> usize = &Option::unwrap; f(None)
```
Accepted; the stock Flux crashes. The same holds for a local function with `x < 3` (`a/g11.rs`).
The new effect rule asks `genv.no_panic(Option::unwrap)`, which is true, but the contract also has a
precondition, and nobody checks it. `open_closures_in` looks at closures only.
`J(pre)` as `&dyn Job` loses the precondition too (`a/g1.rs`); there, only the effect report in the impl
of `Job` saves the result.

Fix: open function items, function pointers and callable parameters like closures: check their signature
against the unrefined one. The effect test must ask for "no panic without a condition".

### N3 (old). A closure behind `&mut dyn FnMut` is not opened
```rust
pub fn call(f: &mut dyn FnMut(usize) -> u8) -> u8 { f(9) }
pub fn bad_n3() -> u8 { let a = [0u8; 3]; call(&mut |x| a[x]) }
```
Accepted: the body of the closure is not checked. Cause: `open_closures_in` runs on the type of the
operand. For `&mut local` this is a strong pointer (`TyKind::Ptr`), which holds a path and no type, so no
closure is found. The conversion to a reference happens later, inside `check_unsize_cast`.
Fix: open the closures after that conversion.

### N4 (new). Functions that say they may panic are taken not to panic
```rust
#[no_panic_if(false)] #[sig(fn(usize) -> u32)] pub fn may_panic(x: usize) -> u32 { x.ilog2() }
pub fn bad_n4() -> u32 { may_panic(0) }

#[no_panic_if(F::no_panic())] #[sig(fn(F) -> u32)] pub fn at0<F: Fn(usize) -> u32>(f: F) -> u32 { f(0) }
pub fn bad_n4b() -> u32 { at0(usize::ilog2) }
```
Both accepted; the stock Flux reports both. Also accepted: a trait method with `no_panic_if(Self::ok())`
where `ok()` is false (`a/g6.rs`, `bad_trait_may`). So `no_panic_if` on a local function has no
effect on its callers.

Cause: `declared_no_panic` uses `genv.no_panic(def_id)`. In the crate-wide mode this is true for every
local item, also for one with a condition. The inferred answer `WillNotPanic` is then *or*-ed with the
condition in `check_call`. The body is checked only under the condition, so nobody reports the panic.

Fix: seed only functions whose `fn_sig(..).no_panic()` is trivially true. Use the same test in the
propagation loop, and for a `FnDef` in `check_unsize_cast`.
The kernel has one such function, `File::stream_io`. Its two calls pass closures, which are checked, so I
expect no change there.

### N5 (reify form old, callback form new). `where` clauses of a function item are never checked
```rust
pub fn thru<X>(p: fn(X) -> u8, x: X) -> u8 { p(x) }
pub fn bad_n5() -> u8 { thru(at9, |x: usize| [0u8; 3][x]) }          // at9<F: Fn(usize) -> u8> calls f(9)

pub struct D<F: Fn(usize) -> u8>(F);                                  // Drop calls (self.0)(9)
pub fn bad_n5b() -> usize { let _d = Some(|x: usize| [0u8; 3][x]).map(D); 0 }
```
Accepted. The stock Flux accepts the first, and reports the second as "may panic". Also accepted:
`app(at9, closure)` and `app(go, J(closure))` with `go<T: Job>` (`a/g2.rs`).
Cause: `check_fn_subtyping` with `SubFn::Poly` instantiates the signature, not the clauses. The cast
to a function pointer has the same gap.
Fix: at both places instantiate `predicates_of` (own and parent) and run the same code as `check_call`:
non-closure clauses, `check_fn_trait_clause`, `check_impl_behind`.

### N6 (old). Bodies of `const` items are not checked at all
```rust
pub const TABLE: [fn(usize) -> u8; 1] = [|x| { let a = [0u8; 3]; a[x] }];
pub fn bad_n6() -> u8 { TABLE[0](9) }
pub const UNWRAP: fn(Option<usize>) -> usize = Option::unwrap;
pub fn bad_n6b() -> usize { UNWRAP(None) }
```
Accepted. So are an associated `const`, an inline `const { |x| .. }` and a `const` of type
`&dyn Fn` (`a/g3.rs`). The driver (`callbacks.rs`, `check_def`) handles `Fn`, `AssocFn` and `Static`;
constants fall into `_ => ()`. Closures in `static` initializers are checked, and reported.
Fix: check the initializers of constants, associated constants and inline constants like statics. A
cheaper fix: refuse a constant whose type contains a function pointer, a closure or a trait object.

### N7 (pointer form old, `dyn` form new). No effect check in `static` and in promoted values
```rust
pub static LOG: fn(usize) -> u32 = usize::ilog2;
pub fn bad_n7() -> u32 { LOG(0) }
pub fn bad_n7b() -> u32 { let t: &'static [fn(usize) -> u32; 1] = &[usize::ilog2]; t[0](0) }
```
Accepted. Also `static SD: &(dyn Fn(usize) -> u32 + Sync) = &usize::ilog2`, which is new (`a/g3.rs`).
Cause: `check_static` and `promoted_fn_sig` build a signature with `no_panic = false`, and the new check
is `fn_sig.no_panic() => ..`, so it holds trivially.
Fix: at casts to pointers and to `dyn Fn`, demand the effect without looking at the enclosing signature.

### N8 (function form old, impl form new). `T: 'static` that comes from other implied bounds
```rust
pub struct Ctx<T: 'static>(PhantomData<T>);
pub fn forge<T>(_c: Option<&Ctx<T>>, mut y: T) -> T {
    if let Some(r) = (&mut y as &mut dyn Any).downcast_mut::<usize>() { *r = 99; } y }
pub fn bad_n8() -> u8 { let a = [0u8; 3]; a[forge(None, 1usize)] }
```
Accepted. `params_under_static` sees only `&'static` and `dyn .. + 'static`. Rust also derives `T: 'static`
- from a struct in the signature that declares it (above);
- from `T: 'a` with `'a: 'static`, written or implied by `&'static &'a u8` (`a/g4.rs`,
  `bad_region_static`, `bad_region_static4`);
- in the header of an impl: `impl<T> Get for (W<T>, PhantomData<S<T>>)` with `S<T: 'static>`
  (`a/g4.rs`, `bad_impl_static`). The stock Flux reports this one.

Fix: ask rustc for the implied outlives bounds of the inputs or of the impl header, and test whether
`T: 'static` follows. Simpler and stricter: count `T` as bounded if it occurs in an argument of a struct
whose parameter has a `'static` bound, or if any region other than a free one can be `'static`.

### N9 (old). `Clone` of tuples and closures is not "the compiler's own"
```rust
impl<F: Fn(usize) -> usize + Copy> Clone for C<F> { fn clone(&self) -> Self { let _ = (self.0)(9); C(self.0) } }
let s = Some((C(|x: usize| { let a = [0u8; 3]; a[x] as usize }), 1u8)); let _ = s.clone();
```
Accepted (`a/g5.rs`; also for a closure that captures a `C`). The control without the tuple is reported.
The compiler's `clone` of a tuple calls `clone` of each field, which is user code.
Fix: remove `Clone` from the list, or go on with `Field: Clone` for each field and each captured variable.
`Copy`, `Sized`, `Tuple`, `Destruct`, `Unpin` and auto traits run no code; they are rightly in the list.

### N10 (first form new, second old). A local subtrait of `Fn`, and callable parameters
```rust
pub trait MyFn: Fn(usize) -> u32 {}   impl<F: Fn(usize) -> u32> MyFn for F {}
let d: &dyn MyFn = &usize::ilog2; d(0)
```
Accepted (`a/g9.rs`, also with a precondition). The call goes through `dyn MyFn` and is taken not to panic,
but the cast looks only for `Fn*` itself among the predicates. The parameter form: `f: F` with
`F: Fn(usize{v < 3}) -> u32` in the `sig`, then `&f as &dyn MyFn`, then `d(9)` (`a/g10.rs`, `bad_outer`).
Fix: search the supertraits too, and open parameters as in N2.

### N11 (old, contract). `extend` has the hole that `collect` had
`v.extend(0..usize::MAX)` for `Vec<usize>` is accepted and panics with "capacity overflow" (`a/g4.rs`).
Fix: the same `fits` precondition for the `Extend` contract of `Vec` and `VecDeque`. The calls to
`extend` that I saw in the kernel take iterators over data in memory.

### N12 (contract). The size of an item is assumed, not checked
`(0..140737488355328usize).map(|_| [0u8; 1048576]).collect::<Vec<[u8; 1048576]>>()` is accepted and
panics (`a/g5.rs`). Items of 32 KiB or more are excluded only in a comment. Fix: let `fits` for `Vec<T>` ask for
`n * T::size_of() <= isize::MAX`, as `with_capacity` does.

### N13 (contract). `BTreeMap::from_iter` sorts, and the sort panics if `Ord` is not a total order
Accepted, and it panics natively (`a/g12.rs`, `bad_btree_ord`). The stated condition is only "`Ord` of the
key is panic-free". Fix: say "lawful" in the condition, or ask for `<K as Ord>::exact()`.

### N14 (new, contrived). Function items below depth 8
`go(N(N(..N(J(pre))..)))` with ten wrappers is accepted (`a/g6.rs`); with three it is reported. Past the
limit only closures are opened. The fix of N2 covers it.

## B. The parametricity rule

The argument of the first review still stands: the body of the impl has the type
`forall T. C => Tr(K<T>)`, so its methods preserve any predicate on `T`, and so does the callee.
Its conditions are now:
- A1, all clauses hold at the refined types: **met** as far as I can see. `Fn*` clauses are checked by
  `check_impl_behind`, or the parameter is blocked. Both functions resolve the impl in the same way and
  stop at the same depth. `Copy`, `Eq`, `Hash` count except for primitive types.
- A2, no branch on types: **broken** by N8. Specialization and `unsafe` stay assumptions.
- A3, subtyping relates every occurrence of `T`: met inside trait objects now. The cast to a trait
  object breaks it (N1); that hole does not need the rule.
- A4, the index of the type itself is dropped: holds.

With N8 repaired I believe the rule.

## Tried and correctly reported

- Closures through `Option`, arrays, `Vec`, tuples (`PartialEq`), two impls, an associated type (`I::O: Job`),
  `IntoIterator::Item`, a trait parameter (`W: With<F>`), `impl Trait` arguments, a caller's own `T: Job`, a
  default method, a constructor with `T: Job`.
- Closures called from `Drop`, `Deref`, `Add`, `Display` (through `format!`), `PartialEq`, `Clone`.
- Closures in closures, returned from closures, moved into closures, passed to closures. Some of these end
  in an internal error (`bad_clo_ret2`, `bad_clo_go`, `bad_box_closure`), which counts as a report.
- `Acc { v, f }` through two wrappers, with `FnMut(T) -> T`, `FnMut(&mut T)`, a function item, a
  `&dyn Fn(T) -> T` field and a `fn(T) -> T` field.
- `dyn Sub<T>` with a supertrait `Src<T>`, `dyn Src<T> + Send`, `dyn Fn(T) -> T`.
- `Box<dyn Fn>`: every cast from `Box` ends in "unsupported unsize cast".
- `Downcast`: five forms of "mutate, share, read a field, capture" (`a/g9.rs`).
- Literals in `const`, `static` and patterns; literals with `//`, `%`, `;`, `{}`, `'`, `|`, `#`.
- The programs of the first review in `lib/`: only `bad_spec` (F5) is still accepted, as the brief says.

`open_closure`: the unrefined signature is the weakest one. Inputs get their default type, also under
`&mut`, and the output of the template must fit the default. I found no counterexample.

Item 7, `size_hint` read in the library: `filter`, `filter_map` and `take_while` give 0; `skip` and `take` give at most
the inner hint; `map`, `enumerate`, `cloned` and `copied` pass it on; `Chars` gives `len/4` rounded up.

Item 9: an extra impl in a later crate can only be for an unsized type, and an unsized value cannot become
this trait object. A negative impl that overlaps the blanket impl is refused by coherence.
I argued this; I did not test it.

## Order of repair

1. N1: shortest program, no annotation needed, most likely in real code.
2. N4: a regression, and a small change.
3. N2, N3, N10, N14: one change, "open every callable, after the pointer is turned into a reference".
4. N6, N7: constants, statics, promoted values.
5. N5: clauses of function items.
6. N8, N9.
7. N11, N12, N13: contracts.

## Not done

- I did not run the kernel check, and I do not know if a kernel result depends on these holes. A text
  search found no callable in a `const` or `static` of the kernel, and no visible cast of a local to `&mut dyn`;
  implicit casts are easy to miss.
- Not tested: async closures and coroutines, `Pin`, `Rc`/`Arc` of trait objects, traits with generic
  associated types, implementations of `Fn` for own types.
- N1 for shared references with interior mutability: open, see above.
- Item 8 and the erasure of escaping regions: read, not attacked.
- Pointers to a trait method of another crate whose default body does not panic but whose override does:
  not tested.
- The contracts from before stage 6 were looked at only where a finding led there.
