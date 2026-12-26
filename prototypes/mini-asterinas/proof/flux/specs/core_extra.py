# Executed inside flux-core's contract module.
# Index is open: defaults say nothing, and no blanket no-panic effect is asserted.
for mut in [False,True]:
 m='Mut' if mut else '';r='mut ' if mut else '';name='index_mut' if mut else 'index'
 raw('#[extern_spec(core::ops)]')
 if not mut: raw('#[assoc(fn in_bounds(v:Self,i:Idx)->bool { true } fn output_pred(v:Self,i:Idx,out:Self::Output)->bool { true })]')
 raw(f'#[assoc(fn {name}_no_panic()->bool {{ false }})]')
 raw(f'trait Index{m}<Idx>'+(': ops::Index<Idx>' if mut else '')+' {')
 method('Index'+m+'::'+name,'library/core/src/ops/index.rs:'+('179' if mut else '73'),f'fn {name}(&{r}self,index:Idx)->&{r}Self::Output;',f'fn(&{r}Self[@v], {{Idx[@i] | <Self as ops::Index<Idx>>::in_bounds(v,i)}})->&{r}Self::Output',effect='',note='Open trait; no panic-freedom promised by this declaration.')
 raw('}')
 raw(f'#[extern_spec(core::array)] impl<T,I,const N:usize> ops::Index{m}<I> for [T;N] where [T]:ops::Index{m}<I> {{')
 raw(f'#![assoc(fn {name}_no_panic()->bool {{ <[T] as ops::Index{m}<I>>::{name}_no_panic() }})]')
 if not mut:raw('#![assoc(fn in_bounds(v:(),i:I)->bool { <[T] as ops::Index<I>>::in_bounds(N,i) } fn output_pred(v:(),i:I,out:<[T] as ops::Index<I>>::Output)->bool { <[T] as ops::Index<I>>::output_pred(N,i,out) })]')
 method('array::'+name,'library/core/src/array/mod.rs:'+('401' if mut else '389'),f'fn {name}(&{r}self,index:I)->&{r}<[T;N] as ops::Index<I>>::Output;',f'fn(&{r}Self, {{I[@i] | <[T] as ops::Index<I>>::in_bounds(N,i)}})->&{r}<[T;N] as ops::Index<I>>::Output{{out: <[T] as ops::Index<I>>::output_pred(N,i,out)}}',category='GEN', condition='index is in bounds (range start <= end <= N); delegated slice indexing is panic-free',effect=f'no_panic_if(<[T] as ops::Index{m}<I>>::{name}_no_panic())')
 raw('}')
# Primitive reference arithmetic used by iterator items. The macro forwards to primitive arithmetic.
for trait,name,op,line in [('Div','div','/',493),('Rem','rem','%',602)]:
 raw(f'#[extern_spec(core::ops)] impl<\'a> ops::{trait}<u64> for &\'a u64 {{')
 method('&u64::'+name,f'library/core/src/ops/arith.rs:{line}; library/core/src/internal_macros.rs:23',f'fn {name}(self,rhs:u64)-><u64 as ops::{trait}>::Output;',f'fn(&u64[@a], b:u64{{b > 0}})->_',condition='divisor is nonzero')
 raw('}')
# Only the two built-in range types below enable the numeric law.
decl('Step model','library/core/src/iter/range.rs:25','#[extern_spec(core::iter)]\n#[assoc(fn primitive()->bool { false })]\n#[assoc(fn advance(a:Self)->Self { a })]\n#[assoc(fn distance(a:Self,b:Self)->int { 0 })]\ntrait Step {}',note='No law for custom Step implementations.')
for ty in ['usize','i32']:
 decl(ty+' Step','library/core/src/iter/range.rs:317; library/core/src/iter/range.rs:370',f'#[extern_spec(core::iter)]\n#[assoc(fn primitive()->bool {{ true }})]\n# [assoc(fn advance(a:int)->int {{ a+1 }} fn distance(a:int,b:int)->int {{ b-a }})]\nimpl core::iter::Step for {ty} {{}}')
raw('#[extern_spec(core::ops)] #[assoc(fn finite()->bool { <A as core::iter::Step>::primitive() } fn next_ok()->bool { <A as core::iter::Step>::primitive() } fn remaining(x:ops::Range<A>)->int { if x.start < x.end { <A as core::iter::Step>::distance(x.start,x.end) } else { 0 } })] impl<A:core::iter::Step> Iterator for ops::Range<A> {')
method('Range::next','library/core/src/iter/range.rs:1102','fn next(&mut self)->Option<A>;','fn(s: &mut ops::Range<A>[@r])->Option<A[r.start]>[r.start < r.end] requires <A as core::iter::Step>::primitive() ensures s: ops::Range<A>[if r.start < r.end { <A as core::iter::Step>::advance(r.start) } else { r.start },r.end]',condition='A is a supported primitive Step (usize or i32)')
raw('}\n#[extern_spec(core::iter)] impl<I:Iterator> IntoIterator for I {')
method('Iterator::into_iter','library/core/src/iter/traits/collect.rs:321','fn into_iter(self)->I;','fn(I[@s])->I[s]')
raw('}')
# A finite-size model is only enabled for audited implementations. There is deliberately
# no generic next postcondition (arbitrary iterators may be infinite or non-fused).
raw('defs! { fn unknown_remaining<T>(x:T)->int; }')
decl('Iterator finite model','library/core/src/iter/traits/iterator.rs:39','#[extern_spec(core::iter)]\n#[assoc(fn finite()->bool { false })]\n#[assoc(fn next_ok()->bool { false })]\n#[assoc(fn remaining(x:Self)->int { unknown_remaining(x) })]\ntrait Iterator {',note='No assumptions about arbitrary iterators.')
method('Iterator::enumerate','library/core/src/iter/traits/iterator.rs:1064','fn enumerate(self)->core::iter::Enumerate<Self> where Self:Sized;','fn(Self[@s])->core::iter::Enumerate<Self>[0,if <Self as Iterator>::finite() { <Self as Iterator>::remaining(s) } else { 0 },if <Self as Iterator>::finite() { <Self as Iterator>::remaining(s) } else { 18446744073709551615 }]',note='Stores the iterator without invoking next. limit is initial remaining length for supported finite iterators, usize::MAX otherwise.')
raw('}')
decl('Enumerate model','library/core/src/iter/adapters/enumerate.rs:18','#[extern_spec(core::iter)]\n#[refined_by(count:int,remaining:int,limit:int)]\n#[invariant(0 <= count && 0 <= remaining && count + remaining <= limit && limit <= 18446744073709551615)]\nstruct Enumerate<I>;')
raw('#[extern_spec(core::iter)] impl<I:Iterator> Iterator for core::iter::Enumerate<I> {')
method('Enumerate::next','library/core/src/iter/adapters/enumerate.rs:79','fn next(&mut self)->Option<(usize,I::Item)>;', 'fn(s:&mut core::iter::Enumerate<I>[@old])->Option<(usize[old.count],I::Item)>[old.remaining > 0] requires <I as Iterator>::finite() ensures s: core::iter::Enumerate<I>[old.count + if old.remaining > 0 { 1 } else { 0 }, if old.remaining > 0 { old.remaining-1 } else { 0 },old.limit]','GEN','audited finite inner iterator; count + remaining <= stored limit <= usize::MAX (type invariant); inner next is panic-free','no_panic_if(<I as Iterator>::next_ok())',note='remaining is the number of future Some results for the supported slice/primitive-range iterators. Unknown implementations are excluded by finite=false. Count stays unchanged on None.')
raw('}')
raw('#[extern_spec(core::convert)]\n#[assoc(fn conversion_no_panic()->bool { false })]\ntrait TryFrom<T> {')
method('TryFrom::try_from model','library/core/src/convert/mod.rs:704','fn try_from(v:T)->Result<Self,Self::Error>;', 'fn(T)->Result<Self,Self::Error>',effect='no_panic_if(<Self as TryFrom<T>>::conversion_no_panic())',category='GEN',condition='implementation opts into conversion_no_panic; default false')
raw('}\n#[extern_spec(core::convert)] impl<T,U> TryInto<U> for T where U:TryFrom<T> {')
method('TryInto::try_into','library/core/src/convert/mod.rs:805','fn try_into(self)->Result<U,U::Error>;','fn(T)->Result<U,U::Error>','GEN','TryFrom implementation is panic-free; default false','no_panic_if(<U as TryFrom<T>>::conversion_no_panic())')
raw('}\n#[extern_spec(core::str)] impl PartialEq for str {')
method('str::eq','library/core/src/str/traits.rs:30; library/core/src/slice/cmp.rs:140','fn eq(&self,other:&str)->bool;')
raw('}')
