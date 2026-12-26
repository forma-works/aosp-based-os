"""Replay frozen Luau programs in the Android guest. Only use reviewed fixture scripts."""
import argparse
import json
from pathlib import Path
import statistics
import tempfile
from time import perf_counter

from author import APIS, CHAINS, SINGLES, ROOT
from cases import EVENTS, PAIRS, expected
from guest import deploy, run

NL = chr(10)
RUNTIME = (ROOT / 'runtime.luau').read_text() + NL + (ROOT / 'library.luau').read_text()


def evaluate(shell, api, programs, events=EVENTS, base=False, adapter=False, guard=False):
    constructor = 'adapt' if adapter else 'mount'
    layers = [f'{constructor}("{api}", function(ui){NL}{code}{NL}end, {str(base).lower()})'
              for code in programs]
    if guard:
        layers.append('mask')
    states = ['{' + ','.join(f'{k}={json.dumps(v)}' for k, v in state.items()) + '}'
              for state in events]
    script = RUNTIME + NL + 'return replay({' + ','.join(layers) + '},{' + ','.join(states) + '})'
    result = run(*shell, data=script.encode(), timeout=6, check=False)
    if result.returncode:
        raise ValueError(result.stderr.decode()[:180])
    values = result.stdout.decode().splitlines()
    if len(values) != 2 * len(events):
        raise ValueError('Malformed trace')
    return list(zip(values[::2], values[1::2]))


def score(shell, directory, api):
    def load(batch):
        data = json.loads((directory / f'{api}-{batch}.json').read_text())
        return [data[str(i)] for i in range(len(data))]

    solo = load('solo')
    edits = [load(i) for i in range(3)]
    rows = []

    def trial(group, ids, turn=None):
        programs = [(solo if turn is None else edits[turn])[i] for i in ids]
        start = perf_counter()
        row = dict(group=group, ids=list(ids), turn=turn)
        try:
            actual = evaluate(shell, api, programs, base=group == 'baseOnly')
            row['failures'] = [dict(event=i, expected=want, actual=got)
                               for i, (state, got) in enumerate(zip(EVENTS, actual))
                               if (want := expected(ids, state, turn)) != got]
        except ValueError as exc:
            row['error'] = str(exc)
        row['pass'] = 'error' not in row and row.get('failures') == []
        row['ms'] = round((perf_counter() - start) * 1000, 2)
        rows.append(row)
        return row['pass']

    for i in range(len(SINGLES)):
        trial('single', [i])
    chains = [[trial('edit', [i], turn) for turn in range(3)] for i in range(len(CHAINS))]
    for pair in PAIRS:
        trial('pair', pair)
        trial('baseOnly', pair)
    totals = {group: sum(r['pass'] for r in rows if r['group'] == group)
              for group in ('single', 'edit', 'pair', 'baseOnly')}
    totals['histories'] = sum(map(all, chains))
    totals['medianBytes'] = statistics.median(len(s.encode()) for s in solo)
    totals['medianMs'] = round(statistics.median(r['ms'] for r in rows if r['group'] == 'single'), 2)
    print(api, totals, flush=True)
    for r in rows:
        if r['group'] != 'baseOnly' and not r['pass']:
            print('miss', r['group'], r['ids'], r['turn'], r.get('error') or r['failures'][0])
    return dict(totals=totals, trials=rows)


def controls(shell):
    # One-shot writes disappear on the next host redraw.
    direct = evaluate(shell, 'setText', ['ui.setText("title", "Once")'])
    if direct[0][0] != 'Once' or direct[1][0] != 'Design':
        raise RuntimeError('One-shot control failed')
    for name in APIS:
        for key, text in [('other', 'x'), ('title', ''), ('title', 'x' * 81)]:
            source = (f'ui.setText("{key}", "{text}")' if name == 'setText' else
                      f'ui.{name}("{key}", function() return "{text}" end)')
            try:
                evaluate(shell, name, [source])
            except ValueError as error:
                if 'bad text' in str(error) or 'unknown region' in str(error):
                    continue
                raise
            raise RuntimeError('Invalid input accepted')
    print('One-shot and 9 validation controls passed', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serial', required=True)
    parser.add_argument('--cache', type=Path, default=Path.home() / '.cache/forma-luau-device')
    parser.add_argument('--samples', type=Path, default=ROOT / 'samples')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--screen', action='store_true')
    parser.add_argument('--probes', action='store_true')
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    args.out.mkdir(parents=True, exist_ok=True)
    adb = ['adb', '-s', args.serial]
    with tempfile.TemporaryDirectory() as work:
        remote = '/data/local/tmp/forma-' + Path(work).name
        shell = [*adb, 'shell', '-T', remote]
        try:
            deploy(args.cache.resolve(), Path(work), adb, remote)
            controls(shell)
            report = {name: score(shell, args.samples, name) for name in APIS}
            if args.probes:
                from probes import probe
                report['probes'] = probe(evaluate, shell, args.samples)
            if args.screen:
                from screen import check
                check(args, adb, shell, Path(work), remote, report, evaluate)
            (args.out / 'results.json').write_text(json.dumps(report, indent=2) + NL)
        finally:
            run(*adb, 'shell', 'rm', '-f', remote, check=False)
