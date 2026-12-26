// SPDX-License-Identifier: MPL-2.0
//! Checked parsing of the newc initramfs format.
use super::*;

pub fn unpack(bytes: &[u8]) -> Result<()> {
    let mut offset = 0usize;
    let mut links = BTreeMap::new();
    loop {
        let header = bytes
            .get(offset..offset + 110)
            .ok_or(Error(Errno::EINVAL))?;
        let magic = header.get(..6).ok_or(Error(Errno::EINVAL))?;
        if magic != b"070701" && magic != b"070702" {
            return_errno!(EINVAL);
        }
        let field = |i: usize| -> Result<usize> {
            let text = core::str::from_utf8(
                header
                    .get(6 + i * 8..14 + i * 8)
                    .ok_or(Error(Errno::EINVAL))?,
            )
            .map_err(|_| Error(Errno::EINVAL))?;
            usize::from_str_radix(text, 16).map_err(|_| Error(Errno::EINVAL))
        };
        let namesize = field(11)?;
        if namesize == 0 {
            return_errno!(EINVAL);
        }
        let name = bytes
            .get(offset + 110..offset + 110 + namesize - 1)
            .ok_or(Error(Errno::EINVAL))?;
        let name = core::str::from_utf8(name).map_err(|_| Error(Errno::EINVAL))?;
        if name == "TRAILER!!!" {
            return Ok(());
        }
        offset = (offset + 110 + namesize + 3) & !3;
        let size = field(6)?;
        let data = bytes
            .get(offset..offset + size)
            .ok_or(Error(Errno::EINVAL))?;
        let path = normalize("/", name)?;
        let key = (field(7)?, field(8)?, field(0)?);
        let node = if field(4)? > 1 && field(1)? & 0xf000 != 0x4000 {
            links
                .entry(key)
                .or_insert_with(|| Node::new(field(1).unwrap_or(0) as u32))
                .clone()
        } else {
            Node::new(field(1)? as u32)
        };
        {
            let mut inode = node.inner.lock();
            inode.uid = field(2)? as u32;
            inode.gid = field(3)? as u32;
            inode.links = field(4)? as u64;
            if inode.mode & S_IFMT == S_IFLNK {
                inode.target = String::from_utf8_lossy(data).into_owned();
                inode.size = size;
            } else if size > 0 {
                inode.write(0, data)?;
            }
        }
        namespace().lock().insert(path, node);
        offset = (offset + size + 3) & !3;
    }
}
