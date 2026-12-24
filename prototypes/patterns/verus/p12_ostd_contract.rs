// P12: OSTD API preconditions at a ring-buffer boundary.
// Sources: kernel/libs/ring-buffer/src/lib.rs:318-338,390-396;
// ostd/src/mm/io/mod.rs:167-173,427-443,607-617.
// Power-of-two capacity bounds the masked offset, and a write of at most capacity
// items splits at the physical end. A nonempty read has at least one item left.
// Verification needs cross-crate Result contracts and cursor bounds; this model
// specializes ring items to u8 and uses eight bytes instead of allocated frames.
#![allow(dead_code, unused)]
#![cfg_attr(verus_keep_ghost, feature(proc_macro_hygiene))]
#![crate_type = "lib"]
#[cfg(verus_keep_ghost)]
use vstd::prelude::*;
// Refactor: exclusive &mut access replaces RefCell in this closed client.

#[derive(Debug)]
#[cfg_attr(verus_keep_ghost, verus_verify)]
struct Error;
#[cfg_attr(verus_keep_ghost, verus_verify)]
struct Segment([u8; 8]);
#[cfg_attr(verus_keep_ghost, verus_verify)]
impl Segment {
    #[cfg_attr(verus_keep_ghost, verus_spec(r => ensures
        r is Ok <==> offset <= 8 && buf.len() <= 8 - offset,
    ))]
    fn write_slice(&mut self, offset: usize, buf: &[u8]) -> Result<(), Error> {
        if offset > 8 || buf.len() > 8 - offset {
            return Err(Error);
        }
        self.0[offset..offset + buf.len()].copy_from_slice(buf);
        Ok(())
    }
}
#[cfg_attr(verus_keep_ghost, verus_verify)]
struct VmReader<'a> {
    remaining: &'a [u8],
}
#[cfg_attr(verus_keep_ghost, verus_verify)]
impl<'a> VmReader<'a> {
    #[cfg_attr(verus_keep_ghost, verus_spec(r => requires count <= old(self).remaining.len()
        ensures r.remaining.len() == old(self).remaining.len() - count))]
    fn skip(&mut self, count: usize) -> &mut Self {
        assert!(count <= self.remaining.len());
        self.remaining = &self.remaining[count..];
        self
    }
    #[cfg_attr(verus_keep_ghost, verus_spec(r => ensures r is Ok <==> old(self).remaining.len() > 0))]
    fn read_val(&mut self) -> Result<u8, Error> {
        let (&value, rest) = self.remaining.split_first().ok_or(Error)?;
        self.remaining = rest;
        Ok(value)
    }
}

#[cfg_attr(verus_keep_ghost, verus_verify)]
#[cfg(not(bad_only))]
mod good {
    #[cfg(verus_keep_ghost)]
    use vstd::prelude::*;

    use super::*;
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn push_slice(segment: &mut Segment, tail: usize, items: &[u8]) -> Option<()> {
        if items.len() > 8 {
            return None;
        }
        let offset = tail & 7;
        #[cfg(verus_keep_ghost)]
        proof! { assert(tail & 7 < 8) by(bit_vector); }
        if offset + items.len() > 8 {
            segment.write_slice(offset, &items[..8 - offset]).unwrap();
            segment.write_slice(0, &items[8 - offset..]).unwrap();
        } else {
            segment.write_slice(offset, items).unwrap();
        }
        Some(())
    }
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn pop(segment: &Segment, head: usize) -> u8 {
        let bytes = &segment.0;
        let mut reader = VmReader { remaining: &*bytes };
        #[cfg(verus_keep_ghost)]
        proof! { assert(head & 7 < 8) by(bit_vector); }
        let reader = reader.skip(head & 7);
        reader.read_val().unwrap()
    }
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn client(tail: usize, items: &[u8]) -> Option<u8> {
        let mut segment = Segment([0; 8]);
        push_slice(&mut segment, tail, items)?;
        if items.is_empty() {
            return None;
        }
        Some(pop(&segment, tail))
    }
}

#[cfg(any(test, bad_all, bad_case))]
#[cfg_attr(verus_keep_ghost, verus_verify)]
mod bad {
    #[cfg(verus_keep_ghost)]
    use vstd::prelude::*;

    use super::*;
    // BAD: a contiguous write crosses the segment end without wrap splitting.
    #[cfg(any(test, bad_all, bad_no_split))]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn no_split(tail: usize, items: &[u8]) {
        Segment([0; 8]).write_slice(tail & 7, items).unwrap();
    }
    // BAD: skip permits exactly the end, but read_val then returns Err.
    #[cfg(any(test, bad_all, bad_empty_reader))]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn empty_reader() -> u8 {
        let mut reader = VmReader { remaining: &[0; 8] };
        let reader = reader.skip(8);
        reader.read_val().unwrap()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn wrapped_io() {
        assert_eq!(good::client(usize::MAX, &[9; 8]), Some(9));
        assert_eq!(good::client(0, &[]), None);
        assert_eq!(good::client(0, &[0; 9]), None);
    }
    #[test]
    #[should_panic]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn crosses_end() {
        bad::no_split(7, &[1, 2]);
    }
    #[test]
    #[should_panic]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn read_past_end() {
        bad::empty_reader();
    }
}
