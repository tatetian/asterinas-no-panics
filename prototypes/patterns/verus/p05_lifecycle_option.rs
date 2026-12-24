// P05: Option field as lifecycle state.
// Sources: kernel/core/src/process/posix_thread/thread_local.rs:79,145-162;
// kernel/core/src/process/posix_thread/exit.rs:101-119.
// Construction installs a file table and ordinary accesses precede teardown.
// The mapped Ref keeps the interior borrow alive, and teardown takes the Option
// only after those borrows end. Verification needs temporal state and RefCell
// borrow lifetimes; the model closes the lifecycle at its client entry point.
#![allow(dead_code, unused)]
#![cfg_attr(verus_keep_ghost, feature(proc_macro_hygiene))]
#![crate_type = "lib"]
use std::cell::{Ref, RefCell};

#[cfg(verus_keep_ghost)]
use vstd::prelude::*;

#[cfg_attr(verus_keep_ghost, verus_verify)]
struct ThreadLocal {
    file_table: RefCell<Option<Vec<u64>>>,
}
#[cfg_attr(verus_keep_ghost, verus_verify)]
impl ThreadLocal {
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn new(files: &[u64]) -> Self {
        Self {
            file_table: RefCell::new(Some(files.to_vec())),
        }
    }
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn borrow_file_table(&self) -> Ref<'_, Vec<u64>> {
        Ref::map(self.file_table.borrow(), |table| table.as_ref().unwrap())
    }
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn remove_file_table(&self) -> Option<Vec<u64>> {
        self.file_table.borrow_mut().take()
    }
}

#[cfg_attr(verus_keep_ghost, verus_verify)]
#[cfg(not(bad_only))]
mod good {
    #[cfg(verus_keep_ghost)]
    use vstd::prelude::*;

    use super::*;
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn lookup(local: &ThreadLocal, fd: usize) -> Option<u64> {
        let files = local.borrow_file_table();
        files.get(fd).copied()
    }
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn exit(local: &ThreadLocal) {
        drop(local.remove_file_table());
    }
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn client(files: &[u64], fd: usize) -> Option<u64> {
        let local = ThreadLocal::new(files);
        let result = lookup(&local, fd);
        exit(&local);
        result
    }
}

#[cfg(any(test, bad_all, bad_case))]
#[cfg_attr(verus_keep_ghost, verus_verify)]
mod bad {
    #[cfg(verus_keep_ghost)]
    use vstd::prelude::*;

    use super::*;
    // BAD: teardown changes Some to None before the mapped unwrap.
    #[cfg(any(test, bad_all, bad_use_after_teardown))]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn use_after_teardown(files: &[u64]) -> usize {
        let local = ThreadLocal::new(files);
        local.remove_file_table();
        let count = local.borrow_file_table().len();
        count
    }
    // BAD: teardown requests a mutable borrow while an immutable borrow survives.
    #[cfg(any(test, bad_all, bad_teardown_while_borrowed))]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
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
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn complete_lifecycle() {
        assert_eq!(good::client(&[7], 0), Some(7));
        assert_eq!(good::client(&[], usize::MAX), None);
    }
    #[test]
    #[should_panic]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn dead_state() {
        bad::use_after_teardown(&[1]);
    }
    #[test]
    #[should_panic]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn live_borrow() {
        bad::teardown_while_borrowed(&[1]);
    }
}
