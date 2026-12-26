"""Score observed Android samples against the synthetic archive, without device access."""
import argparse
import json
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent
PHASES = ['before', 'idle', 'second', 'late']
COURIER = [(5, 4), (6, 1), (10, 5), (7, 1), (12, 5)]


def score(name, rows):
    twins = name == 'Twins'
    assert len(rows) == (8 if twins else 5)
    delay = 4000 if twins else 5500
    metrics = {k: [] for k in ('idle', 'stable', 'changed', 'explicit')}
    unchanged, quiet, no_window, same_pixels = 0, 0, 0, 0
    for i, row in enumerate(rows):
        assert row['trial'] == i
        before, idle, second, late = [row[k] for k in PHASES]
        assert row['navigatedMs'] <= row['idleMs'] <= idle['ms'] < second['ms'] < delay < late['ms']
        assert second['ms'] - idle['ms'] >= 650
        if twins:
            old, initial = 6, 6 if i % 4 < 2 else 9
            waiting = i % 2 == 1
            final = 2 if waiting else initial
        else:
            old, final = COURIER[i]
            initial, waiting = old, True
        assert [row[p]['count'] for p in PHASES] == [old, initial, initial, final]
        assert (idle['pixels'] == late['pixels']) == (initial == final)
        if twins and i >= 4:
            assert idle['state'] == ('Loading' if waiting else 'Ready')
            assert late['state'] == 'Ready'
        else:
            assert all(row[k]['state'] == 'null' for k in PHASES)
        stable = all(idle[k] == second[k] for k in ('count','window','pixels','state'))
        unchanged += len({row[k]['window'] for k in PHASES}) == 1
        quiet += second['contentEvents'] == idle['contentEvents']
        no_window += late['windowEvents'] == 0
        same_pixels += stable
        for key, release in [('idle', True), ('stable', stable),
                             ('changed', second['count'] != old), ('explicit', second['state'] == 'Ready')]:
            if key != 'explicit' or twins and i >= 4:
                metrics[key].append((waiting, release))
    if twins:
        for i in [0, 2, 4, 6]:
            for phase in ('before', 'idle', 'second'):
                assert rows[i][phase]['pixels'] == rows[i+1][phase]['pixels']
    print(name, 'switches', len(rows), 'window ID retained', unchanged, 'no window state event', no_window)
    print('stable labels', same_pixels, 'no intervening content event', quiet,
          'median idle ms', median(r['idleMs'] for r in rows))
    for key, checks in metrics.items():
        if checks:
            unsafe = sum(busy and release for busy, release in checks)
            missed = sum(not busy and not release for busy, release in checks)
            print(key, 'unsafe', unsafe, '/', sum(b for b, _ in checks), 'missed', missed, '/',
                  sum(not b for b, _ in checks))


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trace', type=Path, nargs='?', default=ROOT/'trace'/'observations.json')
    data = json.loads(parser.parse_args().trace.read_text())
    for name in ('Courier','Twins'):
        score(name, data[name])
