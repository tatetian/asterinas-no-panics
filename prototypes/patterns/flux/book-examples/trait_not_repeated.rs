// expect: rejected. The body is correct, but its own signature promises less than the trait's.
#![crate_type = "lib"]
#![allow(dead_code)]
extern crate flux_core;
extern crate flux_rs;
use flux_rs::attrs::*;

pub trait BlockDevice {
    #[spec(fn(&Self) -> usize{v: v > 0})]
    fn block_size(&self) -> usize;
}

pub fn nblocks(dev: &dyn BlockDevice, bytes: usize) -> usize {
    bytes / dev.block_size()
}

pub struct Disk;

impl BlockDevice for Disk {
    fn block_size(&self) -> usize { 512 }
}
