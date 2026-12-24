#!/usr/bin/env python3
"""Extract source-level extern specification blocks and explicit trust attributes.

Counts physical Rust function contract schemas, not expanded monomorphizations.
Macro templates are marked explicitly. Full source contracts are retained in JSON.
"""
import argparse,collections,gzip,html,json,pathlib,re
ROOT=pathlib.Path(__file__).resolve().parent

def close(s,start,left,right):
    depth=0;quote=None;escape=False;i=start
    while i<len(s):
        c=s[i]
        if quote:
            if escape:escape=False
            elif c=='\\':escape=True
            elif c==quote:quote=None
        elif c=='"':quote=c
        elif s.startswith('//',i):
            j=s.find('\n',i);i=len(s) if j<0 else j;continue
        elif c==left:depth+=1
        elif c==right:
            depth-=1
            if depth==0:return i+1
        i+=1
    raise ValueError('unbalanced delimiter')

def mask_attributes(text):
    """Preserve offsets, hiding attributes and their logical fn definitions."""
    chars=list(text);pos=0
    while True:
        start=text.find('#[',pos)
        if start<0:break
        end=close(text,start+1,'[',']')
        for i in range(start,end):
            if chars[i]!='\n':chars[i]=' '
        pos=end
    return ''.join(chars)

def specs(root,active=None):
    rows=[]
    for p in sorted(pathlib.Path(root).rglob('*.rs')):
        crate=p.relative_to(root).parts[0]
        if active and crate not in active:continue
        s=p.read_text()
        for m in re.finditer(r'#\[(?:flux_attrs::)?extern_spec\b',s):
            a=m.start();end=close(s,a+1,'[',']');pos=end
            while True:
                rest=s[pos:];w=re.match(r'\s+|//[^\n]*\n',rest)
                if w:pos+=len(w[0]);continue
                if rest.startswith('#['):pos=close(s,pos+1,'[',']');continue
                break
            decl=re.match(r'(?s)(?:(?:pub|const|unsafe)\s+)*(impl\b|trait\b|struct\b|enum\b|fn\b).*?(?=[{;])',s[pos:])
            if not decl:raise ValueError(f'unparsed extern spec {p}:{s[:a].count(chr(10))+1}')
            marker=pos+len(decl[0]);stop=close(s,marker,'{','}') if s[marker]=='{' else marker+1
            contract=s[a:stop]
            preceding=s[max(0,a-600):a].splitlines()[-7:]
            cites=[l.strip().lstrip('/').strip() for l in preceding+contract.splitlines() if re.search(r'(?:Source:|Trusted:|rust/library/|Rust library/|Core impl:|ostd/src/)',l)]
            # Standard source correspondence is recorded even for inherited schemas lacking inline URLs.
            if not cites and crate in ['flux-core','flux-alloc']:
                rel=p.relative_to(pathlib.Path(root)/crate/'src').as_posix()
                cites=[f'Inherited Flux 94a2273 schema; rust/library/{"core" if crate=="flux-core" else "alloc"}/src/{rel} (module-level citation; see contract text for specifics)']
            kind=decl[1]
            fn_count=len(re.findall(r'(?m)^\s*(?:(?:const|unsafe)\s+)*fn\s+\w+',mask_attributes(contract)))
            if kind=='fn':fn_count=1
            tier='T-cond' if 'T-cond' in '\n'.join(preceding)+contract or p.name in ['conditional.rs','align.rs'] else ('T-effect' if 'T-effect' in '\n'.join(preceding)+contract or 'no_panic_if' in contract else ('T-total' if crate.startswith('stoic-') or '/total.rs' in str(p) else 'S1-import'))
            rows.append(dict(kind='extern-'+kind,item=' '.join(decl[0].split()),crate=crate,tier=tier,file=str(p.relative_to(root)),line=s[:a].count('\n')+1,contract=contract,citation='; '.join(dict.fromkeys(cites)) or 'MISSING',function_schemas=fn_count,macro_template='$' in contract))
    return rows

def kernel(root,exclusions):
    rows=[];root=pathlib.Path(root)
    coverage=json.loads((ROOT/'results/inputs/exclusion-coverage.json').read_text())['items']
    for subtree in sorted(p.name for p in root.iterdir() if p.is_dir() and not p.name.startswith('.') and p.name!='target'):
        for p in sorted((root/subtree).rglob('*.rs')):
            s=p.read_text();rel=p.relative_to(root).as_posix()
            for m in re.finditer(r'#\[(?:cfg_attr\(flux,\s*)?(?:flux::|flux_attrs::)(trusted_derive|trusted|ignore)\b[^\n]*',s):
                following=s[m.end():].lstrip();item=' '.join(following.splitlines()[:3])[:220]
                decl=re.search(r'(?m)^\s*(?:pub(?:\([^)]*\))?\s+)?(?:(?:const|unsafe|async)\s+)*(fn|struct|enum|mod)\s+(\w+)',following)
                name=decl[2] if decl else None
                if decl:item=decl[1]+' '+name
                candidates=[e for e in exclusions if (e.get('file')==rel or e.get('macro_patch')==rel) and (not name or e.get('item','').split('::')[-1]==name)]
                if len(candidates)>1 and m[1]=='trusted':
                    line=s[:m.start()].count('\n')+1
                    candidates=sorted(candidates,key=lambda e:abs(e.get('diagnostic_line',e.get('line_before',line))-line))[:1]
                why='; '.join(dict.fromkeys(e.get('reason','') for e in candidates))
                rows.append(dict(kind=m[1],item=item,file=rel,line=s[:m.start()].count('\n')+1,contract=m[0],citation=why or 'Inherited seed attribute; see census exclusions / macro-template provenance',crate='kernel' if subtree=='kernel' else 'vendored-dependency',tier='seed-exclusion',function_schemas=0,macro_template='$' in item))
    return rows

def emit(specroot,kernelroot,out,active=None):
    out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=True)
    ex=json.loads((ROOT/'results/inputs/exclusions.json').read_text())
    rows=specs(specroot,active)+kernel(kernelroot,ex)
    # Also include explicit trusted helpers in the spec library.
    for p in pathlib.Path(specroot).rglob('*.rs'):
        source=p.read_text().splitlines()
        for i,l in enumerate(source,1):
            if re.match(r'\s*#\[(?:flux::|flux_attrs::)?trusted\]\s*$',l):
                following='\n'.join(source[i:i+8]);decl=re.search(r'fn\s+(\w+)',following)
                rows.append(dict(kind='library-trusted',item=decl[1] if decl else str(p.relative_to(specroot)),file=str(p.relative_to(specroot)),line=i,contract=l+'\n'+following,citation='Inherited helper; flux-alloc/src/string.rs; rust/library/alloc/src/string.rs ToString implementation for str (abundant memory)',crate=p.relative_to(specroot).parts[0],tier='S1-import',function_schemas=0))
    stats=collections.Counter();bycrate=collections.Counter();bytier=collections.Counter();bytarget=collections.Counter()
    for r in rows:
        stats[r['kind']]+=1;bycrate[r['crate']]+=r['function_schemas'];bytier[r['tier']]+=r['function_schemas']
        if r['kind'].startswith('extern-'):
            target='core' if r['crate']=='flux-core' else 'alloc' if r['crate']=='flux-alloc' else None
            if target is None:
                text=r['item']+' '+r['citation']
                target='align_ext' if 'AlignExt' in text else 'bitflags' if 'bitflags' in r['item'] else 'alloc' if 'Arc<' in r['item'] or 'for Global' in r['item'] else 'ostd' if r['crate']=='stoic-ostd-specs' else 'core'
            r['target_crate']=target;bytarget[target]+=r['function_schemas']
    totals=dict(entries=len(rows),by_kind=dict(stats),function_schemas_by_crate=dict(bycrate),function_schemas_by_tier=dict(bytier),function_schemas_by_target_crate=dict(bytarget),macro_template_blocks=sum(r.get('macro_template',False) for r in rows),missing_citations=sum(r['citation']=='MISSING' for r in rows),note='Physical declaration schemas, macros counted once; not expanded function contracts. Tier labels classify whole extern blocks, which may mix inherited and new effects; library-stats.json counts exact per-stage additions. Exclusion attribute sites are not excluded body counts.')
    (out/'trust-stats.json').write_text(json.dumps(totals,indent=2)+'\n')
    with gzip.open(out/'trust-ledger.json.gz','wt') as f:json.dump(rows,f,separators=(',',':'))
    def esc(x):return html.escape(str(x)).replace('|','\\|').replace('\n','<br>')
    lines=['# Trust ledger','',json.dumps(totals,indent=2),'','Every extern block below is an assumption; refinements are included even without a panic effect. Macro templates count once. Full contract text is in trust-ledger.json.gz. Inherited kernel exclusions are unchanged from aster-seed; errors are matched by source file/item name (nearest recorded diagnostic for repeated names); the frozen census exclusions JSON remains authoritative.','','| Kind | Item | Contract | Citation |','|---|---|---|---|']
    for r in rows:
        attrs=' '.join(re.findall(r'#\[(?:no_panic[^\n]*|(?:sig|spec|refined_by|invariant|assoc)[^\n]*)',r['contract']))
        lines.append('| '+' | '.join(esc(x) for x in [r['kind'],f"{r['file']}:{r['line']} {r['item']}",attrs or r['contract'][:180],r['citation']])+' |')
    (out/'trust-ledger.md').write_text('\n'.join(lines)+'\n')
    return totals
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--specs',default=str(ROOT/'specs'));p.add_argument('--kernel',default='/root/no-panic-tools/aster-exp4');p.add_argument('--out',default=str(ROOT/'results'));a=p.parse_args();print(json.dumps(emit(a.specs,a.kernel,a.out),indent=2))
