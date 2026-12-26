"""Did the right panel finish binding the new chat? Replay on Cuttlefish or audit offline."""
from hashlib import sha256
from time import perf_counter

from nested import ARCHIVE, ROOT, evaluate, load, lua, run_study, scenarios, score, verify


def cases():
    pairs = load(ROOT / 'lag.json')
    assert len(pairs) == 5
    result = []
    for i, sample in enumerate(pairs):
        assert sample['elapsed'] < 5.5 < sample['settled']
        assert sample['before'] == sample['during'] != sample['after']
        for phase in ('before','during','after'):
            index = i*2 + (phase != 'before')
            result.append((f'{i}-{phase}', ARCHIVE[index], sample[phase], phase != 'during'))
    return result


def digest():
    names = ['LAG.md', 'lag.json', 'capture_lag.py', 'lag.py', 'nested-results.json']
    return {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in names}


def candidates():
    for name, checks, _ in scenarios():
        if name.startswith('complete'):
            yield name, checks


def replay(shell):
    data = dict(sha256=digest(), results={})
    samples = cases()
    screens = [r[2] for r in samples]
    # Controls use the test driver's knowledge of navigation, outside the reader.
    closed = evaluate(shell, lua([['one','never-present','']]), screens)
    for name, checks in candidates():
        start = perf_counter()
        rows = evaluate(shell, lua(checks), screens)
        elapsed = round((perf_counter()-start)*1000, 2)
        results = {}
        for mode, blocked in [('reader', ()), ('suspend', (1, 2)), ('signal', (1,))]:
            chosen = [closed[j] if j % 3 in blocked else row for j, row in enumerate(rows)]
            results[mode] = score(samples, chosen)
        data['results'][name] = dict(outcomes=results, ms=elapsed)
    return data


def audit(data):
    assert __debug__ and data['sha256'] == digest()
    samples = cases()
    for name, checks in candidates():
        result = data['results'][name]['outcomes']
        verify(samples, checks, result['reader'])
        assert result['suspend']['decisions'] == '+--'*5
        assert result['signal']['decisions'] == '+-+'*5 and result['signal']['pass']
        print(name, [(k,len(v['unsafe']),len(v['missed']),v['false_markers']) for k,v in result.items()])


if __name__ == '__main__':
    run_study('lag-results.json', __doc__, replay, audit)
