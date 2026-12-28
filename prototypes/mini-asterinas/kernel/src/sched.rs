// SPDX-License-Identifier: MPL-2.0
//! Round-robin run queues, derived from OSTD's FIFO scheduler.
use ostd::{
    cpu::{CpuId, PinCurrentCpu},
    task::{
        Task, disable_preempt,
        scheduler::{self, EnqueueFlags, LocalRunQueue, Scheduler, UpdateFlags},
    },
    util::id_set::Id,
};

use crate::prelude::*;

/// Marker for the lowest-priority task, which halts until an interrupt.
pub struct Idle;

/// Whether a task is the idle task.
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

/// Per-CPU run queues with all new tasks assigned to the BSP.
#[cfg_attr(flux, flux::refined_by())]
struct SchedulerImpl {
    /// One queue per CPU: the verifier checks that a CPU number is always a valid index.
    #[cfg_attr(flux, flux::field(Vec<SpinLock<RunQueue>>[stoic_ostd_specs::contracts::num_cpus()]))]
    queues: Vec<SpinLock<RunQueue>>,
}

/// Runnable tasks, excluding parked tasks.
struct RunQueue {
    current: Option<Arc<Task>>,
    idle: Option<Arc<Task>>,
    ready: VecDeque<Arc<Task>>,
}

pub fn init() {
    let queues = (0..ostd::cpu::num_cpus())
        .map(|_| {
            SpinLock::new(RunQueue {
                current: None,
                idle: None,
                ready: VecDeque::new(),
            })
        })
        .collect();
    scheduler::inject_scheduler(Box::leak(Box::new(SchedulerImpl { queues })));
    scheduler::enable_preemption_on_cpu();
}

impl Scheduler for SchedulerImpl {
    fn enqueue(&self, task: Arc<Task>, _: EnqueueFlags) -> Option<CpuId> {
        let cpu = task.schedule_info().cpu.set_if_is_none(CpuId::bsp());
        let mut queue = self.queues[cpu.err().unwrap_or(CpuId::bsp()).as_usize()]
            .disable_irq()
            .lock();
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

    fn local_rq_with(&self, f: &mut dyn FnMut(&dyn LocalRunQueue)) {
        let guard = disable_preempt();
        f(&*self.queues[guard.current_cpu().as_usize()]
            .disable_irq()
            .lock());
    }

    fn mut_local_rq_with(&self, f: &mut dyn FnMut(&mut dyn LocalRunQueue)) {
        let guard = disable_preempt();
        f(&mut *self.queues[guard.current_cpu().as_usize()]
            .disable_irq()
            .lock());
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
