# Review of round 3: `refine_through_impls`, the `where`-clause fix, stage5 contracts

All programs below are safe Rust. "Accepted" means that Flux printed no report for the marked
function. `runtime.rs` runs 11 of them natively (the ones marked R); all 11 panic. Files are in
`review1/`.

- `run.sh f.rs` checks a file without contracts, with the patched and the stock Flux. It hides "may panic" reports.
- `lib/chk.sh lib/x.rs` checks a file with a private copy of the generated contracts, patched Flux.
  It hides nothing, so "accepted" there means accepted end to end.

## Verdicts

| Question | Verdict |
|---|---|
| 1.1 rule `refine_through_impls` | UNSOUND (F1, F3, F4; F5 needs specialization) |
| 1.2 clauses skipped by `clause_is_ignored` | UNSOUND: `Fn*` (F1), `Copy`, `Eq`, `Hash` (F3). `Sized`, `MetaSized`, `Tuple`, `Destruct`: no problem found |
| 1.3 top-level index | SOUND (one inaccurate comment) |
| 1.4 `HoleKind::ClosedPred` | SOUND |
| (extra) `Dynamic` case of `Sub::btys`, same patch | UNSOUND (F2) |
| 2 fix in `check_call` | right for direct calls, INCOMPLETE (F6, F7, F8) |
| 3 contracts | `str::len` / `str::as_bytes` UNSOUND (F9), `rsplit_once` with `occurs` UNSOUND (F10), `collect` has an unchecked condition (F11); the rest SOUND under the stated conditions |

"New" = the patched Flux accepts, the stock Flux reports or crashes. "Old" = stock accepts too.

## Findings, by severity

### F1 (new, R). A parameter that the impl fixes only through an `Fn*` clause
```rust
pub trait Step { fn step(self) -> Self; }
pub struct Acc<T, F> { v: T, f: F }
impl<T, F: FnMut(T) -> T> Step for Acc<T, F> {
    fn step(self) -> Self { let Acc { v, mut f } = self; Acc { v: f(v), f } } }
pub fn go<S: Step>(s: S) -> S { s.step() }
pub fn bad() -> usize { let a = [0u8; 3]; a[go(Acc { v: 1usize, f: |_x: usize| 100 }).v] as usize }
```
Patched: accepted (`r1_state.rs`). Stock: "possible out-of-bounds access". Also accepted end to end
with the contracts and correct `no_panic_if` annotations (`lib/x2.rs`, `bad_acc`, `bad_acc_plus`).
The same call without the generic function, `Acc{..}.step()`, is reported, thanks to the part 2 fix.

Cause: the `Fn*` clause is ignored, so `T` counts as unbounded and gets a hole. `T` is not
parametric here: the closure makes new values of `T`. Nobody checks the clause `F: FnMut(T) -> T` of
the *impl* at the inferred `T`, because `check_call` only sees the callee's clause `S: Step`.
The variant with an associated type (`a1.rs`) is caught only because the normalizer crashes with
"ambiguous substitution".

Fix: a parameter that occurs in an `Fn*` clause of the impl (arguments or output) must get the
default refinement; or instantiate the impl's clauses with the refined arguments and pass them to
`check_fn_trait_clause`, recursively. The second also repairs F6.

### F2 (new, R). Trait objects: only the names of the traits are compared
```rust
pub trait Src<T> { fn get(&self) -> T; }
pub fn take<T>(x: &dyn Src<T>) -> T { x.get() }
pub fn bad(k: &K) -> usize { let a = [0u8; 3]; let d: &dyn Src<usize> = k; a[take(d)] as usize }
```
Patched: accepted, zero reports (`a2.rs`; with contracts `lib/x1.rs`). Stock: internal compiler
error, i.e. not accepted. Also accepted: `fn nxt<T>(x: &mut dyn Iterator<Item = T>) -> Option<T>`
(`a2b.rs`), a struct field `&'a dyn Src<T>` behind a trait bound (`a2c.rs`), a method of
`H<'a, T> { it: &'a mut dyn Iterator<Item = T> }` (`c7.rs`).

Cause: patch 8 weakened the comparison in `(BaseTy::Dynamic, BaseTy::Dynamic)` to `def_id`s. The
hole for `T` occurs only inside the object type, gets no lower bound and becomes `false`; all code
after the call is accepted. The comment "rustc has already checked that the types agree" is true of
the plain types, not of the refinements.

Fix: compare the generic arguments of trait predicates and the arguments and term of projection
predicates invariantly (after erasing bound regions); if the shapes do not match, report an error.

### F3 (new, R; an old form exists). `Copy` brings `Clone`, `Eq` brings `PartialEq`, `Hash` can write
```rust
pub trait Tr {}  pub struct W<T>(T);  impl<T> Tr for W<T> {}
impl Clone for W<usize> { fn clone(&self) -> Self { W(99) } }
impl Copy for W<usize> {}
pub fn dup<I: Tr + Copy>(i: &I) -> I { i.clone() }
pub fn bad() -> usize { let a = [0u8; 3]; a[dup(&W(1usize)).0] as usize }
```
Patched: accepted (`c3.rs`, `lib/x2.rs`). Stock: reported. Stock ignores `Copy` too, but the bound
`Tr` made `I` unrefined; the new rule looks only at `Tr` and forgets the second bound. So "`None` if
more than one trait" does not hold: ignored traits are not counted. With `I: Copy` alone the stock
Flux is wrong as well (`bad_dup0`). The same happens one level down: `impl<T: Copy> Get for D<T>`
that calls `self.0.clone()` (`a3.rs`, `bad_copy_impl`: patched accepts, stock reports).

`Eq`: `struct C<T>(Cell<T>)`, `impl PartialEq for C<usize>` whose `eq` does `self.0.set(99)`,
callee `fn same<T: Tr + Eq>(a: &T) -> bool { a == a }`; afterwards `a[c.0.get()]` is accepted
(`c4z.rs`, `bad_eq2`: new). With `T: Eq` or `T: Hash` alone it is old (`bad_eq`, `bad_hash`).

Fix: in `param_bounds` and in the impl loop of `refine_through_impls` count `Copy`, `Eq`, `Hash` as
ordinary traits. To keep precision, let them pass when the plain type is a primitive.

### F4 (new, R). `'static` that the impl gets without writing it
```rust
impl<T> Get for &'static T { fn get(self) -> Self {
    let n: &'static usize = &99;
    match (n as &'static dyn Any).downcast_ref::<T>() { Some(x) => x, None => self } } }
pub fn call<G: Get>(g: G) -> G { g.get() }
pub fn bad() -> usize { let a = [0u8; 3]; let r: &'static usize = &1; a[*call(r)] as usize }
```
Patched: accepted. Stock: reported (`c2.rs`). Rust derives `T: 'static` from the impl header (an
implied bound), so `predicates_of` has no such clause and the test for `'static` misses it. A plain
`fn plain<T>(x: &'static T) -> &'static T` has the same hole in stock. `struct S<T: 'static>(T)` is
safe, because its constructor already forgets the facts (`a3.rs`).

Fix: no hole for a parameter that occurs under a `'static` reference in the self type of the impl
(or in the inputs of the callee), or in an ADT that declares `T: 'static`.

### F5 (new for bounded parameters, old otherwise, R). Specialization
`impl<T> Conv for T { default fn conv(self) -> Self { self } }`, `impl Conv for usize { .. 99 }`,
`impl<T> Get for W<T> { fn get(self) -> Self { W(self.0.conv()) } }`: patched accepts
`a[call(W(1usize)).0]`, stock reports (`d1.rs`, `lib/x2.rs`). A body without any bound can still branch
on the type. `ostd` enables `min_specialization`, though a search found no `default fn` in it.
Record it as an assumption, or refuse the crate feature. The standard library's specializations
are assumed to agree with the general version.

### F6 (old, R). Closures that nobody checks because the `Fn*` clause is one impl away
```rust
pub struct MyIt<F> { n: usize, f: F }
#[assoc(fn next_ok() -> bool { F::no_panic() })]
impl<F: FnMut(usize) -> usize> Iterator for MyIt<F> { /* next calls (self.f)(self.n) */ }
pub fn bad() -> usize { let a = [0u8; 3]; MyIt { n: 10, f: |x: usize| a[x] as usize }.count() }
```
Accepted end to end with the contracts (`lib/x1.rs`, `bad_count`). The callee has the clause
`Self: Iterator`; the clause of the impl behind it is never instantiated. The parameter `x` of the
closure has no lower bound, becomes `false`, and the body is accepted unchecked. Likewise:
`fn go<T: Job>(t: T)` with `J(closure)`, a blanket `impl<F: Fn(usize) -> usize> Job for F`
(`b3.rs`), and `&J(closure) as &dyn Job` (`c5.rs`, `bad_dyn_job`).

This is the main gap in the part 2 fix: it handles the impl of the method that is called, not
impls that are used to *satisfy a clause*.

Fix: when a clause `τ: Trait` is discharged by an impl, check that impl's clauses too, recursively,
also at casts to `dyn Trait`. A cheap safety net: if a closure's type is built and its template
never meets an `Fn*` clause or a direct call, check its body with unrefined parameters.

### F7 (old, R). Closure cast to a function pointer: body unchecked
```rust
pub fn call_ptr(f: fn(usize) -> usize) -> usize { f(9) }
pub fn bad() -> usize { call_ptr(|x| { let a = [0u8; 3]; a[x] as usize }) }
```
Accepted, zero reports, patched and stock (`b5.rs`, `lib/x1.rs`). `CastKind::ClosureFnPointer` returns
`refine_default(to)` and never relates the closure's template to it. A table
`static T: [fn(usize) -> usize; 1] = [|x| ..]` is accepted as well (`e7.rs`).
Fix: call `check_fn_subtyping(template, default signature)`, as `ReifyFnPointer` does.

### F8 (old). No panic effect on calls through function pointers
```rust
pub fn bad(k: &str) -> usize { let f: fn(&str, usize) -> (&str, &str) = str::split_at; f(k, 9).0.len() }
```
Accepted end to end; the direct call `k.split_at(9)` is reported as "may panic" (`lib/x3.rs`,
`bad_ptr_noncontract` and `ctl_noncontract`). The effect check in `check_call` is inside
`if let Some(callee_def_id)`, and a call through a pointer passes `None`. Functions *with* a
precondition are caught at the cast (`Option::unwrap` is reported).
Fix: demand `no_panic` at the two casts to `fn` pointers, as was done for `dyn Fn`.

### F9 (new contract, R). `str::len`, `str::as_bytes`: `str_len` counts characters, not bytes
`"é".len()` is 2 and `"漢字".len()` is 6, but `[0u8; 2]["é".len()]` and `[0u8; 3]["漢字".len()]` are
accepted (`e1.rs`; with the generated contracts `lib/contracts1.rs`). Backslashes are wrong too: the
two-byte literals `"\\n"` and `"\\\\"` are accepted as an index into `[0u8; 2]` (`e3.rs`), because the
text goes to the solver without escaping and is read as an escape sequence.
A literal that contains `"` crashes fixpoint, which is reported, but it is an injection.

Fix: in `check_const_val` give a literal its index only if every byte is printable ASCII and is
neither `"` nor `\`; otherwise leave it unrefined. That repairs F10 as well.

### F10 (new contract, R). `rsplit_once` / `Pattern::occurs`
`"\\x2f".rsplit_once('/').unwrap()` is accepted (`lib/contracts1.rs`, `bad_escape`). The text is
`\x2f`, four characters without a slash; the solver reads it as `/`. The contract itself is right
for `'/'`; the encoding of the literal is wrong. The control `"ab"` is reported.

### F11 (condition not checked, R). `Iterator::collect` can panic with "capacity overflow"
`(0..usize::MAX).map(|i| i).collect::<Vec<usize>>()` is accepted (`lib/contracts1.rs`, `bad_capacity`).
The library calls `Vec::with_capacity(upper)`, which panics if `n * size_of::<T>() > isize::MAX`.
The contract only says in a comment that the count "is bounded by data already in memory", which is
false for a `Range`. `Vec::with_capacity(n)` with an unknown `n` is reported, so the two contracts
disagree. The probe `ok_collect(n: usize)` in `probe/tree/collect.rs`, listed as "must be accepted",
panics for `n = usize::MAX`. The contract also covers any `B: FromIterator`, including a
hand-written one that panics.
Fix: now that `finite` and `remaining` exist, add a precondition through an associated refinement of
`FromIterator` (for `Vec<T>`: `exact => n * T::size_of() <= isize::MAX`), and an opt-in
`from_iter_ok()`, default false.

## Part 1: when the rule is sound

The argument is unary parametricity with dictionaries. Let the callee be `∀I. Tr(I) ⇒ σ(I)`, and
`I = K<T̄>` by `impl<T̄> Tr for K<T̄> where C`. Interpret each `Tᵢ` as the values that satisfy its unknown
`kᵢ`. The body of the impl is itself a term of type `∀T̄. C ⇒ Tr(K<T̄>)`, so its methods preserve `k̄`,
and so does the callee, which reaches values of `T̄` only through them. Supertraits and item bounds
add nothing: Rust must derive them for all `T̄` from `C`. This needs:

- A1. Every clause in `C`, and every other bound on `I`, is absent, is handled by the recursion, or
  holds *at the refined types*. Broken by the skipped clauses: F1, F3.
- A2. No branch on types: no `Any` (F4), no specialization (F5), `unsafe` code that is parametric.
- A3. Subtyping relates every occurrence of `T̄` in `K<T̄>`. Broken for trait objects: F2.
- A4. The index of `K<T̄>` is dropped, because methods change it. Holds.

With F1 to F4 repaired and A2 for specialization and `unsafe` written down, I believe the rule.

Tried and correctly reported: impls for `&T`, `&mut T`, `(A, B)`, `[T; N]`, `Option<T>` with a nested
bound; a parameter that occurs twice; two objects exchanged through `&self` (`Cell`) or `&mut`; a
write through `I::O`; an associated type with the item bound `Default`; blanket `impl<T> Tr for T`;
`fn() -> T` fields; closures that change a captured variable (`c4.rs`, `c4z.rs`, `d3.rs`, `e6.rs`).

**1.3, top-level index.** SOUND. For a blanket `impl<T> Tr for T` the parameter *is* the whole type
and does keep its index, contrary to the comment ("in particular the type itself keeps none"). That
is still right, because such an impl is parametric in the whole type, under A1 and A2.

**1.4, `ClosedPred`.** SOUND. The unknown gets fewer arguments (the innermost binder and the variables in
scope at the call). That makes it weaker, never stronger, and the innermost binder always exists.

**`Downcast` against a folded struct (patch 9).** No wrong acceptance found: mutation before sharing,
through `&mut`, and a join of two paths were all reported (`d2.rs`). Not analysed beyond that.

## Part 2: other places

| Place | Result |
|---|---|
| clauses of a trait as parent, default methods | SOUND: `Self: Trait<B, F>` mentions all parameters of the trait, so none gets a hole (`b1.rs`). The comment gives a weaker reason |
| `impl Trait` in argument position | SOUND, same path as generics (`e6.rs`) |
| struct with an `Fn*` bound on the struct | SOUND, checked at the constructor (`c5.rs`) |
| struct without that bound, clause only on the impl | UNSOUND through a trait bound or a `dyn` cast: F6 |
| calls through function pointers, casts | UNSOUND: F7, F8. The result type is right (`b4.rs`) |
| trait objects | UNSOUND: F2 |
| impl used to satisfy a clause | UNSOUND: F1, F6 |
| `Fn*` clause whose self type is `&F`, `Box<dyn Fn>`, `&dyn Fn` or an opaque type | UNCLEAR, below |

**`check_fn_trait_clause` ends in `_ => {}`.** For `fn ap<B, F: Fn(usize) -> B>(f: F) -> B`, the calls
`ap(&closure)`, `ap(&dyn_fn)`, `ap(boxed)`, `ap(&f)` with `f: F`, and `ap(mk())` with `mk() -> impl Fn` leave
`B` without a lower bound; the index after the call is accepted (`b2.rs`, `b2o.rs`). The body of
`|x| a[x + 100]` passed as `&f` is accepted too. In no-panic mode I found no end-to-end case: `F::no_panic()`
is false for these types, so `map(mk2())` is reported as "may panic", and `map(&f)` ends in an
internal error (`lib/x1.rs`). The protection is accidental and disappears once `F::no_panic()` is
extended to references. Make the default arm an error.

## Part 3: contracts of stage5

| Contract | Verdict |
|---|---|
| `usize::next_multiple_of` | SOUND. `v = a` or `a + (b - a % b)`, so `a <= v < a + b`; the bound on `a + b` excludes wrapping |
| `Vec::len`, `String::len` <= 2^48 | SOUND as a platform assumption (4-level paging). False with 57-bit addresses; tie it to the target. Zero-sized elements are excluded correctly (tested) |
| `Vec` range index, `&` and `&mut` | SOUND. Same predicates as for slices; ranges without a contract cannot be proved |
| `str::len`, `str::as_bytes` | UNSOUND: F9 |
| `String`: `Deref`, `From<&str>`, `push_str`, `Clone` | SOUND, if allocation succeeds; they inherit F9 through literals |
| `Pattern::occurs`, `rsplit_once` | contract right, encoding UNSOUND: F10 |
| `Iterator::map`, `Map::remaining` | SOUND. `next`, `next_back` and any other `&mut` use forget `left` (tested) |
| `collected` for `Vec` | length exact for all iterators with `finite()`: `slice::Iter`, `Range<usize>`, `Range<i32>`, and `Map` over these. An empty or reversed range gives 0. Effect: F11 |
| `Option::filter` | SOUND if dropping the rejected value does not panic |
| `TakeWhile::next` | SOUND under the same condition on drop |
| `From::from_ok`, `Into::into`, `Result::from_residual` | SOUND. Default false; the blanket impls only forward to `From::from` |
| `BTreeMap::last_entry` | SOUND. `None` exactly for an empty map; an emptied map keeps an empty root, for which `left_kv` fails |
| `btree_map::IntoIter::next`, `RangeMut::next` | SOUND under the stated conditions; `Ord` is not called |

The conditions about drops, the allocator and user impls are only comments; Flux does not check them.

## Order of repair

1. F2 and F9/F10: small local changes.
2. F1, F3, F4: make `param_bounds` strict; then rerun the kernel check, as results may change.
3. F7, F8: function pointers. The kernel passes `save` and `restore` as function pointers
   (`process/mod.rs:183`), so F8 concerns it directly.
4. F6: recursive check of impl clauses.
5. F11.

I did not measure which kernel results depend on these holes.
