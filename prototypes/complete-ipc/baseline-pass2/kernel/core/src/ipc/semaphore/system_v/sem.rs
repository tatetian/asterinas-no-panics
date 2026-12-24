// SPDX-License-Identifier: MPL-2.0

use core::{
    slice::Iter,
    sync::atomic::{AtomicU16, Ordering},
    time::Duration,
};

use atomic_integer_wrapper::define_atomic_version_of_integer_like_type;
use ostd::sync::{Waiter, Waker};

use super::{
    PermissionMode,
    sem_set::{SEMVMX, SemSetInner},
};
use crate::{
    ipc::{IpcFlags, IpcId, IpcNamespace},
    prelude::*,
    process::Pid,
};

#[repr(C)]
#[derive(Clone, Copy, Debug, Pod)]
#[cfg_attr(flux, flux::refined_by(index: int))]
pub(crate) struct SemBuf {
    #[cfg_attr(flux, flux::field(u16[index]))]
    sem_num: u16,
    sem_op: i16,
    sem_flags: i16,
}

#[repr(u16)]
#[derive(Clone, Copy, Debug, PartialEq, Eq, TryFromInt)]
pub(super) enum Status {
    Normal = 0,
    Pending = 1,
    Removed = 2,

    // Errors
    ErrWouldBlock = 4,
    ErrValRange = 5,
}

impl From<Status> for u16 {
    fn from(value: Status) -> Self {
        value as u16
    }
}

define_atomic_version_of_integer_like_type!(Status, try_from = true, {
    struct AtomicStatus(AtomicU16);
});

/// A pending semaphore operation.
#[cfg_attr(flux, flux::refined_by(count: int))]
pub(super) struct PendingOp {
    #[cfg_attr(flux, flux::field(usize[count]))]
    _num_sems: usize,
    #[cfg_attr(flux, flux::field(Vec<SemBuf{v: v.index < count}>))]
    sops: Vec<SemBuf>,
    status: Arc<AtomicStatus>,
    waker: Option<Arc<Waker>>,
    pid: Pid,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(super) enum PendingBlocker {
    Zero(usize),
    Decrease(usize),
    NotBlock,
}

impl PendingOp {
    #[cfg_attr(flux, flux::sig(fn(Vec<SemBuf>{v: v.len <= 500}, Pid, usize[@n]) -> Result<PendingOp[n]>))]
    fn new(sops: Vec<SemBuf>, pid: Pid, num_sems: usize) -> Result<Self> {
        let mut validated = Vec::new();
        let mut i = 0;
        while i < sops.len() {
            let op = &sops[i];
            if op.sem_num as usize >= num_sems {
                return Err(errno!(EFBIG, "the semaphore number is out of bounds"));
            }
            if IpcFlags::from_bits_truncate(op.sem_flags as u32).contains(IpcFlags::SEM_UNDO) {
                // TODO: Add support for the `SEM_UNDO` flag
                return Err(errno!(EINVAL, "SEM_UNDO is not supported yet"));
            }
            validated.push(SemBuf { sem_num: op.sem_num, sem_op: op.sem_op, sem_flags: op.sem_flags });
            i += 1;
        }

        Ok(Self {
            _num_sems: num_sems,
            sops: validated,
            status: Arc::new(AtomicStatus::new(Status::Pending)),
            waker: None,
            pid,
        })
    }

    #[cfg_attr(flux, flux::sig(fn(&PendingOp[@n]) -> Iter<SemBuf{v: v.index < n.count}>))]
    pub(super) fn sops_iter(&self) -> Iter<'_, SemBuf> {
        self.sops.iter()
    }

    pub(super) fn set_status(&self, status: Status) {
        self.status.store(status, Ordering::Relaxed);
    }

    pub(super) fn waker(&self) -> Option<&Arc<Waker>> {
        self.waker.as_ref()
    }

    /// Returns the ID of the semaphore that the operation is blocked on, if there is one.
    ///
    /// The caller should provide `sems` whose size matches the number used to construct this
    /// `PendingOp`. Otherwise, this method may panic.
    #[cfg_attr(flux, flux::sig(fn(&PendingOp[@n], &[Semaphore][n]) -> Result<PendingBlocker, Status>))]
    pub(super) fn blocker(&self, sems: &[Semaphore]) -> Result<PendingBlocker, Status> {
        for op in self.sops.iter() {
            let sem_num = op.sem_num as usize;
            let sem = sems.get(sem_num).unwrap();
            let val = sem.val();

            let flags = IpcFlags::from_bits_truncate(op.sem_flags as u32);

            // Zero condition
            if op.sem_op == 0 && val != 0 {
                if flags.contains(IpcFlags::IPC_NOWAIT) {
                    return Err(Status::ErrWouldBlock);
                }
                return Ok(PendingBlocker::Zero(sem_num));
            }

            if i32::from(op.sem_op) < -val {
                if flags.contains(IpcFlags::IPC_NOWAIT) {
                    return Err(Status::ErrWouldBlock);
                }
                return Ok(PendingBlocker::Decrease(sem_num));
            }
            if i32::from(op.sem_op) > SEMVMX - val {
                return Err(Status::ErrValRange);
            }
        }

        Ok(PendingBlocker::NotBlock)
    }
}

impl Debug for PendingOp {
    fn fmt(&self, f: &mut core::fmt::Formatter<'_>) -> core::fmt::Result {
        f.debug_struct("PendingOp")
            .field("sops", &self.sops)
            .field("status", &(self.status.load(Ordering::Relaxed)))
            .field("pid", &self.pid)
            .finish()
    }
}

#[derive(Debug)]
pub(crate) struct Semaphore {
    val: i32,
    /// The PID of the process that last modified the semaphore.
    ///
    /// This includes the following cases:
    /// - through `semop` with a zero or non-zero `sem_op`,
    /// - through `semctl` with `SETVAL` and `SETALL`, and
    /// - through `SEM_UNDO` on process exit.
    latest_modified_pid: Pid,
}

impl Semaphore {
    pub(super) fn set_val(&mut self, val: i32) {
        self.val = val;
    }

    pub(crate) fn val(&self) -> i32 {
        self.val
    }

    pub(super) fn set_latest_modified_pid(&mut self, pid: Pid) {
        self.latest_modified_pid = pid;
    }

    pub(crate) fn latest_modified_pid(&self) -> Pid {
        self.latest_modified_pid
    }

    pub(super) fn new(val: i32) -> Self {
        Self {
            val,
            latest_modified_pid: 0,
        }
    }
}

#[cfg_attr(flux, flux::sig(fn(IpcId, Vec<SemBuf>{v: v.len <= 500}, Option<Duration>, &Arc<IpcNamespace>, &Context) -> Result<()>))]
pub(crate) fn sem_op(
    sem_id: IpcId,
    sops: Vec<SemBuf>,
    timeout: Option<Duration>,
    ipc_ns: &Arc<IpcNamespace>,
    ctx: &Context,
) -> Result<()> {
    let has_dup = check_dup_sops(&sops);
    if has_dup {
        warn!("Multiple operations on the same semaphore are not supported");
        return Err(errno!(
            EOPNOTSUPP,
            "multiple operations on the same semaphore are not supported"
        ));
    }

    let is_alter = check_alter_sop(&sops);

    // TODO: Support permission check
    warn!("Semaphore operation doesn't support permission check now");

    enum SemOpResult {
        Completed {
            status: Status,
        },
        Pending {
            status: Arc<AtomicStatus>,
            waiter: Waiter,
        },
    }

    let sem_op_result = ipc_ns.with_sem_set(sem_id, PermissionMode::empty(), |sem_set| {
        let mut pending_op = PendingOp::new(sops, ctx.process.pid(), sem_set.num_sems())?;

        let mut inner = sem_set.inner();

        // Try to perform the operation without blocking
        if let Some(status) = perform_atomic_semop(&mut inner.sems, &mut pending_op) {
            if status != Status::Normal {
                return Ok(SemOpResult::Completed { status });
            }

            if is_alter {
                let wake_queue = do_smart_update(&mut inner, &pending_op);
                for wake_op in wake_queue {
                    if let Some(waker) = wake_op.waker {
                        waker.wake_up();
                    }
                }
            }

            sem_set.update_otime();

            return Ok(SemOpResult::Completed { status });
        }

        // Prepare to wait
        let status = pending_op.status.clone();
        let (waiter, waker) = Waiter::new_pair();
        pending_op.waker = Some(waker);

        // Insert the operation to the pending list
        if is_alter {
            inner.pending_alter.push_back(pending_op);
        } else {
            inner.pending_const.push_back(pending_op);
        }

        Ok(SemOpResult::Pending { status, waiter })
    })?;

    fn map_status_to_result(status: Status, waiter_error: Option<Error>) -> Result<()> {
        match status {
            Status::Normal => Ok(()),
            Status::Removed => Err(errno!(EIDRM, "the semaphore set is removed")),
            Status::Pending => {
                if let Some(err) = waiter_error
                    && err.error() == Errno::ETIME
                {
                    Err(errno!(EAGAIN, "the time limit is reached"))
                } else {
                    Err(errno!(
                        EINTR,
                        "the current thread is interrupted by a signal"
                    ))
                }
            }
            Status::ErrWouldBlock => Err(errno!(EAGAIN, "the semaphore operation would block")),
            Status::ErrValRange => Err(errno!(ERANGE, "the semaphore value exceeds SEMVMX")),
        }
    }

    let (waiter_result, status) = match sem_op_result {
        SemOpResult::Completed { status } => return map_status_to_result(status, None),
        SemOpResult::Pending { status, waiter } => {
            let result = waiter.pause_timeout(&timeout.as_ref().into());
            (result, status)
        }
    };

    if matches!(status.load(Ordering::Relaxed), Status::Pending) {
        // Remove and check again to avoid race conditions
        let _ = ipc_ns.with_sem_set(sem_id, PermissionMode::empty(), |sem_set| {
            let mut inner = sem_set.inner();
            let pending_ops = if is_alter {
                &mut inner.pending_alter
            } else {
                &mut inner.pending_const
            };
            // FIXME: This may be time-consuming
            pending_ops.retain(|op| !Arc::ptr_eq(&op.status, &status));

            Ok(())
        });
    }

    map_status_to_result(status.load(Ordering::Relaxed), waiter_result.err())
}

/// Checks whether there are two operations that will operate on the same semaphore and the first
/// operation is an alteration operation.
fn check_dup_sops(sops: &[SemBuf]) -> bool {
    fn check_dup_slow(sops: &[SemBuf]) -> bool {
        let mut i = 0;
        while i < sops.len() {
            let op_i = &sops[i];
            if op_i.sem_op != 0 {
                let mut j = i + 1;
                while j < sops.len() {
                    if op_i.sem_num == sops[j].sem_num {
                        return true;
                    }
                    j += 1;
                }
            }
            i += 1;
        }
        false
    }

    let mut mask = 0;
    for op in sops.iter() {
        let bit = 1u64 << (op.sem_num % 64);
        if mask & bit != 0 {
            return check_dup_slow(sops);
        }
        if op.sem_op != 0 {
            mask |= bit;
        }
    }
    false
}

/// Checks whether there is an operation that will change the value of a semaphore.
fn check_alter_sop(sops: &[SemBuf]) -> bool {
    for op in sops {
        if op.sem_op != 0 {
            return true;
        }
    }
    false
}

/// Looks for operations that can be completed after an alteration operation and then completes
/// them.
///
/// Reference: <https://elixir.bootlin.com/linux/v6.0.9/source/ipc/sem.c#L1029>
#[cfg_attr(flux, flux::sig(fn(&mut SemSetInner[@n], &PendingOp[n]) -> LinkedList<PendingOp[n]>))]
fn do_smart_update(inner: &mut SemSetInner, pending_op: &PendingOp) -> LinkedList<PendingOp> {
    let mut wake_queue = LinkedList::new();

    let (sems, pending_alter, pending_const) = inner.field_mut();

    if !pending_const.is_empty() {
        do_smart_wakeup_zero(sems, pending_const, pending_op, &mut wake_queue);
    }
    if !pending_alter.is_empty() {
        let _ = update_pending_alter(sems, pending_alter, pending_const, &mut wake_queue);
    }

    wake_queue
}

/// Looks for alteration operations that can be completed and then completes them.
///
/// This method returns whether at least one operation has been completed. The caller should update
/// the semaphore set's `otime`.
///
/// Reference: <https://elixir.bootlin.com/linux/v6.0.9/source/ipc/sem.c#L949>
#[must_use]
#[cfg_attr(flux, flux::sig(fn(&mut [Semaphore][@n], &mut LinkedList<PendingOp[n]>, &mut LinkedList<PendingOp[n]>, &mut LinkedList<PendingOp[n]>) -> bool))]
pub(super) fn update_pending_alter(
    sems: &mut [Semaphore],
    pending_alter: &mut LinkedList<PendingOp>,
    pending_const: &mut LinkedList<PendingOp>,
    wake_queue: &mut LinkedList<PendingOp>,
) -> bool {
    let mut has_completed = false;

    let mut cursor = pending_alter.cursor_front_mut();
    while let Some(alter_op) = cursor.current() {
        let Some(status) = perform_atomic_semop(sems, alter_op) else {
            cursor.move_next();
            continue;
        };
        alter_op.set_status(status);

        let mut alter_op = cursor.remove_current_as_list().unwrap();
        if status != Status::Normal {
            wake_queue.append(&mut alter_op);
            continue;
        }
        has_completed = true;

        do_smart_wakeup_zero(sems, pending_const, alter_op.front().unwrap(), wake_queue);
        wake_queue.append(&mut alter_op);

        // Retry from the beginning since we've performed some alteration.
        cursor = pending_alter.cursor_front_mut();
    }

    has_completed
}

/// Wakes up pending tasks on constant operations if an alteration operation made those constant
/// operations possible to complete.
///
/// Reference: <https://elixir.bootlin.com/linux/v6.0.9/source/ipc/sem.c#L893>
#[cfg_attr(flux, flux::sig(fn(&mut [Semaphore][@n], &mut LinkedList<PendingOp[n]>, &PendingOp[n], &mut LinkedList<PendingOp[n]>))) ]
fn do_smart_wakeup_zero(
    sems: &mut [Semaphore],
    pending_const: &mut LinkedList<PendingOp>,
    pending_op: &PendingOp,
    wake_queue: &mut LinkedList<PendingOp>,
) {
    for sop in pending_op.sops.iter() {
        if sems[sop.sem_num as usize].val == 0 {
            let _ = wake_const_ops(sems, pending_const, wake_queue);
            return;
        }
    }
}

/// Wakes up pending tasks on constant operations if they can be completed.
///
/// This method returns whether at least one operation has been completed. The caller should update
/// the semaphore set's `otime`.
///
/// Reference: <https://elixir.bootlin.com/linux/v6.0.9/source/ipc/sem.c#L854>
#[must_use]
#[cfg_attr(flux, flux::sig(fn(&mut [Semaphore][@n], &mut LinkedList<PendingOp[n]>, &mut LinkedList<PendingOp[n]>) -> bool))]
pub(super) fn wake_const_ops(
    sems: &mut [Semaphore],
    pending_const: &mut LinkedList<PendingOp>,
    wake_queue: &mut LinkedList<PendingOp>,
) -> bool {
    let mut has_completed = false;

    let mut cursor = pending_const.cursor_front_mut();
    while let Some(const_op) = cursor.current() {
        if let Some(status) = perform_atomic_semop(sems, const_op) {
            has_completed |= status == Status::Normal;
            const_op.set_status(status);
            wake_queue.append(&mut cursor.remove_current_as_list().unwrap());
        } else {
            cursor.move_next();
        }
    }

    has_completed
}

/// Performs atomic semaphore operations.
///
/// 1. Return `Some(Status::Normal)` if all the operations succeed.
/// 2. Return `None` if the caller needs to wait.
/// 3. Return `Some(error_status)` if the operations cause an error.
///
/// Reference: <https://elixir.bootlin.com/linux/v6.0.9/source/ipc/sem.c#L719>
#[cfg_attr(flux, flux::sig(fn(&mut [Semaphore][@n], &mut PendingOp[n]) -> Option<Status>))]
fn perform_atomic_semop(sems: &mut [Semaphore], pending_op: &mut PendingOp) -> Option<Status> {
    match pending_op.blocker(sems) {
        Ok(PendingBlocker::NotBlock) => (),
        Ok(PendingBlocker::Zero(_) | PendingBlocker::Decrease(_)) => return None,
        Err(status) => return Some(status),
    }

    // Success, do operation
    for op in pending_op.sops_iter() {
        let sem = &mut sems[op.sem_num as usize];
        sem.val += i32::from(op.sem_op);
        sem.latest_modified_pid = pending_op.pid;
    }

    Some(Status::Normal)
}
