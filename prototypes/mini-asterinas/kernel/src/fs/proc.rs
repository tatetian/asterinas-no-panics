// SPDX-License-Identifier: MPL-2.0
//! Read-only procfs snapshots, materialized from live state during path lookup.
use core::{fmt::Write, sync::atomic::Ordering};

use super::Node;
use crate::{
    prelude::*,
    process::{self, Process},
};

/// Physical bytes reported by OSTD's boot map and its installed frame allocator.
pub fn memory() -> (usize, usize) {
    let mut total = 0usize;
    for region in ostd::boot::boot_info().memory_regions.iter() {
        if matches!(
            region.typ(),
            ostd::boot::memory_region::MemoryRegionType::Usable
        ) {
            total = total.wrapping_add(region.len());
        }
    }
    (total, osdk_frame_allocator::load_total_free_size())
}

/// Resolves a process or task component without retaining PID-table locks.
fn owner(path: &str) -> Result<(u32, Arc<Process>, &str)> {
    let (id, tail) = path
        .strip_prefix("/proc/")
        .unwrap_or("")
        .split_once('/')
        .unwrap_or((path.strip_prefix("/proc/").unwrap_or(""), ""));
    let (id, tail) = if let Some(rest) = tail.strip_prefix("task/") {
        rest.split_once('/').unwrap_or((rest, ""))
    } else {
        (id, tail)
    };
    let id = id.parse::<u32>().map_err(|_| Error(Errno::ENOENT))?;
    let process = process::PROCESSES
        .lock()
        .get(&id)
        .cloned()
        .or_else(|| process::THREADS.lock().get(&id).map(|t| t.process.clone()))
        .ok_or(Error(Errno::ENOENT))?;
    Ok((id, process, tail))
}

/// Proc descriptor links retain inode identity even after unlink.
pub fn fd_target(path: &str) -> Result<Option<Arc<Node>>> {
    if !path.starts_with("/proc/") {
        return Ok(None);
    }
    let Ok((_, p, tail)) = owner(path) else {
        return Ok(None);
    };
    let Some(fd) = tail.strip_prefix("fd/") else {
        return Ok(None);
    };
    let fd = fd.parse::<usize>().map_err(|_| Error(Errno::ENOENT))?;
    Ok(Some(
        p.files()
            .lock()
            .get(fd)
            .map_err(|_| Error(Errno::ENOENT))?
            .node
            .clone(),
    ))
}

/// Builds a fresh snapshot inode; descriptor magic links use fd_target instead.
pub fn lookup(path: &str) -> Result<Option<Arc<Node>>> {
    if path != "/proc" && !path.starts_with("/proc/") {
        return Ok(None);
    }
    let mut mode = S_IFREG | 0o444;
    let text = match path {
        "/proc" | "/proc/sys" | "/proc/sys/kernel" | "/proc/sys/vm" => {
            mode = S_IFDIR | 0o555;
            String::new()
        }
        "/proc/self" | "/proc/thread-self" => {
            mode = S_IFLNK | 0o777;
            let t = process::current().ok_or(Error(Errno::ENOENT))?;
            alloc::format!(
                "/proc/{}",
                if path == "/proc/self" {
                    t.process.pid
                } else {
                    t.tid()
                }
            )
        }
        "/proc/meminfo" => {
            let (total, free) = memory();
            alloc::format!(
                "MemTotal: {} kB\nMemFree: {} kB\nMemAvailable: {} kB\nSwapTotal: 0 kB\nSwapFree: 0 kB\n",
                total / 1024,
                free / 1024,
                free / 1024
            )
        }
        "/proc/uptime" => alloc::format!(
            "{}.{:02} {}.{:02}\n",
            crate::time::now() / 1_000_000_000,
            crate::time::now() % 1_000_000_000 / 10_000_000,
            crate::time::IDLE_NS.load(Ordering::Relaxed) / 1_000_000_000,
            crate::time::IDLE_NS.load(Ordering::Relaxed) % 1_000_000_000 / 10_000_000
        ),
        "/proc/cpuinfo" => alloc::format!(
            "processor\t: 0\nmodel name\t: x86_64\ncpu MHz\t: {}\n",
            ostd::arch::tsc_freq() / 1_000_000
        ),
        "/proc/mounts" => "ramfs / ramfs rw 0 0\n".to_string(),
        "/proc/sys/kernel/pid_max" | "/proc/sys/kernel/threads-max" => "4194304\n".to_string(),
        "/proc/sys/kernel/tainted" => "0\n".to_string(),
        "/proc/sys/vm/mmap_min_addr" => alloc::format!("{}\n", crate::vm::MIN),
        _ => {
            let (id, p, tail) = owner(path)?;
            let vm = p.vm.lock().clone();
            let thread = process::THREADS.lock().get(&id).cloned();
            let name = thread
                .as_ref()
                .map(|t| {
                    String::from_utf8_lossy(&*t.name.lock())
                        .trim_end_matches('\0')
                        .to_string()
                })
                .unwrap_or_else(|| {
                    vm.inner
                        .lock()
                        .exe
                        .rsplit('/')
                        .next()
                        .unwrap_or("")
                        .chars()
                        .take(15)
                        .collect()
                });
            match tail {
                "" | "fd" | "task" => {
                    mode = S_IFDIR | 0o555;
                    String::new()
                }
                "mounts" => "ramfs / ramfs rw 0 0\n".to_string(),
                "mountinfo" => "1 1 0:1 / / rw - ramfs ramfs rw\n".to_string(),
                "comm" => name + "\n",
                "cmdline" => vm.inner.lock().cmdline.clone(),
                "exe" => {
                    mode = S_IFLNK | 0o777;
                    vm.inner.lock().exe.clone()
                }
                "cwd" => {
                    mode = S_IFLNK | 0o777;
                    p.fs.lock().cwd.clone()
                }
                "stat" | "status" => {
                    let mut threads = 0;
                    for thread in process::THREADS.lock().values() {
                        if thread.process.pid == p.pid {
                            threads += 1;
                        }
                    }
                    let state = p.state.lock();
                    let status = if state.status.is_some() {
                        'Z'
                    } else if p.stopped.load(Ordering::Acquire) {
                        'T'
                    } else if thread
                        .as_ref()
                        .map_or(false, |t| t.blocked.load(Ordering::Relaxed))
                    {
                        'S'
                    } else {
                        'R'
                    };
                    let parent = p.parent.load(Ordering::Relaxed);
                    if tail == "status" {
                        alloc::format!(
                            "Name:\t{}\nState:\t{}\nTgid:\t{}\nPid:\t{}\nPPid:\t{}\nUid:\t{}\t{}\t{}\t{}\nGid:\t{}\t{}\t{}\t{}\nThreads:\t{}\n",
                            name,
                            status,
                            p.pid,
                            id,
                            parent,
                            state.uid[0],
                            state.uid[1],
                            state.uid[2],
                            state.uid[1],
                            state.gid[0],
                            state.gid[1],
                            state.gid[2],
                            state.gid[1],
                            threads
                        )
                    } else {
                        let mut text = alloc::format!(
                            "{} ({}) {} {} {} {}",
                            id,
                            name,
                            status,
                            parent,
                            state.pgid,
                            state.sid
                        );
                        for field in 7..=52 {
                            let _ = write!(text, " {}", if field == 20 { threads } else { 0 });
                        }
                        text + "\n"
                    }
                }
                "maps" => {
                    let memory = vm.inner.lock();
                    let mut text = String::new();
                    for (start, area) in &memory.areas {
                        let _ = writeln!(
                            text,
                            "{:012x}-{:012x} {}{}{}{} {:08x} 00:01 {}",
                            start,
                            area.end,
                            if area.prot & PROT_READ != 0 { 'r' } else { '-' },
                            if area.prot & PROT_WRITE != 0 {
                                'w'
                            } else {
                                '-'
                            },
                            if area.prot & PROT_EXEC != 0 { 'x' } else { '-' },
                            if area.shared { 's' } else { 'p' },
                            area.offset,
                            area.file.as_ref().map_or(0, |n| n.ino)
                        );
                    }
                    text
                }
                _ if tail.starts_with("fd/") => {
                    let fd = tail
                        .strip_prefix("fd/")
                        .unwrap_or("")
                        .parse::<usize>()
                        .map_err(|_| Error(Errno::ENOENT))?;
                    mode = S_IFLNK | 0o777;
                    p.files()
                        .lock()
                        .get(fd)
                        .map_err(|_| Error(Errno::ENOENT))?
                        .path
                        .clone()
                }
                _ => {
                    return_errno!(ENOENT);
                }
            }
        }
    };
    let node = Node::new(mode);
    node.inner.lock().read_only = true;
    if mode & S_IFMT == S_IFLNK {
        node.inner.lock().target = text;
    } else if mode & S_IFMT == S_IFREG {
        node.inner.lock().write(0, text.as_bytes())?;
    }
    Ok(Some(node))
}

/// Enumerates virtual directory children from current process and descriptor tables.
pub fn entries(path: &str) -> Vec<String> {
    let names: &[&str] = match path {
        "/proc" => &[
            "self",
            "thread-self",
            "meminfo",
            "cpuinfo",
            "mounts",
            "sys",
            "uptime",
        ],
        "/proc/sys" => &["kernel", "vm"],
        "/proc/sys/kernel" => &["pid_max", "tainted", "threads-max"],
        "/proc/sys/vm" => &["mmap_min_addr"],
        _ => &[],
    };
    let mut entries: Vec<_> = names.iter().map(|n| n.to_string()).collect();
    if path == "/proc" {
        entries.extend(process::PROCESSES.lock().keys().map(|id| id.to_string()));
    }
    if let Ok((_, p, tail)) = owner(path) {
        if tail.is_empty() {
            entries.extend(
                [
                    "stat",
                    "status",
                    "comm",
                    "cmdline",
                    "exe",
                    "cwd",
                    "maps",
                    "fd",
                    "mountinfo",
                    "mounts",
                ]
                .iter()
                .map(|s| s.to_string()),
            );
        }
        if tail == "task" {
            for thread in process::THREADS.lock().values() {
                if thread.process.pid == p.pid {
                    entries.push(thread.tid().to_string());
                }
            }
        }
        if tail == "fd" {
            entries.extend(p.files().lock().entries.keys().map(|id| id.to_string()));
        }
    }
    entries
}
