from pass2_common import *
p=OUT/'specs/stoic-ostd-specs/Cargo.toml';s=p.read_text().replace('[package.metadata.flux]','bitflags = { path = "/root/no-panic-tools/aster-exp8/flux-vendor/bitflags" }\n[package.metadata.flux]');p.write_text(s)
code='\n#[cfg(flux)]\nmod bitflags_completion {\n use flux_attrs::*;\n use bitflags::{Flag, Flags, iter::{Iter, IterNames}, parser::{ParseError, ParseHex, WriteHex}};\n'
for ty,line in [('Iter',30),('IterNames',91)]:
 sig=f"fn __private_const_new(flags: &'static [Flag<B>], source: B, remaining: B) -> {ty}<B>;"
 code+=f' #[extern_spec]\n impl<B: \'static> {ty}<B> {{\n #[no_panic]\n {sig}\n }}\n'
 record('bitflags::iter::'+ty+'::__private_const_new','LIB',1,'#[no_panic]\n'+sig,f'flux-vendor/bitflags/src/iter.rs:{line}; initializes fields without calling B methods.')
sig='fn value(&self) -> &B;';code+=' #[extern_spec]\n impl<B> Flag<B> {\n #[no_panic]\n '+sig+'\n }\n';record('bitflags::Flag::value','LIB',1,'#[no_panic]\n'+sig,'flux-vendor/bitflags/src/traits.rs:42; returns a reference to the stored value.')
for name,sig,cat,line,cond in [
('to_writer','fn to_writer<B: Flags>(flags: &B, writer: impl core::fmt::Write) -> Result<(), core::fmt::Error> where B::Bits: WriteHex;','FMT',42,'Writer and WriteHex formatting do not panic or invent errors; B Flags and Bits methods used by iter_names and comparison do not panic. The kernel-generated Flags methods remain checked.'),
('from_str','fn from_str<B: Flags>(input: &str) -> Result<B, ParseError> where B::Bits: ParseHex;','GEN',101,'The Flags and Bits methods, including ParseHex, do not panic. Kernel-generated Flags bodies remain checked; primitive ParseHex uses fallible radix parsing.')]:
 code+=' #[extern_spec(bitflags::parser)]\n #[no_panic]\n '+sig+'\n';record('bitflags::parser::'+name,cat,2,'#[no_panic]\n'+sig,f'flux-vendor/bitflags/src/parser.rs:{line}; parses/writes via checked string operations and propagates errors; only trait callbacks remain.',cond)
code+='}\n';append('stoic-ostd-specs/src/lib.rs',code)
# Replace an unrolled associated-constant slice lookup with the same flag constant.
# The FLAGS slice is generated from these exact expressions in the same order.
p=ROOT/'flux-vendor/bitflags/src/public.rs';s=p.read_text();s=s.replace('let flag = <$PublicBitFlags as $crate::Flags>::FLAGS[i].value().bits();','let flag = $PublicBitFlags::from_bits_retain($value).bits();');p.write_text(s)
# Generic iterator effects are isolated in one library helper, not a global Iterator contract.
p=ROOT/'flux-vendor/bitflags/src/lib.rs';s=p.read_text();s+='''
/// Extends flags under the caller's iterator effect contract.
#[doc(hidden)]
pub fn __ipc_extend<B: Flags, T: IntoIterator<Item = B>>(flags: &mut B, iterator: T) {
    for item in iterator { flags.insert(item); }
}
''';p.write_text(s)
p=ROOT/'flux-vendor/bitflags/src/public.rs';s=p.read_text().replace('''                for item in iterator {
                    self.insert(item)
                }''','''                $crate::__ipc_extend(self, iterator);''');p.write_text(s)
sig='fn __ipc_extend<B: bitflags::Flags, T: IntoIterator<Item = B>>(flags: &mut B, iterator: T);'
append('stoic-ostd-specs/src/lib.rs','\n#[cfg(flux)]\nmod bitflags_iterator_effect {\n use flux_attrs::*;\n #[extern_spec(bitflags)]\n #[no_panic]\n '+sig+'\n}\n')
record('bitflags::__ipc_extend','GEN',2,'#[no_panic]\n'+sig,'flux-vendor/bitflags/src/lib.rs:1121 (locate __ipc_extend); the helper only calls IntoIterator::into_iter, Iterator::next and Flags::insert, with no arithmetic or indexing.','T::into_iter, T::IntoIter::next and B::insert (and their drops) do not panic. This effect bound is declared because Flux does not model iterator trait effects; generated kernel B methods are still checked.')
code='\n#[cfg(flux)]\nmod primitive_formatting_hash {\n use flux_attrs::*;\n use core::{fmt, hash::{Hash, Hasher}};\n'
for ty in ['u16','u32']:
 for trait in ['Binary','Octal','LowerHex','UpperHex']:
  sig="fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result;";code+=f' #[extern_spec]\n impl fmt::{trait} for {ty} {{\n #[no_panic]\n {sig}\n }}\n'
  record(f'<{ty} as core::fmt::{trait}>::fmt','FMT',2,'#[no_panic]\n'+sig,'library/core/src/fmt/num.rs:10; fixed radix and maximum-digit buffer bound the digit loop; pad_integral delegates to the sink.','Formatting sink does not panic or invent errors.')
 sig='fn hash<H: Hasher>(&self, state: &mut H);';code+=f' #[extern_spec(core::hash)]\n impl Hash for {ty} {{\n #[no_panic]\n {sig}\n }}\n';record(f'<{ty} as core::hash::Hash>::hash','GEN',2,'#[no_panic]\n'+sig,'library/core/src/hash/mod.rs:810; delegates directly to the matching Hasher::write_uN method.',f'H::write_{ty} does not panic; this generic hasher effect is not represented by Flux.')
code+=' #[extern_spec(core::str)]\n impl PartialEq for str {\n #[no_panic]\n fn eq(&self, other: &str) -> bool;\n }\n}\n';record('<str as core::cmp::PartialEq>::eq','LIB',1,'#[no_panic]\nfn eq(&self, other: &str) -> bool;','library/core/src/str/traits.rs:31; compares byte slices, no user callback or unchecked index.')
append('stoic-core-specs/src/lib.rs',code)
