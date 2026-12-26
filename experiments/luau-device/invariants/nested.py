"""Transfer the frozen proposals to a layout with an extra wrapper."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import tempfile
from time import perf_counter

from audit import verify
from study import (ARCHIVE, DETAILS, ROOT, TOUR, capture_cases, deploy, evaluate,
                   load, lua, run, score, validate)


def datasets():
    six, seven = [load(ROOT / 'trace' / f'v{v}.json') for v in (6, 7)]
    earlier = capture_cases(six, seven)
    items = load(ROOT / 'nested.json')['screens']
    assert len(items) == 10
    raw, panel, split = [], [], []
    for i, item in enumerate(items):
        rows = item['rows']
        # This is the entire immediate-parent observation seen by the guard.
        assert rows == items[i ^ 1]['rows']
        assert len(rows) == len(item['regions'])
        scoped = [[k, text, g] for (k, text, _), g in zip(rows, item['regions'])]
        assert scoped == seven[i]['open']
        for dest, observation in [(raw, rows), (panel, scoped)]:
            dest.append((f'wrap-{i}', ARCHIVE[i], observation, i % 2 == 0))
    for day, item in zip(TOUR[2:], six[2:]):
        rows = item['open']
        note = next(g for k, _, g in rows if k == 'body')
        for key in sorted(DETAILS | {'sync','account'}):
            changed = [[k, v, note if k == key else g] for k, v, g in rows]
            split.append((f'{day}-{key}', day, changed, False))
    return dict(earlier=earlier, v8=panel, synthetic=split), raw


def scenarios():
    groups, raw = datasets()
    for i in range(1, 4):
        checks = load(ROOT / 'samples' / str(i) / 'parents.json')['answer']['checks']
        validate(checks, True)
        yield f'immediate{i}', checks, dict(v8=raw)
        yield f'region{i}', checks, groups
        # An engineering intervention outside the author's 10-condition budget.
        # The reader declares its dependencies. The host checks their region.
        required = [['together', 'section', k] for k in sorted(DETAILS | {'sync','account'})]
        combined = checks + [r for r in required if r not in checks]
        yield f'complete{i}', combined, groups


def digest():
    names = ['NESTING.md', 'nested.json', 'capture_nested.py', 'nested.py', 'results.json']
    return {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in names}


def replay(shell):
    data = dict(sha256=digest(), results={})
    for name, checks, groups in scenarios():
        timings, answers = {}, {}
        for kind, cases in groups.items():
            start = perf_counter()
            rows = evaluate(shell, lua(checks), [c[2] for c in cases])
            timings[kind] = round((perf_counter()-start)*1000, 2)
            answers[kind] = score(cases, rows)
        data['results'][name] = dict(ms=timings, outcomes=answers)
    return data


def audit(data):
    assert __debug__ and data['sha256'] == digest()
    for name, checks, groups in scenarios():
        results = data['results'][name]['outcomes']
        summary = []
        for kind, cases in groups.items():
            result = results[kind]
            verify(cases, checks, result)
            summary.append((kind, len(result['unsafe']), len(result['missed']), result['false_markers']))
        print(name, *summary)


def run_study(filename, description, replay, audit):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument('--serial')
    parser.add_argument('--cache', type=Path, default=Path.home()/'.cache/forma-luau-device')
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    if not args.serial:
        audit(load(ROOT / filename))
    else:
        if not args.out:
            parser.error('Write a fresh replay to --out')
        args.cache.mkdir(parents=True, exist_ok=True)
        adb = ['adb', '-s', args.serial]
        if b'Cuttlefish' not in run(*adb,'shell','getprop','ro.product.model').stdout:
            raise SystemExit('Use a disposable Cuttlefish guest')
        with tempfile.TemporaryDirectory() as work:
            remote = '/data/local/tmp/invariants-' + Path(work).name
            try:
                deploy(args.cache.resolve(), Path(work), adb, remote)
                data = replay([*adb,'shell','-T',remote])
            finally:
                run(*adb,'shell','rm','-f',remote,check=False)
        audit(data)
        args.out.write_text(json.dumps(data, indent=1)+'\n')


if __name__ == '__main__':
    run_study('nested-results.json', __doc__, replay, audit)
