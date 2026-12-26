// SPDX-License-Identifier: MPL-2.0
//! Linux x86-64 syscall entry and dispatch.
mod files;

mod misc;

use core::sync::atomic::Ordering;

use ostd::arch::cpu::context::{FsBase, GsBase, UserContext};

use crate::{
    fs::{self, file::File},
    prelude::*,
    process::{self, Thread},
};

/// Translates the syscall ABI, including signal interruption and restart.
pub fn dispatch(thread: &Thread, context: &mut UserContext) -> bool {
    let number = context.rax();
    let args = [
        context.rdi(),
        context.rsi(),
        context.rdx(),
        context.r10(),
        context.r8(),
        context.r9(),
    ];
    if number == 60 || number == 231 {
        process::exit(thread, ((args[0] & 255) << 8) as i32, number == 231);
        return true;
    }
    let result = call(thread, context, number, args);
    if matches!(result, Err(Error(Errno::EINTR)))
        && ![35, 230, 34, 128, 130, 7, 271].contains(&number)
        && (number != 202 || args[3] == 0)
    {
        let signal = {
            let signals = thread.signals.lock();
            signals
                .queue
                .iter()
                .find(|v| signals.mask & (1 << (v.0 - 1)) == 0)
                .map(|v| v.0)
        };
        if signal.map_or(false, |sig| {
            if sig == 0 || sig > 64 {
                return false;
            }
            thread.process.actions.lock()[sig - 1][1] & SA_RESTART != 0
        }) {
            context.set_rip(context.rip() - 2);
            return false;
        }
    }
    if matches!(result, Err(Error(Errno::EPIPE))) {
        crate::signal::queue(thread, 13, 0, 0);
    }
    context.set_rax(match result {
        Ok(value) => value,
        Err(error) => (-(error.0 as isize)) as usize,
    });
    false
}

fn strings(thread: &Thread, ptr: usize) -> Result<Vec<String>> {
    let vm = thread.vm();
    let mut result = Vec::new();
    if ptr == 0 {
        return Ok(result);
    }
    let mut total = 0;
    for i in 0..4096 {
        let address: usize = vm.load(ptr + i * 8)?;
        if address == 0 {
            return Ok(result);
        }
        let text = vm.string(address)?;
        // Many pointers may name one string, so bound the copies while they are made.
        total += text.len();
        if total > 2 * 1024 * 1024 {
            return_errno!(E2BIG);
        }
        result.push(text);
    }
    return_errno!(E2BIG);
}

fn call(t: &Thread, c: &mut UserContext, n: usize, a: [usize; 6]) -> Result<usize> {
    let vm = t.vm();
    match n {
        4
        | 5
        | 6
        | 32
        | 33
        | 133
        | 259
        | 137
        | 138
        | 162
        | 306
        | 74..=78
        | 81..=95
        | 217
        | 258
        | 260..=269
        | 280
        | 292
        | 316
        | 332
        | 439 => files::call(t, n, a),
        35..=38 | 96 | 98 | 100 | 201 | 222..=226 | 228 | 229 | 230 => crate::time::call(t, n, a),
        0 | 1 | 17 | 18 => {
            let file = t.files().lock().get(a[0])?;
            let mut buffer = vec![0; a[2].min(1024 * 1024)];
            if (n == 17 || n == 18) && (a[3] as isize) < 0 {
                return_errno!(EINVAL);
            }
            let offset = (n == 17 || n == 18).then_some(a[3]);
            if n == 1 || n == 18 {
                vm.read(a[1], &mut buffer)?;
                file.write(&buffer, offset)
            } else {
                vm.validate(a[1], buffer.len(), 2)?;
                let count = file.read(&mut buffer, offset)?;
                vm.write(a[1], buffer.get(..count).ok_or(Error(Errno::EIO))?)?;
                Ok(count)
            }
        }
        319 => {
            let name = vm.string(a[0])?;
            if name.len() > 249 || a[1] & !1 != 0 {
                return_errno!(EINVAL);
            }
            let node = fs::Node::new(S_IFREG | 0o777);
            node.inner.lock().links = 0;
            let file = Arc::new(File {
                node,
                path: alloc::format!("/memfd:{name} (deleted)"),
                state: Mutex::new(fs::file::FileState {
                    directory: None,
                    offset: 0,
                    flags: 2,
                }),
                endpoint: None,
            });
            t.files().lock().insert(file, a[1] & 1 != 0, 0)
        }
        2 | 257 => {
            let (dirfd, path, flags, mode) = if n == 2 {
                (-100isize as usize, a[0], a[1], a[2])
            } else {
                (a[0], a[1], a[2], a[3])
            };
            let path = vm.string(path)?;
            let cwd = if path.starts_with('/') || dirfd as i32 == -100 {
                t.process.fs.lock().cwd.clone()
            } else {
                t.files().lock().get(dirfd)?.path.clone()
            };
            let mode = mode as u32 & !t.process.fs.lock().umask;
            let file = File::open(&cwd, &path, flags, mode)?;
            t.files().lock().insert(file, flags & O_CLOEXEC != 0, 0)
        }
        3 => {
            let fd = t
                .files()
                .lock()
                .entries
                .remove(&a[0])
                .ok_or(Error(Errno::EBADF))?;
            fs::locks::close(t.process.pid, Some(fd.file.node.ino));
            Ok(0)
        }
        73 => {
            let file = t.files().lock().get(a[0])?;
            fs::locks::call(t, &file, a[1], 0, true)
        }
        8 => {
            let file = t.files().lock().get(a[0])?;
            if file.endpoint.is_some() {
                return_errno!(ESPIPE);
            }
            let mut state = file.state.lock();
            if state.flags & O_PATH != 0 {
                return_errno!(EBADF);
            }
            let base = match a[2] {
                0 => 0,
                1 => state.offset,
                2 => file.node.inner.lock().size,
                _ => {
                    return_errno!(EINVAL);
                }
            };
            let offset = (base as i64)
                .checked_add(a[1] as i64)
                .filter(|v| *v >= 0)
                .ok_or(Error(Errno::EINVAL))? as usize;
            state.offset = offset;
            Ok(offset)
        }
        9 => {
            if a[1] == 0 || a[5] % crate::vm::PAGE != 0 || a[3] & 3 == 0 {
                return_errno!(EINVAL);
            }
            if a[3] & 3 == 3 {
                if a[3] & 0x20 != 0 {
                    return_errno!(EINVAL);
                }
                if a[3] & 0x180000 != 0 {
                    return_errno!(EOPNOTSUPP);
                }
            }
            let mut may_write = true;
            let file = if a[3] & 0x20 == 0 {
                let file = t.files().lock().get(a[4])?;
                let flags = file.state.lock().flags;
                if flags & O_PATH != 0 {
                    return_errno!(EBADF);
                }
                if flags & 3 == 1 || a[3] & 1 != 0 && a[2] & 2 != 0 && flags & 3 == 0 {
                    return_errno!(EACCES);
                }
                if file.node.inner.lock().mode & S_IFMT != S_IFREG {
                    return_errno!(ENODEV);
                }
                may_write = a[3] & 1 == 0 || flags & 3 != 0;
                Some(file.node.clone())
            } else {
                None
            };
            vm.map(a[0], a[1], (a[2] & 7) as u8, a[3], file, a[5], may_write)
        }
        10 => {
            vm.protect(a[0], a[1], a[2] as u8)?;
            Ok(0)
        }
        11 => {
            vm.unmap(a[0], a[1])?;
            Ok(0)
        }
        12 => Ok(vm.resize_brk(a[0])),
        13..=15 | 34 | 62 | 127 | 128 | 130 | 131 | 200 | 234 => crate::signal::call(t, c, n, a),
        202 => crate::futex::call(t, a),
        273 => {
            if a[1] != 24 {
                return_errno!(EINVAL);
            }
            t.robust.store(a[0], Ordering::Relaxed);
            Ok(0)
        }
        271 => {
            let old = if a[3] != 0 {
                if a[4] != 8 {
                    return_errno!(EINVAL);
                }
                let mask: u64 = vm.load(a[3])?;
                let mut signals = t.signals.lock();
                let old = signals.mask;
                signals.mask = mask & !((1 << 8) | (1 << 18));
                Some(old)
            } else {
                None
            };
            let result = files::call(t, n, a);
            if let Some(old) = old {
                let mut signals = t.signals.lock();
                if matches!(result, Err(Error(Errno::EINTR))) {
                    signals.restore_mask = Some(old);
                } else {
                    signals.mask = old;
                }
            }
            result
        }
        7 | 22 | 16 | 284 | 290 | 293 => files::call(t, n, a),
        19 | 20 | 295 | 296 => {
            let file = t.files().lock().get(a[0])?;
            let flags = file.state.lock().flags;
            let positional = n == 295 || n == 296;
            if positional && file.endpoint.is_some() {
                return_errno!(ESPIPE);
            }
            let reading = n == 19 || n == 295;
            if flags & O_PATH != 0 || reading && flags & 3 == 1 || !reading && flags & 3 == 0 {
                return_errno!(EBADF);
            }
            if a[2] > 1024 {
                return_errno!(EINVAL);
            }
            let mut vectors = Vec::new();
            let mut total = 0usize;
            for i in 0..a[2] {
                let vector: [usize; 2] = vm.load(a[1] + i * 16)?;
                total = total
                    .checked_add(vector[1])
                    .filter(|len| *len <= isize::MAX as usize)
                    .ok_or(Error(Errno::EINVAL))?;
                vectors.push(vector);
            }
            let mut done = 0;
            for v in vectors {
                match call(
                    t,
                    c,
                    if positional {
                        if reading { 17 } else { 18 }
                    } else if reading {
                        0
                    } else {
                        1
                    },
                    [a[0], v[0], v[1], a[3].wrapping_add(done), 0, 0],
                ) {
                    Ok(count) => {
                        done += count;
                        if count < v[1] {
                            break;
                        }
                    }
                    Err(_) if done > 0 => break,
                    Err(e) => return Err(e),
                }
            }
            Ok(done)
        }
        21 => {
            if a[1] & !7 != 0 {
                return_errno!(EINVAL);
            }
            let node = fs::lookup(&t.cwd(), &vm.string(a[0])?, true)?.1;
            let (uid, gid) = {
                let state = t.process.state.lock();
                (state.uid[0], state.gid[0])
            };
            fs::permission(&node.inner.lock(), uid, gid, a[1] as u32)?;
            Ok(0)
        }
        24 => {
            ostd::task::Task::yield_now();
            Ok(0)
        }
        25 => vm.remap(a[0], a[1], a[2], a[3], a[4]),
        26 | 28 => {
            if n == 26 && (a[2] & !7 != 0 || a[2] & 5 == 5)
                || n == 28 && ![0, 1, 2, 3, 4, 8, 9, 14, 15, 16, 17].contains(&a[2])
            {
                return_errno!(EINVAL);
            }
            if n == 26
                && crate::vm::round(a[1])
                    .ok()
                    .and_then(|len| a[0].checked_add(len))
                    .is_none_or(|end| end > crate::vm::TOP)
            {
                return_errno!(ENOMEM);
            }
            vm.advise(a[0], a[1], n == 28 && a[2] == 4)?;
            Ok(0)
        }
        39 => Ok(t.process.pid as usize),
        186 => Ok(t.tid() as usize),
        56 => process::clone_task(t, c, a[0], a[1], a[2], a[3], a[4]),
        57 | 58 => process::clone_task(t, c, if n == 58 { 0x4111 } else { 17 }, 0, 0, 0, 0),
        435 => {
            if a[1] < 64 {
                return_errno!(EINVAL);
            }
            let mut args = [0usize; 11];
            for (i, value) in args.iter_mut().enumerate().take((a[1] / 8).min(11)) {
                *value = vm.load(a[0] + i * 8)?;
            }
            if args[4] > 64 || args[0] & 255 != 0 || args[0] & 0x18000 != 0 && args[4] != 0 {
                return_errno!(EINVAL);
            }
            let stack = args[5].checked_add(args[6]).ok_or(Error(Errno::EINVAL))?;
            process::clone_task(t, c, args[0] | args[4], stack, args[3], args[2], args[7])
        }
        59 | 322 => {
            let (path, argv, envp) = if n == 59 {
                (vm.string(a[0])?, a[1], a[2])
            } else {
                if a[4] & !0x1100 != 0 {
                    return_errno!(EINVAL);
                }
                let name = vm.string(a[1])?;
                let path = if name.is_empty() && a[4] & 0x1000 != 0 {
                    t.files().lock().get(a[0])?.path.clone()
                } else {
                    files::path(t, a[0], a[1])?
                };
                if a[4] & 0x100 != 0
                    && fs::lookup("/", &path, false)?.1.inner.lock().mode & S_IFMT == S_IFLNK
                {
                    return_errno!(ELOOP);
                }
                (path, a[2], a[3])
            };
            let (space, context) =
                process::elf::load(&t.cwd(), &path, strings(t, argv)?, strings(t, envp)?)?;
            process::exec(t, space)?;
            for action in t.process.actions.lock().iter_mut() {
                if action[0] != 1 {
                    *action = [0; 4];
                }
            }
            t.signals.lock().alt = [0, 0, 0];
            *c = context;
            Ok(0)
        }
        61 => {
            let result = process::wait(t, a[0] as i32, a[1], a[2], false)?;
            if a[3] != 0 {
                vm.write(a[3], &[0u8; 144])?;
            }
            Ok(result)
        }
        247 => {
            if a[1] > i32::MAX as usize {
                return_errno!(EINVAL);
            }
            let pid = match a[0] {
                0 => -1,
                1 if a[1] != 0 => a[1] as i32,
                2 => {
                    if a[1] == 0 {
                        0
                    } else {
                        -(a[1] as i32)
                    }
                }
                _ => {
                    return_errno!(EINVAL);
                }
            };
            process::wait(t, pid, a[2], a[3], true)?;
            if a[4] != 0 {
                vm.write(a[4], &[0u8; 144])?;
            }
            Ok(0)
        }
        63 => {
            let mut data = [0u8; 65 * 6];
            for (i, text) in [
                "Linux",
                "mini",
                "6.1.0",
                "MiniAsterinas",
                "x86_64",
                "localdomain",
            ]
            .iter()
            .enumerate()
            {
                let target = data
                    .get_mut(i * 65..i * 65 + text.len())
                    .ok_or(Error(Errno::EIO))?;
                let source = text.as_bytes();
                if target.len() != source.len() {
                    return_errno!(EIO);
                }
                target.copy_from_slice(source);
            }
            vm.write(a[0], &data)?;
            Ok(0)
        }
        72 => {
            let files = t.files();
            let mut table = files.lock();
            let file = table.get(a[0])?;
            if (5..=7).contains(&a[1]) {
                drop(table);
                return fs::locks::call(t, &file, a[1], a[2], false);
            }
            match a[1] {
                0 | 1030 => {
                    if a[2] >= t.process.limits.lock()[RLIMIT_NOFILE][0] as usize {
                        return_errno!(EINVAL);
                    }
                    table.insert(file, a[1] == 1030, a[2])
                }
                1 => Ok(table.entries.get(&a[0]).ok_or(Error(Errno::EBADF))?.cloexec as usize),
                2 => {
                    table
                        .entries
                        .get_mut(&a[0])
                        .ok_or(Error(Errno::EBADF))?
                        .cloexec = a[2] & 1 != 0;
                    Ok(0)
                }
                3 => Ok(file.state.lock().flags),
                4 => {
                    let mut state = file.state.lock();
                    state.flags = (state.flags & !0xc00) | (a[2] & 0xc00);
                    Ok(0)
                }
                _ => {
                    return_errno!(EINVAL);
                }
            }
        }
        79 => {
            let cwd = t.cwd();
            if t.process.fs.lock().node.inner.lock().links == 0 {
                return_errno!(ENOENT);
            }
            if a[1] <= cwd.len() {
                return_errno!(ERANGE);
            }
            vm.write(a[0], cwd.as_bytes())?;
            vm.store(a[0] + cwd.len(), &0u8)?;
            Ok(cwd.len() + 1)
        }
        80 => {
            let (path, node) = fs::lookup(&t.cwd(), &vm.string(a[0])?, true)?;
            if node.inner.lock().mode & S_IFMT != S_IFDIR {
                return_errno!(ENOTDIR);
            }
            let ids = t.process.state.lock().clone();
            fs::permission(&node.inner.lock(), ids.uid[1], ids.gid[1], 1)?;
            let mut fs = t.process.fs.lock();
            fs.cwd = path;
            fs.node = node;
            Ok(0)
        }
        97 | 99 | 102 | 104..=109 | 111..=116 | 117..=121 | 124 | 135 | 157 | 160 | 302 | 309 => {
            misc::call(t, n, a)
        }
        110 => Ok(t.process.parent.load(Ordering::Relaxed) as usize),
        158 => {
            if a[0] == 0x1001 || a[0] == 0x1002 {
                let address = a[1];
                if address >= crate::vm::TOP {
                    return_errno!(EPERM);
                }
                let guard = ostd::irq::disable_local();
                let mut arch = t.arch.disable_irq().lock();
                if a[0] == 0x1002 {
                    arch.fs = FsBase::new(address);
                    arch.fs.load();
                } else {
                    arch.gs = GsBase::new(address);
                    arch.gs.load(&guard);
                }
            } else {
                let value = {
                    let guard = ostd::irq::disable_local();
                    process::save(&guard);
                    let arch = t.arch.disable_irq().lock();
                    match a[0] {
                        0x1003 => arch.fs.addr(),
                        0x1004 => arch.gs.addr(),
                        _ => {
                            return_errno!(EINVAL);
                        }
                    }
                };
                vm.store(a[1], &value)?;
            }
            Ok(0)
        }
        218 => {
            t.clear_tid.store(a[0], Ordering::Relaxed);
            Ok(t.tid() as usize)
        }
        318 => {
            if a[2] & !7 != 0 {
                return_errno!(EINVAL);
            }
            let mut bytes = vec![0u8; a[1].min(1024 * 1024)];
            random(&mut bytes)?;
            vm.write(a[0], &bytes)?;
            Ok(bytes.len())
        }
        _ => {
            return_errno!(ENOSYS);
        }
    }
}

/// Obtains entropy directly from OSTD's hardware RNG, reporting unavailable entropy.
pub fn random(bytes: &mut [u8]) -> Result<()> {
    for chunk in bytes.chunks_mut(8) {
        let value = (0..32)
            .find_map(|_| ostd::arch::read_random())
            .ok_or(Error(Errno::EAGAIN))?;
        let source = value.to_ne_bytes();
        let source = source.get(..chunk.len()).ok_or(Error(Errno::EIO))?;
        if source.len() != chunk.len() {
            return_errno!(EIO);
        }
        chunk.copy_from_slice(source);
    }
    Ok(())
}
