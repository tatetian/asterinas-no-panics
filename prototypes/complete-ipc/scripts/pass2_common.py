import json
from pathlib import Path
OUT=Path(__file__).resolve().parent.parent
ROOT=Path('/root/no-panic-tools/aster-exp8')
def record(id,category,tier,contract,evidence,condition=None,used=0):
 p=OUT/'trust-ledger.json';a=json.loads(p.read_text());a=[x for x in a if x['id']!=id]
 a.append(dict(id=id,category=category,tier=tier,contract=contract,evidence=evidence,condition_not_modelled=condition,used_by=used,audit_status='source-reviewed'))
 p.write_text(json.dumps(a,indent=2)+'\n')
def append(path,text):
 p=OUT/'specs'/path;p.write_text(p.read_text()+text)
