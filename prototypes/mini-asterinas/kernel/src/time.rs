// SPDX-License-Identifier: MPL-2.0
//! Calibrated TSC timekeeping and per-process interval timers.
use core::sync::atomic::{AtomicU64, Ordering};

use crate::{prelude::*, process::Thread};

/// A recurring deadline with a signal payload and clock domain.
#[derive(Clone, Copy, Default)]
pub struct Timer {
    pub clock: usize,
    pub epoch: u64,
    pub signal: usize,
    pub value: usize,
    pub deadline: u64,
    pub interval: u64,
}

/// Deadline payloads; signal delivery is deferred out of interrupt context.
pub enum Wake {
    Task(Arc<ostd::sync::Waker>),
    Alarm(alloc::sync::Weak<crate::process::Process>),
}

pub static DEADLINES: SpinLock<BTreeMap<(u64, u64), Wake>> = SpinLock::new(BTreeMap::new());

static EXPIRED: SpinLock<Vec<Wake>> = SpinLock::new(Vec::new());

pub static IDLE_NS: AtomicU64 = AtomicU64::new(0);

static WORK: ostd::sync::WaitQueue = ostd::sync::WaitQueue::new();

/// The interrupt only touches IRQ-safe locks and OSTD wakers.
#[cfg_attr(
    flux,
    flux::qualifiers(crate::hints::AtMost2, crate::hints::AtMost3, crate::hints::AtLeast3)
)]
pub fn init() -> Result<()> {
    now();
    ostd::timer::register_callback_on_cpu(|| {
        if ostd::task::Task::current().is_some_and(|t| crate::sched::is_idle(&t)) {
            IDLE_NS.fetch_add(1_000_000, Ordering::Relaxed);
        }
        if let Some(task) = ostd::task::Task::current()
            && let Some(t) = crate::process::thread_of(&task)
        {
            let index = usize::from(!t.in_user.load(Ordering::Relaxed));
            t.cpu[index].fetch_add(1_000_000, Ordering::Relaxed);
            t.process.cpu[index].fetch_add(1_000_000, Ordering::Relaxed);
            if t.process.timer.disable_irq().lock().iter().any(|timer| {
                timer.clock != 0
                    && timer.deadline != 0
                    && timer.deadline <= timer_now(&t.process, timer.clock)
            }) {
                EXPIRED
                    .disable_irq()
                    .lock()
                    .push(Wake::Alarm(Arc::downgrade(&t.process)));
                WORK.wake_one();
            }
        }
        let now = now();
        let mut queue = DEADLINES.disable_irq().lock();
        while let Some(first) = queue.first_entry() {
            if first.key().0 > now {
                break;
            }
            match first.remove() {
                Wake::Task(waker) => {
                    waker.wake_up();
                    EXPIRED.disable_irq().lock().push(Wake::Task(waker));
                    WORK.wake_one();
                }
                Wake::Alarm(process) => {
                    EXPIRED.disable_irq().lock().push(Wake::Alarm(process));
                    WORK.wake_one();
                }
            }
        }
    });
    ostd::task::TaskOptions::new(|| {
        loop {
            let event = WORK.wait_until(|| EXPIRED.disable_irq().lock().pop());
            let Wake::Alarm(weak) = event else {
                continue;
            };
            let Some(process) = weak.upgrade() else {
                continue;
            };
            let mut timers = process.timer.disable_irq().lock();
            let mut signals = Vec::new();
            for timer in timers.iter_mut() {
                let now = timer_now(&process, timer.clock);
                if timer.deadline == 0 || timer.deadline > now {
                    continue;
                }
                // A timer without an interval fires once.
                timer.deadline = match (now - timer.deadline).checked_div(timer.interval) {
                    None => 0,
                    Some(periods) => timer
                        .deadline
                        .saturating_add((periods + 1).saturating_mul(timer.interval)),
                };
                if timer.signal != 0 {
                    signals.push((timer.signal, timer.value));
                }
            }
            arm(&process, &timers);
            drop(timers);
            for (signal, value) in signals {
                let thread = crate::process::THREADS
                    .lock()
                    .values()
                    .filter(|t| t.process.pid == process.pid)
                    .min_by_key(|t| t.signals.lock().mask & (1 << (signal - 1)) != 0)
                    .cloned();
                if let Some(thread) = thread {
                    crate::signal::queue(&thread, signal, -2, value);
                }
            }
        }
    })
    .spawn()?;
    Ok(())
}

/// CPU timer clocks: zero is monotonic, one is user time, two is user plus system.
fn timer_now(process: &crate::process::Process, clock: usize) -> u64 {
    if clock == 0 {
        now()
    } else {
        process.cpu[0].load(Ordering::Relaxed)
            + if clock == 2 {
                process.cpu[1].load(Ordering::Relaxed)
            } else {
                0
            }
    }
}

/// Keeps one wall-clock queue entry per process, at its earliest timer deadline.
fn arm(process: &Arc<crate::process::Process>, timers: &[Timer]) {
    let deadline = timers
        .iter()
        .filter(|t| t.clock == 0 && t.deadline != 0)
        .map(|t| t.deadline)
        .min()
        .unwrap_or(0);
    let mut queue = DEADLINES.disable_irq().lock();
    queue.retain(|key, _| key.1 != process.pid as u64);
    if deadline != 0 {
        queue.insert(
            (deadline, process.pid as u64),
            Wake::Alarm(Arc::downgrade(process)),
        );
    }
}

/// Clamps the calibrated counter across CPUs to preserve monotonicity.
pub fn now() -> u64 {
    static START: spin::Once<u64> = spin::Once::new();
    static LAST: AtomicU64 = AtomicU64::new(0);
    let start = *START.call_once(ostd::arch::read_tsc);
    let ticks = ostd::arch::read_tsc().saturating_sub(start);
    let nanos = ((ticks as u128 * 1_000_000_000) / ostd::arch::tsc_freq().max(1) as u128) as u64;
    LAST.fetch_max(nanos, Ordering::Relaxed).max(nanos)
}

pub fn duration(t: &Thread, address: usize) -> Result<u64> {
    let value: [i64; 2] = t.vm().load(address)?;
    if value[0] < 0 || !(0..1_000_000_000).contains(&value[1]) {
        return_errno!(EINVAL);
    }
    (value[0] as u64)
        .checked_mul(1_000_000_000)
        .and_then(|n| n.checked_add(value[1] as u64))
        .ok_or(Error(Errno::EINVAL))
}

pub fn clock(t: &Thread, id: usize) -> Result<u64> {
    match id {
        0 | 5 => Ok(now() + 1_800_000_000_000_000_000),
        2 | 3 => {
            let cpu = if id == 2 { &t.process.cpu } else { &t.cpu };
            Ok(cpu.iter().map(|v| v.load(Ordering::Relaxed)).sum())
        }
        1 | 4 | 6 | 7 => Ok(now()),
        _ => {
            return_errno!(EINVAL);
        }
    }
}

#[cfg_attr(
    flux,
    flux::qualifiers(crate::hints::AtMost2, crate::hints::AtMost3, crate::hints::AtLeast3)
)]
pub fn call(t: &Thread, n: usize, a: [usize; 6]) -> Result<usize> {
    let vm = t.vm();
    match n {
        222 => {
            let [clockid, sevp, timerid, ..] = a;
            if clockid > 1 {
                return_errno!(EINVAL);
            }
            let event: [usize; 8] = if sevp == 0 {
                [0, 14, 0, 0, 0, 0, 0, 0]
            } else {
                vm.load(sevp)?
            };
            let signal = event[1] as u32 as usize;
            let notify = event[1] >> 32;
            if notify > 1 || notify == 0 && !(1..=64).contains(&signal) {
                return_errno!(EINVAL);
            }
            let mut timers = t.process.timer.disable_irq().lock();
            let id = timers.len() - 3;
            timers.push(Timer {
                signal: if notify == 1 { 0 } else { signal },
                value: if sevp == 0 { id } else { event[0] },
                epoch: if clockid == 0 {
                    1_800_000_000_000_000_000
                } else {
                    0
                },
                ..Default::default()
            });
            drop(timers);
            vm.store(timerid, &(id as u32))?;
            return Ok(0);
        }
        223..=226 => {
            let [timerid, flags_or_curr_value, new_value, old_value, ..] = a;
            let new = if n == 223 {
                if flags_or_curr_value & !1 != 0 {
                    return_errno!(EINVAL);
                }
                Some((duration(t, new_value)?, duration(t, new_value + 16)?))
            } else {
                None
            };
            let mut timers = t.process.timer.disable_irq().lock();
            let timer = timers
                .get_mut(timerid.checked_add(3).ok_or(Error(Errno::EINVAL))?)
                .filter(|t| t.signal != usize::MAX)
                .ok_or(Error(Errno::EINVAL))?;
            let old = *timer;
            if let Some((interval, value)) = new {
                timer.interval = interval;
                timer.deadline = if value == 0 {
                    0
                } else if flags_or_curr_value & 1 != 0 {
                    value.saturating_sub(timer.epoch).max(1)
                } else {
                    now().saturating_add(value)
                };
            }
            if n == 226 {
                timer.signal = usize::MAX;
                timer.deadline = 0;
            }
            arm(&t.process, &timers);
            drop(timers);
            let output = if n == 224 {
                flags_or_curr_value
            } else if n == 223 {
                old_value
            } else {
                0
            };
            if output != 0 || n == 224 {
                let left = old.deadline.saturating_sub(now());
                vm.store(
                    output,
                    &[
                        old.interval / 1_000_000_000,
                        old.interval % 1_000_000_000,
                        left / 1_000_000_000,
                        left % 1_000_000_000,
                    ],
                )?;
            }
            return Ok(0);
        }
        37 | 38 | 36 => {
            let [seconds_or_which, new_or_curr_value, old_value, ..] = a;
            if n != 37 && seconds_or_which > 2 {
                return_errno!(EINVAL);
            }
            let which = if n == 37 { 0 } else { seconds_or_which };
            let value = if n == 37 {
                Some(Timer {
                    deadline: (seconds_or_which as u32 as u64) * 1_000_000_000,
                    interval: 0,
                    ..Default::default()
                })
            } else if n == 38 {
                let values: [i64; 4] = if new_or_curr_value == 0 {
                    [0; 4]
                } else {
                    vm.load(new_or_curr_value)?
                };
                if values[0] < 0
                    || values[2] < 0
                    || !(0..1_000_000).contains(&values[1])
                    || !(0..1_000_000).contains(&values[3])
                {
                    return_errno!(EINVAL);
                }
                Some(Timer {
                    interval: (values[0] as u64)
                        .saturating_mul(1_000_000_000)
                        .saturating_add(values[1] as u64 * 1000),
                    deadline: (values[2] as u64)
                        .saturating_mul(1_000_000_000)
                        .saturating_add(values[3] as u64 * 1000),
                    ..Default::default()
                })
            } else {
                None
            };
            let now = timer_now(&t.process, which);
            let old = {
                let mut timers = t.process.timer.disable_irq().lock();
                let old = timers[which];
                if let Some(mut value) = value {
                    if value.deadline != 0 {
                        value.deadline = now.saturating_add(value.deadline);
                    }
                    value.clock = which;
                    value.signal = [14, 26, 27][which];
                    timers[which] = value;
                    arm(&t.process, &timers);
                }
                old
            };
            let remaining = old.deadline.saturating_sub(now);
            if n == 37 {
                return Ok(remaining.div_ceil(1_000_000_000) as usize);
            }
            let output = if n == 36 {
                new_or_curr_value
            } else {
                old_value
            };
            if output != 0 || n == 36 {
                vm.store(
                    output,
                    &[
                        old.interval / 1_000_000_000,
                        old.interval % 1_000_000_000 / 1000,
                        remaining / 1_000_000_000,
                        remaining % 1_000_000_000 / 1000,
                    ],
                )?;
            }
        }
        228 | 229 => {
            let [clockid, tp, ..] = a;
            let value = if n == 228 {
                clock(t, clockid)?
            } else {
                clock(t, clockid)?;
                1_000_000_000u64.div_ceil(ostd::arch::tsc_freq().max(1))
            };
            if tp != 0 {
                vm.store(tp, &[value / 1_000_000_000, value % 1_000_000_000])?;
            }
        }
        96 => {
            let [tv, tz, ..] = a;
            let value = clock(t, 0)?;
            if tv != 0 {
                vm.store(tv, &[value / 1_000_000_000, value % 1_000_000_000 / 1000])?;
            }
            if tz != 0 {
                vm.store(tz, &[0u32; 2])?;
            }
        }
        201 => {
            let [tloc, ..] = a;
            let value = clock(t, 0)? / 1_000_000_000;
            if tloc != 0 {
                vm.store(tloc, &value)?;
            }
            return Ok(value as usize);
        }
        35 | 230 => {
            let [req_or_clockid, rem_or_flags, req, rem, ..] = a;
            let (id, flags, ptr) = if n == 35 {
                (1, 0, req_or_clockid)
            } else {
                (req_or_clockid, rem_or_flags, req)
            };
            if (2..=6).contains(&id) {
                return_errno!(EOPNOTSUPP);
            }
            let duration = duration(t, ptr)?;
            let deadline = if flags & 1 != 0 {
                duration
            } else {
                clock(t, id)?.saturating_add(duration)
            };
            let wait = crate::wait::Registration::new(Some(
                now().saturating_add(deadline.saturating_sub(clock(t, id)?)),
            ));
            while clock(t, id)? < deadline {
                if crate::signal::pending(t) {
                    let remain = if n == 35 { rem_or_flags } else { rem };
                    if flags & 1 == 0 && remain != 0 {
                        let left = deadline.saturating_sub(clock(t, id)?);
                        vm.store(remain, &[left / 1_000_000_000, left % 1_000_000_000])?;
                    }
                    return_errno!(EINTR);
                }
                wait.wait(t);
            }
        }
        100 => {
            let [buf, ..] = a;
            if buf != 0 {
                vm.store(
                    buf,
                    &[
                        t.process.cpu[0].load(Ordering::Relaxed) / 10_000_000,
                        t.process.cpu[1].load(Ordering::Relaxed) / 10_000_000,
                        t.process.children_cpu[0].load(Ordering::Relaxed) / 10_000_000,
                        t.process.children_cpu[1].load(Ordering::Relaxed) / 10_000_000,
                    ],
                )?;
            }
            return Ok((now() / 10_000_000) as usize);
        }
        98 => {
            let [who, usage_ptr, ..] = a;
            let cpu = match who as i32 {
                0 => &t.process.cpu,
                -1 => &t.process.children_cpu,
                1 => &t.cpu,
                _ => {
                    return_errno!(EINVAL);
                }
            };
            let mut usage = [0u64; 18];
            for i in 0..2 {
                let ns = cpu[i].load(Ordering::Relaxed);
                usage[i * 2] = ns / 1_000_000_000;
                usage[i * 2 + 1] = ns % 1_000_000_000 / 1000;
            }
            vm.store(usage_ptr, &usage)?;
        }
        _ => {
            return_errno!(ENOSYS);
        }
    }
    Ok(0)
}

/// Exec and exit drop the POSIX timers. Exit also disarms the three interval timers and
/// cancels their queued wake. It keeps the three slots: a process always has them.
#[cfg_attr(
    flux,
    flux::qualifiers(crate::hints::AtMost2, crate::hints::AtMost3, crate::hints::AtLeast3)
)]
pub fn reset(process: &Arc<crate::process::Process>, exiting: bool) {
    let mut timers = process.timer.disable_irq().lock();
    timers.truncate(3);
    if exiting {
        timers.fill(Timer::default());
    }
    arm(process, &timers);
}
