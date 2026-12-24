#!/usr/bin/env python3
import os,sys,json,pathlib,subprocess,gzip
O=pathlib.Path(__file__).resolve().parent.parent
args=sys.argv[1:]; crate=args[args.index('--crate-name')+1] if '--crate-name' in args else None
if crate in ('aster_core','stoic_sched_specs','flux_core','flux_alloc'):
 d=O/'logs/invocations'; d.mkdir(exist_ok=True)
 keys={'LD_LIBRARY_PATH','FLUX_SYSROOT','FLUXFLAGS','RUSTUP_TOOLCHAIN','OUT_DIR','VDSO_LIBRARY_DIR','CARGO_MANIFEST_DIR','CARGO_MANIFEST_PATH'}
 env={k:v for k,v in os.environ.items() if k in keys or k.startswith('CARGO_PKG_')}
 (d/(crate+'.json')).write_text(json.dumps(dict(args=args,cwd=os.getcwd(),env=env),indent=2))
if crate=='aster_core':
 if os.environ.get('STOIC_DUMP_MIR'):
  args += ['-Zdump-mir=analysis & sched', '-Zdump-mir-dir='+os.environ['STOIC_DUMP_MIR']]
 label=os.environ.get('STOIC_RUN_LABEL','capture')
 with gzip.open(O/'logs'/(label+'-raw.jsonl.gz'),'wb') as f:
  child=subprocess.Popen(['/root/.flux/sysroot/bin/flux-driver']+args,stderr=subprocess.PIPE)
  for line in child.stderr:
   f.write(line);sys.stderr.buffer.write(line);sys.stderr.buffer.flush()
  sys.exit(child.wait())
os.execv('/root/.flux/sysroot/bin/flux-driver',['flux-driver']+args)
