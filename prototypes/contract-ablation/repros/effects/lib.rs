#![no_std]
extern crate alloc;
extern crate stoic_core_specs;
use alloc::sync::Arc;
pub fn clone_arc(a: &Arc<u8>) -> Arc<u8> { a.clone() }
pub fn some_map(x: u8) -> Option<u8> { Some(x).map(|x| x) }
pub fn none_fallback() -> u8 { None::<u8>.unwrap_or_else(|| 7) }
pub fn ok_map(x: u8) -> Result<u8,u8> { Ok(x).map(|x| x) }
pub fn err_map(x: u8) -> Result<u8,u8> { Err(x).map_err(|x| x) }
pub fn identity_into(x: u8) -> u8 { x.into() }
pub fn same_error(x: Result<u8,u8>) -> Result<u8,u8> { Ok(x?) }
#[cfg(feature="bad")]
pub fn arbitrary_conversion<T,U:From<T>>(x:T)->U { x.into() }
#[cfg(feature="bad")]
pub fn arbitrary_clone<T:Clone>(x:&T)->T { x.clone() }
pub fn valid_atomic(x:&core::sync::atomic::AtomicUsize)->usize { x.load(core::sync::atomic::Ordering::Acquire) }
pub fn copy_equal() -> [u8;3] { let mut a=[0;3]; a.copy_from_slice(&[1,2,3]); a }
pub fn duration_value(x:u32)->core::time::Duration { core::time::Duration::from_secs(x as u64) }
#[cfg(feature="bad")]
pub fn arbitrary_atomic(x:&core::sync::atomic::AtomicUsize, order:core::sync::atomic::Ordering)->usize { x.load(order) }

pub fn align_value(x:u8)->usize { use align_ext::AlignExt; (x as usize).align_up(4096) }

pub struct Infinite;
impl Iterator for Infinite { type Item=u8; fn next(&mut self)->Option<u8> { Some(0) } }

extern crate stoic_ostd_specs;
pub fn vm_skip(bytes:&[u8])->usize { let mut r=ostd::mm::VmReader::from(bytes); if r.remain()>0 { r.skip(1); } r.remain() }
pub fn vm_write_skip(bytes:&mut [u8])->usize { let mut w=ostd::mm::VmWriter::from(bytes); if w.avail()>0 { w.skip(1); } w.avail() }
#[cfg(feature="bad")]
pub fn arbitrary_vm_skip(bytes:&[u8], n:usize)->usize { let mut r=ostd::mm::VmReader::from(bytes); r.skip(n); r.remain() }
