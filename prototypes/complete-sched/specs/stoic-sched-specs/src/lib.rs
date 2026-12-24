#![no_std]
#![cfg_attr(flux, flux::defs { fn cpu_count() -> int; })]
#![cfg_attr(flux, feature(generic_atomic, atomic_internals, core_intrinsics, discriminant_kind))]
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

#[cfg(flux)]
mod fmt;

#[cfg(flux)]
mod extra;
#[cfg(flux)]
mod bits;

#[cfg(flux)]
mod deque;
