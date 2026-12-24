// P13: Explicit assertion of a caller obligation.
// Sources: kernel/core/src/fs/fs_impls/ramfs/fs.rs:476-489;
// kernel/core/src/process/execve.rs:278-300 (lifecycle counterpart).
// Ramfs reserves indices zero and one for dot entries; callers exclude those
// before removing ordinary children. The internal assert documents that caller
// obligation, while an absent ordinary entry returns None without panicking.
// Verification needs interprocedural preconditions, not an assumed-safe assert.
#![allow(dead_code, unused)]
#![crate_type = "lib"]
const NUM_SPECIAL_ENTRIES: usize = 2;

struct Children(Vec<Option<u64>>);
impl Children {
    fn remove(&mut self, index: usize) -> Option<u64> {
        self.0.get_mut(index)?.take()
    }
}

mod good {
    use super::*;
    fn remove_entry(children: &mut Children, index: usize) -> Option<u64> {
        assert!(index >= NUM_SPECIAL_ENTRIES);
        children.remove(index - NUM_SPECIAL_ENTRIES)
    }
    pub fn client(entries: &[u64], index: usize) -> Option<u64> {
        if index < NUM_SPECIAL_ENTRIES {
            return None;
        }
        let mut children = Children(entries.iter().copied().map(Some).collect());
        remove_entry(&mut children, index)
    }
}

mod bad {
    use super::*;
    // BAD: raw index zero/one reaches the internal assertion unchecked.
    pub fn missing_check(index: usize) -> Option<u64> {
        let mut children = Children(vec![Some(7)]);
        assert!(index >= NUM_SPECIAL_ENTRIES);
        children.remove(index - NUM_SPECIAL_ENTRIES)
    }
    // BAD: rejecting only zero still admits the special parent entry at one.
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
    fn ordinary_and_special_entries() {
        assert_eq!(good::client(&[7], 2), Some(7));
        assert_eq!(good::client(&[7], 1), None);
        assert_eq!(good::client(&[], usize::MAX), None);
    }
    #[test]
    #[should_panic]
    fn dot_entry() {
        bad::missing_check(0);
    }
    #[test]
    #[should_panic]
    fn parent_entry() {
        bad::partial_check(1);
    }
}
