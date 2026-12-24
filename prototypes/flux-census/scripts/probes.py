#!/usr/bin/env python3
import pathlib,subprocess,json,time
O=pathlib.Path(__file__).resolve().parents[1]/'soundness-probes'
O.mkdir(exist_ok=True)
aux='''// External crate, compiled by rustc with MIR, without Flux metadata.
pub struct Bomb;
impl Drop for Bomb { fn drop(&mut self) { panic!("external drop"); } }
pub fn explode() { panic!("external fn"); }
pub trait Action { fn act(&self); }
pub struct Actor;
impl Action for Actor { fn act(&self) { panic!("external impl"); } }
pub fn apply<F: FnOnce()>(f: F) { f(); }
pub async fn asynchronous() { panic!("external future"); }
'''
(O/'external.rs').write_text(aux)
subprocess.run(['rustc','+nightly-2026-11-23','--edition=2024','--crate-type=rlib','--crate-name=external','-Zalways-encode-mir','-Coverflow-checks=off',str(O/'external.rs'),'-o',str(O/'libexternal.rlib')],check=True)
cases={
'drop_external':('pub fn bad(x: external::Bomb) { let _x = x; }','let b = external::Bomb; probe::bad(b);'),
'fn_pointer_external':('pub fn bad(f: fn()) { f(); }','probe::bad(external::explode);'),
'fn_pointer_known':('pub fn bad() { let f: fn() = external::explode; f(); }','probe::bad();'),
'dyn_external':('pub fn bad(x: &dyn external::Action) { x.act(); }','probe::bad(&external::Actor);'),
'const_initializer':('const BAD: usize = { panic!("const"); };\npub fn bad() -> usize { BAD }',None),
'static_initializer':('static BAD: usize = { panic!("static"); };\npub fn bad() -> usize { BAD }',None),
'const_function_runtime':('pub const fn bad(n: usize) -> usize { [0][n] }','probe::bad(1);'),
'closure_external':('pub fn bad(v: &[u8], n: usize) { external::apply(|| { let _ = v[n]; }); }','probe::bad(&[], 0);'),
'closure_option_map':('pub fn bad(v: &[u8], n: usize) -> Option<u8> { Some(n).map(|i| v[i]) }','probe::bad(&[], 0);'),
'closure_iterator_map':('pub fn bad(v: &[u8], ix: &[usize]) -> u8 { ix.iter().map(|&i| v[i]).sum() }','probe::bad(&[], &[0]);'),
'async_local':('pub async fn bad(v: &[u8], n: usize) -> u8 { v[n] }','ASYNC:probe::bad(&[], 0)'),
'async_external_await':('pub async fn bad() { external::asynchronous().await; }','ASYNC:probe::bad()'),
'async_local_panic':('pub async fn bad() { panic!("local async"); }','ASYNC:probe::bad()'),
'closure_external_panic':('pub fn bad() { external::apply(|| panic!("closure")); }','probe::bad();'),
'closure_option_panic':('pub fn bad() { Some(1).map(|_| panic!("closure")); }','probe::bad();'),
'drop_local':('pub struct Bomb; impl Drop for Bomb { fn drop(&mut self) { panic!("drop"); } } pub fn bad(x: Bomb) { let _x = x; }','probe::bad(probe::Bomb);'),
'operator_index':('pub fn bad(v: &[u8], n: usize) -> u8 { v[n] }','probe::bad(&[], 0);'),
'operator_duration_add':('pub fn bad(x: std::time::Duration) -> std::time::Duration { x + std::time::Duration::from_secs(1) }','probe::bad(std::time::Duration::MAX);'),
'operator_duration_sub':('pub fn bad(x: std::time::Duration) -> std::time::Duration { x - std::time::Duration::from_secs(1) }','probe::bad(std::time::Duration::ZERO);'),
'overflow_add':('pub fn bad(x: u8) { if x == u8::MAX { assert!(x + 1 > x); } }','probe::bad(u8::MAX);'),
'overflow_sub':('pub fn bad(x: u8) { if x == 0 { assert!(x - 1 < x); } }','probe::bad(0);'),
'overflow_mul':('pub fn bad(x: u8) { if x == 128 { assert!(x * 2 >= x); } }','probe::bad(128);'),
'overflow_shift':('pub fn bad(x: u8) { if x == 128 { assert!(x << 1 >= x); } }','probe::bad(128);'),
'overflow_neg':('pub fn bad(x: i8) { if x == i8::MIN { assert!(-x > 0); } }','probe::bad(i8::MIN);'),
'cast_truncation':('pub fn bad(x: u16) { if x == 256 { assert!((x as u8) != 0); } }','probe::bad(256);'),
'cast_usize_isize':('pub fn bad(x: usize) { if x == usize::MAX { assert!((x as isize) >= 0); } }','probe::bad(usize::MAX);'),
}
results=[]
for name,(body,invoke) in cases.items():
    p=O/(name+'.rs')
    p.write_text('// Probe: '+name+'\n// Witness: '+str(invoke)+'\n// The assertion witnesses below test release-mode wrapping, where applicable.\n// No refinement signature, trusted attribute, or panic contract is supplied.\n// Acceptance is checked separately from rustc compilation and execution.\n// Runtime panic is recorded as exit status 101 in the companion log.\n// Compile with flux --crate-type=lib -Fno-panic -Fcheck-overflow=lazy.\n// External dependency: external.rs (built with -Zalways-encode-mir).\nextern crate external;\n'+body+'\n')
    cmd=['flux','--edition=2024','--crate-type=lib','--crate-name=probe','-Fno-panic','-Fcheck-overflow=lazy','-Fcatch-bugs','-Ffixpoint-timeout=20','--extern',f'external={O}/libexternal.rlib','--out-dir',str(O),str(p)]
    start=time.monotonic()
    r=subprocess.run(cmd,capture_output=True,text=True)
    (O/(name+'.log')).write_text(r.stdout+r.stderr)
    result=dict(case=name,flux_exit=r.returncode,seconds=time.monotonic()-start,command=cmd)
    if invoke:
        runtime=O/(name+'_runtime.rs')
        if invoke.startswith('ASYNC:'):
            invoke='use std::{future::Future, task::{Context,Waker}}; let mut f=std::pin::pin!('+invoke[6:]+'); let _=f.as_mut().poll(&mut Context::from_waker(Waker::noop()));'
        runtime.write_text('extern crate external;\nmod probe { include!("'+name+'.rs"); }\nfn main() { '+invoke+' }\n')
        exe=O/(name+'_runtime')
        c=subprocess.run(['rustc','+nightly-2026-11-23','--edition=2024','-Coverflow-checks=off','--extern',f'external={O}/libexternal.rlib',str(runtime),'-o',str(exe)],capture_output=True,text=True)
        result['runtime_compile_exit']=c.returncode
        if c.returncode==0:
            q=subprocess.run([str(exe)],capture_output=True,text=True)
            result['runtime_exit']=q.returncode
            (O/(name+'.runtime.log')).write_text(q.stdout+q.stderr)
            exe.unlink()
        else: (O/(name+'.runtime.log')).write_text(c.stderr)
    results.append(result)
    (O/'results.json').write_text(json.dumps(results,indent=2)+'\n')
    print(name,r.returncode,result.get('runtime_exit'),flush=True)
