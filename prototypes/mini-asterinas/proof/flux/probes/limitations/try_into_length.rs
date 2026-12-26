#![no_std]
#[cfg(flux)] extern crate stoic_core_specs;
#[cfg(flux)] extern crate stoic_ostd_specs;
// Direct TryFrom has n == N. The generic forwarding TryInto loses that information:
// its T is a reference, whose refinement sort is (), not the referent's int length.
#[flux_attrs::sig(fn(&[u8][2])->[u8;2])]
pub fn try_into_length(s:&[u8])->[u8;2] { s.try_into().unwrap() }
