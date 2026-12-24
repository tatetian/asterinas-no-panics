// P04: Division, modulo, and ilog2 of nonzero constructed values.
// Sources: kernel/core/src/fs/fs_impls/ext2/super_block.rs:152-159,196-226,459-465.
// Superblock validation rejects zero group sizes and fixes the block size at
// 4096, so later divisions cannot divide by zero. ilog2 models the same nonzero
// obligation (the actual superblock uses trailing_zeros for its size shift).
// Verification needs constructor invariants propagated to arithmetic clients.
#![allow(dead_code, unused)]
#![crate_type = "lib"]

extern crate flux_alloc;
extern crate flux_core;

#[cfg(not(flux_bad))]
mod good {
    struct SuperBlock {
        #[flux::field(u32{v: v > 0})]
        blocks_per_group: u32,
        #[flux::field(u32{v: v > 0})]
        block_size: u32,
    }

    impl SuperBlock {
        fn new(log_size: u32, group: u32) -> Option<Self> {
            if log_size != 2 || group == 0 || group > 4096 * 8 {
                return None;
            }
            Some(Self {
                blocks_per_group: group,
                block_size: 4096,
            })
        }

        fn locate(&self, block: u64) -> (u64, u64, u32) {
            (
                block / self.blocks_per_group as u64,
                block % self.blocks_per_group as u64,
                self.block_size.ilog2(),
            )
        }
    }

    pub fn client(log_size: u32, group: u32, block: u64) -> Option<(u64, u64, u32)> {
        Some(SuperBlock::new(log_size, group)?.locate(block))
    }
}

#[cfg(not(flux_good))]
mod bad {
    // BAD: a zero group size reaches the division without constructor validation.
    #[cfg(any(not(flux_one_bad), flux_bad_unvalidated_group))]
    pub fn unvalidated_group(group: u32, block: u64) -> u64 {
        block / group as u64
    }

    // BAD: a zero block size has no integer base-two logarithm.
    #[cfg(any(not(flux_one_bad), flux_bad_unvalidated_size))]
    pub fn unvalidated_size(block_size: u32) -> u32 {
        block_size.ilog2()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn validated_geometry() {
        assert_eq!(good::client(2, 8, 17), Some((2, 1, 12)));
        assert_eq!(good::client(2, 0, 17), None);
        assert_eq!(good::client(u32::MAX, 1, 0), None);
        assert_eq!(good::client(2, 1, u64::MAX), Some((u64::MAX, 0, 12)));
    }
    #[test]
    #[should_panic]
    fn zero_group() {
        bad::unvalidated_group(0, 1);
    }
    #[test]
    #[should_panic]
    fn zero_size() {
        bad::unvalidated_size(0);
    }
}

// ASSUMPTION: u32::ilog2 is panic-free exactly for positive inputs.
// Its implementation is external; this is a library contract, not a trusted caller.
extern crate flux_attrs;
#[flux_attrs::extern_spec]
impl u32 {
    #[flux::no_panic]
    #[flux::sig(fn(u32{v: v > 0}) -> u32)]
    fn ilog2(self) -> u32;
}
