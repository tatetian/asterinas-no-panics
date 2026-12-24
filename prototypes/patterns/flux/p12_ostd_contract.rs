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

#[cfg(not(flux_good))]
mod legacy {
    use super::*;
    #[derive(Debug)]
    pub(super) struct Error;
    pub(super) struct Segment(pub(super) RefCell<[u8; 8]>);
    impl Segment {
        pub(super) fn write_slice(&self, offset: usize, buf: &[u8]) -> Result<(), Error> {
            if offset > 8 || buf.len() > 8 - offset {
                return Err(Error);
            }
            self.0.borrow_mut()[offset..offset + buf.len()].copy_from_slice(buf);
            Ok(())
        }
    }
    pub(super) struct VmReader<'a> {
        pub(super) remaining: &'a [u8],
    }
    impl<'a> VmReader<'a> {
        pub(super) fn skip(&mut self, count: usize) -> &mut Self {
            assert!(count <= self.remaining.len());
            self.remaining = &self.remaining[count..];
            self
        }
        pub(super) fn read_val(&mut self) -> Result<u8, Error> {
            let (&value, rest) = self.remaining.split_first().ok_or(Error)?;
            self.remaining = rest;
            Ok(value)
        }
    }
}
#[cfg(not(flux_good))]
use legacy::*;

extern crate flux_alloc;
extern crate flux_core;

#[cfg(not(flux_bad))]
mod good {
    struct Segment([u8; 8]);
    impl Segment {
        #[flux::sig(fn(&mut Segment, offset: usize, buf: &[u8][@n]) -> Result<(), ()>[offset <= 8 && n <= 8 - offset])]
        fn write_slice(&mut self, offset: usize, buf: &[u8]) -> Result<(), ()> {
            if offset > 8 || buf.len() > 8 - offset {
                return Err(());
            }
            let mut i = 0;
            while i < buf.len() {
                self.0[offset + i] = buf[i];
                i += 1;
            }
            Ok(())
        }
    }
    #[flux::refined_by(n: int)]
    struct VmReader<'a> {
        #[flux::field(&[u8][n])]
        remaining: &'a [u8],
    }
    impl VmReader<'_> {
        #[flux::sig(fn(self: &mut Self[@n], count: usize{count <= n}) ensures self: Self[n - count])]
        fn skip(&mut self, count: usize) {
            assert!(count <= self.remaining.len());
            self.remaining = &self.remaining[count..];
        }
        #[flux::sig(fn(self: &mut Self[@n]) -> Result<u8, ()>[n > 0] ensures self: Self[if n > 0 { n - 1 } else { n }])]
        fn read_val(&mut self) -> Result<u8, ()> {
            let (&value, rest) = self.remaining.split_first().ok_or(())?;
            self.remaining = rest;
            Ok(value)
        }
    }
    fn push_slice(segment: &mut Segment, tail: usize, items: &[u8]) -> Option<()> {
        if items.len() > 8 {
            return None;
        }
        // Unsigned x & 7 == x % 8; division semantics are built into Flux.
        let offset = tail % 8;
        if offset + items.len() > 8 {
            segment.write_slice(offset, &items[..8 - offset]).unwrap();
            segment.write_slice(0, &items[8 - offset..]).unwrap();
        } else {
            segment.write_slice(offset, items).unwrap();
        }
        Some(())
    }
    fn pop(segment: &Segment, head: usize) -> u8 {
        let mut reader = VmReader {
            remaining: &segment.0,
        };
        reader.skip(head % 8);
        reader.read_val().unwrap()
    }
    pub fn client(tail: usize, items: &[u8]) -> Option<u8> {
        let mut segment = Segment([0; 8]);
        push_slice(&mut segment, tail, items)?;
        if items.is_empty() {
            return None;
        }
        Some(pop(&segment, tail))
    }
}

#[cfg(not(flux_good))]
mod bad {
    use super::*;
    // BAD: a contiguous write crosses the segment end without wrap splitting.
    #[cfg(any(not(flux_one_bad), flux_bad_no_split))]
    pub fn no_split(tail: usize, items: &[u8]) {
        Segment(RefCell::new([0; 8]))
            .write_slice(tail & 7, items)
            .unwrap();
    }
    // BAD: skip permits exactly the end, but read_val then returns Err.
    #[cfg(any(not(flux_one_bad), flux_bad_empty_reader))]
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
