// SPDX-License-Identifier: MPL-2.0
//! ELF64 and script loading into a fresh address space.
use ostd::{arch::cpu::context::UserContext, user::UserContextApi};

use crate::{
    fs,
    prelude::*,
    vm::{AddressSpace, round},
};

/// The largest program file this kernel will execute, in bytes (128 MiB).
const MAX_EXECUTABLE: usize = 128 << 20;

fn word(bytes: &[u8], at: usize, width: usize) -> Result<usize> {
    let data = bytes.get(at..at + width).ok_or(Error(Errno::ENOEXEC))?;
    Ok(data
        .iter()
        .enumerate()
        .fold(0, |n, (i, b)| n | ((*b as usize) << (i * 8))))
}

/// Validated ELF entry point, program headers and optional interpreter.
struct Image {
    entry: usize,
    phdr: usize,
    phnum: usize,
    interp: Option<String>,
    end: usize,
}

/// Maps the segments of an ELF file. `bytes` is the head of the file, which has to hold the ELF
/// header, the program headers and the interpreter path; the segments are copied from `node`.
fn image(vm: &AddressSpace, node: &fs::Node, bytes: &[u8], bias: usize) -> Result<Image> {
    if bytes.get(..7) != Some(b"\x7fELF\x02\x01\x01") || word(bytes, 18, 2)? != 62 {
        return_errno!(ENOEXEC);
    }
    let typ = word(bytes, 16, 2)?;
    if typ != 2 && typ != 3 {
        return_errno!(ENOEXEC);
    }
    let mut bias = if typ == 3 { bias } else { 0 };
    let phoff = word(bytes, 32, 8)?;
    let phnum = word(bytes, 56, 2)?;
    if word(bytes, 54, 2)? != 56 || phnum == 0 || phnum > 1024 {
        return_errno!(ENOEXEC);
    }
    if typ == 3 {
        let mut alignment = 4096usize;
        for index in 0..phnum {
            let ph = phoff.checked_add(index * 56).ok_or(Error(Errno::ENOEXEC))?;
            if word(bytes, ph, 4)? != 1 {
                continue;
            }
            let align = word(bytes, ph + 48, 8)?;
            if align.is_power_of_two() {
                alignment = alignment.max(align);
            }
        }
        bias = bias
            .checked_add(alignment - 1)
            .map(|value| value & !(alignment - 1))
            .filter(|value| *value < crate::vm::TOP && alignment < crate::vm::TOP)
            .ok_or(Error(Errno::ENOMEM))?;
    }
    let mut result = Image {
        entry: word(bytes, 24, 8)?
            .checked_add(bias)
            .ok_or(Error(Errno::ENOEXEC))?,
        phdr: 0,
        phnum,
        interp: None,
        end: 0,
    };
    for i in 0..phnum {
        let ph = phoff.checked_add(i * 56).ok_or(Error(Errno::ENOEXEC))?;
        let kind = word(bytes, ph, 4)?;
        let offset = word(bytes, ph + 8, 8)?;
        let va = word(bytes, ph + 16, 8)?
            .checked_add(bias)
            .ok_or(Error(Errno::ENOEXEC))?;
        let filesz = word(bytes, ph + 32, 8)?;
        let memsz = word(bytes, ph + 40, 8)?;
        if kind == 3 {
            if filesz < 2 || filesz > 4096 {
                return_errno!(ENOEXEC);
            }
            let end = offset
                .checked_add(filesz)
                .filter(|end| *end <= isize::MAX as usize)
                .ok_or(Error(Errno::EINVAL))?;
            let data = bytes.get(offset..end).ok_or(Error(Errno::EIO))?;
            let data = data.strip_suffix(&[0]).ok_or(Error(Errno::ENOEXEC))?;
            result.interp = Some(
                core::str::from_utf8(data)
                    .map_err(|_| Error(Errno::ENOEXEC))?
                    .to_string(),
            );
        }
        if kind != 1 || memsz == 0 {
            continue;
        }
        if filesz > memsz || va % 4096 != offset % 4096 {
            return_errno!(EINVAL);
        }
        let file_end = offset.checked_add(filesz).ok_or(Error(Errno::EINVAL))?;
        if file_end > isize::MAX as usize {
            return_errno!(EOVERFLOW);
        }
        let end = va.checked_add(memsz).ok_or(Error(Errno::ENOMEM))?;
        let start = va & !4095;
        if offset > node.inner.lock().size {
            return_errno!(ENOEXEC);
        }
        vm.map(start, round(end)? - start, 7, 0x32, None, 0, true)?;
        // Copy the segment page by page, so that no allocation depends on its size.
        let mut piece = [0u8; 4096];
        let mut done = 0;
        while done < filesz {
            let wanted = (filesz - done).min(piece.len());
            let count = node.read(offset + done, &mut piece[..wanted])?;
            if count == 0 {
                // The file ends inside the segment. The rest of it stays zero.
                break;
            }
            vm.write(va + done, &piece[..count])?;
            done += count;
        }
        let flags = word(bytes, ph + 4, 4)?;
        vm.protect(
            start,
            round(end)? - start,
            (((flags & 4) >> 2) | (flags & 2) | ((flags & 1) << 2)) as u8,
        )?;
        if offset <= phoff && phoff < offset + filesz {
            result.phdr = va + phoff - offset;
        }
        result.end = result.end.max(round(end)?);
    }
    if result.end == 0 {
        return_errno!(ENOEXEC);
    }
    Ok(result)
}

pub fn load(
    cwd: &str,
    path: &str,
    mut args: Vec<String>,
    env: Vec<String>,
) -> Result<(Arc<AddressSpace>, UserContext)> {
    let total = args
        .iter()
        .chain(env.iter())
        .try_fold(0usize, |total, text| total.checked_add(text.len() + 9))
        .ok_or(Error(Errno::E2BIG))?;
    if total > 2 * 1024 * 1024 {
        return_errno!(E2BIG);
    }
    let mut path = path.to_string();
    let mut bytes = Vec::new();
    let mut program = None;
    for depth in 0..5 {
        let (_, node) = fs::lookup(cwd, &path, true)?;
        let mode = node.inner.lock().mode;
        if let Some(thread) = super::try_current() {
            let (uid, gid) = {
                let state = thread.process.state.lock();
                (state.uid[1], state.gid[1])
            };
            fs::permission(&node.inner.lock(), uid, gid, 1)?;
        }
        if mode & S_IFMT != S_IFREG || mode & 0o111 == 0 {
            return_errno!(EACCES);
        }
        bytes = node.head(MAX_EXECUTABLE)?;
        program = Some(node);
        if !bytes.starts_with(b"#!") {
            break;
        }
        if depth == 4 {
            return_errno!(ELOOP);
        }
        let line = core::str::from_utf8(
            bytes
                .get(
                    2..bytes
                        .iter()
                        .position(|b| *b == b'\n')
                        .unwrap_or(bytes.len()),
                )
                .ok_or(Error(Errno::ENOEXEC))?,
        )
        .map_err(|_| Error(Errno::ENOEXEC))?
        .trim();
        let (interp, arg) = line.split_once(char::is_whitespace).unwrap_or((line, ""));
        let mut new_args = vec![interp.to_string()];
        if !arg.trim().is_empty() {
            new_args.push(arg.trim().to_string());
        }
        new_args.push(path.clone());
        new_args.extend(args.into_iter().skip(1));
        args = new_args;
        path = interp.to_string();
    }
    let vm = AddressSpace::new();
    let program = program.ok_or(Error(Errno::ENOEXEC))?;
    let executable = image(&vm, &program, &bytes, 0x555500000000)?;
    let (entry, base) = if let Some(interp) = executable.interp {
        let (_, node) = fs::lookup(cwd, &interp, true)?;
        let mode = node.inner.lock().mode;
        if mode & S_IFMT != S_IFREG || mode & 0o111 == 0 {
            return_errno!(EACCES);
        }
        let interpreter = node.head(MAX_EXECUTABLE)?;
        if interpreter.len() < 64 {
            return_errno!(EIO);
        }
        (
            image(&vm, &node, &interpreter, 0x7f0000000000)
                .map_err(|error| {
                    if error.0 == Errno::ENOEXEC {
                        Error(Errno::ELIBBAD)
                    } else {
                        error
                    }
                })?
                .entry,
            0x7f0000000000usize,
        )
    } else {
        (executable.entry, 0)
    };
    {
        let mut memory = vm.inner.lock();
        memory.exe = fs::lookup(cwd, &path, true)?.0;
        memory.cmdline = args.join("\0") + "\0";
        memory.brk = executable.end;
        memory.heap = executable.end;
    }
    let top = 0x7ffffff00000usize;
    vm.map(
        top - 8 * 1024 * 1024,
        8 * 1024 * 1024,
        3,
        0x32,
        None,
        0,
        true,
    )?;
    let mut sp = top;
    let mut push_string = |text: &str| -> Result<usize> {
        sp = sp.checked_sub(text.len() + 1).ok_or(Error(Errno::E2BIG))?;
        vm.write(sp, text.as_bytes())?;
        vm.store(sp + text.len(), &0u8)?;
        Ok(sp)
    };
    let argptrs = args
        .iter()
        .map(|arg| push_string(arg))
        .collect::<Result<Vec<_>>>()?;
    let envptrs = env
        .iter()
        .map(|arg| push_string(arg))
        .collect::<Result<Vec<_>>>()?;
    sp = (sp - 16) & !15;
    let mut random_bytes = [0u8; 16];
    crate::syscall::random(&mut random_bytes)?;
    vm.write(sp, &random_bytes)?;
    let random = sp;
    let mut words = vec![args.len()];
    words.extend(argptrs);
    words.push(0);
    words.extend(envptrs);
    words.push(0);
    let (uid, gid) = super::try_current()
        .map(|thread| {
            let state = thread.process.state.lock();
            (state.uid, state.gid)
        })
        .unwrap_or(([0; 3], [0; 3]));
    for (key, value) in [
        (3, executable.phdr),
        (4, 56),
        (5, executable.phnum),
        (6, 4096),
        (7, base),
        (9, executable.entry),
        (11, uid[0] as usize),
        (12, uid[1] as usize),
        (13, gid[0] as usize),
        (14, gid[1] as usize),
        (17, 100),
        (23, 0),
        (25, random),
        (0, 0),
    ] {
        words.extend([key, value]);
    }
    sp = (sp - words.len() * 8) & !15;
    for (i, value) in words.iter().enumerate() {
        vm.store(sp + i * 8, value)?;
    }
    let mut context = UserContext::default();
    context.set_instruction_pointer(entry);
    context.set_stack_pointer(sp);
    Ok((vm, context))
}
