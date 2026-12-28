// `no_panic_if` moves the obligation to the callers. A function that is entered from outside the checked crate has none.
#[cfg_attr(flux, flux::sig(fn(x: Option<u32>) -> u32))]
#[cfg_attr(flux, flux::no_panic_if(false))]
pub fn entry(x: Option<u32>) -> u32 { x.unwrap() }
#[cfg(not(flux))]
pub fn bad() { let _ = std::hint::black_box(entry(std::hint::black_box(None))); }
