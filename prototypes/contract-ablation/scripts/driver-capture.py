#!/usr/bin/env python3
"""Transparent Flux driver wrapper: retain raw diagnostics before Cargo shortens them."""
import os,sys,json,pathlib,subprocess,gzip
args=sys.argv[1:]
crate=args[args.index('--crate-name')+1] if '--crate-name' in args else None
logdir=next((a.split('=',1)[1] for a in args if a.startswith('-Flog-dir=')),None)
verified='-Fverify=on' in args
# Include filters must never hide extern declarations in the spec crates.
if crate != 'aster_core': args=[a for a in args if not a.startswith('-Finclude=')]
if crate=='aster_core':
    p=pathlib.Path('/root/Workspace/asterinas-no-panic/no-panic/prototypes/contract-ablation/results/core-invocation.json')
    p.write_text(json.dumps(dict(args=args,cwd=os.getcwd(),env={k:v for k,v in os.environ.items() if k in ['LD_LIBRARY_PATH','FLUX_SYSROOT','FLUXFLAGS','RUSTUP_TOOLCHAIN','OUT_DIR','VDSO_LIBRARY_DIR'] or (k.startswith('CARGO_') and k!='CARGO_MAKEFLAGS')}),indent=2))
    if logdir:
        pathlib.Path(logdir).mkdir(parents=True,exist_ok=True)
        (pathlib.Path(logdir)/'invocation.json').write_text(p.read_text())
if crate and verified and logdir:
    pathlib.Path(logdir).mkdir(parents=True,exist_ok=True)
    name='driver-stderr.jsonl' if crate=='aster_core' else crate+'-driver-stderr.jsonl'
    with gzip.open(pathlib.Path(logdir)/(name+'.gz'),'wb') as f:
        child=subprocess.Popen(['/root/.flux/sysroot/bin/flux-driver']+args,stderr=subprocess.PIPE)
        for line in child.stderr:
            f.write(line);sys.stderr.buffer.write(line);sys.stderr.buffer.flush()
        sys.exit(child.wait())
os.execv('/root/.flux/sysroot/bin/flux-driver',['flux-driver']+args)
