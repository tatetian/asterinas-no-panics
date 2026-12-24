from pathlib import Path
O=Path(__file__).resolve().parent.parent;R=Path('/root/no-panic-tools/aster-exp7/kernel/core/src/sched');S=O/'specs/stoic-sched-specs/src'
for file,fields in [('sched_class/fair.rs',['weight','vruntime']),('sched_class/real_time.rs',['time_slice'])]:
 p=R/file;s=p.read_text()
 for f in fields:s=s.replace('    '+f+': AtomicU64,','    #[cfg_attr(flux, flux::field(AtomicU64[|v| true]))]\n    '+f+': AtomicU64,')
 s=s.replace('weight: weight.into(),','weight: AtomicU64::new(weight),').replace('vruntime: Default::default(),','vruntime: AtomicU64::new(0),');p.write_text(s)
p=R/'stats/loadavg.rs';s=p.read_text().replace('static LOAD_AVG_NEXT_UPDATE:', '#[cfg_attr(flux, flux::spec(AtomicU64[|v| true]))]\nstatic LOAD_AVG_NEXT_UPDATE:');
for n,v in [(1,1884),(5,2014),(15,2037)]:s=s.replace(f'const EXP_{n}: LoadAvgFixed = LoadAvgFixed::from_raw({v});',f'const EXP_{n}: u32 = {v};')
s=s.replace('fn calc_loadavg(old_load: LoadAvgFixed, exp: LoadAvgFixed, new_load: LoadAvgFixed) -> LoadAvgFixed {\n    old_load * exp + new_load * (LoadAvgFixed::ONE - exp)\n}', '''#[cfg_attr(flux, flux::sig(fn(LoadAvgFixed, u32{e: e <= 2048}, LoadAvgFixed) -> LoadAvgFixed))]
fn calc_loadavg(old_load: LoadAvgFixed, exp: u32, new_load: LoadAvgFixed) -> LoadAvgFixed {
    LoadAvgFixed::from_raw(scale_load(old_load, exp) + scale_load(new_load, 2048 - exp))
}

#[cfg_attr(flux, flux::sig(fn(LoadAvgFixed, u32{e: e <= 2048}) -> u32))]
fn scale_load(load: LoadAvgFixed, exp: u32) -> u32 {
    let scaled = (u64::from(load.raw()) * u64::from(exp)) / 2048;
    debug_assert!(scaled <= u32::MAX as u64);
    scaled as u32
}''');p.write_text(s)
p=S/'extra.rs';s=p.read_text();s+='''
#[extern_spec]
impl<const N: u32> aster_util::fixed_point::FixedU32<N> {
    #[no_panic]
    #[sig(fn(u32) -> aster_util::fixed_point::FixedU32<N> requires N < 32)]
    fn saturating_from_num(val: u32) -> aster_util::fixed_point::FixedU32<N>;
    #[no_panic]
    fn raw(self) -> u32;
    #[no_panic]
    fn from_raw(raw: u32) -> aster_util::fixed_point::FixedU32<N>;
}
''';p.write_text(s)
p=S/'ostd.rs';s=p.read_text().replace('fn tsc_freq() -> u64;', '#[sig(fn() -> u64{v: v > 0})]\nfn tsc_freq() -> u64;');p.write_text(s)
p=R/'sched_class/time.rs';s=p.read_text().replace('use core::mem;\n\n','');a=s.index('fn tsc_factors()');b=s.index('/// The base time slice',a);s=s[:a]+'''#[cfg_attr(flux, flux::sig(fn() -> (u64{v: v > 0}, u64)))]
fn tsc_factors() -> (u64, u64) {
    #[cfg_attr(flux, flux::spec(Once<(u64{v: v > 0}, u64)>))]
    static FACTORS: Once<(u64, u64)> = Once::new();
    *FACTORS.call_once(|| compute_tsc_factors(ostd::arch::tsc_freq()))
}

#[cfg_attr(flux, flux::sig(fn(u64{f: f > 0}) -> (u64{v: v > 0}, u64)))]
fn compute_tsc_factors(freq: u64) -> (u64, u64) {
    let mut a = 1_000_000_000;
    let mut b = freq % a;
    while b != 0 {
        let remainder = a % b;
        a = b;
        b = remainder;
    }
    (1_000_000_000 / a, freq / a)
}

'''+s[b:];p.write_text(s)
