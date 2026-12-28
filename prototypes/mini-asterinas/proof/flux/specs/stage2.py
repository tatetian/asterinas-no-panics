# Executed by generate.py. Contracts added for MiniAsterinas after the first proof pass.
import glob,re as _re,subprocess as _sp
_SYS=_sp.check_output(['rustc','+nightly-2026-11-23','--print','sysroot'],text=True).strip()+'/lib/rustlib/src/rust/'
def auto(decl):
 """The unrefined Flux signature of a Rust declaration; no_panic_if needs one to be written."""
 decl=decl.split('\n')[-1]
 m=_re.match(r"(?:unsafe )?fn \w+(?:<(.*?)>)?\((.*)\)(?:->(.*?))?(?: where (.*))?;$",decl); g,params,ret,wh=m.groups()
 ps=[]; depth=0; cur=''
 for ch in params:
  if ch in '<([': depth+=1
  if ch in ')]' or (ch=='>' and not cur.endswith('-')): depth-=1
  if ch==',' and depth==0: ps.append(cur); cur=''
  else: cur+=ch
 if cur: ps.append(cur)
 ty=lambda p: {'self':'Self','mut self':'Self','&self':'&Self','&mut self':'&mut Self'}.get(p.strip()) or p.split(':',1)[1].strip()
 bounds=[b.strip() for b in _re.findall(r"(\w+:(?:FnOnce|FnMut|Fn)\((?:[^()]|\([^()]*\))*\)(?:->(?:bool|\([^()]*\)|Option<\w+>|Result<\w+,\w+>|&?\w+))?)",(g or '')+','+(wh or ''))]
 bounds=[b for b in bounds if '&' not in b]
 return 'fn('+','.join(ty(p) for p in ps)+')'+(f'->{ret}' if ret else '')+(' where '+', '.join(bounds) if bounds else '')
_method=method
def method(name,src,rust,sig=None,**k):
 if sig is None and 'no_panic_if' in k.get('effect',''): sig=auto(rust)
 _method(name,src,rust,sig,**k)
def at(path,pattern,nth=0):
 """The citation path:line of the nth line that contains pattern."""
 hits=glob.glob('/root/.cargo/registry/src/*/'+path[9:]) if path.startswith('registry/') else [(_SYS if path.startswith('library/') else '')+path]
 lines=[i for i,l in enumerate(open(hits[0]).read().split('\n'),1) if pattern in l]
 assert len(lines)>nth,(path,pattern)
 return f'{path}:{lines[nth]}'
def block(crate,header,methods,attrs=''):
 global out
 out=files[crate]; assert out.pop()=='}\n'
 raw(f'{attrs}#[extern_spec{header}')
 for m in methods: method(*m[:3],**m[3])
 raw('}'); end()
def merge(crate,start,methods,skip=0):
 """Adds methods to the existing block whose attribute line contains start."""
 global out
 parts=files[crate]; i=[i for i,l in enumerate(parts) if 'extern_spec' in l and start in l][skip]
 j=next(j for j in range(i+1,len(parts)) if parts[j].startswith('}')); out=[]
 for m in methods: method(*m[:3],**m[3])
 parts[j:j]=out
C='library/core/src/'; A='library/alloc/src/'
IT=C+'iter/traits/iterator.rs'
# 1. Consumers of the open Iterator trait: panic-free only if next and the callback are.
_tmp=[]; _core=files['flux-core']; out=_tmp
_n='<Self as Iterator>::next_ok()'
for name,gen,arg,ret in [('any','F:FnMut(Self::Item)->bool','f:F','bool'),('position','P:FnMut(Self::Item)->bool','predicate:P','Option<usize>'),
  ('find_map','B,F:FnMut(Self::Item)->Option<B>','f:F','Option<B>')]:
 g=gen.split(':')[0].split(',')[-1]
 method('Iterator::'+name,at(IT,f'fn {name}<'),f'fn {name}<{gen}>(&mut self,{arg})->{ret} where Self:Sized;',category='GEN',condition='next and the callback are panic-free; items are dropped without panicking',effect=f'no_panic_if({_n} && {g}::no_panic())')
method('Iterator::find',at(IT,'fn find<'),'fn find<P:FnMut(&Self::Item)->bool>(&mut self,predicate:P)->Option<Self::Item> where Self:Sized;',category='GEN',condition='next and the callback are panic-free; items are dropped without panicking',effect=f'no_panic_if({_n} && P::no_panic())')
method('Iterator::collect',at(IT,'fn collect<'),'fn collect<B:core::iter::FromIterator<Self::Item>>(self)->B where Self:Sized;',category='MEM',condition='next is panic-free; B is a standard collection; the number of items is bounded by data already in memory',effect=f'no_panic_if({_n})')
_i=next(i for i,l in enumerate(_core) if 'fn enumerate(self)' in l)
_core[_i+1:_i+1]=_tmp
# 2. Adapters pass the promise through; they add no panic of their own.
def adapter(ty,file,impl,bound,ok,item,name='next',sig=None):
 block('flux-core',f'(core::iter)] #[assoc(fn next_ok()->bool {{ {ok} }})] impl<{impl}> Iterator for core::iter::{ty} where {bound} {{',
  [(ty.split('<')[0]+'::next',at(C+f'iter/adapters/{file}.rs','fn next(&mut self)'),f'fn next(&mut self)->Option<{item}>;',dict(category='GEN',condition='the inner iterator and the callback are panic-free',effect=f'no_panic_if({ok})'))])
adapter('Map<I,F>','map','B,I:Iterator,F','F:FnMut(I::Item)->B','<I as Iterator>::next_ok() && F::no_panic()','B')
adapter('Filter<I,P>','filter','I:Iterator,P','P:FnMut(&I::Item)->bool','<I as Iterator>::next_ok() && P::no_panic()','I::Item')

adapter('FilterMap<I,F>','filter_map','B,I:Iterator,F','F:FnMut(I::Item)->Option<B>','<I as Iterator>::next_ok() && F::no_panic()','B')
adapter('Take<I>','take','I','I:Iterator','<I as Iterator>::next_ok()','<I as Iterator>::Item')
adapter('Skip<I>','skip','I','I:Iterator','<I as Iterator>::next_ok()','<I as Iterator>::Item')
adapter('Zip<A,B>','zip','A,B','A:Iterator,B:Iterator','<A as Iterator>::next_ok() && <B as Iterator>::next_ok()','<core::iter::Zip<A,B> as Iterator>::Item')
CLONE='the Clone implementation of the item is panic-free (Arc, integers, String and plain records)'
def leaf(crate,header,name,src,item,extra=(),cond='valid safe-library iterator state',cat='LIB'):
 block(crate,header,[(name+'::next',src,f'fn next(&mut self)->Option<{item}>;',dict(category=cat,condition=cond))]+list(extra),attrs='#[assoc(fn next_ok()->bool { true })] ')
def m(name,src,decl,**k): return (name,src,decl,k)
block('flux-core',"(core::iter)] #[assoc(fn next_ok()->bool { <I as Iterator>::next_ok() })] impl<'a,I:Iterator<Item=&'a T>,T:'a+Clone> Iterator for core::iter::Cloned<I> {",[m('Cloned::next',at(C+'iter/adapters/cloned.rs','fn next(&mut self)'),'fn next(&mut self)->Option<T>;',category='GEN',condition=CLONE+'; the inner iterator is panic-free',effect='no_panic_if(<I as Iterator>::next_ok())')])
block('flux-core',"(core::iter)] #[assoc(fn next_ok()->bool { <I as Iterator>::next_ok() })] impl<'a,I:Iterator<Item=&'a T>,T:'a+Copy> Iterator for core::iter::Copied<I> {",[m('Copied::next',at(C+'iter/adapters/copied.rs','fn next(&mut self)'),'fn next(&mut self)->Option<T>;',category='GEN',condition='the inner iterator is panic-free',effect='no_panic_if(<I as Iterator>::next_ok())')])
S=C+'str/mod.rs'; P='<P:core::str::pattern::Pattern>'; PC='the pattern is a char, a &str, a &String or char::is_whitespace, whose searchers do not panic; a closure that can panic is not allowed'
files['flux-core'][0]=files['flux-core'][0].replace('step_trait','step_trait, pattern')
block('flux-core',"] impl str {",[
 m('str::starts_with',at(S,'fn starts_with<'),f'fn starts_with{P}(&self,pat:P)->bool;',category='GEN',condition=PC),
 m('str::contains',at(S,'fn contains<'),f'fn contains{P}(&self,pat:P)->bool;',category='GEN',condition=PC),
 m('str::strip_prefix',at(S,'fn strip_prefix<'),f"fn strip_prefix{P}(&self,prefix:P)->Option<&str>;",category='GEN',condition=PC),
 m('str::split_once',at(S,'fn split_once<'),f"fn split_once{P}(&self,delimiter:P)->Option<(&str,&str)>;",category='GEN',condition=PC),
 m('str::trim',at(S,'fn trim('),"fn trim(&self)->&str;"),
 m('str::split',at(S,'fn split<'),f"fn split{P}(&self,pat:P)->core::str::Split<'_,P>;",category='GEN',condition=PC),
 m('str::parse',at(S,'fn parse<'),"fn parse<F:core::str::FromStr>(&self)->Result<F,F::Err>;",category='GEN',condition='F is a primitive integer type, whose from_str reports errors'),
])
RS="where for<'a> P::Searcher<'a>:core::str::pattern::ReverseSearcher<'a>"
merge('flux-core',"impl str {",[
 m('str::ends_with',at(S,'fn ends_with<'),f"fn ends_with{P}(&self,pat:P)->bool {RS};",category='GEN',condition=PC),
 m('str::rsplit_once',at(S,'fn rsplit_once<'),f"fn rsplit_once{P}(&self,delimiter:P)->Option<(&str,&str)> {RS};",category='GEN',condition=PC),
 m('str::trim_end_matches',at(S,'fn trim_end_matches<'),f"fn trim_end_matches{P}(&self,pat:P)->&str {RS};",category='GEN',condition=PC),
 m('str::rsplit',at(S,'fn rsplit<'),f"fn rsplit{P}(&self,pat:P)->core::str::RSplit<'_,P> {RS};",category='GEN',condition=PC),
])
merge('flux-core',"impl<T> Option<T> {",[
 m('Option::get_or_insert',at(C+'option.rs','fn get_or_insert('),'fn get_or_insert(&mut self,value:T)->&mut T;',sig='fn(s: &mut Option<T>, T)->&mut T ensures s: Option<T>[true]'),
 m('Option::inspect',at(C+'option.rs','fn inspect<'),'fn inspect<F:FnOnce(&T)>(self,f:F)->Option<T>;',category='GEN',condition='the callback is panic-free',sig='fn(Option<T>[@b],F)->Option<T>[b]',effect='no_panic_if(F::no_panic())'),
])
block('flux-core',"] impl<'a,T> Option<&'a T> {",[m('Option::cloned',at(C+'option.rs','fn cloned('),'fn cloned(self)->Option<T> where T:Clone;',category='GEN',condition=CLONE,sig='fn(Option<&T>[@b])->Option<T>[b]')])
block('flux-core',"] impl<T:Clone> Clone for Option<T> {",[m('Option::clone',at(C+'option.rs','fn clone(&self)'),'fn clone(&self)->Option<T>;',category='GEN',condition=CLONE,sig='fn(&Option<T>[@b])->Option<T>[b]')])
SL=C+'slice/mod.rs'
merge('flux-core',"impl<T> [T] {",[
 m('slice::contains',at(SL,'fn contains('),'fn contains(&self,x:&T)->bool where T:PartialEq;',category='GEN',condition='PartialEq of the element is panic-free (integers)'),
 m('slice::starts_with',at(SL,'fn starts_with('),'fn starts_with(&self,needle:&[T])->bool where T:PartialEq;',category='GEN',condition='PartialEq of the element is panic-free (integers)'),
 m('slice::fill',at(SL,'fn fill('),'fn fill(&mut self,value:T) where T:Clone;',category='GEN',condition=CLONE,sig='fn(s: &mut [T][@n], T) ensures s: [T][n]'),
 m('slice::chunks_mut',at(SL,'fn chunks_mut('),"fn chunks_mut(&mut self,chunk_size:usize)->core::slice::ChunksMut<'_,T>;",condition='the chunk size is not zero',sig='fn(&mut [T], usize{n: n > 0})->core::slice::ChunksMut<T>'),
])

leaf('flux-core',"(core::str)] impl<'a,P:core::str::pattern::Pattern> Iterator for core::str::Split<'a,P> {",'str::Split',at(C+'str/iter.rs','fn next(&mut self)',4),"&'a str",cond=PC,cat='GEN')
leaf('flux-core',"(core::str)] impl<'a,P:core::str::pattern::Pattern> Iterator for core::str::RSplit<'a,P> where for<'b> P::Searcher<'b>:core::str::pattern::ReverseSearcher<'b> {",'str::RSplit',at(C+'str/iter.rs','fn next(&mut self)',4),"&'a str",cond=PC,cat='GEN')
leaf('flux-core','(core::array)] impl<T,const N:usize> Iterator for core::array::IntoIter<T,N> {','array::IntoIter',at(C+'array/iter.rs','fn next(&mut self)'),'<core::array::IntoIter<T,N> as Iterator>::Item')
leaf('flux-core',"(core::slice)] impl<'a,T> Iterator for core::slice::IterMut<'a,T> {",'slice::IterMut',at(C+'slice/iter/macros.rs','fn next(&mut self)'),"&'a mut T")
leaf('flux-core',"(core::slice)] impl<'a,T> Iterator for core::slice::ChunksMut<'a,T> {",'slice::ChunksMut',at(C+'slice/iter.rs',"impl<'a, T> Iterator for ChunksMut<'a, T>"),"&'a mut [T]")
_i=next(i for i,l in enumerate(files['flux-core']) if 'Iterator for Iter<' in l and 'extern_spec' in l)
_j=next(i for i in range(_i+1,len(files['flux-core'])) if files['flux-core'][i].startswith('}'))
_tmp=[]; out=_tmp
MAC=C+'slice/iter/macros.rs'
method('slice::Iter::any',at(MAC,'fn any<F>'),"fn any<F:FnMut(&'a T)->bool>(&mut self,f:F)->bool;",category='GEN',condition='the callback is panic-free',effect='no_panic_if(F::no_panic())')
method('slice::Iter::position',at(MAC,'fn position<P>'),"fn position<P:FnMut(&'a T)->bool>(&mut self,predicate:P)->Option<usize>;",category='GEN',condition='the callback is panic-free',effect='no_panic_if(P::no_panic())')
files['flux-core'][_j:_j]=_tmp
block('flux-core',"(core::cmp)] impl<'b,'a,A:?Sized+PartialEq<B>+'a,B:?Sized+'b> PartialEq<&'b B> for &'a A {",[
 m('&A::eq',at(C+'cmp.rs','impl<A: ?Sized, B: ?Sized> const PartialEq<&B> for &A') if False else at(C+'cmp.rs','PartialEq<&B> for &A'),"fn eq(&self,other:&&'b B)->bool;",category='GEN',condition='PartialEq of the referent is panic-free (str, integers, byte slices and byte arrays)'),
 m('&A::ne',at(C+'cmp.rs','PartialEq<&B> for &A'),"fn ne(&self,other:&&'b B)->bool;",category='GEN',condition='PartialEq of the referent is panic-free (str, integers, byte slices and byte arrays)')])
FM='every formatted value is an integer, a character, a str, a String, a Cow<str> or a derived Debug of these, whose formatting returns Ok and does not panic'
block('flux-core',"(core::fmt)] trait Write {",[m('fmt::Write::write_fmt',at(C+'fmt/mod.rs','fn write_fmt(&mut self'),"fn write_fmt(&mut self,args:core::fmt::Arguments<'_>)->core::fmt::Result;",category='FMT',condition=FM+'; the writer is a String')])
# --- alloc
BT=A+'collections/btree/map.rs'; VD=A+'collections/vec_deque/'
ORD='Ord of the key is panic-free (integers, tuples of integers, String)'
files['flux-core'][0]=files['flux-core'][0]
block('flux-core',"(core::ops)] #[assoc(fn one_sided()->bool { false })] trait RangeBounds<T:?Sized> {",[])
for r,l in [('RangeTo<T>','for RangeTo<T>'),('RangeToInclusive<T>','for RangeToInclusive<T>'),('RangeFrom<T>','for RangeFrom<T>')]:
 block('flux-core',f"(core::ops)] #[assoc(fn one_sided()->bool {{ true }})] impl<T> ops::RangeBounds<T> for ops::{r} {{",[])
merge('flux-alloc',"impl<K,V,A:AllocatorClone> BTreeMap<K,V,A> {",[
 m('BTreeMap::range',at(BT,'pub fn range<'),"fn range<T:?Sized+Ord,R:core::ops::RangeBounds<T>>(&self,range:R)->alloc::collections::btree_map::Range<'_,K,V> where K:Borrow<T>+Ord;",category='GEN',condition='the range has one bound (a two-sided range panics if start > end); '+ORD,effect='no_panic_if(<R as core::ops::RangeBounds<T>>::one_sided())',sig='fn(&BTreeMap<K,V,A>,R)->alloc::collections::btree_map::Range<K,V>'),
 m('BTreeMap::pop_first',at(BT,'pub fn pop_first'),'fn pop_first(&mut self)->Option<(K,V)> where K:Ord;',category='GEN',condition=ORD),
 m('BTreeMap::first_key_value',at(BT,'pub fn first_key_value'),"fn first_key_value(&self)->Option<(&K,&V)> where K:Ord;",category='GEN',condition=ORD),
 m('BTreeMap::entry',at(BT,'pub fn entry('),"fn entry(&mut self,key:K)->alloc::collections::btree_map::Entry<'_,K,V,A> where K:Ord;",category='GEN',condition=ORD),
 m('BTreeMap::retain',at(BT,'pub fn retain<'),"fn retain<F:FnMut(&K,&mut V)->bool>(&mut self,f:F) where K:Ord;",category='GEN',condition='the callback and the destructors of removed entries are panic-free; '+ORD,effect='no_panic_if(F::no_panic())'),
])
block('flux-alloc',"(alloc::collections::btree_map)] impl<K:Clone,V:Clone,A:AllocatorClone> Clone for BTreeMap<K,V,A> {",[m('BTreeMap::clone',at(BT,'Clone for BTreeMap<K, V, A>'),'fn clone(&self)->BTreeMap<K,V,A>;',category='MEM',condition=CLONE)])
for ty,item in [('Range',"(&'a K,&'a V)"),('IterMut',"(&'a K,&'a mut V)")]:
 leaf('flux-alloc',f"] impl<'a,K,V> core::iter::Iterator for alloc::collections::btree_map::{ty}<'a,K,V> {{",'BTreeMap::'+ty,at(BT,f"Iterator for {ty}<'a, K, V>"),item)
block('flux-alloc',"] impl<'a,K,V> core::iter::DoubleEndedIterator for alloc::collections::btree_map::Range<'a,K,V> {",[m('BTreeMap::Range::next_back',at(BT,"DoubleEndedIterator for Range<'a, K, V>"),"fn next_back(&mut self)->Option<(&'a K,&'a V)>;",condition='valid safe-library iterator state')])
leaf('flux-alloc','(alloc::vec)] impl<T,A:Allocator> core::iter::Iterator for alloc::vec::IntoIter<T,A> {','vec::IntoIter',at(A+'vec/into_iter.rs','fn next(&mut self)'),'T')
leaf('flux-alloc',"] impl<'a,T> core::iter::Iterator for alloc::collections::vec_deque::Iter<'a,T> {",'VecDeque::Iter',at(VD+'iter.rs','fn next(&mut self)'),"&'a T")
block('flux-alloc',"(alloc::vec)] impl<T,A:Allocator> core::iter::IntoIterator for Vec<T,A> {",[m('Vec::into_iter',at(A+'vec/mod.rs','fn into_iter(self)'),'fn into_iter(self)-><Vec<T,A> as core::iter::IntoIterator>::IntoIter;')])
block('flux-alloc',"(alloc::vec)] impl<T:Clone,A:AllocatorClone> Clone for Vec<T,A> {",[m('Vec::clone',at(A+'vec/mod.rs','fn clone(&self)'),'fn clone(&self)->Vec<T,A>;',category='MEM',condition=CLONE,sig='fn(&Vec<T,A>[@n])->Vec<T,A>[n]')])
merge('flux-alloc',"impl<T,A:Allocator> Vec<T,A> {",[m('Vec::clear',at(A+'vec/mod.rs','pub fn clear('),'fn clear(&mut self);',category='GEN',condition='the destructors of the elements are panic-free',sig='fn(s: &mut Vec<T,A>) ensures s: Vec<T,A>[0]')],skip=1)
block('flux-alloc',"] impl<T:Clone,A:Allocator> Vec<T,A> {",[
 m('Vec::extend_from_slice',at(A+'vec/mod.rs','pub fn extend_from_slice('),'fn extend_from_slice(&mut self,other:&[T]);',category='MEM',condition=CLONE+'; the source is already in memory',sig='fn(s: &mut Vec<T,A>, &[T]) ensures s: Vec<T,A>'),
 m('Vec::resize',at(A+'vec/mod.rs','pub fn resize('),'fn resize(&mut self,new_len:usize,value:T);',category='MEM',condition='new_len * size_of(T) <= isize::MAX; '+CLONE,sig='fn(s: &mut Vec<T,A>, n: usize, T) requires n * T::size_of() <= 9223372036854775807 ensures s: Vec<T,A>[n]')])
block('flux-alloc',"] impl<T,A:Allocator> alloc::collections::VecDeque<T,A> {",[
 m('VecDeque::push_back',at(VD+'mod.rs','pub fn push_back('),'fn push_back(&mut self,value:T);',category='MEM',condition='amortized growth of a queue already in memory'),
 m('VecDeque::push_front',at(VD+'mod.rs','pub fn push_front('),'fn push_front(&mut self,value:T);',category='MEM',condition='amortized growth of a queue already in memory'),
 m('VecDeque::pop_front',at(VD+'mod.rs','pub fn pop_front('),'fn pop_front(&mut self)->Option<T>;'),
 m('VecDeque::remove',at(VD+'mod.rs','pub fn remove('),'fn remove(&mut self,index:usize)->Option<T>;',note='An index past the end returns None.'),
 m('VecDeque::iter',at(VD+'mod.rs','pub fn iter('),"fn iter(&self)->alloc::collections::vec_deque::Iter<'_,T>;"),
 m('VecDeque::retain',at(VD+'mod.rs','pub fn retain<'),'fn retain<F:FnMut(&T)->bool>(&mut self,f:F);',category='GEN',condition='the callback and the destructors of removed elements are panic-free',effect='no_panic_if(F::no_panic())')])
ST=A+'string.rs'
block('flux-alloc',"] impl alloc::string::String {",[
 m('String::from_utf8',at(ST,'pub fn from_utf8('),'fn from_utf8(vec:Vec<u8>)->Result<alloc::string::String,alloc::string::FromUtf8Error>;'),
 m('String::from_utf8_lossy',at(ST,'pub fn from_utf8_lossy('),"fn from_utf8_lossy(v:&[u8])->alloc::borrow::Cow<'_,str>;",category='MEM',condition='the source is already in memory')])
block('flux-alloc',"(alloc::string)] impl<T:core::fmt::Display+?Sized> alloc::string::ToString for T {",[m('ToString::to_string',at(ST,'ToString for T'),'fn to_string(&self)->alloc::string::String;',category='FMT',condition=FM)])
block('flux-alloc',"(alloc::string)] impl<'a> core::ops::Add<&'a str> for alloc::string::String {",[m('String::add',at(ST,'impl Add<&str> for String'),"fn add(self,other:&'a str)->alloc::string::String;",category='MEM',condition='the operands are already in memory')])
block('flux-alloc',"] impl<T:?Sized,A:Allocator> Arc<T,A> {",[m('Arc::downgrade',at(A+'rcs/arc.rs','pub fn downgrade('),'fn downgrade(this:&Arc<T,A>)->alloc::sync::Weak<T,A> where A:AllocatorClone;',condition='fewer than isize::MAX weak references exist')])
merge('flux-alloc',"impl<T:?Sized,A:Allocator> alloc::sync::Weak<T,A> {",[m('Weak::upgrade',at(A+'rcs/arc.rs','pub fn upgrade('),'fn upgrade(&self)->Option<Arc<T,A>> where A:AllocatorClone;',condition='fewer than isize::MAX strong references exist')])
out=files['flux-alloc']; out.pop()
method('fmt::format',at(A+'fmt.rs','pub fn format('),"#[extern_spec(alloc::fmt)]\nfn format(args:core::fmt::Arguments<'_>)->alloc::string::String;",category='FMT',condition=FM)
end()

# Existing btree iterators: say that next is panic-free, so that any, find and the adapters apply.
for ty in ('Iter','Keys','Values'):
 i=next(i for i,l in enumerate(files['flux-alloc']) if f'for alloc::collections::btree_map::{ty}<' in l)
 files['flux-alloc'][i]=files['flux-alloc'][i].replace('#[extern_spec]','#[assoc(fn next_ok()->bool { true })] #[extern_spec]',1)
JN='the pieces are already in memory, so their total length fits in isize'
block('flux-alloc',"(alloc::slice)] impl<T> [T] {",[m('slice::join',at(A+'slice.rs','fn join<Separator>'),'fn join<Separator>(&self,sep:Separator)-><[T] as alloc::slice::Join<Separator>>::Output where [T]:alloc::slice::Join<Separator>;',category='MEM',condition=JN)])
for l,r in [('String','str'),('String',"&'a str")]:
 g="<'a>" if "'a" in r else ''
 block('flux-alloc',f"(alloc::string)] impl{g} PartialEq<{r}> for {l} {{".replace(' String {',' alloc::string::String {'),[
  m(f'String::eq({r})',at(ST,'impl_eq! { String, '+r.replace("'a ",'')),f'fn eq(&self,other:&{r})->bool;'),m(f'String::ne({r})',at(ST,'impl_eq! { String, '+r.replace("'a ",'')),f'fn ne(&self,other:&{r})->bool;')])
# --- OSTD
K='stoic-ostd-specs'; O='asterinas/ostd/src/'
files[K][0]=files[K][0]
q=lambda f,s,n=0: at(O+f,s,n)
BOOT='called once during boot, after OSTD is initialized'
i=next(i for i,l in enumerate(files[K]) if 'extern_spec] impl WaitQueue' in l)
merge(K,'impl WaitQueue {',[m('WaitQueue::wake_one',q('sync/wait.rs','pub fn wake_one'),'fn wake_one(&self)->bool;',category='CTX',condition='scheduler initialized; '+SCH,note='Uses an IRQ-disabling lock internally.')])
block(K,"] impl<'a,G:ostd::task::atomic_mode::InAtomicMode> ostd::mm::tlb::TlbFlusher<'a,G> {",[
 m('TlbFlusher::dispatch_tlb_flush',q('mm/tlb.rs','pub fn dispatch_tlb_flush'),'fn dispatch_tlb_flush(&mut self);',category='OSTD',condition='fewer than isize::MAX queued operations; interrupt callbacks of OSTD are panic-free'),
 m('TlbFlusher::sync_tlb_flush',q('mm/tlb.rs','pub fn sync_tlb_flush'),'fn sync_tlb_flush(&mut self);',category='CTX',condition='local interrupts are enabled, so that other CPUs can be waited for')])
block(K,"(ostd::mm::frame)] impl<M:ostd::mm::frame::meta::AnyFrameMeta+?Sized> Clone for Frame<M> {",[m('Frame::clone',q('mm/frame/mod.rs','Clone for Frame<M>'),'fn clone(&self)->Frame<M>;',category='OSTD',condition='fewer than 2^63 references exist (OSTD aborts on overflow)')])
def free(path,src,rust,**k):
 global out
 out=files[K]; assert out.pop()=='}\n'; mod,name=path.rsplit('::',1)
 method(path,src,f'#[extern_spec({mod})]\n{rust}',**k); end()
free('ostd::power::poweroff',q('power.rs','pub fn poweroff'),'fn poweroff(c:ostd::power::ExitCode)->!;',category='OSTD',condition='the registered handler is panic-free; reached only when the system is being shut down')
free('ostd::console::early_print',q('console/mod.rs','pub fn early_print'),"fn early_print(a:core::fmt::Arguments<'_>);",category='FMT',condition=FM+'; writing to the serial port returns Ok')
free('ostd::timer::register_callback_on_cpu',q('timer/mod.rs','pub fn register_callback_on_cpu'),"fn register_callback_on_cpu<F:Fn()+Sync+Send+'static>(f:F);",category='CTX',condition=BOOT+'; not called from a timer callback, which would borrow the list twice; the callback body is checked with this crate')
free('ostd::task::scheduler::enable_preemption_on_cpu',q('task/scheduler/mod.rs','pub fn enable_preemption_on_cpu'),'fn enable_preemption_on_cpu();',category='CTX',condition=BOOT+', after inject_scheduler')
free('ostd::log::set_max_level',q('log/logger.rs','pub fn set_max_level'),'fn set_max_level(f:ostd::log::LevelFilter);')
merge(K,'impl ostd::task::scheduler::info::AtomicCpuId {',[m('AtomicCpuId::set_if_is_none',q('task/scheduler/info.rs','pub fn set_if_is_none'),'fn set_if_is_none(&self,c:ostd::cpu::CpuId)->Result<(),ostd::cpu::CpuId>;',category='OSTD',condition='the stored value is NONE or a valid CPU, by the invariant of the type')])
block(K,'] impl ostd::boot::memory_region::MemoryRegion {',[m('MemoryRegion::typ',q('boot/memory_region.rs','pub fn typ'),'fn typ(&self)->ostd::boot::memory_region::MemoryRegionType;'),m('MemoryRegion::len',q('boot/memory_region.rs','pub fn len'),'fn len(&self)->usize;')])
AL='the end of the accessed range is aligned to the size of T (true of a reader or writer over a whole frame), so the remaining length decides the alignment'
IOM='mm/io/mod.rs'
block(K,"] impl<'a> VmReader<'a,Fallible> {",[m('VmReader::atomic_load',q(IOM,'pub fn atomic_load<'),'fn atomic_load<T:ostd::mm::PodAtomic>(&self)->ostd::Result<T>;',category='OSTD',condition=AL,sig='fn(&VmReader<Fallible>[@n])->Result<T,ostd::Error> requires n % T::size_of() == 0')])
block(K,"] impl<'a> VmWriter<'a,Fallible> {",[m('VmWriter::atomic_compare_exchange',q(IOM,'pub fn atomic_compare_exchange<'),"fn atomic_compare_exchange<T:ostd::mm::PodAtomic+Eq>(&self,r:&VmReader<'_,Fallible>,a:T,b:T)->ostd::Result<(T,bool)>;",category='OSTD',condition=AL+'; the reader and the writer end at the same address',sig='fn(&VmWriter<Fallible>[@n],&VmReader<Fallible>[@k],T,T)->Result<(T,bool),ostd::Error> requires n == k && n % T::size_of() == 0')])

# --- second round
i=next(i for i,l in enumerate(files['flux-core']) if 'Iterator for core::iter::Enumerate<I>' in l)
files['flux-core'][i]=files['flux-core'][i].replace('#[extern_spec(core::iter)]','#[extern_spec(core::iter)] #[assoc(fn next_ok()->bool { <I as Iterator>::next_ok() })]',1)
_i=next(i for i,l in enumerate(files['flux-core']) if 'fn enumerate(self)' in l); _tmp=[]; out=_tmp
method('Iterator::zip',at(IT,'fn zip<'),'fn zip<U:IntoIterator>(self,other:U)->core::iter::Zip<Self,U::IntoIter> where Self:Sized;',category='GEN',condition='into_iter of the second operand is panic-free (arrays and standard iterators)')
files['flux-core'][_i+1:_i+1]=_tmp
leaf('flux-core',"(core::str)] impl<'a> Iterator for core::str::Chars<'a> {",'str::Chars',at(C+'str/iter.rs',"Iterator for Chars<'a>"),'char')
leaf('flux-core',"(core::str)] impl<'a> Iterator for core::str::SplitWhitespace<'a> {",'str::SplitWhitespace',at(C+'str/iter.rs',"Iterator for SplitWhitespace<'a>"),"&'a str")
block('flux-core',"(core::array)] impl<T:PartialEq<U>,U,const N:usize> PartialEq<[U;N]> for [T;N] {",[m('array::eq',at(C+'array/equality.rs','fn eq('),'fn eq(&self,other:&[U;N])->bool;',category='GEN',condition='PartialEq of the element is panic-free (integers)')])
def cfree(path,src,rust,crate='flux-core',**k):
 global out
 out=files[crate]; assert out.pop()=='}\n'; mod,name=path.rsplit('::',1)
 method(path,src,f'#[extern_spec({mod})]\n{rust}',**k); end()
cfree('core::array::from_fn',at(C+'array/mod.rs','pub const fn from_fn<'),'fn from_fn<T,const N:usize,F:FnMut(usize)->T>(f:F)->[T;N];',category='GEN',condition='the callback is panic-free',effect='no_panic_if(F::no_panic())')
cfree('core::intrinsics::discriminant_value',at(C+'intrinsics/mod.rs','fn discriminant_value<'),'fn discriminant_value<T>(v:&T)-><T as core::marker::DiscriminantKind>::Discriminant;',note='A compiler intrinsic that reads the tag.')
cfree('alloc::boxed::box_assume_init_into_vec_unsafe',at(A+'boxed.rs','fn box_assume_init_into_vec_unsafe<'),'fn box_assume_init_into_vec_unsafe<T,const N:usize>(b:alloc::boxed::Box<core::mem::MaybeUninit<[T;N]>>)->Vec<T>;','flux-alloc',category='MEM',condition='the elements are already on the heap',note='The tail of the vec! macro, for which the elements are initialized.')
EXT="'fn(&mut Self,I)'"
II='<<I as core::iter::IntoIterator>::IntoIter as core::iter::Iterator>::next_ok()'
def ext(ty,head,arg,src,cond):
 block('flux-alloc',head,[m(ty+'::extend',src,f'fn extend<I:core::iter::IntoIterator<Item={arg}>>(&mut self,iter:I);',category='MEM',condition=cond,effect=f'no_panic_if({II})',sig='fn(s: &mut Self,I) ensures s: Self' if False else None)])
EC='into_iter of the argument is panic-free (arrays, vectors and standard adapters); next is panic-free; the items are bounded by data already in memory'
ext('Vec',"(alloc::vec)] impl<T,A:Allocator> core::iter::Extend<T> for Vec<T,A> {",'T',at(A+'vec/mod.rs','Extend<T> for Vec<T, A>'),EC)
ext('BTreeMap',"(alloc::collections::btree_map)] impl<K:Ord,V,A:AllocatorClone> core::iter::Extend<(K,V)> for BTreeMap<K,V,A> {",'(K,V)',at(BT,'Extend<(K, V)>'),EC+'; '+ORD)
ext('VecDeque',"(alloc::collections::vec_deque)] impl<'a,T:'a+Copy,A:Allocator> core::iter::Extend<&'a T> for alloc::collections::VecDeque<T,A> {","&'a T",at(VD+'mod.rs',"Extend<&'a T> for VecDeque"),EC)
block('flux-alloc',"] impl<'a,K:Ord,V,A:AllocatorClone> alloc::collections::btree_map::Entry<'a,K,V,A> {",[m('Entry::or_insert_with',at(A+'collections/btree/map/entry.rs','pub fn or_insert_with<'),"fn or_insert_with<F:FnOnce()->V>(self,default:F)->&'a mut V;",category='GEN',condition='the callback is panic-free; '+ORD,effect='no_panic_if(F::no_panic())',sig="fn(Self,F)->&mut V where F:FnOnce()->V")])
block('flux-alloc',"] impl<'a,B:?Sized+alloc::borrow::ToOwned> alloc::borrow::Cow<'a,B> {",[m('Cow::into_owned',at(A+'borrow.rs','fn into_owned('),'fn into_owned(self)->B::Owned;',category='MEM',condition='B is str; the source is already in memory')])
def atom(ty,prim,names):
 parts=files['stoic-core-specs']; global out
 i=next(i for i,l in enumerate(parts) if f'impl {ty} {{' in l); j=next(j for j in range(i+1,len(parts)) if parts[j].startswith('}')); out=[]
 for n in names:
  if n=='fetch_add': method(f'{ty}::fetch_add',at(C+'sync/atomic.rs','pub fn fetch_add(') if False else 'library/core/src/sync/atomic.rs:3541',f'fn fetch_add(&self,v:{prim},o:Ordering)->{prim};',note='Wraps. All five orderings valid.')
  else: method(f'{ty}::compare_exchange',at(C+'sync/atomic.rs','fn compare_exchange('),f'fn compare_exchange(&self,a:{prim},b:{prim},s:Ordering,f:Ordering)->Result<{prim},{prim}>;',f'fn(&{ty},{prim},{prim},Ordering,Ordering{{o: o != Ordering::Release && o != Ordering::AcqRel}})->Result<{prim},{prim}>',condition='the failure ordering is Relaxed, Acquire, or SeqCst')
 parts[j:j]=out
atom('AtomicU32','u32',['fetch_add','compare_exchange']); atom('AtomicU64','u64',['compare_exchange']); atom('AtomicI32','i32',['compare_exchange'])
free('osdk_frame_allocator::load_total_free_size','asterinas/osdk/deps/frame-allocator/src/lib.rs:54','fn load_total_free_size()->usize;')
block(K,'] impl ostd::mm::PageFlags {',[m('PageFlags::from_bits_truncate',q('mm/page_prop.rs','bitflags! {'),'fn from_bits_truncate(b:u8)->ostd::mm::PageFlags;',note='Generated by bitflags; masks the bits.')])
block(K,'(ostd::mm)] impl core::ops::BitOr for ostd::mm::PageFlags {',[m('PageFlags::bitor',q('mm/page_prop.rs','bitflags! {'),'fn bitor(self,o:ostd::mm::PageFlags)->ostd::mm::PageFlags;',note='Generated by bitflags.')])
block(K,'] impl ostd::arch::cpu::context::PageFaultErrorCode {',[m('PageFaultErrorCode::bits',q('arch/x86/cpu/context/mod.rs','pub struct PageFaultErrorCode'),'fn bits(&self)->usize;',note='Generated by bitflags.')])
ZC='T is one of the plain-data types of the kernel, whose zerocopy implementations are derived and only reinterpret memory'
_z='registry/zerocopy-0.8.66/src/lib.rs'
block(K,'(zerocopy)] trait FromZeros {',[m('FromZeros::new_zeroed',at(_z,'fn new_zeroed('),'fn new_zeroed()->Self where Self:Sized;',category='GEN',condition=ZC)])
block(K,'(zerocopy)] trait IntoBytes {',[m('IntoBytes::as_bytes',at(_z,'fn as_bytes('),'fn as_bytes(&self)->&[u8] where Self:zerocopy::Immutable;',category='GEN',condition=ZC),m('IntoBytes::as_mut_bytes',at(_z,'fn as_mut_bytes('),'fn as_mut_bytes(&mut self)->&mut [u8] where Self:zerocopy::FromBytes;',category='GEN',condition=ZC)])
block(K,'(ostd::mm::frame)] impl<M:ostd::mm::AnyUFrameMeta> From<Frame<M>> for ostd::mm::UFrame {',[m('UFrame::from',q('mm/frame/mod.rs','From<Frame<M>> for UFrame'),'fn from(f:Frame<M>)->ostd::mm::UFrame;')])
# Found when the closure `field` of fs/cpio.rs became a function: Flux had not checked its body as a closure.
block('flux-core',"] impl usize {",[m('usize::from_str_radix',at(C+'num/mod.rs','pub const fn from_str_radix('),'fn from_str_radix(src:&str,radix:u32)->Result<usize,core::num::ParseIntError>;',sig='fn(&str,u32{r: 2 <= r && r <= 36})->Result<usize,core::num::ParseIntError>',condition='2 <= radix <= 36')])
