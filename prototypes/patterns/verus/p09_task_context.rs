// P09: Ambient task and POSIX-thread context.
// Sources: kernel/core/src/process/posix_thread/robust_list.rs:137-146;
// kernel/core/src/fs/fs_impls/cgroupfs/fs.rs:67-73.
// These operations run after the scheduler has installed a current POSIX task,
// so both current() and as_thread_local() return Some. The scheduler stand-in
// scopes that context and restores it with RAII, including nested entry.
// Verification needs ambient-state effects across calls and thread-local storage.
#![allow(dead_code, unused)]
#![cfg_attr(verus_keep_ghost, feature(proc_macro_hygiene))]
#![crate_type = "lib"]
use std::{cell::RefCell, sync::Arc};

#[cfg(verus_keep_ghost)]
use vstd::prelude::*;

#[cfg_attr(verus_keep_ghost, verus_verify)]
struct Task {
    local: Option<u64>,
}
thread_local! { static CURRENT: RefCell<Option<Arc<Task>>> = const { RefCell::new(None) }; }
#[cfg_attr(verus_keep_ghost, verus_verify)]
impl Task {
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn current() -> Option<Arc<Self>> {
        CURRENT.with(|slot| slot.borrow().clone())
    }
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn as_thread_local(&self) -> Option<&u64> {
        self.local.as_ref()
    }
}
#[cfg_attr(verus_keep_ghost, verus_verify)]
struct Restore(Option<Arc<Task>>);
#[cfg_attr(verus_keep_ghost, verus_verify)]
impl Drop for Restore {
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn drop(&mut self) {
        CURRENT.with(|slot| *slot.borrow_mut() = self.0.take());
    }
}
#[cfg_attr(verus_keep_ghost, verus_spec)]
fn run_task<R>(task: Arc<Task>, f: impl FnOnce() -> R) -> R {
    let previous = CURRENT.with(|slot| slot.replace(Some(task)));
    let _restore = Restore(previous);
    f()
}

#[cfg_attr(verus_keep_ghost, verus_verify)]
#[cfg(not(bad_only))]
mod good {
    #[cfg(verus_keep_ghost)]
    use vstd::prelude::*;

    use super::*;
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn root_inode() -> u64 {
        let task = Task::current().unwrap();
        *task.as_thread_local().unwrap()
    }
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn syscall(mask: u64) -> u64 {
        root_inode() ^ mask
    }
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn client(namespace: u64, mask: u64) -> u64 {
        run_task(
            Arc::new(Task {
                local: Some(namespace),
            }),
            || syscall(mask),
        )
    }
}

#[cfg(any(test, bad_all, bad_case))]
#[cfg_attr(verus_keep_ghost, verus_verify)]
mod bad {
    #[cfg(verus_keep_ghost)]
    use vstd::prelude::*;

    use super::*;
    // BAD: interrupt/boot context has no current task.
    #[cfg(any(test, bad_all, bad_no_task))]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn no_task() -> Arc<Task> {
        let previous = CURRENT.with(|slot| slot.replace(None));
        let _restore = Restore(previous);
        Task::current().unwrap()
    }
    // BAD: a kernel task exists but has no POSIX thread-local payload.
    #[cfg(any(test, bad_all, bad_kernel_task))]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn kernel_task() -> u64 {
        run_task(Arc::new(Task { local: None }), || {
            *Task::current().unwrap().as_thread_local().unwrap()
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn task_entry_and_restore() {
        assert_eq!(good::client(7, 3), 4);
        assert!(Task::current().is_none());
        run_task(Arc::new(Task { local: Some(9) }), || {
            assert_eq!(good::client(0, u64::MAX), u64::MAX);
            assert_eq!(Task::current().unwrap().local, Some(9));
        });
    }
    #[test]
    #[should_panic]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn missing_task() {
        bad::no_task();
    }
    #[test]
    #[should_panic]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn wrong_task_kind() {
        bad::kernel_task();
    }
}
