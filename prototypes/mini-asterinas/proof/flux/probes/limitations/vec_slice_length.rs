#![no_std]
extern crate alloc;
#[cfg(flux)] extern crate stoic_core_specs;
#[cfg(flux)] extern crate stoic_ostd_specs;
#[flux_attrs::sig(fn(&alloc::vec::Vec<u8>[4]))]
pub fn sliced(v: &alloc::vec::Vec<u8>) {
    let part = &v[1..3];
    assert!(part.len() == 2);
}
