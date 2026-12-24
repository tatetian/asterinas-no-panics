// P05: Option field as lifecycle state.
// Sources: kernel/core/src/process/posix_thread/thread_local.rs:79,145-162;
// kernel/core/src/process/posix_thread/exit.rs:101-119.
// Construction installs a file table and ordinary accesses precede teardown.
// The mapped Ref keeps the interior borrow alive, and teardown takes the Option
// only after those borrows end. Verification needs temporal state and RefCell
// borrow lifetimes; the model closes the lifecycle at its client entry point.
#![allow(dead_code, unused)]
#![crate_type = "lib"]
use std::cell::{Ref, RefCell};

#[cfg(not(flux_good))]
mod legacy {
    use super::*;
    pub(super) struct ThreadLocal {
        file_table: RefCell<Option<Vec<u64>>>,
    }
    impl ThreadLocal {
        pub(super) fn new(files: &[u64]) -> Self {
            Self {
                file_table: RefCell::new(Some(files.to_vec())),
            }
        }
        pub(super) fn borrow_file_table(&self) -> Ref<'_, Vec<u64>> {
            Ref::map(self.file_table.borrow(), |table| table.as_ref().unwrap())
        }
        pub(super) fn remove_file_table(&self) -> Option<Vec<u64>> {
            self.file_table.borrow_mut().take()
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
    struct Live {
        files: Vec<u64>,
    }
    impl Live {
        // ASSUMPTION: copying a u64 slice to Vec preserves its elements and cannot
        // panic under the project's allocation assumption (same element layout).
        #[flux::trusted]
        #[flux::no_panic]
        fn new(files: &[u64]) -> Self {
            Self {
                files: files.to_vec(),
            }
        }
        fn lookup(&self, fd: usize) -> Option<u64> {
            self.files.get(fd).copied()
        }
        fn exit(self) {
            drop(self);
        }
    }
    pub fn client(files: &[u64], fd: usize) -> Option<u64> {
        let local = Live::new(files);
        let result = local.lookup(fd);
        local.exit();
        result
    }
}

#[cfg(not(flux_good))]
mod bad {
    use super::*;
    // BAD: teardown changes Some to None before the mapped unwrap.
    #[cfg(any(not(flux_one_bad), flux_bad_use_after_teardown))]
    pub fn use_after_teardown(files: &[u64]) -> usize {
        let local = ThreadLocal::new(files);
        local.remove_file_table();
        let count = local.borrow_file_table().len();
        count
    }
    // BAD: teardown requests a mutable borrow while an immutable borrow survives.
    #[cfg(any(not(flux_one_bad), flux_bad_teardown_while_borrowed))]
    pub fn teardown_while_borrowed(files: &[u64]) {
        let local = ThreadLocal::new(files);
        let table = local.borrow_file_table();
        local.remove_file_table();
        drop(table);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn complete_lifecycle() {
        assert_eq!(good::client(&[7], 0), Some(7));
        assert_eq!(good::client(&[], usize::MAX), None);
    }
    #[test]
    #[should_panic]
    fn dead_state() {
        bad::use_after_teardown(&[1]);
    }
    #[test]
    #[should_panic]
    fn live_borrow() {
        bad::teardown_while_borrowed(&[1]);
    }
}
