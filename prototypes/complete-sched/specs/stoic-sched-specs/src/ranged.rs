use flux_attrs::*;
use aster_util::ranged_integer::{RangedI8, RangedU8};

// aster-util/src/ranged_integer.rs:10-46: private value; all constructors/mutators enforce MIN..=MAX.
#[extern_spec(aster_util::ranged_integer)]
#[refined_by(value: int)]
#[invariant(MIN <= value && value <= MAX)]
struct RangedI8<const MIN: i8, const MAX: i8>;

#[extern_spec]
impl<const MIN: i8, const MAX: i8> RangedI8<MIN, MAX> {
    // kernel/libs/aster-util/src/ranged_integer.rs:18-21: asserts the inclusive range.
    #[no_panic]
    #[sig(fn(v: i8{MIN <= v && v <= MAX}) -> RangedI8<MIN, MAX>[v])]
    fn new(val: i8) -> Self;
    // kernel/libs/aster-util/src/ranged_integer.rs:23-26: asserts range before assignment.
    #[no_panic]
    #[sig(fn(this: &strg RangedI8<MIN, MAX>, v: i8{MIN <= v && v <= MAX}) ensures this: RangedI8<MIN, MAX>[v])]
    fn set(&mut self, val: i8);
    // kernel/libs/aster-util/src/ranged_integer.rs:28-30: copies the private primitive.
    #[no_panic]
    #[sig(fn(RangedI8<MIN, MAX>[@v]) -> i8[v])]
    fn get(self) -> i8;
}
#[extern_spec(aster_util::ranged_integer)]
impl<const MIN: i8, const MAX: i8> From<RangedI8<MIN, MAX>> for i8 {
    // kernel/libs/aster-util/src/ranged_integer.rs:33-36: copies the private primitive.
    #[no_panic]
    #[sig(fn(RangedI8<MIN, MAX>[@v]) -> i8[v])]
    fn from(value: RangedI8<MIN, MAX>) -> Self;
}
#[extern_spec(aster_util::ranged_integer)]
impl<const MIN: i8, const MAX: i8> TryFrom<i8> for RangedI8<MIN, MAX> {
    // kernel/libs/aster-util/src/ranged_integer.rs:39-48: returns Err outside MIN..=MAX.
    #[no_panic]
    #[sig(fn(i8[@v]) -> Result<RangedI8<MIN, MAX>[v], _>[MIN <= v && v <= MAX])]
    fn try_from(value: i8) -> Result<RangedI8<MIN, MAX>, &'static str>;
}

// aster-util/src/ranged_integer.rs:10-46: private value; all constructors/mutators enforce MIN..=MAX.
#[extern_spec(aster_util::ranged_integer)]
#[refined_by(value: int)]
#[invariant(MIN <= value && value <= MAX)]
struct RangedU8<const MIN: u8, const MAX: u8>;

#[extern_spec]
impl<const MIN: u8, const MAX: u8> RangedU8<MIN, MAX> {
    // kernel/libs/aster-util/src/ranged_integer.rs:18-21: asserts the inclusive range.
    #[no_panic]
    #[sig(fn(v: u8{MIN <= v && v <= MAX}) -> RangedU8<MIN, MAX>[v])]
    fn new(val: u8) -> Self;
    // kernel/libs/aster-util/src/ranged_integer.rs:23-26: asserts range before assignment.
    #[no_panic]
    #[sig(fn(this: &strg RangedU8<MIN, MAX>, v: u8{MIN <= v && v <= MAX}) ensures this: RangedU8<MIN, MAX>[v])]
    fn set(&mut self, val: u8);
    // kernel/libs/aster-util/src/ranged_integer.rs:28-30: copies the private primitive.
    #[no_panic]
    #[sig(fn(RangedU8<MIN, MAX>[@v]) -> u8[v])]
    fn get(self) -> u8;
}
#[extern_spec(aster_util::ranged_integer)]
impl<const MIN: u8, const MAX: u8> From<RangedU8<MIN, MAX>> for u8 {
    // kernel/libs/aster-util/src/ranged_integer.rs:33-36: copies the private primitive.
    #[no_panic]
    #[sig(fn(RangedU8<MIN, MAX>[@v]) -> u8[v])]
    fn from(value: RangedU8<MIN, MAX>) -> Self;
}
#[extern_spec(aster_util::ranged_integer)]
impl<const MIN: u8, const MAX: u8> TryFrom<u8> for RangedU8<MIN, MAX> {
    // kernel/libs/aster-util/src/ranged_integer.rs:39-48: returns Err outside MIN..=MAX.
    #[no_panic]
    #[sig(fn(u8[@v]) -> Result<RangedU8<MIN, MAX>[v], _>[MIN <= v && v <= MAX])]
    fn try_from(value: u8) -> Result<RangedU8<MIN, MAX>, &'static str>;
}

#[extern_spec]
impl<const MIN: i8, const MAX: i8> PartialEq for RangedI8<MIN, MAX> {
    #[no_panic]
    #[sig(fn(&RangedI8<MIN, MAX>[@x], &RangedI8<MIN, MAX>[@y]) -> bool[x == y])]
    fn eq(&self, other: &RangedI8<MIN, MAX>) -> bool;
}
#[extern_spec]
impl<const MIN: i8, const MAX: i8> Ord for RangedI8<MIN, MAX> {
    #[no_panic]
    fn cmp(&self, other: &RangedI8<MIN, MAX>) -> core::cmp::Ordering;
}

#[extern_spec]
impl<const MIN: u8, const MAX: u8> PartialEq for RangedU8<MIN, MAX> {
    #[no_panic]
    #[sig(fn(&RangedU8<MIN, MAX>[@x], &RangedU8<MIN, MAX>[@y]) -> bool[x == y])]
    fn eq(&self, other: &RangedU8<MIN, MAX>) -> bool;
}
#[extern_spec]
impl<const MIN: u8, const MAX: u8> Ord for RangedU8<MIN, MAX> {
    #[no_panic]
    fn cmp(&self, other: &RangedU8<MIN, MAX>) -> core::cmp::Ordering;
}
