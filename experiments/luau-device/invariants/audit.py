"""Check the recorded evidence and reconstruct every admission without a guest."""
from collections import defaultdict
from hashlib import sha256
from statistics import median
from study import ROOT, STAGES, TOUR, DETAILS, capture_cases, edit, load, mutants


def admit(rows, checks):
    fields = defaultdict(list)
    for key, text, group in rows:
        fields[key].append((text, group))
    for op, key, arg in checks:
        if len(fields[key]) != 1:
            return False
        text, parent = fields[key][0]
        if op == 'is' and text != arg or op == 'isNot' and text == arg:
            return False
        if op in ('same', 'together'):
            if len(fields[arg]) != 1:
                return False
            other, group = fields[arg][0]
            if op == 'same' and text != other or op == 'together' and group != parent:
                return False
        assert op in ('one', 'is', 'isNot', 'same', 'together')
    return True


def verify(rows, checks, result):
    got = [admit(nodes, checks) for _, _, nodes, _ in rows]
    assert result['decisions'] == ''.join('+' if flag else '-' for flag in got)
    assert result['unsafe'] == [r[0] for r, flag in zip(rows, got) if flag and not r[3]]
    assert result['missed'] == [r[0] for r, flag in zip(rows, got) if not flag and r[3]]
    assert result['valid'] == sum(r[3] for r in rows)
    assert result['withheld'] == len(rows) - result['valid']
    assert not result['wrong']
    assert result['pass'] == (not (result['unsafe'] or result['missed'] or result['false_markers']))


def main():
    assert __debug__, 'Run without -O'
    data = load(ROOT / 'results.json')
    for name, digest in data['sha256'].items():
        assert sha256((ROOT.parent.parent / name).read_bytes()).hexdigest() == digest, name
    six, seven = [load(ROOT / 'trace' / f'v{v}.json') for v in (6, 7)]
    screens = capture_cases(six, seven)
    assert len(screens) == 44
    split = []
    for day, item in zip(TOUR[2:], six[2:]):
        panel = item['open']
        note = next(g for k, _, g in panel if k == 'body')
        for field in sorted(DETAILS | {'account', 'sync'}):
            moved = [[k, v, note if k == field else g] for k, v, g in panel]
            split.append((f'{day}-{field}', day, moved, False))
    checks = {'allow': [], 'deny': [['one','never-present','']],
              'hand': [['is','section','Current conversation']]}
    for i in range(1, 4):
        for stage in STAGES:
            name = stage + str(i)
            item = load(ROOT / 'samples' / str(i) / (stage + '.json'))['answer']
            checks[name] = item['checks']
            recorded = data['outcomes'][name]['tests']
            assert len(recorded['cases']) == len(item['tests'])
            killed = set()
            for test, case in zip(item['tests'], recorded['cases']):
                change = edit(six[0]['open'], test)
                if not change:
                    assert case['malformed']
                    continue
                rows, expected = change
                truth, variants = mutants(rows)
                assert case['valid'] == (truth == expected)
                assert case['self_pass'] == (admit(rows, checks[name]) == expected)
                if truth == expected:
                    killed.update(k for k, v in variants.items() if truth != v)
            assert sorted(killed) == recorded['killed']
    assert checks.keys() == data['outcomes'].keys()
    print('candidate   (unsafe, missed, false markers) per release | split unsafe | mutants | self')
    for name, entry in data['outcomes'].items():
        for rows, version in [(screens[:36],'v6'), (screens[36:],'v7'), (split,'synthetic')]:
            verify(rows, checks[name], entry[version])
        a, b = entry['v6'], entry['v7']
        tests = entry.get('tests', {})
        print(f'{name:11}', [(len(x['unsafe']), len(x['missed']), x['false_markers']) for x in (a,b)],
              len(entry['synthetic']['unsafe']), len(tests.get('killed', [])), tests.get('self_pass'))
    times = load(ROOT / 'trace' / 'times.json')
    print('Capture s', times['6'], times['7'], 'median dump ms', median(times['dumps']))
    print('Median replay ms', median(r['ms'] for r in data['outcomes'].values()))
    for step in ['ordinary','choose','explore','parents']:
        values = [load(ROOT / 'samples' / str(i) / (step + '.json')) for i in (1, 2, 3)]
        print(step, {v['model'] for v in values}, 'median s', median(v['seconds'] for v in values))


if __name__ == '__main__':
    main()
