#!/usr/bin/env python3
from pathlib import Path
S=Path(__file__).resolve().parents[1]/'specs'
p=S/'flux-core/src/convert/mod.rs';s=p.read_text()+'''
// T-effect. Source: rust/library/core/src/convert/mod.rs; an arbitrary From implementation may panic, so the default effect is false.
#[extern_spec(core::convert)]
#[assoc(fn from_no_panic() -> bool { false })]
trait From<T>: Sized {
 #[no_panic_if(Self::from_no_panic())]
 #[sig(fn(T) -> Self)]
 fn from(value: T) -> Self;
}
// T-effect. Source: rust/library/core/src/convert/mod.rs; identity From moves the value unchanged without dropping it.
#[extern_spec(core::convert)]
#[assoc(fn from_no_panic() -> bool { true })]
impl<T> From<T> for T {
 #[no_panic]
 #[sig(fn(T) -> T)]
 fn from(value: T) -> T;
}
// T-effect. Source: rust/library/core/src/convert/mod.rs; blanket Into calls U::from exactly once.
#[extern_spec(core::convert)]
impl<T,U: From<T>> Into<U> for T {
 #[no_panic_if(<U as From<T>>::from_no_panic())]
 #[sig(fn(T) -> U)]
 fn into(self) -> U;
}
''';p.write_text(s)
p=S/'flux-core/src/result.rs';s=p.read_text().replace('    fn from_residual(residual:', '    // T-effect. Source: rust/library/core/src/result.rs; Err branch calls From::from, Infallible rules out Ok.\n    #[no_panic_if(<F as From<E>>::from_no_panic())]\n    fn from_residual(residual:',1);p.write_text(s)
