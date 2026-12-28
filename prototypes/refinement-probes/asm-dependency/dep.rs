//! Stands for a third-party crate that wraps one instruction in a safe function, as `x86_64` does.
#[inline]
pub fn breakpoint() { unsafe { core::arch::asm!("int3", options(nomem, nostack)); } }
#[inline]
pub fn first(v: &[u8]) -> u8 { v[0] }
