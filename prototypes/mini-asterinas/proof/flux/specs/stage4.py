# Stage 4: corrections after the second review of the contracts (a reviewer who had not written
# them compared the 108 new and changed contracts with the library sources and ran the real
# functions). Each correction names the finding.
def cond(needle,crate,extra):
    """Adds a condition in words to the ledger entry of a declaration."""
    parts=files[crate]; hits=[i for i,p in enumerate(parts) if p.startswith('// C') and needle in p]; assert len(hits)==1,(needle,len(hits)); i=hits[0]
    lines=parts[i].rstrip('\n').split('\n'); e=next(e for e in ledger if e['id']==lines[0][3:8])
    e['condition']=(extra if e['condition']=='none' else e['condition']+'; '+extra)
    lines[0]=f"// {e['id']}: {e['source']}. {e['condition']}. {e['note']}".rstrip(); parts[i]='\n'.join(lines)+'\n'
def repl(crate,old,new,count=1):
    n=0
    for i,p in enumerate(files[crate]):
        if old in p: files[crate][i]=p.replace(old,new); n+=p.count(old)
    assert n==count,(old,n)
# The set of keys is a set of refinement indices. It follows insertions and removals only if equal
# indices mean equal keys (`exact`: the integer types). For other keys the set is now unknown after
# a change. (Finding: a key ordered by one field and refined by another.)
repl('flux-alloc','{v: v.keys == set_difference(m.keys, set_singleton(<K as Borrow<Q>>::key(q))) && ','{v: (<K as Ord>::exact() => v.keys == set_difference(m.keys, set_singleton(<K as Borrow<Q>>::key(q)))) && ')
repl('flux-alloc','{v: v.keys == set_union(set_singleton(k), m.keys) && ','{v: (<K as Ord>::exact() => v.keys == set_union(set_singleton(k), m.keys)) && ')
# `position` consumes elements, so the number that is left is not what it was.
repl('flux-core','#[sig(fn(&mut Iter<T>[@n],P)->Option<usize{v: v < n}>)]','#[sig(fn(s: &mut Iter<T>[@n],P)->Option<usize{v: v < n}> ensures s: Iter<T>)]')
# A range with two bounds is in order if its start is not above its end. The contract compared the
# refinement indices, which is the comparison of the values only for `exact` types. (Finding: two
# byte vectors of the same length.)
repl('flux-core','#[assoc(fn ordered(r: Self)->bool { false })] trait RangeBounds<T:?Sized> {','#[assoc(fn ordered(r: Self)->bool { false })] #[assoc(fn one_sided()->bool { false })] trait RangeBounds<T:?Sized> {')
for r in ['RangeTo','RangeToInclusive','RangeFrom','RangeFull']:
    for i,p in enumerate(files['flux-core']):
        k='->bool { true })] impl<T> ops::RangeBounds<T> for ops::'+r+'<T> {'
        if k in p: files['flux-core'][i]=p.replace(k,'->bool { true })] #[assoc(fn one_sided()->bool { true })] impl<T> ops::RangeBounds<T> for ops::'+r+'<T> {')
repl('flux-alloc','R{r: <R as core::ops::RangeBounds<T>>::ordered(r)})','R{r: <R as core::ops::RangeBounds<T>>::ordered(r) && (<R as core::ops::RangeBounds<T>>::one_sided() || <T as Ord>::exact())})',count=2)
# Growing a queue of zero-sized values panics with "capacity overflow" at usize::MAX elements, and
# such a queue costs no memory, so the assumption about memory does not cover it.
for f in ('push_back','push_front'):
    repl('flux-alloc','#[sig(fn(s: &mut alloc::collections::VecDeque<T,A>[@n], T) ensures s: alloc::collections::VecDeque<T,A>[n+1])]\nfn '+f+'(','#[sig(fn(s: &mut alloc::collections::VecDeque<T,A>[@n], T) requires T::size_of() > 0 ensures s: alloc::collections::VecDeque<T,A>[n+1])]\nfn '+f+'(')
# Conditions that the contracts did not state, now in words.
cond('fn cursor_mut','stoic-ostd-specs','a frame for each new page-table node can be allocated (OSTD stops with `expect` if not); the guard type converts to an atomic-mode guard without panicking')
cond('fn map(','stoic-ostd-specs','a frame for each new page-table node can be allocated')
cond('fn unmap(','stoic-ostd-specs','the TLB flush, the inter-processor interrupt and the deferred free that follow do not panic (not audited)')
cond('fn execute','stoic-ostd-specs','not in atomic mode; the hook of the user context before the switch does not panic; the processor raises only faults and traps (OSTD panics on an exception of another class)')
cond('fn call_once','stoic-ostd-specs','the cell is not poisoned (with panic=abort no earlier panic is survived); the relax strategy does not panic')
cond('fn contains<U>','flux-core','the range has not been used as an iterator (iteration is by value, or forgets the bounds)')
