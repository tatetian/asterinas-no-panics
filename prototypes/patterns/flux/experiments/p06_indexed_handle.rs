#![allow(dead_code)]
extern crate flux_alloc;
extern crate flux_core;
use std::{any::Any, sync::Arc};
struct ProcFs {
    id: u64,
}
#[flux::opaque]
#[flux::refined_by(is_proc: bool)]
struct Handle(Arc<dyn Any + Send + Sync>);
impl Handle {
    // ASSUMPTION: this exact constructor allocates ProcFs and tags its own payload.
    #[flux::trusted]
    #[flux::no_panic]
    #[flux::sig(fn(u64) -> Handle[true])]
    fn new(id: u64) -> Self {
        Self(Arc::new(ProcFs { id }))
    }
    // ASSUMPTION: immutable handle identity ties is_proc to this payload's type.
    #[flux::trusted]
    #[flux::no_panic]
    #[flux::sig(fn(&Handle[true]) -> &ProcFs)]
    fn get(&self) -> &ProcFs {
        self.0.downcast_ref().unwrap()
    }
}
pub fn client(id: u64) -> u64 {
    Handle::new(id).get().id
}
#[cfg(counterexample)]
#[flux::sig(fn(&Handle[false]) -> u64)]
fn wrong_type(h: &Handle) -> u64 {
    h.get().id
}
