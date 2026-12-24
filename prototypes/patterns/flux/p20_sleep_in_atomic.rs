// P20: Sleep in atomic context.
// Sources: ostd/src/task/atomic_mode.rs:31-46;
// ostd/src/sync/mutex.rs:40-44; ostd/src/sync/wait.rs:186-190.
// Sleep-capable code runs after spin/preemption guards drop, with IRQs enabled.
// The local SpinLock models only its guard's preemption effect (no protected data),
// and the wait stub models the sleep path's might_sleep check, not scheduling.
// Verification needs ambient effects, nested RAII lifetimes, and thread confinement.
#![allow(dead_code, unused)]
#![crate_type = "lib"]
use std::{cell::Cell, marker::PhantomData, rc::Rc};

thread_local! {
    static PREEMPT: Cell<u32> = const { Cell::new(0) };
    static IRQ_ENABLED: Cell<bool> = const { Cell::new(true) };
}
fn might_sleep() {
    if PREEMPT.with(Cell::get) != 0 || !IRQ_ENABLED.with(Cell::get) {
        panic!("sleep in atomic context");
    }
}
struct SpinLock;
struct PreemptGuard(PhantomData<Rc<()>>); // !Send and !Sync, like OSTD guards.
impl SpinLock {
    fn lock(&self) -> PreemptGuard {
        PREEMPT.with(|count| count.set(count.get() + 1));
        PreemptGuard(PhantomData)
    }
}
impl Drop for PreemptGuard {
    fn drop(&mut self) {
        PREEMPT.with(|count| count.set(count.get() - 1));
    }
}
struct IrqGuard {
    was_enabled: bool,
    local: PhantomData<Rc<()>>,
}
impl IrqGuard {
    fn disable() -> Self {
        Self {
            was_enabled: IRQ_ENABLED.with(|enabled| enabled.replace(false)),
            local: PhantomData,
        }
    }
}
impl Drop for IrqGuard {
    fn drop(&mut self) {
        IRQ_ENABLED.with(|enabled| enabled.set(self.was_enabled));
    }
}
struct Waiter;
impl Waiter {
    fn wait(&self) {
        might_sleep();
    }
}

extern crate flux_alloc;
extern crate flux_core;

#[cfg(not(flux_bad))]
mod good {
    use super::*;
    fn update(value: u64) -> u64 {
        let outer_lock = SpinLock;
        let inner_lock = SpinLock;
        let outer = outer_lock.lock();
        let result = {
            let _inner = inner_lock.lock();
            value ^ 1
        };
        drop(outer);
        result
    }
    // Scheduler entry starts in task context: no guard and IRQs enabled.
    pub fn client(value: u64) -> u64 {
        let result = update(value);
        Waiter.wait();
        result
    }
}

#[cfg(not(flux_good))]
mod bad {
    use super::*;
    // BAD: dropping the inner guard still leaves the outer guard disabling preemption.
    #[cfg(any(not(flux_one_bad), flux_bad_outer_still_held))]
    pub fn outer_still_held() {
        let outer_lock = SpinLock;
        let inner_lock = SpinLock;
        let _outer = outer_lock.lock();
        {
            let _inner = inner_lock.lock();
        }
        Waiter.wait();
    }
    // BAD: zero preemption guards do not suffice if local IRQs are disabled.
    #[cfg(any(not(flux_one_bad), flux_bad_irq_disabled))]
    pub fn irq_disabled() {
        let _irq = IrqGuard::disable();
        Waiter.wait();
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn guards_end_before_sleep() {
        assert_eq!(good::client(7), 6);
        assert_eq!(good::client(u64::MAX), u64::MAX - 1);
        assert_eq!(PREEMPT.with(Cell::get), 0);
        assert!(IRQ_ENABLED.with(Cell::get));
    }
    #[test]
    #[should_panic]
    fn held_guard() {
        bad::outer_still_held();
    }
    #[test]
    #[should_panic]
    fn interrupts_off() {
        bad::irq_disabled();
    }
}
