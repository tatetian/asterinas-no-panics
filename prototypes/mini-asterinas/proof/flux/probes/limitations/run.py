from pathlib import Path
import subprocess,os,json
root=Path(__file__).resolve().parents[2];os.chdir(root)
# Reuse precisely the positive/negative probe compilation environment, without running it.
ns={'__file__':str(root/'probes/run.py')};exec((root/'probes/run.py').read_text().split('results={}')[0],ns)
env=ns['env'];out={}
for file in sorted((root/'probes/limitations').glob('*.rs')):
 (root/'probes/active.rs').write_text(file.read_text())
 p=subprocess.run(['cargo','+nightly-2026-11-23','flux','check','--manifest-path','probes/Cargo.toml','--target','x86_64-unknown-none','--message-format','short','-j4'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
 file.with_suffix('.log').write_text(p.stdout)
 expected={'anonymous_closure.rs':'error[E0107]', 'any_extern.rs':'unsupported type Type::TraitObject', 'filter.rs':'projections.rs:402', 'retain_capture.rs':'infer.rs:961', 'try_into_length.rs':'a precondition cannot be proved', 'vec_slice_length.rs':'panicking::panic', 'drop_effect.rs':None, 'ref_div_result.rs':'error[E0999]'}[file.name]
 reproduced=(p.returncode==0) if expected is None else (p.returncode!=0 and expected in p.stdout)
 out[file.name]=dict(exit=p.returncode,reproduced=reproduced,diagnostics=[x for x in p.stdout.splitlines() if ': error' in x])
print(json.dumps(out,indent=2));(root/'probes/limitations/results.json').write_text(json.dumps(out,indent=2)+'\n')
(root/'probes/active.rs').write_text((root/'probes/positive/lib.rs').read_text())

raise SystemExit(not all(r['reproduced'] for r in out.values()))
