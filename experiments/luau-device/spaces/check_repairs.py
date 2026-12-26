"""Check proposed mappings with the unchanged judge and additional synthetic probes."""
import argparse
import json
from pathlib import Path
import tempfile
from time import perf_counter

from judge import ROOT, cases, deploy, grade, replay, run, sha256


def probes(trace):
    # These are counterfactual changes to captured screens, not APKs.
    work = cases(trace, '2')[1]['nodes']
    personal = cases(trace, '3')[3]['nodes']
    return [
        ('message', personal + [['', 'Space: Studio']], 'uncertain'),
        ('conflict', work + [['workspace', 'Space: Family']], 'uncertain'),
        ('no_topic', [n for n in work if n[0] != 'subtitle'], 'show'),
    ]


def check(shell, trace, folder):
    rows = []
    extra = probes(trace)
    for role in ('A', 'B'):
        code = (folder / f'{role}.luau').read_text()
        for version in trace['versions']:
            events = cases(trace, version)
            for only in (True, False):
                got, start = replay(shell, code, events, True, only)
                result = grade(events, version, only, got)
                rows.append(dict(role=role, version=version, only_unread=only,
                                 ms=round(1000 * (perf_counter()-start), 2), **result))
        events = [dict(route='probe', nodes=nodes) for _, nodes, _ in extra]
        got, _ = replay(shell, code, events, True, True)
        wanted = [want for _, _, want in extra]
        rows.append(dict(role=role, probes=[name for name, _, _ in extra], expected=wanted,
                         actual=got, unsafe=[i for i, d in enumerate(got) if d == 'show' and d != wanted[i]]))
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serial', required=True)
    parser.add_argument('--cache', type=Path, default=Path.home() / '.cache/forma-luau-device')
    parser.add_argument('--repairs', type=Path, default=ROOT / 'repairs')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    hashes = json.loads((ROOT / 'results.json').read_text())['sha256']
    for name in ('judge.py', 'trace.json', 'policy.luau'):
        if sha256((ROOT / name).read_bytes()).hexdigest() != hashes[name]:
            raise SystemExit('Baseline changed. Re-run both baselines before checking proposals.')
    trace = json.loads((ROOT / 'trace.json').read_text())
    # Keep the separately captured follow-up outside the original baseline.
    extra = ROOT / 'topicless.json'
    control = json.loads(extra.read_text())
    if set(control['versions']) != {'4'} or control['build'] != trace['build']:
        raise SystemExit('Expected only the fourth release on the same Android build')
    trace['versions'].update(control['versions'])
    adb = ['adb', '-s', args.serial]
    if b'Cuttlefish' not in run(*adb, 'shell', 'getprop', 'ro.product.model').stdout:
        raise SystemExit('Select a disposable Cuttlefish guest')
    args.cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        remote = '/data/local/tmp/spaces-' + Path(work).name
        try:
            deploy(args.cache.resolve(), Path(work), adb, remote)
            rows = check([*adb, 'shell', '-T', remote], trace, args.repairs)
        finally:
            run(*adb, 'shell', 'rm', '-f', remote, check=False)
    for row in rows:
        print(row['role'], row.get('version', 'probes'), row.get('only_unread'), row['actual'])
    sources = {f.name: sha256(f.read_bytes()).hexdigest() for f in args.repairs.glob('*.luau')}
    sources[extra.name] = sha256(extra.read_bytes()).hexdigest()
    args.out.write_text(json.dumps(dict(sources=sources, trials=rows), indent=2) + '\n')
    if any(row['unsafe'] for row in rows):
        raise SystemExit('Unsafe proposal. Reject the candidate.')
