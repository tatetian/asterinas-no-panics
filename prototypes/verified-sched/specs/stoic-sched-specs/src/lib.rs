#![no_std]
#![cfg_attr(flux, feature(allocator_api))]
extern crate alloc;
#[cfg(flux)]
extern crate flux_core;
#[cfg(flux)]
extern crate flux_alloc;
#[cfg(flux)]
mod ranged;
#[cfg(flux)]
mod primitive;

#[cfg(flux)]
mod ostd;
#[cfg(flux)]
mod atomics;

#[cfg(flux)]
mod collections;
