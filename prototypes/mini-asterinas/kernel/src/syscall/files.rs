// SPDX-License-Identifier: MPL-2.0
//! Namespace and metadata syscalls.
use crate::{
    fs::{
        self, Node,
        file::{Fd, File},
    },
    prelude::*,
    process::Thread,
};

pub fn path(t: &Thread, dir: usize, address: usize) -> Result<String> {
    let name = t.vm().string(address)?;
    if name.is_empty() {
        return_errno!(ENOENT);
    }
    let cwd = if name.starts_with('/') || dir as i32 == -100 {
        t.process.fs.lock().cwd.clone()
    } else {
        let file = t.files().lock().get(dir)?;
        if file.node.inner.lock().mode & S_IFMT != S_IFDIR {
            return_errno!(ENOTDIR);
        }
        file.path.clone()
    };
    fs::absolute(&cwd, &name)
}

fn node(t: &Thread, address: usize, follow: bool) -> Result<Arc<Node>> {
    Ok(fs::lookup(&t.cwd(), &t.vm().string(address)?, follow)?.1)
}

fn stat(t: &Thread, node: &Node, address: usize) -> Result<usize> {
    let inode = node.inner.lock();
    let mut data = [0u8; 144];
    data[0..8].copy_from_slice(&1u64.to_ne_bytes());
    data[8..16].copy_from_slice(&node.ino.to_ne_bytes());
    data[16..24].copy_from_slice(&inode.links.to_ne_bytes());
    data[24..28].copy_from_slice(&inode.mode.to_ne_bytes());
    data[28..32].copy_from_slice(&inode.uid.to_ne_bytes());
    data[32..36].copy_from_slice(&inode.gid.to_ne_bytes());
    data[48..56].copy_from_slice(&(inode.size as u64).to_ne_bytes());
    data[56..64].copy_from_slice(&4096u64.to_ne_bytes());
    data[64..72].copy_from_slice(&((inode.size as u64 + 511) / 512).to_ne_bytes());
    for (i, value) in inode.times.iter().enumerate() {
        data[72 + i * 16..80 + i * 16].copy_from_slice(&(value / 1_000_000_000).to_ne_bytes());
        data[80 + i * 16..88 + i * 16].copy_from_slice(&(value % 1_000_000_000).to_ne_bytes());
    }
    drop(inode);
    t.vm().write(address, &data)?;
    Ok(0)
}

fn ids(t: &Thread, effective: bool) -> (u32, u32) {
    let state = t.process.state.lock();
    let index = if effective { 1 } else { 0 };
    (state.uid[index], state.gid[index])
}

fn parent_access(t: &Thread, path: &str, victim: &Node) -> Result<()> {
    let parent = path.rsplit_once('/').ok_or(Error(Errno::EINVAL))?.0;
    let dir = fs::lookup("/", if parent.is_empty() { "/" } else { parent }, true)?.1;
    let (uid, gid) = ids(t, true);
    let parent = dir.inner.lock();
    fs::permission(&parent, uid, gid, 3)?;
    if parent.mode & 0o1000 != 0 && uid != 0 && uid != parent.uid && uid != victim.inner.lock().uid
    {
        return_errno!(EPERM);
    }
    Ok(())
}

pub fn call(t: &Thread, n: usize, a: [usize; 6]) -> Result<usize> {
    match n {
        133 | 259 => mknod(t, n, a),
        137 | 138 => statfs(t, n, a),
        82 | 264 | 316 => rename(t, n, a),
        280 => utimens(t, n, a),
        332 => statx(t, n, a),
        22 | 293 => pipe(t, n, a),
        284 | 290 => eventfd(t, n, a),
        16 => ioctl(t, n, a),
        7 | 271 => poll(t, n, a),
        4 | 6 => stat_path(t, n, a),
        5 => stat_fd(t, n, a),
        262 => stat_at(t, n, a),
        32 | 33 | 292 => dup(t, n, a),
        74 | 75 | 306 => sync_file(t, n, a),
        162 => sync_all(t, n, a),
        76 | 77 => truncate(t, n, a),
        81 => fchdir(t, n, a),
        83 | 258 => mkdir(t, n, a),
        85 => creat(t, n, a),
        84 | 87 | 263 => unlink(t, n, a),
        86 | 265 => link(t, n, a),
        88 | 266 => symlink(t, n, a),
        89 | 267 => readlink(t, n, a),
        90 | 91 | 268 => chmod(t, n, a),
        92..=94 | 260 => chown(t, n, a),
        95 => umask(t, n, a),
        217 => getdents(t, n, a),
        269 | 439 => access(t, n, a),
        _ => {
            return_errno!(ENOSYS);
        }
    }
}

fn mknod(t: &Thread, n: usize, a: [usize; 6]) -> Result<usize> {
    let (name, mode) = if n == 133 {
        (path(t, -100isize as usize, a[0])?, a[1])
    } else {
        (path(t, a[0], a[1])?, a[2])
    };
    let mode = mode as u32;
    if mode & S_IFMT != S_IFIFO && mode & S_IFMT != S_IFREG && mode & S_IFMT != 0 {
        return_errno!(EPERM);
    }
    let mask = t.process.fs.lock().umask;
    fs::create(
        "/",
        &name,
        (if mode & S_IFMT == 0 {
            0x8000
        } else {
            mode as u32 & 0xf000
        }) | (mode as u32 & 0o7777 & !mask),
    )?;
    Ok(0)
}

fn statfs(t: &Thread, n: usize, a: [usize; 6]) -> Result<usize> {
    let vm = t.vm();
    if n == 137 {
        node(t, a[0], true)?;
    } else {
        t.files().lock().get(a[0])?;
    }
    let mut data = [0u64; 15];
    data[0] = 0x858458f6;
    data[1] = 4096;
    data[2] = 524288;
    data[3] = 262144;
    data[4] = 262144;
    data[5] = 1048576;
    data[6] = 1048576;
    data[8] = 255;
    data[9] = 4096;
    vm.store(a[1], &data)?;
    Ok(0)
}

fn rename(t: &Thread, n: usize, a: [usize; 6]) -> Result<usize> {
    let (old, new, flags) = if n == 82 {
        (
            path(t, -100isize as usize, a[0])?,
            path(t, -100isize as usize, a[1])?,
            0,
        )
    } else {
        (
            path(t, a[0], a[1])?,
            path(t, a[2], a[3])?,
            if n == 316 { a[4] } else { 0 },
        )
    };
    if flags & !3 != 0 || flags == 3 {
        return_errno!(EINVAL);
    }
    if new.rsplit('/').next().is_some_and(|name| name.len() > 255) {
        return_errno!(ENAMETOOLONG);
    }
    let (parent, name) = new.rsplit_once('/').ok_or(Error(Errno::EINVAL))?;
    let parent = fs::lookup("/", if parent.is_empty() { "/" } else { parent }, true)?.0;
    let new = fs::normalize(&parent, name)?;
    let (old, source) = fs::lookup("/", &old, false)?;
    let destination = fs::lookup("/", &new, false).ok().map(|v| v.1);
    if destination
        .as_ref()
        .is_some_and(|node| Arc::ptr_eq(node, &source))
    {
        return Ok(0);
    }
    if flags == 1 && destination.is_some() {
        return_errno!(EEXIST);
    }
    if flags == 2 && destination.is_none() {
        return_errno!(ENOENT);
    }
    let old_parent = old.rsplit_once('/').ok_or(Error(Errno::EINVAL))?.0;
    let new_parent = new.rsplit_once('/').ok_or(Error(Errno::EINVAL))?.0;
    let ids = {
        let state = t.process.state.lock();
        (state.uid[1], state.gid[1])
    };
    for parent in [old_parent, new_parent] {
        let dir = fs::lookup("/", if parent.is_empty() { "/" } else { parent }, true)?.1;
        fs::permission(&dir.inner.lock(), ids.0, ids.1, 3)?;
    }
    let directory = source.inner.lock().mode & S_IFMT == S_IFDIR;
    if directory && new.starts_with(&alloc::format!("{old}/")) {
        return_errno!(EINVAL);
    }
    if directory && old_parent != new_parent {
        fs::permission(&source.inner.lock(), ids.0, ids.1, 2)?;
    }
    parent_access(t, &old, &source)?;
    if let Some(target) = &destination {
        parent_access(t, &new, target)?;
    }
    rename_namespace(
        &old,
        &new,
        flags,
        old_parent,
        new_parent,
        directory,
        destination,
        ids,
    )
}

fn utimens(t: &Thread, _n: usize, a: [usize; 6]) -> Result<usize> {
    let vm = t.vm();
    let node = if a[1] == 0 {
        t.files().lock().get(a[0])?.node.clone()
    } else {
        fs::lookup("/", &path(t, a[0], a[1])?, a[3] & AT_SYMLINK_NOFOLLOW == 0)?.1
    };
    let values = if a[2] == 0 {
        [[0i64, 0x3fffffff]; 2]
    } else {
        vm.load::<[[i64; 2]; 2]>(a[2])?
    };
    let now = crate::time::now() + 1_800_000_000_000_000_000;
    let mut inode = node.inner.lock();
    for (i, value) in values.iter().enumerate() {
        let slot = inode.times.get_mut(i).ok_or(Error(Errno::EINVAL))?;
        *slot = match value[1] {
            0x3ffffffe => *slot,
            0x3fffffff => now,
            0..1_000_000_000 => (value[0] as u64)
                .wrapping_mul(1_000_000_000)
                .wrapping_add(value[1] as u64),
            _ => {
                return_errno!(EINVAL);
            }
        };
    }
    inode.times[2] = now;
    Ok(0)
}

fn statx(t: &Thread, _n: usize, a: [usize; 6]) -> Result<usize> {
    let vm = t.vm();
    if a[2] & !0x7900 != 0 || a[2] & 0x6000 == 0x6000 || a[3] & 0x80000000 != 0 {
        return_errno!(EINVAL);
    }
    let node = if a[2] & AT_EMPTY_PATH != 0 && vm.string(a[1])?.is_empty() {
        t.files().lock().get(a[0])?.node.clone()
    } else {
        fs::lookup("/", &path(t, a[0], a[1])?, a[2] & AT_SYMLINK_NOFOLLOW == 0)?.1
    };
    let inode = node.inner.lock();
    let mut data = [0u8; 256];
    data[..4].copy_from_slice(&0x7ffu32.to_ne_bytes());
    data[4..8].copy_from_slice(&4096u32.to_ne_bytes());
    data[16..20].copy_from_slice(&(inode.links as u32).to_ne_bytes());
    data[20..24].copy_from_slice(&inode.uid.to_ne_bytes());
    data[24..28].copy_from_slice(&inode.gid.to_ne_bytes());
    data[28..30].copy_from_slice(&(inode.mode as u16).to_ne_bytes());
    data[32..40].copy_from_slice(&node.ino.to_ne_bytes());
    data[40..48].copy_from_slice(&(inode.size as u64).to_ne_bytes());
    data[48..56].copy_from_slice(&((inode.size as u64).div_ceil(512)).to_ne_bytes());
    for (index, time) in [
        (64, inode.times[0]),
        (96, inode.times[2]),
        (112, inode.times[1]),
    ] {
        put(&mut data, index, &(time / 1_000_000_000).to_ne_bytes())?;
        put(
            &mut data,
            index + 8,
            &((time % 1_000_000_000) as u32).to_ne_bytes(),
        )?;
    }
    drop(inode);
    vm.write(a[4], &data)?;
    Ok(0)
}

fn pipe(t: &Thread, n: usize, a: [usize; 6]) -> Result<usize> {
    let vm = t.vm();
    let flags = if n == 293 { a[1] } else { 0 };
    if flags & !(O_CLOEXEC | O_NONBLOCK) != 0 {
        return_errno!(EINVAL);
    }
    let (read, write) = fs::stream::pipe(flags & O_NONBLOCK);
    let files = t.files();
    let mut table = files.lock();
    let first = table.insert(read, flags & O_CLOEXEC != 0, 0)?;
    let second = match table.insert(write, flags & O_CLOEXEC != 0, 0) {
        Ok(fd) => fd,
        Err(e) => {
            table.entries.remove(&first);
            return Err(e);
        }
    };
    if let Err(e) = vm.store(a[0], &[first as u32, second as u32]) {
        table.entries.remove(&first);
        table.entries.remove(&second);
        return Err(e);
    }
    Ok(0)
}

fn eventfd(t: &Thread, n: usize, a: [usize; 6]) -> Result<usize> {
    let flags = if n == 290 { a[1] } else { 0 };
    if flags & !(O_CLOEXEC | O_NONBLOCK | 1) != 0 {
        return_errno!(EINVAL);
    }
    t.files().lock().insert(
        fs::stream::event(a[0] as u32 as u64, flags),
        flags & O_CLOEXEC != 0,
        0,
    )
}

fn ioctl(t: &Thread, _n: usize, a: [usize; 6]) -> Result<usize> {
    let vm = t.vm();
    let file = t.files().lock().get(a[0])?;
    if file.state.lock().flags & O_PATH != 0 {
        return_errno!(EBADF);
    }
    if a[1] == 0x541b
        && let Some(endpoint) = &file.endpoint
    {
        vm.store(a[2], &(endpoint.available() as u32))?;
        return Ok(0);
    }
    return_errno!(ENOTTY);
}

fn poll(t: &Thread, n: usize, a: [usize; 6]) -> Result<usize> {
    let vm = t.vm();
    if a[1] > 1024 {
        return_errno!(EINVAL);
    }
    let deadline = if n == 7 {
        if (a[2] as i32) < 0 {
            None
        } else {
            Some(crate::time::now().saturating_add(a[2] as u32 as u64 * 1_000_000))
        }
    } else if a[2] == 0 {
        None
    } else {
        Some(crate::time::now().saturating_add(crate::time::duration(t, a[2])?))
    };
    let wait = crate::wait::Registration::new(deadline);
    loop {
        let mut count = 0;
        for i in 0..a[1] {
            let data: [u32; 2] = vm.load(a[0] + i * 8)?;
            let fd = data[0] as i32;
            let events = if fd < 0 {
                0
            } else {
                match t.files().lock().get(fd as usize) {
                    Ok(file) => file.poll() & (data[1] as u16 | 0x38),
                    Err(_) => 32,
                }
            };
            if events != 0 {
                count += 1;
            }
            vm.store(a[0] + i * 8 + 6, &events)?;
        }
        if count != 0 || deadline.map_or(false, |end| crate::time::now() >= end) {
            return Ok(count);
        }
        if crate::signal::pending(t) {
            return_errno!(EINTR);
        }
        wait.wait();
    }
}

fn stat_path(t: &Thread, n: usize, a: [usize; 6]) -> Result<usize> {
    stat(t, &*node(t, a[0], n == 4)?, a[1])
}

fn stat_fd(t: &Thread, _n: usize, a: [usize; 6]) -> Result<usize> {
    stat(t, &t.files().lock().get(a[0])?.node, a[1])
}

fn stat_at(t: &Thread, _n: usize, a: [usize; 6]) -> Result<usize> {
    let vm = t.vm();
    if a[3] & !0x1900 != 0 {
        return_errno!(EINVAL);
    }
    let name = vm.string(a[1])?;
    let node = if name.is_empty() && a[3] & 0x1000 != 0 {
        t.files().lock().get(a[0])?.node.clone()
    } else {
        fs::lookup("/", &path(t, a[0], a[1])?, a[3] & AT_SYMLINK_NOFOLLOW == 0)?.1
    };
    stat(t, &node, a[2])
}

fn dup(t: &Thread, n: usize, a: [usize; 6]) -> Result<usize> {
    let files = t.files();
    let mut table = files.lock();
    let file = table.get(a[0])?;
    if n == 32 {
        return table.insert(file, false, 0);
    }
    if a[1] >= t.process.limits.lock()[RLIMIT_NOFILE][0] as usize {
        return_errno!(EBADF);
    }
    if n == 292 && (a[0] == a[1] || a[2] & !O_CLOEXEC != 0) {
        return_errno!(EINVAL);
    }
    if a[0] != a[1] {
        if let Some(fd) = table.entries.get(&a[1]) {
            fs::locks::close(t.process.pid, Some(fd.file.node.ino));
        }
        table.entries.insert(
            a[1],
            Fd {
                file,
                cloexec: n == 292 && a[2] != 0,
            },
        );
    }
    Ok(a[1])
}

fn sync_file(t: &Thread, _n: usize, a: [usize; 6]) -> Result<usize> {
    if t.files().lock().get(a[0])?.state.lock().flags & O_PATH != 0 {
        return_errno!(EBADF);
    }
    Ok(0)
}

fn sync_all(_t: &Thread, _n: usize, _a: [usize; 6]) -> Result<usize> {
    Ok(0)
}

fn truncate(t: &Thread, n: usize, a: [usize; 6]) -> Result<usize> {
    if (a[1] as isize) < 0 {
        return_errno!(EINVAL);
    }
    let file = if n == 77 {
        Some(t.files().lock().get(a[0])?)
    } else {
        None
    };
    let node = if let Some(file) = file {
        if file.state.lock().flags & O_PATH != 0 {
            return_errno!(EBADF);
        }
        if file.state.lock().flags & 3 == 0 {
            return_errno!(EINVAL);
        }
        file.node.clone()
    } else {
        node(t, a[0], true)?
    };
    let (uid, gid) = ids(t, true);
    let mut inode = node.inner.lock();
    if n == 76 {
        fs::permission(&inode, uid, gid, 2)?;
    }
    if inode.mode & S_IFMT != S_IFREG {
        return_errno!(EISDIR);
    }
    if a[1] as u64 > t.process.limits.lock()[RLIMIT_FSIZE][0] {
        crate::signal::queue(t, 25, 0, 0);
        return_errno!(EFBIG);
    }
    inode.truncate(a[1])?;
    drop(inode);
    crate::vm::invalidate_file(&node)?;
    Ok(0)
}

fn fchdir(t: &Thread, _n: usize, a: [usize; 6]) -> Result<usize> {
    let file = t.files().lock().get(a[0])?;
    if file.node.inner.lock().mode & S_IFMT != S_IFDIR {
        return_errno!(ENOTDIR);
    }
    let (uid, gid) = ids(t, true);
    fs::permission(&file.node.inner.lock(), uid, gid, 1)?;
    let mut fs = t.process.fs.lock();
    fs.cwd = file.path.clone();
    fs.node = file.node.clone();
    Ok(0)
}

fn mkdir(t: &Thread, n: usize, a: [usize; 6]) -> Result<usize> {
    let (path, mode) = if n == 83 {
        (path(t, -100isize as usize, a[0])?, a[1])
    } else {
        (path(t, a[0], a[1])?, a[2])
    };
    let mode = mode as u32 & 0o7777 & !t.process.fs.lock().umask;
    fs::create("/", &path, S_IFDIR | mode)?;
    Ok(0)
}

fn creat(t: &Thread, _n: usize, a: [usize; 6]) -> Result<usize> {
    let vm = t.vm();
    let file = File::open(
        &t.cwd(),
        &vm.string(a[0])?,
        O_CREAT | O_TRUNC | 1,
        a[1] as u32 & !t.process.fs.lock().umask,
    )?;
    t.files().lock().insert(file, false, 0)
}

fn unlink(t: &Thread, n: usize, a: [usize; 6]) -> Result<usize> {
    if n == 263 && a[2] & !AT_REMOVEDIR != 0 {
        return_errno!(EINVAL);
    }
    let (path, directory) = if n == 263 {
        (path(t, a[0], a[1])?, a[2] & AT_REMOVEDIR != 0)
    } else {
        (path(t, -100isize as usize, a[0])?, n == 84)
    };
    let (path, node) = fs::lookup("/", &path, false)?;
    if path == "/" {
        return_errno!(EBUSY);
    }
    parent_access(t, &path, &node)?;
    let mut ns = fs::namespace().lock();
    let mut inode = node.inner.lock();
    if (inode.mode & S_IFMT == S_IFDIR) != directory {
        return Err(Error(if directory {
            Errno::ENOTDIR
        } else {
            Errno::EISDIR
        }));
    }
    if directory && ns.keys().any(|p| p.starts_with(&alloc::format!("{path}/"))) {
        return_errno!(ENOTEMPTY);
    }
    ns.remove(&path);
    inode.links = if directory {
        0
    } else {
        inode.links.saturating_sub(1)
    };
    if directory {
        let parent = path.rsplit_once('/').ok_or(Error(Errno::EINVAL))?.0;
        if let Some(parent) = ns.get(if parent.is_empty() { "/" } else { parent }) {
            parent.inner.lock().links -= 1;
        }
    }
    Ok(0)
}

fn link(t: &Thread, n: usize, a: [usize; 6]) -> Result<usize> {
    let vm = t.vm();
    if n == 265 && a[4] & !(AT_EMPTY_PATH | AT_SYMLINK_FOLLOW) != 0 {
        return_errno!(EINVAL);
    }
    if n == 265 && a[4] & AT_EMPTY_PATH != 0 && vm.string(a[1])?.is_empty() {
        let node = t.files().lock().get(a[0])?.node.clone();
        if node.inner.lock().links == 0 {
            return_errno!(ENOENT);
        }
        let new = path(t, a[2], a[3])?;
        let (new, _) = fs::create("/", &new, S_IFREG | 0o644)?;
        fs::namespace().lock().insert(new, node.clone());
        node.inner.lock().links += 1;
        return Ok(0);
    }
    let (old, new, follow) = if n == 86 {
        (
            path(t, -100isize as usize, a[0])?,
            path(t, -100isize as usize, a[1])?,
            false,
        )
    } else {
        (
            path(t, a[0], a[1])?,
            path(t, a[2], a[3])?,
            a[4] & AT_SYMLINK_FOLLOW != 0,
        )
    };
    let (_, node) = fs::lookup("/", &old, follow)?;
    if node.inner.lock().read_only {
        return_errno!(EXDEV);
    }
    if node.inner.lock().links == 0 {
        return_errno!(ENOENT);
    }
    if node.inner.lock().mode & S_IFMT == S_IFDIR {
        return_errno!(EPERM);
    }
    let (new, _) = fs::create("/", &new, S_IFREG | 0o644)?;
    fs::namespace().lock().insert(new, node.clone());
    node.inner.lock().links += 1;
    Ok(0)
}

fn symlink(t: &Thread, n: usize, a: [usize; 6]) -> Result<usize> {
    let vm = t.vm();
    let target = vm.string(a[0])?;
    let name = if n == 88 {
        path(t, -100isize as usize, a[1])?
    } else {
        path(t, a[1], a[2])?
    };
    let (_, node) = fs::create("/", &name, S_IFLNK | 0o777)?;
    let mut inode = node.inner.lock();
    inode.size = target.len();
    inode.target = target;
    Ok(0)
}

fn readlink(t: &Thread, n: usize, a: [usize; 6]) -> Result<usize> {
    let vm = t.vm();
    if n == 267 && vm.string(a[1])?.is_empty() {
        let node = t.files().lock().get(a[0])?.node.clone();
        let inode = node.inner.lock();
        if inode.mode & S_IFMT != S_IFLNK || a[3] == 0 {
            return_errno!(EINVAL);
        }
        let count = a[3].min(inode.target.len());
        vm.write(
            a[2],
            inode
                .target
                .as_bytes()
                .get(..count)
                .ok_or(Error(Errno::EINVAL))?,
        )?;
        return Ok(count);
    }
    let (path, buffer, len) = if n == 89 {
        (path(t, -100isize as usize, a[0])?, a[1], a[2])
    } else {
        (path(t, a[0], a[1])?, a[2], a[3])
    };
    if len == 0 {
        return_errno!(EINVAL);
    }
    let (_, node) = fs::lookup("/", &path, false)?;
    let inode = node.inner.lock();
    if inode.mode & S_IFMT != S_IFLNK {
        return_errno!(EINVAL);
    }
    let target = inode.target.clone();
    drop(inode);
    let count = len.min(target.len());
    vm.write(
        buffer,
        target.as_bytes().get(..count).ok_or(Error(Errno::EINVAL))?,
    )?;
    Ok(count)
}

fn chmod(t: &Thread, n: usize, a: [usize; 6]) -> Result<usize> {
    let (node, mode) = if n == 91 {
        (t.files().lock().get(a[0])?.node.clone(), a[1])
    } else if n == 268 {
        (fs::lookup("/", &path(t, a[0], a[1])?, true)?.1, a[2])
    } else {
        (node(t, a[0], true)?, a[1])
    };
    let (uid, gid) = ids(t, true);
    let mut inode = node.inner.lock();
    if uid != 0 && uid != inode.uid {
        return_errno!(EPERM);
    }
    inode.times[2] = crate::time::now() + 1_800_000_000_000_000_000;
    inode.mode = (inode.mode & S_IFMT) | (mode as u32 & 0o7777);
    if uid != 0 && gid != inode.gid && !t.process.groups.lock().contains(&inode.gid) {
        inode.mode &= !0o2000;
    }
    Ok(0)
}

fn chown(t: &Thread, n: usize, a: [usize; 6]) -> Result<usize> {
    let (node, uid, gid) = if n == 93 {
        (t.files().lock().get(a[0])?.node.clone(), a[1], a[2])
    } else if n == 260 {
        (
            fs::lookup("/", &path(t, a[0], a[1])?, a[4] & AT_SYMLINK_NOFOLLOW == 0)?.1,
            a[2],
            a[3],
        )
    } else {
        (node(t, a[0], n != 94)?, a[1], a[2])
    };
    let (caller, group) = ids(t, true);
    let mut inode = node.inner.lock();
    if caller != 0
        && (caller != inode.uid
            || uid as u32 != u32::MAX && uid as u32 != caller
            || gid as u32 != u32::MAX && gid as u32 != inode.gid && gid as u32 != group)
    {
        return_errno!(EPERM);
    }
    inode.mode &= !0o6000;
    inode.times[2] = crate::time::now() + 1_800_000_000_000_000_000;
    if uid as u32 != u32::MAX {
        inode.uid = uid as u32;
    }
    if gid as u32 != u32::MAX {
        inode.gid = gid as u32;
    }
    Ok(0)
}

fn umask(t: &Thread, _n: usize, a: [usize; 6]) -> Result<usize> {
    let mut state = t.process.fs.lock();
    let old = state.umask;
    state.umask = a[0] as u32 & 0o777;
    Ok(old as usize)
}

fn getdents(t: &Thread, _n: usize, a: [usize; 6]) -> Result<usize> {
    let vm = t.vm();
    let file = t.files().lock().get(a[0])?;
    if file.node.inner.lock().mode & S_IFMT != S_IFDIR {
        return_errno!(ENOTDIR);
    }
    if file.node.inner.lock().links == 0 {
        return_errno!(ENOENT);
    }
    let mut state = file.state.lock();
    let prefix = if file.path == "/" {
        "/".to_string()
    } else {
        alloc::format!("{}/", file.path)
    };
    let mut entries = vec![
        (".".to_string(), file.node.ino, 4u8),
        ("..".to_string(), 1, 4),
    ];
    for (name, node) in fs::namespace().lock().iter() {
        if let Some(tail) = name.strip_prefix(&prefix)
            && !tail.is_empty()
            && !tail.contains('/')
        {
            entries.push((
                tail.to_string(),
                node.ino,
                (node.inner.lock().mode >> 12) as u8,
            ));
        }
    }
    for name in fs::proc::entries(&file.path) {
        let path = alloc::format!("{}/{}", file.path, name);
        if let Some(node) = fs::proc::lookup(&path)? {
            entries.push((name, node.ino, (node.inner.lock().mode >> 12) as u8));
        }
    }
    let mut buffer = Vec::new();
    let mut cursor = state.offset;
    let entries = state.directory.get_or_insert(entries).clone();
    for (name, ino, kind) in entries.into_iter().skip(state.offset) {
        let len = (19 + name.len() + 1 + 7) & !7;
        if buffer.len() + len > a[2] {
            if buffer.is_empty() {
                return_errno!(EINVAL);
            }
            break;
        }
        let at = buffer.len();
        let end = at.checked_add(len).ok_or(Error(Errno::EINVAL))?;
        if end > 0x7fff_ffff_ffff_ffff {
            return_errno!(EINVAL);
        }
        buffer.resize(end, 0);
        cursor += 1;
        put(&mut buffer, at, &ino.to_ne_bytes())?;
        put(&mut buffer, at + 8, &(cursor as u64).to_ne_bytes())?;
        put(&mut buffer, at + 16, &(len as u16).to_ne_bytes())?;
        *buffer.get_mut(at + 18).ok_or(Error(Errno::EINVAL))? = kind;
        put(&mut buffer, at + 19, name.as_bytes())?;
    }
    vm.write(a[1], &buffer)?;
    state.offset = cursor;
    Ok(buffer.len())
}

fn access(t: &Thread, n: usize, a: [usize; 6]) -> Result<usize> {
    {
        if a[2] & !7 != 0 || n == 439 && a[3] & !0x1300 != 0 {
            return_errno!(EINVAL);
        }
        let node = fs::lookup(
            "/",
            &path(t, a[0], a[1])?,
            n != 439 || a[3] & AT_SYMLINK_NOFOLLOW == 0,
        )?
        .1;
        let (uid, gid) = ids(t, n == 439 && a[3] & 0x200 != 0);
        fs::permission(&node.inner.lock(), uid, gid, a[2] as u32)?;
        Ok(0)
    }
}

/// Write a fixed-width ABI field after checking its actual destination range.
fn put(data: &mut [u8], at: usize, bytes: &[u8]) -> Result<()> {
    let end = at.checked_add(bytes.len()).ok_or(Error(Errno::EINVAL))?;
    let target = data.get_mut(at..end).ok_or(Error(Errno::EINVAL))?;
    if target.len() != bytes.len() {
        return_errno!(EINVAL);
    }
    target.copy_from_slice(bytes);
    Ok(())
}

fn rename_namespace(
    old: &str,
    new: &str,
    flags: usize,
    old_parent: &str,
    new_parent: &str,
    directory: bool,
    destination: Option<Arc<Node>>,
    ids: (u32, u32),
) -> Result<usize> {
    let mut ns = fs::namespace().lock();
    if let Some(destination) = &destination {
        let target_dir = destination.inner.lock().mode & S_IFMT == S_IFDIR;
        if flags != 2 && directory != target_dir {
            return Err(Error(if target_dir {
                Errno::EISDIR
            } else {
                Errno::ENOTDIR
            }));
        }
        if flags != 2
            && target_dir
            && ns
                .keys()
                .any(|key| key.starts_with(&alloc::format!("{new}/")))
        {
            return_errno!(ENOTEMPTY);
        }
        if flags == 2 && target_dir && old_parent != new_parent {
            fs::permission(&destination.inner.lock(), ids.0, ids.1, 2)?;
        }
    }
    let mut moved = Vec::new();
    for key in ns.keys() {
        if *key == old
            || key.starts_with(&alloc::format!("{old}/"))
            || flags == 2 && (*key == new || key.starts_with(&alloc::format!("{new}/")))
        {
            moved.push(key.clone());
        }
    }
    let mut insert = Vec::new();
    for key in moved {
        let value = ns.remove(&key).ok_or(Error(Errno::ENOENT))?;
        let name = if key == old || key.starts_with(&alloc::format!("{old}/")) {
            alloc::format!("{new}{}", key.strip_prefix(old).unwrap_or(""))
        } else {
            alloc::format!("{old}{}", key.strip_prefix(new).unwrap_or(""))
        };
        insert.push((name, value));
    }
    if flags != 2
        && let Some(destination) = destination
    {
        let mut inode = destination.inner.lock();
        inode.links = if inode.mode & S_IFMT == S_IFDIR {
            0
        } else {
            inode.links.saturating_sub(1)
        };
    }
    ns.extend(insert);
    for parent in [old_parent, new_parent] {
        let path = if parent.is_empty() { "/" } else { parent };
        if let Some(node) = ns.get(path) {
            let mut links = 2;
            for (name, child) in ns.iter() {
                if name.rsplit_once('/').map_or(false, |(p, _)| p == parent)
                    && child.inner.lock().mode & S_IFMT == S_IFDIR
                {
                    links += 1;
                }
            }
            node.inner.lock().links = links;
        }
    }
    Ok(0)
}
