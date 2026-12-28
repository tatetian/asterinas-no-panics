# Executed by generate.py after stage2. Contracts added when the proof was redone without
# changing code to please the verifier: they say what the collections hold, so that an
# unwrap or an index that the original code relies on can be proved where it stands.
def resig(crate,needle,sig,condition=None,note=None,nth=None):
 """Replaces the signature of an existing declaration; keeps its number in the ledger."""
 parts=files[crate]; hits=[i for i,p in enumerate(parts) if p.startswith('// C') and needle in p]; assert len(hits)==1 or nth is not None,(needle,len(hits)); i=hits[nth or 0]
 lines=[l for l in parts[i].rstrip('\n').split('\n') if not l.startswith('#[sig(')]
 j=next(j for j,l in enumerate(lines) if needle in l); lines.insert(j,f'#[sig({sig})]')
 e=next(e for e in ledger if e['id']==lines[0][3:8])
 if condition: e['condition']=condition
 if note is not None: e['note']=note
 lines[0]=f"// {e['id']}: {e['source']}. {e['condition']}. {e['note']}".rstrip(); parts[i]='\n'.join(lines)+'\n'
def insert_before(crate,needle,code_fn):
 global out
 parts=files[crate]; i=next(i for i,p in enumerate(parts) if needle in p); out=[]; code_fn(); parts[i:i]=out
# --- Which keys a map holds, and how many -------------------------------------------------
# The index `keys` is the set of the refinement indices of the keys. It says which keys are
# present only if the index of a key decides its place in the order: true for integers, false
# for a String (no index) or a Vec (index = length). Ord::exact says which; default false.
EX='<K as Ord>::exact()'; KQ='<K as Borrow<Q>>::key(q)'
KEYS='keys is the set of the indices of the keys present, and is used only for integer keys, whose index is their value (Ord::exact); len is the number of entries'
insert_before('flux-core','#[extern_spec(core::cmp)] impl Ord for usize {',lambda:(
 decl('Ord::exact','library/core/src/cmp.rs:957','#[extern_spec(core::cmp)]\n#[assoc(fn exact()->bool { false })]\ntrait Ord {}',note='True only where two values are equal in the order exactly when their refinement indices are equal.'),
 decl('Borrow::key','library/core/src/borrow.rs:157','#[extern_spec(core::borrow)]\n#[assoc(fn key(q: Borrowed) -> Self)]\ntrait Borrow<Borrowed: ?Sized> {}',note='The index of the owned key that a borrowed key stands for. Uninterpreted unless an implementation defines it.'),
 decl('Borrow<T> for T','library/core/src/borrow.rs:210','#[extern_spec(core::borrow)]\n#[assoc(fn key(q: T) -> T { q })]\nimpl<T> Borrow<T> for T {}')))
for ty in ['usize','u64','u32','i32','i64']:
 i=next(i for i,p in enumerate(files['flux-core']) if p.startswith(f'#[extern_spec(core::cmp)] impl Ord for {ty} {{'))
 files['flux-core'][i]='#[assoc(fn exact()->bool { true })] '+files['flux-core'][i]
MAP='BTreeMap<K,V,A>'
insert_before('flux-alloc','#[extern_spec] impl<K,V,A:AllocatorClone> BTreeMap<K,V,A> {',lambda:(
 decl('BTreeMap model',at(BT,'pub struct BTreeMap<'),'#[extern_spec]\n#[refined_by(keys: Set<K>, len: int)]\n#[invariant(len >= 0)]\nstruct BTreeMap<K,V,A:AllocatorClone=Global>;',condition=KEYS),
 raw('#[extern_spec] impl<K,V> BTreeMap<K,V> {'),
 method('BTreeMap::new',at(BT,'pub const fn new()'),'fn new()->BTreeMap<K,V>;','fn()->BTreeMap<K,V>[set_empty(0),0]'),
 raw('}')))
MEM=f'({EX} => b == set_is_in({KQ}, m.keys)) && (b => m.len > 0)'
resig('flux-alloc',"fn get<'b",f'fn(&{MAP}[@m], &Q[@q])->Option<&V>{{b: {MEM}}}',note='Some exactly if the key is present (integer keys).')
resig('flux-alloc',"fn get_mut<'b",f'fn(&mut {MAP}[@m], &Q[@q])->Option<&mut V>{{b: {MEM}}}',note='Some exactly if the key is present (integer keys). Keys and size are unchanged.')
resig('flux-alloc',"fn contains_key<'b",f'fn(&{MAP}[@m], &Q[@q])->bool{{b: {MEM}}}',note='True exactly if the key is present (integer keys).')
resig('flux-alloc',"fn remove<'b",f'fn(s: &mut {MAP}[@m], &Q[@q])->Option<V>[#old] ensures s: {MAP}{{v: v.keys == set_difference(m.keys, set_singleton({KQ})) && v.len == m.len - (if old {{ 1 }} else {{ 0 }}) && ({EX} => old == set_is_in({KQ}, m.keys))}}',note='Removes the key from the set; Some exactly if it was present (integer keys).')
resig('flux-alloc','fn insert(&mut self,key:K,value:V)',f'fn(s: &mut {MAP}[@m], K[@k], V)->Option<V>[#old] ensures s: {MAP}{{v: v.keys == set_union(set_singleton(k), m.keys) && v.len == m.len + (if old {{ 0 }} else {{ 1 }}) && ({EX} => old == set_is_in(k, m.keys))}}',note='Adds the key to the set; Some exactly if it was present (integer keys).')
resig('flux-alloc','fn pop_first(&mut self)',f'fn(s: &mut {MAP}[@m])->Option<(K,V)>[m.len > 0] ensures s: {MAP}{{v: set_subset(v.keys, m.keys) && v.len == (if m.len > 0 {{ m.len - 1 }} else {{ 0 }})}}',note='Some exactly if the map is not empty.')
resig('flux-alloc','fn first_key_value(&self)',f'fn(&{MAP}[@m])->Option<(&K,&V)>[m.len > 0]',note='Some exactly if the map is not empty.')
resig('flux-alloc','fn retain<F:FnMut(&K,&mut V)->bool>',f'fn(s: &mut {MAP}[@m], F) ensures s: {MAP}{{v: set_subset(v.keys, m.keys) && v.len <= m.len}}',note='Only removes keys.')
resig('flux-alloc','fn clone(&self)->BTreeMap<K,V,A>;',f'fn(&{MAP}[@m])->{MAP}{{v: v.len == m.len && ({EX} => v.keys == m.keys)}}')
block('flux-alloc','] impl<K,V,A:AllocatorClone> BTreeMap<K,V,A> {',[
 m('BTreeMap::len',at(BT,'pub const fn len(&self)'),'fn len(&self)->usize;',sig=f'fn(&{MAP}[@m])->usize[m.len]'),
 m('BTreeMap::is_empty',at(BT,'pub const fn is_empty(&self)'),'fn is_empty(&self)->bool;',sig=f'fn(&{MAP}[@m])->bool[m.len == 0]')])
block('flux-alloc',"(alloc::collections::btree_map)] impl<'q,K,Q:?Sized+'q,V,A:AllocatorClone> Index<&'q Q> for BTreeMap<K,V,A> where K:Borrow<Q>+Ord,Q:Ord {",[
 m('BTreeMap::index',at(BT,'Index<&Q> for BTreeMap'),"fn index<'s>(&'s self,key:&'q Q)->&'s V;",sig=f'fn(&{MAP}[@m], &Q[@q])->&V requires {EX} && set_is_in({KQ}, m.keys)',condition='the key is present, which only an integer key can show; '+ORD)])
# --- How many elements a queue holds --------------------------------------------------------
DQ='alloc::collections::VecDeque<T,A>'
insert_before('flux-alloc','#[extern_spec] impl<T,A:Allocator> alloc::collections::VecDeque<T,A> {',lambda:(
 raw('use alloc::collections::VecDeque;'),
 decl('VecDeque model',at(VD+'mod.rs','pub struct VecDeque<'),'#[extern_spec]\n#[refined_by(len: int)]\n#[invariant(len >= 0)]\nstruct VecDeque<T,A:Allocator=Global>;',condition='len is the number of elements'),
 raw('#[extern_spec] impl<T> alloc::collections::VecDeque<T> {'),
 method('VecDeque::new',at(VD+'mod.rs','pub const fn new()'),'fn new()->alloc::collections::VecDeque<T>;','fn()->alloc::collections::VecDeque<T>[0]'),
 raw('}')))
resig('flux-alloc','fn push_back(&mut self,value:T)',f'fn(s: &mut {DQ}[@n], T) ensures s: {DQ}[n+1]')
resig('flux-alloc','fn push_front(&mut self,value:T)',f'fn(s: &mut {DQ}[@n], T) ensures s: {DQ}[n+1]')
resig('flux-alloc','fn pop_front(&mut self)->Option<T>;',f'fn(s: &mut {DQ}[@n])->Option<T>[n > 0] ensures s: {DQ}[if n > 0 {{ n-1 }} else {{ 0 }}]',note='Some exactly if the queue is not empty.')
resig('flux-alloc','fn remove(&mut self,index:usize)->Option<T>;',f'fn(s: &mut {DQ}[@n], i:usize)->Option<T>[i < n] ensures s: {DQ}[if i < n {{ n-1 }} else {{ n }}]',note='An index past the end returns None.')
resig('flux-alloc','fn retain<F:FnMut(&T)->bool>(&mut self,f:F);',f'fn(s: &mut {DQ}[@n], F) ensures s: {DQ}{{v: v <= n}}',nth=1)
merge('flux-alloc','impl<T,A:Allocator> alloc::collections::VecDeque<T,A> {',[
 m('VecDeque::len',at(VD+'mod.rs','pub const fn len(&self)'),'fn len(&self)->usize;',sig=f'fn(&{DQ}[@n])->usize[n]'),
 m('VecDeque::is_empty',at(VD+'mod.rs','pub const fn is_empty(&self)'),'fn is_empty(&self)->bool;',sig=f'fn(&{DQ}[@n])->bool[n == 0]')])
# --- Consumers of iterators, a default method and two intrinsics of derived code -------------
_tmp=[]; out=_tmp
GC='next is panic-free; the items and what the callback captures are dropped without panicking'
method('Iterator::count',at(IT,'fn count(self)'),'fn count(self)->usize where Self:Sized;',category='GEN',condition=GC,effect=f'no_panic_if({_n})',sig='fn(Self)->usize')
method('Iterator::sum',at(IT,'fn sum<S>'),'fn sum<S:core::iter::Sum<Self::Item>>(self)->S where Self:Sized;',category='GEN',condition=GC+'; S is a primitive integer, whose sum wraps in a release build',effect=f'no_panic_if({_n})',sig='fn(Self)->S')
method('Iterator::min',at(IT,'fn min(self)'),'fn min(self)->Option<Self::Item> where Self:Sized,Self::Item:Ord;',category='GEN',condition=GC+'; Ord of the item is panic-free (integers)',effect=f'no_panic_if({_n})',sig='fn(Self)->Option<Self::Item>')
method('Iterator::min_by_key',at(IT,'fn min_by_key<'),'fn min_by_key<B:Ord,F:FnMut(&Self::Item)->B>(self,f:F)->Option<Self::Item> where Self:Sized;',category='GEN',condition=GC+'; Ord of the key is panic-free (integers, bool)',effect=f'no_panic_if({_n} && F::no_panic())',sig='fn(Self,F)->Option<Self::Item>')
method('Iterator::fold',at(IT,'fn fold<B, F>(mut self'),'fn fold<B,F:FnMut(B,Self::Item)->B>(self,init:B,f:F)->B where Self:Sized;',category='GEN',condition=GC,effect=f'no_panic_if({_n} && F::no_panic())',sig='fn(Self,B,F)->B')
_i=next(i for i,l in enumerate(files['flux-core']) if 'fn enumerate(self)' in l); files['flux-core'][_i+1:_i+1]=_tmp
block('flux-core',"(core::cmp)] trait PartialEq<Rhs:?Sized> {",[m('PartialEq::ne',at(C+'cmp.rs','fn ne(&self, other: &Rhs)'),'fn ne(&self,other:&Rhs)->bool;',category='GEN',condition='eq of the type is panic-free: this default method only negates it. Every eq of the kernel is itself checked, and the others are those of integers, str, arrays and tuples of them')])
cfree('core::intrinsics::unreachable',at(C+'intrinsics/mod.rs','pub const unsafe fn unreachable()'),'unsafe fn unreachable()->!;',category='UB',condition='never executed: reaching it is undefined behaviour, which is assumed absent. Derived comparisons of enums contain it',note='Not a panic. Covered by the assumption of no undefined behaviour.')
block('flux-core',"(core::fmt)] impl<'a> core::fmt::Formatter<'a> {",[
 m('Formatter::debug_struct_field1_finish',at(C+'fmt/mod.rs','pub fn debug_struct_field1_finish'),"fn debug_struct_field1_finish<'b>(&'b mut self,names:&str,value1:&dyn core::fmt::Debug)->core::fmt::Result;",category='FMT',condition=FM),
 m('Formatter::debug_c_like_enum_write_str',at(C+'fmt/mod.rs','pub fn debug_c_like_enum_write_str'),"fn debug_c_like_enum_write_str<'b>(&'b mut self,names:&str,start_index:usize)->core::fmt::Result;",category='FMT',condition=FM+'; called by derive(Debug) with its own table of names')])
# --- OSTD: the pending exception, and CPU numbers ---------------------------------------------
parts=files[K]
i=next(i for i,p in enumerate(parts) if 'struct UserMode;' in p)
parts[i]=parts[i].replace('#[refined_by(rip:int)]','#[refined_by(rip:int, exc:bool)]')
e=next(e for e in ledger if e['function']=='UserMode model'); e['condition']='rip mirrors the saved user return address; exc says that a CPU exception is stored in the context'
insert_before(K,'struct UserMode;',lambda:decl('ReturnReason model',q('user.rs','pub enum ReturnReason'),'#[extern_spec(ostd::user)]\n#[refined_by(exc: bool)]\nenum ReturnReason { #[variant(ostd::user::ReturnReason[false])] UserSyscall, #[variant(ostd::user::ReturnReason[true])] UserException, #[variant(ostd::user::ReturnReason[false])] KernelEvent }',category='OSTD',condition='exc is true exactly for UserException'))
UM='ostd::user::UserMode'
resig(K,'fn new(c:UserContext)->ostd::user::UserMode;',f'fn(UserContext[@r])->{UM}{{v: v.rip == r}}')
resig(K,'fn context(&self)->&UserContext;',f'fn(&{UM}[@u])->&UserContext[u.rip]')
resig(K,'fn execute<T:ostd::user::UserModeHooks>',f'fn(s: &mut {UM}[@u],&T)->ostd::user::ReturnReason[#x] requires u.rip < 140737488355328 ensures s: {UM}{{v: x => v.exc}}',note='OSTD stores the exception in the context just before it returns UserException (arch/x86/cpu/context/mod.rs, execute).')
files['flux-core'][0]=files['flux-core'][0].replace('step_trait','step_trait, fmt_helpers_for_derive')
# --- second batch ----------------------------------------------------------------------------
# A String is indexed by its text, so that a borrowed &str key can be named as an owned key.
# Ord::exact stays false for String: nothing below concludes that a String key is present.
insert_before('flux-alloc','#[extern_spec(alloc::string)] impl Clone for alloc::string::String {',lambda:(
 raw('use alloc::string::String;'),
 decl('String model',at(ST,'pub struct String {'),'#[extern_spec]\n#[refined_by(s: str)]\nstruct String;',condition='s is the text; no contract here states it, so it is only ever an unknown'),
 decl('Borrow<str> for String',at(A+'str.rs','impl Borrow<str> for String'),'#[extern_spec(alloc::str)]\n#[assoc(fn key(q: str) -> String { String { s: q } })]\nimpl Borrow<str> for String {}')))
merge('flux-core','Iterator for core::iter::Filter<I,P>',[m('Filter::count',at(C+'iter/adapters/filter.rs','fn count(self)'),'fn count(self)->usize;',category='GEN',condition='the inner iterator and the callback are panic-free',effect='no_panic_if(<I as Iterator>::next_ok() && P::no_panic())',sig='fn(Self)->usize')])
block('flux-core','(core::convert)] impl From<bool> for usize {',[m('usize::from(bool)',at(C+'convert/num.rs','const impl From<bool> for $int'),'fn from(b:bool)->usize;',sig='fn(b:bool)->usize[if b { 1 } else { 0 }]')])
merge('flux-core','impl<T> [T] {',[m('slice::first_chunk',at(SL,'pub const fn first_chunk<'),'fn first_chunk<const N:usize>(&self)->Option<&[T;N]>;',sig='fn(&[T][@n])->Option<&[T;N]>[n >= N]',note='Some exactly if the slice has at least N elements.')])
resig('flux-core','fn next(&mut self)->Option<(usize,I::Item)>;','fn(s:&mut core::iter::Enumerate<I>[@old])->Option<(usize{v: <I as Iterator>::finite() => v == old.count},I::Item)>{b: <I as Iterator>::finite() => b == (old.remaining > 0)} ensures s: core::iter::Enumerate<I>{v: <I as Iterator>::finite() => (v.count == old.count + (if old.remaining > 0 { 1 } else { 0 }) && v.remaining == (if old.remaining > 0 { old.remaining-1 } else { 0 }) && v.limit == old.limit)}',
 condition='inner next is panic-free; the counter wraps in a release build. For an audited finite inner iterator the count and the number of items left are exact; for any other nothing is said about the result')
OE="alloc::collections::btree_map::OccupiedEntry<'a,K,V,A>"
merge('flux-alloc','impl<K,V,A:AllocatorClone> BTreeMap<K,V,A> {',[m('BTreeMap::first_entry',at(BT,'pub fn first_entry'),"fn first_entry(&mut self)->Option<alloc::collections::btree_map::OccupiedEntry<'_,K,V,A>> where K:Ord;",category='GEN',condition=ORD,sig=f'fn(s: &mut {MAP}[@m])->Option<alloc::collections::btree_map::OccupiedEntry<K,V,A>>[m.len > 0] ensures s: {MAP}{{v: set_subset(v.keys, m.keys) && v.len <= m.len}}',note='The entry may remove its key, so afterwards the map has at most the keys it had.')])
block('flux-alloc',"] impl<'a,K:Ord,V,A:AllocatorClone> "+OE+" {",[
 m('OccupiedEntry::key',at(A+'collections/btree/map/entry.rs','pub fn key(&self) -> &K',1),"fn key<'s>(&'s self)->&'s K;"),
 m('OccupiedEntry::get',at(A+'collections/btree/map/entry.rs','pub fn get(&self) -> &V'),"fn get<'s>(&'s self)->&'s V;"),
 m('OccupiedEntry::remove',at(A+'collections/btree/map/entry.rs','pub fn remove(self) -> V'),'fn remove(self)->V;',category='GEN',condition='the allocator of the map is panic-free; an entry exists only for a key that is present'),
 m('OccupiedEntry::into_mut',at(A+'collections/btree/map/entry.rs','pub fn into_mut(self)'),"fn into_mut(self)->&'a mut V;"),
 m('OccupiedEntry::get_mut',at(A+'collections/btree/map/entry.rs','pub fn get_mut(&mut self)'),"fn get_mut<'s>(&'s mut self)->&'s mut V;")])
block('flux-alloc',"] impl<'a,K:Ord,V,A:AllocatorClone> alloc::collections::btree_map::VacantEntry<'a,K,V,A> {",[
 m('VacantEntry::insert',at(A+'collections/btree/map/entry.rs','pub fn insert(self, value: V)'),"fn insert(self,value:V)->&'a mut V;",category='GEN',condition='the allocator of the map is panic-free; '+ORD)])
block(K,'(spin::once)] impl<T,R:spin::relax::RelaxStrategy> spin::once::Once<T,R> {',[m('spin::Once::call_once','registry/spin-0.9.9/src/once.rs:173','fn call_once<F:FnOnce()->T>(&self,f:F)->&T;',category='GEN',condition='the initializer is panic-free, so the cell is never poisoned; the relax strategy only spins',effect='no_panic_if(F::no_panic())')])
block(K,'(ostd::boot::memory_region)] impl PartialEq for ostd::boot::memory_region::MemoryRegionType {',[m('MemoryRegionType::eq',q('boot/memory_region.rs','pub enum MemoryRegionType'),'fn eq(&self,o:&ostd::boot::memory_region::MemoryRegionType)->bool;',note='Derived for an enum without fields.')])
# A CPU number is below the number of CPUs, which OSTD fixes before the kernel runs.
i=next(i for i,p in enumerate(files[K]) if p.startswith('}\n#[extern_spec] impl ostd::cpu::CpuId {'))
files[K][i]='}\n'; _tmp=[]; out=_tmp
raw('defs! { fn num_cpus()->int; }')
decl('CpuId model',q('cpu/id.rs','pub struct CpuId'),'#[extern_spec(ostd::cpu)]\n#[refined_by(id:int)]\n#[invariant(0 <= id && id < num_cpus())]\nstruct CpuId;',category='OSTD',condition='a CpuId is below ostd::cpu::num_cpus(), which does not change once the kernel runs (the documented invariant of the type)')
decl('Id::as_usize bound',q('util/id_set.rs','pub unsafe trait Id'),'#[extern_spec(ostd::util::id_set)]\n#[assoc(fn is_usize(c: Self, v: int) -> bool { true })]\ntrait Id {\n#[no_panic]\n#[sig(fn(Self[@c])->usize{v: <Self as ostd::util::id_set::Id>::is_usize(c, v)})]\nfn as_usize(self)->usize where Self:Sized;\n}',category='OSTD',condition='Into<u32> of the identifier is panic-free (CpuId: a field read)')
decl('Id for CpuId',q('cpu/id.rs','unsafe impl Id for CpuId'),'#[extern_spec(ostd::cpu)]\n#[assoc(fn is_usize(c: ostd::cpu::CpuId, v: int) -> bool { v == c.id })]\nimpl ostd::util::id_set::Id for ostd::cpu::CpuId {}')
raw('#[extern_spec] impl ostd::cpu::CpuId {')
files[K][i+1:i+1]=_tmp
resig(K,'fn bsp()->ostd::cpu::CpuId;','fn()->ostd::cpu::CpuId[0]',note='There is at least one CPU.')
resig(K,'fn num_cpus()->usize;','fn()->usize[num_cpus()]')
i=next(i for i,l in enumerate(files['flux-core']) if 'Iterator for Iter<' in l and 'extern_spec' in l); j=next(k for k in range(i+1,len(files['flux-core'])) if files['flux-core'][k].startswith('}')); _tmp=[]; out=_tmp
method('slice::Iter::find',at(MAC,'fn find<P>'),"fn find<P:FnMut(&<Iter<'a,T> as Iterator>::Item)->bool>(&mut self,predicate:P)->Option<<Iter<'a,T> as Iterator>::Item>;",category='GEN',condition='the callback is panic-free',effect='no_panic_if(P::no_panic())',sig="fn(&mut Self,P)->Option<<Iter<T> as Iterator>::Item>")
files['flux-core'][j:j]=_tmp
block(K,'(ostd::cpu)] trait PinCurrentCpu {',[m('PinCurrentCpu::current_cpu',q('cpu/id.rs','fn current_cpu(&self) -> CpuId'),'fn current_cpu(&self)->ostd::cpu::CpuId;',category='OSTD',condition='the CPU-local variable that holds the number is initialised, which OSTD does before it runs any task')])

# The `?` operator. It calls Try::branch and matches on the ControlFlow that comes back. Without
# a contract the call forgets whether the Result was Ok, so a postcondition of the form "if the
# call succeeded, then ..." cannot be used after `?`.
out=files['flux-core']; assert out.pop()=='}\n'
decl('ControlFlow model',at(C+'ops/control_flow.rs','pub enum ControlFlow'),'#[extern_spec(core::ops)]\n#[refined_by(go:bool)]\nenum ControlFlow<B,C> { #[variant((C) -> ControlFlow<B,C>[true])] Continue(C), #[variant((B) -> ControlFlow<B,C>[false])] Break(B) }',note='go is true for Continue.')
raw('#[extern_spec(core::result)] impl<T,E> core::ops::Try for Result<T,E> {')
method('Result::branch',at(C+'result.rs','fn branch(self)'),'fn branch(self)->core::ops::ControlFlow<Result<core::convert::Infallible,E>,T>;',sig='fn(Result<T,E>[@ok])->core::ops::ControlFlow<<Result<T,E> as core::ops::Try>::Residual,<Result<T,E> as core::ops::Try>::Output>[ok]',note='Ok continues, Err breaks: the two arms of the match in the source.')
raw('}')
raw('#[extern_spec(core::option)] impl<T> core::ops::Try for Option<T> {')
method('Option::branch',at(C+'option.rs','fn branch(self)'),'fn branch(self)->core::ops::ControlFlow<Option<core::convert::Infallible>,T>;',sig='fn(Option<T>[@some])->core::ops::ControlFlow<<Option<T> as core::ops::Try>::Residual,<Option<T> as core::ops::Try>::Output>[some]',note='Some continues, None breaks.')
raw('}')
raw('}')

def patch(crate,old,new,count=1):
    n=0
    for i,l in enumerate(files[crate]):
        if old in l: files[crate][i]=l.replace(old,new); n+=1
    assert n==count,(old,n)
# A position found in a slice iterator is below the number of elements that were left.
resig('flux-core','fn position<P:FnMut(&\'a T)->bool>(&mut self,predicate:P)->Option<usize>;','fn(&mut Iter<T>[@n],P)->Option<usize{v: v < n}>',note='The position counts the elements that the search consumed before the hit, so it is below the number that were left.')
# BTreeMap::range panics if the start of the range is above its end. The first version of this
# contract allowed only ranges with one bound. This one states the real condition.
patch('flux-core',"#[assoc(fn one_sided()->bool { false })] trait RangeBounds<T:?Sized> {","#[assoc(fn ordered(r: Self)->bool { false })] trait RangeBounds<T:?Sized> {")
for r in ['RangeTo','RangeToInclusive','RangeFrom','RangeFull']:
    try: patch('flux-core',"#[assoc(fn one_sided()->bool { true })] impl<T> ops::RangeBounds<T> for ops::"+r+"<T> {","#[assoc(fn ordered(r: ops::"+r+("" if r=="RangeToInclusive" else "<T>")+")->bool { true })] impl<T> ops::RangeBounds<T> for ops::"+r+"<T> {")
    except AssertionError as e: print('no impl for',r)
out=files['flux-core']; assert out.pop()=='}\n'
raw("#[extern_spec(core::ops)] #[assoc(fn ordered(r: ops::Range<T>)->bool { r.start <= r.end })] impl<T> ops::RangeBounds<T> for ops::Range<T> {}")
raw('}')
patch('flux-alloc','#[no_panic_if(<R as core::ops::RangeBounds<T>>::one_sided())]','#[no_panic]',count=None) if False else None
n=0
for i,l in enumerate(files['flux-alloc']):
    if 'one_sided()' in l: files['flux-alloc'][i]=l.replace('#[no_panic_if(<R as core::ops::RangeBounds<T>>::one_sided())]','#[no_panic]'); n+=1
print('range effects rewritten:',n)
n=0
for i,l in enumerate(files['flux-alloc']):
    if '#[sig(fn(&BTreeMap<K,V,A>,R)->alloc::collections::btree_map::Range<K,V>)]' in l: files['flux-alloc'][i]=l.replace('fn(&BTreeMap<K,V,A>,R)','fn(&BTreeMap<K,V,A>,R{r: <R as core::ops::RangeBounds<T>>::ordered(r)})'); n+=1
print('range sigs rewritten:',n)
merge('flux-alloc',"impl<K,V,A:AllocatorClone> BTreeMap<K,V,A> {",[
 m('BTreeMap::range_mut',at(BT,'pub fn range_mut<'),"fn range_mut<T:?Sized+Ord,R:core::ops::RangeBounds<T>>(&mut self,range:R)->alloc::collections::btree_map::RangeMut<'_,K,V> where K:Borrow<T>+Ord;",category='GEN',condition='the start of the range is not above its end; '+ORD,sig='fn(&mut BTreeMap<K,V,A>,R{r: <R as core::ops::RangeBounds<T>>::ordered(r)})->alloc::collections::btree_map::RangeMut<K,V>',note='The values can change through the iterator, the set of keys cannot.')])
block('flux-alloc',"] impl<'a,K,V> core::iter::DoubleEndedIterator for alloc::collections::btree_map::RangeMut<'a,K,V> {",[m('BTreeMap::RangeMut::next_back',at(BT,"DoubleEndedIterator for RangeMut<'a, K, V>"),"fn next_back(&mut self)->Option<(&'a K,&'a mut V)>;",condition='valid safe-library iterator state')])

# `(a..=b).contains(&x)`, the idiom clippy asks for. The item may have another type than the
# bounds, so the contract cannot compare them directly. PartialOrd gets two associated
# refinements: `le` gives the meaning of `<=` between the two types, `total` says whether `le`
# is that meaning. Both are set for the integer types only; elsewhere the contract says nothing.
out=files['flux-core']; assert out.pop()=='}\n'
decl('PartialOrd::le',at(C+'cmp.rs','pub const trait PartialOrd<Rhs'),'#[extern_spec(core::cmp)]\n#[assoc(fn total()->bool { false } fn le(a: Self, b: Rhs)->bool { false })]\ntrait PartialOrd<Rhs:?Sized=Self>: PartialEq<Rhs> {}',note='le is meaningful only where total is true.')
for ty in ['usize','u64','u32','u16','u8','i32','i64']:
    raw(f'#[extern_spec(core::cmp)] #[assoc(fn total()->bool {{ true }} fn le(a: int, b: int)->bool {{ a <= b }})] impl PartialOrd for {ty} {{}}')
decl('RangeInclusive model',at(C+'ops/range.rs','pub struct RangeInclusive<Idx>'),'#[extern_spec(core::ops)]\n#[refined_by(lo: Idx, hi: Idx)]\nstruct RangeInclusive<Idx>;',note='The two bounds it was built with.')
raw('#[extern_spec(core::ops)] impl<Idx> ops::RangeInclusive<Idx> {')
method('RangeInclusive::new',at(C+'ops/range.rs','pub const fn new(start: Idx, end: Idx) -> Self'),'fn new(start:Idx,end:Idx)->ops::RangeInclusive<Idx>;',sig='fn(Idx[@a],Idx[@b])->ops::RangeInclusive<Idx>[a,b]')
raw('}')
raw('#[extern_spec(core::ops)] impl<Idx:PartialOrd<Idx>> ops::RangeInclusive<Idx> {')
method('RangeInclusive::contains',at(C+'ops/range.rs','pub const fn contains<U>(&self, item: &U) -> bool',3),'fn contains<U>(&self,item:&U)->bool where Idx:PartialOrd<U>,U:?Sized+PartialOrd<Idx>;',sig='fn(&ops::RangeInclusive<Idx>[@r],&U[@x])->bool{b: (<Idx as PartialOrd<U>>::total() && <U as PartialOrd<Idx>>::total()) => (b == (<Idx as PartialOrd<U>>::le(r.lo, x) && <U as PartialOrd<Idx>>::le(x, r.hi)))}',category='GEN',condition='the comparison of the two types is panic-free (integers, char)',note='Exact for integers; for other types only panic freedom.')
raw('}')
raw('}')
merge('flux-alloc',"impl<'a,T> core::iter::Iterator for alloc::collections::vec_deque::Iter<'a,T> {",[m('VecDeque::Iter::fold',at(VD+'iter.rs','fn fold<Acc, F>'),"fn fold<Acc,F:FnMut(Acc,&'a T)->Acc>(self,accum:Acc,f:F)->Acc;",category='GEN',condition='the callback is panic-free',effect='no_panic_if(F::no_panic())')])
merge('flux-core',"impl<I:Iterator> Iterator for core::iter::Enumerate<I> {",[m('Enumerate::fold',at(C+'iter/adapters/enumerate.rs','fn fold<Acc, Fold>'),'fn fold<Acc,Fold:FnMut(Acc,<core::iter::Enumerate<I> as Iterator>::Item)->Acc>(self,init:Acc,fold:Fold)->Acc;',category='GEN',condition='the inner iterator and the callback are panic-free',effect='no_panic_if(<I as Iterator>::next_ok() && Fold::no_panic())')])
block('flux-core',"(core::iter)] #[assoc(fn next_ok()->bool { <A as Iterator>::next_ok() && <B as Iterator>::next_ok() })] impl<A:Iterator,B:Iterator<Item=A::Item>> Iterator for core::iter::Chain<A,B> {",[m('Chain::try_fold',at(C+'iter/adapters/chain.rs','fn try_fold<Acc, F, R>'),'fn try_fold<Acc,F:FnMut(Acc,<core::iter::Chain<A,B> as Iterator>::Item)->R,R:core::ops::Try<Output=Acc>>(&mut self,acc:Acc,f:F)->R where Self:Sized;',category='GEN',condition='both inner iterators and the callback are panic-free; the result type is Option or Result, whose Try functions do not panic',effect='no_panic_if(<A as Iterator>::next_ok() && <B as Iterator>::next_ok() && F::no_panic())')])
merge('flux-core',"impl<T> [T] {",[m('slice::strip_suffix',at(C+'slice/mod.rs','pub fn strip_suffix<P'),"fn strip_suffix<'a,P:core::slice::SlicePattern<Item=T>+?Sized>(&'a self,suffix:&P)->Option<&'a [T]> where T:PartialEq;",category='GEN',condition='the element comparison is panic-free; the pattern is a slice or an array, the only implementations of the unstable trait SlicePattern')])
files['flux-core'][0]=files['flux-core'][0].replace('fmt_helpers_for_derive','fmt_helpers_for_derive, slice_pattern')

# Iterating from the back: `.rev()` over a filtered split, as the path walk does.
out=files['flux-core']; assert out.pop()=='}\n'
decl('DoubleEndedIterator::back_ok',at(C+'iter/traits/double_ended.rs','trait DoubleEndedIterator'),'#[extern_spec(core::iter)]\n#[assoc(fn back_ok()->bool { false })]\ntrait DoubleEndedIterator: Iterator {}',note='True where next_back is known not to panic.')
decl('Split::back_ok',at(C+'str/iter.rs','generate_pattern_iterators!'),"#[extern_spec(core::str)]\n#[assoc(fn back_ok()->bool { true })]\nimpl<'a,P:core::str::pattern::Pattern<Searcher<'a>:core::str::pattern::DoubleEndedSearcher<'a>>> DoubleEndedIterator for core::str::Split<'a,P> {}",category='GEN',condition=PC)
decl('Filter::back_ok',at(C+'iter/adapters/filter.rs','DoubleEndedIterator for Filter'),'#[extern_spec(core::iter)]\n#[assoc(fn back_ok()->bool { <I as DoubleEndedIterator>::back_ok() && P::no_panic() })]\nimpl<I:DoubleEndedIterator,P> DoubleEndedIterator for core::iter::Filter<I,P> where P:FnMut(&I::Item)->bool {}',category='GEN',condition='the inner iterator and the predicate are panic-free')
raw('}')
block('flux-core',"(core::iter)] #[assoc(fn next_ok()->bool { <I as DoubleEndedIterator>::back_ok() })] impl<I:DoubleEndedIterator> Iterator for core::iter::Rev<I> {",[m('Rev::next',at(C+'iter/adapters/rev.rs','fn next(&mut self)'),'fn next(&mut self)->Option<<I as Iterator>::Item>;',category='GEN',condition='the inner iterator is panic-free from the back',effect='no_panic_if(<I as DoubleEndedIterator>::back_ok())')])

# A chunk is at most as long as the chunk size the iterator was made with.
i=next(i for i,l in enumerate(files['flux-core']) if "Iterator for core::slice::ChunksMut<'a,T> {" in l)
files['flux-core'][i:i]=['// C: library/core/src/slice/iter.rs. The chunk size it was made with.\n#[extern_spec(core::slice)]\n#[refined_by(size:int)]\nstruct ChunksMut<\'a,T>;\n']
resig('flux-core',"fn chunks_mut(&mut self,chunk_size:usize)->core::slice::ChunksMut<'_,T>;",'fn(&mut [T], usize[@n])->core::slice::ChunksMut<T>[n] requires n > 0')
resig('flux-core',"fn next(&mut self)->Option<&'a mut [T]>;",'fn(&mut core::slice::ChunksMut<T>[@s])->Option<&mut [T]{n: n <= s}>',note='Every chunk has at most chunk_size elements.')

# The byte length of a String. `len` and `as_bytes` of the same String agree on it.
i=next(i for i,l in enumerate(files['flux-alloc']) if l.startswith('#[extern_spec] impl alloc::string::String {'))
files['flux-alloc'][i:i]=['defs! { fn string_len(s: str)->int; }\n']
merge('flux-alloc','impl alloc::string::String {',[
 m('String::len',at(ST,'pub const fn len(&self) -> usize'),'fn len(&self)->usize;',sig='fn(&alloc::string::String[@s])->usize[string_len(s)]',note='string_len is not defined further: it only relates len to as_bytes.'),
 m('String::as_bytes',at(ST,'pub const fn as_bytes(&self) -> &[u8]'),'fn as_bytes(&self)->&[u8];',sig='fn(&alloc::string::String[@s])->&[u8][string_len(s)]')])
