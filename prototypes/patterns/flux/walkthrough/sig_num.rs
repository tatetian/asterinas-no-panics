//! The signal-number example of the walk-through, cut down. `run.sh` substitutes BOUND and MAX.
const MIN_STD_SIG_NUM: u8 = 1;
const MAX_RT_SIG_NUM: u8 = MAX;
const COUNT_ALL_SIGS: usize = 64;
#[derive(Clone, Copy)]
#[flux::refined_by(n: int)]
#[flux::invariant(1 <= n && n <= BOUND)]
pub struct SigNum { #[flux::field(u8[n])] sig_num: u8 }
impl SigNum {
    pub fn try_from(sig_num: u8) -> Option<SigNum> {
        if sig_num < MIN_STD_SIG_NUM || sig_num > MAX_RT_SIG_NUM { return None; }
        Some(SigNum { sig_num })
    }
    #[flux::sig(fn(&SigNum[@n]) -> u8[n])]
    pub fn as_u8(&self) -> u8 { self.sig_num }
}
pub struct SigDispositions { map: [u8; COUNT_ALL_SIGS] }
impl SigDispositions {
    #[flux::sig(fn(SigNum[@n]) -> usize[n - 1])]
    fn num_to_idx(num: SigNum) -> usize { (num.as_u8() - MIN_STD_SIG_NUM) as usize }
    pub fn get(&self, num: SigNum) -> u8 { let idx = Self::num_to_idx(num); self.map[idx] }
}
