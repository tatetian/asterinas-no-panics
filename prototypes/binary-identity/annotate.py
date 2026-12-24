import sys, pathlib
root = pathlib.Path(sys.argv[1]) / "kernel/core/src/process/signal"
def sub(p, pairs):
    s = p.read_text()
    for old, new in pairs:
        assert s.count(old) == 1, (p, old)
        s = s.replace(old, new)
    p.write_text(s)
sub(root / "sig_num.rs", [
    ("pub(crate) struct SigNum {\n    sig_num: u8,",
     "#[cfg_attr(flux, flux::refined_by(n: int))]\n#[cfg_attr(flux, flux::invariant(1 <= n && n <= 64))]\npub(crate) struct SigNum {\n    #[cfg_attr(flux, flux::field(u8[n]))]\n    sig_num: u8,"),
    ("    pub(crate) const fn from_u8(sig_num: u8) -> Self {",
     "    #[cfg_attr(flux, flux::sig(fn(n: u8{1 <= n && n <= 64}) -> SigNum[n]))]\n    pub(crate) const fn from_u8(sig_num: u8) -> Self {"),
    ("    pub(crate) const fn as_u8(&self) -> u8 {",
     "    #[cfg_attr(flux, flux::sig(fn(&SigNum[@n]) -> u8[n]))]\n    pub(crate) const fn as_u8(&self) -> u8 {"),
])
sub(root / "sig_disposition.rs", [
    ("    fn num_to_idx(num: SigNum) -> usize {",
     "    #[cfg_attr(flux, flux::sig(fn(SigNum[@n]) -> usize[n - 1]))]\n    fn num_to_idx(num: SigNum) -> usize {"),
])
