#![feature(allocator_ext)]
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

extern crate flux_alloc;
extern crate flux_core;

#[cfg(not(flux_bad))]
mod good {
    use super::*;
    #[flux::sig(fn(&mut ThreadFs, F) -> R requires F::no_panic())]
    fn inspect<R, F: FnOnce(&str) -> R>(local: &mut ThreadFs, f: F) -> R {
        let fs = local.fs.get_mut();
        f(fs.as_str())
    }
    fn replace(local: &mut ThreadFs, next: Arc<String>) {
        *local.fs.get_mut() = next;
    }
    // ASSUMPTION: str::to_owned copies valid UTF-8 and cannot panic given
    // successful allocation; the byte count/layout does not grow.
    #[flux::trusted]
    #[flux::no_panic]
    fn owned(text: &str) -> String {
        text.to_owned()
    }
    pub fn client(path: &str, next: &str) -> (usize, usize) {
        let mut local = ThreadFs {
            fs: RefCell::new(Arc::new(owned(path))),
        };
        let old_len = inspect(&mut local, |s| s.len());
        replace(&mut local, Arc::new(owned(next)));
        (old_len, inspect(&mut local, |s| s.len()))
    }
}

#[cfg(not(flux_good))]
mod bad {
    use super::*;
    // BAD: the immutable Ref lives across the request for a mutable borrow.
    #[cfg(any(not(flux_one_bad), flux_bad_overlapping))]
    pub fn overlapping(path: &str) {
        let local = ThreadFs {
            fs: RefCell::new(Arc::new(path.to_owned())),
        };
        let shared = local.fs.borrow();
        *local.fs.borrow_mut() = Arc::new(String::new());
        drop(shared);
    }
    // BAD: callback reentrancy creates a hidden conflicting borrow of the cell.
    #[cfg(any(not(flux_one_bad), flux_bad_reentrant))]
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

extern crate flux_attrs;
mod arc_specs;
