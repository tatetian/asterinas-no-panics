#!/usr/bin/env python3
"""Behavior tests for de-duplication, line-independent IDs, and ratchet failure."""
import copy,gzip,json,pathlib,sys,tempfile
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import ledger,ratchet
r=dict(errors=[dict(function='m::f',file='a.rs',line=4,column=2,kind='assert',message='assertion might fail',callee=None)]*2,bodies=[dict(path='m::f',file='a.rs',signature_line=1,errors=2,body_kind='function'),dict(path='m::g',file='a.rs',signature_line=9,errors=0,body_kind='function')])
a=ledger.records(r);assert len(a)==3 and a[0]['diagnostic_count']==2 and a[-1]['status']=='clean'
b=copy.deepcopy(r)
for e in b['errors']:e['line']+=20
assert [x['id'] for x in a]==[x['id'] for x in ledger.records(b)]
with tempfile.TemporaryDirectory() as t:
 p=pathlib.Path(t)
 for name,rows in [('a',a),('b',a+[dict(a[0],id='m::new::S1::1')]),('lost',a[:-1])]:
  with gzip.open(p/(name+'.gz'),'wt') as f:
   for row in rows:f.write(json.dumps(row)+'\n')
 c=ratchet.compare(p/'a.gz',p/'b.gz');assert c['new']==['m::new::S1::1'] and not c['resolved']
 lost=ratchet.compare(p/'a.gz',p/'lost.gz');assert lost['missing_bodies']==['aster_core::m::g::body']
 c=ratchet.compare(p/'a.gz',p/'a.gz');assert not c['new'] and not c['resolved']
assert not c['missing_bodies']
print('ledger/ratchet behavioral checks passed')

tool=copy.deepcopy(r);tool['errors'][0]=dict(tool['errors'][0],kind='flux-internal',message='fixpoint query timed out');t=ledger.records(tool);assert t[0]['record']=='limitation' and t[0]['sink'] is None
