// P10: RefCell dynamic borrow and reentrancy.
// Sources: kernel/core/src/process/posix_thread/thread_local.rs:164-176;
// kernel/core/src/syscall/chdir.rs:17-24,38-45.
// Shared filesystem borrows may overlap, but mutable replacement occurs only
// after all shared guards are dropped. Callbacks must not reenter a mutating
// accessor while a shared guard is live. Verification needs alias/borrow effects
// through closures; the client supplies a concrete callback whose effect is known.
#![allow(dead_code, unused)]
#![cfg_attr(verus_keep_ghost, feature(proc_macro_hygiene))]
#![crate_type = "lib"]
use std::{cell::RefCell, sync::Arc};

#[cfg(verus_keep_ghost)]
use vstd::prelude::*;

#[cfg_attr(verus_keep_ghost, verus_verify)]
struct ThreadFs {
    fs: RefCell<Arc<String>>,
}

#[cfg_attr(verus_keep_ghost, verus_verify)]
#[cfg(not(bad_only))]
mod good {
    #[cfg(verus_keep_ghost)]
    use vstd::prelude::*;

    use super::*;
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn inspect<R>(local: &ThreadFs, f: impl FnOnce(&str) -> R) -> R {
        let fs = local.fs.borrow();
        f(fs.as_str())
    }
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn replace(local: &ThreadFs, next: Arc<String>) {
        *local.fs.borrow_mut() = next;
    }
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn client(path: &str, next: &str) -> (usize, usize) {
        let local = ThreadFs {
            fs: RefCell::new(Arc::new(path.to_owned())),
        };
        let old_len = inspect(&local, |s| s.len());
        replace(&local, Arc::new(next.to_owned()));
        (old_len, inspect(&local, |s| s.len()))
    }
}

#[cfg(any(test, bad_all, bad_case))]
#[cfg_attr(verus_keep_ghost, verus_verify)]
mod bad {
    #[cfg(verus_keep_ghost)]
    use vstd::prelude::*;

    use super::*;
    // BAD: the immutable Ref lives across the request for a mutable borrow.
    #[cfg(any(test, bad_all, bad_overlapping))]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn overlapping(path: &str) {
        let local = ThreadFs {
            fs: RefCell::new(Arc::new(path.to_owned())),
        };
        let shared = local.fs.borrow();
        *local.fs.borrow_mut() = Arc::new(String::new());
        drop(shared);
    }
    // BAD: callback reentrancy creates a hidden conflicting borrow of the cell.
    #[cfg(any(test, bad_all, bad_reentrant))]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn reentrant(path: &str) {
        let local = ThreadFs {
            fs: RefCell::new(Arc::new(path.to_owned())),
        };
        let callback = || {
            *local.fs.borrow_mut() = Arc::new(String::new());
        };
        let shared = local.fs.borrow();
        callback();
        drop(shared);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn scoped_borrows() {
        assert_eq!(good::client("/old", "/new/path"), (4, 9));
        assert_eq!(good::client("", "é"), (0, 2));
    }
    #[test]
    #[should_panic]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn shared_then_exclusive() {
        bad::overlapping("/");
    }
    #[test]
    #[should_panic]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn callback_alias() {
        bad::reentrant("/");
    }
}
