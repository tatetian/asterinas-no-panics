// SPDX-License-Identifier: MPL-2.0
//! Pipes and event counters. Readiness is computed under the object mutex.
use super::{
    file::{File, FileState},
    *,
};

/// Pipe endpoints and event counters with shared readiness state.
pub enum Endpoint {
    Pipe(Arc<Mutex<Pipe>>, u8),
    Event(Mutex<u64>, bool),
}

/// Bounded FIFO data and endpoint lifetime counters.
pub struct Pipe {
    bytes: VecDeque<u8>,
    readers: usize,
    writers: usize,
    readers_seen: usize,
    writers_seen: usize,
}

impl Endpoint {
    /// Returns the number of bytes read, which is at most the length of the buffer.
    #[cfg_attr(flux, flux::sig(fn(&Self, bytes: &mut [u8][@n]) -> Result<usize{v: v <= n}>))]
    pub fn read(&self, bytes: &mut [u8]) -> Result<usize> {
        match self {
            Self::Pipe(pipe, writing) => {
                if *writing == 1 {
                    return_errno!(EBADF);
                }
                if bytes.is_empty() {
                    return Ok(0);
                }
                let mut pipe = pipe.lock();
                if pipe.bytes.is_empty() && pipe.writers != 0 {
                    return_errno!(EAGAIN);
                }
                // Copy until the buffer is full or the pipe is empty.
                let mut count = 0;
                while count < bytes.len() {
                    let Some(value) = pipe.bytes.pop_front() else {
                        break;
                    };
                    bytes[count] = value;
                    count += 1;
                }
                crate::wait::notify();
                Ok(count)
            }
            Self::Event(value, semaphore) => {
                if bytes.len() < 8 {
                    return_errno!(EINVAL);
                }
                let mut value = value.lock();
                if *value == 0 {
                    return_errno!(EAGAIN);
                }
                let result = if *semaphore { 1 } else { *value };
                *value -= result;
                bytes[..8].copy_from_slice(&result.to_ne_bytes());
                crate::wait::notify();
                Ok(8)
            }
        }
    }

    pub fn write(&self, bytes: &[u8]) -> Result<usize> {
        match self {
            Self::Pipe(pipe, writing) => {
                if *writing == 0 {
                    return_errno!(EBADF);
                }
                if bytes.is_empty() {
                    return Ok(0);
                }
                let mut pipe = pipe.lock();
                if pipe.readers == 0 {
                    return_errno!(EPIPE);
                }
                let count = bytes.len().min(65536 - pipe.bytes.len());
                if count == 0 || bytes.len() <= 4096 && count < bytes.len() {
                    return_errno!(EAGAIN);
                }
                pipe.bytes.extend(&bytes[..count]);
                crate::wait::notify();
                Ok(count)
            }
            Self::Event(value, _) => {
                let Some(word) = bytes.first_chunk::<8>() else {
                    return_errno!(EINVAL);
                };
                let add = u64::from_ne_bytes(*word);
                if add == u64::MAX {
                    return_errno!(EINVAL);
                }
                let mut value = value.lock();
                *value = value
                    .checked_add(add)
                    .filter(|v| *v != u64::MAX)
                    .ok_or(Error(Errno::EAGAIN))?;
                crate::wait::notify();
                Ok(8)
            }
        }
    }

    pub fn poll(&self) -> u16 {
        match self {
            Self::Pipe(pipe, writing) => {
                let pipe = pipe.lock();
                if *writing == 1 {
                    (if pipe.bytes.len() < 65536 { POLLOUT } else { 0 })
                        | (if pipe.readers == 0 { POLLERR } else { 0 })
                } else {
                    (if !pipe.bytes.is_empty() { POLLIN } else { 0 })
                        | (if pipe.writers == 0 { POLLHUP } else { 0 })
                }
            }
            Self::Event(value, _) => {
                let value = *value.lock();
                (if value != 0 { POLLIN } else { 0 })
                    | (if value < u64::MAX - 1 { POLLOUT } else { 0 })
            }
        }
    }

    pub fn available(&self) -> usize {
        match self {
            Self::Pipe(pipe, _) => pipe.lock().bytes.len(),
            Self::Event(..) => 8,
        }
    }
}

impl Drop for Endpoint {
    fn drop(&mut self) {
        if let Self::Pipe(pipe, mode) = self {
            let mut pipe = pipe.lock();
            if *mode != 0 {
                pipe.writers -= 1;
            }
            if *mode != 1 {
                pipe.readers -= 1;
            }
        }
        crate::wait::notify();
    }
}

pub fn fifo(t: &Thread, node: &Node, flags: usize) -> Result<Endpoint> {
    let pipe = {
        let mut inode = node.inner.lock();
        inode
            .pipe
            .get_or_insert_with(|| {
                Arc::new(Mutex::new(Pipe {
                    bytes: VecDeque::new(),
                    readers: 0,
                    writers: 0,
                    readers_seen: 0,
                    writers_seen: 0,
                }))
            })
            .clone()
    };
    let mode = (flags & O_ACCMODE) as u8;
    let (readers, writers) = {
        let mut pipe = pipe.lock();
        if mode == 1 && flags & O_NONBLOCK != 0 && pipe.readers == 0 {
            return_errno!(ENXIO);
        }
        let seen = (pipe.readers_seen, pipe.writers_seen);
        if mode != 1 {
            pipe.readers += 1;
            pipe.readers_seen += 1;
        }
        if mode != 0 {
            pipe.writers += 1;
            pipe.writers_seen += 1;
        }
        seen
    };
    let endpoint = Endpoint::Pipe(pipe.clone(), mode);
    crate::wait::notify();
    let wait = crate::wait::Registration::new(None);
    if flags & O_NONBLOCK == 0 && mode != 2 {
        loop {
            {
                let pipe = pipe.lock();
                if mode == 0 && (pipe.writers != 0 || pipe.writers_seen != writers)
                    || mode == 1 && (pipe.readers != 0 || pipe.readers_seen != readers)
                {
                    break;
                }
            }
            if crate::signal::pending(t) {
                return_errno!(EINTR);
            }
            wait.wait(t);
        }
    }
    Ok(endpoint)
}

fn file(endpoint: Endpoint, node: Arc<Node>, flags: usize) -> Arc<File> {
    Arc::new(File {
        node,
        path: String::new(),
        state: Mutex::new(FileState {
            directory: None,
            offset: 0,
            flags,
        }),
        endpoint: Some(endpoint),
    })
}

pub fn pipe(flags: usize) -> (Arc<File>, Arc<File>) {
    let pipe = Arc::new(Mutex::new(Pipe {
        bytes: VecDeque::new(),
        readers: 1,
        writers: 1,
        readers_seen: 1,
        writers_seen: 1,
    }));
    let node = Node::new(S_IFIFO | 0o600);
    (
        file(Endpoint::Pipe(pipe.clone(), 0), node.clone(), flags),
        file(Endpoint::Pipe(pipe, 1), node, flags | 1),
    )
}

pub fn event(value: u64, flags: usize) -> Arc<File> {
    file(
        Endpoint::Event(Mutex::new(value), flags & 1 != 0),
        Node::new(0o600),
        (flags & !1) | 2,
    )
}
