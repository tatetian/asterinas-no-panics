// P04: Division, modulo, and ilog2 of nonzero constructed values.
// Sources: kernel/core/src/fs/fs_impls/ext2/super_block.rs:152-159,196-226,459-465.
// Superblock validation rejects zero group sizes and fixes the block size at
// 4096, so later divisions cannot divide by zero. ilog2 models the same nonzero
// obligation (the actual superblock uses trailing_zeros for its size shift).
// Verification needs constructor invariants propagated to arithmetic clients.
#![allow(dead_code, unused)]
#![cfg_attr(verus_keep_ghost, feature(proc_macro_hygiene))]
#![crate_type = "lib"]
#[cfg(verus_keep_ghost)]
use vstd::prelude::*;

#[cfg_attr(verus_keep_ghost, verus_verify)]
// TRUST: ilog2 cannot panic on a positive u32; result value is left unspecified.
#[cfg(verus_keep_ghost)]
verus! { pub assume_specification [u32::ilog2](x: u32) -> u32 requires x > 0; }
#[cfg(not(bad_only))]
mod good {
    #[cfg(verus_keep_ghost)]
    use vstd::prelude::*;
    #[cfg_attr(verus_keep_ghost, verus_verify)]
    struct SuperBlock {
        blocks_per_group: u32,
        block_size: u32,
    }

    #[cfg_attr(verus_keep_ghost, verus_verify)]
    impl SuperBlock {
        #[cfg_attr(verus_keep_ghost, verus_spec(r => ensures r is Some ==> (r->0.blocks_per_group > 0 && r->0.block_size > 0)))]
        fn new(log_size: u32, group: u32) -> Option<Self> {
            if log_size != 2 || group == 0 || group > 4096 * 8 {
                return None;
            }
            Some(Self {
                blocks_per_group: group,
                block_size: 4096,
            })
        }

        #[cfg_attr(verus_keep_ghost, verus_spec(requires self.blocks_per_group > 0, self.block_size > 0))]
        fn locate(&self, block: u64) -> (u64, u64, u32) {
            (
                block / self.blocks_per_group as u64,
                block % self.blocks_per_group as u64,
                self.block_size.ilog2(),
            )
        }
    }

    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn client(log_size: u32, group: u32, block: u64) -> Option<(u64, u64, u32)> {
        Some(SuperBlock::new(log_size, group)?.locate(block))
    }
}

#[cfg(any(test, bad_all, bad_case))]
#[cfg_attr(verus_keep_ghost, verus_verify)]
mod bad {
    #[cfg(verus_keep_ghost)]
    use vstd::prelude::*;
    // BAD: a zero group size reaches the division without constructor validation.
    #[cfg(any(test, bad_all, bad_unvalidated_group))]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn unvalidated_group(group: u32, block: u64) -> u64 {
        block / group as u64
    }

    // BAD: a zero block size has no integer base-two logarithm.
    #[cfg(any(test, bad_all, bad_unvalidated_size))]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn unvalidated_size(block_size: u32) -> u32 {
        block_size.ilog2()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn validated_geometry() {
        assert_eq!(good::client(2, 8, 17), Some((2, 1, 12)));
        assert_eq!(good::client(2, 0, 17), None);
        assert_eq!(good::client(u32::MAX, 1, 0), None);
        assert_eq!(good::client(2, 1, u64::MAX), Some((u64::MAX, 0, 12)));
    }
    #[test]
    #[should_panic]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn zero_group() {
        bad::unvalidated_group(0, 1);
    }
    #[test]
    #[should_panic]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn zero_size() {
        bad::unvalidated_size(0);
    }
}
