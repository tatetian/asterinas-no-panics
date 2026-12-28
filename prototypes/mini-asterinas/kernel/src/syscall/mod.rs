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
pub fn dispatch(thread: &Arc<Thread>, context: &mut UserContext) -> bool {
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
        if signal.is_some_and(|sig| thread.process.actions.lock()[sig - 1][1] & SA_RESTART != 0) {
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

#[cfg_attr(flux, flux::qualifiers(crate::hints::AtMost6, crate::hints::ShortText))]
fn call(t: &Arc<Thread>, c: &mut UserContext, n: usize, a: [usize; 6]) -> Result<usize> {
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
            let [fd, buf, byte_count, file_offset, ..] = a;
            let file = t.files().lock().get(fd)?;
            let mut buffer = vec![0; byte_count.min(1024 * 1024)];
            if (n == 17 || n == 18) && (file_offset as isize) < 0 {
                return_errno!(EINVAL);
            }
            let offset = (n == 17 || n == 18).then_some(file_offset);
            if n == 1 || n == 18 {
                vm.read(buf, &mut buffer)?;
                file.write(t, &buffer, offset)
            } else {
                vm.validate(buf, buffer.len(), 2)?;
                let count = file.read(t, &mut buffer, offset)?;
                vm.write(buf, &buffer[..count])?;
                Ok(count)
            }
        }
        319 => {
            let [name_ptr, flags, ..] = a;
            let name = vm.string(name_ptr)?;
            if name.len() > 249 || flags & !1 != 0 {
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
            t.files().lock().insert(t, file, flags & 1 != 0, 0)
        }
        2 | 257 => {
            let (dirfd, path, flags, mode) = if n == 2 {
                let [pathname, flags, mode, ..] = a;
                (-100isize as usize, pathname, flags, mode)
            } else {
                let [dirfd, pathname, flags, mode, ..] = a;
                (dirfd, pathname, flags, mode)
            };
            let path = vm.string(path)?;
            let cwd = if path.starts_with('/') || dirfd as i32 == -100 {
                t.process.fs.lock().cwd.clone()
            } else {
                t.files().lock().get(dirfd)?.path.clone()
            };
            let mode = mode as u32 & !t.process.fs.lock().umask;
            let file = File::open(t, &cwd, &path, flags, mode)?;
            t.files().lock().insert(t, file, flags & O_CLOEXEC != 0, 0)
        }
        3 => {
            let [fd_number, ..] = a;
            let fd = t
                .files()
                .lock()
                .entries
                .remove(&fd_number)
                .ok_or(Error(Errno::EBADF))?;
            fs::locks::close(t.process.pid, Some(fd.file.node.ino));
            Ok(0)
        }
        73 => {
            let [fd, operation, ..] = a;
            let file = t.files().lock().get(fd)?;
            fs::locks::call(t, &file, operation, 0, true)
        }
        8 => {
            let [fd, requested_offset, whence, ..] = a;
            let file = t.files().lock().get(fd)?;
            if file.endpoint.is_some() {
                return_errno!(ESPIPE);
            }
            let mut state = file.state.lock();
            if state.flags & O_PATH != 0 {
                return_errno!(EBADF);
            }
            let base = match whence {
                0 => 0,
                1 => state.offset,
                2 => file.node.inner.lock().size,
                _ => {
                    return_errno!(EINVAL);
                }
            };
            let offset = (base as i64)
                .checked_add(requested_offset as i64)
                .filter(|v| *v >= 0)
                .ok_or(Error(Errno::EINVAL))? as usize;
            state.offset = offset;
            Ok(offset)
        }
        9 => {
            let [addr, length, prot, map_flags, fd, offset] = a;
            if length == 0 || offset % crate::vm::PAGE != 0 || map_flags & 3 == 0 {
                return_errno!(EINVAL);
            }
            if map_flags & 3 == 3 {
                if map_flags & 0x20 != 0 {
                    return_errno!(EINVAL);
                }
                if map_flags & 0x180000 != 0 {
                    return_errno!(EOPNOTSUPP);
                }
            }
            let mut may_write = true;
            let file = if map_flags & 0x20 == 0 {
                let file = t.files().lock().get(fd)?;
                let flags = file.state.lock().flags;
                if flags & O_PATH != 0 {
                    return_errno!(EBADF);
                }
                if flags & 3 == 1 || map_flags & 1 != 0 && prot & 2 != 0 && flags & 3 == 0 {
                    return_errno!(EACCES);
                }
                if file.node.inner.lock().mode & S_IFMT != S_IFREG {
                    return_errno!(ENODEV);
                }
                may_write = map_flags & 1 == 0 || flags & 3 != 0;
                Some(file.node.clone())
            } else {
                None
            };
            vm.map(
                addr,
                length,
                (prot & 7) as u8,
                map_flags,
                file,
                offset,
                may_write,
            )
        }
        10 => {
            let [addr, len, prot, ..] = a;
            vm.protect(addr, len, prot as u8)?;
            Ok(0)
        }
        11 => {
            let [addr, length, ..] = a;
            vm.unmap(addr, length)?;
            Ok(0)
        }
        12 => {
            let [addr, ..] = a;
            Ok(vm.resize_brk(addr))
        }
        13..=15 | 34 | 62 | 127 | 128 | 130 | 131 | 200 | 234 => crate::signal::call(t, c, n, a),
        202 => crate::futex::call(t, a),
        273 => {
            let [head, len, ..] = a;
            if len != 24 {
                return_errno!(EINVAL);
            }
            t.robust.store(head, Ordering::Relaxed);
            Ok(0)
        }
        271 => {
            let [_, _, _, sigmask, sigsetsize, ..] = a;
            let old = if sigmask != 0 {
                if sigsetsize != 8 {
                    return_errno!(EINVAL);
                }
                let mask: u64 = vm.load(sigmask)?;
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
            let [fd, iov, iovcnt, offset, ..] = a;
            let file = t.files().lock().get(fd)?;
            let flags = file.state.lock().flags;
            let positional = n == 295 || n == 296;
            if positional && file.endpoint.is_some() {
                return_errno!(ESPIPE);
            }
            let reading = n == 19 || n == 295;
            if flags & O_PATH != 0 || reading && flags & 3 == 1 || !reading && flags & 3 == 0 {
                return_errno!(EBADF);
            }
            if iovcnt > 1024 {
                return_errno!(EINVAL);
            }
            let mut vectors = Vec::new();
            let mut total = 0usize;
            for i in 0..iovcnt {
                let vector: [usize; 2] = vm.load(iov + i * 16)?;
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
                    [fd, v[0], v[1], offset.wrapping_add(done), 0, 0],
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
            let [pathname, mode, ..] = a;
            if mode & !7 != 0 {
                return_errno!(EINVAL);
            }
            let node = fs::lookup(&t.cwd(), &vm.string(pathname)?, true)?.1;
            let (uid, gid) = {
                let state = t.process.state.lock();
                (state.uid[0], state.gid[0])
            };
            fs::permission(&node.inner.lock(), uid, gid, mode as u32)?;
            Ok(0)
        }
        24 => {
            ostd::task::Task::yield_now();
            Ok(0)
        }
        25 => {
            let [old_address, old_size, new_size, flags, new_address, ..] = a;
            vm.remap(old_address, old_size, new_size, flags, new_address)
        }
        26 | 28 => {
            let [addr, length, flags_or_advice, ..] = a;
            if n == 26 && (flags_or_advice & !7 != 0 || flags_or_advice & 5 == 5)
                || n == 28 && ![0, 1, 2, 3, 4, 8, 9, 14, 15, 16, 17].contains(&flags_or_advice)
            {
                return_errno!(EINVAL);
            }
            if n == 26
                && crate::vm::round(length)
                    .ok()
                    .and_then(|len| addr.checked_add(len))
                    .is_none_or(|end| end > crate::vm::TOP)
            {
                return_errno!(ENOMEM);
            }
            vm.advise(addr, length, n == 28 && flags_or_advice == 4)?;
            Ok(0)
        }
        39 => Ok(t.process.pid as usize),
        186 => Ok(t.tid() as usize),
        56 => {
            let [flags, stack, parent_tid, child_tid, tls, ..] = a;
            process::clone_task(t, c, flags, stack, parent_tid, child_tid, tls)
        }
        57 | 58 => process::clone_task(t, c, if n == 58 { 0x4111 } else { 17 }, 0, 0, 0, 0),
        435 => {
            let [cl_args, size, ..] = a;
            if size < 64 {
                return_errno!(EINVAL);
            }
            let mut args = [0usize; 11];
            for (i, value) in args.iter_mut().enumerate().take((size / 8).min(11)) {
                *value = vm.load(cl_args + i * 8)?;
            }
            if args[4] > 64 || args[0] & 255 != 0 || args[0] & 0x18000 != 0 && args[4] != 0 {
                return_errno!(EINVAL);
            }
            let stack = args[5].checked_add(args[6]).ok_or(Error(Errno::EINVAL))?;
            process::clone_task(t, c, args[0] | args[4], stack, args[3], args[2], args[7])
        }
        59 | 322 => {
            let (path, argv, envp) = if n == 59 {
                let [pathname, argv, envp, ..] = a;
                (vm.string(pathname)?, argv, envp)
            } else {
                let [dirfd, pathname, argv, envp, flags, ..] = a;
                if flags & !0x1100 != 0 {
                    return_errno!(EINVAL);
                }
                let name = vm.string(pathname)?;
                let path = if name.is_empty() && flags & 0x1000 != 0 {
                    t.files().lock().get(dirfd)?.path.clone()
                } else {
                    files::path(t, dirfd, pathname)?
                };
                if flags & 0x100 != 0
                    && fs::lookup("/", &path, false)?.1.inner.lock().mode & S_IFMT == S_IFLNK
                {
                    return_errno!(ELOOP);
                }
                (path, argv, envp)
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
            let [pid, wstatus, options, rusage, ..] = a;
            let result = process::wait(t, pid as i32, wstatus, options, false)?;
            if rusage != 0 {
                vm.write(rusage, &[0u8; 144])?;
            }
            Ok(result)
        }
        247 => {
            let [idtype, id, infop, options, rusage, ..] = a;
            if id > i32::MAX as usize {
                return_errno!(EINVAL);
            }
            let pid = match idtype {
                0 => -1,
                1 if id != 0 => id as i32,
                2 => {
                    if id == 0 {
                        0
                    } else {
                        -(id as i32)
                    }
                }
                _ => {
                    return_errno!(EINVAL);
                }
            };
            process::wait(t, pid, infop, options, true)?;
            if rusage != 0 {
                vm.write(rusage, &[0u8; 144])?;
            }
            Ok(0)
        }
        63 => {
            let [buf, ..] = a;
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
                data[i * 65..i * 65 + text.len()].copy_from_slice(text.as_bytes());
            }
            vm.write(buf, &data)?;
            Ok(0)
        }
        72 => {
            let [fd, op, arg, ..] = a;
            let files = t.files();
            let mut table = files.lock();
            let entry = table.entries.get_mut(&fd).ok_or(Error(Errno::EBADF))?;
            let file = entry.file.clone();
            if (5..=7).contains(&op) {
                drop(table);
                return fs::locks::call(t, &file, op, arg, false);
            }
            match op {
                0 | 1030 => {
                    if arg >= t.process.limits.lock()[RLIMIT_NOFILE][0] as usize {
                        return_errno!(EINVAL);
                    }
                    table.insert(t, file, op == 1030, arg)
                }
                1 => Ok(entry.cloexec as usize),
                2 => {
                    entry.cloexec = arg & 1 != 0;
                    Ok(0)
                }
                3 => Ok(file.state.lock().flags),
                4 => {
                    let mut state = file.state.lock();
                    state.flags = (state.flags & !0xc00) | (arg & 0xc00);
                    Ok(0)
                }
                _ => {
                    return_errno!(EINVAL);
                }
            }
        }
        79 => {
            let [buf, size, ..] = a;
            let cwd = t.cwd();
            if t.process.fs.lock().node.inner.lock().links == 0 {
                return_errno!(ENOENT);
            }
            if size <= cwd.len() {
                return_errno!(ERANGE);
            }
            vm.write(buf, cwd.as_bytes())?;
            vm.store(buf + cwd.len(), &0u8)?;
            Ok(cwd.len() + 1)
        }
        80 => {
            let [pathname, ..] = a;
            let (path, node) = fs::lookup(&t.cwd(), &vm.string(pathname)?, true)?;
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
            let [code, addr, ..] = a;
            if code == 0x1001 || code == 0x1002 {
                if addr >= crate::vm::TOP {
                    return_errno!(EPERM);
                }
                let guard = ostd::irq::disable_local();
                let mut arch = t.arch.disable_irq().lock();
                if code == 0x1002 {
                    arch.fs = FsBase::new(addr);
                    arch.fs.load();
                } else {
                    arch.gs = GsBase::new(addr);
                    arch.gs.load(&guard);
                }
            } else {
                let value = {
                    let guard = ostd::irq::disable_local();
                    process::save(&guard);
                    let arch = t.arch.disable_irq().lock();
                    match code {
                        0x1003 => arch.fs.addr(),
                        0x1004 => arch.gs.addr(),
                        _ => {
                            return_errno!(EINVAL);
                        }
                    }
                };
                vm.store(addr, &value)?;
            }
            Ok(0)
        }
        218 => {
            let [tidptr, ..] = a;
            t.clear_tid.store(tidptr, Ordering::Relaxed);
            Ok(t.tid() as usize)
        }
        318 => {
            let [buf, buflen, flags, ..] = a;
            if flags & !7 != 0 {
                return_errno!(EINVAL);
            }
            let mut bytes = vec![0u8; buflen.min(1024 * 1024)];
            random(&mut bytes)?;
            vm.write(buf, &bytes)?;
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
        chunk.copy_from_slice(&value.to_ne_bytes()[..chunk.len()]);
    }
    Ok(())
}
