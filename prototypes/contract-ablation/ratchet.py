#!/usr/bin/env python3
"""Exit 1 on new open obligation IDs; body rows are not obligations."""
import argparse,gzip,json,pathlib

def ids(path):
    p=pathlib.Path(path)
    if p.suffix=='.txt':return set(p.read_text().splitlines())
    opener=gzip.open if p.suffix=='.gz' else open
    with opener(p,'rt') as f:
        return {r['id'] for l in f if (r:=json.loads(l)).get('record') in ['obligation','limitation'] and r['status']=='open'}
def bodies(path):
    p=pathlib.Path(path)
    if p.suffix=='.txt':return None
    opener=gzip.open if p.suffix=='.gz' else open
    with opener(p,'rt') as f:return {r['id'] for l in f if (r:=json.loads(l)).get('record')=='body'}
def compare(before,after):
    a,b=ids(before),ids(after)
    old_bodies,new_bodies=bodies(before),bodies(after)
    return dict(before=len(a),after=len(b),new=sorted(b-a),resolved=sorted(a-b),missing_bodies=sorted(old_bodies-new_bodies) if old_bodies is not None and new_bodies is not None else [])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('before');p.add_argument('after');p.add_argument('--output');a=p.parse_args();r=compare(a.before,a.after)
    if a.output:pathlib.Path(a.output).write_text(json.dumps(r,indent=2)+'\n')
    print(json.dumps({k:len(v) if isinstance(v,list) else v for k,v in r.items()},indent=2))
    raise SystemExit(bool(r['new'] or r['missing_bodies']))
