#!/usr/bin/env python3
from pathlib import Path
import difflib
OUT=Path(__file__).resolve().parent.parent
MAIN=Path('/root/no-panic-tools/aster-exp2')
SCRATCH=Path('/root/no-panic-tools/aster-exp2-negative')
rel='kernel/libs/ring-buffer/src/lib.rs'
s=(MAIN/rel).read_text()
a=s.index('    pub fn new(capacity: usize) -> Self {')
b=s.index('\n    /// Splits', a)
new='''    pub fn new(capacity: usize) -> Result<Self, ostd::Error> {
        let valid_capacity = capacity.is_power_of_two();
        if !valid_capacity || Self::T_SIZE == 0 {
            return Err(ostd::Error::InvalidArgs);
        }
        assert!(valid_capacity, "capacity must be a power of two");

        let bytes = match capacity.checked_mul(Self::T_SIZE) {
            Some(bytes) => bytes,
            None => return Err(ostd::Error::Overflow),
        };
        let nframes = bytes.div_ceil(PAGE_SIZE);
        // Layout::from_size_align requires the rounded byte size to fit isize.
        if nframes == 0 || nframes > (isize::MAX as usize) / PAGE_SIZE {
            return Err(ostd::Error::InvalidArgs);
        }
        let segment = match FrameAllocOptions::new().zeroed(false).alloc_segment(nframes) {
            Ok(segment) => segment,
            Err(err) => return Err(err),
        };

        Ok(Self {
            segment,
            capacity,
            tail: AtomicUsize::new(0),
            head: AtomicUsize::new(0),
            phantom: PhantomData,
        })
    }
'''
s=s[:a]+new+s[b:]
s=s.replace('    /// Panics if `capacity` is not a power of two.', '    /// Returns an error for invalid capacity, zero-sized items, size overflow,\n    /// or allocation failure. Requires an initialized OSTD frame allocator.').replace('    /// # Panics\n    ///\n    /// Returns an error', '    /// # Errors\n    ///\n    /// Returns an error')
(SCRATCH/rel).write_text(s)
(OUT/'proposals').mkdir(exist_ok=True)
(OUT/'proposals/ring-buffer-fallible.patch').write_text(''.join(difflib.unified_diff((MAIN/rel).read_text().splitlines(True),s.splitlines(True),fromfile='a/'+rel,tofile='b/'+rel)))
print('scratch proposal created')
