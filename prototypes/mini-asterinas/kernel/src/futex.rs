// SPDX-License-Identifier: MPL-2.0
//! Futex queues. The queue mutex covers comparison and insertion against wake.
use core::sync::atomic::{AtomicBool, Ordering};

use crate::{prelude::*, process::Thread};

type Key = (usize, usize);

/// One futex wait key, selection mask and completion flag.
struct Entry {
    key: Key,
    bits: u32,
    woken: Arc<AtomicBool>,
}

static WAITERS: Mutex<Vec<Entry>> = Mutex::new(Vec::new());

pub fn wake(t: &Thread, addr: usize, count: usize, private: bool, bits: u32) -> Result<usize> {
    let key = t.vm().futex_key(addr, private)?;
    let mut waiters = WAITERS.lock();
    let mut done = 0;
    waiters.retain(|entry| {
        if entry.key == key && entry.bits & bits != 0 && done < count {
            entry.woken.store(true, Ordering::Release);
            crate::wait::notify();
            done += 1;
            false
        } else {
            true
        }
    });
    Ok(done)
}

pub fn call(t: &Thread, a: [usize; 6]) -> Result<usize> {
    let [uaddr, op, val, timeout_or_val2, uaddr2, val3] = a;
    let operation = op & 127;
    let private = op & FUTEX_PRIVATE_FLAG != 0;
    let bits = if operation == FUTEX_WAIT_BITSET || operation == FUTEX_WAKE_BITSET {
        val3 as u32
    } else {
        u32::MAX
    };
    if bits == 0 {
        return_errno!(EINVAL);
    }
    let vm = t.vm();
    let key = vm.futex_key(uaddr, private)?;
    match operation {
        FUTEX_WAIT | FUTEX_WAIT_BITSET => {
            let deadline = if timeout_or_val2 != 0 {
                let duration = crate::time::duration(t, timeout_or_val2)?;
                Some(if operation == FUTEX_WAIT {
                    crate::time::now().saturating_add(duration)
                } else {
                    duration.saturating_sub(if op & FUTEX_CLOCK_REALTIME != 0 {
                        1_800_000_000_000_000_000
                    } else {
                        0
                    })
                })
            } else {
                None
            };
            let wait = crate::wait::Registration::new(deadline);
            let woken = Arc::new(AtomicBool::new(false));
            {
                let mut waiters = WAITERS.lock();
                if vm.atomic_word(uaddr, None)? != val as u32 {
                    return_errno!(EAGAIN);
                }
                waiters.push(Entry {
                    key,
                    bits,
                    woken: woken.clone(),
                });
            }
            let result = loop {
                if woken.load(Ordering::Acquire) {
                    break Ok(0);
                }
                if deadline.is_some_and(|end| crate::time::now() >= end) {
                    break Err(Error(Errno::ETIMEDOUT));
                }
                if crate::signal::pending(t) {
                    break Err(Error(Errno::EINTR));
                }
                wait.wait(t);
            };
            WAITERS
                .lock()
                .retain(|entry| !Arc::ptr_eq(&entry.woken, &woken));
            if woken.load(Ordering::Acquire) {
                Ok(0)
            } else {
                result
            }
        }
        FUTEX_WAKE | FUTEX_WAKE_BITSET => wake(t, uaddr, val, private, bits),
        FUTEX_REQUEUE | FUTEX_CMP_REQUEUE => {
            if (val as i32) < 0 || (timeout_or_val2 as i32) < 0 {
                return_errno!(EINVAL);
            }
            let second = vm.futex_key(uaddr2, private)?;
            let mut waiters = WAITERS.lock();
            if operation == FUTEX_CMP_REQUEUE && vm.atomic_word(uaddr, None)? != val3 as u32 {
                return_errno!(EAGAIN);
            }
            let mut done = 0;
            let mut moved = 0;
            waiters.retain_mut(|entry| {
                if entry.key != key {
                    return true;
                }
                if done < val {
                    entry.woken.store(true, Ordering::Release);
                    crate::wait::notify();
                    done += 1;
                    return false;
                }
                if moved < timeout_or_val2 {
                    entry.key = second;
                    moved += 1;
                }
                true
            });
            Ok(done + moved)
        }
        _ => {
            return_errno!(ENOSYS);
        }
    }
}

/// Recovers robust mutex owners and clears the exiting thread TID word.
pub fn cleanup(t: &Thread) {
    let vm = t.vm();
    let head = t.robust.load(Ordering::Relaxed);
    if head != 0
        && let Ok(list) = vm.load::<[usize; 3]>(head)
    {
        let mut item = list[0];
        for _ in 0..2048 {
            if item == 0 || item == head {
                break;
            }
            let addr = item.wrapping_add(list[1]);
            loop {
                let Ok(value) = vm.atomic_word(addr, None) else {
                    break;
                };
                if value & FUTEX_TID_MASK != t.tid() {
                    break;
                }
                match vm.atomic_word(
                    addr,
                    Some((value, (value & FUTEX_WAITERS) | FUTEX_OWNER_DIED)),
                ) {
                    Ok(old) if old != value => continue,
                    Ok(_) => {
                        let _ = wake(t, addr, 1, false, u32::MAX);
                    }
                    Err(_) => {}
                }
                break;
            }
            match vm.load(item) {
                Ok(next) => item = next,
                Err(_) => break,
            }
        }
    }
    let addr = t.clear_tid.load(Ordering::Relaxed);
    if addr != 0 {
        let _ = vm.store(addr, &0u32);
        let _ = wake(t, addr, usize::MAX, true, u32::MAX);
        let _ = wake(t, addr, usize::MAX, false, u32::MAX);
    }
}
