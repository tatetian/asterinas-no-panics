// SPDX-License-Identifier: MPL-2.0
//! Signal queues and the x86-64 rt signal frame ABI.
use core::sync::atomic::Ordering;

use ostd::arch::cpu::context::{FpuContext, GeneralRegs, UserContext};

use crate::{
    prelude::*,
    process::{self, Thread},
};

const UNMASKABLE: u64 = (1 << 8) | (1 << 18);

/// Per-thread pending signals, mask and alternate-stack snapshot.
#[cfg_attr(flux, flux::refined_by())]
pub struct Signals {
    pub mask: u64,
    /// Pending signals as (number, code, value). The verifier checks that every number that
    /// enters the queue is a valid signal, 1 to 64.
    #[cfg_attr(flux, flux::field(VecDeque<(usize{n: 1 <= n && n <= 64}, i32, usize)>))]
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
        if !recipient_matches(thread, pid, pgid, by_tid) || !by_tid && seen.contains(&p.pid) {
            continue;
        }
        if !by_tid && prefer_unmasked(thread, &threads, signal) {
            continue;
        }
        let permitted = may_signal(sender, p, signal);
        if !permitted {
            denied = true;
            continue;
        }
        seen.push(p.pid);
        found = true;
        if signal == 0 {
            continue;
        }
        send_one(sender, thread, signal, by_tid);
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

/// Clears whatever in a user-supplied image makes XRSTOR or FXRSTOR fault in the kernel:
/// reserved MXCSR bits, state components that are not enabled, and the rest of the XSAVE header.
///
/// Trusted: the verifier does not model the bytes of the image. `sigreturn_fpu.c` tests it.
#[cfg_attr(flux, flux::trusted)]
#[cfg_attr(flux, flux::no_panic)]
#[cfg_attr(flux, flux::sig(fn(fpu: &mut FpuContext) ensures fpu: FpuContext[true]))]
fn sanitize_fpu(fpu: &mut FpuContext) {
    let enabled = FpuContext::new().features();
    if let (Some(features), Some(enabled)) = (fpu.features_mut(), enabled) {
        *features = *features & enabled;
    }
    // The image is at least the 512-byte legacy area and the 64-byte XSAVE header.
    let bytes = fpu.as_bytes_mut();
    bytes[26..28].fill(0);
    bytes[520..576].fill(0);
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
        let mut fpu = FpuContext::new();
        t.vm().read(uc[28], fpu.as_bytes_mut())?;
        sanitize_fpu(&mut fpu);
        let _guard = ostd::irq::disable_local();
        let mut arch = t.arch.disable_irq().lock();
        arch.fpu = fpu;
        arch.fpu.load();
    }
    Ok(c.rax())
}

pub fn call(t: &Thread, c: &mut UserContext, n: usize, a: [usize; 6]) -> Result<usize> {
    let vm = t.vm();
    match n {
        13 => {
            let [signum, act, oldact, sigsetsize, ..] = a;
            if signum == 0 || signum > 64 || sigsetsize != 8 {
                return_errno!(EINVAL);
            }
            let action: Option<[usize; 4]> = if act != 0 { Some(vm.load(act)?) } else { None };
            if action.is_some() && [SIGKILL, SIGSTOP].contains(&signum) {
                return_errno!(EINVAL);
            }
            let old = {
                let mut actions = t.process.actions.lock();
                let old = actions[signum - 1];
                if let Some(action) = action {
                    actions[signum - 1] = action;
                }
                old
            };
            if oldact != 0 {
                vm.store(oldact, &old)?;
            }
            if action.is_some_and(|action| action[0] == 1) {
                let threads: Vec<_> = process::THREADS
                    .lock()
                    .values()
                    .filter(|thread| thread.process.pid == t.process.pid)
                    .cloned()
                    .collect();
                for thread in threads {
                    thread.signals.lock().queue.retain(|v| v.0 != signum);
                }
            }
        }
        14 => {
            let [how, set, oldset, sigsetsize, ..] = a;
            if sigsetsize != 8 {
                return_errno!(EINVAL);
            }
            let mask: Option<u64> = if set != 0 { Some(vm.load(set)?) } else { None };
            let old = {
                let mut signals = t.signals.lock();
                let old = signals.mask;
                if let Some(mask) = mask {
                    signals.mask = match how {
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
            if oldset != 0 {
                vm.store(oldset, &old)?;
            }
        }
        15 => return sigreturn(t, c),
        62 | 200 => {
            let [pid_or_tid, sig, ..] = a;
            return send(t, pid_or_tid as i32, sig, n == 200);
        }
        234 => {
            let [tgid, tid, sig, ..] = a;
            if tgid as i32 <= 0 || tid as i32 <= 0 {
                return_errno!(EINVAL);
            }
            let target = process::THREADS.lock().get(&(tid as u32)).cloned();
            let pid = target
                .as_ref()
                .map(|target| target.process.pid)
                .or_else(|| process::PROCESSES.lock().get(&(tid as u32)).map(|p| p.pid))
                .ok_or(Error(Errno::ESRCH))?;
            if pid != tgid as u32 {
                return_errno!(ESRCH);
            }
            return send(t, tid as i32, sig, true);
        }
        128 => {
            let [set, info, timeout, sigsetsize, ..] = a;
            if sigsetsize != 8 {
                return_errno!(EINVAL);
            }
            let mask: u64 = vm.load(set)?;
            let deadline = if timeout == 0 {
                None
            } else {
                Some(crate::time::now().saturating_add(crate::time::duration(t, timeout)?))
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
                    if info != 0 {
                        let mut bytes = [0u8; 128];
                        bytes[..4].copy_from_slice(&(signal as u32).to_ne_bytes());
                        bytes[8..12].copy_from_slice(&code.to_ne_bytes());
                        bytes[16..24].copy_from_slice(&value.to_ne_bytes());
                        vm.write(info, &bytes)?;
                    }
                    return Ok(signal);
                }
                if deadline.is_some_and(|end| crate::time::now() >= end) {
                    return_errno!(EAGAIN);
                }
                if pending(t) {
                    return_errno!(EINTR);
                }
                wait.wait(t);
            }
        }
        127 => {
            let [set, sigsetsize, ..] = a;
            if sigsetsize > 8 {
                return_errno!(EINVAL);
            }
            let mask = t
                .signals
                .lock()
                .queue
                .iter()
                .fold(0u64, |mask, v| mask | (1 << (v.0 - 1)));
            vm.write(set, &mask.to_ne_bytes()[..sigsetsize])?;
        }
        34 | 130 => {
            let [set, sigsetsize, ..] = a;
            if n == 130 {
                if sigsetsize != 8 {
                    return_errno!(EINVAL);
                }
                let mask: u64 = vm.load(set)?;
                let mut signals = t.signals.lock();
                signals.restore_mask = Some(signals.mask);
                signals.mask = mask & !UNMASKABLE;
            }
            let wait = crate::wait::Registration::new(None);
            while !pending(t) {
                wait.wait(t);
            }
            return_errno!(EINTR);
        }
        131 => {
            let [ss, old_ss, ..] = a;
            let old = t.signals.lock().alt;
            let onstack = old[1] & SS_AUTODISARM == 0
                && (old[0]..old[0].saturating_add(old[2])).contains(&c.rsp());
            if old_ss != 0 {
                let mut old = old;
                old[1] = if old[2] == 0 {
                    SS_DISABLE
                } else {
                    usize::from(onstack) | (old[1] & SS_AUTODISARM)
                };
                vm.store(old_ss, &old)?;
            }
            if ss != 0 {
                if onstack {
                    return_errno!(EPERM);
                }
                let mut alt: [usize; 3] = vm.load(ss)?;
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

/// Checks the sender's credentials against the recipient's.
fn may_signal(sender: &Thread, p: &process::Process, signal: usize) -> bool {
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
    permitted
}

/// Performs the side effects of one signal on one recipient and queues it.
#[cfg_attr(
    flux,
    flux::sig(fn(sender: &Thread, thread: &Thread, signal: usize{1 <= signal && signal <= 64}, by_tid: bool))
)]
fn send_one(sender: &Thread, thread: &Thread, signal: usize, by_tid: bool) {
    let p = &thread.process;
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
        return;
    }
    queue(
        &thread,
        signal,
        if by_tid { -6 } else { 0 },
        sender.process.pid as usize,
    );
}

/// Tells whether a thread is selected by the PID, TID or process group of the request.
fn recipient_matches(thread: &Thread, pid: i32, pgid: u32, by_tid: bool) -> bool {
    let p = &thread.process;
    if by_tid {
        thread.tid() == pid as u32
    } else if pid > 0 {
        p.pid == pid as u32
    } else if pid == -1 {
        p.pid != 1
    } else {
        p.state.lock().pgid == if pid == 0 { pgid } else { pid.unsigned_abs() }
    }
}
/// Tells whether the signal is masked in this thread while another thread of the process takes it.
fn prefer_unmasked(thread: &Thread, threads: &[Arc<Thread>], signal: usize) -> bool {
    let p = &thread.process;
    let masked = signal != 0 && thread.signals.lock().mask & (1 << (signal - 1)) != 0;
    masked
        && threads.iter().any(|other| {
            other.process.pid == p.pid && other.signals.lock().mask & (1 << (signal - 1)) == 0
        })
}
