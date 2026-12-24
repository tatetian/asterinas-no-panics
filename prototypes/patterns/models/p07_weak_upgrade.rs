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

struct Dentry {
    this: Weak<Dentry>,
    value: u64,
}
impl Dentry {
    fn new(value: u64) -> Arc<Self> {
        Arc::new_cyclic(|this| Self {
            this: this.clone(),
            value,
        })
    }
    fn this(&self) -> Arc<Self> {
        self.this.upgrade().unwrap()
    }
}
struct Child {
    owner: Weak<u64>,
}
impl Child {
    fn owner(&self) -> Arc<u64> {
        self.owner.upgrade().unwrap()
    }
}

mod good {
    use super::*;
    fn read(entry: &Dentry) -> u64 {
        entry.this().value
    }
    pub fn client(value: u64) -> u64 {
        let entry = Dentry::new(value);
        read(&entry)
    }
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

mod bad {
    use super::*;
    // BAD: new_cyclic has not installed the strong value during its closure.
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
