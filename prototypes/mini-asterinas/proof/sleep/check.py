#!/usr/bin/env python3
"""check.py [--mutant]: sleep-in-atomic-mode analysis of MiniAsterinas.

Uses the extractor and the inference of ../../../ctx-effects-v2. It builds a call graph of
OSTD and the kernel from the compiler's own representation, including destructors and trait
objects, and reports every call that may sleep while a spin lock or another atomic-mode guard is
alive. --mutant first puts bug 5 back: the last file table is dropped under a spin lock."""
import argparse,json,os,shutil,subprocess,sys
from pathlib import Path
H=Path(__file__).resolve().parent; MA=H.parent.parent; V2=MA.parent/'ctx-effects-v2'
sys.path.insert(0,str(V2)); TC='nightly-2026-11-16'
ap=argparse.ArgumentParser(); ap.add_argument('--mutant',action='store_true'); ap.add_argument('--work',type=Path,default=Path('/root/no-panic-tools/ctx-mini')); a=ap.parse_args()
name='mutant' if a.mutant else 'kernel'; W=a.work/name; W.mkdir(parents=True,exist_ok=True)
shutil.rmtree(W/'kernel',ignore_errors=True); shutil.copytree(MA/'kernel',W/'kernel')
for f in ('Cargo.toml','rust-toolchain.toml'): shutil.copy2(MA/f,W/f)
if not (W/'asterinas').is_symlink(): (W/'asterinas').symlink_to((MA/'asterinas').resolve())
if a.mutant:
    p=W/'kernel/src/process/mod.rs'; s=p.read_text(); n=0
    for new in ('Arc::new(Mutex::new(FileTable {\n            entries: BTreeMap::new(),\n        })),\n    );\n    drop(old_files);',):
        i=s.index('    let old_files = core::mem::replace(\n        &mut *thread.process.files.lock(),'); j=s.index('    drop(old_files);\n',i)+len('    drop(old_files);\n')
        s=s[:i]+'    *thread.process.files.lock() = Arc::new(Mutex::new(FileTable { entries: BTreeMap::new() }));\n'+s[j:]
    old='let old_files = core::mem::replace(&mut *t.process.files.lock(), Arc::new(Mutex::new(files)));\n    drop(old_files);'
    assert old in s; p.write_text(s.replace(old,'*t.process.files.lock() = Arc::new(Mutex::new(files));'))
env=dict(os.environ,CARGO_NET_OFFLINE='true',CARGO_INCREMENTAL='0',CARGO_PROFILE_DEV_DEBUG='0',CARGO_TARGET_DIR=str(a.work/'driver'),RUSTFLAGS='-C rpath=yes')
subprocess.run(['cargo','+'+TC,'build','-q','--offline','--manifest-path',str(V2/'stoic-ctx/Cargo.toml')],env=env,check=True)
facts=W/'facts'; shutil.rmtree(facts,ignore_errors=True); facts.mkdir()
env.update(CARGO_TARGET_DIR=str(W/'target'),VDSO_LIBRARY_DIR='/root/linux_vdso',STOIC_CTX_ROOT='/root',STOIC_CTX_OUT=str(facts),RUSTC_WRAPPER=str(a.work/'driver/debug/stoic-ctx'),
 RUSTFLAGS='--check-cfg cfg(ktest) -C no-redzone=y -C relocation-model=static -C target-feature=+ermsb -Zalways-encode-mir -Zmir-opt-level=0')
shutil.rmtree(W/'target',ignore_errors=True)
with open(W/'build.log','w') as log: r=subprocess.run(['cargo','+'+TC,'check','-p','mini-asterinas','--target','x86_64-unknown-none','-Zbuild-std=core,alloc,compiler_builtins','-Zbuild-std-features=compiler-builtins-mem'],cwd=W/'kernel',env=env,stdout=log,stderr=subprocess.STDOUT)
if r.returncode: sys.exit(f'build failed, see {W}/build.log')
import analyze2
A=analyze2.Analysis(argparse.Namespace(facts=facts,protocol=V2/'ctx-protocol.toml',out=W))
out={}
for v in ('join','declared'):
    t,fallback,unknown=A.targets(v); _,before,_=A.must(t); incoming,_=A.incoming(t,before,v)
    viol,atomic,*_=A.sleep(t,incoming,before,True)
    out[v]=dict(under_guard=viol,atomic_entry=atomic,unknown=len(unknown))
    print(f'{name}, {v}: {len(A.fs)} functions, {len(viol)} calls under a guard may sleep, {len(atomic)} atomic entry points may sleep, {len(unknown)} unresolved calls')
(W/'result.json').write_text(json.dumps(out,indent=1))
fn=lambda f:A.fs.get(f,{}).get('definition',f)
for r in out['join']['under_guard']:
    print('  ',r['span'],fn(r['function']),'|',[g.get('type','')[:60] for g in r['guards']],'|',' > '.join(fn(x).split('::')[-1] if '@' not in x else x for x in r['chain'])[:260])
for r in out['join']['atomic_entry']: print('   entry',r['entry_class'],fn(r['entry']),'|',' > '.join(fn(x).split('::')[-1] for x in r['chain'])[:200])
