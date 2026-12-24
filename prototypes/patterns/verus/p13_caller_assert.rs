// P13: Explicit assertion of a caller obligation.
// Sources: kernel/core/src/fs/fs_impls/ramfs/fs.rs:476-489;
// kernel/core/src/process/execve.rs:278-300 (lifecycle counterpart).
// Ramfs reserves indices zero and one for dot entries; callers exclude those
// before removing ordinary children. The internal assert documents that caller
// obligation, while an absent ordinary entry returns None without panicking.
// Verification needs interprocedural preconditions, not an assumed-safe assert.
#![allow(dead_code, unused)]
#![cfg_attr(verus_keep_ghost, feature(proc_macro_hygiene))]
#![crate_type = "lib"]
#[cfg(verus_keep_ghost)]
use vstd::prelude::*;
#[cfg_attr(verus_keep_ghost, verus_verify)]
const NUM_SPECIAL_ENTRIES: usize = 2;

#[cfg_attr(verus_keep_ghost, verus_verify)]
struct Children(Vec<Option<u64>>);
#[cfg_attr(verus_keep_ghost, verus_verify)]
impl Children {
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn remove(&mut self, index: usize) -> Option<u64> {
        self.0.get_mut(index)?.take()
    }
}

#[cfg_attr(verus_keep_ghost, verus_verify)]
#[cfg(not(bad_only))]
mod good {
    #[cfg(verus_keep_ghost)]
    use vstd::prelude::*;

    use super::*;
    #[cfg_attr(verus_keep_ghost, verus_spec(requires index >= NUM_SPECIAL_ENTRIES))]
    fn remove_entry(children: &mut Children, index: usize) -> Option<u64> {
        assert!(index >= NUM_SPECIAL_ENTRIES);
        children.remove(index - NUM_SPECIAL_ENTRIES)
    }
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn client(entries: &[u64], index: usize) -> Option<u64> {
        if index < NUM_SPECIAL_ENTRIES {
            return None;
        }
        let mut children = Children(entries.iter().map(|x| Some(*x)).collect());
        remove_entry(&mut children, index)
    }
}

#[cfg(any(test, bad_all, bad_case))]
#[cfg_attr(verus_keep_ghost, verus_verify)]
mod bad {
    #[cfg(verus_keep_ghost)]
    use vstd::prelude::*;

    use super::*;
    // BAD: raw index zero/one reaches the internal assertion unchecked.
    #[cfg(any(test, bad_all, bad_missing_check))]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn missing_check(index: usize) -> Option<u64> {
        let mut children = Children(vec![Some(7)]);
        assert!(index >= NUM_SPECIAL_ENTRIES);
        children.remove(index - NUM_SPECIAL_ENTRIES)
    }
    // BAD: rejecting only zero still admits the special parent entry at one.
    #[cfg(any(test, bad_all, bad_partial_check))]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    pub fn partial_check(index: usize) -> Option<u64> {
        if index == 0 {
            return None;
        }
        let mut children = Children(vec![Some(7)]);
        assert!(index >= NUM_SPECIAL_ENTRIES);
        children.remove(index - NUM_SPECIAL_ENTRIES)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn ordinary_and_special_entries() {
        assert_eq!(good::client(&[7], 2), Some(7));
        assert_eq!(good::client(&[7], 1), None);
        assert_eq!(good::client(&[], usize::MAX), None);
    }
    #[test]
    #[should_panic]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn dot_entry() {
        bad::missing_check(0);
    }
    #[test]
    #[should_panic]
    #[cfg_attr(verus_keep_ghost, verus_spec)]
    fn parent_entry() {
        bad::partial_check(1);
    }
}
