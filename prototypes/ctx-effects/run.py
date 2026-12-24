#!/usr/bin/env python3
"""Reproduce the isolated kernel check, with disk limits and compressed artifacts."""
import argparse, gzip, json, os, shutil, subprocess, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLCHAIN = 'nightly-2026-11-16'

def disk_guard(target):
    free = shutil.disk_usage('/').free
    size = sum(p.stat().st_size for p in target.rglob('*') if p.is_file()) if target.exists() else 0
    if free < 10 * 1024**3 or size >= 5 * 1024**3:
        raise RuntimeError(f'Disk limit: free={free}, target={size}; stopping')
    return {'free_bytes': free, 'target_bytes': size}

def run(command, *, cwd, env, target, logfile=None):
    disk_guard(target)
    print('Running:', ' '.join(map(str, command)), flush=True)
    with (open(logfile, 'w') if logfile else open(os.devnull, 'w')) as log:
        p = subprocess.Popen(command, cwd=cwd, env=env, stdout=log if logfile else None, stderr=subprocess.STDOUT if logfile else None, start_new_session=True)
        try:
            while p.poll() is None:
                time.sleep(2)
                disk_guard(target)
        except BaseException:
            import signal
            os.killpg(p.pid, signal.SIGTERM)
            p.wait()
            raise
        if p.returncode:
            raise RuntimeError(f'Command failed ({p.returncode}); see {logfile}')

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--source',type=Path,default=Path('/root/Workspace/asterinas-no-panic'))
    ap.add_argument('--kernel',type=Path,default=Path('/root/no-panic-tools/aster-exp3'))
    ap.add_argument('--target',type=Path,default=Path('/root/no-panic-tools/target-ctx'))
    ap.add_argument('--out',type=Path,default=HERE/'results')
    args=ap.parse_args()
    if args.kernel.resolve()==args.source.resolve():
        raise RuntimeError('Build clone must differ from read-only source')
    args.out.mkdir(parents=True,exist_ok=True)
    env=dict(os.environ,CARGO_NET_OFFLINE='true',CARGO_INCREMENTAL='0',CARGO_PROFILE_DEV_DEBUG='0')
    if not args.kernel.exists():
        run(['git','clone','--local','--no-hardlinks',str(args.source),str(args.kernel)],cwd=HERE,env=env,target=args.target)
    env['CARGO_TARGET_DIR']=str(args.target/'driver')
    env['RUSTFLAGS']='-C rpath=yes'
    run(['cargo','+'+TOOLCHAIN,'build','--offline','--manifest-path',str(HERE/'stoic-ctx/Cargo.toml')],cwd=HERE,env=env,target=args.target)
    driver=args.target/'driver/debug/stoic-ctx'
    run(['python3',str(HERE/'tests/check.py'),str(driver)],cwd=HERE,env=env,target=args.target)
    raw=args.target/'ctx-facts'
    raw.mkdir(parents=True,exist_ok=True)
    for f in raw.glob('*.json'):
        f.unlink()
    # Cargo does not track fact files. Force local bodies to be checked even when
    # the build cache is warm; only timestamps in the isolated clone are changed.
    for source in args.kernel.rglob('*.rs'):
        source.touch()
    env.update(CARGO_TARGET_DIR=str(args.target),VDSO_LIBRARY_DIR='/root/linux_vdso',
        RUSTFLAGS='--check-cfg cfg(ktest) -C no-redzone=y -C relocation-model=static -C target-feature=+ermsb -Zalways-encode-mir -Zmir-opt-level=0',
        RUSTC_WRAPPER=str(driver),STOIC_CTX_ROOT=str(args.kernel),STOIC_CTX_OUT=str(raw))
    run(['cargo','+'+TOOLCHAIN,'check','-p','asterinas','--target','x86_64-unknown-none','-Zbuild-std=core,alloc,compiler_builtins','-Zbuild-std-features=compiler-builtins-mem'],cwd=args.kernel/'kernel',env=env,target=args.target,logfile=args.out/'build.log')
    metadata=args.target/'ctx-metadata.json'
    run(['cargo','+'+TOOLCHAIN,'metadata','--offline','--format-version','1'],cwd=args.kernel,env=env,target=args.target,logfile=metadata)
    run(['python3',str(HERE/'analyze.py'),'--facts',str(raw),'--kernel',str(args.kernel),'--metadata',str(metadata),'--out',str(args.out)],cwd=HERE,env=env,target=args.target)
    facts=args.out/'facts'
    facts.mkdir(exist_ok=True)
    for old in facts.glob('*.json.gz'):
        old.unlink()
    for f in raw.glob('*.json'):
        with open(f,'rb') as src, gzip.open(facts/(f.name+'.gz'),'wb',compresslevel=9) as dst:
            shutil.copyfileobj(src,dst)
    with open(metadata,'rb') as src,gzip.open(args.out/'cargo-metadata.json.gz','wb',compresslevel=9) as dst:
        shutil.copyfileobj(src,dst)
    size=sum(p.stat().st_size for p in args.out.rglob('*') if p.is_file())
    if size>=20_000_000:
        raise RuntimeError(f'Result budget exceeded: {size} bytes')
    revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=args.kernel,text=True).strip()
    version=subprocess.check_output(['rustc','+'+TOOLCHAIN,'-Vv'],text=True)
    (args.out/'run.json').write_text(json.dumps(dict(revision=revision,rustc=version,architecture='x86_64-unknown-none',profile='dev',package='asterinas',default_features=True,results_bytes=size,**disk_guard(args.target)),indent=2)+'\n')

if __name__=='__main__': main()
