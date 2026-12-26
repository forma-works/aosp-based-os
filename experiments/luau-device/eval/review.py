"""Conservative decision for this fixture. A complete run may still reject all candidates."""
import json
from pathlib import Path
import sys

from author import APIS, CHAINS, SINGLES
from cases import PAIRS


def assess(report):
    decisions = {}
    for api in APIS:
        data = report[api]
        trials = data['trials']
        expected = {('single', (i,), None) for i in range(len(SINGLES))}
        expected |= {('edit', (i,), j) for i in range(len(CHAINS)) for j in range(3)}
        expected |= {(group, pair, None) for group in ('pair', 'baseOnly') for pair in PAIRS}
        actual = {(r['group'], tuple(r['ids']), r['turn']) for r in trials}
        probes = report['probes'][api]
        if actual != expected or len(trials) != len(expected) or len(data['screen']) != 9:
            raise ValueError(f'Incomplete replay for {api}')
        reasons = []
        if any(not r['pass'] for r in trials if r['group'] != 'baseOnly') or not all(data['screen']):
            reasons.append('regression')
        for key in ['ordinaryLayer', 'withFinalRule']:
            if len(probes[key]) != 8:
                raise ValueError('Missing ordering tests')
            if not all(row['passed'] for row in probes[key]):
                reasons.append(key)
        if probes['titleCopiedToDetail']:
            reasons.append('copy to second region')
        if api != 'setText':
            parity = probes['sameAsLibrary']
            if len(parity) != len(SINGLES) + 3 * len(CHAINS) + len(PAIRS):
                raise ValueError('Incomplete library comparison')
            if all(parity):
                reasons.append('no demonstrated need for a native operation')
        decisions[api] = reasons
    return decisions


if __name__ == '__main__':
    verdicts = assess(json.loads(Path(sys.argv[1]).read_text()))
    for api, reasons in verdicts.items():
        print(api, 'hold: ' + ', '.join(reasons) if reasons else 'ready for human review')
    sys.exit(1 if any(verdicts.values()) else 0)
