# Stage 6: the repairs that the round-3 review asked for.
#
# `collect` can panic with "capacity overflow". `Vec::from_iter` asks the iterator how many items
# it will give at least (the lower size hint) and allocates room for that many. If the number
# times the size of an item is above isize::MAX, the allocation panics. The contract of round 3
# said only in a comment that the number is small; `(0..usize::MAX).map(f).collect()` shows that
# it need not be. Now it is a precondition.
#
# `bounded()` says of an iterator type that its lower size hint is at most 2^48. It is false
# unless stated. It is stated for iterators over data in memory (their items exist, and the
# address space holds 2^48 bytes), and for adapters whose hint is 0 or no more than that of the
# iterator inside. A range is not bounded; for it the count is known exactly (`finite()`), and
# the precondition asks for a count of at most 2^48.
#
# `fits(bounded, exact, n)` is what a collection asks of the iterator. The default asks for the
# bound. `Result<V, E>` asks for nothing: it hands `V` an iterator whose lower hint is 0.
# `from_iter_ok()` says that building the collection does not panic otherwise; false unless stated.
SMALL='no slice, vector or deque of more than 2^48 zero-sized items is iterated'
N48='(bounded || (exact && n <= 281474976710656))'
# Room for the items is reserved in advance: 2^48 items must stay below isize::MAX bytes. So an
# item is smaller than 32 KiB. This is a precondition, not an assumption.
FITS_T=f'T::size_of() < 32768 && {N48}'
def bound(crate,needle,expr):
    hits=[i for i,p in enumerate(files[crate]) if needle in p and '#[assoc(' in p and 'extern_spec' in p and 'DoubleEndedIterator for' not in p]
    assert len(hits)==1,(needle,len(hits)); i=hits[0]
    files[crate][i]=files[crate][i].replace('#[assoc(',f'#[assoc(fn bounded()->bool {{ {expr} }} ',1)
repl('flux-core','#[assoc(fn finite()->bool { false })]\n','#[assoc(fn finite()->bool { false })]\n#[assoc(fn bounded()->bool { false })]\n')
INNER='<I as Iterator>::bounded()'
for needle,expr in [
    ("impl<'a,T> Iterator for Iter<'a,T> {",'true'),
    ('Iterator for core::iter::Map<I,F>',INNER),
    ('Iterator for core::iter::Filter<I,P>','true'),
    ('Iterator for core::iter::FilterMap<I,F>','true'),
    ('Iterator for core::iter::TakeWhile<I,P>','true'),
    ('Iterator for core::iter::Enumerate<I>',INNER),
    ('Iterator for core::iter::Take<I>',INNER),
    ('Iterator for core::iter::Skip<I>',INNER),
    ('Iterator for core::iter::Cloned<I>',INNER),
    ('Iterator for core::iter::Copied<I>',INNER),
    ("Iterator for core::str::Split<'a,P>",'true'),
    ("Iterator for core::str::RSplit<'a,P>",'true'),
    ("Iterator for core::str::Chars<'a>",'true'),
    ("Iterator for core::str::SplitWhitespace<'a>",'true'),
    ("Iterator for core::slice::IterMut<'a,T>",'true'),
    ('Iterator for core::array::IntoIter<T,N>','true')]: bound('flux-core',needle,expr)
for needle in ["btree_map::Iter<'a,K,V>","btree_map::Keys<'a,K,V>","btree_map::Values<'a,K,V>","Iterator for alloc::collections::btree_map::Range<'a,K,V>",
               "btree_map::IterMut<'a,K,V>","Iterator for alloc::collections::btree_map::IntoIter<K,V,A>","Iterator for alloc::collections::btree_map::RangeMut<'a,K,V>",
               'Iterator for alloc::vec::IntoIter<T,A>',"vec_deque::Iter<'a,T>"]: bound('flux-alloc',needle,'true')
out=files['flux-core']; assert out.pop()=='}\n'
decl('Iterator::bounded',at(C+'iter/traits/iterator.rs','fn size_hint(&self)'),'',condition=SMALL,
    note='bounded(): the lower size hint of the iterator is at most 2^48. Stated for iterators over data in memory and for adapters whose hint is 0 (filter, filter_map, take_while, split) or at most that of the inner iterator.')
raw('}')

FI='<B as core::iter::FromIterator<Self::Item>>'; IT='<Self as Iterator>'
repl('flux-core','#[assoc(fn collected(v: Self, exact: bool, n: int)->bool { true })]\n',
     '#[assoc(fn collected(v: Self, exact: bool, n: int)->bool { true })]\n#[assoc(fn fits(bounded: bool, exact: bool, n: int)->bool { false })]\n#[assoc(fn from_iter_ok()->bool { false })]\n')
repl('flux-core',f'#[no_panic_if({IT}::next_ok())]\n#[sig(fn(Self[@s])->B{{v: {FI}::collected(v,{IT}::finite(),{IT}::remaining(s))}})]\nfn collect<',
     f'#[no_panic_if({IT}::next_ok() && {FI}::from_iter_ok())]\n#[sig(fn(Self[@s])->B{{v: {FI}::collected(v,{IT}::finite(),{IT}::remaining(s))}} requires {FI}::fits({IT}::bounded(),{IT}::finite(),{IT}::remaining(s)))]\nfn collect<')
e=next(e for e in ledger if e['function']=='Iterator::collect'); e['condition']='next is panic-free; the collection is one whose from_iter is known not to panic (from_iter_ok); the iterator promises at most 2^48 items (bounded), or its exact count is at most 2^48; an item is smaller than 32 KiB (checked through fits). '+SMALL
repl('flux-alloc','#[assoc(fn collected(v: Vec, exact: bool, n: int)->bool { exact => v == n })] impl<T> core::iter::FromIterator<T> for Vec<T> {',
     '#[assoc(fn collected(v: Vec, exact: bool, n: int)->bool { exact => v == n } fn from_iter_ok()->bool { true } fn fits(bounded: bool, exact: bool, n: int)->bool { '+FITS_T+' })] impl<T> core::iter::FromIterator<T> for Vec<T> {')
def OK(fits): return '#[assoc(fn from_iter_ok()->bool { true } fn fits(bounded: bool, exact: bool, n: int)->bool { '+fits+' })] '
def impl(crate,header,name,src,condition):
    global out
    out=files[crate]; assert out.pop()=='}\n'
    decl(name,src,header+' {}',category='GEN',condition=condition,note='from_iter_ok: building the collection from an iterator does not panic.')
    raw('}')
impl('flux-alloc','#[extern_spec(alloc::collections)] '+OK(FITS_T)+'impl<T> core::iter::FromIterator<T> for alloc::collections::VecDeque<T>','VecDeque::from_iter',at(A+'collections/vec_deque/mod.rs','impl<T> FromIterator<T> for VecDeque<T>'),SMALL)
# The pairs are collected into a vector and sorted. A pair is smaller than 3 * 8 KiB. The library's sort panics if the order is not total.
impl('flux-alloc','#[extern_spec(alloc::collections)] '+OK(f'K::size_of() < 8192 && V::size_of() < 8192 && {N48}')+'impl<K:Ord,V> core::iter::FromIterator<(K,V)> for alloc::collections::BTreeMap<K,V>','BTreeMap::from_iter',at(BT,'impl<K: Ord, V> FromIterator<(K, V)> for BTreeMap<K, V>'),ORD+', and it is a total order: the pairs are sorted, and the sort of the library panics for an order that is not total; '+SMALL)
impl('flux-alloc','#[extern_spec(alloc::string)] '+OK(N48)+'impl core::iter::FromIterator<char> for alloc::string::String','String::from_iter(char)',at(A+'string.rs','impl FromIterator<char> for String'),SMALL)
impl('flux-core','#[extern_spec(core::result)] #[assoc(fn fits(bounded: bool, exact: bool, n: int)->bool { true } fn from_iter_ok()->bool { <V as core::iter::FromIterator<T>>::from_iter_ok() })] impl<T,E,V:core::iter::FromIterator<T>> core::iter::FromIterator<Result<T,E>> for Result<V,E>','Result::from_iter',at(C+'result.rs','impl<T, E, V: FromIterator<T>> FromIterator<Result<T, E>> for Result<V, E>'),'none')
ledger[-1]['note']='Hands the inner collection an iterator whose lower size hint is 0 and stops at the first Err; it is as panic-free as the inner collection.'

# The number of CPUs is stored in a u32.
resig(K,'fn num_cpus()->usize;','fn()->usize{v: v == num_cpus() && v <= 4294967295}',note='Reads a u32.')

# `extend` reserves room for the lower size hint of its argument before it takes an item, like
# `collect`. The vector may hold 2^48 items already, so an item is smaller than 16 KiB.
IIB='<<I as core::iter::IntoIterator>::IntoIter as core::iter::Iterator>::bounded()'
for item in ['T',"&'a T"]:
    repl('flux-alloc',f'#[sig(fn(&mut Self,I))]\nfn extend<I:core::iter::IntoIterator<Item={item}>>(&mut self,iter:I);',
         f'#[sig(fn(&mut Self,I) requires {IIB} && T::size_of() < 16384)]\nfn extend<I:core::iter::IntoIterator<Item={item}>>(&mut self,iter:I);')
for name in ['Vec::extend','VecDeque::extend']:
    e=next(e for e in ledger if e['function']==name)
    e['condition']=e['condition'].replace('the items are bounded by data already in memory','the argument promises at most 2^48 items (bounded) and an item is smaller than 16 KiB, both checked; '+SMALL)


# Third review of the verifier (O8). A vector of zero-sized items costs no memory, so "memory is
# abundant" does not bound its length, and `push` at usize::MAX items panics with "capacity
# overflow". The same holds for `extend_from_slice`. Both now ask for items with a size.
repl('flux-alloc','#[sig(fn(s: &mut Vec<T,A>[@n], T) ensures s: Vec<T,A>[n+1])]\nfn push(','#[sig(fn(s: &mut Vec<T,A>[@n], T) requires T::size_of() > 0 ensures s: Vec<T,A>[n+1])]\nfn push(')
repl('flux-alloc','#[sig(fn(s: &mut Vec<T,A>, &[T]) ensures s: Vec<T,A>)]\nfn extend_from_slice(','#[sig(fn(s: &mut Vec<T,A>, &[T]) requires T::size_of() > 0 ensures s: Vec<T,A>)]\nfn extend_from_slice(')
for needle in ['\nfn push(&mut self,value:T);','\nfn extend_from_slice(']:
    cond(needle,'flux-alloc','the item type has a size (checked): a vector of zero-sized items can reach usize::MAX items')
# Third review (O9). The reason that the ledger gave for `join` was false: the pieces can be
# the same piece many times, so that they are in memory does not bound their total length.
def recond(needle,crate,text):
    """Replaces the condition in words of a declaration, in the ledger and in the generated comment."""
    parts=files[crate]; hits=[i for i,p in enumerate(parts) if p.startswith('// C') and needle in p]; assert len(hits)==1,(needle,len(hits)); i=hits[0]
    lines=parts[i].rstrip('\n').split('\n'); e=next(e for e in ledger if e['id']==lines[0][3:8]); e['condition']=text
    lines[0]=f"// {e['id']}: {e['source']}. {e['condition']}. {e['note']}".rstrip(); parts[i]='\n'.join(lines)+'\n'
recond('fn join<Separator>','flux-alloc','the total length of the joined pieces fits in isize. This is an assumption about the data and is not checked: the pieces may share memory, so that they exist does not bound their sum')
