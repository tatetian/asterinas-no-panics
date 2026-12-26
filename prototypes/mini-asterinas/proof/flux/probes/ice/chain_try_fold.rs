#![no_std]
extern crate alloc;
#[cfg(flux)] extern crate stoic_core_specs;
#[cfg(flux)] extern crate stoic_ostd_specs;
use alloc::{vec::Vec,string::String};
pub fn total(args: Vec<String>, env: &[String]) -> Option<usize> {
 args.iter().chain(env.iter()).try_fold(0usize, |n,s|n.checked_add(s.len()+9))
}
