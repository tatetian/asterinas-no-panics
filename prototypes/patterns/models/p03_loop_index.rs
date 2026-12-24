// P03: Loop with index arithmetic and a path invariant.
// Sources: kernel/core/src/fs/fs_impls/ext2/inode/block_manager/block_ptr_tree.rs:
// 425-445,930-983; kernel/core/src/fs/fs_impls/exfat/bitmap.rs:181-189.
// The ext2 path constructor bounds both the number of levels and each slot;
// traversal then indexes only levels below num_levels. This scaled tree keeps
// four levels and base-four indirect slots, with a separate inode-root bound.
// Verification needs loop invariants and relationships between private fields.
#![allow(dead_code, unused)]
#![crate_type = "lib"]

mod good {
    struct Path {
        slots: [usize; 4],
        depth: usize,
    }

    impl Path {
        fn new(mut block: u64) -> Option<Self> {
            if block < 2 {
                return Some(Self {
                    slots: [block as usize, 0, 0, 0],
                    depth: 1,
                });
            }
            block -= 2;
            for depth in 2..=4 {
                let capacity = 4u64.pow((depth - 1) as u32);
                if block < capacity {
                    let mut slots = [0; 4];
                    slots[0] = depth;
                    for level in (1..depth).rev() {
                        slots[level] = (block % 4) as usize;
                        block /= 4;
                    }
                    return Some(Self { slots, depth });
                }
                block -= capacity;
            }
            None
        }
    }

    fn walk(path: &Path, roots: &[u64; 5], indirect: &[u64; 4]) -> u64 {
        let mut block = roots[path.slots[0]];
        for level in 1..path.depth {
            block = indirect[path.slots[level]];
        }
        block
    }

    pub fn client(block: u64) -> Option<u64> {
        let path = Path::new(block)?;
        Some(walk(&path, &[10; 5], &[20; 4]))
    }
}

mod bad {
    // BAD: an inclusive upper bound visits slots[depth] when depth is four.
    pub fn inclusive_loop(depth: usize) -> usize {
        let slots = [0; 4];
        let mut sum = 0;
        for level in 0..=depth.min(4) {
            sum += slots[level];
        }
        sum
    }

    // BAD: a remainder modulo five can index beyond a four-entry block.
    pub fn wrong_radix(block: u64) -> u64 {
        let slot = (block % 5) as usize;
        [0; 4][slot]
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn every_path_depth() {
        assert_eq!(good::client(0), Some(10));
        for block in 2..86 {
            assert_eq!(good::client(block), Some(20));
        }
        assert_eq!(good::client(86), None);
        assert_eq!(good::client(u64::MAX), None);
    }
    #[test]
    #[should_panic]
    fn extra_level() {
        bad::inclusive_loop(4);
    }
    #[test]
    #[should_panic]
    fn extra_slot() {
        bad::wrong_radix(4);
    }
}
