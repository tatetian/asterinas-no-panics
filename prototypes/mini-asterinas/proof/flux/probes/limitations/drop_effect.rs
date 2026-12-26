#![no_std]
#[cfg(flux)] extern crate stoic_core_specs;
#[cfg(flux)] extern crate stoic_ostd_specs;
// This is accepted, even though an arbitrary caller-supplied T::drop can panic.
// It documents an engine limitation, not a trusted contract or a safe-use claim.
pub fn discard<T>(value:T) { core::mem::drop(value); }
