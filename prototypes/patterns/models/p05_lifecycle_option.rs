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

struct ThreadLocal {
    file_table: RefCell<Option<Vec<u64>>>,
}
impl ThreadLocal {
    fn new(files: &[u64]) -> Self {
        Self {
            file_table: RefCell::new(Some(files.to_vec())),
        }
    }
    fn borrow_file_table(&self) -> Ref<'_, Vec<u64>> {
        Ref::map(self.file_table.borrow(), |table| table.as_ref().unwrap())
    }
    fn remove_file_table(&self) -> Option<Vec<u64>> {
        self.file_table.borrow_mut().take()
    }
}

mod good {
    use super::*;
    fn lookup(local: &ThreadLocal, fd: usize) -> Option<u64> {
        let files = local.borrow_file_table();
        files.get(fd).copied()
    }
    fn exit(local: &ThreadLocal) {
        drop(local.remove_file_table());
    }
    pub fn client(files: &[u64], fd: usize) -> Option<u64> {
        let local = ThreadLocal::new(files);
        let result = lookup(&local, fd);
        exit(&local);
        result
    }
}

mod bad {
    use super::*;
    // BAD: teardown changes Some to None before the mapped unwrap.
    pub fn use_after_teardown(files: &[u64]) -> usize {
        let local = ThreadLocal::new(files);
        local.remove_file_table();
        let count = local.borrow_file_table().len();
        count
    }
    // BAD: teardown requests a mutable borrow while an immutable borrow survives.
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
