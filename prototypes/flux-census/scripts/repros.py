import pathlib, subprocess
p=pathlib.Path(__file__).resolve().parents[1]/'repros'
cases={
'unsize_arc_dyn': '''use std::sync::Arc;
pub trait Device {}
impl Device for u8 {}
pub fn coerce(x: Arc<u8>) -> Arc<dyn Device> { x }
''',
'unsize_arc_slice': '''use std::sync::Arc;
pub fn coerce(x: Arc<[u8; 4]>) -> Arc<[u8]> { x }
''',
'opaque_trait_return': '''pub trait Driver {
    fn callback(&self) -> impl FnMut(&[u8]) + '_;
}
pub struct T;
impl Driver for T {
    fn callback(&self) -> impl FnMut(&[u8]) + '_ { |_| {} }
}
pub fn invoke(t: &T) { t.callback()(&[]); }
''',
'closure_guard_return': '''use std::sync::Mutex;
pub fn callback(m: &Mutex<Vec<u8>>) -> impl FnMut(&[u8]) + '_ {
    let mut guard = m.lock().unwrap();
    move |xs| { guard.extend_from_slice(xs); }
}
''',
'dyn_fn_call': '''pub fn invoke(f: &dyn Fn(u8) -> u8) -> u8 { f(0) }
''',
}
for name,src in cases.items():
 (p/(name+'.rs')).write_text(src)
 r=subprocess.run(['flux','--crate-type=lib','--edition=2024','-Fno-panic','-Fcheck-overflow=lazy','-Fcatch-bugs','--out-dir',str(p),str(p/(name+'.rs'))],capture_output=True,text=True)
 (p/(name+'.log')).write_text(r.stdout+r.stderr)
 print(name,r.returncode,(r.stdout+r.stderr)[-1200:])
