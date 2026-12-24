// P10: RefCell dynamic borrow and reentrancy.
// Sources: kernel/core/src/process/posix_thread/thread_local.rs:164-176;
// kernel/core/src/syscall/chdir.rs:17-24,38-45.
// Shared filesystem borrows may overlap, but mutable replacement occurs only
// after all shared guards are dropped. Callbacks must not reenter a mutating
// accessor while a shared guard is live. Verification needs alias/borrow effects
// through closures; the client supplies a concrete callback whose effect is known.
#![allow(dead_code, unused)]
#![crate_type = "lib"]
use std::{cell::RefCell, sync::Arc};

struct ThreadFs {
    fs: RefCell<Arc<String>>,
}

mod good {
    use super::*;
    fn inspect<R>(local: &ThreadFs, f: impl FnOnce(&str) -> R) -> R {
        let fs = local.fs.borrow();
        f(fs.as_str())
    }
    fn replace(local: &ThreadFs, next: Arc<String>) {
        *local.fs.borrow_mut() = next;
    }
    pub fn client(path: &str, next: &str) -> (usize, usize) {
        let local = ThreadFs {
            fs: RefCell::new(Arc::new(path.to_owned())),
        };
        let old_len = inspect(&local, |s| s.len());
        replace(&local, Arc::new(next.to_owned()));
        (old_len, inspect(&local, |s| s.len()))
    }
}

mod bad {
    use super::*;
    // BAD: the immutable Ref lives across the request for a mutable borrow.
    pub fn overlapping(path: &str) {
        let local = ThreadFs {
            fs: RefCell::new(Arc::new(path.to_owned())),
        };
        let shared = local.fs.borrow();
        *local.fs.borrow_mut() = Arc::new(String::new());
        drop(shared);
    }
    // BAD: callback reentrancy creates a hidden conflicting borrow of the cell.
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
    fn scoped_borrows() {
        assert_eq!(good::client("/old", "/new/path"), (4, 9));
        assert_eq!(good::client("", "é"), (0, 2));
    }
    #[test]
    #[should_panic]
    fn shared_then_exclusive() {
        bad::overlapping("/");
    }
    #[test]
    #[should_panic]
    fn callback_alias() {
        bad::reentrant("/");
    }
}
