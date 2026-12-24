#![allow(dead_code)]
extern crate flux_alloc;
extern crate flux_core;
use std::cell::Cell;
thread_local! { static CURRENT: Cell<Option<u64>> = const { Cell::new(None) }; }
struct TaskReady;
// ASSUMPTION: scheduler runs f while CURRENT is installed and restores it;
// conditional effect makes no unconditional claim about the callback.
#[flux::trusted]
#[flux::sig(fn(u64, F) -> u64)]
#[flux::no_panic_if(F::no_panic())]
fn run_task<F: FnOnce(&TaskReady) -> u64>(namespace: u64, f: F) -> u64 {
    let previous = CURRENT.replace(Some(namespace));
    let value = f(&TaskReady);
    CURRENT.set(previous);
    value
}
fn syscall(_ready: &TaskReady) -> u64 {
    CURRENT.get().unwrap()
}
pub fn client(namespace: u64) -> u64 {
    run_task(namespace, syscall)
}
