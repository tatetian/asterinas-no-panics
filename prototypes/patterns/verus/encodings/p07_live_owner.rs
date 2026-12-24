//! Trusted Weak bridge: a real borrowed strong owner witnesses liveness.
//! Does not prove new_cyclic's phase transition or that &Dentry implies liveness.
use vstd::prelude::*;
use std::sync::{Arc, Weak};
verus! {
#[verifier::external_body]
struct WeakHandle { inner: Weak<u64> }
uninterp spec fn arc_id(a: &Arc<u64>) -> int;
uninterp spec fn target(w: &WeakHandle) -> int;
// TRUST: downgrade preserves allocation identity and never panics.
#[verifier::external_body]
fn downgrade(owner: &Arc<u64>) -> (w: WeakHandle)
    ensures target(&w) == arc_id(owner),
{ WeakHandle { inner: Arc::downgrade(owner) } }
// TRUST: with a matching borrowed strong Arc, upgrade returns Some and the same value.
// The owner is an EXEC borrow: a ghost snapshot of an Arc is not a liveness proof.
#[verifier::external_body]
fn upgrade(w: &WeakHandle, owner: &Arc<u64>) -> (r: Arc<u64>)
    requires target(w) == arc_id(owner),
    ensures *r == **owner,
{ w.inner.upgrade().unwrap() }
// TRUST: dropping Arc<u64> cannot panic (no user destructor).
#[verifier::external_body]
fn release(owner: Arc<u64>) { drop(owner); }
mod good {
    use super::*;
    pub fn owner_client(value: u64) -> u64 {
        let owner = Arc::new(value);
        let child = downgrade(&owner);
        let result = *upgrade(&child, &owner);
        release(owner);
        result
    }
}
#[cfg(bad_orphan)]
mod bad {
    use super::*;
    pub fn orphan(value: u64) -> u64 {
        let owner = Arc::new(value);
        let child = downgrade(&owner);
        release(owner);
        *upgrade(&child, &owner)
    }
}
}
