// SPDX-License-Identifier: MPL-2.0
//! VMAs and resident pages. The VM mutex serializes faults, COW and VMA edits.
use ostd::mm::{CachePolicy, FrameAllocOptions, PageFlags, PageProperty, VmSpace};
use ostd_pod::Pod;

use crate::{fs::Node, prelude::*};

static SPACES: Mutex<Vec<alloc::sync::Weak<AddressSpace>>> = Mutex::new(Vec::new());

/// Revokes mappings past a truncated file's EOF before truncate returns.
/// Inode locks must be released before this function acquires VM locks.
pub fn invalidate_file(node: &Arc<Node>) -> Result<()> {
    let spaces: Vec<_> = SPACES
        .lock()
        .iter()
        .filter_map(|space| space.upgrade())
        .collect();
    for space in spaces {
        let mut memory = space.inner.lock();
        let size = round(node.inner.lock().size)?;
        let ranges: Vec<_> = memory
            .areas
            .iter()
            .filter_map(|(&base, area)| {
                area.file
                    .as_ref()
                    .filter(|file| Arc::ptr_eq(file, node))
                    .map(|_| (base, area.end, area.offset))
            })
            .collect();
        for (base, end, offset) in ranges {
            let cutoff = base.saturating_add(size.saturating_sub(offset)).min(end);
            memory
                .pages
                .retain(|addr, _| *addr < cutoff || *addr >= end);
            space.clear_pt(cutoff, end)?;
        }
    }
    Ok(())
}

pub const PAGE: usize = 4096;

pub const MIN: usize = 0x10000;

/// The end of user space. The page above it is never mapped. If it were, an interrupt right after
/// its last instruction would save a return address that IRETQ rejects in kernel mode.
pub const TOP: usize = 0x7fff_ffff_f000;
const _: () = assert!(TOP == ostd::mm::MAX_USERSPACE_VADDR);

pub fn round(value: usize) -> Result<usize> {
    value
        .checked_add(PAGE - 1)
        .map(|v| v & !(PAGE - 1))
        .ok_or(Error(Errno::ENOMEM))
}

pub fn new_frame() -> Result<UFrame> {
    let frame = FrameAllocOptions::new()
        .alloc_frame()
        .map_err(|_| Error(Errno::ENOMEM))?;
    Ok(UFrame::from(frame))
}

/// One mapped interval with permissions and optional file backing.
#[derive(Clone)]
pub struct Vma {
    pub end: usize,
    pub prot: u8,
    pub may_write: bool,
    pub file: Option<Arc<Node>>,
    pub offset: usize,
    pub shared: bool,
}

/// A physical page and its private-copy obligation.
#[derive(Clone)]
struct Resident {
    frame: UFrame,
    cow: bool,
}

/// Virtual mappings and resident pages protected by the address-space mutex.
pub struct Memory {
    pub exe: String,
    pub cmdline: String,
    pub areas: BTreeMap<usize, Vma>,
    pages: BTreeMap<usize, Resident>,
    pub brk: usize,
    pub heap: usize,
}

/// OSTD page tables paired with the kernel mapping metadata.
pub struct AddressSpace {
    pub space: Arc<VmSpace>,
    pub inner: Mutex<Memory>,
}

impl AddressSpace {
    pub fn new() -> Arc<Self> {
        let space = Arc::new(Self {
            space: Arc::new(VmSpace::new()),
            inner: Mutex::new(Memory {
                exe: String::new(),
                cmdline: String::new(),
                areas: BTreeMap::new(),
                pages: BTreeMap::new(),
                brk: 0x20000000,
                heap: 0x20000000,
            }),
        });
        let mut spaces = SPACES.lock();
        spaces.retain(|space| space.strong_count() != 0);
        spaces.push(Arc::downgrade(&space));
        space
    }

    pub fn map(
        &self,
        hint: usize,
        len: usize,
        prot: u8,
        flags: usize,
        file: Option<Arc<Node>>,
        offset: usize,
        may_write: bool,
    ) -> Result<usize> {
        let len = round(len)?;
        let prot = prot | if prot & PROT_WRITE != 0 { 1 } else { 0 };
        let offset = if file.is_some() {
            offset
                .checked_add(len)
                .filter(|end| *end <= isize::MAX as usize)
                .ok_or(Error(Errno::EOVERFLOW))?;
            offset
        } else {
            0
        };
        if len == 0 || prot & !7 != 0 || offset % PAGE != 0 {
            return_errno!(EINVAL);
        }
        let file = if file.is_none() && flags & MAP_SHARED != 0 {
            let node = Node::new(S_IFREG | 0o600);
            node.inner.lock().size = len;
            Some(node)
        } else {
            file
        };
        let mut memory = self.inner.lock();
        let fixed = flags & (MAP_FIXED | MAP_FIXED_NOREPLACE) != 0;
        let mut start = hint & !(PAGE - 1);
        if hint >= TOP {
            return_errno!(ENOMEM);
        }
        if !fixed {
            if start != 0 && start < MIN {
                start = MIN;
            }
        }
        if !fixed {
            if start == 0 || flags & MAP_32BIT != 0 && start.saturating_add(len) > 0x80000000 {
                start = if flags & MAP_32BIT != 0 {
                    0x40000000
                } else {
                    0x100000000
                };
            }
            for (&base, area) in memory.areas.iter() {
                if area.end <= start {
                    continue;
                }
                if base >= start.saturating_add(len) {
                    break;
                }
                start = area.end;
            }
        } else if hint % PAGE != 0 {
            return_errno!(EINVAL);
        }
        let end = start
            .checked_add(len)
            .filter(|e| *e <= TOP)
            .ok_or(Error(Errno::ENOMEM))?;
        if !fixed && flags & MAP_32BIT != 0 && end > 0x80000000 {
            return_errno!(ENOMEM);
        }
        if flags & MAP_FIXED_NOREPLACE != 0
            && memory.areas.range(..end).any(|(_, area)| area.end > start)
        {
            return_errno!(EEXIST);
        }
        if start < MIN {
            return_errno!(EPERM);
        }
        if fixed {
            self.remove_locked(&mut memory, start, end)?;
        }
        memory.areas.insert(
            start,
            Vma {
                end,
                prot,
                may_write,
                file,
                offset,
                shared: flags & MAP_SHARED != 0,
            },
        );
        memory.merge();
        Ok(start)
    }

    fn clear_pt(&self, start: usize, end: usize) -> Result<()> {
        if start == end {
            return Ok(());
        }
        if start > end || end > TOP || start % PAGE != 0 || end % PAGE != 0 {
            return_errno!(EINVAL);
        }
        let guard = ostd::task::disable_preempt();
        let mut cursor = self.space.cursor_mut(&guard, &(start..end))?;
        cursor.unmap(end - start);
        cursor.flusher().dispatch_tlb_flush();
        cursor.flusher().sync_tlb_flush();
        Ok(())
    }

    fn remove_locked(&self, memory: &mut Memory, start: usize, end: usize) -> Result<()> {
        memory.split(start);
        memory.split(end);
        memory.areas.retain(|base, _| *base < start || *base >= end);
        memory.pages.retain(|base, _| *base < start || *base >= end);
        self.clear_pt(start, end)
    }

    pub fn unmap(&self, start: usize, len: usize) -> Result<()> {
        if start % PAGE != 0 || len == 0 {
            return_errno!(EINVAL);
        }
        let end = start
            .checked_add(round(len).map_err(|_| Error(Errno::EINVAL))?)
            .filter(|end| *end <= TOP)
            .ok_or(Error(Errno::EINVAL))?;
        self.remove_locked(&mut self.inner.lock(), start, end)
    }

    pub fn protect(&self, start: usize, len: usize, prot: u8) -> Result<()> {
        let prot = prot | if prot & PROT_WRITE != 0 { 1 } else { 0 };
        if start % PAGE != 0 || prot & !7 != 0 {
            return_errno!(EINVAL);
        }
        let end = start
            .checked_add(round(len).map_err(|_| Error(Errno::ENOMEM))?)
            .filter(|e| *e <= TOP)
            .ok_or(Error(Errno::ENOMEM))?;
        let mut memory = self.inner.lock();
        memory.split(start);
        memory.split(end);
        let mut at = start;
        while at < end {
            let area = memory.areas.get_mut(&at).ok_or(Error(Errno::ENOMEM))?;
            if prot & PROT_WRITE != 0 && !area.may_write {
                return_errno!(EACCES);
            }
            area.prot = prot;
            let next = area.end;
            self.clear_pt(at, next)?;
            at = next;
        }
        memory.merge();
        Ok(())
    }

    pub fn advise(&self, start: usize, len: usize, discard: bool) -> Result<()> {
        if start % PAGE != 0 {
            return_errno!(EINVAL);
        }
        let end = start
            .checked_add(round(len).map_err(|_| Error(Errno::EINVAL))?)
            .filter(|v| *v <= TOP)
            .ok_or(Error(Errno::EINVAL))?;
        let mut memory = self.inner.lock();
        let mut covered = 0;
        for (&base, area) in memory.areas.range(..end) {
            covered += area.end.min(end).saturating_sub(base.max(start));
        }
        if discard {
            memory.pages.retain(|addr, _| *addr < start || *addr >= end);
            self.clear_pt(start, end)?;
        }
        if covered != end - start {
            return_errno!(ENOMEM);
        }
        Ok(())
    }

    /// Resolves a page before either a CPU access or a kernel copy.
    fn resolve(&self, memory: &mut Memory, addr: usize, access: u8) -> Result<UFrame> {
        let base = addr & !(PAGE - 1);
        let (&start, area) = memory
            .areas
            .range(..=base)
            .next_back()
            .filter(|(_, a)| a.end > base)
            .ok_or(Error(Errno::EFAULT))?;
        if area.prot & access != access {
            return_errno!(EACCES);
        }
        let mut prot = area.prot;
        if let Some(file) = &area.file {
            if area.offset + base - start >= round(file.inner.lock().size)? {
                return_errno!(ENXIO);
            }
        }
        if !memory.pages.contains_key(&base) {
            let (frame, cow) = if let Some(file) = &area.file {
                (
                    file.inner
                        .lock()
                        .page((area.offset + base - start) / PAGE)?,
                    !area.shared,
                )
            } else {
                (new_frame()?, false)
            };
            memory.pages.insert(base, Resident { frame, cow });
        }
        let page = memory.pages.get_mut(&base).ok_or(Error(Errno::EFAULT))?;
        if page.cow && access & 2 != 0 {
            let frame = new_frame()?;
            let mut bytes = [0; PAGE];
            page.frame.read_bytes(0, &mut bytes)?;
            frame.write_bytes(0, &bytes)?;
            page.frame = frame;
            page.cow = false;
        }
        if page.cow {
            prot &= !2;
        }
        let frame = page.frame.clone();
        self.map_page(base, &frame, prot)?;
        Ok(frame)
    }

    /// Replaces the translation of one page.
    fn map_page(&self, base: usize, frame: &UFrame, prot: u8) -> Result<()> {
        if base % PAGE != 0 || base >= TOP {
            return_errno!(EFAULT);
        }
        let guard = ostd::task::disable_preempt();
        let mut cursor = self.space.cursor_mut(&guard, &(base..base + PAGE))?;
        cursor.unmap(PAGE);
        cursor.flusher().dispatch_tlb_flush();
        cursor.flusher().sync_tlb_flush();
        cursor.jump(base)?;
        cursor.map(
            frame.clone(),
            PageProperty::new_user(
                PageFlags::from_bits_truncate(prot) | PageFlags::ACCESSED | PageFlags::DIRTY,
                CachePolicy::Writeback,
            ),
        );
        Ok(())
    }

    /// Switches this CPU to the address space.
    ///
    /// Trusted: Flux cannot give a contract to a method whose receiver is `&Arc<Self>`. OSTD's
    /// function needs its per-CPU data to be initialized, and frees no kernel object of ours.
    #[cfg_attr(flux, flux::trusted)]
    #[cfg_attr(flux, flux::no_panic)]
    pub fn activate(&self, guard: &ostd::irq::DisabledLocalIrqGuard) {
        self.space.activate(guard);
    }

    pub fn fault(&self, addr: usize, access: u8) -> Result<()> {
        self.resolve(&mut self.inner.lock(), addr, access)
            .map(|_| ())
    }

    pub fn validate(&self, addr: usize, length: usize, access: u8) -> Result<()> {
        let end = addr
            .checked_add(length)
            .filter(|end| *end <= TOP)
            .ok_or(Error(Errno::EFAULT))?;
        let mut memory = self.inner.lock();
        let mut at = addr;
        while at < end {
            self.resolve(&mut memory, at, access)
                .map_err(|_| Error(Errno::EFAULT))?;
            at = (at & !(PAGE - 1)) + PAGE;
        }
        Ok(())
    }

    pub fn read(&self, addr: usize, bytes: &mut [u8]) -> Result<()> {
        let mut memory = self.inner.lock();
        let end = addr
            .checked_add(bytes.len())
            .filter(|end| *end <= TOP)
            .ok_or(Error(Errno::EFAULT))?;
        let mut at = addr;
        while at < end {
            let n = (PAGE - at % PAGE).min(end - at);
            self.resolve(&mut memory, at, 1)
                .map_err(|_| Error(Errno::EFAULT))?
                .read_bytes(at % PAGE, &mut bytes[at - addr..at - addr + n])?;
            at += n;
        }
        Ok(())
    }

    pub fn write(&self, addr: usize, bytes: &[u8]) -> Result<()> {
        let mut memory = self.inner.lock();
        let end = addr
            .checked_add(bytes.len())
            .filter(|end| *end <= TOP)
            .ok_or(Error(Errno::EFAULT))?;
        let mut at = addr;
        while at < end {
            let n = (PAGE - at % PAGE).min(end - at);
            self.resolve(&mut memory, at, 2)
                .map_err(|_| Error(Errno::EFAULT))?
                .write_bytes(at % PAGE, &bytes[at - addr..at - addr + n])?;
            at += n;
        }
        Ok(())
    }

    pub fn load<T: Pod>(&self, addr: usize) -> Result<T> {
        let mut value = T::new_zeroed();
        match self.read(addr, value.as_mut_bytes()) {
            Ok(()) => Ok(value),
            Err(error) => Err(error),
        }
    }

    pub fn store<T: Pod>(&self, addr: usize, value: &T) -> Result<()> {
        self.write(addr, value.as_bytes())
    }

    /// Reads each mapped page once, stopping at NUL before probing another page.
    pub fn string(&self, addr: usize) -> Result<String> {
        let mut bytes = Vec::new();
        while bytes.len() < 4096 {
            let at = addr.checked_add(bytes.len()).ok_or(Error(Errno::EFAULT))?;
            let count = (PAGE - at % PAGE).min(4096 - bytes.len());
            let mut chunk = vec![0; count];
            self.read(at, &mut chunk)?;
            if let Some(end) = chunk.iter().position(|b| *b == 0) {
                bytes.extend_from_slice(chunk.get(..end).ok_or(Error(Errno::EFAULT))?);
                return String::from_utf8(bytes).map_err(|_| Error(Errno::EINVAL));
            }
            bytes.extend_from_slice(&chunk);
        }
        return_errno!(ENAMETOOLONG);
    }

    /// Changes the heap atomically with respect to other VMA operations.
    pub fn resize_brk(&self, end: usize) -> usize {
        let mut memory = self.inner.lock();
        let old = memory.brk;
        if end < memory.heap || end >= TOP {
            return old;
        }
        let (Ok(start_page), Ok(end_page)) = (round(old), round(end)) else {
            return old;
        };
        if end_page > start_page {
            if memory
                .areas
                .range(..end_page)
                .any(|(_, area)| area.end > start_page)
            {
                return old;
            }
            memory.areas.insert(
                start_page,
                Vma {
                    end: end_page,
                    prot: 3,
                    may_write: true,
                    file: None,
                    offset: 0,
                    shared: false,
                },
            );
            memory.merge();
        } else if end_page < start_page
            && self
                .remove_locked(&mut memory, end_page, start_page)
                .is_err()
        {
            return old;
        }
        memory.brk = end;
        end
    }

    pub fn remap(
        &self,
        old: usize,
        old_len: usize,
        new_len: usize,
        flags: usize,
        new: usize,
    ) -> Result<usize> {
        if flags & MREMAP_DONTUNMAP != 0 && (flags & MREMAP_MAYMOVE == 0 || old_len != new_len) {
            return_errno!(EINVAL);
        }
        let old_len = round(old_len).map_err(|_| Error(Errno::EINVAL))?;
        let new_len = round(new_len).map_err(|_| Error(Errno::EINVAL))?;
        if old % PAGE != 0
            || new_len == 0
            || flags & !7 != 0
            || flags & MREMAP_FIXED != 0
                && (flags & MREMAP_MAYMOVE == 0
                    || new % PAGE != 0
                    || new.checked_add(new_len).is_none_or(|end| end > TOP))
        {
            return_errno!(EINVAL);
        }
        if new_len > TOP - old.min(TOP) {
            return Err(Error(if flags & MREMAP_MAYMOVE != 0 {
                Errno::ENOMEM
            } else {
                Errno::EINVAL
            }));
        }
        let old_end = old
            .checked_add(old_len)
            .filter(|v| *v <= TOP)
            .ok_or(Error(Errno::EINVAL))?;
        let mut memory = self.inner.lock();
        let (&base, area) = memory
            .areas
            .range(..=old)
            .next_back()
            .filter(|(_, a)| a.end > old)
            .ok_or(Error(Errno::EFAULT))?;
        let mut area = area.clone();
        area.offset += old - base;
        if old_len == 0 && !area.shared {
            return_errno!(EINVAL);
        }
        if old_end > area.end {
            return_errno!(EFAULT);
        }
        let end = old
            .checked_add(new_len)
            .filter(|v| *v <= TOP)
            .ok_or(Error(Errno::ENOMEM))?;
        if flags & (MREMAP_FIXED | MREMAP_DONTUNMAP) == 0 && new_len <= old_len {
            self.remove_locked(&mut memory, end, old_end)?;
            return Ok(old);
        }
        let occupied = memory
            .areas
            .range(..end)
            .any(|(&b, a)| b < end && a.end > old_end && b >= old_end)
            || area.end > old_end;
        if flags & (MREMAP_FIXED | MREMAP_DONTUNMAP) == 0 && !occupied {
            memory.split(old);
            memory.areas.get_mut(&old).ok_or(Error(Errno::EFAULT))?.end = end;
            return Ok(old);
        }
        if flags & MREMAP_MAYMOVE == 0 {
            return_errno!(ENOMEM);
        }
        let mut destination = new;
        if flags & MREMAP_FIXED == 0 {
            destination = 0x100000000;
            for (&base, area) in &memory.areas {
                if area.end <= destination {
                    continue;
                }
                if base >= destination.saturating_add(new_len) {
                    break;
                }
                destination = area.end;
            }
        }
        let new_end = destination
            .checked_add(new_len)
            .filter(|v| *v <= TOP)
            .ok_or(Error(Errno::ENOMEM))?;
        if destination < PAGE || destination < old_end && old < new_end {
            return_errno!(EINVAL);
        }
        self.remove_locked(&mut memory, destination, new_end)?;
        let kept = old_end.min(old + new_len);
        let mut pages = Vec::new();
        for (&at, page) in memory.pages.range(old..) {
            if at >= kept {
                break;
            }
            pages.push((destination + at - old, page.clone()));
        }
        if old_len != 0 {
            if flags & MREMAP_DONTUNMAP != 0 {
                memory
                    .pages
                    .retain(|addr, _| *addr < old || *addr >= old_end);
                self.clear_pt(old, old_end)?;
            } else {
                self.remove_locked(&mut memory, old, old_end)?;
            }
        }
        area.end = new_end;
        memory.areas.insert(destination, area);
        for (at, page) in pages {
            memory.pages.insert(at, page);
        }
        Ok(destination)
    }

    pub fn atomic_word(&self, addr: usize, exchange: Option<(u32, u32)>) -> Result<u32> {
        use ostd::mm::io::util::HasVmReaderWriter;
        if addr % 4 != 0 {
            return_errno!(EINVAL);
        }
        let mut memory = self.inner.lock();
        let page = self.resolve(&mut memory, addr, if exchange.is_some() { 3 } else { 1 })?;
        let mut reader = page.reader().to_fallible();
        reader.skip(addr % PAGE);
        if let Some((old, new)) = exchange {
            let mut writer = page.writer().to_fallible();
            writer.skip(addr % PAGE);
            Ok(writer.atomic_compare_exchange(&reader, old, new)?.0)
        } else {
            Ok(reader.atomic_load()?)
        }
    }

    /// Shared futexes use the backing inode and byte offset as their identity.
    pub fn futex_key(&self, addr: usize, private: bool) -> Result<(usize, usize)> {
        if addr % 4 != 0 {
            return_errno!(EINVAL);
        }
        let memory = self.inner.lock();
        let (&base, area) = memory
            .areas
            .range(..=addr)
            .next_back()
            .filter(|(_, a)| a.end > addr)
            .ok_or(Error(Errno::EFAULT))?;
        if !private
            && area.shared
            && let Some(node) = &area.file
        {
            return Ok((node.ino as usize, area.offset + addr - base));
        }
        Ok((self as *const Self as usize, addr))
    }

    pub fn fork(&self) -> Result<Arc<Self>> {
        let child = Self::new();
        let mut parent = self.inner.lock();
        let mut memory = child.inner.lock();
        memory.exe = parent.exe.clone();
        memory.cmdline = parent.cmdline.clone();
        memory.areas = parent.areas.clone();
        memory.brk = parent.brk;
        memory.heap = parent.heap;
        let areas = parent.areas.clone();
        for (&addr, page) in parent.pages.iter_mut() {
            if !areas
                .range(..=addr)
                .next_back()
                .ok_or(Error(Errno::EFAULT))?
                .1
                .shared
            {
                page.cow = true;
            }
        }
        memory.pages = parent.pages.clone();
        // Read-only and shared translations remain valid after a COW fork.
        for (&base, area) in &parent.areas {
            if !area.shared && area.prot & PROT_WRITE != 0 {
                self.clear_pt(base, area.end)?;
            }
        }
        drop(memory);
        Ok(child)
    }
}

impl Memory {
    fn merge(&mut self) {
        let mut last = None;
        let keys: Vec<_> = self.areas.keys().copied().collect();
        for start in keys {
            if let Some(previous) = last {
                let Some(left) = self.areas.get(&previous) else {
                    last = Some(start);
                    continue;
                };
                let Some(right) = self.areas.get(&start) else {
                    continue;
                };
                let same_file = match (&left.file, &right.file) {
                    (None, None) => true,
                    (Some(a), Some(b)) => {
                        Arc::ptr_eq(a, b) && left.offset + start - previous == right.offset
                    }
                    _ => false,
                };
                if left.end == start
                    && left.prot == right.prot
                    && left.may_write == right.may_write
                    && left.shared == right.shared
                    && same_file
                {
                    if let Some(right) = self.areas.remove(&start) {
                        if let Some(left) = self.areas.get_mut(&previous) {
                            left.end = right.end;
                        } else {
                            self.areas.insert(start, right);
                        }
                    }
                    continue;
                }
            }
            last = Some(start);
        }
    }

    fn split(&mut self, point: usize) {
        if let Some((&start, area)) = self.areas.range(..point).next_back() {
            if area.end > point {
                let mut tail = area.clone();
                tail.offset += point - start;
                if let Some(left) = self.areas.get_mut(&start) {
                    left.end = point;
                    self.areas.insert(point, tail);
                }
            }
        }
    }
}
