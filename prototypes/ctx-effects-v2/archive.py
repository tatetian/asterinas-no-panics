#!/usr/bin/env python3
"""Deduplicate repeated metadata instances before archiving the driver facts."""
import argparse,gzip,json,time
from pathlib import Path
from legacy import read_json

def archive(raw,dest):
    started=time.monotonic()
    fs={};statics={};vtables={};boundaries={};crates=[]
    for p in sorted(raw.glob('*.json')):
        cr=read_json(p);crates.append(cr['crate'])
        for f in cr['functions']:
            if f['id'] not in fs or f['crate']==cr['crate']:fs[f['id']]=f
        statics.update({s['id']:s for s in cr['statics']})
        for v in cr['vtables']:vtables[(v['function'],v['bb'],v['source_type'],v['target_type'])]=v
        boundaries.update({b['id']:b for b in cr['boundaries']})
    # Retain all inference inputs. Argument provenance is needed for Once
    # parameters and unwrap matching; other arguments retain local identities for
    # guard-escape checks. Source snippets are diagnostics only at guarded sites.
    import re
    for f in fs.values():
        for key in ('display','arg_count','generic','closure'):f.pop(key,None)
        if f['crate'] not in crates and not f['guard_locals'] and not f['trait_method']:f.pop('instance',None)
        for c in f['calls']:
            if not c['guards']:c.pop('source',None)
            if c['kind']!='fn-pointer':c.pop('pointer_targets',None)
            if c.get('callback_drop_targets') is None:c.pop('callback_drop_targets',None)
            args=c.get('args',[])
            display=c.get('callee_name') or ''
            if not any(re.search(r'\bOnce<',a['type']) for a in args) and not display.endswith(('::unwrap','::expect')) and not any(x in display for x in ('::forget','ManuallyDrop','Box::new','Arc::new')):
                c.pop('args',None)
            for arg in c.get('args',[]):
                if not re.search(r'\bOnce<',arg['type']):arg['type']='';arg['statics']=[]
    payload=dict(schema=2,crate='merged',analyzed_crates=crates,functions=list(fs.values()),statics=list(statics.values()),vtables=list(vtables.values()),boundaries=list(boundaries.values()))
    # Negative JSON integers encode interned strings; MIR indices are nonnegative.
    # Sharing strings across the whole image avoids gzip's small dictionary window.
    strings=[];index={}
    def encode(v):
        if isinstance(v,str):
            if v not in index:index[v]=len(strings);strings.append(v)
            return -index[v]-1
        if isinstance(v,list):
            for j,x in enumerate(v):v[j]=encode(x)
            return v
        if isinstance(v,dict):
            for k,x in v.items():v[k]=encode(x)
            return v
        assert not isinstance(v,int) or v>=0
        return v
    encoded=encode(payload)
    dest.mkdir(exist_ok=True,parents=True)
    with gzip.open(dest/'image.json.gz','wt',compresslevel=9) as out:
        json.dump(dict(encoding='interned-strings-v1',strings=strings,payload=encoded),out,separators=(',',':'))
    (dest.parent/'archive-time.json').write_text(json.dumps({'seconds':time.monotonic()-started}))
    print('archived',len(fs),'instances;',sum(p.stat().st_size for p in dest.glob('*')),'bytes',flush=True)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('raw',type=Path);ap.add_argument('dest',type=Path);a=ap.parse_args();archive(a.raw,a.dest)
