#!/usr/bin/env python3
"""Compare retained examples without writing into their source directories."""
import argparse
import concurrent.futures
import datetime
import json
import hashlib
import signal
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OLD = '94a2273'
NEW = '9f00f61850'


def execute(command, cwd, env, timeout=60):
    start = time.monotonic()
    p = subprocess.Popen(command, cwd=cwd, env=env, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, text=True, start_new_session=True)
    try:
        stdout, stderr = p.communicate(timeout=timeout)
        output, code = stdout + stderr, p.returncode
    except subprocess.TimeoutExpired:
        # Flux launches a driver and solver; stop the whole process group.
        os.killpg(p.pid, signal.SIGKILL)
        stdout, stderr = p.communicate()
        output, code = stdout + stderr, None
    output = re.sub(r'\x1b\[[0-9;]*m', '', output)
    if code is None or re.search(r'time(?:d? ?out| limit)|Timeout', output):
        result = 'timeout'
    elif any(s in output for s in ('internal flux error', 'internal compiler error',
                                   "thread 'rustc'", 'fixpoint crash', 'Fixpoint Crash')):
        result = 'internal error'
    else:
        result = 'accepted' if code == 0 else 'rejected'
    locations = sorted(set(re.findall(r'(?:crates/)?flux-[\w-]+/src/[\w/.-]+\.rs:\d+(?::\d+)?', output)))
    return dict(result=result, exit=code, seconds=round(time.monotonic()-start, 3),
                locations=locations, output=output, command=command)


def installation(value, sysroot, expected):
    path = Path(shutil.which(value) or value).absolute()
    if path.is_dir():
        sysroot = str(path)
        path = path / 'bin/flux'
    env = os.environ.copy()
    env.pop('FLUX_SYSROOT', None)
    env.pop('FLUXFLAGS', None)
    env.pop('FLUX_DRIVER', None)
    if sysroot:
        env['FLUX_SYSROOT'] = str(Path(sysroot).resolve())
    elif path.parent.name == 'bin' and (path.parent.parent / 'lib').is_dir() and path.parent.parent.name == 'sysroot':
        env['FLUX_SYSROOT'] = str(path.parent.parent)
    version = subprocess.check_output([str(path), '--version'], env=env, text=True).strip()
    if expected not in version:
        raise SystemExit(f'Expected {expected}, got {version}')
    return path, env, version


def cases():
    found = []
    def add(path, family, variant='no-panic', flags=(), dependency=None, evidence=None):
        found.append(dict(path=str(path.relative_to(ROOT)), family=family, variant=variant,
                          flags=list(flags), dependency=dependency, runtime_evidence=evidence))
    refine = ROOT / 'prototypes/refinement-probes'
    for path in sorted(refine.glob('p*.rs')):
        if path.name.startswith('p01_'):  # The design's cfg gate, not a Flux issue.
            continue
        log = path.with_name(path.stem + '.runtime.log')
        log = refine / 'logs' / log.name
        evidence = str(log.relative_to(ROOT)) if log.exists() and 'panicked at' in log.read_text() else None
        for mode in ('no-panic', 'refine'):
            add(path, 'refinement', mode, evidence=evidence)
    sound = ROOT / 'prototypes/flux-census/soundness-probes'
    for path in sorted(sound.glob('*.rs')):
        if path.name == 'external.rs' or not path.with_suffix('.log').exists():
            continue
        log = path.with_suffix('.runtime.log')
        evidence = str(log.relative_to(ROOT)) if log.exists() and 'panicked at' in log.read_text() else None
        add(path, 'effects', dependency='external', evidence=evidence)
        if path.stem in ('overflow_add', 'overflow_mul', 'overflow_neg'):
            add(path, 'effects', 'overflow-none', dependency='external', evidence=evidence)
    for path in sorted((ROOT / 'prototypes/flux-census/repros').glob('*.rs')):
        add(path, 'repro')
    for path in sorted((ROOT / 'prototypes/patterns/flux/experiments').glob('*.rs')):
        add(path, 'pattern', 'encoding', ['--cfg', 'flux_good'] if path.stem == 'p16_annotated_iterator' else [])
    for name in ('lock_invariant', 'lock_invariant_broken', 'lock_twice', 'wrapping_guard',
                 'trait_not_repeated', 'trait_repeated', 'trait_zero', 'p11_trusted_mutant'):
        add(ROOT / f'prototypes/patterns/flux/book-examples/{name}.rs', 'pattern', 'good', ['--cfg', 'flux_good'])
    for name in ('p03_loop_index', 'p06_dynamic_type', 'p11_locked_collection',
                 'p16_iterator_closure', 'p19_strings_formatting', 'p20_sleep_in_atomic'):
        add(ROOT / f'prototypes/patterns/flux/{name}.rs', 'pattern', 'good', ['--cfg', 'flux_good'])
    for name in ('caller', 'control'):
        add(refine / f'asm-dependency/{name}.rs', 'assembly', dependency='dep')
    add(ROOT / 'prototypes/contract-ablation/repros/iterator-control/lib.rs', 'iterator', 'bundled-model')
    for name in ('boxed_trait', 'boxed_fn_once', 'masked_index', 'duplicate_feature'):
        add(HERE / f'examples/{name}.rs', 'repro')
    for mode in ('repeated', 'rebound'):
        add(HERE / 'examples/guard_place.rs', 'pattern', mode, ['--cfg', mode])
    for mode in ('index', 'get'):
        add(HERE / 'examples/element_type.rs', 'pattern', mode, ['--cfg', mode, '-Fstd-extern-specs'])
    for strategy in ('abort', 'unwind'):
        add(HERE / 'examples/abort_checks.rs', 'abort', strategy, [f'-Cpanic={strategy}'])
        add(HERE / 'examples/abort_caller.rs', 'abort', strategy, [f'-Cpanic={strategy}'], dependency='abort_library_' + strategy)
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', default=os.environ.get('FLUX_BASELINE', 'flux'), help='Flux executable or sysroot for 94a2273 installation')
    parser.add_argument('--latest', default=os.environ.get('FLUX_LATEST'), help='Flux executable or sysroot for 9f00f61850')
    parser.add_argument('--baseline-sysroot', default=os.environ.get('FLUX_BASELINE_SYSROOT'))
    parser.add_argument('--latest-sysroot', default=os.environ.get('FLUX_LATEST_SYSROOT'))
    parser.add_argument('--patched-driver', default=os.environ.get('FLUX_STATUS_PATCHED_DRIVER'), help='Optional already-built baseline driver with the G.14 patch; used only for a separate control')
    parser.add_argument('--solver-bin', default=os.environ.get('FLUX_STATUS_SOLVER_BIN'), help='Directory containing fixpoint and z3; defaults to the baseline executable directory')
    parser.add_argument('--rustc', default=os.environ.get('FLUX_STATUS_RUSTC', 'rustc'))
    parser.add_argument('--toolchain', default='nightly-2026-11-23')
    parser.add_argument('--jobs', type=int, choices=range(1, 6), default=5)
    parser.add_argument('--timeout', type=float, default=60)
    args = parser.parse_args()
    if not args.latest:
        parser.error('--latest or FLUX_LATEST is required')
    installs = {OLD: installation(args.baseline, args.baseline_sysroot, OLD),
                NEW: installation(args.latest, args.latest_sysroot, NEW)}
    solver_bin = Path(args.solver_bin) if args.solver_bin else installs[OLD][0].resolve().parent
    for _, env, _ in installs.values():
        env['PATH'] = str(solver_bin) + os.pathsep + env.get('PATH', '')
        for solver in ('fixpoint', 'z3'):
            if not shutil.which(solver, path=env['PATH']):
                raise SystemExit(f'Missing {solver}; use --solver-bin')
    start = time.monotonic()
    records = cases()
    for record in records:
        record['source_sha256'] = hashlib.sha256((ROOT / record['path']).read_bytes()).hexdigest()
        if 'abort_caller' in record['path']:
            record['runtime_evidence'] = 'results.json:abort_runtime_witnesses'
        elif 'abort_checks' in record['path']:
            record['runtime_evidence'] = 'results.json:new_runtime_witness'
        elif 'p11_trusted_mutant' in record['path']:
            record['runtime_evidence'] = 'src/appendix/pattern-suite.md (retained report of runtime panic)'
    driver_hashes = {}
    for revision, (binary, env, _) in installs.items():
        driver = Path(env['FLUX_SYSROOT']) / 'bin/flux-driver' if env.get('FLUX_SYSROOT') else binary.resolve().with_name('flux-driver')
        driver_hashes[revision] = hashlib.sha256(driver.read_bytes()).hexdigest()
    if args.patched_driver:
        driver_hashes['patched_control'] = hashlib.sha256(Path(args.patched_driver).read_bytes()).hexdigest()
    with tempfile.TemporaryDirectory(prefix='flux-status-') as scratch:
        tmp = Path(scratch)
        rustc = [args.rustc] + (['+' + args.toolchain] if args.toolchain else [])
        deps = tmp / 'deps'
        deps.mkdir()
        for name, source in [('external', ROOT / 'prototypes/flux-census/soundness-probes/external.rs'),
                             ('dep', ROOT / 'prototypes/refinement-probes/asm-dependency/dep.rs')]:
            shutil.copy2(source, deps / source.name)
            command = [*rustc, '--edition=2024', '--crate-type=rlib', '--crate-name=' + name,
                       '-Zalways-encode-mir', '-Coverflow-checks=off', '--out-dir', str(deps), str(deps / source.name)]
            p = execute(command, deps, os.environ.copy())
            if p['exit'] != 0:
                raise SystemExit(p['output'])
        for strategy in ('abort', 'unwind'):
            source = HERE / 'examples/abort_library.rs'
            shutil.copy2(source, deps / source.name)
            command = [*rustc, '--edition=2021', '--crate-type=rlib', '--crate-name=abort_library',
                       '-Zalways-encode-mir', f'-Cpanic={strategy}', '-Coverflow-checks=off',
                       '-o', str(deps / f'libabort_library_{strategy}.rlib'), str(deps / source.name)]
            p = execute(command, deps, os.environ.copy())
            if p['exit'] != 0:
                raise SystemExit(p['output'])
        # Existing soundness witnesses already establish a panic. Only the new
        # abort-check example lacks retained runtime evidence.
        runtime = tmp / 'runtime'
        runtime.mkdir()
        shutil.copy2(HERE / 'examples/abort_checks.rs', runtime / 'abort_checks.rs')
        p = execute([*rustc, '--edition=2021', '--cfg', 'runtime', '-Coverflow-checks=off',
                     'abort_checks.rs', '-o', 'witness'], runtime, os.environ.copy())
        if p['exit'] != 0:
            raise SystemExit(p['output'])
        witness = execute([str(runtime / 'witness')], runtime, os.environ.copy())
        if witness['exit'] != 101 or 'panicked at' not in witness['output']:
            raise SystemExit('New runtime witness did not panic')

        abort_witnesses = {}
        for name, expression in [('divide', 'divide(1, std::hint::black_box(0))'),
                                 ('index', 'index(&[], std::hint::black_box(0))')]:
            (runtime / 'caller.rs').write_text('extern crate abort_library;\nfn main() { let _ = abort_library::' + expression + '; }\n')
            p = execute([*rustc, '--edition=2021', '--extern', f'abort_library={deps}/libabort_library_unwind.rlib',
                         'caller.rs', '-o', 'caller'], runtime, os.environ.copy())
            if p['exit'] != 0:
                raise SystemExit(p['output'])
            p = execute([str(runtime / 'caller')], runtime, os.environ.copy())
            if p['exit'] != 101 or 'panicked at' not in p['output']:
                raise SystemExit('Abort-library witness did not panic')
            p['command'] = ['<temporary>/caller']
            p['output'] = p['output'].replace(str(tmp), '<temporary>')
            abort_witnesses[name] = p
        for sibling in (ROOT / 'prototypes/patterns/flux').glob('*.rs'):
            shutil.copy2(sibling, tmp / sibling.name)

        def run(job):
            index, record, revision = job
            binary, env, _ = installs[revision]
            work = tmp / f'{index}-{revision}'
            work.mkdir()
            # Include sibling .rs files for the pattern suite's path modules.
            source = ROOT / record['path']
            for sibling in source.parent.glob('*.rs'):
                shutil.copy2(sibling, work / sibling.name)
            flags = ['--edition=2021', '--crate-type=lib', '--out-dir', str(work)]
            if record['variant'] != 'refine':
                flags += ['-Fno-panic']
            flags += ['-Fcheck-overflow=' + ('none' if record['variant'] == 'overflow-none' else 'lazy')]
            if record['family'] != 'pattern':
                flags += ['-Fcatch-bugs', '-Ffixpoint-timeout=20']
            if record['family'] == 'refinement':
                flags += ['--crate-name=probe', '--cfg', 'flux', '-Adead_code', '-Aunused']
            if record['family'] == 'effects':
                flags[0] = '--edition=2024'
                flags += ['--crate-name=probe']
            if record['dependency']:
                name = record['dependency']
                crate = 'abort_library' if name.startswith('abort_library_') else name
                flags += ['--extern', f'{crate}={deps}/lib{name}.rlib', '-L', str(deps)]
            flags += record['flags']
            p = execute([str(binary), *flags, source.name], work, env, args.timeout)
            if 'failed to run fixpoint' in p['output'] or "couldn't find file" in p['output'] or 'error[E0463]' in p['output']:
                raise RuntimeError('Invalid setup: ' + p['output'])
            # Keep diagnostics and exact semantic flags, but not machine paths.
            for key in ('output',):
                p[key] = p[key].replace(str(tmp), '<temporary>')
                for b, e, _ in installs.values():
                    p[key] = p[key].replace(str(b), '<flux>')
                    if e.get('FLUX_SYSROOT'):
                        p[key] = p[key].replace(e['FLUX_SYSROOT'], '<sysroot>')
                p[key] = re.sub(r'/[^\s:]*?/(crates/flux-[^\s:]+)', r'\1', p[key])
            p['command'] = ['flux', *[s.replace(str(tmp), '<temporary>') for s in flags], source.name]
            return index, revision, p

        jobs = [(i, r, revision) for i, r in enumerate(records) for revision in installs]
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
            for i, revision, result in pool.map(run, jobs):
                records[i][revision] = result
        patched_control = None
        if args.patched_driver:
            shutil.copy2(HERE / 'examples/abort_caller.rs', runtime / 'abort_caller.rs')
            env = installs[OLD][1].copy()
            env['FLUX_DRIVER'] = str(Path(args.patched_driver).resolve())
            command = [str(installs[OLD][0]), '--edition=2021', '--crate-type=lib', '-Fno-panic',
                       '-Fcheck-overflow=lazy', '-Fcatch-bugs', '-Cpanic=abort',
                       '--extern', f'abort_library={deps}/libabort_library_abort.rlib',
                       '--out-dir', str(runtime), 'abort_caller.rs']
            patched_control = execute(command, runtime, env)
            patched_control['command'] = ['flux', *[a.replace(str(tmp), '<temporary>') for a in command[1:]]]
            patched_control['output'] = patched_control['output'].replace(str(tmp), '<temporary>')
        witness['command'] = ['<temporary>/witness']
        witness['output'] = witness['output'].replace(str(tmp), '<temporary>')
    controls = [r for r in records if Path(r['path']).name.startswith(('p18_', 'p19_', 'p25_')) and r['family'] == 'refinement']
    valid = all(r[v]['result'] == 'rejected' and 'error[E0999]' in r[v]['output'] for r in controls for v in installs)
    positive = [r for r in records if Path(r['path']).stem == 'p20_explicit_context']
    valid &= all(r[v]['result'] == 'accepted' for r in positive for v in installs)
    result = dict(date=str(datetime.date.today()), versions={v: x[2] for v, x in installs.items()},
                  patch_source='prototypes/verified-ring-buffer/flux-assert-fix.patch',
                  patched_driver_control=patched_control, abort_runtime_witnesses=abort_witnesses,
                  seconds=round(time.monotonic()-start, 2), controls_valid=valid,
                  new_runtime_witness=witness, driver_sha256=driver_hashes, examples=records)
    (HERE / 'results.json').write_text(json.dumps(result, indent=2) + '\n')
    lines = ['# Flux version comparison', '', f"Date: {result['date']}. Duration: {result['seconds']} s. Controls valid: {valid}.", '',
             f'Baseline: `{installs[OLD][2]}` from the selected installation (patch status is tested separately).',
             f'Newest: `{installs[NEW][2]}`. Host checks; abort_caller also rebuilds its dependency with each panic strategy.', '',
             'Each row is a fresh run on a temporary copy. Diagnostics, locations, commands, and runtime evidence paths are in results.json.', '',
             '| Example (under prototypes/) | Mode | 94a2273 | 9f00f61850 |', '|---|---|---|---|']
    for r in records:
        lines.append(f"| `{r['path'].removeprefix('prototypes/')}` | {r['variant']} | {r[OLD]['result']} | {r[NEW]['result']} |")
    lines += ['', '## Internal errors', '', '| Example | Version | Flux source location |', '|---|---|---|']
    for r in records:
        for v in installs:
            if r[v]['result'] == 'internal error':
                lines.append(f"| `{Path(r['path']).name}` ({r['variant']}) | {v} | {'; '.join(r[v]['locations']) or 'See diagnostic in results.json'} |")
    if patched_control:
        lines += ['', '## Separately built assertion-fix control', '',
                  f"The abort-dependency caller is **{patched_control['result']}** with the supplied patched driver. This does not replace either version column. Driver hashes and the diagnostic are in results.json."]
    (HERE / 'results.md').write_text('\n'.join(lines) + '\n')
    print(f"{len(records)} examples/modes, {result['seconds']} s; controls valid: {valid}")
    for r in records:
        if r[OLD]['result'] != r[NEW]['result']:
            print(r['path'], r['variant'], r[OLD]['result'], '->', r[NEW]['result'])
    return 0 if valid else 1


if __name__ == '__main__':
    raise SystemExit(main())
