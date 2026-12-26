#![no_std]
extern crate alloc;
#[cfg(flux)] extern crate stoic_core_specs;
#[cfg(flux)] extern crate stoic_ostd_specs;
pub struct Timer { pub clock:usize, pub deadline:u64 }
pub fn filter(xs:&[Timer])->Option<u64> {
 xs.iter().filter(|t|t.clock==0 && t.deadline!=0).map(|t|t.deadline).min()
}
