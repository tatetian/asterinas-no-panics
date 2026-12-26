// SPDX-License-Identifier: MPL-2.0
//! Registered, interruptible waits. State changes precede notifications.
use core::sync::atomic::{AtomicU64, Ordering};

use ostd::sync::{Waiter, Waker};

use crate::prelude::*;

static NEXT: AtomicU64 = AtomicU64::new(1 << 32);

static EVENTS: SpinLock<BTreeMap<u64, Arc<Waker>>> = SpinLock::new(BTreeMap::new());

/// A scoped registration, installed before inspecting the blocking condition.
/// The shared event set deliberately permits spurious wakes across objects.
pub struct Registration {
    waiter: Waiter,
    id: u64,
    deadline: Option<u64>,
}

impl Registration {
    pub fn new(deadline: Option<u64>) -> Self {
        let (waiter, waker) = Waiter::new_pair();
        let id = NEXT.fetch_add(1, Ordering::Relaxed);
        EVENTS.disable_irq().lock().insert(id, waker.clone());
        if let Some(end) = deadline {
            crate::time::DEADLINES
                .disable_irq()
                .lock()
                .insert((end, id), crate::time::Wake::Task(waker));
        }
        Self {
            waiter,
            id,
            deadline,
        }
    }

    pub fn wait(&self) {
        let thread = crate::process::current();
        if let Some(thread) = &thread {
            thread.blocked.store(true, Ordering::Relaxed);
        }
        self.waiter.wait();
        if let Some(thread) = &thread {
            thread.blocked.store(false, Ordering::Relaxed);
        }
    }
}

impl Drop for Registration {
    fn drop(&mut self) {
        EVENTS.disable_irq().lock().remove(&self.id);
        if let Some(end) = self.deadline {
            crate::time::DEADLINES
                .disable_irq()
                .lock()
                .remove(&(end, self.id));
        }
    }
}

/// Called after publishing changes to readiness, process state or signals.
pub fn notify() {
    for waker in EVENTS.disable_irq().lock().values() {
        waker.wake_up();
    }
}
