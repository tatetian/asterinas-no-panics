#![no_std]
#![cfg_attr(flux, feature(allocator_api, generic_atomic, atomic_internals))]
extern crate alloc;
#[cfg(flux)] extern crate flux_core;
#[cfg(flux)] extern crate flux_alloc;
#[cfg(flux)] mod total;
#[cfg(flux)] mod effects;
#[cfg(flux)] mod conditional;
#[cfg(flux)] mod align;
