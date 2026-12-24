// P16: Closures and iterator adaptors.
// Sources: kernel/core/src/fs/initramfs.rs:250-276, especially 267 and 270.
// position(...).unwrap() is safe only when the searched suffix contains a NUL.
// The real parser assumes a valid boot image and does not validate this fact;
// this model's producer explicitly appends the terminator before parsing.
// Verification needs an existential iterator witness and closure index contracts.
#![allow(dead_code, unused)]
#![crate_type = "lib"]

#[cfg(not(target_pointer_width = "64"))]
compile_error!("P16 slice-layout precondition is for a 64-bit target");
extern crate flux_alloc;
extern crate flux_core;

#[cfg(not(flux_bad))]
mod good {
    // Malformed boot images should return a parse error. This model uses None;
    // the producer below always appends a NUL, so its client results are unchanged.
    fn strip_name(buf: &[u8]) -> Option<&[u8]> {
        if buf.len() < 10 {
            return None;
        }
        let mut pos = 10;
        while pos < buf.len() {
            if buf[pos] == 0 {
                return Some(&buf[pos + 1..]);
            }
            pos += 1;
        }
        None
    }
    // ASSUMPTION: these concrete u8 Vec operations preserve contents and length,
    // cannot panic with at most 4107 bytes, and allocation succeeds. No NUL
    // existence axiom is supplied to the parser; it validates the image itself.
    #[flux::trusted]
    #[flux::no_panic]
    #[flux::sig(fn(name: &[u8]{n: n <= 4096}) -> Vec<u8>)]
    fn build_image(name: &[u8]) -> Vec<u8> {
        let mut image = vec![0u8; 10];
        image[3] = 0x08;
        image.extend_from_slice(name);
        image.push(0);
        image
    }
    pub fn client(name: &[u8]) -> Option<usize> {
        if name.len() > 4096 {
            return None;
        }
        let image = build_image(name);
        Some(strip_name(&image)?.len())
    }
    // ASSUMPTION: primitive u64 push preserves length and cannot panic below
    // Vec's isize::MAX byte-capacity limit, with successful allocation.
    #[flux::trusted]
    #[flux::no_panic]
    #[flux::sig(fn(v: &mut Vec<u64>[@n], u64) requires n < isize::MAX / 8 ensures v: Vec<u64>[n+1])]
    fn push(v: &mut Vec<u64>, value: u64) {
        v.push(value);
    }
    // This bound is a Rust slice-validity fact on this 64-bit target, not a new
    // runtime restriction: a valid &[usize] cannot exceed isize::MAX total bytes.
    #[flux::sig(fn(&[u64], indices: &[usize]{n: n <= isize::MAX / 8}) -> Option<Vec<u64>>)]
    pub fn table_client(table: &[u64], indices: &[usize]) -> Option<Vec<u64>> {
        let mut output = Vec::new();
        let mut i = 0;
        while i < indices.len() {
            let index = indices[i];
            if index >= table.len() {
                return None;
            }
            push(&mut output, table[index]);
            i += 1;
        }
        Some(output)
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
