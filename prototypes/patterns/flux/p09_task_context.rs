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

#[cfg(not(flux_good))]
mod legacy {
    use super::*;
    pub(super) struct Task {
        pub(super) local: Option<u64>,
    }
    thread_local! { pub(super) static CURRENT: RefCell<Option<Arc<Task>>> = const { RefCell::new(None) }; }
    impl Task {
        pub(super) fn current() -> Option<Arc<Self>> {
            CURRENT.with(|slot| slot.borrow().clone())
        }
        pub(super) fn as_thread_local(&self) -> Option<&u64> {
            self.local.as_ref()
        }
    }
    pub(super) struct Restore(pub(super) Option<Arc<Task>>);
    impl Drop for Restore {
        fn drop(&mut self) {
            CURRENT.with(|slot| *slot.borrow_mut() = self.0.take());
        }
    }
    pub(super) fn run_task<R>(task: Arc<Task>, f: impl FnOnce() -> R) -> R {
        let previous = CURRENT.with(|slot| slot.replace(Some(task)));
        let _restore = Restore(previous);
        f()
    }
}
#[cfg(not(flux_good))]
use legacy::*;

extern crate flux_alloc;
extern crate flux_core;

#[cfg(not(flux_bad))]
mod good {
    struct Context<'a> {
        thread_local: &'a u64,
    }
    fn root_inode(ctx: &Context<'_>) -> u64 {
        *ctx.thread_local
    }
    fn syscall(ctx: &Context<'_>, mask: u64) -> u64 {
        root_inode(ctx) ^ mask
    }
    pub fn client(namespace: u64, mask: u64) -> u64 {
        let ctx = Context {
            thread_local: &namespace,
        };
        syscall(&ctx, mask)
    }
}

#[cfg(not(flux_good))]
mod bad {
    use super::*;
    // BAD: interrupt/boot context has no current task.
    #[cfg(any(not(flux_one_bad), flux_bad_no_task))]
    pub fn no_task() -> Arc<Task> {
        let previous = CURRENT.with(|slot| slot.replace(None));
        let _restore = Restore(previous);
        Task::current().unwrap()
    }
    // BAD: a kernel task exists but has no POSIX thread-local payload.
    #[cfg(any(not(flux_one_bad), flux_bad_kernel_task))]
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
