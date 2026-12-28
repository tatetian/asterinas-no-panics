from pathlib import Path
import json
head='''#![no_std]
#![allow(dead_code, unused_must_use, invalid_atomic_ordering)]
extern crate alloc;
#[cfg(flux)] extern crate stoic_core_specs;
#[cfg(flux)] extern crate stoic_ostd_specs;
use alloc::vec::Vec;
use core::sync::atomic::*;
'''
pos=[];neg=[];cases=[]
def pair(name,good,bad,contract,sig='',args='',generics=''):
 cases.append(dict(name=name,contract=contract))
 pos.append(f'{sig}\npub fn {name}{generics}({args}) {{ {good} }}\n')
 neg.append(f'{sig}\npub fn {name}{generics}({args}) {{ {bad} }}\n')
# The implementations below are declared as "may panic" and are not checked themselves. A local implementation that
# is checked gets its report at its own body, and then the call is not reported a second time; these probes are
# about the call.
MAY='#[flux_attrs::trusted] #[flux_attrs::no_panic_if(false)] '
head += "struct BadIndex; impl core::ops::Index<BadIndex> for [u8] {type Output=u8; "+MAY+"#[flux_attrs::sig(fn(&[u8], BadIndex) -> &u8)] fn index(&self,_:BadIndex)->&u8 {panic!()}} impl core::ops::IndexMut<BadIndex> for [u8] {"+MAY+"#[flux_attrs::sig(fn(&mut [u8], BadIndex) -> &mut u8)] fn index_mut(&mut self,_:BadIndex)->&mut u8 {panic!()}}\n"
pair('array_index_callback','let a=[0u8;2]; let _=&a[0];','let a=[0u8;2]; let _=&a[BadIndex];','array::index')
pair('array_index_mut_callback','let mut a=[0u8;2]; let _=&mut a[0];','let mut a=[0u8;2]; let _=&mut a[BadIndex];','array::index_mut')
pair('option_unwrap','Some(1u8).unwrap();','None::<u8>.unwrap();','Option::unwrap')
pair('from_str_radix','let _=usize::from_str_radix("1",16);','let _=usize::from_str_radix("1",37);','usize::from_str_radix')
pair('option_expect','Some(1u8).expect("x");','None::<u8>.expect("x");','Option::expect')
pair('result_unwrap','Ok::<u8,u8>(1).unwrap();','Err::<u8,u8>(1).unwrap();','Result::unwrap')
pair('result_expect','Ok::<u8,u8>(1).expect("x");','Err::<u8,u8>(1).expect("x");','Result::expect')
for name,expr,bad in [('index','&s[1..2]','&s[2..1]'),('index_mut','&mut s[1..2]','&mut s[1..3]')]:
 pair('slice_'+name,f'{expr};',f'{bad};','[T]::'+name,'#[flux_attrs::sig(fn(&mut [u8][2]))]','s:&mut [u8]')
for name,expr,bad in [('index','&s[0]','&s[2]'),('index_mut','&mut s[0]','&mut s[2]')]:
 pair('array_'+name,f'let mut s=[0u8;2]; {expr};',f'let mut s=[0u8;2]; {bad};','array::'+name)
for name in ['split_at','split_at_mut']:
 pair(name,f's.{name}(2);',f's.{name}(3);','[T]::'+name,'#[flux_attrs::sig(fn(&mut [u8][2]))]','s:&mut [u8]')
pair('copy_from_slice','s.copy_from_slice(&[1u8;2]);','s.copy_from_slice(&[1u8;1]);','[T]::copy_from_slice','#[flux_attrs::sig(fn(&mut [u8][2]))]','s:&mut [u8]')
pair('vec_capacity','Vec::<u64>::with_capacity(2);','Vec::<u64>::with_capacity(usize::MAX);','Vec::with_capacity')
pair('vec_repeat','alloc::vec![0u8;2];','alloc::vec![0u8;usize::MAX];','vec::from_elem_global')
for name,expr,bad in [('index','&s[0..1]','&s[0..2]'),('index_mut','&mut s[0..1]','&mut s[0..2]')]:
 pair('vec_'+name,f'let mut s=alloc::vec![0u8;1]; {expr};',f'let mut s=alloc::vec![0u8;1]; {bad};','Vec::'+name)
for ty,intty in [('AtomicBool','bool'),('AtomicU8','u8'),('AtomicU32','u32'),('AtomicU64','u64'),('AtomicUsize','usize'),('AtomicI32','i32')]:
 v='false' if intty=='bool' else '0'
 pair(ty.lower()+'_load',f'a.load(Ordering::Acquire);',f'a.load(Ordering::Release);',ty+'::load',args=f'a:&{ty}')
 pair(ty.lower()+'_store',f'a.store({v},Ordering::Release);',f'a.store({v},Ordering::Acquire);',ty+'::store',args=f'a:&{ty}')
for op,name in [('/','div'),('%','rem')]:pair(name,f'let _=a {op} 2u64;',f'let _=a {op} 0u64;','&u64::'+name,args='a:&u64')
for typ,mut in [('VmReader',''),('VmWriter','mut ')]:
 pair(typ.lower()+'_skip',f'let mut a=[0u8;2]; let mut v=ostd::mm::{typ}::from(&{mut}a[..]); v.skip(2);',f'let mut a=[0u8;2]; let mut v=ostd::mm::{typ}::from(&{mut}a[..]); v.skip(3);',typ+'::skip')
# The cursor's indices are: start, current, end of its range, and the range lo..hi that it has unmapped.
csig='#[flux_attrs::sig(fn(c:&mut ostd::mm::vm_space::CursorMut[0,0,4096,0,0]) ensures c:ostd::mm::vm_space::CursorMut)]'
for name,g,b in [('jump','c.jump(0);','c.jump(1);'),('unmap','c.unmap(4096);','c.unmap(8192);')]:
 pair('cursor_'+name,g,b,'CursorMut::'+name,csig,'c:&mut ostd::mm::vm_space::CursorMut')
msig=lambda idx: f'#[flux_attrs::sig(fn(c:&mut ostd::mm::vm_space::CursorMut[{idx}], ostd::mm::UFrame, ostd::mm::PageProperty) ensures c:ostd::mm::vm_space::CursorMut)]'
margs='c:&mut ostd::mm::vm_space::CursorMut,f:ostd::mm::UFrame,p:ostd::mm::PageProperty'
pair('cursor_map','c.map(f,p);','c.unmap(4096); c.map(f,p);','CursorMut::map',msig('0,0,4096,0,4096'),margs)
# The slot must lie in the range that this cursor unmapped: mapping over a mapped page panics in OSTD.
pair('cursor_map_mapped','c.unmap(4096); if c.jump(0).is_ok() { c.map(f,p); }','c.map(f,p);','CursorMut::map',msig('0,0,4096,0,0'),margs)
# A bad range returns Err. The duty that is left to the caller: the range ends below the last page of user space.
pair('cursor_create','s.cursor_mut(g,&(0..4096));','s.cursor_mut(g,&(0x7fff_ffff_f000..0x8000_0000_0000));','VmSpace::cursor_mut',args='s:&ostd::mm::VmSpace,g:&ostd::task::DisabledPreemptGuard')
# Callback effects are also preconditions; the call itself must be diagnosed.
for name,g,b,contract in [
 ('option_map','Some(1u8).map(|| 2u8)','Some(1u8).map(|| panic!())','Option::map')]:pass
for name,call in [('map','Some(1u8).map(|_| BODY)'),('and_then','Some(1u8).and_then(|_| { BODY; Some(1u8) })'),('or_else','None::<u8>.or_else(|| { BODY; Some(1u8) })'),('unwrap_or_else','None::<u8>.unwrap_or_else(|| BODY)'),('ok_or_else','None::<u8>.ok_or_else(|| BODY)'),('map_or','Some(1u8).map_or(0u8, |_| BODY)'),('get_or_insert_with','None::<u8>.get_or_insert_with(|| BODY)')]:
 pair('callback_option_'+name,call.replace('BODY','1u8')+';',call.replace('BODY','panic!()')+';','Option::'+name)
pair('callback_map_err','Err::<u8,u8>(1).map_err(|x|x);','Err::<u8,u8>(1).map_err(|_|panic!());','Result::map_err')
pair('callback_result_and_then','Ok::<u8,u8>(1).and_then(|x|Ok(x));','Ok::<u8,u8>(1).and_then(|_| -> Result<u8,u8> { panic!() });','Result::and_then')
for name in ['retain','retain_mut']:
 pair('callback_vec_'+name,f'let mut v=alloc::vec![0u8;1]; v.{name}(|_| true);',f'let mut v=alloc::vec![0u8;1]; v.{name}(|_| panic!());','Vec::'+name)
pair('callback_wait','q.wait_until(||Some(1u8));','q.wait_until(|| { panic!(); Some(1u8) });','WaitQueue::wait_until',args='q:&ostd::sync::WaitQueue')
# Unknown callbacks have no local panicking body: the library call must be rejected.
for name,bound,bad,good in [
 ('map','FnOnce(u8)->u8','Some(1u8).map(f);','Some(1u8).map(|x|x);'),
 ('and_then','FnOnce(u8)->Option<u8>','Some(1u8).and_then(f);','Some(1u8).and_then(|x|Some(x));'),
 ('or_else','FnOnce()->Option<u8>','None::<u8>.or_else(f);','None::<u8>.or_else(||Some(1));'),
 ('unwrap_or_else','FnOnce()->u8','None::<u8>.unwrap_or_else(f);','None::<u8>.unwrap_or_else(||1);'),
 ('ok_or_else','FnOnce()->u8','None::<u8>.ok_or_else(f);','None::<u8>.ok_or_else(||1);'),
 ('map_or','FnOnce(u8)->u8','Some(1u8).map_or(0,f);','Some(1u8).map_or(0,|x|x);'),
 ('get_or_insert_with','FnOnce()->u8','None::<u8>.get_or_insert_with(f);','None::<u8>.get_or_insert_with(||1);')]:
 pair('effect_option_'+name,'core::mem::forget(f); '+good,bad,'Option::'+name,args='f:F',generics='<F:'+bound+'>')
pair('effect_map_err','core::mem::forget(f); Err::<u8,u8>(1).map_err(|x|x);','Err::<u8,u8>(1).map_err(f);','Result::map_err',args='f:F',generics='<F:FnOnce(u8)->u8>')
pair('effect_result_and_then','core::mem::forget(f); Ok::<u8,u8>(1).and_then(|x|Ok(x));','Ok::<u8,u8>(1).and_then(f);','Result::and_then',args='f:F',generics='<F:FnOnce(u8)->Result<u8,u8>>')
for name,arg in [('retain','&u8'),('retain_mut','&mut u8')]:
 pair('effect_vec_'+name,f'core::mem::forget(f); let mut v=alloc::vec![0u8;1]; v.{name}(|_|true);',f'let mut v=alloc::vec![0u8;1]; v.{name}(f);','Vec::'+name,args='f:F',generics='<F:FnMut('+arg+')->bool>')
pair('effect_wait','core::mem::forget(f); q.wait_until(||Some(1u8));','q.wait_until(f);','WaitQueue::wait_until',args='q:&ostd::sync::WaitQueue,f:F',generics='<F:FnMut()->Option<u8>>')
# A supported finite primitive range is accepted. char is intentionally not in the support set.
pair('range_next','let mut r=0usize..2; r.next();',"let mut r='a'..'z'; r.next();",'Range::next')
pair('div_ceil','let _=u64::MAX.div_ceil(2);','let _=1u64.div_ceil(0);','u64::div_ceil')
pair('enumerate_next','let a=[1u8;2]; let mut e=a.iter().enumerate(); e.next();','e.next();','Enumerate::next',args="e:&mut core::iter::Enumerate<core::iter::Repeat<u8>>")
# A custom conversion does not inherit array conversion's panic-freedom.
head += 'struct BadConversion; impl TryFrom<u8> for BadConversion { type Error=(); '+MAY+'#[flux_attrs::sig(fn(u8) -> Result<BadConversion,()>)] fn try_from(_:u8)->Result<Self,()> { panic!() } }\n'
pair('try_into','let _:Result<[u8;2],_>=(&[0u8;2][..]).try_into();','let _:Result<BadConversion,_>=1u8.try_into();','TryInto::try_into')
pair('try_from','let _=<[u8;2]>::try_from(&[0u8;2][..]);','let _=T::try_from(1u8);','TryFrom::try_from model',generics='<T:TryFrom<u8>>')
# Effect gating on the blanket implementation must not hide a panicking provider.
head += """
struct BadIo;
impl ostd::mm::io::util::HasVmReaderWriter for BadIo {
 type Types=ostd::mm::io::util::VmReaderWriterIdentity;
 fn reader(&self)->ostd::mm::VmReader<'_,ostd::mm::Infallible> { panic!() }
 fn writer(&self)->ostd::mm::VmWriter<'_,ostd::mm::Infallible> { panic!() }
}
"""
for name in ['read_bytes','write_bytes']:
 borrow='&mut ' if name=='read_bytes' else '&'
 pair('vmio_'+name,f'use ostd::mm::VmIo; f.{name}(0,{borrow}[0u8;2]);',f'use ostd::mm::VmIo; BadIo.{name}(0,{borrow}[0u8;2]);','VmIo blanket::'+name,args='f:&ostd::mm::Frame<()>')
pos.append('pub fn no_false() {}\n')
neg.append('pub fn no_false() { panic!() }\n')
cases.append(dict(name='no_false',contract='all contracts: panic remains reported'))
pos.append('pub fn false_after_valid_calls() { let v=alloc::vec![0u8;2]; assert!(v.len()==2); }\n')
neg.append('pub fn false_after_valid_calls() { let v=alloc::vec![0u8;2]; assert!(v.len()!=2); }\n')
cases.append(dict(name='false_after_valid_calls',contract='all contracts: cannot prove false from valid calls'))
pos.append(Path('probes/precision.rs').read_text())
Path('probes/positive/lib.rs').write_text(head.replace('panic!()', 'loop {}')+'\n'.join(pos))
Path('probes/negative/lib.rs').write_text(head+'\n'.join(neg))
Path('probes/cases.json').write_text(json.dumps(cases,indent=2)+'\n')
