#![allow(dead_code, unused)]
#[cfg(verus_keep_ghost)]
use vstd::prelude::*;

#[cfg(probe_panic)]
#[cfg_attr(verus_keep_ghost, verus_spec)]
fn test() { panic!("reachable"); }
#[cfg(probe_unreachable)]
#[cfg_attr(verus_keep_ghost, verus_spec)]
fn test() { unreachable!(); }
#[cfg(probe_assert)]
#[cfg_attr(verus_keep_ghost, verus_spec)]
fn test(x: bool) { assert!(x); }
#[cfg(probe_unwrap)]
#[cfg_attr(verus_keep_ghost, verus_spec)]
fn test(x: Option<u64>) -> u64 { x.unwrap() }
#[cfg(probe_index)]
#[cfg_attr(verus_keep_ghost, verus_spec)]
fn test(x: &[u8], i: usize) -> u8 { x[i] }
#[cfg(probe_div)]
#[cfg_attr(verus_keep_ghost, verus_spec)]
fn test(x: u64, y: u64) -> u64 { x / y }
#[cfg(probe_signed_div)]
#[cfg_attr(verus_keep_ghost, verus_spec)]
fn test(x: i64) -> i64 { x / -1 }
#[cfg(probe_add)]
#[cfg_attr(verus_keep_ghost, verus_spec)]
fn test(x: u8) -> u8 { x + 1 }
#[cfg(probe_wrapping)]
#[cfg_attr(verus_keep_ghost, verus_spec(r => ensures r == (x as int + 1) % 256))]
fn test(x: u8) -> u8 { x.wrapping_add(1) }
#[cfg(probe_wrapped_guard)]
#[cfg_attr(verus_keep_ghost, verus_spec)]
fn test(bytes: &[u8], index: usize) -> Option<u8> {
    let next = index + 1;
    if next < bytes.len() { Some(bytes[next.wrapping_sub(1)]) } else { None }
}
#[cfg(probe_unspecified)]
fn external() { panic!("unverified"); }
#[cfg(probe_unspecified)]
#[cfg_attr(verus_keep_ghost, verus_spec)]
fn test() { external(); }
#[cfg(any(probe_trusted, probe_trusted_strict))]
#[cfg_attr(verus_keep_ghost, verus_verify(external_body))]
#[cfg_attr(verus_keep_ghost, verus_spec)]
fn external() { panic!("unverified"); }
#[cfg(probe_trusted)]
#[cfg_attr(verus_keep_ghost, verus_spec)]
fn test() { external(); }
#[cfg(probe_trusted_strict)]
#[cfg_attr(verus_keep_ghost, verus_spec(no_unwind))]
fn test() { external(); }
#[cfg(probe_ignored)]
fn test() { panic!("ignored because not annotated"); }
#[cfg(probe_good_unwrap_strict)]
#[cfg_attr(verus_keep_ghost, verus_spec(no_unwind))]
fn test() -> u8 { Some(1u8).unwrap() }
#[cfg(probe_good_slice_strict)]
#[cfg_attr(verus_keep_ghost, verus_spec(no_unwind))]
fn test(x: &[u8]) -> &[u8] { &x[..] }
#[cfg(probe_arc)]
#[cfg_attr(verus_keep_ghost, verus_spec)]
fn test(x: u64) -> u64 {
    let a = std::sync::Arc::new(x);
    let b = a.clone();
    *b
}
#[cfg(probe_atomic)]
#[cfg_attr(verus_keep_ghost, verus_spec(no_unwind))]
fn test() -> u64 {
    let a = std::sync::atomic::AtomicU64::new(1);
    a.load(std::sync::atomic::Ordering::Relaxed)
}
#[cfg(probe_atomic_bad_order)]
#[cfg_attr(verus_keep_ghost, verus_spec)]
fn test(a: &std::sync::atomic::AtomicU64) -> u64 {
    a.load(std::sync::atomic::Ordering::Release)
}
#[cfg(probe_atomic_value)]
#[cfg_attr(verus_keep_ghost, verus_spec(r => ensures r == 1))]
fn test() -> u64 {
    let a = std::sync::atomic::AtomicU64::new(1);
    a.load(std::sync::atomic::Ordering::Relaxed)
}
#[cfg(probe_once)]
#[cfg_attr(verus_keep_ghost, verus_spec)]
fn test() -> u64 {
    let c = std::sync::OnceLock::new();
    c.get_or_init(|| 1);
    *c.get().unwrap()
}
#[cfg(probe_module)]
#[cfg_attr(verus_keep_ghost, verus_verify)]
mod verified_module {
    fn hidden() { panic!("module verification must check this"); }
}
#[cfg(any(probe_drop, probe_drop_strict))]
#[cfg_attr(verus_keep_ghost, verus_verify)]
struct Explosive;
#[cfg(any(probe_drop, probe_drop_strict))]
impl Drop for Explosive {
    fn drop(&mut self) { panic!("unverified destructor"); }
}
#[cfg(probe_drop)]
#[cfg_attr(verus_keep_ghost, verus_spec)]
fn test() { let _x = Explosive; }
#[cfg(probe_drop_strict)]
#[cfg_attr(verus_keep_ghost, verus_spec(no_unwind))]
fn test() { let _x = Explosive; }

#[cfg(all(test, any(probe_drop, probe_ignored, probe_trusted)))]
#[test]
#[should_panic]
fn accepted_code_panics_at_runtime() { test(); }
#[cfg(all(test, probe_wrapped_guard))]
#[test]
#[should_panic]
fn release_wrap_reaches_bounds_panic() { test(&[1], usize::MAX); }
#[cfg(probe_sub)]
#[cfg_attr(verus_keep_ghost, verus_spec)]
fn test(x: u8) -> u8 { x - 1 }
#[cfg(probe_mul)]
#[cfg_attr(verus_keep_ghost, verus_spec)]
fn test(x: u8) -> u8 { x * 2 }
#[cfg(probe_mod)]
#[cfg_attr(verus_keep_ghost, verus_spec)]
fn test(x: u64, y: u64) -> u64 { x % y }
#[cfg(probe_signed_mod)]
#[cfg_attr(verus_keep_ghost, verus_spec)]
fn test(x: i64) -> i64 { x % -1 }
