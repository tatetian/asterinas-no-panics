// P09: Ambient task and POSIX-thread context.
// Sources: kernel/core/src/process/posix_thread/robust_list.rs:137-146;
// kernel/core/src/fs/fs_impls/cgroupfs/fs.rs:67-73.
// These operations run after the scheduler has installed a current POSIX task,
// so both current() and as_thread_local() return Some. The scheduler stand-in
// scopes that context and restores it with RAII, including nested entry.
// Verification needs ambient-state effects across calls and thread-local storage.
#![allow(dead_code, unused)]
#![crate_type = "lib"]
use std::{cell::RefCell, sync::Arc};

struct Task {
    local: Option<u64>,
}
thread_local! { static CURRENT: RefCell<Option<Arc<Task>>> = const { RefCell::new(None) }; }
impl Task {
    fn current() -> Option<Arc<Self>> {
        CURRENT.with(|slot| slot.borrow().clone())
    }
    fn as_thread_local(&self) -> Option<&u64> {
        self.local.as_ref()
    }
}
struct Restore(Option<Arc<Task>>);
impl Drop for Restore {
    fn drop(&mut self) {
        CURRENT.with(|slot| *slot.borrow_mut() = self.0.take());
    }
}
fn run_task<R>(task: Arc<Task>, f: impl FnOnce() -> R) -> R {
    let previous = CURRENT.with(|slot| slot.replace(Some(task)));
    let _restore = Restore(previous);
    f()
}

mod good {
    use super::*;
    fn root_inode() -> u64 {
        let task = Task::current().unwrap();
        *task.as_thread_local().unwrap()
    }
    fn syscall(mask: u64) -> u64 {
        root_inode() ^ mask
    }
    pub fn client(namespace: u64, mask: u64) -> u64 {
        run_task(
            Arc::new(Task {
                local: Some(namespace),
            }),
            || syscall(mask),
        )
    }
}

mod bad {
    use super::*;
    // BAD: interrupt/boot context has no current task.
    pub fn no_task() -> Arc<Task> {
        let previous = CURRENT.with(|slot| slot.replace(None));
        let _restore = Restore(previous);
        Task::current().unwrap()
    }
    // BAD: a kernel task exists but has no POSIX thread-local payload.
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
    fn missing_task() {
        bad::no_task();
    }
    #[test]
    #[should_panic]
    fn wrong_task_kind() {
        bad::kernel_task();
    }
}
