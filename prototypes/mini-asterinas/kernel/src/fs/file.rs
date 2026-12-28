// SPDX-License-Identifier: MPL-2.0
//! Open descriptions are shared by dup and fork; descriptor flags are not.
use super::*;

/// A shared open description with independent descriptor-table entries.
pub struct File {
    pub node: Arc<Node>,
    pub path: String,
    pub state: Mutex<FileState>,
    pub endpoint: Option<super::stream::Endpoint>,
}

/// Position, status flags and directory enumeration snapshot.
pub struct FileState {
    pub directory: Option<Vec<(String, u64, u8)>>,
    pub offset: usize,
    pub flags: usize,
}

/// One descriptor reference and its close-on-exec flag.
#[derive(Clone)]
pub struct Fd {
    pub file: Arc<File>,
    pub cloexec: bool,
}

/// Per-process descriptors, optionally shared by CLONE_FILES.
#[derive(Clone)]
pub struct FileTable {
    pub entries: BTreeMap<usize, Fd>,
}

impl FileTable {
    pub fn new() -> Result<Self> {
        let (_, node) = lookup("/", "/dev/console", true)?;
        let file = Arc::new(File {
            node,
            endpoint: None,
            path: "/dev/console".to_string(),
            state: Mutex::new(FileState {
                directory: None,
                offset: 0,
                flags: 2,
            }),
        });
        Ok(Self {
            entries: (0..3)
                .map(|fd| {
                    (
                        fd,
                        Fd {
                            file: file.clone(),
                            cloexec: false,
                        },
                    )
                })
                .collect(),
        })
    }

    pub fn get(&self, fd: usize) -> Result<Arc<File>> {
        self.entries
            .get(&fd)
            .map(|fd| fd.file.clone())
            .ok_or(Error(Errno::EBADF))
    }

    /// Gives `file` the lowest free descriptor from `minimum`, within the limit of thread `t`.
    pub fn insert(
        &mut self,
        t: &Thread,
        file: Arc<File>,
        cloexec: bool,
        minimum: usize,
    ) -> Result<usize> {
        let limit = t.process.limits.lock()[RLIMIT_NOFILE][0] as usize;
        let fd = (minimum..limit)
            .find(|fd| !self.entries.contains_key(fd))
            .ok_or(Error(Errno::EMFILE))?;
        self.entries.insert(fd, Fd { file, cloexec });
        Ok(fd)
    }
}

impl File {
    /// Retries readiness under a registered wait, preserving nonblocking semantics.
    ///
    /// The annotation says: whatever the operation promises about the count it returns (`p`),
    /// this function promises about its own result.
    #[cfg_attr(
        flux,
        flux::sig(fn [hrn p: int -> bool](&Self, &Thread, F) -> Result<usize{v: p(v)}>
            where F: FnMut() -> core::result::Result<usize{v: p(v)}, Error>)
    )]
    #[cfg_attr(flux, flux::no_panic_if(F::no_panic()))]
    fn stream_io<F: FnMut() -> Result<usize>>(
        &self,
        t: &Thread,
        mut operation: F,
    ) -> Result<usize> {
        let wait = crate::wait::Registration::new(None);
        loop {
            let blocking = self.state.lock().flags & O_NONBLOCK == 0;
            match operation() {
                Err(Error(Errno::EAGAIN)) if blocking => {
                    if crate::signal::pending(t) {
                        return_errno!(EINTR);
                    }
                    wait.wait(t);
                }
                result => return result,
            }
        }
    }

    pub fn poll(&self) -> u16 {
        if self.state.lock().flags & O_PATH != 0 {
            return 32;
        }
        self.endpoint.as_ref().map_or(5, |endpoint| endpoint.poll())
    }

    /// Resolves and checks a pathname before constructing an open description.
    pub fn open(t: &Thread, cwd: &str, path: &str, flags: usize, mode: u32) -> Result<Arc<Self>> {
        let flags = if flags & O_PATH != 0 {
            flags & (O_PATH | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
        } else {
            flags
        };
        let result = lookup(cwd, path, flags & O_NOFOLLOW == 0);
        let (path, node) = match result {
            Ok(value) => {
                if flags & (O_CREAT | O_EXCL) == (O_CREAT | O_EXCL) {
                    return_errno!(EEXIST);
                }
                value
            }
            Err(Error(Errno::ENOENT)) if flags & O_CREAT != 0 => {
                create(cwd, path, S_IFREG | (mode & 0o7777))?
            }
            Err(e) => return Err(e),
        };
        let mut inode = node.inner.lock();
        if inode.mode & S_IFMT == S_IFLNK && flags & O_PATH == 0 {
            return_errno!(ELOOP);
        }
        if flags & O_DIRECTORY != 0 && inode.mode & S_IFMT != S_IFDIR {
            return_errno!(ENOTDIR);
        }
        if flags & O_ACCMODE != 0 && inode.mode & S_IFMT == S_IFDIR {
            return_errno!(EISDIR);
        }
        if flags & O_PATH == 0
            && let Some((uid, gid)) = super::credentials()
        {
            let requested = match flags & O_ACCMODE {
                0 => 4,
                1 => 2,
                _ => 6,
            };
            super::permission(
                &inode,
                uid,
                gid,
                requested | if flags & O_TRUNC != 0 { 2 } else { 0 },
            )?;
        }
        if flags & O_TRUNC != 0 && inode.mode & S_IFMT == S_IFREG {
            inode.truncate(0)?;
        }
        let fifo = inode.mode & S_IFMT == S_IFIFO && flags & O_PATH == 0;
        drop(inode);
        if flags & O_TRUNC != 0 {
            crate::vm::invalidate_file(&node)?;
        }
        let endpoint = if fifo {
            Some(super::stream::fifo(t, &node, flags)?)
        } else {
            None
        };
        Ok(Arc::new(Self {
            node,
            endpoint,
            path,
            state: Mutex::new(FileState {
                directory: None,
                offset: 0,
                flags,
            }),
        }))
    }

    /// Returns the number of bytes read, which is at most the length of the buffer.
    #[cfg_attr(
        flux,
        flux::sig(fn(&Self, &Thread, buffer: &mut [u8][@n], Option<usize>) -> Result<usize{v: v <= n}>)
    )]
    pub fn read(&self, t: &Thread, buffer: &mut [u8], offset: Option<usize>) -> Result<usize> {
        if let Some(endpoint) = &self.endpoint {
            if offset.is_some() {
                return_errno!(ESPIPE);
            }
            return self.stream_io(t, || endpoint.read(buffer));
        }
        let mut state = self.state.lock();
        if state.flags & O_ACCMODE == 1 || state.flags & O_PATH != 0 {
            return_errno!(EBADF);
        }
        if self.node.inner.lock().mode & S_IFMT == S_IFDIR {
            return_errno!(EISDIR);
        }
        match self.node.inner.lock().device {
            Some(Device::Console | Device::Null) => return Ok(0),
            Some(Device::Zero | Device::Full) => {
                buffer.fill(0);
                return Ok(buffer.len());
            }
            Some(Device::Random) => {
                crate::syscall::random(buffer)?;
                return Ok(buffer.len());
            }
            None => {}
        }
        let count = self.node.read(offset.unwrap_or(state.offset), buffer)?;
        if offset.is_none() {
            state.offset += count;
        }
        Ok(count)
    }

    pub fn write(&self, t: &Thread, bytes: &[u8], offset: Option<usize>) -> Result<usize> {
        if let Some(endpoint) = &self.endpoint {
            if offset.is_some() {
                return_errno!(ESPIPE);
            }
            return self.stream_io(t, || endpoint.write(bytes));
        }
        let mut state = self.state.lock();
        if state.flags & O_ACCMODE == 0 || state.flags & O_PATH != 0 {
            return_errno!(EBADF);
        }
        let device = self.node.inner.lock().device;
        match device {
            Some(Device::Console) => {
                ostd::early_print!("{}", String::from_utf8_lossy(bytes));
                return Ok(bytes.len());
            }
            Some(Device::Null | Device::Zero | Device::Random) => return Ok(bytes.len()),
            Some(Device::Full) => {
                return_errno!(ENOSPC);
            }
            None => {}
        }
        let mut inode = self.node.inner.lock();
        let at = if state.flags & O_APPEND != 0 {
            inode.size
        } else {
            offset.unwrap_or(state.offset)
        };
        let limit = t.process.limits.lock()[RLIMIT_FSIZE][0] as usize;
        if !bytes.is_empty() && at >= limit {
            crate::signal::queue(t, 25, 0, 0);
            return_errno!(EFBIG);
        }
        let count = inode.write(at, &bytes[..bytes.len().min(limit.saturating_sub(at))])?;
        if offset.is_none() && count != 0 {
            state.offset = at + count;
        }
        Ok(count)
    }
}

impl Drop for File {
    fn drop(&mut self) {
        super::locks::drop_file(self);
    }
}
