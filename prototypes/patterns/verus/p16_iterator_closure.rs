// P16: Closures and iterator adaptors.
// Sources: kernel/core/src/fs/initramfs.rs:250-276, especially 267 and 270.
// position(...).unwrap() is safe only when the searched suffix contains a NUL.
// The real parser assumes a valid boot image and does not validate this fact;
// this model's producer explicitly appends the terminator before parsing.
// Verification needs an existential iterator witness and closure index contracts.
#![allow(dead_code, unused)]
#![cfg_attr(verus_keep_ghost, feature(proc_macro_hygiene))]
#![crate_type = "lib"]
#[cfg(verus_keep_ghost)]
use vstd::prelude::*;

#[cfg_attr(verus_keep_ghost, verus_verify)]
#[cfg(not(bad_only))]
mod good {
    #[cfg(verus_keep_ghost)]
    use vstd::prelude::*;
    #[cfg_attr(verus_keep_ghost, verus_spec(requires
        10 < buf.len() < usize::MAX,
        exists|i: int| 10 <= i < buf.len() && buf[i] == 0,
    ))]
    fn strip_name(buf: &[u8]) -> &[u8] {
        let mut pos = 10;
        let suffix = &buf[pos..];
        #[cfg(verus_keep_ghost)]
        proof! {
            let witness = choose|i: int| 10 <= i < buf.len() && buf[i] == 0;
            assert(suffix[witness - 10] == 0);
        }
        let found = suffix.iter().position(
            #[cfg_attr(verus_keep_ghost, verus_spec(r: bool => ensures r == (*b == 0)))]
            |b: &u8| *b == 0,
        );
        #[cfg(verus_keep_ghost)]
        proof! {
            if found is None {
                let witness = choose|i: int| 10 <= i < buf.len() && buf[i] == 0;
                assert(suffix[witness - 10] == 0);
            }
        }
        pos += found.unwrap() + 1;
        &buf[pos..]
    }
    // A trusted boot-image producer, not a claim that the real parser validates.
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn client(name: &[u8]) -> Option<usize> {
        if name.len() > 4096 {
            return None;
        }
        let mut image = vec![0u8; 10];
        image[3] = 0x08;
        image.extend_from_slice(name);
        image.push(0);
        #[cfg(verus_keep_ghost)]
        proof! { assert(image@[image.len() - 1] == 0); }
        Some(strip_name(&image).len())
    }
    #[cfg_attr(verus_keep_ghost, verus_spec(requires
        forall|i: int| 0 <= i < indices.len() ==> indices[i] < table.len(),
    ))]
    fn gather(table: &[u64], indices: &[usize]) -> Vec<u64> {
        indices
            .iter()
            .map(
                #[cfg_attr(verus_keep_ghost, verus_spec(r: u64 => requires *i < table.len()))]
                |i: &usize| table[*i],
            )
            .collect()
    }
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn table_client(table: &[u64], indices: &[usize]) -> Option<Vec<u64>> {
        if indices.iter().any(
            #[cfg_attr(verus_keep_ghost, verus_spec(r: bool => ensures r == (*i >= table.len())))]
            |i: &usize| *i >= table.len(),
        ) {
            return None;
        }
        Some(gather(table, indices))
    }
}

#[cfg(any(test, bad_all, bad_case))]
#[cfg_attr(verus_keep_ghost, verus_verify)]
mod bad {
    #[cfg(verus_keep_ghost)]
    use vstd::prelude::*;
    // BAD: a well-sized header can still lack a terminator in the searched suffix.
    #[cfg(any(test, bad_all, bad_missing_terminator))]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn missing_terminator(buf: &[u8]) -> Option<usize> {
        if buf.len() < 10 {
            return None;
        }
        Some(
            buf[10..]
                .iter()
                .position(
                    #[cfg_attr(verus_keep_ghost, verus_spec(r: bool => ensures r == (*b == 0)))]
                    |b: &u8| *b == 0,
                )
                .unwrap(),
        )
    }
    // BAD: iterator construction does not validate the indices used by its closure.
    #[cfg(any(test, bad_all, bad_unchecked_map))]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn unchecked_map(table: &[u64], indices: &[usize]) -> Vec<u64> {
        indices
            .iter()
            .map(
                #[cfg_attr(verus_keep_ghost, verus_spec(r: u64 => requires *i < table.len()))]
                |i: &usize| table[*i],
            )
            .collect()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn witnesses_and_closures() {
        assert_eq!(good::client(b"init"), Some(0));
        assert_eq!(good::client(b"a\0b"), Some(2));
        assert_eq!(good::table_client(&[3, 7], &[1, 0]), Some(vec![7, 3]));
        assert_eq!(good::table_client(&[], &[usize::MAX]), None);
    }
    #[test]
    #[should_panic]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn absent_nul() {
        bad::missing_terminator(&[1; 10]);
    }
    #[test]
    #[should_panic]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn closure_bounds() {
        bad::unchecked_map(&[1], &[1]);
    }
}
