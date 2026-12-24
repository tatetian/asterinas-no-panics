from pathlib import Path
import subprocess,json,hashlib,difflib,collections,re
O=Path(__file__).resolve().parent.parent;R=Path('/root/no-panic-tools/aster-exp7');BASE=Path('/root/no-panic-tools/aster-exp5');PREV=Path('/root/Workspace/asterinas-no-panic/no-panic/prototypes/verified-sched')
start=json.loads((O/'logs/start-source-sha256.json').read_text());changed=[];parts=[]
for file,oldhash in start.items():
 p=R/file
 if p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()!=oldhash:
  assert hashlib.sha256((BASE/file).read_bytes()).hexdigest()==oldhash,('baseline changed',file)
  d=subprocess.run(['git','diff','--no-index','--',str(BASE/file),str(p)],stdout=subprocess.PIPE).stdout.decode()
  d=''.join((line.replace('a'+str(BASE)+'/', 'a/').replace('b'+str(R)+'/', 'b/') if line.startswith(('diff --git ', '--- ', '+++ ')) else line) for line in d.splitlines(True))
  parts.append(d);changed.append(file)
(O/'patches/kernel-and-wiring.patch').write_text(''.join(parts))
parts=[]
for p in sorted((O/'specs').rglob('*')):
 if p.is_file() and p.suffix in ('.rs','.toml','.lock'):
  rel=p.relative_to(O/'specs');old=PREV/'specs'/rel
  if not old.exists() or old.read_bytes()!=p.read_bytes():
   d=subprocess.run(['git','diff','--no-index','--',str(old) if old.exists() else '/dev/null',str(p)],stdout=subprocess.PIPE).stdout.decode()
   d=''.join((line.replace('a'+str(PREV)+'/', 'a/').replace('b'+str(O)+'/', 'b/') if line.startswith(('diff --git ', '--- ', '+++ ')) else line) for line in d.splitlines(True));parts.append(d)
(O/'patches/specs.patch').write_text(''.join(parts))
# Physical costs, measured against the exact starting clone, excluding commentary/attributes for executable lines.
def is_code(line):
 s=line.strip();return bool(s) and not s.startswith(('//','/*','*','#[','#!['))
kind=collections.Counter();added=removed=0;perfile=[]
for file in changed:
 if not file.endswith('.rs'):continue
 old=(BASE/file).read_text().splitlines();new=(R/file).read_text().splitlines();a=b=0
 for tag,i,j,k,l in difflib.SequenceMatcher(None,old,new,autojunk=False).get_opcodes():
  if tag=='equal':continue
  for line in new[k:l]:
   if 'flux::' in line:
    m=re.search(r'flux::(\w+)',line)
    if m:kind[m[1]]+=1
  a+=sum(map(is_code,new[k:l]));b+=sum(map(is_code,old[i:j]))
 added+=a;removed+=b;perfile.append(dict(file=file,code_lines_added=a,code_lines_removed=b))
# Three narrowly bounded fix proposal regions; all other edits preserve intended scheduler behavior.
fix_regions=[('kernel/core/src/sched/sched_class/time.rs','fn tsc_factors()', '/// The base time slice'),('kernel/core/src/sched/sched_class/fair.rs','    fn time_slice(', '\n}\n\nimpl SchedClassRq'),('kernel/core/src/sched/sched_class/real_time.rs','    fn pop(', '    fn peek_prio')]
fixadd=fixremove=0;fixcost=[]
for file,left,right in fix_regions:
 old=(BASE/file).read_text();new=(R/file).read_text();os=old[old.index(left):old.index(right,old.index(left))].splitlines();ns=new[new.index(left):new.index(right,new.index(left))].splitlines();a=b=0
 for tag,i,j,k,l in difflib.SequenceMatcher(None,os,ns,autojunk=False).get_opcodes():
  if tag!='equal':a+=sum(map(is_code,ns[k:l]));b+=sum(map(is_code,os[i:j]))
 fixadd+=a;fixremove+=b;fixcost.append(dict(file=file,code_lines_added=a,code_lines_removed=b))
# The GcdState field representation is part of the clock fix, although declared below the region.
p=R/'kernel/core/src/sched/sched_class/time.rs';state=p.read_text().split('struct GcdState {')[1];extra=sum(map(is_code,('struct GcdState {'+state).splitlines()));fixadd+=extra;fixcost[0]['code_lines_added']+=extra
summary=dict(changed_clone_files=changed,kernel_annotation_lines_added_by_kind=dict(kind),executable_lines=dict(added=added,removed=removed,fix_proposals_added=fixadd,fix_proposals_removed=fixremove,behavior_preserving_added=added-fixadd,behavior_preserving_removed=removed-fixremove),per_file=perfile,fix_regions=fixcost,method='Physical changed nonblank, noncomment, nonattribute Rust lines; counts include signatures, braces and imports. This is line churn, not AST statements. Regions classify all clock-ratio implementation changes, widened fair time_slice and bitmap recovery as fix proposals.')
(O/'logs/change-cost.json').write_text(json.dumps(summary,indent=2)+'\n')
(O/'logs/inherited-exclusions.json').write_bytes((PREV/'logs/inherited-exclusions.json').read_bytes())
(O/'logs/baseline-residuals.json').write_bytes((PREV/'logs/residual-diagnostics.json').read_bytes())
print(json.dumps({k:v for k,v in summary.items() if k not in ('per_file','fix_regions')},indent=2))
