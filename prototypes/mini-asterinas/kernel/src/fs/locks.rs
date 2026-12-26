// SPDX-License-Identifier: MPL-2.0
//! Advisory byte-range locks and open-description flock locks.
use super::file::File;
use crate::{prelude::*, process::Thread};

/// Process locks are released by any close; flock locks by the last description.
#[derive(Clone, Copy)]
enum Owner {
    Process(u32),
    Description(usize),
}

impl PartialEq for Owner {
    fn eq(&self, other: &Self) -> bool {
        match (self, other) {
            (Self::Process(a), Self::Process(b)) => *a == *b,
            (Self::Description(a), Self::Description(b)) => *a == *b,
            _ => false,
        }
    }
}
impl Eq for Owner {}

/// An inclusive advisory lock range on one inode.
#[derive(Clone)]
struct Record {
    ino: u64,
    owner: Owner,
    start: i64,
    end: i64,
    write: bool,
}

static RECORDS: Mutex<Vec<Record>> = Mutex::new(Vec::new());

static WAITING: Mutex<BTreeMap<u32, u32>> = Mutex::new(BTreeMap::new());

pub fn close(pid: u32, ino: Option<u64>) {
    RECORDS
        .lock()
        .retain(|r| r.owner != Owner::Process(pid) || ino.is_some_and(|ino| r.ino != ino));
    crate::wait::notify();
}

pub fn drop_file(file: &File) {
    RECORDS
        .lock()
        .retain(|r| r.owner != Owner::Description(file as *const File as usize));
    crate::wait::notify();
}

/// Split existing ranges on unlock/replacement, preserving unaffected bytes.
fn replace(records: &mut Vec<Record>, new: &Record, unlock: bool) {
    let mut tails = Vec::new();
    records.retain(|r| {
        if r.ino != new.ino || r.owner != new.owner || r.end < new.start || new.end < r.start {
            return true;
        }
        if r.start < new.start {
            let mut left = r.clone();
            left.end = new.start - 1;
            tails.push(left);
        }
        if r.end > new.end {
            let mut right = r.clone();
            right.start = new.end + 1;
            tails.push(right);
        }
        false
    });
    for tail in tails.iter() {
        records.push(tail.clone());
    }
    if !unlock {
        records.push(new.clone());
    }
}

/// Validates ranges, detects conflicts and parks blocking lock requests.
pub fn call(
    t: &Thread,
    file: &Arc<File>,
    command: usize,
    address: usize,
    flock: bool,
) -> Result<usize> {
    let flags = file.state.lock().flags;
    if flags & O_PATH != 0 {
        return_errno!(EBADF);
    }
    let (kind, start, end, blocking, mut data) = request(t, file, command, address, flock, flags)?;
    let owner = if flock {
        Owner::Description(Arc::as_ptr(file) as usize)
    } else {
        Owner::Process(t.process.pid)
    };
    let new = Record {
        ino: file.node.ino,
        owner,
        start,
        end,
        write: kind == 1,
    };
    let wait = crate::wait::Registration::new(None);
    loop {
        let mut records = RECORDS.lock();
        let mut conflict = None;
        for r in records.iter() {
            if r.ino == new.ino
                && r.owner != owner
                && matches!(
                    (r.owner, owner),
                    (Owner::Process(_), Owner::Process(_))
                        | (Owner::Description(_), Owner::Description(_))
                )
                && r.end >= start
                && end >= r.start
                && (r.write || new.write)
            {
                conflict = Some(r);
                break;
            }
        }
        if !flock && command == F_GETLK {
            data = if let Some(r) = conflict {
                [
                    u64::from(r.write),
                    r.start as u64,
                    if r.end == i64::MAX {
                        0
                    } else {
                        (r.end - r.start + 1) as u64
                    },
                    if let Owner::Process(pid) = r.owner {
                        pid as u64
                    } else {
                        0
                    },
                ]
            } else {
                data[0] = (data[0] & !0xffff) | 2;
                data
            };
            drop(records);
            t.vm().store(address, &data)?;
            return Ok(0);
        }
        let mut waiting = WAITING.lock();
        waiting.remove(&t.process.pid);
        let Some(conflict) = conflict.filter(|_| kind != 2) else {
            replace(&mut records, &new, kind == 2);
            drop(waiting);
            drop(records);
            crate::wait::notify();
            return Ok(0);
        };
        if !blocking {
            return_errno!(EAGAIN);
        }
        if crate::signal::pending(t) {
            return_errno!(EINTR);
        }
        if let Owner::Process(pid) = conflict.owner {
            let mut cursor = pid;
            for _ in 0..=waiting.len() {
                if cursor == t.process.pid {
                    return_errno!(EDEADLK);
                }
                let Some(next) = waiting.get(&cursor) else {
                    break;
                };
                cursor = *next;
            }
            waiting.insert(t.process.pid, pid);
        }
        drop(waiting);
        drop(records);
        wait.wait();
    }
}

/// Decode the user lock range before entering the blocking/conflict loop.
fn request(
    t: &Thread,
    file: &File,
    command: usize,
    address: usize,
    flock: bool,
    flags: usize,
) -> Result<(u16, i64, i64, bool, [u64; 4])> {
    let mut data = [0u64; 4];
    let (kind, start, end, blocking) = if flock {
        if command & !(1 | 2 | 4 | 8) != 0 {
            return_errno!(EINVAL);
        }
        let kind = match command & !4 {
            1 => 0,
            2 => 1,
            8 => 2,
            _ => {
                return_errno!(EINVAL);
            }
        };
        (kind, 0, i64::MAX, command & 4 == 0)
    } else {
        data = t.vm().load(address)?;
        let kind = data[0] as u16;
        let base = match (data[0] >> 16) as u16 {
            0 => 0,
            1 => file.state.lock().offset,
            2 => file.node.inner.lock().size,
            _ => {
                return_errno!(EINVAL);
            }
        };
        let start = base as i128 + data[1] as i64 as i128;
        let len = data[2] as i64 as i128;
        let (start, end) = if len < 0 {
            (start + len, start - 1)
        } else {
            (
                start,
                if len == 0 {
                    i64::MAX as i128
                } else {
                    start + len - 1
                },
            )
        };
        if start < 0 || kind > 2 {
            return_errno!(EINVAL);
        }
        if end > i64::MAX as i128 || start > i64::MAX as i128 {
            return_errno!(EOVERFLOW);
        }
        if command != F_GETLK
            && (kind == 0 && flags & O_ACCMODE == 1 || kind == 1 && flags & O_ACCMODE == 0)
        {
            return_errno!(EBADF);
        }
        (kind, start as i64, end as i64, command == F_SETLKW)
    };
    Ok((kind, start, end, blocking, data))
}
