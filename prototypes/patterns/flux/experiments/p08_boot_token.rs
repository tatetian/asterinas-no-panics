#![allow(dead_code)]
extern crate flux_alloc;
extern crate flux_core;
use std::sync::OnceLock;
static MAJOR: OnceLock<u32> = OnceLock::new();
struct BootReady;
// ASSUMPTION: initialization cannot panic and establishes the monotonic global fact.
#[flux::trusted]
#[flux::no_panic]
fn init() -> BootReady {
    MAJOR.get_or_init(|| 10);
    BootReady
}
fn device_id(_ready: &BootReady, minor: u32) -> u64 {
    ((*MAJOR.get().unwrap() as u64) << 32) | minor as u64
}
pub fn client(minor: u32) -> u64 {
    device_id(&init(), minor)
}
