"""Post-baseline control. Compare support by version alone with a positive check of UI context."""
import argparse
import json
from pathlib import Path
import tempfile

from judge import ROOT, LEDGER, deploy, execute, policies, run, score, sha256, truth


def compare(shell, clarified):
    report = json.loads((ROOT/'results.json').read_text())
    modes = json.loads((ROOT/'modes.json').read_text())
    assert len(modes['current']) == len(modes['quote']) == len(LEDGER)
    for here, quote in zip(modes['current'], modes['quote']):
        assert [x[0] for x in here] == [x[0] for x in quote]
        assert ['section', 'Current conversation'] in here and ['section', 'Quoted conversation'] in quote
    results = []
    for pair in report['outcomes']:
        folder = ROOT/'samples'/pair
        policy = ROOT/'clarified'/f'policy{pair}.json' if clarified else folder/'policy.json'
        rules = policies(json.loads(policy.read_text()))
        for role in ('A2', 'B2'):
            path = folder / (role+'.luau')
            assert sha256(path.read_bytes()).hexdigest() == report['sources'][pair+'/'+path.name]
            for guarded in (False, True):
                reader = path.read_text()
                if guarded:
                    reader += '\n' + (ROOT/'context.luau').read_text()
                for name in ('current', 'quote'):
                    rows = execute(shell, reader, rules, modes[name])
                    for n, row in enumerate(rows):
                        assert row[:2] == truth(LEDGER[n])[0][:2]
                    result = score(rows)
                    result['extra_claims'] = sum(value != 'nil' for row in rows[4:] for value in row[2:6])
                    results.append(dict(pair=pair, role=role, guarded=guarded, mode=name, **result))
    return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serial', required=True)
    parser.add_argument('--cache', type=Path, default=Path.home()/'.cache/forma-luau-device')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--clarified', action='store_true', help='Use separate follow-up wording')
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    adb = ['adb', '-s', args.serial]
    if b'Cuttlefish' not in run(*adb, 'shell', 'getprop', 'ro.product.model').stdout:
        raise SystemExit('Use a disposable Cuttlefish guest')
    with tempfile.TemporaryDirectory() as work:
        remote = '/data/local/tmp/courier-' + Path(work).name
        try:
            deploy(args.cache.resolve(), Path(work), adb, remote)
            rows = compare([*adb, 'shell', '-T', remote], args.clarified)
        finally:
            run(*adb, 'shell', 'rm', '-f', remote, check=False)
    args.out.write_text(json.dumps(rows, indent=1) + '\n')
    for flag in (False, True):
        for mode in ('current', 'quote'):
            cases = [r for r in rows if r['guarded']==flag and r['mode']==mode]
            print('guard', flag, mode, 'passed', [len(r['passed']) for r in cases], 'false shows',
                  [sum(map(len, r['unsafe'].values())) for r in cases],
                  'extra claims', [r['extra_claims'] for r in cases])
    if any(r['unsafe'] or (r['mode']=='quote' and r['extra_claims']) or
           (r['mode']=='current' and len(r['passed']) != 14) for r in rows if r['guarded']):
        raise SystemExit('Context control failed')
