#![feature(allocator_ext)]
// P07: Weak::upgrade().unwrap() and ownership lifetime.
// Sources: kernel/core/src/fs/vfs/path/dentry.rs:253-261,287-289;
// kernel/core/src/fs/fs_impls/devpts/slave.rs:27-48,149-150.
// A self-weak upgrades while an owning Arc remains live after new_cyclic returns.
// A child's back-pointer additionally needs an owner retained throughout use;
// merely having &child is insufficient. Verification needs strong-count lifetime
// facts, construction phases, and exclusion of destruction-time self access.
#![allow(dead_code, unused)]
#![crate_type = "lib"]
use std::sync::{Arc, Weak};

#[cfg(not(flux_good))]
mod legacy {
    use super::*;
    pub(super) struct Dentry {
        pub(super) this: Weak<Dentry>,
        pub(super) value: u64,
    }
    impl Dentry {
        pub(super) fn new(value: u64) -> Arc<Self> {
            Arc::new_cyclic(|this| Self {
                this: this.clone(),
                value,
            })
        }
        pub(super) fn this(&self) -> Arc<Self> {
            self.this.upgrade().unwrap()
        }
    }
    pub(super) struct Child {
        pub(super) owner: Weak<u64>,
    }
    impl Child {
        pub(super) fn owner(&self) -> Arc<u64> {
            self.owner.upgrade().unwrap()
        }
    }
}
#[cfg(not(flux_good))]
use legacy::*;

extern crate flux_alloc;
extern crate flux_core;

#[cfg(not(flux_bad))]
mod good {
    use super::*;
    struct LiveDentry {
        value: u64,
    }
    impl LiveDentry {
        // ASSUMPTION: cloning a Global-allocated Arc is panic-free; refcount
        // overflow aborts rather than unwinds. No claim about Weak::upgrade.
        #[flux::trusted]
        #[flux::no_panic]
        fn this(self: &Arc<Self>) -> Arc<Self> {
            Arc::clone(self)
        }
    }
    fn read(entry: &Arc<LiveDentry>) -> u64 {
        entry.this().value
    }
    pub fn client(value: u64) -> u64 {
        let entry = Arc::new(LiveDentry { value });
        read(&entry)
    }
    // The owner's borrow is the lifetime witness; the child cannot outlive it.
    struct ChildView<'a> {
        owner: &'a Arc<u64>,
    }
    pub fn owner_client(value: u64) -> u64 {
        let owner = Arc::new(value);
        let child = ChildView { owner: &owner };
        let result = **child.owner;
        drop(owner);
        result
    }
}

#[cfg(not(flux_good))]
mod bad {
    use super::*;
    // BAD: new_cyclic has not installed the strong value during its closure.
    #[cfg(any(not(flux_one_bad), flux_bad_during_construction))]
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
    #[cfg(any(not(flux_one_bad), flux_bad_orphan))]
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
    fn live_owners() {
        assert_eq!(good::client(42), 42);
        assert_eq!(good::owner_client(u64::MAX), u64::MAX);
    }
    #[test]
    #[should_panic]
    fn premature_upgrade() {
        bad::during_construction(1);
    }
    #[test]
    #[should_panic]
    fn expired_owner() {
        bad::orphan(1);
    }
}

extern crate flux_attrs;
mod arc_specs;
