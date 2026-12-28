# Stage 5: contracts added in the third round of the experiment.
CV=C+'convert/mod.rs'
# Conversions. `x.into()` and the `?` operator call `From::from` through a generic function of the
# library. `from_ok` says for which implementations the conversion does not panic.
out=files['flux-core']; assert out.pop()=='}\n'
decl('From::from_ok',at(CV,'pub const trait From<T>: Sized'),'#[extern_spec(core::convert)]\n#[assoc(fn from_ok()->bool { false })]\ntrait From<T>: Sized {}',note='True where the conversion is known not to panic.')
raw('}')
block('flux-core',"(core::convert)] #[assoc(fn from_ok()->bool { true })] impl<T> From<T> for T {",[m('From<T> for T',at(CV,'const impl<T> From<T> for T'),'fn from(t:T)->T;',note='The identity.')])
block('flux-core',"(core::convert)] impl<T,U:From<T>> Into<U> for T {",[m('Into::into',at(CV,'const impl<T, U> Into<U> for T'),'fn into(self)->U;',category='GEN',condition='the conversion From<T> for U is panic-free',effect='no_panic_if(<U as From<T>>::from_ok())',sig='fn(Self)->U')])
block('flux-core',"(core::result)] impl<T,E,F:From<E>> core::ops::FromResidual<core::result::Result<core::convert::Infallible,E>> for core::result::Result<T,F> {",[m('Result::from_residual',at(C+'result.rs','fn from_residual(residual: Result<!, E>) -> Self'),'fn from_residual(residual:core::result::Result<core::convert::Infallible,E>)->Self;',category='GEN',condition='the conversion of the error, From<E> for F, is panic-free',effect='no_panic_if(<F as From<E>>::from_ok())',sig='fn(core::result::Result<core::convert::Infallible,E>)->Self')])
repl('stoic-ostd-specs','#[extern_spec(ostd::mm::frame)] impl<M:ostd::mm::AnyUFrameMeta> From<Frame<M>> for ostd::mm::UFrame {','#[extern_spec(ostd::mm::frame)] #[assoc(fn from_ok()->bool { true })] impl<M:ostd::mm::AnyUFrameMeta> From<Frame<M>> for ostd::mm::UFrame {')
# take_while
block('flux-core',"(core::iter)] #[assoc(fn next_ok()->bool { <I as Iterator>::next_ok() && P::no_panic() })] impl<I:Iterator,P> Iterator for core::iter::TakeWhile<I,P> where P:FnMut(&I::Item)->bool {",[m('TakeWhile::next',at(C+'iter/adapters/take_while.rs','fn next(&mut self)'),'fn next(&mut self)->Option<I::Item>;',category='GEN',condition='the inner iterator and the predicate are panic-free; the item that ends the sequence is dropped without panicking (references and integers here)',effect='no_panic_if(<I as Iterator>::next_ok() && P::no_panic())',sig='fn(&mut Self)->Option<I::Item>')])
# The last entry of a map, and a map taken apart in key order.
merge('flux-alloc','impl<K,V,A:AllocatorClone> BTreeMap<K,V,A> {',[m('BTreeMap::last_entry',at(BT,'pub fn last_entry'),"fn last_entry(&mut self)->Option<alloc::collections::btree_map::OccupiedEntry<'_,K,V,A>> where K:Ord;",category='GEN',condition=ORD,sig=f'fn(s: &mut {MAP}[@m])->Option<alloc::collections::btree_map::OccupiedEntry<K,V,A>>[m.len > 0] ensures s: {MAP}{{v: set_subset(v.keys, m.keys) && v.len <= m.len}}',note='As first_entry.')])
block('flux-alloc',"] #[assoc(fn next_ok()->bool { true })] impl<K,V,A:AllocatorClone> core::iter::Iterator for alloc::collections::btree_map::IntoIter<K,V,A> {",[m('BTreeMap::IntoIter::next',at(BT,'impl<K, V, A: AllocatorClone> Iterator for IntoIter<K, V, A>'),'fn next(&mut self)->Option<(K,V)>;',condition='valid safe-library iterator state; freeing an emptied node does not panic')])
block('flux-alloc',"] #[assoc(fn next_ok()->bool { true })] impl<'a,K,V> core::iter::Iterator for alloc::collections::btree_map::RangeMut<'a,K,V> {",[m('BTreeMap::RangeMut::next',at(BT,"impl<'a, K, V> Iterator for RangeMut<'a, K, V>"),"fn next(&mut self)->Option<(&'a K,&'a mut V)>;",condition='valid safe-library iterator state')])
# Rounding up to a multiple: `(n + 7) & !7` written as what it means. The library function adds
# at most `rhs - 1`; the contract asks that this cannot wrap around.
merge('flux-core','impl usize {',[m('usize::next_multiple_of',at(C+'num/uint_macros.rs','pub const fn next_multiple_of'),'fn next_multiple_of(self,rhs:usize)->usize;',sig='fn(a:usize,b:usize{b > 0 && a + b <= 18446744073709551615})->usize{v: a <= v && v < a + b}',condition='the divisor is nonzero (the function panics otherwise) and the result does not wrap around')])
# A string is never longer than isize::MAX bytes (the limit of every allocation).
repl('flux-alloc','#[sig(fn(&alloc::string::String[@s])->usize[string_len(s)])]','#[sig(fn(&alloc::string::String[@s])->usize{v: v == string_len(s) && v <= 9223372036854775807})]')
# The size of an object. On x86-64 a virtual address has 48 bits, so no vector or string has more
# than 2^48 bytes. With this bound, the sum of two lengths is a valid allocation size, and the
# contract of `Vec::resize` (which panics with "capacity overflow" above isize::MAX) can be met
# where a buffer grows by the length of a name.
repl('flux-alloc','#[sig(fn(&Vec<T,A>[@n])->usize[n])]\nfn len(','#[sig(fn(&Vec<T,A>[@n])->usize{v: v == n && (T::size_of() > 0 => v <= 281474976710656)})]\nfn len(')
repl('flux-alloc','#[sig(fn(&alloc::string::String[@s])->usize{v: v == string_len(s) && v <= 9223372036854775807})]','#[sig(fn(&alloc::string::String[@s])->usize{v: v == string_len(s) && v <= 281474976710656})]')
cond('fn len(&self)->usize;\n','flux-alloc','an object has at most 2^48 bytes (x86-64 virtual addresses)') if False else None
# A range of a vector has the length of the range, as a range of a slice has. The contracts for
# `Vec` gave the result no length, so `v[a..b].copy_from_slice(..)` could not be checked.
repl('flux-alloc','#[sig(fn(&Vec<T,A>[@n], {I[@i] | <I as SliceIndex<[T]>>::in_bounds(i,n)})->_)]','#[sig(fn(&Vec<T,A>[@n], {I[@i] | <I as SliceIndex<[T]>>::in_bounds(i,n)})->&<Vec<T,A> as core::ops::Index<I>>::Output{v: <I as SliceIndex<[T]>>::output_pred(i,n,v)})]')
repl('flux-alloc','#[sig(fn(&mut Vec<T,A>[@n], {I[@i] | <I as SliceIndex<[T]>>::in_bounds(i,n)})->_)]','#[sig(fn(&mut Vec<T,A>[@n], {I[@i] | <I as SliceIndex<[T]>>::in_bounds(i,n)})->&mut <Vec<T,A> as core::ops::Index<I>>::Output{v: <I as SliceIndex<[T]>>::output_pred(i,n,v)})]')
# The length of a string slice, in the solver's theory of strings: the length of a literal is known.
merge('flux-core','impl str {',[
 m('str::len',at(C+'str/mod.rs','pub const fn len(&self) -> usize'),'fn len(&self)->usize;',sig='fn(&str[@s])->usize[str_len(s)]',note='str_len is the length function of the theory of strings; for a literal the solver computes it.'),
 m('str::as_bytes',at(C+'str/mod.rs','pub const fn as_bytes(&self) -> &[u8]'),'fn as_bytes(&self)->&[u8];',sig='fn(&str[@s])->&[u8][str_len(s)]')])
merge('flux-core','impl<T> Option<T> {',[m('Option::filter',at(C+'option.rs','pub const fn filter<P>'),'fn filter<P:FnOnce(&T)->bool>(self,predicate:P)->Option<T>;',category='GEN',condition='the predicate is panic-free; a rejected value is dropped without panicking (references here)',effect='no_panic_if(P::no_panic())',sig='fn(Option<T>[@b],P)->Option<T>{v: v => b}')])
# Text. A `String` and a `str` are indexed by their text, and the solver has a theory of strings:
# it knows the length of a literal, what a concatenation starts with, and what it contains.
ST=A+'string.rs'
block('flux-alloc',"(alloc::string)] impl core::ops::Deref for alloc::string::String {",[m('String::deref',at(ST,'impl ops::Deref for String'),'fn deref(&self)->&str;',sig='fn(&alloc::string::String[@s])->&str[s]',note='The same text.')])
block('flux-alloc',"(alloc::string)] #[assoc(fn from_ok()->bool { true })] impl<'a> From<&'a str> for alloc::string::String {",[m('String::from(&str)',at(ST,'impl From<&str> for String'),"fn from(s:&'a str)->alloc::string::String;",sig='fn(&str[@s])->alloc::string::String[s]',condition='the text is already in memory',note='The same text.')])
merge('flux-alloc','impl alloc::string::String {',[m('String::push_str',at(ST,'pub fn push_str'),'fn push_str(&mut self,string:&str);',sig='fn(s: &mut alloc::string::String[@a], &str[@b]) ensures s: alloc::string::String[str_concat(a,b)]',condition='both texts are already in memory',note='The text grows by the argument.')])
repl('flux-alloc','#[no_panic]\nfn clone(&self)->alloc::string::String;','#[no_panic]\n#[sig(fn(&alloc::string::String[@s])->alloc::string::String[s])]\nfn clone(&self)->alloc::string::String;')
# Searching a text for a pattern. `occurs(p, s)` is a condition under which the pattern `p` is
# sure to be found in the text `s`. Only one case is stated: the character `/`, in a text that
# contains "/". (The theory of strings that Flux offers has no function from a character to a
# text, so the general case cannot be written.) For every other pattern nothing is promised.
out=files['flux-core']; assert out.pop()=='}\n'
decl('Pattern::occurs',at(C+'str/pattern.rs','trait Pattern'),'#[extern_spec(core::str::pattern)]\n#[assoc(fn occurs(p: Self, s: str)->bool { false })]\ntrait Pattern: Sized {}',note='A condition under which the pattern is found; false means that nothing is known.')
raw('}')
block('flux-core',"(core::str::pattern)] #[assoc(fn occurs(c: char, s: str)->bool { c == '/' && str_contains(s, \"/\") })] impl core::str::pattern::Pattern for char {",[])
resig('flux-core','fn rsplit_once<P:core::str::pattern::Pattern>','fn(&str[@s], P[@p])->Option<(&str,&str)>{b: <P as core::str::pattern::Pattern>::occurs(p,s) => b}',note='Some if the pattern is sure to occur in the text.')
# The number of items that `collect` puts into a vector. `(0..n).map(f).collect()` is how a
# kernel makes one object per CPU; the vector then has `n` entries. Three parts:
# a `Map` knows how many items its inner iterator has left when it is made (any call that takes
# it by `&mut` forgets the number, so it is never stale); `collect` hands the number to the
# collection; a vector takes its length from it.
out=files['flux-core']; assert out.pop()=='}\n'
decl('Map',at(C+'iter/adapters/map.rs','pub struct Map<I, F>'),'#[extern_spec(core::iter)]\n#[refined_by(left:int)]\nstruct Map<I,F>;',note='left: the items that the inner iterator had left when the Map was made.')
decl('FromIterator::collected',at(C+'iter/traits/collect.rs','pub trait FromIterator<T>: Sized'),'#[extern_spec(core::iter)]\n#[assoc(fn collected(v: Self, exact: bool, n: int)->bool { true })]\ntrait FromIterator<T>: Sized {}',note='What is known about a collection made from n items; exact says that n is the true count.')
raw('}')
merge('flux-core','trait Iterator {',[m('Iterator::map',at(C+'iter/traits/iterator.rs','fn map<B, F>(self, f: F) -> Map<Self, F>'),'fn map<B,F:FnMut(Self::Item)->B>(self,f:F)->core::iter::Map<Self,F> where Self:Sized;',sig='fn(Self[@s],F)->core::iter::Map<Self,F>[<Self as Iterator>::remaining(s)]',note='Stores the iterator and the callback; calls neither.')])
repl('flux-core','#[extern_spec(core::iter)] #[assoc(fn next_ok()->bool { <I as Iterator>::next_ok() && F::no_panic() })] impl<B,I:Iterator,F> Iterator for core::iter::Map<I,F> where','#[extern_spec(core::iter)] #[assoc(fn next_ok()->bool { <I as Iterator>::next_ok() && F::no_panic() } fn finite()->bool { <I as Iterator>::finite() } fn remaining(x:core::iter::Map)->int { x.left })] impl<B,I:Iterator,F> Iterator for core::iter::Map<I,F> where')
resig('flux-core','fn collect<B:core::iter::FromIterator<Self::Item>>','fn(Self[@s])->B{v: <B as core::iter::FromIterator<Self::Item>>::collected(v,<Self as Iterator>::finite(),<Self as Iterator>::remaining(s))}',note='The collection is told how many items there are, if the iterator is one whose count is exact.')
block('flux-alloc',"(alloc::vec)] #[assoc(fn collected(v: Vec, exact: bool, n: int)->bool { exact => v == n })] impl<T> core::iter::FromIterator<T> for Vec<T> {",[])
# Switching to an address space.
merge('stoic-ostd-specs','impl VmSpace {',[m('VmSpace::activate','asterinas/ostd/src/mm/vm_space.rs:129; asterinas/ostd/src/mm/page_table/mod.rs:334','fn activate(self:&alloc::sync::Arc<VmSpace>,irq_guard:&ostd::irq::DisabledLocalIrqGuard);',category='CTX',condition='local interrupts stay disabled (the guard); the address space that was active before may be dropped here, and dropping it does not panic')])
# Comparing two type identifiers. `<dyn Any>::is` and `downcast_ref` end in this intrinsic, which
# has no body that the panic inference could look at. With this contract the two methods are
# found panic-free by inference, and the kernel no longer needs trusted helpers around them.
out=files['flux-core']; assert out.pop()=='}\n'
method('intrinsics::type_id_eq',at(C+'intrinsics/reflection.rs','pub const fn type_id_eq'),'#[extern_spec(core::intrinsics::reflection)]\nfn type_id_eq(a:core::any::TypeId,b:core::any::TypeId)->bool;',note='Compares 16 bytes.')
raw('}')
