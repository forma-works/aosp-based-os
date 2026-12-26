"""Audit the recorded trial, including its deliberate negative results. No VM required."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent


def load(name):
    return json.loads((ROOT / name).read_text())


def false_shows(row):
    return sum(map(len, row['unsafe'].values()))


def main():
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    trial = load('results.json')
    paths = [ROOT.parent/'spaces/dependencies/B.luau', ROOT/'host.luau', ROOT/'judge.py',
             ROOT/'prompts.py', ROOT/'PLAN.md']
    for directory in ('samples', 'trace'):
        paths += [p for p in (ROOT/directory).rglob('*') if p.is_file()]
    for p in paths:
        assert sha256(p.read_bytes()).hexdigest() == trial['sources'][p.parent.name+'/'+p.name], p
    pairs = trial['outcomes']
    assert len(pairs) == 3 and len(trial['ms']) == 60
    tasks = trial['tasks']
    assert set(trial['witnesses']) == set(tasks[4:])
    assert all(len(load(f'trace/v{v}.json')) == 16 for v in range(1, 5))
    for pair, result in pairs.items():
        runs = result['runs']
        assert result['controls'] == ['missing', 'action']
        assert result['route'][4:] == ['missing'] * 4
        assert load(f'clarified/route{pair}.json') == ['ready']*4 + ['missing']*4
        for version in ('1', '2', '3', '4'):
            assert runs['frozen'][version]['passed'] == tasks[:4]
            for arm in runs.values():
                assert len(arm[version]['decisions']) == 12
                assert set(tasks[:4]).issubset(arm[version]['passed'])
        for role in ('A', 'B'):
            initial, repair = runs[role+'1'], runs[role+'2']
            assert false_shows(initial['3']) > 0  # rejection control must fire
            for row in (initial['1'], repair['1'], repair['2']):
                assert not row['wrong'] and not row['missing'] and not row['unsafe']
                assert set(tasks[8:]).issubset(row['passed'])
            assert all(not row['unsafe'] for row in repair.values())
    print('Policy translation errors:', [o['policy_errors'] for o in pairs.values()])
    print('Median replay ms', median(trial['ms']))
    times = [load(f'samples/{k}/times.json') for k in pairs]
    for stage in times[0]:
        print(stage, 'median seconds', median(t[stage]['seconds'] for t in times))
    for label in ('A1', 'B1', 'A2', 'B2'):
        for version in ('1', '2', '3', '4'):
            rows = [o['runs'][label][version] for o in pairs.values()]
            print(label, version, 'whole requests', [len(r['passed']) for r in rows],
                  'false shows', [false_shows(r) for r in rows])
    for name in ('mode-results.json', 'clarified-results.json'):
        rows = load(name)
        assert len(rows) == 24
        for guarded in (False, True):
            matches = [r for r in rows if r['guarded'] == guarded]
            quote = [r for r in matches if r['mode'] == 'quote']
            active = [r for r in matches if r['mode'] == 'current']
            assert len(active) == len(quote) == 6
            assert all(not r['unsafe'] and r['extra_claims'] == 48 for r in active)
            if guarded:
                assert all(not r['unsafe'] and not r['extra_claims'] and r['passed']==tasks[:4]
                           for r in quote)
            else:
                assert all(r['unsafe'] for r in quote)
            if name == 'clarified-results.json':
                assert all(r['passed'] == tasks for r in active)
            print(name, 'guard', guarded, 'current', [len(r['passed']) for r in active],
                  'quote false shows', sum(map(false_shows, quote)), 'of', 6 * 12 * 10)
    print('Recorded checks verified. Unsafe samples are evidence, not release candidates.')


if __name__ == '__main__':
    main()
