// P07: Weak::upgrade().unwrap() and ownership lifetime.
// Sources: kernel/core/src/fs/vfs/path/dentry.rs:253-261,287-289;
// kernel/core/src/fs/fs_impls/devpts/slave.rs:27-48,149-150.
// A self-weak upgrades while an owning Arc remains live after new_cyclic returns.
// A child's back-pointer additionally needs an owner retained throughout use;
// merely having &child is insufficient. Verification needs strong-count lifetime
// facts, construction phases, and exclusion of destruction-time self access.
#![allow(dead_code, unused)]
#![cfg_attr(verus_keep_ghost, feature(proc_macro_hygiene))]
#![crate_type = "lib"]
use std::sync::{Arc, Weak};

#[cfg(verus_keep_ghost)]
use vstd::prelude::*;

#[cfg_attr(verus_keep_ghost, verus_verify)]
struct Dentry {
    this: Weak<Dentry>,
    value: u64,
}
#[cfg_attr(verus_keep_ghost, verus_verify)]
impl Dentry {
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn new(value: u64) -> Arc<Self> {
        Arc::new_cyclic(|this| Self {
            this: this.clone(),
            value,
        })
    }
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn this(&self) -> Arc<Self> {
        self.this.upgrade().unwrap()
    }
}
#[cfg_attr(verus_keep_ghost, verus_verify)]
struct Child {
    owner: Weak<u64>,
}
#[cfg_attr(verus_keep_ghost, verus_verify)]
impl Child {
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn owner(&self) -> Arc<u64> {
        self.owner.upgrade().unwrap()
    }
}

#[cfg_attr(verus_keep_ghost, verus_verify)]
#[cfg(not(bad_only))]
mod good {
    #[cfg(verus_keep_ghost)]
    use vstd::prelude::*;

    use super::*;
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn read(entry: &Dentry) -> u64 {
        entry.this().value
    }
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn client(value: u64) -> u64 {
        let entry = Dentry::new(value);
        read(&entry)
    }
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn owner_client(value: u64) -> u64 {
        let owner = Arc::new(value);
        let child = Child {
            owner: Arc::downgrade(&owner),
        };
        let result = *child.owner();
        drop(owner);
        result
    }
}

#[cfg(any(test, bad_all, bad_case))]
#[cfg_attr(verus_keep_ghost, verus_verify)]
mod bad {
    #[cfg(verus_keep_ghost)]
    use vstd::prelude::*;

    use super::*;
    // BAD: new_cyclic has not installed the strong value during its closure.
    #[cfg(any(test, bad_all, bad_during_construction))]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn during_construction(value: u64) {
        let _: Arc<Dentry> = Arc::new_cyclic(|this: &Weak<Dentry>| {
            let _ = this.upgrade().unwrap();
            Dentry {
                this: this.clone(),
                value,
            }
        });
    }
    // BAD: keeping the child alive does not keep its weak owner alive.
    #[cfg(any(test, bad_all, bad_orphan))]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn orphan(value: u64) -> u64 {
        let owner = Arc::new(value);
        let child = Child {
            owner: Arc::downgrade(&owner),
        };
        drop(owner);
        *child.owner()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn live_owners() {
        assert_eq!(good::client(42), 42);
        assert_eq!(good::owner_client(u64::MAX), u64::MAX);
    }
    #[test]
    #[should_panic]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn premature_upgrade() {
        bad::during_construction(1);
    }
    #[test]
    #[should_panic]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn expired_owner() {
        bad::orphan(1);
    }
}
