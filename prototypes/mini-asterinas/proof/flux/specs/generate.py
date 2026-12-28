"""Generate the audited declaration library and one ledger row per declaration.
Run from repository root. Source paths prefixed library/ refer to nightly-2026-11-23.
"""
from pathlib import Path
import json
ledger=[]
files={}
SCH='the scheduler of the kernel is panic-free, has a runnable or idle task whenever OSTD asks for the next one, and reports the running task as current'
def begin(crate,imports='',features=''):
 global out
 out=files.setdefault(crate,[])
 out.append('#![no_std]\n#![cfg_attr(flux, feature('+features+'))]\n' if features else '#![no_std]\n')
 out.append('extern crate alloc;\n')
 if crate!='flux-core':out.append('#[cfg(flux)] extern crate flux_core;\n')
 if crate.startswith('stoic'):out.append('#[cfg(flux)] extern crate flux_alloc;\n')
 out.append('#[cfg(flux)] pub mod contracts {\nuse flux_attrs::*;\n'+imports+'\n')
def raw(s):out.append(s+'\n')
def decl(name,src,code,category='LIB',condition='none',note=''):
 id=f'C{len(ledger)+1:04}'
 ledger.append(dict(id=id,function=name,category=category,condition=condition,source=src,note=note))
 raw(f'// {id}: {src}. {condition}. {note}'.rstrip()+'\n'+code)
def method(name,src,rust,sig=None,category='LIB',condition='none',effect='no_panic',note=''):
 attrs=f'#[{effect}]\n' if effect else ''
 if sig:attrs+=f'#[sig({sig})]\n'
 decl(name,src,attrs+rust,category,condition,note)
def end():raw('}')

begin('flux-core','use core::{ops, slice::{SliceIndex, Iter}, array::TryFromSliceError};','sized_hierarchy, core_intrinsics, discriminant_kind, try_trait_v2, step_trait')
decl('Option model','library/core/src/option.rs:598','#[extern_spec]\n#[refined_by(is_some: bool)]\nenum Option<T> { #[variant(Option<T>[false])] None, #[variant((T) -> Option<T>[true])] Some(T) }')
decl('Result model','library/core/src/result.rs:558','#[extern_spec]\n#[refined_by(is_ok: bool)]\nenum Result<T,E> { #[variant((T) -> Result<T,E>[true])] Ok(T), #[variant((E) -> Result<T,E>[false])] Err(E) }')
raw('#[extern_spec] impl<T> Option<T> {')
for name,line,rust,sig,cond in [
 ('is_some',633,'fn is_some(&self) -> bool;','fn(&Self[@b]) -> bool[b]','none'),
 ('is_none',682,'fn is_none(&self) -> bool;','fn(&Self[@b]) -> bool[!b]','none'),
 ('as_ref',743,'fn as_ref(&self) -> Option<&T>;','fn(&Self[@b]) -> Option<&T>[b]','none'),
 ('as_mut',766,'fn as_mut(&mut self) -> Option<&mut T>;','fn(&mut Self[@b]) -> Option<&mut T>[b]','none'),
 ('unwrap',1013,'fn unwrap(self) -> T;','fn(Option<T>[true]) -> T','is_some'),
 ('expect',968,'fn expect(self, msg: &str) -> T;','fn(Option<T>[true], &str) -> T','is_some'),
 ('take',1902,'fn take(&mut self) -> Option<T>;','fn(s: &mut Option<T>[@b]) -> Option<T>[b] ensures s: Option<T>[false]','none'),
 ('replace',1962,'fn replace(&mut self, value: T) -> Option<T>;','fn(s: &mut Option<T>[@b], T) -> Option<T>[b] ensures s: Option<T>[true]','none'),
 ('unwrap_or',1038,'fn unwrap_or(self, default: T) -> T;','fn(Option<T>, T) -> T','discarded T destructor is panic-free'),
 ('ok_or',1335,'fn ok_or<E>(self, err: E) -> Result<T,E>;','fn(Option<T>[@b], E) -> Result<T,E>[b]','discarded E destructor is panic-free')]:
 method('Option::'+name,f'library/core/src/option.rs:{line}',rust,sig,'GEN' if 'destructor' in cond else 'LIB',cond)
for name,line,rust,sig in [
 ('map',1160,'fn map<U,F: FnOnce(T)->U>(self,f:F)->Option<U>;','fn(Option<T>[@b], F) -> Option<U>[b] where F: FnOnce(T) -> U'),
 ('and_then',1539,'fn and_then<U,F: FnOnce(T)->Option<U>>(self,f:F)->Option<U>;','fn(Option<T>[@b], F) -> Option<U>{s: s => b} where F: FnOnce(T) -> Option<U>'),
 ('or_else',1645,'fn or_else<F: FnOnce()->Option<T>>(self,f:F)->Option<T>;','fn(Option<T>[@b], F) -> Option<T>{s: b => s} where F: FnOnce() -> Option<T>'),
 ('unwrap_or_else',1061,'fn unwrap_or_else<F: FnOnce()->T>(self,f:F)->T;','fn(Option<T>, F) -> T where F: FnOnce() -> T'),
 ('ok_or_else',1361,'fn ok_or_else<E,F: FnOnce()->E>(self,f:F)->Result<T,E>;','fn(Option<T>[@b], F) -> Result<T,E>[b] where F: FnOnce() -> E'),
 ('map_or',1224,'fn map_or<U,F: FnOnce(T)->U>(self,default:U,f:F)->U;','fn(Option<T>, U, F) -> U where F: FnOnce(T) -> U'),
 ('get_or_insert_with',1807,'fn get_or_insert_with<F: FnOnce()->T>(&mut self,f:F)->&mut T;','fn(s: &mut Option<T>, F) -> &mut T ensures s: Option<T>[true] where F: FnOnce() -> T')]:
 method('Option::'+name,f'library/core/src/option.rs:{line}',rust,sig,'GEN','F invocation and discarded captures/default destructors are panic-free','no_panic_if(F::no_panic())')
raw('}')
raw('#[extern_spec] impl<T,E> Result<T,E> {')
for name,line,rust,sig,cond in [
 ('is_ok',594,'fn is_ok(&self)->bool;','fn(&Self[@b])->bool[b]','none'),('is_err',647,'fn is_err(&self)->bool;','fn(&Self[@b])->bool[!b]','none'),
 ('as_ref',769,'fn as_ref(&self)->Result<&T,&E>;','fn(&Self[@b])->Result<&T,&E>[b]','none'),('as_mut',799,'fn as_mut(&mut self)->Result<&mut T,&mut E>;','fn(&mut Self[@b])->Result<&mut T,&mut E>[b]','none'),
 ('unwrap',1226,'fn unwrap(self)->T where E: core::fmt::Debug;','fn(Result<T,E>[true])->T','is_ok'),('expect',1178,'fn expect(self,msg:&str)->T where E: core::fmt::Debug;','fn(Result<T,E>[true], &str)->T','is_ok')]:
 method('Result::'+name,f'library/core/src/result.rs:{line}',rust,sig,condition=cond)
method('Result::map_err','library/core/src/result.rs:961','fn map_err<F,O:FnOnce(E)->F>(self,op:O)->Result<T,F>;','fn(Result<T,E>[@b], O)->Result<T,F>[b] where O: FnOnce(E)->F','GEN','O invocation and discarded captures are panic-free','no_panic_if(O::no_panic())')
method('Result::and_then','library/core/src/result.rs:1481','fn and_then<U,F:FnOnce(T)->Result<U,E>>(self,op:F)->Result<U,E>;','fn(Result<T,E>[@b], F)->Result<U,E>{s: s => b} where F: FnOnce(T)->Result<U,E>','GEN','F invocation and discarded captures are panic-free','no_panic_if(F::no_panic())')
raw('}')
# Structural range and indexing specifications, no blanket effect on open Index traits.
for name,fields in [('Range',[('start','Idx'),('end','Idx')]),('RangeTo',[('end','Idx')]),('RangeFrom',[('start','Idx')])]:
 decl(name+' model','library/core/src/ops/range.rs:'+str({'Range':85,'RangeFrom':201,'RangeTo':285}[name]), '#[extern_spec(core::ops)]\n#[refined_by('+', '.join(k+': Idx' for k,t in fields)+')]\nstruct '+name+'<Idx> { '+ ' '.join('#[field(Idx['+k+'])] '+k+': Idx,' for k,t in fields)+' }')
decl('SliceIndex model','library/core/src/slice/index.rs:126','#[extern_spec(core::slice)]\n#[assoc(fn in_bounds(idx: Self, len: T) -> bool)]\n#[assoc(fn output_pred(idx: Self, len: T, out: Self::Output) -> bool { true })]\ntrait SliceIndex<T> {}',note='Sealed trait. Unknown implementations have uninterpreted bounds.')
for ty,cond,result,line in [('usize','idx < len',None,179),('ops::Range<usize>','idx.start <= idx.end && idx.end <= len','idx.end-idx.start',325),('ops::RangeTo<usize>','idx.end <= len','idx.end',472),('ops::RangeFrom<usize>','idx.start <= len','len-idx.start',513),('ops::RangeFull','true','len',609)]:
 decl(ty+' SliceIndex',f'library/core/src/slice/index.rs:{line}','#[extern_spec(core::slice)]\n#[assoc(fn in_bounds(idx: Self, len: int) -> bool { '+cond+' })]\n'+ ('#[assoc(fn output_pred(idx: Self, len: int, out: int) -> bool { out == '+result+' })]\n' if result else '')+'impl<T> SliceIndex<[T]> for '+ty+' {}')
for mut in [False,True]:
 m='Mut' if mut else '';r='mut ' if mut else '';name='index_mut' if mut else 'index'
 raw(f'#[extern_spec(core::slice)] impl<T,I: SliceIndex<[T]>> ops::Index{m}<I> for [T] {{')
 raw(f'#![assoc(fn {name}_no_panic()->bool {{ true }})]')
 if not mut: raw('#![assoc(fn in_bounds(len:int, i:I)->bool { <I as SliceIndex<[T]>>::in_bounds(i,len) } fn output_pred(len:int,i:I,out:<I as SliceIndex<[T]>>::Output)->bool { <I as SliceIndex<[T]>>::output_pred(i,len,out) })]')
 method('[T]::'+name,'library/core/src/slice/index.rs:'+('31' if mut else '18'),f'fn {name}(&{r}self, index:I)->&{r}I::Output;',f'fn(&{r}Self[@n], {{I[@i] | <I as SliceIndex<[T]>>::in_bounds(i,n)}})->&{r}I::Output{{v: <I as SliceIndex<[T]>>::output_pred(i,n,v)}}',condition='index is in bounds (range start <= end <= len)')
 raw('}')
raw('#[extern_spec(core::slice)] impl<T> [T] {')
for name,line,rust,sig,cond in [
 ('len',118,'fn len(&self)->usize;','fn(&Self[@n])->usize[n]','none'),('is_empty',138,'fn is_empty(&self)->bool;','fn(&Self[@n])->bool[n == 0]','none'),
 ('first',157,'fn first(&self)->Option<&T>;','fn(&Self[@n])->Option<&T>[n > 0]','none'),('last',303,'fn last(&self)->Option<&T>;','fn(&Self[@n])->Option<&T>[n > 0]','none'),
 ('split_at',1983,'fn split_at(&self,mid:usize)->(&[T],&[T]);','fn(&Self[@n], mid:usize{mid <= n})->(&[T][mid], &[T][n-mid])','mid <= len'),
 ('split_at_mut',2017,'fn split_at_mut(&mut self,mid:usize)->(&mut [T],&mut [T]);','fn(&mut Self[@n], mid:usize{mid <= n})->(&mut [T][mid], &mut [T][n-mid])','mid <= len'),
 ('copy_from_slice',4355,'fn copy_from_slice(&mut self,src:&[T]) where T:Copy;','fn(&mut Self[@n], &[T][n])','source and destination have equal lengths'),
 ('iter',1061,'fn iter(&self)->Iter<\'_ ,T>;','fn(&Self[@n])->Iter<T>[n]','none')]:
 method('[T]::'+name,f'library/core/src/slice/mod.rs:{line}',rust,sig,condition=cond)
for name,line,r in [('get',594,''),('get_mut',622,'mut ')]:
 method('[T]::'+name,f'library/core/src/slice/mod.rs:{line}',f'fn {name}<I:SliceIndex<[T]>>(&{r}self,i:I)->Option<&{r}I::Output>;',f'fn(&{r}Self[@n], I[@i])->Option<&{r}I::Output{{v:<I as SliceIndex<[T]>>::output_pred(i,n,v)}}>[<I as SliceIndex<[T]>>::in_bounds(i,n)]')
raw('}')
decl('slice::Iter model','library/core/src/slice/iter.rs:69','#[extern_spec(core::slice)]\n#[refined_by(remaining: int)]\n#[invariant(0 <= remaining && remaining <= 18446744073709551615)]\nstruct Iter<\'a,T>;')
raw('#[extern_spec(core::slice)] #[assoc(fn finite()->bool { true } fn next_ok()->bool { true } fn remaining(x:Iter)->int { x.remaining })] impl<\'a,T> Iterator for Iter<\'a,T> {')
method('slice::Iter::next','library/core/src/slice/iter/macros.rs:157',"fn next(&mut self)->Option<&'a T>;",'fn(s: &mut Iter<T>[@n])->Option<&T>[n > 0] ensures s: Iter<T>[if n > 0 { n-1 } else { 0 }]')
raw('}')
raw('#[extern_spec(core::array)] #[assoc(fn conversion_no_panic()->bool { true })] impl<\'a,T:Copy+\'a,const N:usize> TryFrom<&\'a [T]> for [T;N] {')
method('array::try_from','library/core/src/array/mod.rs:258',"fn try_from(s:&'a [T])->Result<[T;N],TryFromSliceError>;",'fn(&[T][@n])->Result<[T;N],TryFromSliceError>[n == N]')
raw('}')
# Numeric operations used by the kernel, generated per concrete type.
for ty in ['usize','u64','u32','i32','i64']:
 raw('#[extern_spec] impl '+ty+' {')
 signed=ty.startswith('i');src='library/core/src/num/'+('int' if signed else 'uint')+'_macros.rs:'
 lo=ty+'::MIN' if signed else '0';hi=ty+'::MAX'
 for name,expr,line in [('checked_add','a+b',666 if signed else 1031),('checked_sub','a-b',805 if signed else 1186),('checked_mul','a*b',944 if signed else 1428)]:
  method(ty+'::'+name,src+str(line),f'fn {name}(self,b:{ty})->Option<{ty}>;',f'fn(a:{ty}, b:{ty})->Option<{ty}[{expr}]>[{lo} <= {expr} && {expr} <= {hi}]')
 for name,expr,line in [('saturating_add','a+b',2094 if signed else 2590),('saturating_sub','a-b',2136 if signed else 2634)]:
  method(ty+'::'+name,src+str(line),f'fn {name}(self,b:{ty})->{ty};',f'fn(a:{ty}, b:{ty})->{ty}[if {expr} < {lo} {{ {lo} }} else if {expr} > {hi} {{ {hi} }} else {{ {expr} }}]')
 if not signed:
  method(ty+'::checked_div',src+'1517',f'fn checked_div(self,b:{ty})->Option<{ty}>;',f'fn(a:{ty}, b:{ty})->Option<{ty}[a/b]>[b != 0]')
 if ty == 'u64':
  method('u64::saturating_mul',src+'2679','fn saturating_mul(self,b:u64)->u64;','fn(a:u64,b:u64)->u64[if a*b > u64::MAX { u64::MAX } else { a*b }]')
  method('u64::div_ceil',src+'3881','fn div_ceil(self,b:u64)->u64;','fn(a:u64,b:u64{b > 0})->u64[(a+b-1)/b]',condition='divisor is nonzero')
 if ty == 'usize':
  method('usize::is_power_of_two','library/core/src/num/uint_macros.rs:3985','fn is_power_of_two(self)->bool;','fn(n:usize)->bool{b: b => n > 0}')
 raw('}')
 raw('#[extern_spec(core::cmp)] impl Ord for '+ty+' {')
 for name,op in [('min','<'),('max','>')]:
  method(ty+'::'+name,'library/core/src/cmp.rs:'+('2289' if name=='min' else '2294'),f'fn {name}(self,b:{ty})->{ty};',f'fn(a:{ty}, b:{ty})->{ty}[if a {op} b {{ a }} else {{ b }}]')
 raw('}')
for name,line,rust,sig in [('size_of',375,'fn size_of<T>()->usize;','fn()->usize[T::size_of()]'),('align_of',543,'fn align_of<T>()->usize;','fn()->usize[T::align_of()]'),('replace',963,'fn replace<T>(dest:&mut T,src:T)->T;',None),('forget',191,'fn forget<T>(v:T);',None)]:
 raw('#[extern_spec(core::mem)]');method('mem::'+name,f'library/core/src/mem/mod.rs:{line}',rust,sig)
exec(Path('specs/core_extra.py').read_text())
end()

# Additional crates are populated below.
begin('flux-alloc','use alloc::{vec::Vec, sync::Arc, alloc::{Allocator,AllocatorClone,Global}};\nuse core::{ops::{Deref,DerefMut,Index,IndexMut},slice::SliceIndex};','allocator_api, allocator_ext, liballoc_internals, slice_concat_trait')
decl('Vec model','library/alloc/src/vec/mod.rs:448','#[extern_spec]\n#[refined_by(len:int)]\n#[invariant(0 <= len && len <= 18446744073709551615)]\nstruct Vec<T,A:Allocator=Global>;')
raw('#[extern_spec] impl<T> Vec<T> {')
method('Vec::new','library/alloc/src/vec/mod.rs:473','fn new()->Vec<T>;','fn()->Vec<T>[0]')
method('Vec::with_capacity','library/alloc/src/vec/mod.rs:534; library/alloc/src/raw_vec/mod.rs:466','fn with_capacity(n:usize)->Vec<T>;','fn(n:usize)->Vec<T>[0] requires n * T::size_of() <= 9223372036854775807',condition='n * size_of(T) <= isize::MAX; global allocation is available and panic-free')
raw('}')
raw('#[extern_spec] impl<T,A:Allocator> Vec<T,A> {')
method('Vec::push','library/alloc/src/vec/mod.rs:965; library/alloc/src/raw_vec/mod.rs:524','fn push(&mut self,value:T);','fn(s: &mut Vec<T,A>[@n], T) ensures s: Vec<T,A>[n+1]','MEM','amortised growth succeeds; allocator is panic-free')
raw('}')
raw('#[extern_spec] impl<T,A:Allocator> Vec<T,A> {')
for name,line,rust,sig,cat,cond in [
 ('len',3165,'fn len(&self)->usize;','fn(&Vec<T,A>[@n])->usize[n]','LIB','none'),
 ('is_empty',3190,'fn is_empty(&self)->bool;','fn(&Vec<T,A>[@n])->bool[n == 0]','LIB','none'),
 ('pop',2927,'fn pop(&mut self)->Option<T>;','fn(s: &mut Vec<T,A>[@n])->Option<T>[n > 0] ensures s: Vec<T,A>[if n > 0 { n-1 } else { 0 }]','LIB','none'),
 ('truncate',1736,'fn truncate(&mut self,n:usize);','fn(s: &mut Vec<T,A>[@old], n:usize) ensures s: Vec<T,A>[if n < old { n } else { old }]','GEN','removed T destructors are panic-free')]:
 method('Vec::'+name,f'library/alloc/src/vec/mod.rs:{line}',rust,sig,cat,cond)
for name,line,mut in [('retain',2411,''),('retain_mut',2437,'mut ')]:
 method('Vec::'+name,f'library/alloc/src/vec/mod.rs:{line}',f'fn {name}<F:FnMut(&{mut}T)->bool>(&mut self,f:F);',f'fn(s: &mut Vec<T,A>[@n], F) ensures s: Vec<T,A>{{v: 0 <= v && v <= n}}','GEN','F invocation and removed T/capture destructors are panic-free','no_panic_if(F::no_panic())')
raw('}')
for mut,line in [(False,4091),(True,4100)]:
 m='Mut' if mut else '';r='mut ' if mut else '';name='deref_mut' if mut else 'deref'
 raw(f'#[extern_spec] impl<T,A:Allocator> Deref{m} for Vec<T,A> {{')
 method('Vec::'+name,f'library/alloc/src/vec/mod.rs:{line}',f'fn {name}(&{r}self)->&{r}[T];',f'fn(&{r}Vec<T,A>[@n])->&{r}[T][n]')
 raw('}')
for mut,line in [(False,4173),(True,4182)]:
 m='Mut' if mut else '';r='mut ' if mut else '';name='index_mut' if mut else 'index'
 raw(f'#[extern_spec] impl<T,I:SliceIndex<[T]>,A:Allocator> Index{m}<I> for Vec<T,A> {{')
 method('Vec::'+name,f'library/alloc/src/vec/mod.rs:{line}',f'fn {name}(&{r}self,i:I)->&{r}I::Output;',f'fn(&{r}Vec<T,A>[@n], {{I[@i] | <I as SliceIndex<[T]>>::in_bounds(i,n)}})->_',condition='index is in bounds (range start <= end <= len)')
 raw('}')
raw('#[extern_spec(alloc::vec)]')
method('vec::from_elem_global','library/alloc/src/vec/mod.rs:4019; library/alloc/src/vec/spec_from_elem.rs:13','fn from_elem_global<T:Clone>(elem:T,n:usize)->Vec<T>;','fn(T, n:usize)->Vec<T>[n] requires n * T::size_of() <= 9223372036854775807','GEN','n * size_of(T) <= isize::MAX; Clone and discarded element destructor panic-free; global allocation available; a caller may choose the size only up to a small constant')
raw('#[extern_spec] impl<T> Arc<T> {')
method('Arc::new','library/alloc/src/rcs/arc.rs:438','fn new(v:T)->Arc<T>;',category='MEM',condition='fixed-size global allocation is available and panic-free')
raw('}')
raw('#[extern_spec] impl<T:?Sized,A:Allocator> Deref for Arc<T,A> {')
method('Arc::deref','library/alloc/src/rcs/arc.rs:2563','fn deref(&self)->&T;')
raw('}')
raw('#[extern_spec] impl<T:?Sized,A:AllocatorClone> Clone for Arc<T,A> {')
method('Arc::clone','library/alloc/src/rcs/arc.rs:2514','fn clone(&self)->Arc<T,A>;',category='GEN',condition='allocator Clone is panic-free',note='Refcount overflow aborts, not unwinds; no claim of termination.')
raw('}')
# BTreeMap callbacks cannot be expressed by F::no_panic; explicitly delegated GEN obligations.
raw('use alloc::collections::BTreeMap; use core::borrow::Borrow;')
raw('#[extern_spec] impl<K,V,A:AllocatorClone> BTreeMap<K,V,A> {')
for name,line,ret,mut in [('get',731,'Option<&\'b V>',''),('get_mut',1020,'Option<&\'b mut V>','mut '),('contains_key',993,'bool',''),('remove',1143,'Option<V>','mut ')]:
 method('BTreeMap::'+name,f'library/alloc/src/collections/btree/map.rs:{line}',f"fn {name}<'b,Q:?Sized>(&'b {mut}self,key:&Q)->{ret} where K:Borrow<Q>+Ord,Q:Ord;",category='GEN',condition='Borrow, stable lawful Ord consistent with the stored tree, allocator operations and removed K destructor are panic-free',note='No membership or cardinality promise; malformed Ord implementations are outside this conditional contract.')
method('BTreeMap::insert','library/alloc/src/collections/btree/map.rs:1059; library/alloc/src/collections/btree/map.rs:1515','fn insert(&mut self,key:K,value:V)->Option<V> where K:Ord;',category='GEN',condition='stable lawful Ord consistent with the stored tree and discarded K destructor are panic-free; allocator operations panic-free; amortised growth succeeds')
raw('}')
raw('#[extern_spec(alloc::string)] impl Clone for alloc::string::String {')
method('String::clone','library/alloc/src/string.rs:2433; library/alloc/src/vec/mod.rs:4110','fn clone(&self)->alloc::string::String;',category='MEM',condition='global allocation available and panic-free')
raw('}')
raw('#[extern_spec] impl<T> alloc::boxed::Box<T> {')
method('Box::new','library/alloc/src/boxed.rs:364; library/alloc/src/boxed.rs:322','fn new(v:T)->alloc::boxed::Box<T>;',category='MEM',condition='fixed typed allocation available and panic-free')
method('Box::new_uninit','library/alloc/src/boxed.rs:396; library/alloc/src/boxed.rs:322','fn new_uninit()->alloc::boxed::Box<core::mem::MaybeUninit<T>>;',category='MEM',condition='fixed typed allocation available and panic-free',note='No initialized-content claim.')
raw('}\n#[extern_spec] impl<T:?Sized,A:Allocator> alloc::sync::Weak<T,A> {')
method('Weak::strong_count','library/alloc/src/rcs/arc.rs:3473; library/alloc/src/rcs/arc.rs:3512','fn strong_count(&self)->usize;',note='Concurrent snapshot only; no liveness guarantee for a later upgrade.')
raw('}')
end()

begin('stoic-core-specs','use core::sync::atomic::*;','generic_atomic, atomic_internals, sized_hierarchy')
decl('Ordering model','library/core/src/sync/atomic.rs:465','#[extern_spec(core::sync::atomic)]\n#[reflect]\nenum Ordering { Relaxed, Release, Acquire, AcqRel, SeqCst }')
for ty,intty in [('AtomicBool','bool'),('AtomicU8','u8'),('AtomicU32','u32'),('AtomicU64','u64'),('AtomicUsize','usize'),('AtomicI32','i32')]:
 raw('#[extern_spec] impl '+ty+' {')
 for name,line,rust,sig,cond in [
 ('load',4315,f'fn load(&self,o:Ordering)->{intty};',f'fn(&{ty}, Ordering{{o: o != Ordering::Release && o != Ordering::AcqRel}})->{intty}','ordering is Relaxed, Acquire, or SeqCst'),
 ('store',4299,f'fn store(&self,v:{intty},o:Ordering);',f'fn(&{ty}, {intty}, Ordering{{o: o != Ordering::Acquire && o != Ordering::AcqRel}})','ordering is Relaxed, Release, or SeqCst')]:
  method(ty+'::'+name,f'library/core/src/sync/atomic.rs:{line}',rust,sig,condition=cond)
 if ty in ['AtomicBool','AtomicU64']:
  for name in (['swap'] if ty=='AtomicBool' else ['fetch_add','fetch_max']):
   method(ty+'::'+name,'library/core/src/sync/atomic.rs:'+{'swap':'902; library/core/src/sync/atomic.rs:4332','fetch_add':'3541; library/core/src/sync/atomic.rs:4350','fetch_max':'3922; library/core/src/sync/atomic.rs:4625'}[name],f'fn {name}(&self,v:{intty},o:Ordering)->{intty};',note='All five orderings valid; fetch_add wraps. No concurrent value axiom.')
 raw('}')
raw('#[extern_spec(core::str)]')
method('str::from_utf8','library/core/src/str/converts.rs:89; library/core/src/str/validations.rs:124','fn from_utf8(v:&[u8])->Result<&str,core::str::Utf8Error>;')
end()

begin('stoic-ostd-specs','use alloc::sync::Arc; use core::ops::{Deref,DerefMut};\nuse ostd::sync::{Mutex,MutexGuard,SpinLock,SpinLockGuard,SpinGuardian,PreemptDisabled,LocalIrqDisabled,Waiter,Waker,WaitQueue};\nuse ostd::task::{Task,CurrentTask};')
raw('#[extern_spec] impl<T> Mutex<T> {')
method('Mutex::new','asterinas/ostd/src/sync/mutex.rs:22','fn new(v:T)->Mutex<T>;')
raw('}\n#[extern_spec] impl<T:?Sized> Mutex<T> {')
method('Mutex::lock','asterinas/ostd/src/sync/mutex.rs:40; asterinas/ostd/src/sync/wait.rs:69','fn lock(&self)->MutexGuard<\'_,T>;',category='CTX',condition='may sleep',note='Current task and scheduler required on contention; '+SCH)
method('Mutex::get_mut','asterinas/ostd/src/sync/mutex.rs:62','fn get_mut(&mut self)->&mut T;')
raw('}')
for guard,gen,line in [('MutexGuard',"<'a,T:?Sized>",127),('SpinLockGuard',"<'a,T:?Sized,G:SpinGuardian>",151)]:
 ty=guard+"<'a,T"+(',G' if guard=='SpinLockGuard' else '')+'>'
 for mut in [False,True]:
  m='Mut' if mut else '';r='mut ' if mut else '';name='deref_mut' if mut else 'deref'
  raw(f'#[extern_spec] impl{gen} Deref{m} for {ty} {{')
  method(guard+'::'+name,'asterinas/ostd/src/sync/'+('mutex' if guard=='MutexGuard' else 'spin')+f'.rs:{line+(7 if mut else 0)}',f"fn {name}<'b>(&'b {r}self)->&'b {r}" + ('T;' if guard == 'SpinLockGuard' and not mut else f'<{ty} as Deref>::Target;'))
  raw('}')
raw('#[extern_spec] impl<T,G> SpinLock<T,G> {')
method('SpinLock::new','asterinas/ostd/src/sync/spin.rs:44','fn new(v:T)->SpinLock<T,G>;')
raw('}\n#[extern_spec] impl<T:?Sized,G:SpinGuardian> SpinLock<T,G> {')
method('SpinLock::lock','asterinas/ostd/src/sync/spin.rs:72; asterinas/ostd/src/sync/guard.rs:18','fn lock(&self)->SpinLockGuard<\'_,T,G>;',category='GEN',condition='G::guard and guard destructors are panic-free; CPU-local state initialized; preemption count not exhausted')
raw('}\n#[extern_spec] impl<T:?Sized> SpinLock<T,PreemptDisabled> {')
method('SpinLock::disable_irq','asterinas/ostd/src/sync/spin.rs:58','fn disable_irq(&self)->&SpinLock<T,LocalIrqDisabled>;')
raw('}\n#[extern_spec] impl Waiter {')
method('Waiter::new_pair','asterinas/ostd/src/sync/wait.rs:168','fn new_pair()->(Waiter,Arc<Waker>);',category='CTX',condition='current task exists',note='Task::current().unwrap(); fixed allocation available.')
method('Waiter::wait','asterinas/ostd/src/sync/wait.rs:186; asterinas/ostd/src/sync/wait.rs:259','fn wait(&self);',category='CTX',condition='may sleep',note='Scheduler initialized; '+SCH)
raw('}\n#[extern_spec] impl WaitQueue {')
method('WaitQueue::wait_until','asterinas/ostd/src/sync/wait.rs:69','fn wait_until<F:FnMut()->Option<R>,R>(&self,f:F)->R;','fn(&WaitQueue,F)->R where F:FnMut()->Option<R>','CTX','may sleep','no_panic_if(F::no_panic())','F and capture destructors panic-free; current task and scheduler available; growth succeeds.')
raw('}\n#[extern_spec] impl Waker {')
method('Waker::wake_up','asterinas/ostd/src/sync/wait.rs:249','fn wake_up(&self)->bool;',category='CTX',condition='scheduler initialized; '+SCH)
raw('}\n#[extern_spec] impl Task {')
method('Task::current','asterinas/ostd/src/task/mod.rs:87','fn current()->Option<CurrentTask>;',category='CTX',condition='CPU-local task state initialized; Some requires a current task',note='No Some guarantee: bootstrap None remains possible.')
method('Task::yield_now','asterinas/ostd/src/task/mod.rs:113; asterinas/ostd/src/task/scheduler/mod.rs:550','fn yield_now();',category='CTX',condition='may sleep',note='Scheduler initialized; '+SCH)
method('Task::start','asterinas/ostd/src/task/mod.rs:124; asterinas/ostd/src/task/scheduler/mod.rs:500','fn start(self:&Arc<Task>);',category='CTX',condition='not in atomic mode, since the new task may run at once; '+SCH,note='The task entry requires independent checking.')
method('Task::schedule_info','asterinas/ostd/src/task/mod.rs:137','fn schedule_info(&self)->&ostd::task::scheduler::info::TaskScheduleInfo;')
method('Task::data','asterinas/ostd/src/task/mod.rs:132','fn data(&self)->&alloc::boxed::Box<dyn core::any::Any+Send+Sync>;')
raw('}\n#[extern_spec] impl Deref for CurrentTask {')
method('CurrentTask::deref','asterinas/ostd/src/task/mod.rs:324','fn deref(&self)->&<CurrentTask as Deref>::Target;')
raw('}')
exec(Path('specs/ostd_extra.py').read_text())
end()

# Append proof-stage additions without renumbering the inherited declarations.
out = files['flux-alloc']
assert out.pop() == '}\n'
for ty, line, item in [('Iter',1749,"(&'a K, &'a V)"), ('Keys',2020,"&'a K"), ('Values',2092,"&'a V")]:
 raw(f"#[extern_spec] impl<'a,K:'a,V:'a> core::iter::Iterator for alloc::collections::btree_map::{ty}<'a,K,V> {{")
 method(f'BTreeMap::{ty}::next',f'library/alloc/src/collections/btree/map.rs:{line}; library/alloc/src/collections/btree/navigate.rs:156',f'fn next(&mut self)->Option<{item}>;',condition='valid safe-library iterator state: remaining length agrees with unvisited tree edges',note='Source-reviewed: zero length returns None; otherwise traversal has a next edge. No allocation, Ord, Clone, user callback or element destruction. Host mixed-direction/exhaustion checks and Flux positive/negative probes; no cardinality or membership refinement.')
 raw('}')
end()

exec(Path('specs/stage2.py').read_text())
exec(Path('specs/stage3.py').read_text())
exec(Path('specs/stage4.py').read_text())
exec(Path('specs/stage5.py').read_text())
exec(Path('specs/stage6.py').read_text())
for crate,parts in files.items():
 Path('specs',crate,'src/lib.rs').write_text('// Generated by specs/generate.py; edit the generator.\n'+''.join(parts))
Path('specs/ledger.json').write_text(json.dumps(ledger,indent=2)+'\n')
