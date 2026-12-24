// P16: Closures and iterator adaptors.
// Sources: kernel/core/src/fs/initramfs.rs:250-276, especially 267 and 270.
// position(...).unwrap() is safe only when the searched suffix contains a NUL.
// The real parser assumes a valid boot image and does not validate this fact;
// this model's producer explicitly appends the terminator before parsing.
// Verification needs an existential iterator witness and closure index contracts.
#![allow(dead_code, unused)]
#![crate_type = "lib"]

extern crate flux_alloc;
extern crate flux_core;

#[cfg(not(flux_bad))]
mod good {
    #[flux::sig(fn(buf: &[u8]{n: n >= 10}) -> &[u8])]
    fn strip_name(buf: &[u8]) -> &[u8] {
        let mut pos = 10;
        pos += buf[pos..].iter().position(|&b| b == 0).unwrap() + 1;
        &buf[pos..]
    }
    // A trusted boot-image producer, not a claim that the real parser validates.
    pub fn client(name: &[u8]) -> Option<usize> {
        if name.len() > 4096 {
            return None;
        }
        let mut image = vec![0u8; 10];
        image[3] = 0x08;
        image.extend_from_slice(name);
        image.push(0);
        Some(strip_name(&image).len())
    }
    #[flux::sig(fn(table: &[u64][@n], indices: &[usize{v: v < n}]) -> Vec<u64>)]
    fn gather(table: &[u64], indices: &[usize]) -> Vec<u64> {
        indices.iter().map(|i| table[*i]).collect()
    }
    pub fn table_client(table: &[u64], indices: &[usize]) -> Option<Vec<u64>> {
        if indices.iter().any(|&i| i >= table.len()) {
            return None;
        }
        Some(gather(table, indices))
    }
}

#[cfg(not(flux_good))]
mod bad {
    // BAD: a well-sized header can still lack a terminator in the searched suffix.
    #[cfg(any(not(flux_one_bad), flux_bad_missing_terminator))]
    pub fn missing_terminator(buf: &[u8]) -> Option<usize> {
        if buf.len() < 10 {
            return None;
        }
        Some(buf[10..].iter().position(|&b| b == 0).unwrap())
    }
    // BAD: iterator construction does not validate the indices used by its closure.
    #[cfg(any(not(flux_one_bad), flux_bad_unchecked_map))]
    pub fn unchecked_map(table: &[u64], indices: &[usize]) -> Vec<u64> {
        indices.iter().map(|i| table[*i]).collect()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn witnesses_and_closures() {
        assert_eq!(good::client(b"init"), Some(0));
        assert_eq!(good::client(b"a\0b"), Some(2));
        assert_eq!(good::table_client(&[3, 7], &[1, 0]), Some(vec![7, 3]));
        assert_eq!(good::table_client(&[], &[usize::MAX]), None);
    }
    #[test]
    #[should_panic]
    fn absent_nul() {
        bad::missing_terminator(&[1; 10]);
    }
    #[test]
    #[should_panic]
    fn closure_bounds() {
        bad::unchecked_map(&[1], &[1]);
    }
}
