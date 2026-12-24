#!/usr/bin/env python3
from pathlib import Path
ROOT=Path('/root/no-panic-tools/aster-exp8')
OUT=Path(__file__).resolve().parent.parent
p=ROOT/'flux-vendor/bitflags/src/public.rs';s=p.read_text()
for expr in ['self.bits() | other.bits()','self.bits() & !other.bits()','self.bits() ^ other.bits()']:
 old='self.0 = $InternalBitFlags::from_bits_retain('+expr+');'
 new='''// Replace the wrapper without dropping it, preserving mutation semantics.
                    let replacement = Self::from_bits_retain('''+expr+''');
                    let old = $crate::__private::core::mem::replace(self, replacement);
                    $crate::__private::core::mem::forget(old);'''
 assert old in s;s=s.replace(old,new)
p.write_text(s)
p=OUT/'specs/stoic-core-specs/src/lib.rs';s=p.read_text();s+='''
#[cfg(flux)]
mod ipc_replacement {
    use flux_attrs::*;
    #[extern_spec(core::mem)]
    // Rust library/core/src/mem/mod.rs: replace moves the old value out and writes the new one, no drop/callback.
    #[no_panic]
    fn replace<T>(dest: &mut T, src: T) -> T;
    #[extern_spec(core::mem)]
    // Rust library/core/src/mem/mod.rs: forget wraps its value in ManuallyDrop and never invokes Drop.
    #[no_panic]
    fn forget<T>(value: T);
}
''';p.write_text(s)
