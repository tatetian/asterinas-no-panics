// SPDX-License-Identifier: MPL-2.0
//! ELF64 and script loading into a fresh address space.
use ostd::{arch::cpu::context::UserContext, user::UserContextApi};

use crate::{
    fs::{self, Node},
    prelude::*,
    vm::{AddressSpace, round},
};

/// The largest program file that this kernel accepts, in bytes (128 MiB).
const MAX_EXECUTABLE: usize = 128 << 20;

fn word(bytes: &[u8], at: usize, width: usize) -> Result<usize> {
    if width > core::mem::size_of::<usize>() {
        return_errno!(ENOEXEC);
    }
    let end = at.checked_add(width).ok_or(Error(Errno::ENOEXEC))?;
    let data = bytes.get(at..end).ok_or(Error(Errno::ENOEXEC))?;
    let mut value = 0;
    for (i, byte) in data.iter().enumerate() {
        value |= (*byte as usize) << (i * 8);
    }
    Ok(value)
}

/// Validated ELF entry point, program headers and optional interpreter.
struct Image {
    entry: usize,
    phdr: usize,
    phnum: usize,
    interp: Option<String>,
    end: usize,
}

/// Fills `buffer` from the file, or fails with `error` if the file is too short.
fn read_exact(node: &Node, at: usize, buffer: &mut [u8], error: Errno) -> Result<()> {
    if node.read(at, buffer)? != buffer.len() {
        return Err(Error(error));
    }
    Ok(())
}

/// Reads one program header.
fn program_header(node: &Node, phoff: usize, index: usize) -> Result<[u8; 56]> {
    let at = phoff.checked_add(index * 56).ok_or(Error(Errno::ENOEXEC))?;
    let mut header = [0; 56];
    read_exact(node, at, &mut header, Errno::ENOEXEC)?;
    Ok(header)
}

/// Copies a segment page by page, so that no kernel allocation depends on the size of the file.
fn copy_segment(
    vm: &AddressSpace,
    node: &Node,
    mut offset: usize,
    mut va: usize,
    length: usize,
) -> Result<()> {
    let mut buffer = [0; 4096];
    let mut left = length;
    while left != 0 {
        let count = node.read(offset, &mut buffer[..left.min(4096)])?;
        if count == 0 {
            break;
        }
        vm.write(va, buffer.get(..count).ok_or(Error(Errno::EIO))?)?;
        offset += count;
        va += count;
        left = left.saturating_sub(count);
    }
    Ok(())
}

/// Maps the program in `node`. All reads of the file have a small fixed size.
fn image(vm: &AddressSpace, node: &Node, bias: usize) -> Result<Image> {
    let mut header = [0; 64];
    read_exact(node, 0, &mut header, Errno::ENOEXEC)?;
    let bytes = &header;
    let magic = b"\x7fELF\x02\x01\x01";
    for (i, byte) in magic.iter().enumerate() {
        if *bytes.get(i).ok_or(Error(Errno::ENOEXEC))? != *byte {
            return_errno!(ENOEXEC);
        }
    }
    if word(bytes, 18, 2)? != 62 {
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
            let ph = program_header(node, phoff, index)?;
            if word(&ph, 0, 4)? != 1 {
                continue;
            }
            let align = word(&ph, 48, 8)?;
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
        let ph = program_header(node, phoff, i)?;
        let kind = word(&ph, 0, 4)?;
        let offset = word(&ph, 8, 8)?;
        let va = word(&ph, 16, 8)?
            .checked_add(bias)
            .ok_or(Error(Errno::ENOEXEC))?;
        let filesz = word(&ph, 32, 8)?;
        let memsz = word(&ph, 40, 8)?;
        if kind == 3 {
            if filesz < 2 || filesz > 4096 {
                return_errno!(ENOEXEC);
            }
            if offset > isize::MAX as usize - filesz {
                return_errno!(EINVAL);
            }
            let mut path = [0; 4096];
            let path = path.get_mut(..filesz).ok_or(Error(Errno::ENOEXEC))?;
            read_exact(node, offset, path, Errno::EIO)?;
            let data: &[u8] = path;
            let (&last, data) = data.split_last().ok_or(Error(Errno::ENOEXEC))?;
            if last != 0 {
                return_errno!(ENOEXEC);
            }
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
        vm.map(start, round(end)? - start, 7, 0x32, None, 0, true)?;
        copy_segment(vm, node, offset, va, filesz)?;
        let flags = word(&ph, 4, 4)?;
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
    args: Vec<String>,
    env: Vec<String>,
) -> Result<(Arc<AddressSpace>, UserContext)> {
    let (path, node, args) = read_executable(cwd, path, args, &env)?;
    let vm = AddressSpace::new();
    let executable = image(&vm, &node, 0x555500000000)?;
    let (entry, base) = if let Some(interp) = executable.interp {
        let (_, node) = fs::lookup(cwd, &interp, true)?;
        let mode = node.inner.lock().mode;
        if mode & S_IFMT != S_IFREG || mode & 0o111 == 0 {
            return_errno!(EACCES);
        }
        if check_size(&node)? < 64 {
            return_errno!(EIO);
        }
        (
            image(&vm, &node, 0x7f0000000000)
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
    let context = build_stack(
        &vm,
        &args,
        &env,
        entry,
        base,
        executable.phdr,
        executable.phnum,
        executable.entry,
    )?;
    Ok((vm, context))
}

/// Refuses very large programs and returns the size of the others.
fn check_size(node: &Node) -> Result<usize> {
    let size = node.inner.lock().size;
    if size > MAX_EXECUTABLE {
        return_errno!(EFBIG);
    }
    Ok(size)
}

/// Read scripts and resolve their interpreter before constructing the new VM.
fn read_executable(
    cwd: &str,
    path: &str,
    mut args: Vec<String>,
    env: &[String],
) -> Result<(String, Arc<Node>, Vec<String>)> {
    validate_argument_size(&args, env)?;
    let mut path = path.to_string();
    for depth in 0..5 {
        let (_, node) = fs::lookup(cwd, &path, true)?;
        let mode = node.inner.lock().mode;
        if let Some(thread) = super::current() {
            let (uid, gid) = {
                let state = thread.process.state.lock();
                (state.uid[1], state.gid[1])
            };
            fs::permission(&node.inner.lock(), uid, gid, 1)?;
        }
        if mode & S_IFMT != S_IFREG || mode & 0o111 == 0 {
            return_errno!(EACCES);
        }
        check_size(&node)?;
        let mut start = [0; 4096];
        let count = node.read(0, &mut start)?;
        let bytes = start.get(..count).ok_or(Error(Errno::EIO))?;
        if !bytes.starts_with(b"#!") {
            return Ok((path, node, args));
        }
        if depth == 4 {
            return_errno!(ELOOP);
        }
        (path, args) = script_arguments(bytes, &path, args)?;
    }
    return_errno!(ELOOP)
}

fn build_stack(
    vm: &AddressSpace,
    args: &[String],
    env: &[String],
    entry: usize,
    base: usize,
    phdr: usize,
    phnum: usize,
    exe_entry: usize,
) -> Result<UserContext> {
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
    let (argptrs, envptrs) = stack_strings(vm, args, env, &mut sp)?;
    sp = (sp - 16) & !15;
    let mut random_bytes = [0u8; 16];
    crate::syscall::random(&mut random_bytes)?;
    vm.write(sp, &random_bytes)?;
    let random = sp;
    let words = stack_words(
        argptrs,
        envptrs,
        args.len(),
        phdr,
        phnum,
        base,
        exe_entry,
        random,
    );
    sp = (sp - words.len() * 8) & !15;
    for (i, value) in words.iter().enumerate() {
        vm.store(sp + i * 8, value)?;
    }
    let mut context = UserContext::default();
    context.set_instruction_pointer(entry);
    context.set_stack_pointer(sp);
    Ok(context)
}

fn stack_strings(
    vm: &AddressSpace,
    args: &[String],
    env: &[String],
    sp: &mut usize,
) -> Result<(Vec<usize>, Vec<usize>)> {
    let mut push_string = |text: &str| -> Result<usize> {
        *sp = sp.checked_sub(text.len() + 1).ok_or(Error(Errno::E2BIG))?;
        vm.write(*sp, text.as_bytes())?;
        vm.store(*sp + text.len(), &0u8)?;
        Ok(*sp)
    };
    let argptrs = args
        .iter()
        .map(|arg| push_string(arg))
        .collect::<Result<Vec<_>>>()?;
    let envptrs = env
        .iter()
        .map(|arg| push_string(arg))
        .collect::<Result<Vec<_>>>()?;
    Ok((argptrs, envptrs))
}

fn validate_argument_size(args: &[String], env: &[String]) -> Result<()> {
    let mut total = 0usize;
    for list in [args, env] {
        for text in list.iter() {
            total = total
                .checked_add(text.len().checked_add(9).ok_or(Error(Errno::E2BIG))?)
                .ok_or(Error(Errno::E2BIG))?;
        }
    }
    if total > 2 * 1024 * 1024 {
        return_errno!(E2BIG);
    }
    Ok(())
}

fn stack_words(
    argptrs: Vec<usize>,
    envptrs: Vec<usize>,
    argc: usize,
    phdr: usize,
    phnum: usize,
    base: usize,
    exe_entry: usize,
    random: usize,
) -> Vec<usize> {
    let mut words = Vec::new();
    words.push(argc);
    for value in argptrs.iter() {
        words.push(*value);
    }
    words.push(0);
    for value in envptrs.iter() {
        words.push(*value);
    }
    words.push(0);
    let (uid, gid) = match super::current() {
        Some(thread) => {
            let state = thread.process.state.lock();
            (state.uid, state.gid)
        }
        None => ([0; 3], [0; 3]),
    };
    for &(key, value) in [
        (3, phdr),
        (4, 56),
        (5, phnum),
        (6, 4096),
        (7, base),
        (9, exe_entry),
        (11, uid[0] as usize),
        (12, uid[1] as usize),
        (13, gid[0] as usize),
        (14, gid[1] as usize),
        (17, 100),
        (23, 0),
        (25, random),
        (0, 0),
    ]
    .iter()
    {
        words.push(key);
        words.push(value);
    }
    words
}

fn script_arguments(
    bytes: &[u8],
    path: &String,
    args: Vec<String>,
) -> Result<(String, Vec<String>)> {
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
    Ok((interp.to_string(), new_args))
}
