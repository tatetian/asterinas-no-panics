// P12: OSTD API preconditions at a ring-buffer boundary.
// Sources: kernel/libs/ring-buffer/src/lib.rs:318-338,390-396;
// ostd/src/mm/io/mod.rs:167-173,427-443,607-617.
// Power-of-two capacity bounds the masked offset, and a write of at most capacity
// items splits at the physical end. A nonempty read has at least one item left.
// Verification needs cross-crate Result contracts and cursor bounds; this model
// specializes ring items to u8 and uses eight bytes instead of allocated frames.
#![allow(dead_code, unused)]
#![crate_type = "lib"]
use std::cell::RefCell;

#[derive(Debug)]
struct Error;
struct Segment(RefCell<[u8; 8]>);
impl Segment {
    fn write_slice(&self, offset: usize, buf: &[u8]) -> Result<(), Error> {
        if offset > 8 || buf.len() > 8 - offset {
            return Err(Error);
        }
        self.0.borrow_mut()[offset..offset + buf.len()].copy_from_slice(buf);
        Ok(())
    }
}
struct VmReader<'a> {
    remaining: &'a [u8],
}
impl<'a> VmReader<'a> {
    fn skip(&mut self, count: usize) -> &mut Self {
        assert!(count <= self.remaining.len());
        self.remaining = &self.remaining[count..];
        self
    }
    fn read_val(&mut self) -> Result<u8, Error> {
        let (&value, rest) = self.remaining.split_first().ok_or(Error)?;
        self.remaining = rest;
        Ok(value)
    }
}

mod good {
    use super::*;
    fn push_slice(segment: &Segment, tail: usize, items: &[u8]) -> Option<()> {
        if items.len() > 8 {
            return None;
        }
        let offset = tail & 7;
        if offset + items.len() > 8 {
            segment.write_slice(offset, &items[..8 - offset]).unwrap();
            segment.write_slice(0, &items[8 - offset..]).unwrap();
        } else {
            segment.write_slice(offset, items).unwrap();
        }
        Some(())
    }
    fn pop(segment: &Segment, head: usize) -> u8 {
        let bytes = segment.0.borrow();
        let mut reader = VmReader { remaining: &*bytes };
        reader.skip(head & 7);
        reader.read_val().unwrap()
    }
    pub fn client(tail: usize, items: &[u8]) -> Option<u8> {
        let segment = Segment(RefCell::new([0; 8]));
        push_slice(&segment, tail, items)?;
        if items.is_empty() {
            return None;
        }
        Some(pop(&segment, tail))
    }
}

mod bad {
    use super::*;
    // BAD: a contiguous write crosses the segment end without wrap splitting.
    pub fn no_split(tail: usize, items: &[u8]) {
        Segment(RefCell::new([0; 8]))
            .write_slice(tail & 7, items)
            .unwrap();
    }
    // BAD: skip permits exactly the end, but read_val then returns Err.
    pub fn empty_reader() -> u8 {
        let mut reader = VmReader { remaining: &[0; 8] };
        reader.skip(8);
        reader.read_val().unwrap()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn wrapped_io() {
        assert_eq!(good::client(usize::MAX, &[9; 8]), Some(9));
        assert_eq!(good::client(0, &[]), None);
        assert_eq!(good::client(0, &[0; 9]), None);
    }
    #[test]
    #[should_panic]
    fn crosses_end() {
        bad::no_split(7, &[1, 2]);
    }
    #[test]
    #[should_panic]
    fn read_past_end() {
        bad::empty_reader();
    }
}
