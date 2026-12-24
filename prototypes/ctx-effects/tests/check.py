#!/usr/bin/env python3
"""Behavior checks for MIR facts and effect fixed points; no kernel execution."""
import json, os, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from analyze import dominators, closure_set, witnesses, path_to
root=Path(__file__).resolve().parent
wrapper=Path(sys.argv[1])
with tempfile.TemporaryDirectory(prefix='stoic-test-') as d:
    env=dict(os.environ,STOIC_CTX_ROOT=str(root),STOIC_CTX_OUT=d)
    rustc=subprocess.check_output(['rustup','which','--toolchain','nightly-2026-11-16','rustc'],text=True).strip()
    env['LD_LIBRARY_PATH']=str(Path(rustc).parent.parent/'lib')+':'+env.get('LD_LIBRARY_PATH','')
    common=[str(wrapper),rustc,'--edition=2024','--target','x86_64-unknown-none','--crate-type','rlib','-Zmir-opt-level=0','-Zalways-encode-mir','--out-dir',d]
    subprocess.run(common+['--crate-name','ostd',str(root/'fixture.rs')],env=env,check=True)
    subprocess.run(common+['--crate-name','client','--extern',f'ostd={d}/libostd.rlib',str(root/'client.rs')],env=env,check=True)
    f={f['id']:f for f in json.load(open(d+'/ostd.json'))['functions']}
    def sleeping_call(n):return next(c for c in f['ostd::'+n]['calls'] if c.get('callee')=='ostd::sleeping')
    for n in ['held','joined','param','wrapped']:assert sleeping_call(n)['guards'],n
    assert not sleeping_call('dropped')['guards']
    assert any(c['kind']=='dyn' for c in f['ostd::virtual_call']['calls'])
    assert any(c['kind']=='trait-generic' for c in f['ostd::generic_call']['calls'])
    assert any(c['kind']=='fn-pointer' and 'ostd::sleeping' in c['pointer_targets'] for c in f['ostd::pointer']['calls'])
    assert any(c.get('drop_targets') for c in f['ostd::drop_under_guard']['calls'])
    assert any('ostd::TOKEN' in a['statics'] for c in f['ostd::reader']['calls'] for a in c.get('args',[]))
    for n,expected in [('ordered',True),('conditional',False)]:
        dom,must=dominators(f['ostd::'+n]);init=next(c for c in f['ostd::'+n]['calls'] if c.get('callee')=='ostd::init');reader=next(c for c in f['ostd::'+n]['calls'] if c.get('callee')=='ostd::reader')
        assert (init['bb'] in dom[reader['bb']])==expected,n
    client=json.load(open(d+'/client.json'))
    assert all(c['callee'] in f for i in client['functions'] for c in i['calls'] if c.get('callee','').startswith('ostd::'))
    g={'a':{'b'},'b':{'a','sleep'}}
    assert closure_set(g,['a'])=={'a','b','sleep'}
    assert path_to('a',witnesses(g,['sleep']))==['a','b','sleep']
print('PASS: static provenance, cross-crate IDs, trait and fn-pointer dispatch, guards, drops, CFG dominance, cyclic effects')
