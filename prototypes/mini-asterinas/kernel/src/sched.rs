// SPDX-License-Identifier: MPL-2.0
//! Round-robin run queues, derived from OSTD's FIFO scheduler.
use ostd::{
    cpu::CpuId,
    task::{
        Task,
        scheduler::{self, EnqueueFlags, LocalRunQueue, Scheduler, UpdateFlags},
    },
};

use crate::prelude::*;

/// Marker for the lowest-priority task, which halts until an interrupt.
pub struct Idle;

/// Trusted for the same reason as [`crate::process::thread_of`].
#[cfg_attr(flux, flux::trusted)]
#[cfg_attr(flux, flux::no_panic)]
pub fn is_idle(task: &Task) -> bool {
    task.data().is::<Idle>()
}

pub fn start_idle() -> Result<()> {
    ostd::task::TaskOptions::new(|| {
        loop {
            ostd::task::halt_cpu();
        }
    })
    .data(Idle)
    .spawn()?;
    Ok(())
}

/// One run queue: every task is assigned to the boot CPU, and no other CPU is started.
struct SchedulerImpl {
    queue: SpinLock<RunQueue>,
}

/// Runnable tasks, excluding parked tasks.
struct RunQueue {
    current: Option<Arc<Task>>,
    idle: Option<Arc<Task>>,
    ready: VecDeque<Arc<Task>>,
}

pub fn init() {
    scheduler::inject_scheduler(Box::leak(Box::new(SchedulerImpl {
        queue: SpinLock::new(RunQueue {
            current: None,
            idle: None,
            ready: VecDeque::new(),
        }),
    })));
    scheduler::enable_preemption_on_cpu();
}

impl Scheduler for SchedulerImpl {
    fn enqueue(&self, task: Arc<Task>, _: EnqueueFlags) -> Option<CpuId> {
        let cpu = task.schedule_info().cpu.set_if_is_none(CpuId::bsp());
        let mut queue = self.queue.disable_irq().lock();
        if cpu.is_err()
            && task
                .schedule_info()
                .cpu
                .set_if_is_none(CpuId::bsp())
                .is_err()
        {
            return None;
        }
        if is_idle(&task) {
            queue.idle = Some(task);
        } else {
            queue.ready.push_back(task);
        }
        None
    }

    /// Trusted: Flux crashes on a callback behind `dyn`. The body takes a spin lock with interrupts
    /// disabled and calls OSTD's callback once.
    #[cfg_attr(flux, flux::trusted)]
    #[cfg_attr(flux, flux::trusted_impl)]
    #[cfg_attr(flux, flux::no_panic)]
    fn local_rq_with(&self, f: &mut dyn FnMut(&dyn LocalRunQueue)) {
        f(&*self.queue.disable_irq().lock());
    }

    /// Trusted: Flux crashes on a callback behind `dyn`. The body takes a spin lock with interrupts
    /// disabled and calls OSTD's callback once.
    #[cfg_attr(flux, flux::trusted)]
    #[cfg_attr(flux, flux::trusted_impl)]
    #[cfg_attr(flux, flux::no_panic)]
    fn mut_local_rq_with(&self, f: &mut dyn FnMut(&mut dyn LocalRunQueue)) {
        f(&mut *self.queue.disable_irq().lock());
    }
}

impl LocalRunQueue for RunQueue {
    fn current(&self) -> Option<&Arc<Task>> {
        self.current.as_ref()
    }

    fn update_current(&mut self, flags: UpdateFlags) -> bool {
        !self.ready.is_empty()
            || matches!(flags, UpdateFlags::Wait | UpdateFlags::Exit) && self.idle.is_some()
    }

    fn try_pick_next(&mut self) -> Option<&Arc<Task>> {
        let next = self.ready.pop_front().or_else(|| {
            if self.current.is_none() {
                self.idle.clone()
            } else {
                None
            }
        })?;
        if let Some(old) = self.current.replace(next)
            && !is_idle(&old)
        {
            self.ready.push_back(old);
        }
        self.current.as_ref()
    }

    fn dequeue_current(&mut self) -> Option<Arc<Task>> {
        self.current
            .take()
            .inspect(|t| t.schedule_info().cpu.set_to_none())
    }
}
