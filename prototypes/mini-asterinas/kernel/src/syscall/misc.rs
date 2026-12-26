// SPDX-License-Identifier: MPL-2.0
//! Process identity, credentials, resource limits and small compatibility calls.
use core::sync::atomic::Ordering;

use crate::{
    prelude::*,
    process::{self, Thread},
};

pub fn call(t: &Thread, n: usize, a: [usize; 6]) -> Result<usize> {
    let vm = t.vm();
    match n {
        115 | 116 => {
            if n == 116 {
                if t.process.state.lock().uid[1] != 0 {
                    return_errno!(EPERM);
                }
                if a[0] > 65536 {
                    return_errno!(EINVAL);
                }
                let mut groups = Vec::new();
                for i in 0..a[0] {
                    groups.push(vm.load::<u32>(a[1] + i * 4)?);
                }
                *t.process.groups.lock() = groups;
                return Ok(0);
            }
            let groups = t.process.groups.lock();
            if a[0] != 0 {
                if a[0] < groups.len() {
                    return_errno!(EINVAL);
                }
                for (i, group) in groups.iter().enumerate() {
                    vm.store(a[1] + i * 4, group)?;
                }
            }
            Ok(groups.len())
        }
        102 | 104 | 107 | 108 => {
            let state = t.process.state.lock();
            Ok(match n {
                102 => state.uid[0],
                104 => state.gid[0],
                107 => state.uid[1],
                _ => state.gid[1],
            } as usize)
        }
        105 | 106 | 113 | 114 | 117 | 119 => {
            let mut state = t.process.state.lock();
            let root = state.uid[1] == 0;
            let ids = if [106, 114, 119].contains(&n) {
                &mut state.gid
            } else {
                &mut state.uid
            };
            let old = *ids;
            let requested = match n {
                105 | 106 => {
                    if root {
                        [a[0]; 3]
                    } else {
                        [usize::MAX, a[0], usize::MAX]
                    }
                }
                113 | 114 => [a[0], a[1], usize::MAX],
                _ => [a[0], a[1], a[2]],
            };
            for id in requested {
                if id as u32 != u32::MAX && !root && !old.contains(&(id as u32)) {
                    return_errno!(EPERM);
                }
            }
            for (id, request) in ids.iter_mut().zip(requested) {
                if request as u32 != u32::MAX {
                    *id = request as u32;
                }
            }
            if [113, 114].contains(&n)
                && (a[0] as u32 != u32::MAX || a[1] as u32 != u32::MAX && a[1] as u32 != old[0])
            {
                ids[2] = ids[1];
            }
            Ok(0)
        }
        118 | 120 => {
            let ids = {
                let state = t.process.state.lock();
                if n == 118 { state.uid } else { state.gid }
            };
            vm.store(a[0], &ids[0])?;
            vm.store(a[1], &ids[1])?;
            vm.store(a[2], &ids[2])?;
            Ok(0)
        }
        109 | 121 | 124 => {
            if n == 109 && (a[0] as i32) < 0 {
                return_errno!(EINVAL);
            }
            let pid = if a[0] == 0 {
                t.process.pid
            } else {
                a[0] as u32
            };
            let process = process::PROCESSES
                .lock()
                .get(&pid)
                .cloned()
                .ok_or(Error(Errno::ESRCH))?;
            if n == 109 {
                let pgid = if a[1] == 0 { pid } else { a[1] as u32 };
                if (a[1] as i32) < 0 {
                    return_errno!(EINVAL);
                }
                let sid = t.process.state.lock().sid;
                if pid != t.process.pid && process.parent.load(Ordering::Relaxed) != t.process.pid {
                    return_errno!(ESRCH);
                }
                if pgid != pid
                    && !process::PROCESSES.lock().values().any(|p| {
                        let s = p.state.lock();
                        s.pgid == pgid && s.sid == sid
                    })
                {
                    return_errno!(EPERM);
                }
                let mut state = process.state.lock();
                if state.sid != sid || state.sid == pid {
                    return_errno!(EPERM);
                }
                state.pgid = pgid;
                Ok(0)
            } else {
                let state = process.state.lock();
                Ok(if n == 121 { state.pgid } else { state.sid } as usize)
            }
        }
        111 => Ok(t.process.state.lock().pgid as usize),
        112 => {
            if process::PROCESSES
                .lock()
                .values()
                .any(|p| p.state.lock().pgid == t.process.pid)
            {
                return_errno!(EPERM);
            }
            let mut state = t.process.state.lock();
            state.sid = t.process.pid;
            state.pgid = t.process.pid;
            Ok(t.process.pid as usize)
        }
        97 | 160 | 302 => {
            let (resource, new, old) = if n == 302 {
                if a[0] != 0 && a[0] != t.process.pid as usize {
                    return_errno!(ESRCH);
                }
                (a[1], a[2], a[3])
            } else if n == 97 {
                (a[0], 0, a[1])
            } else {
                (a[0], a[1], 0)
            };
            if resource >= 16 {
                return_errno!(EINVAL);
            }
            let mut state = t.process.limits.lock();
            if old != 0 {
                vm.store(old, &state[resource])?;
            }
            if new != 0 {
                let value: [u64; 2] = vm.load(new)?;
                if value[0] > value[1] {
                    return_errno!(EINVAL);
                }
                if value[1] > state[resource][1] && t.process.state.lock().uid[1] != 0 {
                    return_errno!(EPERM);
                }
                if resource == RLIMIT_NOFILE && value[1] > 1_048_576 {
                    return_errno!(EPERM);
                }
                state[resource] = value;
            }
            Ok(0)
        }
        99 => {
            let mut data = [0u64; 14];
            data[0] = crate::time::now() / 1_000_000_000;
            let (total, free) = crate::fs::proc::memory();
            data[4] = total as u64;
            data[5] = free as u64;
            data[10] = process::PROCESSES.lock().len() as u64;
            data[13] = 1;
            vm.store(a[0], &data)?;
            Ok(0)
        }
        135 => {
            let mut state = t.process.state.lock();
            let old = state.personality;
            if a[0] as u32 != u32::MAX {
                state.personality = a[0] as u32;
            }
            Ok(old as usize)
        }
        157 => match a[0] {
            36 => {
                t.process.subreaper.store(a[1] != 0, Ordering::Release);
                Ok(0)
            }
            37 => {
                vm.store(
                    a[1],
                    &u32::from(t.process.subreaper.load(Ordering::Acquire)),
                )?;
                Ok(0)
            }
            15 => {
                let mut name = [0u8; 16];
                for i in 0..15 {
                    let byte = vm.load(a[1] + i)?;
                    name[i] = byte;
                    if byte == 0 {
                        break;
                    }
                }
                *t.name.lock() = name;
                Ok(0)
            }
            16 => {
                vm.store(a[1], &*t.name.lock())?;
                Ok(0)
            }
            1 => {
                if a[1] > 64 {
                    return_errno!(EINVAL);
                }
                t.pdeath.store(a[1] as u32, Ordering::Relaxed);
                Ok(0)
            }
            2 => {
                vm.store(a[1], &t.pdeath.load(Ordering::Relaxed))?;
                Ok(0)
            }
            _ => {
                return_errno!(EINVAL);
            }
        },
        309 => {
            if a[0] != 0 {
                vm.store(a[0], &0u32)?;
            }
            if a[1] != 0 {
                vm.store(a[1], &0u32)?;
            }
            Ok(0)
        }
        _ => {
            return_errno!(ENOSYS);
        }
    }
}
