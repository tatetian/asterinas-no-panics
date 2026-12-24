// SPDX-License-Identifier: MPL-2.0

use core::sync::atomic::AtomicI8;

use aster_util::ranged_integer::RangedI8;

/// The process scheduling nice value.
///
/// It is an integer in the range of [-20, 19]. Process with a smaller nice
/// value is more favorable in scheduling.
#[derive(Clone, Copy, Eq, Ord, PartialEq, PartialOrd)]
pub(crate) struct Nice(NiceValue);

pub(crate) type NiceValue = RangedI8<-20, 19>;

// Keep this internal wrapper limited to the operations used by its callers.

pub(crate) struct AtomicNice(
    #[cfg_attr(flux, flux::field(AtomicI8[|v| -20 <= v && v <= 19]))] AtomicI8,
);

impl AtomicNice {
    pub(crate) fn new(value: Nice) -> Self {
        Self(AtomicI8::new(value.value().get()))
    }

    pub(crate) fn load(&self) -> Nice {
        Nice::try_from(self.0.load(core::sync::atomic::Ordering::Relaxed)).unwrap()
    }

    pub(crate) fn store(&self, value: Nice) {
        self.0
            .store(value.value().get(), core::sync::atomic::Ordering::Relaxed);
    }
}

impl Nice {
    pub(crate) const MIN: Self = Nice::new(NiceValue::MIN);
    pub(crate) const MAX: Self = Nice::new(NiceValue::MAX);

    pub(crate) const fn new(range: NiceValue) -> Self {
        Self(range)
    }

    pub(crate) const fn value(&self) -> &NiceValue {
        &self.0
    }

    #[expect(dead_code)]
    pub(crate) fn value_mut(&mut self) -> &mut NiceValue {
        &mut self.0
    }
}

impl Default for Nice {
    fn default() -> Self {
        Self::new(NiceValue::new(0))
    }
}

impl From<Nice> for i8 {
    fn from(value: Nice) -> Self {
        value.0.get()
    }
}

impl TryFrom<i8> for Nice {
    type Error = <NiceValue as TryFrom<i8>>::Error;

    #[cfg_attr(flux, flux::sig(fn(i8[@v]) -> Result<Nice, _>[-20 <= v && v <= 19]))]
    fn try_from(value: i8) -> Result<Self, Self::Error> {
        let range = NiceValue::try_from(value)?;
        Ok(Self::new(range))
    }
}

impl core::fmt::Debug for Nice {
    fn fmt(&self, f: &mut core::fmt::Formatter<'_>) -> core::fmt::Result {
        f.debug_tuple("Nice").field(&self.0).finish()
    }
}

impl core::fmt::Debug for AtomicNice {
    fn fmt(&self, f: &mut core::fmt::Formatter<'_>) -> core::fmt::Result {
        f.debug_tuple("AtomicNice").field(&self.0).finish()
    }
}
