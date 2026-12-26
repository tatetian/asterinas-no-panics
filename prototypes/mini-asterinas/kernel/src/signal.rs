// SPDX-License-Identifier: MPL-2.0
//! Signal queues and the x86-64 rt signal frame ABI.
use core::sync::atomic::Ordering;

use ostd::arch::cpu::context::{GeneralRegs, UserContext};
use ostd_pod::Pod;

use crate::{
    prelude::*,
    process::{self, Thread},
};

const UNMASKABLE: u64 = (1 << 8) | (1 << 18);

/// Per-thread pending signals, mask and alternate-stack snapshot.
pub struct Signals {
    pub mask: u64,
    pub queue: VecDeque<(usize, i32, usize)>,
    pub alt: [usize; 3],
    pub restore_mask: Option<u64>,
}

impl Signals {
    pub fn new() -> Self {
        Self {
            mask: 0,
            queue: VecDeque::new(),
            alt: [0, 0, 0],
            restore_mask: None,
        }
    }
}

/// Publishes a pending signal before waking interruptible sleepers.
pub fn queue(t: &Thread, signal: usize, code: i32, value: usize) {
    if !(1..=64).contains(&signal) {
        return;
    }
    let mut signals = t.signals.lock();
    if signal >= 32 || !signals.queue.iter().any(|v| v.0 == signal) {
        if signals.queue.len() < 1024 {
            signals.queue.push_back((signal, code, value));
        }
    }
    drop(signals);
    crate::wait::notify();
}

/// Tests deliverable signals and process exit or exec requests.
pub fn pending(t: &Thread) -> bool {
    let execing = t.process.execing.load(Ordering::Acquire);
    if execing != 0 && execing != t.tid() {
        return true;
    }
    if t.process.killed.load(Ordering::Acquire) != 0 {
        return true;
    }
    let signals = t.signals.lock();
    signals.queue.iter().any(|v| {
        signals.mask & (1 << (v.0 - 1)) == 0
            && (!t.process.stopped.load(Ordering::Acquire)
                || [SIGKILL, SIGCONT, SIGSTOP].contains(&v.0))
    })
}

/// Selects recipients by PID, TID or process group and checks credentials.
pub fn send(sender: &Thread, pid: i32, signal: usize, by_tid: bool) -> Result<usize> {
    if signal > 64 || by_tid && pid <= 0 {
        return_errno!(EINVAL);
    }
    let pgid = sender.process.state.lock().pgid;
    let threads: Vec<_> = process::THREADS.lock().values().cloned().collect();
    let mut found = false;
    let mut denied = false;
    let mut seen = Vec::new();
    for thread in &threads {
        let p = &thread.process;
        let matches = if by_tid {
            thread.tid() == pid as u32
        } else if pid > 0 {
            p.pid == pid as u32
        } else if pid == -1 {
            p.pid != 1
        } else {
            p.state.lock().pgid == if pid == 0 { pgid } else { pid.unsigned_abs() }
        };
        if !matches || !by_tid && seen.contains(&p.pid) {
            continue;
        }
        let masked = signal != 0 && thread.signals.lock().mask & (1 << (signal - 1)) != 0;
        if !by_tid
            && masked
            && threads.iter().any(|other| {
                other.process.pid == p.pid && other.signals.lock().mask & (1 << (signal - 1)) == 0
            })
        {
            continue;
        }
        let sender_ids = {
            let state = sender.process.state.lock();
            (state.uid, state.sid)
        };
        let permitted = {
            let state = p.state.lock();
            sender_ids.0[1] == 0
                || [sender_ids.0[0], sender_ids.0[1]]
                    .iter()
                    .any(|id| *id == state.uid[0] || *id == state.uid[2])
                || signal == SIGCONT && sender_ids.1 == state.sid
        };
        if !permitted {
            denied = true;
            continue;
        }
        seen.push(p.pid);
        found = true;
        if signal == 0 {
            continue;
        }
        if signal == SIGCONT {
            if p.stopped.swap(false, Ordering::AcqRel) {
                p.state.lock().event = Some(0xffff);
            }
        }
        crate::wait::notify();
        if signal == SIGKILL {
            p.killed.store(10, Ordering::Release);
            crate::wait::notify();
        }
        let action = p.actions.lock()[signal - 1];
        if (action[0] == 1 || action[0] == 0 && [17, 18, 23, 28].contains(&signal))
            && thread.signals.lock().mask & (1 << (signal - 1)) == 0
        {
            continue;
        }
        queue(
            &thread,
            signal,
            if by_tid { -6 } else { 0 },
            sender.process.pid as usize,
        );
    }
    if !found {
        if denied {
            return_errno!(EPERM);
        }
        let table = process::PROCESSES.lock();
        if table.values().any(|p| {
            if pid > 0 {
                p.pid == pid as u32
            } else if !by_tid {
                p.state.lock().pgid == if pid == 0 { pgid } else { pid.unsigned_abs() }
            } else {
                false
            }
        }) {
            return Ok(0);
        }
        return_errno!(ESRCH);
    }
    Ok(0)
}

/// Applies default actions or constructs one user signal frame.
pub fn deliver(t: &Thread, context: &mut UserContext) {
    let execing = t.process.execing.load(Ordering::Acquire);
    if execing != 0 && execing != t.tid() {
        process::exit(t, 0, false);
        return;
    }
    let killed = t.process.killed.load(Ordering::Acquire);
    if killed != 0 {
        process::exit(t, killed - 1, false);
        return;
    }
    loop {
        let next = {
            let mut signals = t.signals.lock();
            let pos = signals.queue.iter().position(|v| {
                signals.mask & (1 << (v.0 - 1)) == 0
                    && (!t.process.stopped.load(Ordering::Acquire)
                        || [SIGKILL, SIGCONT, SIGSTOP].contains(&v.0))
            });
            pos.and_then(|pos| signals.queue.remove(pos))
        };
        let Some((signal, code, value)) = next else {
            return;
        };
        let action = t.process.actions.lock()[signal - 1];
        if signal == SIGSTOP || action[0] == 0 && (20..=22).contains(&signal) {
            if !t.process.stopped.swap(true, Ordering::AcqRel) {
                t.process.state.lock().event = Some(((signal as i32) << 8) | 127);
                crate::wait::notify();
            }
            return;
        }
        if action[0] == 1 || action[0] == 0 && [17, 18, 23, 28].contains(&signal) {
            continue;
        }
        if action[0] == 0 {
            process::exit(t, signal as i32, true);
            return;
        }
        if action[1] & SA_RESETHAND != 0 {
            t.process.actions.lock()[signal - 1] = [0; 4];
        }
        if frame(t, context, signal, code, value, action).is_err() {
            process::exit(t, 11, true);
        }
        return;
    }
}

/// Saves registers, mask, alternate-stack state and FPU state on the user stack.
fn frame(
    t: &Thread,
    c: &mut UserContext,
    signal: usize,
    code: i32,
    value: usize,
    action: [usize; 4],
) -> Result<()> {
    let vm = t.vm();
    let (mask, alt) = {
        let mut signals = t.signals.lock();
        let mask = signals.restore_mask.take().unwrap_or(signals.mask);
        signals.mask |= action[3] as u64;
        if action[1] & SA_NODEFER == 0 {
            signals.mask |= 1 << (signal - 1);
        }
        signals.mask &= !UNMASKABLE;
        let alt = signals.alt;
        if alt[1] & SS_AUTODISARM != 0 {
            signals.alt = [0, 2, 0];
        }
        (mask, alt)
    };
    let mut sp = c.rsp().checked_sub(128).ok_or(Error(Errno::EFAULT))?;
    if action[1] & SA_ONSTACK != 0
        && alt[2] != 0
        && alt[1] & SS_DISABLE == 0
        && !(alt[0]..alt[0].saturating_add(alt[2])).contains(&sp)
    {
        sp = alt[0].checked_add(alt[2]).ok_or(Error(Errno::EFAULT))?;
    }
    let fpu = {
        let guard = ostd::irq::disable_local();
        process::save(&guard);
        t.arch.disable_irq().lock().fpu.clone()
    };
    sp = sp
        .checked_sub(fpu.as_bytes().len())
        .ok_or(Error(Errno::EFAULT))?
        & !63;
    vm.write(sp, fpu.as_bytes())?;
    let fp = sp;
    sp = sp.checked_sub(128).ok_or(Error(Errno::EFAULT))?;
    let info = sp;
    let mut siginfo = [0u8; 128];
    siginfo[..4].copy_from_slice(&(signal as u32).to_ne_bytes());
    siginfo[8..12].copy_from_slice(&code.to_ne_bytes());
    let offset = if code == -2 { 24 } else { 16 };
    siginfo[offset..offset + 8].copy_from_slice(&value.to_ne_bytes());
    vm.write(info, &siginfo)?;
    let mut uc = [0usize; 38];
    uc[2..5].copy_from_slice(&alt);
    uc[5..23].copy_from_slice(&[
        c.r8(),
        c.r9(),
        c.r10(),
        c.r11(),
        c.r12(),
        c.r13(),
        c.r14(),
        c.r15(),
        c.rdi(),
        c.rsi(),
        c.rbp(),
        c.rbx(),
        c.rdx(),
        c.rax(),
        c.rcx(),
        c.rsp(),
        c.rip(),
        c.rflags(),
    ]);
    uc[23] = 0x2b000000000033;
    uc[28] = fp;
    uc[37] = mask as usize;
    sp = sp
        .checked_sub(uc.len() * 8 + 8)
        .ok_or(Error(Errno::EFAULT))?
        & !15;
    sp -= 8;
    vm.store(sp, &action[2])?;
    vm.store(sp + 8, &uc)?;
    {
        let _guard = ostd::irq::disable_local();
        let mut arch = t.arch.disable_irq().lock();
        arch.fpu = ostd::arch::cpu::context::FpuContext::new();
        arch.fpu.load();
    }
    c.set_rflags(c.rflags() & !((1 << 10) | (1 << 8)));
    c.set_rsp(sp);
    c.set_rip(action[0]);
    c.set_rdi(signal);
    c.set_rsi(info);
    c.set_rdx(sp + 8);
    c.set_rax(0);
    Ok(())
}

/// Restores the interrupted user context from its signal frame.
pub fn sigreturn(t: &Thread, c: &mut UserContext) -> Result<usize> {
    let uc: [usize; 38] = t.vm().load(c.rsp())?;
    let r = &uc[5..];
    *c.general_regs_mut() = GeneralRegs {
        r8: r[0],
        r9: r[1],
        r10: r[2],
        r11: r[3],
        r12: r[4],
        r13: r[5],
        r14: r[6],
        r15: r[7],
        rdi: r[8],
        rsi: r[9],
        rbp: r[10],
        rbx: r[11],
        rdx: r[12],
        rax: r[13],
        rcx: r[14],
        rsp: r[15],
        rip: r[16],
    };
    c.set_rflags(r[17]);
    {
        let mut signals = t.signals.lock();
        signals.mask = uc[37] as u64 & !UNMASKABLE;
        signals.alt.copy_from_slice(&uc[2..5]);
    }
    if uc[28] != 0 {
        // Restore only the legacy x87/SSE area from the user image, never a whole XSAVE image:
        // a corrupt XSAVE header or MXCSR would fault XRSTOR in kernel mode. The extended state
        // keeps its current value, and the reserved MXCSR bits are cleared.
        let mut legacy = [0u8; 512];
        t.vm().read(uc[28], &mut legacy)?;
        let mxcsr = u32::from_ne_bytes(legacy[24..28].try_into().unwrap()) & 0xffff;
        legacy[24..28].copy_from_slice(&mxcsr.to_ne_bytes());
        let _guard = ostd::irq::disable_local();
        let mut arch = t.arch.disable_irq().lock();
        *arch.fpu.fxsave_area_mut() = ostd::arch::cpu::context::FxSaveArea::from_bytes(&legacy);
        arch.fpu.load();
    }
    Ok(c.rax())
}

pub fn call(t: &Thread, c: &mut UserContext, n: usize, a: [usize; 6]) -> Result<usize> {
    let vm = t.vm();
    match n {
        13 => {
            if a[0] == 0 || a[0] > 64 || a[3] != 8 {
                return_errno!(EINVAL);
            }
            let action: Option<[usize; 4]> = if a[1] != 0 {
                Some(vm.load(a[1])?)
            } else {
                None
            };
            if action.is_some() && [SIGKILL, SIGSTOP].contains(&a[0]) {
                return_errno!(EINVAL);
            }
            let old = {
                let mut actions = t.process.actions.lock();
                let old = actions[a[0] - 1];
                if let Some(action) = action {
                    actions[a[0] - 1] = action;
                }
                old
            };
            if a[2] != 0 {
                vm.store(a[2], &old)?;
            }
            if action.is_some_and(|action| action[0] == 1) {
                let threads: Vec<_> = process::THREADS
                    .lock()
                    .values()
                    .filter(|thread| thread.process.pid == t.process.pid)
                    .cloned()
                    .collect();
                for thread in threads {
                    thread.signals.lock().queue.retain(|v| v.0 != a[0]);
                }
            }
        }
        14 => {
            if a[3] != 8 {
                return_errno!(EINVAL);
            }
            let mask: Option<u64> = if a[1] != 0 {
                Some(vm.load(a[1])?)
            } else {
                None
            };
            let old = {
                let mut signals = t.signals.lock();
                let old = signals.mask;
                if let Some(mask) = mask {
                    signals.mask = match a[0] {
                        0 => old | mask,
                        1 => old & !mask,
                        2 => mask,
                        _ => {
                            return_errno!(EINVAL);
                        }
                    } & !UNMASKABLE;
                }
                old
            };
            if a[2] != 0 {
                vm.store(a[2], &old)?;
            }
        }
        15 => return sigreturn(t, c),
        62 | 200 => return send(t, a[0] as i32, a[1], n == 200),
        234 => {
            if a[0] as i32 <= 0 || a[1] as i32 <= 0 {
                return_errno!(EINVAL);
            }
            let target = process::THREADS.lock().get(&(a[1] as u32)).cloned();
            let pid = target
                .as_ref()
                .map(|target| target.process.pid)
                .or_else(|| process::PROCESSES.lock().get(&(a[1] as u32)).map(|p| p.pid))
                .ok_or(Error(Errno::ESRCH))?;
            if pid != a[0] as u32 {
                return_errno!(ESRCH);
            }
            return send(t, a[1] as i32, a[2], true);
        }
        128 => {
            if a[3] != 8 {
                return_errno!(EINVAL);
            }
            let mask: u64 = vm.load(a[0])?;
            let deadline = if a[2] == 0 {
                None
            } else {
                Some(crate::time::now().saturating_add(crate::time::duration(t, a[2])?))
            };
            let wait = crate::wait::Registration::new(deadline);
            loop {
                let next = {
                    let mut signals = t.signals.lock();
                    let pos = signals
                        .queue
                        .iter()
                        .position(|v| mask & (1 << (v.0 - 1)) != 0);
                    pos.and_then(|pos| signals.queue.remove(pos))
                };
                if let Some((signal, code, value)) = next {
                    if a[1] != 0 {
                        let mut bytes = [0u8; 128];
                        bytes[..4].copy_from_slice(&(signal as u32).to_ne_bytes());
                        bytes[8..12].copy_from_slice(&code.to_ne_bytes());
                        bytes[16..24].copy_from_slice(&value.to_ne_bytes());
                        vm.write(a[1], &bytes)?;
                    }
                    return Ok(signal);
                }
                if deadline.is_some_and(|end| crate::time::now() >= end) {
                    return_errno!(EAGAIN);
                }
                if pending(t) {
                    return_errno!(EINTR);
                }
                wait.wait();
            }
        }
        127 => {
            if a[1] > 8 {
                return_errno!(EINVAL);
            }
            let mask = t
                .signals
                .lock()
                .queue
                .iter()
                .fold(0u64, |mask, v| mask | (1 << (v.0 - 1)));
            vm.write(a[0], &mask.to_ne_bytes()[..a[1]])?;
        }
        34 | 130 => {
            if n == 130 {
                if a[1] != 8 {
                    return_errno!(EINVAL);
                }
                let mask: u64 = vm.load(a[0])?;
                let mut signals = t.signals.lock();
                signals.restore_mask = Some(signals.mask);
                signals.mask = mask & !UNMASKABLE;
            }
            let wait = crate::wait::Registration::new(None);
            while !pending(t) {
                wait.wait();
            }
            return_errno!(EINTR);
        }
        131 => {
            let old = t.signals.lock().alt;
            let onstack = old[1] & SS_AUTODISARM == 0
                && (old[0]..old[0].saturating_add(old[2])).contains(&c.rsp());
            if a[1] != 0 {
                let mut old = old;
                old[1] = if old[2] == 0 {
                    SS_DISABLE
                } else {
                    usize::from(onstack) | (old[1] & SS_AUTODISARM)
                };
                vm.store(a[1], &old)?;
            }
            if a[0] != 0 {
                if onstack {
                    return_errno!(EPERM);
                }
                let mut alt: [usize; 3] = vm.load(a[0])?;
                alt[1] &= u32::MAX as usize;
                if alt[1] & !(SS_AUTODISARM | SS_DISABLE | 1) != 0 {
                    return_errno!(EINVAL);
                }
                if alt[1] & SS_DISABLE == 0 && alt[2] < 2048 {
                    return_errno!(ENOMEM);
                }
                t.signals.lock().alt = if alt[1] & SS_DISABLE != 0 {
                    [0, alt[1], 0]
                } else {
                    alt
                };
            }
        }
        _ => {
            return_errno!(ENOSYS);
        }
    }
    Ok(0)
}
