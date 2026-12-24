#![allow(dead_code)]
extern crate flux_alloc;
extern crate flux_core;
use std::sync::{Arc, Weak};
// Private fields ensure the witness belongs to this Weak, not an unrelated Arc.
struct LiveWeak<'a> {
    weak: Weak<u64>,
    owner: &'a Arc<u64>,
}
impl<'a> LiveWeak<'a> {
    // ASSUMPTION: downgrade is panic-free and points to exactly owner.
    #[flux::trusted]
    #[flux::no_panic]
    fn new(owner: &'a Arc<u64>) -> Self {
        Self {
            weak: Arc::downgrade(owner),
            owner,
        }
    }
    // ASSUMPTION: owner keeps that same allocation alive throughout upgrade.
    #[flux::trusted]
    #[flux::no_panic]
    fn get(&self) -> Arc<u64> {
        self.weak.upgrade().unwrap()
    }
}
pub fn client(owner: &Arc<u64>) -> u64 {
    *LiveWeak::new(owner).get()
}
#[cfg(counterexample)]
fn orphan(owner: Arc<u64>) -> u64 {
    let live = LiveWeak::new(&owner);
    drop(owner);
    *live.get()
}
