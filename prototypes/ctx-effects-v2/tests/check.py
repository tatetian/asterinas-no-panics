#!/usr/bin/env python3
"""Functional checks for instance separation, drop glue, moves and must joins."""
import json,os,subprocess,sys,tempfile
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent))
from analyze2 import cfg_facts,Analysis
from legacy import witnesses,path_to
wrapper=Path(sys.argv[1])
with tempfile.TemporaryDirectory(prefix='ctx2-test-') as d:
    rustc=subprocess.check_output(['rustup','which','--toolchain','nightly-2026-11-16','rustc'],text=True).strip()
    env=dict(os.environ,STOIC_CTX_ROOT=str(root),STOIC_CTX_OUT=d,LD_LIBRARY_PATH=str(Path(rustc).parent.parent/'lib'))
    common=[str(wrapper),rustc,'--edition=2024','--target','x86_64-unknown-none','--crate-type','rlib','-Zmir-opt-level=0','-Zalways-encode-mir','--out-dir',d]
    subprocess.run(common+['--crate-name','ostd',str(root/'fixture.rs')],env=env,check=True)
    subprocess.run(common+['--crate-name','client','--extern',f'ostd={d}/libostd.rlib',str(root/'client.rs')],env=env,check=True)
    cr=json.load(open(d+'/ostd.json'));fs={f['id']:f for f in cr['functions']}
    client=json.load(open(d+'/client.json'))
    higher=[f for f in fs.values() if f['definition']=='ostd::higher']
    assert len(higher)==2 and all(any(c['kind']=='closure' for c in f['calls']) for f in higher)
    generic=[f for f in fs.values() if f['definition']=='ostd::generic_call']
    assert len(generic)==1 and generic[0]['calls'][0]['callee']=='ostd::{impl#1}::act'
    assert any(f['id']==generic[0]['id'] for f in client['functions']), 'cross-crate instance key must be stable'
    def call(f,target):return next(c for c in fs['ostd::'+f]['calls'] if c.get('callee')==target)
    assert not call('move_into_call','ostd::consumed')['guards']
    assert call('held','ostd::sleeping')['guards']
    assert not call('dropped','ostd::sleeping')['guards']
    graph={f:{t for c in i['calls'] for t in ([c['callee']] if c.get('callee') and c['kind'] not in ('dyn','trait-generic') else c.get('drop_targets',[]))} for f,i in fs.items()}
    paths=witnesses(graph,['ostd::task::atomic_mode::might_sleep'])
    assert 'ostd::drop_under_guard' in paths
    assert 'ostd::quiet' not in paths and 'ostd::exact_closure' in paths
    skipped=next(c for c in fs['ostd::skipped_capture_drop']['calls'] if c.get('callback_drop_targets'))
    assert any(t in paths for t in skipped['callback_drop_targets']), 'skipped closure drop must retain sleeping capture destructor'
    assert any(v['trait']=='ostd::Action' and 'ostd::{impl#1}::act' in v['methods'] for v in cr['vtables'])
    for n,expected in [('ordered',True),('conditional',False),('both_branches',True)]:
        info=fs['ostd::'+n];gains={c['bb']:1 for c in info['calls'] if c.get('callee')=='ostd::init'}
        before,must=cfg_facts(info,gains,1);reader=call(n,'ostd::reader')
        assert bool(before[reader['bb']]&1)==expected,n
    from archive import archive
    from types import SimpleNamespace
    args=SimpleNamespace(facts=Path(d),protocol=root.parent/'ctx-protocol.toml')
    raw_analysis=Analysis(args)
    packed=Path(d)/'packed';archive(Path(d),packed)
    args.facts=packed;packed_analysis=Analysis(args)
    assert raw_analysis.init_at==packed_analysis.init_at
    assert raw_analysis.readers==packed_analysis.readers
    for mode in ('join','declared','direct-only'):
        assert raw_analysis.targets(mode)==packed_analysis.targets(mode)
        assert raw_analysis.must(raw_analysis.targets(mode)[0])==packed_analysis.must(packed_analysis.targets(mode)[0])
print('PASS: exact generics and closures, stable cross-crate IDs, drop glue, moved guards, captured drops, vtables, branch must-init')

a=Analysis.__new__(Analysis)
a.globals=['G'];a.bit={'G':1};a.once_at={('singleton',0):1};a.once_drop={('singleton',0):[]}
a.protocol={'atomic':{'entry_classes':[]}};a.atomic_entries=[];a.deferred=[]
def node(name,calls,guards=[]):return {'definition':name,'calls':calls,'guard_locals':guards}
root_call={'bb':0,'guards':[1],'span':'fixture:1','kind':'direct'}
once_call={'bb':0,'guards':[],'span':'fixture:2','kind':'direct'}
a.fs={'root':node('root',[root_call],[{'local':1,'type':'Guard'}]),'singleton':node('singleton',[once_call]),'sleep':node('ostd::task::atomic_mode::might_sleep',[])}
a.sites={('root',0):root_call,('singleton',0):once_call}
targets={('root',0):{'singleton'},('singleton',0):{'sleep'}}
assert len(a.sleep(targets,{'root':0},{},True)[0])==1
assert len(a.sleep(targets,{'root':1},{},True)[0])==0
assert len(a.sleep(targets,{'root':1},{},False)[0])==1
# Destruction is retained even when the initializer cannot execute.
a.once_drop[('singleton',0)]=['sleep']
assert len(a.sleep(targets,{'root':1},{},True)[0])==1
print('PASS: provided-sensitive Once suppression retains captured destructor effects')
