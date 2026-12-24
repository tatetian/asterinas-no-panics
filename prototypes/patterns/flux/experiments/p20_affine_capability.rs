#![allow(dead_code)]
extern crate flux_alloc;
extern crate flux_core;
use std::marker::PhantomData;
struct Sleepable;
struct Atomic<'a>(PhantomData<&'a mut Sleepable>);
impl Sleepable {
    fn lock(&mut self) -> Atomic<'_> {
        Atomic(PhantomData)
    }
    fn wait(&mut self) {}
}
impl Atomic<'_> {
    fn nested(&mut self) -> Atomic<'_> {
        Atomic(PhantomData)
    }
}
pub fn client(value: u64) -> u64 {
    let mut ctx = Sleepable;
    let mut outer = ctx.lock();
    let result = {
        let _inner = outer.nested();
        value ^ 1
    };
    drop(outer);
    ctx.wait();
    result
}
#[cfg(counterexample)]
fn bad() {
    let mut ctx = Sleepable;
    let outer = ctx.lock();
    ctx.wait();
    drop(outer);
}
// This proves only a capability protocol. Connecting lock/Drop/wait to the real
// thread-local preempt count and IRQ state still requires a trusted adapter.

// Accepted, showing why the phantom borrow alone cannot model a real preemption guard.
pub fn forgotten_guard() {
    let mut ctx = Sleepable;
    let guard = ctx.lock();
    std::mem::forget(guard);
    ctx.wait();
}
