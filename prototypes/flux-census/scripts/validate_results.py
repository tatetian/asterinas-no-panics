#!/usr/bin/env python3
import pathlib,json,collections
O=pathlib.Path(__file__).resolve().parents[1];x=json.loads((O/'results/census.json').read_text())
for r in x['runs']:
 assert r['completed'],r['stage']
 c=r['counts']
 assert sum(r['histogram'].values())==r['error_count']==r['compiler_reported_errors']
 assert c['functions_checked']==c['zero_error_functions']+c['with_error_functions']
 assert c['bodies_checked']==c['functions_checked']+c['statics_checked']
 assert c['bodies_checked']==r['timing']['count']
 assert c['functions_checked']==r['function_timing']['count']
 assert sum(m.get('functions_checked',0) for m in r['modules'].values())==c['functions_checked']
 assert sum(m['obligations'] for m in r['modules'].values())==r['error_count']
 assert r['unattributed_errors']==0
 assert not any(any(k in e['message'] for k in ['internal flux error','internal compiler error','fixpoint query timed out']) for e in r['errors'])
 assert r['non_test_histogram']==r['histogram']
 assert c['unresolved_body_kinds']==0
 inv=json.loads((O/'results'/r['stage']/'invocation.json').read_text())
 assert all(a not in ['ktest','test'] for i,a in enumerate(inv['args']) if i and inv['args'][i-1]=='--cfg')
 assert '-Fno-panic=true' in inv['args'] and '-Fcheck-overflow=lazy' in inv['args']
 assert 'always-encode-mir' in ' '.join(inv['args']) or r['stage'].startswith('baseline')
 assert len(json.loads((O/'results'/r['stage']/'exclusions-at-run.json').read_text()))<=len(x['exclusions'])
 assert set(b['path'] for b in r['bodies'])<=set(b['path'] for b in x['runs'][0]['bodies']), 'Unexpected new checked definitions'
 assert r['counts']['call_graph_nodes']==0
for m in x['matched_function_comparison']:
 assert sum(m['histogram'].values())==m['error_count']
 assert m['functions_checked']==x['matched_function_comparison'][0]['functions_checked']
assert len(x['callee_audit']['top_150'])==150
assert all(c.get('source') and c.get('condition') for c in x['callee_audit']['top_150'])
c=x['exclusion_coverage'];assert c['unexplained']==0
assert c['body_inventory']==x['runs'][-1]['counts']['bodies_checked']+c['excluded_function_bodies']+c['excluded_static_initializers']
assert len({a['path'] for a in c['items']})==len(c['items'])
for row in x['dependency_status'].values():
 s=pathlib.Path(row['manifest']).read_text().split('[package.metadata.flux]')[-1]
 assert 'no-panic' not in s
print('All census totals, attribution, stage populations, cfgs, exclusions and top-150 audit records validated.')
