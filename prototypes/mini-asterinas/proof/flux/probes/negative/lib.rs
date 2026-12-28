#![no_std]
#![allow(dead_code, unused_must_use, invalid_atomic_ordering)]
extern crate alloc;
#[cfg(flux)] extern crate stoic_core_specs;
#[cfg(flux)] extern crate stoic_ostd_specs;
use alloc::vec::Vec;
use core::sync::atomic::*;
struct BadIndex; impl core::ops::Index<BadIndex> for [u8] {type Output=u8; #[flux_attrs::trusted] #[flux_attrs::no_panic_if(false)] #[flux_attrs::sig(fn(&[u8], BadIndex) -> &u8)] fn index(&self,_:BadIndex)->&u8 {panic!()}} impl core::ops::IndexMut<BadIndex> for [u8] {#[flux_attrs::trusted] #[flux_attrs::no_panic_if(false)] #[flux_attrs::sig(fn(&mut [u8], BadIndex) -> &mut u8)] fn index_mut(&mut self,_:BadIndex)->&mut u8 {panic!()}}
struct BadConversion; impl TryFrom<u8> for BadConversion { type Error=(); #[flux_attrs::trusted] #[flux_attrs::no_panic_if(false)] #[flux_attrs::sig(fn(u8) -> Result<BadConversion,()>)] fn try_from(_:u8)->Result<Self,()> { panic!() } }

struct BadIo;
impl ostd::mm::io::util::HasVmReaderWriter for BadIo {
 type Types=ostd::mm::io::util::VmReaderWriterIdentity;
 fn reader(&self)->ostd::mm::VmReader<'_,ostd::mm::Infallible> { panic!() }
 fn writer(&self)->ostd::mm::VmWriter<'_,ostd::mm::Infallible> { panic!() }
}

pub fn array_index_callback() { let a=[0u8;2]; let _=&a[BadIndex]; }


pub fn array_index_mut_callback() { let mut a=[0u8;2]; let _=&mut a[BadIndex]; }


pub fn option_unwrap() { None::<u8>.unwrap(); }


pub fn from_str_radix() { let _=usize::from_str_radix("1",37); }


pub fn option_expect() { None::<u8>.expect("x"); }


pub fn result_unwrap() { Err::<u8,u8>(1).unwrap(); }


pub fn result_expect() { Err::<u8,u8>(1).expect("x"); }

#[flux_attrs::sig(fn(&mut [u8][2]))]
pub fn slice_index(s:&mut [u8]) { &s[2..1]; }

#[flux_attrs::sig(fn(&mut [u8][2]))]
pub fn slice_index_mut(s:&mut [u8]) { &mut s[1..3]; }


pub fn array_index() { let mut s=[0u8;2]; &s[2]; }


pub fn array_index_mut() { let mut s=[0u8;2]; &mut s[2]; }

#[flux_attrs::sig(fn(&mut [u8][2]))]
pub fn split_at(s:&mut [u8]) { s.split_at(3); }

#[flux_attrs::sig(fn(&mut [u8][2]))]
pub fn split_at_mut(s:&mut [u8]) { s.split_at_mut(3); }

#[flux_attrs::sig(fn(&mut [u8][2]))]
pub fn copy_from_slice(s:&mut [u8]) { s.copy_from_slice(&[1u8;1]); }


pub fn vec_capacity() { Vec::<u64>::with_capacity(usize::MAX); }


pub fn vec_repeat() { alloc::vec![0u8;usize::MAX]; }


pub fn vec_index() { let mut s=alloc::vec![0u8;1]; &s[0..2]; }


pub fn vec_index_mut() { let mut s=alloc::vec![0u8;1]; &mut s[0..2]; }


pub fn atomicbool_load(a:&AtomicBool) { a.load(Ordering::Release); }


pub fn atomicbool_store(a:&AtomicBool) { a.store(false,Ordering::Acquire); }


pub fn atomicu8_load(a:&AtomicU8) { a.load(Ordering::Release); }


pub fn atomicu8_store(a:&AtomicU8) { a.store(0,Ordering::Acquire); }


pub fn atomicu32_load(a:&AtomicU32) { a.load(Ordering::Release); }


pub fn atomicu32_store(a:&AtomicU32) { a.store(0,Ordering::Acquire); }


pub fn atomicu64_load(a:&AtomicU64) { a.load(Ordering::Release); }


pub fn atomicu64_store(a:&AtomicU64) { a.store(0,Ordering::Acquire); }


pub fn atomicusize_load(a:&AtomicUsize) { a.load(Ordering::Release); }


pub fn atomicusize_store(a:&AtomicUsize) { a.store(0,Ordering::Acquire); }


pub fn atomici32_load(a:&AtomicI32) { a.load(Ordering::Release); }


pub fn atomici32_store(a:&AtomicI32) { a.store(0,Ordering::Acquire); }


pub fn div(a:&u64) { let _=a / 0u64; }


pub fn rem(a:&u64) { let _=a % 0u64; }


pub fn vmreader_skip() { let mut a=[0u8;2]; let mut v=ostd::mm::VmReader::from(&a[..]); v.skip(3); }


pub fn vmwriter_skip() { let mut a=[0u8;2]; let mut v=ostd::mm::VmWriter::from(&mut a[..]); v.skip(3); }

#[flux_attrs::sig(fn(c:&mut ostd::mm::vm_space::CursorMut[0,0,4096,0,0]) ensures c:ostd::mm::vm_space::CursorMut)]
pub fn cursor_jump(c:&mut ostd::mm::vm_space::CursorMut) { c.jump(1); }

#[flux_attrs::sig(fn(c:&mut ostd::mm::vm_space::CursorMut[0,0,4096,0,0]) ensures c:ostd::mm::vm_space::CursorMut)]
pub fn cursor_unmap(c:&mut ostd::mm::vm_space::CursorMut) { c.unmap(8192); }

#[flux_attrs::sig(fn(c:&mut ostd::mm::vm_space::CursorMut[0,0,4096,0,4096], ostd::mm::UFrame, ostd::mm::PageProperty) ensures c:ostd::mm::vm_space::CursorMut)]
pub fn cursor_map(c:&mut ostd::mm::vm_space::CursorMut,f:ostd::mm::UFrame,p:ostd::mm::PageProperty) { c.unmap(4096); c.map(f,p); }

#[flux_attrs::sig(fn(c:&mut ostd::mm::vm_space::CursorMut[0,0,4096,0,0], ostd::mm::UFrame, ostd::mm::PageProperty) ensures c:ostd::mm::vm_space::CursorMut)]
pub fn cursor_map_mapped(c:&mut ostd::mm::vm_space::CursorMut,f:ostd::mm::UFrame,p:ostd::mm::PageProperty) { c.map(f,p); }


pub fn cursor_create(s:&ostd::mm::VmSpace,g:&ostd::task::DisabledPreemptGuard) { s.cursor_mut(g,&(0x7fff_ffff_f000..0x8000_0000_0000)); }


pub fn callback_option_map() { Some(1u8).map(|_| panic!()); }


pub fn callback_option_and_then() { Some(1u8).and_then(|_| { panic!(); Some(1u8) }); }


pub fn callback_option_or_else() { None::<u8>.or_else(|| { panic!(); Some(1u8) }); }


pub fn callback_option_unwrap_or_else() { None::<u8>.unwrap_or_else(|| panic!()); }


pub fn callback_option_ok_or_else() { None::<u8>.ok_or_else(|| panic!()); }


pub fn callback_option_map_or() { Some(1u8).map_or(0u8, |_| panic!()); }


pub fn callback_option_get_or_insert_with() { None::<u8>.get_or_insert_with(|| panic!()); }


pub fn callback_map_err() { Err::<u8,u8>(1).map_err(|_|panic!()); }


pub fn callback_result_and_then() { Ok::<u8,u8>(1).and_then(|_| -> Result<u8,u8> { panic!() }); }


pub fn callback_vec_retain() { let mut v=alloc::vec![0u8;1]; v.retain(|_| panic!()); }


pub fn callback_vec_retain_mut() { let mut v=alloc::vec![0u8;1]; v.retain_mut(|_| panic!()); }


pub fn callback_wait(q:&ostd::sync::WaitQueue) { q.wait_until(|| { panic!(); Some(1u8) }); }


pub fn effect_option_map<F:FnOnce(u8)->u8>(f:F) { Some(1u8).map(f); }


pub fn effect_option_and_then<F:FnOnce(u8)->Option<u8>>(f:F) { Some(1u8).and_then(f); }


pub fn effect_option_or_else<F:FnOnce()->Option<u8>>(f:F) { None::<u8>.or_else(f); }


pub fn effect_option_unwrap_or_else<F:FnOnce()->u8>(f:F) { None::<u8>.unwrap_or_else(f); }


pub fn effect_option_ok_or_else<F:FnOnce()->u8>(f:F) { None::<u8>.ok_or_else(f); }


pub fn effect_option_map_or<F:FnOnce(u8)->u8>(f:F) { Some(1u8).map_or(0,f); }


pub fn effect_option_get_or_insert_with<F:FnOnce()->u8>(f:F) { None::<u8>.get_or_insert_with(f); }


pub fn effect_map_err<F:FnOnce(u8)->u8>(f:F) { Err::<u8,u8>(1).map_err(f); }


pub fn effect_result_and_then<F:FnOnce(u8)->Result<u8,u8>>(f:F) { Ok::<u8,u8>(1).and_then(f); }


pub fn effect_vec_retain<F:FnMut(&u8)->bool>(f:F) { let mut v=alloc::vec![0u8;1]; v.retain(f); }


pub fn effect_vec_retain_mut<F:FnMut(&mut u8)->bool>(f:F) { let mut v=alloc::vec![0u8;1]; v.retain_mut(f); }


pub fn effect_wait<F:FnMut()->Option<u8>>(q:&ostd::sync::WaitQueue,f:F) { q.wait_until(f); }


pub fn range_next() { let mut r='a'..'z'; r.next(); }


pub fn div_ceil() { let _=1u64.div_ceil(0); }


pub fn enumerate_next(e:&mut core::iter::Enumerate<core::iter::Repeat<u8>>) { e.next(); }


pub fn try_into() { let _:Result<BadConversion,_>=1u8.try_into(); }


pub fn try_from<T:TryFrom<u8>>() { let _=T::try_from(1u8); }


pub fn vmio_read_bytes(f:&ostd::mm::Frame<()>) { use ostd::mm::VmIo; BadIo.read_bytes(0,&mut [0u8;2]); }


pub fn vmio_write_bytes(f:&ostd::mm::Frame<()>) { use ostd::mm::VmIo; BadIo.write_bytes(0,&[0u8;2]); }

pub fn no_false() { panic!() }

pub fn false_after_valid_calls() { let v=alloc::vec![0u8;2]; assert!(v.len()!=2); }
